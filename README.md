# ARM Single-Cycle Processor — Design Verification Project

Dự án kiểm chứng thiết kế (**Design Verification**) cho bộ xử lý **ARM Single-Cycle 32-bit** (dựa trên *Digital Design and Computer Architecture – ARM Edition*, Chương 5–7), sử dụng **SystemVerilog**, **ModelSim Intel FPGA (10.5b / 20.1)** và hỗ trợ tổng hợp/mô phỏng trên **Intel Quartus Prime 20.1**.

- **Sinh viên thực hiện:** Nguyễn Đỗ Đức Anh (MSSV: `24020383`) — Trường Đại học Công nghệ, ĐHQGHN (UET)
- **Học phần:** Thiết kế số và Vi xử lý (`ELT3103 5`) — **GVHD:** TS. Vũ Quốc Tuấn

---

## 1. Tập lệnh hỗ trợ (7 nhóm lệnh cơ bản)

| Nhóm lệnh | Chức năng | Ghi chú phần cứng |
|---|---|---|
| `ADD` | Cộng hai toán hạng (Register / Immediate, hỗ trợ `S`-bit) | Cập nhật `N, Z, C, V` khi `S = 1` |
| `SUB` | Trừ hai toán hạng (Register / Immediate, hỗ trợ `S`-bit) | Dùng `SUBS` thay cho `CMP` |
| `AND` | Phép AND từng bit (Register / Immediate, hỗ trợ `S`-bit) | Chỉ cập nhật `N, Z` khi `S = 1` |
| `ORR` | Phép OR từng bit (Register / Immediate, hỗ trợ `S`-bit) | Chỉ cập nhật `N, Z` khi `S = 1` |
| `LDR` | Đọc word 32-bit từ Data Memory (`[Rn, #imm12]`) | `MemtoReg = 1`, `RegWrite = 1` |
| `STR` | Ghi word 32-bit ra Data Memory (`[Rn, #imm12]`) | `MemWrite = 1` tại `posedge clk` |
| `BEQ` / `B` | Rẽ nhánh có/không điều kiện (`B`, `BEQ`, `BNE`, `BGE`, `BLT`) | Đích nhảy `(PC + 8) + sign_ext(imm24 << 2)` |

---

## 2. Cấu trúc thư mục

```text
TKS_PROJECT/
├── ELT3103_5_TEAM12/                   # Thư mục chuẩn nộp bài cuối kỳ
│   ├── project/                        # RTL thiết kế (single_cycle_arm_ch7.sv, imem.sv, dmem.sv, top.sv, memfile.dat)
│   ├── testbench/                      # Môi trường kiểm chứng (Driver, Monitor, RefModel, Scoreboard, Coverage, Unit Tests)
│   │   ├── tests/                      # 7 bộ kịch bản kiểm thử (.asm, .dat, dmem_init.dat)
│   │   └── results/                    # Log PASS/FAIL, coverage_summary.txt, CSV & waveform (.wlf, .png)
│   ├── run.do                          # Script chạy tự động toàn bộ Unit Tests + 7 Test Suites trên ModelSim
│   └── NguyenDoDucAnh.pdf              # Báo cáo tổng kết đồ án (16 trang tiếng Việt kèm ảnh ModelSim GUI thật)
├── ARM_SingleCycle_Quartus/            # Project Intel Quartus Prime 20.1 độc lập (Cyclone V, SDC, VWF, NativeLink)
├── report_tools/                       # Công cụ chỉnh sửa thông tin cá nhân & tự động xuất PDF/ZIP + kiểm tra mã máy
│   ├── config.json                     # Cấu hình tên lớp, nhóm, họ tên SV, MSSV, GVHD
│   ├── generate_uet_report.py          # Tạo báo cáo NguyenDoDucAnh.pdf từ kết quả mô phỏng & ảnh ModelSim GUI thật
│   ├── generate_study_guide.py         # Tạo tài liệu ôn tập & giải thích mã Assembly từng dòng
│   ├── verify_asm.py                   # Trình giải mã & kiểm chứng mã máy độc lập bằng Python
│   └── rebuild_submission.ps1          # Tự động cập nhật PDF & đóng gói lại ELT3103_5_TEAM12.zip
├── NguyenDoDucAnh.pdf                  # Bản báo cáo đồ án PDF hoàn chỉnh
├── Tai_Lieu_On_Tap_ARM_Single_Cycle.pdf# Tài liệu hệ thống kiến thức, sơ đồ khối & giải thích 7 bộ test
└── project/                            # Đề bài, hướng dẫn ModelSim Tutorial & ảnh cấu trúc mẫu
```

---

## 3. Kiến trúc môi trường kiểm chứng

Môi trường được thiết kế bằng **SystemVerilog thuần** (100% tương thích ModelSim Starter Edition 10.5b & 20.1, không phụ thuộc `covergroup`/UVM):

1. **Unit Tests (`testbench_arm_control.sv`):** Kiểm tra độc lập `decoder`, `condcheck` (15 mã điều kiện ARM) và `controller`, sau đó chạy toàn bộ CPU với `memfile.dat` xác nhận `MEM[100] = 7`.
2. **System Verification (`tb_top.sv`):**
   - **Driver (`driver.sv`):** Tạo xung clock `10 ns`, điều khiển reset khởi động và xung reset giữa chừng, nạp ảnh chương trình/DMEM.
   - **Monitor (`monitor.sv`):** Lấy mẫu không xâm lấn tại `negedge clk`, giải mã mnemonic và xuất trace ra `waveform_data.csv`.
   - **Reference Model (`reference_model.sv`):** Mô hình phần mềm chuẩn độc lập cho `PC`, `RF[0..14]`, cờ `{N,Z,C,V}` và `DMEM[0..63]`.
   - **Scoreboard (`scoreboard.sv`):** So sánh tự động bằng `===` ở cả **pre-commit** (`negedge clk`), **post-commit** (`posedge clk + 1 ns`) và đối chiếu toàn bộ `RF`/`DMEM` cuối mỗi bài test.
   - **Coverage (`coverage.sv`):** Bộ đếm độ bao phủ chức năng 5 hạng mục (Instruction, Branch, Memory, Operand/Flags, Integration & Reset).

---

## 4. Kết quả kiểm chứng trên ModelSim 20.1

| Hạng mục kiểm chứng | Phạm vi | Kết quả |
|---|---|---|
| **Unit Tests (`testbench_arm_control`)** | `decoder`, `condcheck`, `controller` + `memfile.dat` | **120 / 120 PASS** (`FAIL = 0`), `MEM[100] = 7` |
| **1. `test_textbook`** | Chương trình mẫu Harris & Harris Figure 7.60 (19 chu kỳ) | **264 / 264 PASS** |
| **2. `test_add_sub`** | Số 0, bằng nhau, âm/dương, tràn `V = 1`, nhớ `C = 1` (31 chu kỳ) | **389 / 389 PASS** |
| **3. `test_logic`** | `AND`/`ORR` với `0x0`, `0xFFFFFFFF`, `0x55555555`/`0xAAAAAAAA`, 1-bit (28 chu kỳ) | **359 / 359 PASS** |
| **4. `test_memory`** | `LDR`/`STR` nhiều địa chỉ, ghi đè (`overwrite`) & đọc lại (`RAW`) (22 chu kỳ) | **299 / 299 PASS** |
| **5. `test_branch`** | `BEQ taken` & `not-taken`, `B`, `BGE`, `BLT`, vòng lặp lùi `BNE` (27 chu kỳ) | **339 / 339 PASS** |
| **6. `test_integration`** | Chương trình tích hợp đủ 7 nhóm lệnh phụ thuộc dữ liệu (19 chu kỳ) | **265 / 265 PASS** |
| **7. `test_reset_seq`** | Reset khởi động, chạy tuần tự, xung reset giữa chừng & chạy lại (24 chu kỳ) | **323 / 323 PASS** |
| **Tổng cộng (`tb_top`)** | **7 / 7 Suites** | **2.238 / 2.238 PASS (`0 FAILURES`)**, **Coverage 33 / 33 (100%)** |

### Kiểm chứng độ nhạy bắt lỗi (Mutation Testing — 3 / 3 KILLED)
Thực hiện trên bản sao cô lập qua `python report_tools/run_mutation_tests.py` (không sửa RTL gốc; log đầy đủ tại `ELT3103_5_TEAM12/testbench/results/mutation_test_summary.txt`):
- **`M1_SUB_AS_ADD`** (`SUB -> ADD`): Unit Test `FAIL=3`, `tb_top` `0/7 passed` (`2602` checks FAIL) → **KILLED**.
- **`M2_STR_NO_MEMW`** (`STR MemW = 0`): Unit Test `FAIL=2`, `tb_top` `0/7 passed` (`969` checks FAIL) → **KILLED**.
- **`M3_EQ_INVERTED`** (`EQ: zero -> ~zero`): Unit Test `FAIL=3`, `tb_top` `4/7 passed` (`737` checks FAIL tại `test_textbook, test_branch, test_integration`) → **KILLED**.

---

## 5. Hướng dẫn chạy nhanh

### Chạy mô phỏng ModelSim (tự động)
```powershell
cd ELT3103_5_TEAM12
vsim -c -do "do run.do; quit -f"
```
Hoặc mở ModelSim GUI, chuyển thư mục về `ELT3103_5_TEAM12/` rồi gõ `do run.do` trong cửa sổ **Transcript** để xem trực tiếp waveform.

### Mở & tổng hợp trên Intel Quartus Prime 20.1
1. Mở file `ARM_SingleCycle_Quartus/arm_single_cycle.qpf`.
2. Chạy **Processing → Start → Start Analysis & Synthesis** (`Ctrl+K`).
3. Xem sơ đồ mạch tại **Tools → Netlist Viewers → RTL Viewer**, hoặc mở `Waveform.vwf` chọn **Simulation → Run Functional Simulation**.

### Cập nhật thông tin cá nhân và tạo lại PDF / file ZIP nộp bài
Chỉnh sửa các trường trong `report_tools/config.json`, sau đó chạy:
```powershell
powershell -ExecutionPolicy Bypass -File report_tools\rebuild_submission.ps1
```
