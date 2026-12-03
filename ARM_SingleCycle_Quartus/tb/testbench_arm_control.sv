`timescale 1ns/1ps
// Self-checking testbench for ARM Single-Cycle control unit (decoder, condcheck,
// controller) and full CPU execution of memfile.dat.
// Compatible with ModelSim 10.5b and 20.1 (`vlog -sv`).
module testbench_arm_control;
    // Clock & reset
    logic        clk   = 1'b0;
    logic        reset = 1'b1;

    // Top-level DUT outputs
    logic [31:0] WriteData;
    logic [31:0] DataAdr;
    logic        MemWrite;

    // Decoder unit-test signals
    logic [1:0]  dec_Op;
    logic [5:0]  dec_Funct;
    logic [3:0]  dec_Rd;
    logic [1:0]  dec_FlagW;
    logic        dec_PCS;
    logic        dec_RegW;
    logic        dec_MemW;
    logic        dec_MemtoReg;
    logic        dec_ALUSrc;
    logic [1:0]  dec_ImmSrc;
    logic [1:0]  dec_RegSrc;
    logic [1:0]  dec_ALUControl;

    // Condition-checker unit-test signals
    logic [3:0]  cc_Cond;
    logic [3:0]  cc_Flags;
    logic        cc_CondEx;

    // Controller unit-test signals
    logic [31:12] ctrl_Instr;
    logic [3:0]   ctrl_ALUFlags;
    logic [1:0]   ctrl_RegSrc;
    logic         ctrl_RegWrite;
    logic [1:0]   ctrl_ImmSrc;
    logic         ctrl_ALUSrc;
    logic [1:0]   ctrl_ALUControl;
    logic         ctrl_MemWrite;
    logic         ctrl_MemtoReg;
    logic         ctrl_PCSrc;

    // Scoreboard counters and store tracking
    integer unit_pass     = 0;
    integer unit_fail     = 0;
    integer store_count   = 0;
    bit     saw_store_96  = 1'b0;
    bit     saw_store_100 = 1'b0;

    // -------------------------------------------------------------------------
    // DUT & Unit-Under-Test instantiations
    // -------------------------------------------------------------------------
    top dut (
        .clk(clk),
        .reset(reset),
        .WriteData(WriteData),
        .DataAdr(DataAdr),
        .MemWrite(MemWrite)
    );

    decoder dec_test (
        .Op(dec_Op),
        .Funct(dec_Funct),
        .Rd(dec_Rd),
        .FlagW(dec_FlagW),
        .PCS(dec_PCS),
        .RegW(dec_RegW),
        .MemW(dec_MemW),
        .MemtoReg(dec_MemtoReg),
        .ALUSrc(dec_ALUSrc),
        .ImmSrc(dec_ImmSrc),
        .RegSrc(dec_RegSrc),
        .ALUControl(dec_ALUControl)
    );

    condcheck cc_test (
        .Cond(cc_Cond),
        .Flags(cc_Flags),
        .CondEx(cc_CondEx)
    );

    controller ctrl_test (
        .clk(clk),
        .reset(reset),
        .Instr(ctrl_Instr),
        .ALUFlags(ctrl_ALUFlags),
        .RegSrc(ctrl_RegSrc),
        .RegWrite(ctrl_RegWrite),
        .ImmSrc(ctrl_ImmSrc),
        .ALUSrc(ctrl_ALUSrc),
        .ALUControl(ctrl_ALUControl),
        .MemWrite(ctrl_MemWrite),
        .MemtoReg(ctrl_MemtoReg),
        .PCSrc(ctrl_PCSrc)
    );

    // -------------------------------------------------------------------------
    // Clock generation (10 ns / 100 MHz) & Reset release at #22
    // -------------------------------------------------------------------------
    always #5 clk = ~clk;

    initial begin : CPU_RESET
        #22 reset = 1'b0;
    end

    // -------------------------------------------------------------------------
    // Self-checking comparison tasks using === (catches X/Z)
    // -------------------------------------------------------------------------
    task automatic check1(
        input string label,
        input logic  actual,
        input logic  expected
    );
        if (actual === expected) begin
            $display("[PASS] %s actual=%0b expected=%0b", label, actual, expected);
            unit_pass = unit_pass + 1;
        end else begin
            $display("[FAIL] %s actual=%0b expected=%0b", label, actual, expected);
            unit_fail = unit_fail + 1;
        end
    endtask

    task automatic check2(
        input string      label,
        input logic [1:0] actual,
        input logic [1:0] expected
    );
        if (actual === expected) begin
            $display("[PASS] %s actual=%02b expected=%02b", label, actual, expected);
            unit_pass = unit_pass + 1;
        end else begin
            $display("[FAIL] %s actual=%02b expected=%02b", label, actual, expected);
            unit_fail = unit_fail + 1;
        end
    endtask

    task automatic check4(
        input string      label,
        input logic [3:0] actual,
        input logic [3:0] expected
    );
        if (actual === expected) begin
            $display("[PASS] %s actual=%04b expected=%04b", label, actual, expected);
            unit_pass = unit_pass + 1;
        end else begin
            $display("[FAIL] %s actual=%04b expected=%04b", label, actual, expected);
            unit_fail = unit_fail + 1;
        end
    endtask

    // -------------------------------------------------------------------------
    // Unit-test helper tasks
    // -------------------------------------------------------------------------
    task automatic test_decoder_dp(
        input string      name,
        input logic [5:0] funct,
        input logic [1:0] expected_alu,
        input logic [1:0] expected_flagw
    );
        dec_Op    = 2'b00;
        dec_Funct = funct;
        dec_Rd    = 4'd2;
        #1;
        check2($sformatf("%s ALUControl", name), dec_ALUControl, expected_alu);
        check2($sformatf("%s FlagW", name),      dec_FlagW,      expected_flagw);
        check1($sformatf("%s RegW", name),       dec_RegW,       1'b1);
        check1($sformatf("%s MemW", name),       dec_MemW,       1'b0);
        check1($sformatf("%s ALUSrc", name),     dec_ALUSrc,     funct[5]);
    endtask

    task automatic test_condition(
        input logic [3:0] cond,
        input logic [3:0] flags,
        input logic       expected,
        input string      cond_name
    );
        cc_Cond  = cond;
        cc_Flags = flags;
        #1;
        check1($sformatf("CondCheck %s Flags=%04b", cond_name, flags), cc_CondEx, expected);
    endtask

    // -------------------------------------------------------------------------
    // Unit tests: Decoder, Condition Checker, Controller
    // -------------------------------------------------------------------------
    initial begin : UNIT_TESTS
        dec_Op        = 2'b00;
        dec_Funct     = 6'b000000;
        dec_Rd        = 4'd0;
        cc_Cond       = 4'hE;
        cc_Flags      = 4'b0000;
        ctrl_Instr    = 20'hE2802;
        ctrl_ALUFlags = 4'b0000;

        $display("ARM DECODER / CONTROL UNIT UNIT TESTS");

        // 1. Decoder Data Processing: 11 vectors x 5 checks = 55 checks
        test_decoder_dp("ADD immediate",  6'b101000, 2'b00, 2'b00);
        test_decoder_dp("SUB immediate",  6'b100100, 2'b01, 2'b00);
        test_decoder_dp("AND immediate",  6'b100000, 2'b10, 2'b00);
        test_decoder_dp("ORR immediate",  6'b111000, 2'b11, 2'b00);
        test_decoder_dp("ADD register",   6'b001000, 2'b00, 2'b00);
        test_decoder_dp("SUB register",   6'b000100, 2'b01, 2'b00);
        test_decoder_dp("AND register",   6'b000000, 2'b10, 2'b00);
        test_decoder_dp("ORR register",   6'b011000, 2'b11, 2'b00);
        test_decoder_dp("ADD with S bit", 6'b101001, 2'b00, 2'b11);
        test_decoder_dp("SUB with S bit", 6'b100101, 2'b01, 2'b11);
        test_decoder_dp("AND with S bit", 6'b100001, 2'b10, 2'b10);

        // 2. Decoder LDR, STR, B, and DP with Rd=15 (17 checks)
        // LDR (Op=01, Funct[0]=1) -> 6 checks
        dec_Op    = 2'b01;
        dec_Funct = 6'b011001;
        dec_Rd    = 4'd2;
        #1;
        check2("LDR RegSrc",   dec_RegSrc,   2'b00);
        check2("LDR ImmSrc",   dec_ImmSrc,   2'b01);
        check1("LDR ALUSrc",   dec_ALUSrc,   1'b1);
        check1("LDR MemtoReg", dec_MemtoReg, 1'b1);
        check1("LDR RegW",     dec_RegW,     1'b1);
        check1("LDR MemW",     dec_MemW,     1'b0);

        // STR (Op=01, Funct[0]=0) -> 6 checks
        // Verified textbook HDL vs Tutorial slide discrepancy:
        // In single_cycle_arm_ch7.sv line 137 (and Harris & Harris book.pdf p.472),
        // STR sets controls = 10'b1001110100, so MemtoReg = 1'b1 (architecturally
        // don't-care because RegW = 0 disables register writeback). Tutorial slide 15
        // visually wrote MemtoReg = 0, whereas the verified RTL drives MemtoReg = 1'b1.
        dec_Op    = 2'b01;
        dec_Funct = 6'b011000;
        dec_Rd    = 4'd2;
        #1;
        check2("STR RegSrc",   dec_RegSrc,   2'b10);
        check2("STR ImmSrc",   dec_ImmSrc,   2'b01);
        check1("STR ALUSrc",   dec_ALUSrc,   1'b1);
        check1("STR MemtoReg", dec_MemtoReg, 1'b1);
        check1("STR RegW",     dec_RegW,     1'b0);
        check1("STR MemW",     dec_MemW,     1'b1);

        // B (Op=10) -> 4 checks
        dec_Op    = 2'b10;
        dec_Funct = 6'b000000;
        dec_Rd    = 4'd0;
        #1;
        check2("B RegSrc", dec_RegSrc, 2'b01);
        check2("B ImmSrc", dec_ImmSrc, 2'b10);
        check1("B PCS",    dec_PCS,    1'b1);
        check1("B RegW",   dec_RegW,   1'b0);

        // DP with Rd=15 (R15 = PC write) -> 1 check
        dec_Op    = 2'b00;
        dec_Funct = 6'b101000;
        dec_Rd    = 4'd15;
        #1;
        check1("DP Rd=15 PCS", dec_PCS, 1'b1);

        // 3. Condition checker tests:
        // 15 codes under Flags = 4'b0100 (N=0, Z=1, C=0, V=0)
        test_condition(4'h0, 4'b0100, 1'b1, "EQ");
        test_condition(4'h1, 4'b0100, 1'b0, "NE");
        test_condition(4'h2, 4'b0100, 1'b0, "CS");
        test_condition(4'h3, 4'b0100, 1'b1, "CC");
        test_condition(4'h4, 4'b0100, 1'b0, "MI");
        test_condition(4'h5, 4'b0100, 1'b1, "PL");
        test_condition(4'h6, 4'b0100, 1'b0, "VS");
        test_condition(4'h7, 4'b0100, 1'b1, "VC");
        test_condition(4'h8, 4'b0100, 1'b0, "HI");
        test_condition(4'h9, 4'b0100, 1'b1, "LS");
        test_condition(4'hA, 4'b0100, 1'b1, "GE");
        test_condition(4'hB, 4'b0100, 1'b0, "LT");
        test_condition(4'hC, 4'b0100, 1'b0, "GT");
        test_condition(4'hD, 4'b0100, 1'b1, "LE");
        test_condition(4'hE, 4'b0100, 1'b1, "AL");

        // 11 codes under Flags = 4'b0010 (N=0, Z=0, C=1, V=0)
        test_condition(4'h0, 4'b0010, 1'b0, "EQ");
        test_condition(4'h1, 4'b0010, 1'b1, "NE");
        test_condition(4'h2, 4'b0010, 1'b1, "CS");
        test_condition(4'h3, 4'b0010, 1'b0, "CC");
        test_condition(4'h8, 4'b0010, 1'b1, "HI");
        test_condition(4'h9, 4'b0010, 1'b0, "LS");
        test_condition(4'hA, 4'b0010, 1'b1, "GE");
        test_condition(4'hB, 4'b0010, 1'b0, "LT");
        test_condition(4'hC, 4'b0010, 1'b1, "GT");
        test_condition(4'hD, 4'b0010, 1'b0, "LE");
        test_condition(4'hE, 4'b0010, 1'b1, "AL");

        // Additional N=1, V=1 checks under Flags = 4'b1001 (N=1, Z=0, C=0, V=1)
        test_condition(4'h4, 4'b1001, 1'b1, "MI");
        test_condition(4'h5, 4'b1001, 1'b0, "PL");
        test_condition(4'h6, 4'b1001, 1'b1, "VS");
        test_condition(4'h7, 4'b1001, 1'b0, "VC");
        test_condition(4'hA, 4'b1001, 1'b1, "GE");
        test_condition(4'hB, 4'b1001, 1'b0, "LT");
        test_condition(4'hC, 4'b1001, 1'b1, "GT");
        test_condition(4'hD, 4'b1001, 1'b0, "LE");

        // 4. Controller tests with 6 real instructions (14 checks)
        // Note: ctrl_test.cl.Flags was cleared to 4'b0000 (Z=0) during reset
        // and no prior S=1 instruction has updated Flags.
        // E2802005: ADD R2, R0, #5 -> 5 checks
        ctrl_Instr    = 20'hE2802;
        ctrl_ALUFlags = 4'b0000;
        #1;
        check1("Ctrl ADD RegWrite",   ctrl_RegWrite,   1'b1);
        check1("Ctrl ADD MemWrite",   ctrl_MemWrite,   1'b0);
        check1("Ctrl ADD ALUSrc",     ctrl_ALUSrc,     1'b1);
        check1("Ctrl ADD MemtoReg",   ctrl_MemtoReg,   1'b0);
        check2("Ctrl ADD ALUControl", ctrl_ALUControl, 2'b00);

        // E5902000: LDR R2, [R0] -> 3 checks
        ctrl_Instr = 20'hE5902;
        #1;
        check1("Ctrl LDR RegWrite", ctrl_RegWrite, 1'b1);
        check1("Ctrl LDR MemWrite", ctrl_MemWrite, 1'b0);
        check1("Ctrl LDR MemtoReg", ctrl_MemtoReg, 1'b1);

        // E5802000: STR R2, [R0] -> 2 checks
        ctrl_Instr = 20'hE5802;
        #1;
        check1("Ctrl STR RegWrite", ctrl_RegWrite, 1'b0);
        check1("Ctrl STR MemWrite", ctrl_MemWrite, 1'b1);

        // EA000000: B -> 2 checks
        ctrl_Instr = 20'hEA000;
        #1;
        check1("Ctrl B PCSrc",    ctrl_PCSrc,    1'b1);
        check1("Ctrl B RegWrite", ctrl_RegWrite, 1'b0);

        // 02802005: ADDEQ R2, R0, #5 with Z=0 (blocked) -> 1 check
        ctrl_Instr = 20'h02802;
        #1;
        check1("Ctrl ADDEQ (Z=0) RegWrite", ctrl_RegWrite, 1'b0);

        // 12802005: ADDNE R2, R0, #5 with Z=0 (allowed) -> 1 check
        ctrl_Instr = 20'h12802;
        #1;
        check1("Ctrl ADDNE (Z=0) RegWrite", ctrl_RegWrite, 1'b1);

        $display("UNIT TEST SUMMARY: PASS=%0d FAIL=%0d", unit_pass, unit_fail);
        if (unit_fail == 0) begin
            $display("All decoder, condition-checker and controller tests passed.");
        end else begin
            $fatal(1, "Unit tests failed with %0d failures.", unit_fail);
        end
    end

    // -------------------------------------------------------------------------
    // Full CPU trace & memory-store checker
    // -------------------------------------------------------------------------
    always @(negedge clk) begin : CPU_TRACE
        if (!reset) begin
            $display("[CPU] t=%0t PC=%08h Instr=%08h ALU=%08h RegWrite=%0b MemWrite=%0b",
                     $time, dut.PC, dut.Instr, DataAdr, dut.arm.RegWrite, MemWrite);
        end
    end

    always @(negedge clk) begin : CHECK_CPU_STORES
        if (!reset && MemWrite) begin
            store_count = store_count + 1;
            $display("[STORE] address=%0d (0x%08h), data=%0d (0x%08h)",
                     DataAdr, DataAdr, WriteData, WriteData);
            if (DataAdr === 32'd96) begin
                saw_store_96 = 1'b1;
            end else if (DataAdr === 32'd100) begin
                if (WriteData === 32'd7) begin
                    saw_store_100 = 1'b1;
                    $display("[PASS] FULL CPU PROGRAM: MEM[100] = 7");
                    if ($test$plusargs("AUTO_FINISH"))
                        $finish;
                    else
                        $stop;
                end else begin
                    $display("[FAIL] Incorrect final memory value at address 100: got %0d (expected 7)",
                             WriteData);
                    $fatal(1, "Full CPU program failed final memory check");
                end
            end else begin
                $display("[FAIL] Unexpected store at address %0d (0x%08h), data=%0d",
                         DataAdr, DataAdr, WriteData);
                $fatal(1, "Unexpected memory store during full CPU program");
            end
        end
    end

    // -------------------------------------------------------------------------
    // Timeout watchdog (3000 ns)
    // -------------------------------------------------------------------------
    initial begin : TIMEOUT
        #3000;
        $display("[FAIL] CPU program timeout. PC=%08h", dut.PC);
        $fatal(1, "CPU program did not complete within 3000 ns");
    end
endmodule
