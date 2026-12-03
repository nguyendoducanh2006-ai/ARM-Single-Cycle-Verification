================================================================================
KIẾN TRÚC MÔI TRƯỜNG KIỂM CHỨNG BỘ XỬ LÝ ARM SINGLE-CYCLE
================================================================================

1. TỔNG QUAN
--------------------------------------------------------------------------------
Môi trường kiểm chứng này đánh giá bộ xử lý ARM Single-Cycle 32-bit trong
`project/single_cycle_arm_ch7.sv` (`top` -> `arm`, `imem`, `dmem`), hỗ trợ
tập con 7 nhóm lệnh cơ bản: ADD, SUB, AND, ORR, LDR, STR và B / B<cond>.

Do ModelSim Intel FPGA Starter Edition (10.5b / 2020.1) không cấp phép UVM,
hàm sinh ngẫu nhiên ràng buộc `randomize()`, `covergroup` hay SVA `property`,
testbench được xây dựng bằng các thành phần SystemVerilog thuần, module hóa rõ
ràng theo kiến trúc Driver - Monitor - Reference Model - Scoreboard - Coverage
nhưng vẫn đạt độ chặt chẽ tự kiểm tra (self-checking) tương đương.

2. CẤU TRÚC THƯ MỤC
--------------------------------------------------------------------------------
ELT3103_5_TEAM12/
  run.do                         Script biên dịch & chạy mô phỏng tổng (unit + full suites)
  project/                       Mã nguồn RTL và memfile.dat theo giáo trình
    single_cycle_arm_ch7.sv      CPU ARM (arm, controller, decoder, condlogic,
                                 condcheck, datapath, alu, regfile, extend, ...)
    imem.sv                      Bộ nhớ lệnh 64 x 32-bit
    dmem.sv                      Bộ nhớ dữ liệu 64 x 32-bit
    top.sv                       Module đỉnh kết nối CPU + IMEM + DMEM
    memfile.dat                  Chương trình chuẩn trong sách (Figure 7.60)
  testbench/
    testbench_arm_control.sv     Unit test (decoder, condcheck, controller)
                                 + bài test tích hợp giáo trình MEM[100] = 7
    driver.sv                    Tạo clock (10 ns), reset, nạp IMEM/DMEM/RF
                                 và tạo xung reset phần cứng giữa lúc đang chạy
    monitor.sv                   Quan sát không xâm lấn tại cạnh xuống clock, giải
                                 mã mnemonic và xuất `waveform_data.csv`
    reference_model.sv           Mô hình phần mềm chuẩn (Golden Model) độc lập theo ISA
    scoreboard.sv                Tự động so sánh pre-commit, post-commit, reset và
                                 toàn bộ RF[0..14] / DMEM[0..63] cuối mỗi bài test
    coverage.sv                  Bộ theo dõi Functional Coverage 5 hạng mục (SV thuần)
    tb_top.sv                    Module điều phối chạy tuần tự đủ 7 bộ test suite
    tests/                       7 bộ test có cấu trúc (program.dat, .asm và
                                 dmem_init.dat khi cần dữ liệu biên)
    results/                     Log mô phỏng, transcript, coverage và waveforms

3. KIẾN TRÚC KIỂM CHỨNG & QUY ƯỚC ĐỊNH THỜI
--------------------------------------------------------------------------------
Chu kỳ Clock: 10 ns (cạnh lên tại 5, 15, 25... ns; cạnh xuống tại 10, 20, 30... ns).
Nhả Reset: Ngắt reset sau cạnh lên 2 ns (nằm giữa hai cạnh lên), đảm bảo mạch
tổ hợp ổn định hoàn toàn trước cạnh xuống hoạt động đầu tiên.

Trong mỗi chu kỳ hoạt động (`!reset`):
  1) Tại cạnh xuống `negedge clk` (+1 ns):
     - `monitor` lấy mẫu PC, Instr, SrcA, SrcB, ALUResult, ALUFlags, cờ CPSR
       Flags, CondEx, RegWrite, Rd, Result, MemWrite, DataAdr, WriteData,
       ReadData và PCSrc, ghi một dòng vào `testbench/results/waveform_data.csv`.
     - `reference_model.predict_cycle(Instr)` giải mã độc lập và tính toán các
       tín hiệu tổ hợp kỳ vọng cùng trạng thái kiến trúc kế tiếp (`exp_PCNext`,
       `exp_FlagsNext`, `exp_Result`, `exp_WriteData`, v.v.).
     - `scoreboard.check_pre_commit()` đối chiếu đầu ra tổ hợp của DUT với dự
       đoán của Reference Model bằng toán tử so sánh nghiêm ngặt `===`.
     - `coverage.sample_cycle()` ghi nhận lượt phủ lệnh, nhánh, bộ nhớ và toán hạng.
  2) Tại cạnh lên `posedge clk` (+1 ns):
     - DUT chốt trạng thái (`PC`, `Flags`, `rf[Rd]`, `dmem.RAM[addr]`).
     - `reference_model.commit_cycle()` cập nhật trạng thái chuẩn của Golden Model.
     - `scoreboard.check_post_commit()` kiểm tra `PC`, `Flags`, thanh ghi đích và
       ô nhớ Data Memory vừa ghi giữa DUT và Reference Model.
  3) Kết thúc bài test (khi chạm mốc sentinel hoàn thành của bộ test):
     - `scoreboard.check_end_of_test()` đối chiếu TOÀN BỘ 15 thanh ghi (`R0..R14`)
       và TOÀN BỘ 64 từ nhớ (`DMEM[0..63]`) giữa DUT và Reference Model.

4. DANH SÁCH 7 BỘ KỊCH BẢN KIỂM THỬ (TEST SUITES)
--------------------------------------------------------------------------------
  1) test_textbook    Chương trình mẫu giáo trình (memfile.dat); sentinel MEM[100] == 7
  2) test_add_sub     ADD/SUB/ADDS/SUBS, tràn có dấu (V=1), cờ nhớ (C=1), toán hạng
                      bằng nhau/bằng 0/số âm/giá trị biên; sentinel MEM[252] = 0xA1
  3) test_logic       AND/ORR/ANDS/ORRS, mẫu bit toàn 0, toàn 1, xen kẽ 0x55555555/
                      0xAAAAAAAA, chỉ một toán hạng có bit 1; sentinel MEM[252] = 0xA2
  4) test_memory      LDR/STR tại nhiều địa chỉ, dữ liệu 0 & khác 0, ghi đè cùng
                      địa chỉ, đọc lại sau khi ghi (RAW); sentinel MEM[252] = 0xA3
  5) test_branch      BEQ taken & not-taken, vòng lặp nhảy lùi, B không điều kiện,
                      BNE/BGE/BLT, ghi trực tiếp vào PC (Rd=R15); sentinel MEM[252] = 0xA4
  6) test_integration Chương trình tích hợp đủ 7 loại lệnh có phụ thuộc dữ liệu
                      liên tiếp, ghi/đọc memory và cả hai nhánh BEQ; MEM[252] = 0xA5
  7) test_reset_seq   Kiểm tra reset khởi động -> chạy 6 chu kỳ -> phát xung reset
                      giữa chừng (giữ RF/DMEM, đưa PC/Flags về 0) -> chạy lại hoàn chỉnh;
                      sentinel MEM[252] = 0xA6

5. LƯU Ý VỀ PHẦN CỨNG & ĐẶC TẢ ĐÃ GHI NHẬN
--------------------------------------------------------------------------------
  - Khối `regfile` trong `single_cycle_arm_ch7.sv` không có tín hiệu reset phần
    cứng; do đó mọi chương trình đều khởi tạo `R0 = 0` bằng `SUB R0, R15, R15`
    (`0xE04F000F`).
  - Khối `decoder` xuất `MemtoReg = 1'b1` cho lệnh `STR` (`10'b1001110100`); đây
    là giá trị không quan tâm (don't-care) ở phần cứng vì `RegW = 0` đã khóa ghi
    thanh ghi.
  - Khối `extend` mở rộng không dấu `Instr[7:0]` cho immediate của lệnh xử lý
    dữ liệu (0..255, không hỗ trợ xoay bit) và `Instr[11:0]` cho độ dời dương
    của lệnh truy cập bộ nhớ.
================================================================================
