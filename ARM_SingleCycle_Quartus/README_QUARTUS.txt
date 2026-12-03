================================================================================
HƯỚNG DẪN MỞ VÀ MÔ PHỎNG PROJECT BẰNG INTEL QUARTUS PRIME 20.1
Thư mục độc lập: D:\TKS_PROJECT\ARM_SingleCycle_Quartus
(Hoàn toàn tách biệt với thư mục nộp bài CLASS.TEAM)
================================================================================

1. CẤU HÌNH ĐÃ THIẾT LẬP TRONG PROJECT
--------------------------------------------------------------------------------
- Project File       : arm_single_cycle.qpf
- Settings File      : arm_single_cycle.qsf
- Device             : Cyclone V (5CSEMA5F31C6 - DE1-SoC)
- Top-Level Entity   : top (rtl/top.sv)
- RTL Sources        : rtl/single_cycle_arm_ch7.sv, rtl/imem.sv, rtl/dmem.sv, rtl/top.sv
- Timing Constraint  : arm_single_cycle.sdc (clock 10 ns / 100 MHz)
- Simulation Tool    : ModelSim-Altera (SystemVerilog) qua NativeLink
- Active Testbench   : testbench_arm_control (tb/testbench_arm_control.sv)
- University VWF     : Waveform.vwf (chu kỳ clock 10 ns, reset 20 ns đầu, 250 ns tổng)

2. MỞ PROJECT VÀ BIÊN DỊCH MẠCH TRONG QUARTUS
--------------------------------------------------------------------------------
Bước 1: Mở Intel Quartus Prime 20.1 Lite Edition.
Bước 2: Chọn File -> Open Project... -> chọn file:
        D:\TKS_PROJECT\ARM_SingleCycle_Quartus\arm_single_cycle.qpf
Bước 3: Chạy biên dịch mạch:
        - Để mô phỏng mạch nhanh (khuyên dùng): chọn
          Processing -> Start -> Start Analysis & Synthesis (Ctrl+K)
          (~35-40 giây, đủ để xem RTL Viewer, chạy Waveform.vwf và NativeLink RTL Simulation).
        - Nếu cần nạp xuống kit FPGA DE1-SoC hoặc phân tích timing đầy đủ:
          bấm Processing -> Start Compilation (Ctrl+L) (Fitter sẽ mất vài phút do
          dmem 64x32 và regfile 15x32 đọc tổ hợp tổng hợp thành ~2.307 thanh ghi).
Bước 4: Để xem sơ đồ khối / sơ đồ mạch phần cứng sau tổng hợp:
        Tools -> Netlist Viewers -> RTL Viewer (hoặc Technology Map Viewer).

3. CHẠY MÔ PHỎNG TRỰC TIẾP TỪ QUARTUS (NATIVELINK -> MODELSIM)
--------------------------------------------------------------------------------
(Chỉ cần làm 1 lần nếu máy chưa khai báo đường dẫn ModelSim trong Quartus):
  - Vào Tools -> Options -> General -> EDA Tool Options
  - Mục "ModelSim-Altera": trỏ tới
    C:\intelFPGA_lite\20.1\modelsim_ase\win32aloem

Sau đó:
  - Vào Tools -> Run Simulation Tool -> RTL Simulation.
  - Quartus sẽ tự mở ModelSim, biên dịch RTL + testbench_arm_control.sv và chạy
    120 unit checks cùng chương trình memfile.dat (kiểm tra MEM[100] = 7).
  - Lưu ý: memfile.dat đã được đặt sẵn ở cả thư mục gốc và simulation\modelsim\
    nên ModelSim tìm thấy ngay khi chạy NativeLink.

4. CHẠY MÔ PHỎNG DẠNG SÓNG BẰNG UNIVERSITY PROGRAM VWF
--------------------------------------------------------------------------------
  - Trước tiên đảm bảo đã chạy ít nhất Analysis & Synthesis (Processing -> Start ->
    Start Analysis & Synthesis).
  - Vào File -> Open... -> chọn Waveform.vwf.
  - Trong cửa sổ Simulation Waveform Editor:
    chọn Simulation -> Run Functional Simulation.
  - Để lưu ý: file Waveform.vwf cấp xung clk = 10 ns, reset = 1 trong 20 ns đầu
    và chạy 250 ns, quan sát trực tiếp MemWrite, DataAdr[31:0] (sẽ thấy 0x60 = 96
    và 0x64 = 100), WriteData[31:0] (giá trị 0x00000007).

5. CHẠY TOÀN BỘ 7 BỘ TEST VERIFICATION TRONG MODELSIM
--------------------------------------------------------------------------------
  - Mở ModelSim tại D:\TKS_PROJECT\ARM_SingleCycle_Quartus (hoặc Terminal):
      vsim -c -do "do run_modelsim.do; quit -f"
    hoặc trong ModelSim GUI Transcript:
      cd D:/TKS_PROJECT/ARM_SingleCycle_Quartus
      do run_modelsim.do
  - Kết quả được lưu trong thư mục sim_results\.
================================================================================
