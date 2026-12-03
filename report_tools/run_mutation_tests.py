#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
Mutation Testing Runner (theo gợi ý Slide 34 - ARM_Build 2.pdf).
Chạy 3 đột biến có chủ đích trên bản sao tạm của ELT3103_5_TEAM12 (KHÔNG sửa RTL gốc):
  1. M1_SUB_AS_ADD  : Đổi ALUControl của SUB (4'b0010) từ 2'b01 thành 2'b00 (ADD)
  2. M2_STR_NO_MEMW : Bỏ tín hiệu MemW của STR (10'b1001110100 -> 10'b1001110000)
  3. M3_EQ_INVERTED : Đảo điều kiện EQ (4'b0000: CondEx = zero -> ~zero)

Kết quả thực tế từ ModelSim được ghi vào:
  D:\TKS_PROJECT\ELT3103_5_TEAM12\testbench\results\mutation_test_summary.txt
"""

import os
import re
import shutil
import subprocess
import sys


ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
SRC_CLASS_TEAM = os.path.join(ROOT_DIR, "ELT3103_5_TEAM12")
TMP_BASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_mut_tmp")
OUT_SUMMARY = os.path.join(SRC_CLASS_TEAM, "testbench", "results", "mutation_test_summary.txt")

MUTANTS = [
    {
        "id": "M1_SUB_AS_ADD",
        "title": "Đổi ALUControl của SUB thành ADD (2'b01 -> 2'b00)",
        "location": "single_cycle_arm_ch7.sv (decoder, dòng 159)",
        "target": "4'b0010: ALUControl = 2'b01; // SUB",
        "replacement": "4'b0010: ALUControl = 2'b00; // MUTANT: SUB->ADD",
    },
    {
        "id": "M2_STR_NO_MEMW",
        "title": "Bỏ tín hiệu MemW của lệnh STR (10'b1001110100 -> 10'b1001110000)",
        "location": "single_cycle_arm_ch7.sv (decoder, dòng 137)",
        "target": "controls = 10'b1001110100;",
        "replacement": "controls = 10'b1001110000; // MUTANT: STR MemW=0",
    },
    {
        "id": "M3_EQ_INVERTED",
        "title": "Đảo điều kiện EQ trong condcheck (zero -> ~zero)",
        "location": "single_cycle_arm_ch7.sv (condcheck, dòng 228)",
        "target": "4'b0000: CondEx = zero;                  // EQ",
        "replacement": "4'b0000: CondEx = ~zero;                 // MUTANT: EQ inverted",
    },
]


def run_cmd(cmd, cwd, timeout=60):
    proc = subprocess.run(
        cmd,
        cwd=cwd,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
    )
    return proc.returncode, proc.stdout


def extract_first_fail_lines(text, limit=3):
    lines = []
    for raw in text.splitlines():
        s = raw.lstrip("# ").strip()
        if "[FAIL]" in s or "MISMATCH" in s or "Fatal:" in s:
            lines.append(s)
            if len(lines) >= limit:
                break
    return lines


def run_single_mutant(mut):
    mut_dir = os.path.join(TMP_BASE, mut["id"])
    if os.path.exists(mut_dir):
        shutil.rmtree(mut_dir)

    # Copy only project/ and testbench/ (avoid copying old work/ or results/)
    os.makedirs(mut_dir, exist_ok=True)
    shutil.copytree(os.path.join(SRC_CLASS_TEAM, "project"), os.path.join(mut_dir, "project"))
    shutil.copytree(
        os.path.join(SRC_CLASS_TEAM, "testbench"),
        os.path.join(mut_dir, "testbench"),
        ignore=shutil.ignore_patterns("results"),
    )
    os.makedirs(os.path.join(mut_dir, "testbench", "results", "waveforms"), exist_ok=True)

    # Apply single mutation in isolated copy
    rtl_path = os.path.join(mut_dir, "project", "single_cycle_arm_ch7.sv")
    with open(rtl_path, "r", encoding="utf-8") as f:
        rtl = f.read()
    count = rtl.count(mut["target"])
    if count != 1:
        raise RuntimeError(f"Expected 1 occurrence of target for {mut['id']}, found {count}")
    rtl = rtl.replace(mut["target"], mut["replacement"], 1)
    with open(rtl_path, "w", encoding="utf-8") as f:
        f.write(rtl)

    # Compile in mut_dir
    run_cmd(["vlib", "work"], cwd=mut_dir)
    rc_comp, out_comp = run_cmd(
        [
            "vlog", "-sv", "-work", "work",
            "project/single_cycle_arm_ch7.sv",
            "project/imem.sv",
            "project/dmem.sv",
            "project/top.sv",
            "testbench/testbench_arm_control.sv",
            "testbench/driver.sv",
            "testbench/monitor.sv",
            "testbench/reference_model.sv",
            "testbench/scoreboard.sv",
            "testbench/coverage.sv",
            "testbench/tb_top.sv",
        ],
        cwd=mut_dir,
    )
    if rc_comp != 0:
        raise RuntimeError(f"Compile failed for {mut['id']}:\n{out_comp}")

    # 1) Run testbench_arm_control
    _, out_ctrl = run_cmd(
        [
            "vsim", "-c", "-L", "../work", "../work.testbench_arm_control",
            "+AUTO_FINISH", "-do", "onbreak {resume}; run -all; quit -f",
        ],
        cwd=os.path.join(mut_dir, "project"),
    )
    m_unit = re.search(r"UNIT TEST SUMMARY:\s*PASS=(\d+)\s+FAIL=(\d+)", out_ctrl)
    unit_pass = int(m_unit.group(1)) if m_unit else -1
    unit_fail = int(m_unit.group(2)) if m_unit else -1
    unit_fails = extract_first_fail_lines(out_ctrl, limit=2)

    # 2) Run tb_top (7 suites)
    _, out_tb = run_cmd(
        [
            "vsim", "-c", "-lib", "work", "work.tb_top",
            "-do", "onbreak {resume}; run -all; quit -f",
        ],
        cwd=mut_dir,
    )
    sim_log_path = os.path.join(mut_dir, "testbench", "results", "simulation.log")
    sim_log = ""
    if os.path.isfile(sim_log_path):
        with open(sim_log_path, "r", encoding="utf-8", errors="replace") as f:
            sim_log = f.read()

    m_suites = re.search(r"TOTAL TEST SUITES:\s*(\d+)/(\d+)\s+PASSED", out_tb)
    m_checks = re.search(r"TOTAL CHECKS:\s*(\d+)\s+\(PASS=(\d+),\s*FAIL=(\d+)\)", out_tb)
    suites_passed = int(m_suites.group(1)) if m_suites else 0
    suites_total = int(m_suites.group(2)) if m_suites else 7
    checks_total = int(m_checks.group(1)) if m_checks else 0
    checks_pass = int(m_checks.group(2)) if m_checks else 0
    checks_fail = int(m_checks.group(3)) if m_checks else -1

    failed_suites = []
    for raw in out_tb.splitlines():
        m_fs = re.search(r"\[FAIL\]\s+(test_[a-z_]+):", raw)
        if m_fs and m_fs.group(1) not in failed_suites:
            failed_suites.append(m_fs.group(1))

    tb_fails = extract_first_fail_lines(sim_log + "\n" + out_tb, limit=3)
    detected = (unit_fail > 0) or (checks_fail > 0) or (suites_passed < suites_total)

    return {
        "id": mut["id"],
        "title": mut["title"],
        "location": mut["location"],
        "unit_pass": unit_pass,
        "unit_fail": unit_fail,
        "unit_fails": unit_fails,
        "suites_passed": suites_passed,
        "suites_total": suites_total,
        "checks_total": checks_total,
        "checks_pass": checks_pass,
        "checks_fail": checks_fail,
        "failed_suites": failed_suites,
        "tb_fails": tb_fails,
        "detected": detected,
    }


def main():
    os.makedirs(TMP_BASE, exist_ok=True)
    results = []
    try:
        for mut in MUTANTS:
            print(f"[mutation] Running {mut['id']}...")
            res = run_single_mutant(mut)
            results.append(res)
            status = "KILLED" if res["detected"] else "SURVIVED"
            print(
                f"  -> {status}: unit_fail={res['unit_fail']}, "
                f"tb_top={res['suites_passed']}/{res['suites_total']} passed, "
                f"checks_fail={res['checks_fail']}"
            )
    finally:
        if os.path.exists(TMP_BASE):
            shutil.rmtree(TMP_BASE, ignore_errors=True)

    killed_cnt = sum(1 for r in results if r["detected"])
    lines = [
        "=" * 76,
        "ARM SINGLE-CYCLE MUTATION TESTING SUMMARY (SLIDE 34 - MODELSIM VERIFIED)",
        "=" * 76,
        "",
    ]
    for r in results:
        lines.extend([
            f"[{r['id']}] {r['title']}",
            f"  Location       : {r['location']}",
            f"  Unit Test      : PASS={r['unit_pass']} FAIL={r['unit_fail']}",
            f"  Full CPU tb_top: {r['suites_passed']}/{r['suites_total']} suites passed | "
            f"Checks PASS={r['checks_pass']} FAIL={r['checks_fail']}",
            f"  Failed Suites  : {', '.join(r['failed_suites']) if r['failed_suites'] else 'None'}",
            f"  Verdict        : {'KILLED (DETECTED)' if r['detected'] else 'SURVIVED (MISSED)'}",
            "  Sample FAIL Logs:",
        ])
        for fl in (r["unit_fails"][:1] + r["tb_fails"][:2]):
            lines.append(f"    - {fl}")
        lines.append("")

    lines.extend([
        "=" * 76,
        f"MUTATION SCORE: {killed_cnt} / {len(results)} KILLED ({100.0 * killed_cnt / len(results):.1f}%)",
        "=" * 76,
    ])
    os.makedirs(os.path.dirname(OUT_SUMMARY), exist_ok=True)
    with open(OUT_SUMMARY, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print(f"[mutation] Summary written to {OUT_SUMMARY}")
    if killed_cnt != len(results):
        sys.exit(1)


if __name__ == "__main__":
    main()
