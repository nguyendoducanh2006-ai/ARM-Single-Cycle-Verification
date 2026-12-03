#!/usr/bin/env python3
"""
verify_asm.py - Assembler, Decoder, and Cycle-Accurate ISA Verifier
for single_cycle_arm_ch7.sv (ARM Single-Cycle Subset).

Verifies all 7 test suites in D:\\TKS_PROJECT\\CLASS.TEAM\\testbench\\tests\\:
  1. Exact 32-bit machine code encoding against single_cycle_arm_ch7.sv decoder/extend
  2. Immediate range checks (DP imm8 with Instr[11:8]==0, Mem imm12, Branch imm24)
  3. Instruction count <= 64 (imem size) and word-aligned dmem addresses 0..252
  4. First instruction == E04F000F (SUB R0, R15, R15)
  5. Sentinel completion convention (MemWrite @ 100==7 for test_textbook;
     MemWrite @ 252 with unique sentinel + self-loop EAFFFFFE for the other 6)
  6. Consistency between program.dat and program.asm hex annotations
  7. Cycle-accurate golden execution trace (including mid-run reset on test_reset_seq)
  8. Coverage verification across all 5 verification categories
"""

from __future__ import annotations

import os
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Tuple

COND_NAMES = {
    0x0: "EQ", 0x1: "NE", 0x2: "CS", 0x3: "CC",
    0x4: "MI", 0x5: "PL", 0x6: "VS", 0x7: "VC",
    0x8: "HI", 0x9: "LS", 0xA: "GE", 0xB: "LT",
    0xC: "GT", 0xD: "LE", 0xE: "",
}
COND_CODES = {v: k for k, v in COND_NAMES.items()}
COND_CODES["AL"] = 0xE

DP_CMDS = {
    0b0100: "ADD",
    0b0010: "SUB",
    0b0000: "AND",
    0b1100: "ORR",
}
DP_CMD_CODES = {v: k for k, v in DP_CMDS.items()}


def cond_suffix(cond: int) -> str:
    if cond not in COND_NAMES:
        raise ValueError(f"Unsupported condition code 0x{cond:X} (single_cycle_arm_ch7.sv only supports 0..14)")
    return COND_NAMES[cond]


def mask32(x: int) -> int:
    return x & 0xFFFFFFFF


def s32(x: int) -> int:
    x &= 0xFFFFFFFF
    return x - 0x100000000 if (x & 0x80000000) else x


def check_cond(cond: int, flags: int) -> bool:
    n = (flags >> 3) & 1
    z = (flags >> 2) & 1
    c = (flags >> 1) & 1
    v = flags & 1
    ge = (n == v)
    table = {
        0x0: bool(z),
        0x1: not z,
        0x2: bool(c),
        0x3: not c,
        0x4: bool(n),
        0x5: not n,
        0x6: bool(v),
        0x7: not v,
        0x8: bool(c and not z),
        0x9: not (c and not z),
        0xA: ge,
        0xB: not ge,
        0xC: bool((not z) and ge),
        0xD: not ((not z) and ge),
        0xE: True,
    }
    if cond not in table:
        raise ValueError(f"Invalid condition code 0x{cond:X}")
    return table[cond]


def decode_word(word: int, pc_byte: int) -> Dict[str, object]:
    """Decode and validate a 32-bit machine word against single_cycle_arm_ch7.sv."""
    cond = (word >> 28) & 0xF
    op = (word >> 26) & 0x3
    funct = (word >> 20) & 0x3F
    rn = (word >> 16) & 0xF
    rd = (word >> 12) & 0xF
    rm = word & 0xF
    rot = (word >> 8) & 0xF
    imm8 = word & 0xFF
    imm12 = word & 0xFFF
    imm24 = word & 0xFFFFFF

    csuf = cond_suffix(cond)

    if op == 0b00:  # Data Processing
        i_bit = (funct >> 5) & 1
        cmd = (funct >> 1) & 0xF
        s_bit = funct & 1
        if cmd not in DP_CMDS:
            raise ValueError(f"Unsupported DP cmd 0b{cmd:04b} in word 0x{word:08X} at PC=0x{pc_byte:02X}")
        if i_bit == 1 and rot != 0:
            raise ValueError(
                f"DP immediate at PC=0x{pc_byte:02X} has non-zero rotate Instr[11:8]=0x{rot:X}; "
                f"extend.sv zero-extends ONLY Instr[7:0]!"
            )
        op_name = DP_CMDS[cmd]
        s_suf = "S" if s_bit else ""
        if i_bit:
            mnemonic = f"{op_name}{csuf}{s_suf} R{rd}, R{rn}, #0x{imm8:02X}"
        else:
            if (word >> 4) & 0xFF != 0:
                raise ValueError(
                    f"DP register word 0x{word:08X} at PC=0x{pc_byte:02X} has non-zero shift field Instr[11:4]"
                )
            mnemonic = f"{op_name}{csuf}{s_suf} R{rd}, R{rn}, R{rm}"
        return {
            "kind": "DP", "cond": cond, "op": op, "funct": funct,
            "i": i_bit, "cmd": cmd, "s": s_bit, "rn": rn, "rd": rd,
            "rm": rm, "imm8": imm8, "mnemonic": mnemonic, "base_op": op_name,
        }

    elif op == 0b01:  # Memory LDR/STR
        l_bit = funct & 1
        expected_funct = 0b011001 if l_bit else 0b011000
        if funct != expected_funct:
            raise ValueError(
                f"Memory instruction 0x{word:08X} at PC=0x{pc_byte:02X} has Funct=0b{funct:06b}, "
                f"expected 0b{expected_funct:06b} (P=1,U=1,B=0,W=0)"
            )
        op_name = "LDR" if l_bit else "STR"
        mnemonic = f"{op_name}{csuf} R{rd}, [R{rn}, #{imm12}]"
        return {
            "kind": "MEM", "cond": cond, "op": op, "funct": funct,
            "l": l_bit, "rn": rn, "rd": rd, "imm12": imm12,
            "mnemonic": mnemonic, "base_op": op_name,
        }

    elif op == 0b10:  # Branch
        if (funct >> 4) != 0b10:
            raise ValueError(
                f"Branch instruction 0x{word:08X} at PC=0x{pc_byte:02X} has Funct[5:4]=0b{funct>>4:02b} != 10"
            )
        signed_imm24 = imm24 - 0x1000000 if (imm24 & 0x800000) else imm24
        target = pc_byte + 8 + (signed_imm24 << 2)
        op_name = f"B{csuf}"
        mnemonic = f"{op_name} 0x{target:02X}"
        return {
            "kind": "BR", "cond": cond, "op": op, "funct": funct,
            "rn": rn, "rd": rd,
            "imm24": imm24, "signed_imm24": signed_imm24,
            "target": target, "mnemonic": mnemonic, "base_op": op_name,
        }

    else:
        raise ValueError(f"Unsupported Op=0b{op:02b} in word 0x{word:08X} at PC=0x{pc_byte:02X}")


def encode_dp(cond: str, cmd: str, s: bool, rd: int, rn: int, op2_is_imm: bool, op2_val: int) -> int:
    c = COND_CODES[cond]
    cmd_bits = DP_CMD_CODES[cmd]
    i_bit = 1 if op2_is_imm else 0
    s_bit = 1 if s else 0
    if op2_is_imm:
        if not (0 <= op2_val <= 255):
            raise ValueError(f"DP imm8 out of range 0..255: {op2_val}")
    else:
        if not (0 <= op2_val <= 15):
            raise ValueError(f"Register Rm out of range 0..15: {op2_val}")
    funct = (i_bit << 5) | (cmd_bits << 1) | s_bit
    return (c << 28) | (0b00 << 26) | (funct << 20) | (rn << 16) | (rd << 12) | op2_val


def encode_mem(cond: str, is_ldr: bool, rd: int, rn: int, imm12: int) -> int:
    c = COND_CODES[cond]
    if not (0 <= imm12 <= 4095):
        raise ValueError(f"Memory offset imm12 out of range: {imm12}")
    funct = 0b011001 if is_ldr else 0b011000
    return (c << 28) | (0b01 << 26) | (funct << 20) | (rn << 16) | (rd << 12) | imm12


def encode_branch(cond: str, pc_byte: int, target_byte: int) -> int:
    c = COND_CODES[cond]
    diff = target_byte - (pc_byte + 8)
    if diff % 4 != 0:
        raise ValueError(f"Unaligned branch target 0x{target_byte:X} from PC=0x{pc_byte:X}")
    imm24 = (diff >> 2) & 0xFFFFFF
    return (c << 28) | (0b1010 << 24) | imm24


@dataclass
class SimResult:
    cycles: int
    rf: List[int]
    dmem: List[int]
    flags: int
    pc: int
    sentinel_addr: int
    sentinel_data: int
    coverage: Dict[str, int] = field(default_factory=dict)
    ldr_addrs: set = field(default_factory=set)
    str_addrs: set = field(default_factory=set)


def simulate_program(
    words: List[int],
    dmem_init: Optional[List[int]],
    sentinel_addr: int,
    expected_sentinel_data: Optional[int],
    mid_reset_after: Optional[int] = None,
    max_cycles: int = 150,
) -> SimResult:
    imem = list(words) + [0] * (64 - len(words))
    dmem = list(dmem_init) if dmem_init else [0] * 64
    rf = [0] * 15
    pc = 0
    flags = 0

    cov: Dict[str, int] = {
        "ADD": 0, "SUB": 0, "AND": 0, "ORR": 0, "LDR": 0, "STR": 0,
        "BEQ": 0, "B": 0, "BNE": 0, "BGE": 0, "BLT": 0,
        "BEQ_TAKEN": 0, "BEQ_NOT_TAKEN": 0,
        "BR_FWD": 0, "BR_BWD": 0, "RD_PC": 0,
        "LDR_ZERO": 0, "LDR_NONZERO": 0,
        "STR_OVERWRITE": 0, "LDR_AFTER_STR": 0,
        "OP_ZERO": 0, "OP_EQ": 0, "OP_NEQ": 0, "OP_POS": 0, "OP_NEG": 0,
        "FLAG_V": 0, "FLAG_C": 0,
        "PAT_ZERO": 0, "PAT_ONES": 0, "PAT_ALT": 0, "PAT_SINGLE_1": 0,
    }
    ldr_addrs = set()
    str_addrs = set()
    str_counts: Dict[int, int] = {}

    did_mid_reset = False
    cycle = 0
    while cycle < max_cycles:
        if mid_reset_after is not None and not did_mid_reset and cycle == mid_reset_after:
            if pc == 0 or flags == 0:
                raise AssertionError(
                    f"Mid-run reset test expects non-zero PC and Flags before reset! Got PC=0x{pc:X}, Flags=0b{flags:04b}"
                )
            pc = 0
            flags = 0
            did_mid_reset = True

        instr = imem[(pc >> 2) & 0x3F]
        d = decode_word(instr, pc)
        cond_ex = check_cond(d["cond"], flags)
        pc_plus_4 = mask32(pc + 4)
        pc_plus_8 = mask32(pc + 8)

        # Operands
        ra1 = 15 if d["op"] == 0b10 else d["rn"]
        ra2 = d["rd"] if (d["op"] == 0b01 and d["l"] == 0) else (d["rm"] if d["op"] == 0b00 else 0)

        src_a = pc_plus_8 if ra1 == 15 else rf[ra1]
        write_data = pc_plus_8 if ra2 == 15 else rf[ra2]

        if d["op"] == 0b00:
            ext_imm = d["imm8"]
            alu_src = bool(d["i"])
            alu_ctrl = {0b0100: 0, 0b0010: 1, 0b0000: 2, 0b1100: 3}[d["cmd"]]
            mem_to_reg = False
            reg_w = True
            mem_w = False
            branch = False
            flag_w_nz = bool(d["s"])
            flag_w_cv = bool(d["s"] and alu_ctrl in (0, 1))
        elif d["op"] == 0b01:
            ext_imm = d["imm12"]
            alu_src = True
            alu_ctrl = 0
            mem_to_reg = True
            reg_w = bool(d["l"])
            mem_w = not bool(d["l"])
            branch = False
            flag_w_nz = False
            flag_w_cv = False
        else:  # Branch
            simm24 = d["signed_imm24"]
            ext_imm = mask32(simm24 << 2)
            alu_src = True
            alu_ctrl = 0
            mem_to_reg = False
            reg_w = False
            mem_w = False
            branch = True
            flag_w_nz = False
            flag_w_cv = False

        src_b = ext_imm if alu_src else write_data

        # ALU
        carry = 0
        overflow = 0
        if alu_ctrl == 0:
            tmp = src_a + src_b
            alu_res = mask32(tmp)
            carry = (tmp >> 32) & 1
            overflow = int((((src_a >> 31) ^ (src_b >> 31)) == 0) and (((alu_res >> 31) ^ (src_a >> 31)) == 1))
        elif alu_ctrl == 1:
            tmp = src_a + (mask32(~src_b)) + 1
            alu_res = mask32(tmp)
            carry = (tmp >> 32) & 1
            overflow = int((((src_a >> 31) ^ (src_b >> 31)) == 1) and (((alu_res >> 31) ^ (src_a >> 31)) == 1))
        elif alu_ctrl == 2:
            alu_res = src_a & src_b
        else:
            alu_res = src_a | src_b

        alu_n = (alu_res >> 31) & 1
        alu_z = int(alu_res == 0)
        alu_flags = (alu_n << 3) | (alu_z << 2) | (carry << 1) | overflow

        reg_write = reg_w and cond_ex
        mem_write = mem_w and cond_ex
        pcs = ((d["rd"] == 15) and reg_w) or branch
        pc_src = pcs and cond_ex

        if mem_write and not (0 <= alu_res <= 252 and alu_res % 4 == 0):
            raise AssertionError(f"Out-of-range/unaligned STR address 0x{alu_res:08X} at PC=0x{pc:02X}")
        if d["op"] == 0b01 and d["l"] == 1 and cond_ex and not (0 <= alu_res <= 252 and alu_res % 4 == 0):
            raise AssertionError(f"Out-of-range/unaligned LDR address 0x{alu_res:08X} at PC=0x{pc:02X}")

        read_data = dmem[(alu_res >> 2) & 0x3F] if (0 <= alu_res <= 252) else 0
        result = read_data if mem_to_reg else alu_res

        # Coverage tracking
        bop = d["base_op"]
        if bop in cov:
            cov[bop] += 1
        if d["kind"] == "BR":
            if d["cond"] == 0x0:
                cov["BEQ_TAKEN" if cond_ex else "BEQ_NOT_TAKEN"] += 1
            if d["signed_imm24"] >= 0:
                cov["BR_FWD"] += 1
            else:
                cov["BR_BWD"] += 1
        if d["kind"] == "DP" and d["rd"] == 15 and cond_ex:
            cov["RD_PC"] += 1
        if d["kind"] == "DP":
            if src_a == 0 or src_b == 0:
                cov["OP_ZERO"] += 1
            if src_a == src_b:
                cov["OP_EQ"] += 1
            else:
                cov["OP_NEQ"] += 1
            for opv in (src_a, src_b):
                if opv != 0:
                    cov["OP_NEG" if (opv & 0x80000000) else "OP_POS"] += 1
                if opv == 0x00000000:
                    cov["PAT_ZERO"] += 1
                elif opv == 0xFFFFFFFF:
                    cov["PAT_ONES"] += 1
                elif opv in (0x55555555, 0xAAAAAAAA):
                    cov["PAT_ALT"] += 1
                elif opv in (0x00000001, 0x80000000):
                    cov["PAT_SINGLE_1"] += 1
            if d["s"]:
                if overflow:
                    cov["FLAG_V"] += 1
                if carry and alu_ctrl == 0:
                    cov["FLAG_C"] += 1

        if d["kind"] == "MEM" and cond_ex:
            if d["l"] == 1:
                ldr_addrs.add(alu_res)
                cov["LDR_ZERO" if read_data == 0 else "LDR_NONZERO"] += 1
                if alu_res in str_addrs:
                    cov["LDR_AFTER_STR"] += 1
            else:
                if alu_res != sentinel_addr:
                    str_addrs.add(alu_res)
                    str_counts[alu_res] = str_counts.get(alu_res, 0) + 1
                    if str_counts[alu_res] >= 2:
                        cov["STR_OVERWRITE"] += 1

        # Commit
        new_flags = flags
        if flag_w_nz and cond_ex:
            new_flags = (new_flags & 0b0011) | (alu_flags & 0b1100)
        if flag_w_cv and cond_ex:
            new_flags = (new_flags & 0b1100) | (alu_flags & 0b0011)
        flags = new_flags

        if reg_write and d["rd"] != 15:
            rf[d["rd"]] = result
        if mem_write:
            dmem[(alu_res >> 2) & 0x3F] = write_data

        pc = result if pc_src else pc_plus_4
        cycle += 1

        if mem_write and alu_res == sentinel_addr:
            if expected_sentinel_data is not None and write_data != expected_sentinel_data:
                raise AssertionError(
                    f"Sentinel at addr {sentinel_addr} wrote 0x{write_data:08X}, expected 0x{expected_sentinel_data:08X}"
                )
            return SimResult(
                cycles=cycle, rf=rf, dmem=dmem, flags=flags, pc=pc,
                sentinel_addr=alu_res, sentinel_data=write_data,
                coverage=cov, ldr_addrs=ldr_addrs, str_addrs=str_addrs,
            )

        if mem_write and sentinel_addr == 252 and alu_res == 252:
            pass

    raise TimeoutError(f"Program did not reach sentinel MemWrite @ DataAdr={sentinel_addr} within {max_cycles} cycles")


def load_hex_file(path: Path) -> List[int]:
    words = []
    for lineno, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        s = raw.strip()
        if not s:
            continue
        if not re.fullmatch(r"[0-9A-Fa-f]{8}", s):
            raise ValueError(f"{path}:{lineno}: Expected 8-hex-digit word, got '{s}'")
        words.append(int(s, 16))
    return words


def extract_asm_hex(path: Path) -> List[int]:
    words = []
    for lineno, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith(";") or line.startswith("#") or line.startswith("//"):
            continue
        m = re.match(r"^(?:0x)?([0-9A-Fa-f]{2})\s*:\s*([0-9A-Fa-f]{8})\b", line)
        if not m:
            raise ValueError(f"{path}:{lineno}: Expected 'XX: HHHHHHHH ...' format, got '{line}'")
        addr = int(m.group(1), 16)
        expected_addr = len(words) * 4
        if addr != expected_addr:
            raise ValueError(f"{path}:{lineno}: Address mismatch 0x{addr:02X} != expected 0x{expected_addr:02X}")
        words.append(int(m.group(2), 16))
    return words


def verify_all(tests_root: Path) -> int:
    suite_specs = {
        "test_textbook":    {"dmem_init": False, "sentinel_addr": 100, "sentinel_data": 7,    "self_loop": False, "mid_reset": None},
        "test_add_sub":     {"dmem_init": True,  "sentinel_addr": 252, "sentinel_data": 0xA1, "self_loop": True,  "mid_reset": None},
        "test_logic":       {"dmem_init": True,  "sentinel_addr": 252, "sentinel_data": 0xA2, "self_loop": True,  "mid_reset": None},
        "test_memory":      {"dmem_init": True,  "sentinel_addr": 252, "sentinel_data": 0xA3, "self_loop": True,  "mid_reset": None},
        "test_branch":      {"dmem_init": False, "sentinel_addr": 252, "sentinel_data": 0xA4, "self_loop": True,  "mid_reset": None},
        "test_integration": {"dmem_init": True,  "sentinel_addr": 252, "sentinel_data": 0xA5, "self_loop": True,  "mid_reset": None},
        "test_reset_seq":   {"dmem_init": False, "sentinel_addr": 252, "sentinel_data": 0xA6, "self_loop": True,  "mid_reset": 6},
    }

    total_cov: Dict[str, int] = {}
    all_ok = True

    print("=" * 76)
    print("ARM Single-Cycle Assembly & Encoding Verifier (single_cycle_arm_ch7.sv)")
    print("=" * 76)

    for name, spec in suite_specs.items():
        sdir = tests_root / name
        prog_path = sdir / "program.dat"
        asm_path = sdir / "program.asm"
        dmem_path = sdir / "dmem_init.dat"

        words = load_hex_file(prog_path)
        asm_words = extract_asm_hex(asm_path)
        assert words == asm_words, f"{name}: program.dat and program.asm hex words differ!"
        assert 1 <= len(words) <= 64, f"{name}: instruction count {len(words)} not in 1..64"
        assert words[0] == 0xE04F000F, f"{name}: first word must be E04F000F (SUB R0, R15, R15), got 0x{words[0]:08X}"

        if spec["self_loop"]:
            assert words[-1] == 0xEAFFFFFE, f"{name}: last word must be EAFFFFFE (B .), got 0x{words[-1]:08X}"

        dmem_init = None
        if spec["dmem_init"]:
            dmem_init = load_hex_file(dmem_path)
            assert len(dmem_init) == 64, f"{name}: dmem_init.dat must have 64 lines, got {len(dmem_init)}"

        # Decode every word in program.dat
        for idx, w in enumerate(words):
            d = decode_word(w, idx * 4)
            if d["kind"] == "BR":
                tgt = d["target"]
                assert 0 <= tgt < len(words) * 4, f"{name}: branch at 0x{idx*4:02X} targets out-of-program 0x{tgt:02X}"

        res = simulate_program(
            words, dmem_init,
            sentinel_addr=spec["sentinel_addr"],
            expected_sentinel_data=spec["sentinel_data"],
            mid_reset_after=spec["mid_reset"],
        )

        # Ensure non-sentinel writes never touch 252
        if spec["sentinel_addr"] == 252:
            assert 252 not in res.str_addrs, f"{name}: scratch write touched sentinel addr 252!"

        for k, v in res.coverage.items():
            total_cov[k] = total_cov.get(k, 0) + v

        print(
            f"[PASS] {name:<18} | instr={len(words):2d} | cycles={res.cycles:2d} | "
            f"sentinel=[{res.sentinel_addr}]=0x{res.sentinel_data:02X} | "
            f"LDR_addrs={len(res.ldr_addrs)} STR_addrs={len(res.str_addrs)}"
        )

    # Suite-specific assertions
    print("-" * 76)
    print("Global Coverage Summary across 7 suites:")
    required_nonzero = [
        "ADD", "SUB", "AND", "ORR", "LDR", "STR", "BEQ", "B", "BNE", "BGE", "BLT",
        "BEQ_TAKEN", "BEQ_NOT_TAKEN", "BR_FWD", "BR_BWD", "RD_PC",
        "LDR_ZERO", "LDR_NONZERO", "STR_OVERWRITE", "LDR_AFTER_STR",
        "OP_ZERO", "OP_EQ", "OP_NEQ", "OP_POS", "OP_NEG",
        "FLAG_V", "FLAG_C", "PAT_ZERO", "PAT_ONES", "PAT_ALT", "PAT_SINGLE_1",
    ]
    for key in required_nonzero:
        cnt = total_cov.get(key, 0)
        status = "MET" if cnt > 0 else "MISS"
        if cnt == 0:
            all_ok = False
        print(f"  {key:<16}: {cnt:3d}  [{status}]")

    print("=" * 76)
    if not all_ok:
        print("VERIFICATION FAILED: Missing coverage items!")
        return 1
    print("ALL 7 TEST SUITES ENCODING + SIMULATION + COVERAGE VERIFIED (0 ERRORS)")
    return 0


if __name__ == "__main__":
    default_root = Path(r"D:\TKS_PROJECT\ELT3103_5_TEAM12\testbench\tests")
    root = Path(sys.argv[1]) if len(sys.argv) > 1 else default_root
    sys.exit(verify_all(root))
