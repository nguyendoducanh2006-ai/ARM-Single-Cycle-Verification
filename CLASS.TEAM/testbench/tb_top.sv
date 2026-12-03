`timescale 1ns/1ps
// ============================================================================
// tb_top.sv - Top-level SystemVerilog Verification Environment
// Sequentially executes all 7 test suites with Reference Model, Scoreboard,
// Monitor (waveform CSV), and Functional Coverage reporting.
// Compatible with ModelSim Intel FPGA Starter Edition 10.5b & 2020.1
// ============================================================================

module tb_top;

    // DUT interface signals
    logic        clk;
    logic        reset;
    logic [31:0] WriteData;
    logic [31:0] DataAdr;
    logic        MemWrite;

    // Instantiate DUT
    top dut (
        .clk       (clk),
        .reset     (reset),
        .WriteData (WriteData),
        .DataAdr   (DataAdr),
        .MemWrite  (MemWrite)
    );

    // Instantiate verification components
    driver          drv (.clk(clk), .reset(reset));
    monitor         mon (.clk(clk), .reset(reset));
    reference_model ref_mod ();
    scoreboard      sb ();
    coverage        cov ();

    // Suite tracking
    int suites_passed;
    int suites_total;

    // Helper: snapshot DUT architectural RF and DMEM into [0:N] arrays
    task automatic snapshot_dut_state(
        output logic [31:0] rf_snap   [0:14],
        output logic [31:0] dmem_snap [0:63]
    );
        int i;
        begin
            for (i = 0; i < 15; i = i + 1) begin
                rf_snap[i] = dut.arm.dp.rf.rf[i];
            end
            for (i = 0; i < 64; i = i + 1) begin
                dmem_snap[i] = dut.dmem.RAM[i];
            end
        end
    endtask

    // Helper: run one complete active cycle (negedge pre-check + posedge post-check)
    task automatic step_and_check_cycle(
        input  int          cyc,
        input  logic [31:0] sentinel_adr,
        input  logic [31:0] sentinel_val,
        output bit          hit_sentinel
    );
        logic [29:0] word_idx;
        logic [31:0] dut_dmem_word;
        logic [31:0] ref_dmem_word;
        logic [31:0] dut_rf_word;
        logic [31:0] ref_rf_word;
        begin
            @(negedge clk);
            #1;

            ref_mod.predict_cycle(mon.mon_instr);

            sb.check_pre_commit(
                cyc,
                mon.mon_pc,        ref_mod.ref_PC,
                mon.mon_condex,    ref_mod.exp_CondEx,
                mon.mon_aluresult, ref_mod.exp_ALUResult,
                mon.mon_memwrite,  ref_mod.exp_MemWrite,
                mon.mon_regwrite,  ref_mod.exp_RegWrite,
                mon.mon_pcsrc,     ref_mod.exp_PCSrc,
                mon.mon_writedata, ref_mod.exp_WriteData,
                mon.mon_result,    ref_mod.exp_Result
            );

            cov.sample_cycle(
                mon.mon_instr,
                mon.mon_condex,
                mon.mon_srca,
                mon.mon_srcb,
                mon.mon_aluresult,
                mon.mon_aluflags,
                mon.mon_readdata,
                mon.mon_writedata
            );

            hit_sentinel = (mon.mon_memwrite === 1'b1) &&
                           (mon.mon_dataadr  === sentinel_adr) &&
                           (mon.mon_writedata === sentinel_val);

            @(posedge clk);
            #1;

            ref_mod.commit_cycle();

            word_idx = ref_mod.exp_ALUResult[31:2];
            if (word_idx < 30'd64) begin
                dut_dmem_word = dut.dmem.RAM[word_idx];
                ref_dmem_word = ref_mod.ref_DMEM[word_idx];
            end else begin
                dut_dmem_word = 32'h00000000;
                ref_dmem_word = 32'h00000000;
            end

            if (ref_mod.exp_Rd != 4'hF) begin
                dut_rf_word = dut.arm.dp.rf.rf[ref_mod.exp_Rd];
                ref_rf_word = ref_mod.ref_RF[ref_mod.exp_Rd];
            end else begin
                dut_rf_word = 32'h00000000;
                ref_rf_word = 32'h00000000;
            end

            sb.check_post_commit(
                cyc,
                dut.PC,
                ref_mod.ref_PC,
                dut.arm.ctrl.cl.Flags,
                ref_mod.ref_Flags,
                ref_mod.exp_RegWrite,
                ref_mod.exp_Rd,
                dut_rf_word,
                ref_rf_word,
                ref_mod.exp_MemWrite,
                ref_mod.exp_ALUResult,
                dut_dmem_word,
                ref_dmem_word
            );
        end
    endtask

    // Standard suite runner (suites 1..6)
    task automatic run_standard_suite(
        input  string       test_name,
        input  string       imem_path,
        input  string       dmem_path,
        input  bit          use_dmem_init,
        input  logic [31:0] sentinel_adr,
        input  logic [31:0] sentinel_val,
        output bit          passed
    );
        logic [31:0] init_dmem [0:63];
        logic [31:0] rf_snap   [0:14];
        logic [31:0] dmem_snap [0:63];
        int          cyc;
        bit          hit_sentinel;
        bit          sentinel_ok;
        begin
            sb.start_test(test_name);
            cov.start_test();

            drv.load_and_reset(imem_path, dmem_path, use_dmem_init, init_dmem);
            ref_mod.init_state(init_dmem);
            mon.begin_test(test_name, 1'b0);

            sentinel_ok = 1'b0;
            cyc         = 0;
            for (cyc = 0; cyc < 150; cyc = cyc + 1) begin
                step_and_check_cycle(cyc, sentinel_adr, sentinel_val, hit_sentinel);
                if (hit_sentinel) begin
                    sentinel_ok = 1'b1;
                    cyc = cyc + 1;
                    break;
                end
            end

            mon.end_test();
            snapshot_dut_state(rf_snap, dmem_snap);
            sb.check_end_of_test(
                test_name,
                sentinel_ok,
                cyc,
                rf_snap,
                ref_mod.ref_RF,
                dmem_snap,
                ref_mod.ref_DMEM,
                passed
            );

            if (passed) begin
                suites_passed = suites_passed + 1;
            end
        end
    endtask

    // Suite 7 runner: startup reset + 6 active cycles + mid-run reset + clean restart
    task automatic run_reset_seq_suite(output bit passed);
        logic [31:0] init_dmem [0:63];
        logic [31:0] rf_snap   [0:14];
        logic [31:0] dmem_snap [0:63];
        int          cyc;
        int          total_active_cyc;
        bit          hit_sentinel;
        bit          sentinel_ok;
        bit          startup_rst_ok;
        bit          mid_rst_ok;
        bit          end_ok;
        begin
            sb.start_test("test_reset_seq");
            cov.start_test();

            // Enable reset-cycle CSV logging before load_and_reset
            mon.begin_test("test_reset_seq", 1'b1);
            drv.load_and_reset("testbench/tests/test_reset_seq/program.dat", "", 1'b0, init_dmem);
            ref_mod.init_state(init_dmem);

            // Verify startup architectural reset
            sb.check_reset_state("StartupReset", dut.PC, dut.arm.ctrl.cl.Flags, startup_rst_ok);
            cov.record_startup_reset(startup_rst_ok);

            // Run 6 active cycles (PC: 0x00 -> 0x18, Flags: 0000 -> 1000)
            total_active_cyc = 0;
            for (cyc = 0; cyc < 6; cyc = cyc + 1) begin
                step_and_check_cycle(total_active_cyc, 32'd252, 32'h000000A6, hit_sentinel);
                total_active_cyc = total_active_cyc + 1;
            end

            sb.log_msg($sformatf(
                "[INFO] test_reset_seq: Before mid-run reset PC=0x%08h Flags=%04b; pulsing reset for 2 cycles",
                dut.PC, dut.arm.ctrl.cl.Flags));

            // Pulse mid-run hardware reset (does NOT clear RF or DMEM)
            drv.pulse_mid_reset();
            sb.check_reset_state("MidRunReset", dut.PC, dut.arm.ctrl.cl.Flags, mid_rst_ok);
            ref_mod.on_reset();

            // Resume execution from PC=0 until sentinel MemWrite && DataAdr==252 && WriteData==0xA6
            sentinel_ok = 1'b0;
            for (cyc = 0; cyc < 150; cyc = cyc + 1) begin
                step_and_check_cycle(total_active_cyc, 32'd252, 32'h000000A6, hit_sentinel);
                total_active_cyc = total_active_cyc + 1;
                if (hit_sentinel) begin
                    sentinel_ok = 1'b1;
                    break;
                end
            end

            mon.end_test();
            snapshot_dut_state(rf_snap, dmem_snap);
            sb.check_end_of_test(
                "test_reset_seq",
                sentinel_ok,
                total_active_cyc,
                rf_snap,
                ref_mod.ref_RF,
                dmem_snap,
                ref_mod.ref_DMEM,
                end_ok
            );

            passed = startup_rst_ok && mid_rst_ok && end_ok;
            cov.record_mid_reset(passed);
            if (passed) begin
                suites_passed = suites_passed + 1;
            end
        end
    endtask

    // Main verification sequence
    initial begin
        bit p;
        $timeformat(-9, 0, "", 0);
        suites_passed = 0;
        suites_total  = 7;

        sb.open_log("testbench/results/simulation.log");
        mon.open_csv("testbench/results/waveform_data.csv");

        // 1. Textbook reference program (MemWrite && DataAdr==100 && WriteData==7)
        run_standard_suite(
            "test_textbook",
            "testbench/tests/test_textbook/program.dat",
            "",
            1'b0,
            32'd100,
            32'd7,
            p
        );

        // 2. Arithmetic ADD / SUB / ADDS / SUBS + Overflow / Carry / Boundary values
        run_standard_suite(
            "test_add_sub",
            "testbench/tests/test_add_sub/program.dat",
            "testbench/tests/test_add_sub/dmem_init.dat",
            1'b1,
            32'd252,
            32'h000000A1,
            p
        );

        // 3. Bitwise Logic AND / ORR / ANDS / ORRS + bit patterns
        run_standard_suite(
            "test_logic",
            "testbench/tests/test_logic/program.dat",
            "testbench/tests/test_logic/dmem_init.dat",
            1'b1,
            32'd252,
            32'h000000A2,
            p
        );

        // 4. Memory LDR / STR + multi-address + overwrite + read-after-write
        run_standard_suite(
            "test_memory",
            "testbench/tests/test_memory/program.dat",
            "testbench/tests/test_memory/dmem_init.dat",
            1'b1,
            32'd252,
            32'h000000A3,
            p
        );

        // 5. Branch BEQ taken/not-taken + forward/backward + B/BNE/BGE/BLT
        run_standard_suite(
            "test_branch",
            "testbench/tests/test_branch/program.dat",
            "",
            1'b0,
            32'd252,
            32'h000000A4,
            p
        );

        // 6. Full integration suite exercising all 7 instructions + data dependencies
        run_standard_suite(
            "test_integration",
            "testbench/tests/test_integration/program.dat",
            "testbench/tests/test_integration/dmem_init.dat",
            1'b1,
            32'd252,
            32'h000000A5,
            p
        );
        cov.record_integration_pass(p);

        // 7. Reset sequence suite (startup reset + mid-run reset + clean restart)
        run_reset_seq_suite(p);

        // Write reports & print global summary
        cov.write_report("testbench/results/coverage_summary.txt");
        sb.print_final_summary(suites_passed, suites_total);

        mon.close_csv();
        sb.close_log();

        if (suites_passed != suites_total || sb.total_fail != 0) begin
            $fatal(1, "Verification failed: not all suites passed with 0 failures.");
        end

        $finish;
    end

endmodule
