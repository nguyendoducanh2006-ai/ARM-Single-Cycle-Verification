================================================================================
HƯỚNG DẪN CHẠY MÔI TRƯỜNG KIỂM CHỨNG ARM SINGLE-CYCLE (MODELSIM)
================================================================================

Công cụ hỗ trợ:
  - ModelSim Intel FPGA Starter Edition 10.5b
  - ModelSim Intel FPGA Starter Edition 2020.1
  (Sử dụng SystemVerilog thuần, không dùng covergroup, UVM, randomize() hay SVA property)

--------------------------------------------------------------------------------
1. CHẾ ĐỘ BATCH MODE (KHUYÊN DÙNG ĐỂ KIỂM CHỨNG TỰ ĐỘNG)
--------------------------------------------------------------------------------
Mở terminal (PowerShell / CMD) tại thư mục nộp bài:
    cd <duong-dan>\ELT3103_5_TEAM12

Chạy lệnh:
    vsim -c -do "do run.do; quit -f"

Một lệnh duy nhất này sẽ tự động thực hiện:
  1) Xóa và tạo lại thư viện `work`.
  2) Biên dịch toàn bộ các tệp RTL trong `project/` và testbench trong `testbench/`.
  3) Chạy `work.testbench_arm_control +AUTO_FINISH` (120 phép kiểm tra unit test +
     kiểm tra chương trình giáo trình MEM[100] = 7) và lưu `control_unit.wlf`.
  4) Chạy `work.tb_top` qua toàn bộ 7 bộ kịch bản kiểm thử (với đối chiếu từng
     chu kỳ giữa DUT và Reference Model qua Scoreboard, kèm thống kê Functional Coverage).
  5) Xuất toàn bộ kết quả vào thư mục `testbench/results/`.

--------------------------------------------------------------------------------
2. CHẾ ĐỘ GUI MODE (XEM DẠNG SÓNG WAVEFORM TRỰC QUAN)
--------------------------------------------------------------------------------
  1) Mở phần mềm ModelSim Intel FPGA Starter Edition.
  2) Chọn File -> Change Directory -> trỏ tới thư mục `<duong-dan>\ELT3103_5_TEAM12`
     (hoặc gõ trong cửa sổ Transcript: `do <duong-dan>/ELT3103_5_TEAM12/run.do`).
  3) Ở chế độ GUI, `run.do` tự động chia sẵn các nhóm tín hiệu trên cửa sổ Wave
     (Clock_Reset, PC_Instr, Control, ALU, RegWrite, Memory) và giữ nguyên phiên
     mô phỏng sau khi chạy xong để bạn phóng to và kiểm tra waveform `vsim.wlf`.

Để mở lại waveform đã lưu sau này mà không cần chạy lại mô phỏng:
    vsim -view testbench/results/waveforms/vsim.wlf

--------------------------------------------------------------------------------
3. CÁC TỆP KẾT QUẢ ĐƯỢC SINH RA
--------------------------------------------------------------------------------
  testbench/results/simulation_transcript.txt  Toàn bộ log console của ModelSim
  testbench/results/simulation.log             Log Scoreboard PASS/FAIL & kiểm tra từng chu kỳ
  testbench/results/coverage_summary.txt       Báo cáo độ bao phủ kiểm thử (5 hạng mục)
  testbench/results/waveform_data.csv          Dữ liệu tín hiệu từng chu kỳ (định dạng CSV)
  testbench/results/waveforms/vsim.wlf         Cơ sở dữ liệu waveform của 7 bộ test (tb_top)
  testbench/results/waveforms/control_unit.wlf Cơ sở dữ liệu waveform của unit test
================================================================================
