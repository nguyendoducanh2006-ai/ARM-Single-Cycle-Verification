`timescale 1ns/1ps
// ============================================================================
// scoreboard.sv - Cycle-by-cycle & End-of-Test Checker + Logger
// Compatible with ModelSim Intel FPGA Starter Edition 10.5b & 2020.1
// ============================================================================

module scoreboard;

    int    log_fd;
    bit    log_open;
    string cur_test;

    int total_checks;
    int total_pass;
    int total_fail;

    int test_checks;
    int test_pass;
    int test_fail;

    initial begin
        log_fd       = 0;
        log_open     = 1'b0;
        cur_test     = "none";
        total_checks = 0;
        total_pass   = 0;
        total_fail   = 0;
        test_checks  = 0;
        test_pass    = 0;
        test_fail    = 0;
    end

    task open_log(input string path);
        begin
            log_fd = $fopen(path, "w");
            if (log_fd == 0) begin
                $display("[ERROR] scoreboard: cannot open log file %s", path);
                $fatal(1, "scoreboard failed to open simulation.log");
            end
            log_open = 1'b1;
            $fwrite(log_fd, "========================================================================\n");
            $fwrite(log_fd, "ARM SINGLE-CYCLE CPU VERIFICATION LOG (scoreboard.sv)\n");
            $fwrite(log_fd, "========================================================================\n");
        end
    endtask

    task close_log();
        begin
            if (log_open) begin
                $fflush(log_fd);
                $fclose(log_fd);
                log_open = 1'b0;
            end
        end
    endtask

    task log_msg(input string msg);
        begin
            $display("%s", msg);
            if (log_open) begin
                $fwrite(log_fd, "%s\n", msg);
            end
        end
    endtask

    task start_test(input string name);
        begin
            cur_test    = name;
            test_checks = 0;
            test_pass   = 0;
            test_fail   = 0;
            log_msg($sformatf("\n--- [TEST START] %s (t=%0t ns) ---", name, $time));
        end
    endtask

    task check_bit(
        input string field_name,
        input logic  dut_val,
        input logic  exp_val,
        input int    cyc
    );
        begin
            total_checks = total_checks + 1;
            test_checks  = test_checks  + 1;
            if (dut_val === exp_val) begin
                total_pass = total_pass + 1;
                test_pass  = test_pass  + 1;
            end else begin
                total_fail = total_fail + 1;
                test_fail  = test_fail  + 1;
                log_msg($sformatf(
                    "[FAIL] %s cyc=%0d t=%0t: %s mismatch (DUT=%b, REF=%b)",
                    cur_test, cyc, $time, field_name, dut_val, exp_val));
            end
        end
    endtask

    task check_vec4(
        input string      field_name,
        input logic [3:0] dut_val,
        input logic [3:0] exp_val,
        input int         cyc
    );
        begin
            total_checks = total_checks + 1;
            test_checks  = test_checks  + 1;
            if (dut_val === exp_val) begin
                total_pass = total_pass + 1;
                test_pass  = test_pass  + 1;
            end else begin
                total_fail = total_fail + 1;
                test_fail  = test_fail  + 1;
                log_msg($sformatf(
                    "[FAIL] %s cyc=%0d t=%0t: %s mismatch (DUT=%04b, REF=%04b)",
                    cur_test, cyc, $time, field_name, dut_val, exp_val));
            end
        end
    endtask

    task check_vec32(
        input string       field_name,
        input logic [31:0] dut_val,
        input logic [31:0] exp_val,
        input int          cyc
    );
        begin
            total_checks = total_checks + 1;
            test_checks  = test_checks  + 1;
            if (dut_val === exp_val) begin
                total_pass = total_pass + 1;
                test_pass  = test_pass  + 1;
            end else begin
                total_fail = total_fail + 1;
                test_fail  = test_fail  + 1;
                log_msg($sformatf(
                    "[FAIL] %s cyc=%0d t=%0t: %s mismatch (DUT=0x%08h, REF=0x%08h)",
                    cur_test, cyc, $time, field_name, dut_val, exp_val));
            end
        end
    endtask

    // Pre-commit check at negedge clk (before posedge commits state)
    task check_pre_commit(
        input int          cyc,
        input logic [31:0] mon_pc,
        input logic [31:0] ref_pc,
        input logic        mon_condex,
        input logic        exp_condex,
        input logic [31:0] mon_aluresult,
        input logic [31:0] exp_aluresult,
        input logic        mon_memwrite,
        input logic        exp_memwrite,
        input logic        mon_regwrite,
        input logic        exp_regwrite,
        input logic        mon_pcsrc,
        input logic        exp_pcsrc,
        input logic [31:0] mon_writedata,
        input logic [31:0] exp_writedata,
        input logic [31:0] mon_result,
        input logic [31:0] exp_result
    );
        begin
            check_vec32("Pre.PC",        mon_pc,        ref_pc,        cyc);
            check_bit  ("Pre.CondEx",    mon_condex,    exp_condex,    cyc);
            check_vec32("Pre.ALUResult", mon_aluresult, exp_aluresult, cyc);
            check_bit  ("Pre.MemWrite",  mon_memwrite,  exp_memwrite,  cyc);
            check_bit  ("Pre.RegWrite",  mon_regwrite,  exp_regwrite,  cyc);
            check_bit  ("Pre.PCSrc",     mon_pcsrc,     exp_pcsrc,     cyc);
            if (exp_memwrite) begin
                check_vec32("Pre.WriteData", mon_writedata, exp_writedata, cyc);
            end
            if (exp_regwrite || exp_pcsrc) begin
                check_vec32("Pre.Result", mon_result, exp_result, cyc);
            end
        end
    endtask

    // Post-commit check right after posedge clk (#1)
    task check_post_commit(
        input int          cyc,
        input logic [31:0] dut_pc,
        input logic [31:0] ref_pc,
        input logic [3:0]  dut_flags,
        input logic [3:0]  ref_flags,
        input logic        exp_regwrite,
        input logic [3:0]  exp_rd,
        input logic [31:0] dut_rf_rd,
        input logic [31:0] ref_rf_rd,
        input logic        exp_memwrite,
        input logic [31:0] exp_aluresult,
        input logic [31:0] dut_dmem_word,
        input logic [31:0] ref_dmem_word
    );
        int fail_before;
        begin
            fail_before = test_fail;
            check_vec32("Post.PC",    dut_pc,    ref_pc,    cyc);
            check_vec4 ("Post.Flags", dut_flags, ref_flags, cyc);
            if (exp_regwrite && (exp_rd != 4'hF)) begin
                check_vec32($sformatf("Post.RF[R%0d]", exp_rd), dut_rf_rd, ref_rf_rd, cyc);
            end
            if (exp_memwrite && (exp_aluresult[31:2] < 30'd64)) begin
                check_vec32($sformatf("Post.DMEM[0x%02h]", exp_aluresult[7:0]),
                            dut_dmem_word, ref_dmem_word, cyc);
            end
            if (log_open && (test_fail == fail_before)) begin
                if (exp_regwrite && (exp_rd != 4'hF) && exp_memwrite) begin
                    $fwrite(log_fd,
                        "  [PASS] %s cyc=%0d t=%0t ns: NextPC=0x%08h Flags=%04b R%0d=0x%08h DMEM[0x%02h]=0x%08h\n",
                        cur_test, cyc, $time, dut_pc, dut_flags, exp_rd, dut_rf_rd,
                        exp_aluresult[7:0], dut_dmem_word);
                end else if (exp_regwrite && (exp_rd != 4'hF)) begin
                    $fwrite(log_fd,
                        "  [PASS] %s cyc=%0d t=%0t ns: NextPC=0x%08h Flags=%04b R%0d=0x%08h\n",
                        cur_test, cyc, $time, dut_pc, dut_flags, exp_rd, dut_rf_rd);
                end else if (exp_memwrite) begin
                    $fwrite(log_fd,
                        "  [PASS] %s cyc=%0d t=%0t ns: NextPC=0x%08h Flags=%04b DMEM[0x%02h]=0x%08h\n",
                        cur_test, cyc, $time, dut_pc, dut_flags,
                        exp_aluresult[7:0], dut_dmem_word);
                end else begin
                    $fwrite(log_fd,
                        "  [PASS] %s cyc=%0d t=%0t ns: NextPC=0x%08h Flags=%04b\n",
                        cur_test, cyc, $time, dut_pc, dut_flags);
                end
            end
        end
    endtask

    // Architectural reset check (PC=0, Flags=0)
    task check_reset_state(
        input string       phase_label,
        input logic [31:0] dut_pc,
        input logic [3:0]  dut_flags,
        output bit         ok
    );
        int fail_before;
        begin
            fail_before = test_fail;
            check_vec32({phase_label, ".PC"},    dut_pc,    32'h00000000, -1);
            check_vec4 ({phase_label, ".Flags"}, dut_flags, 4'b0000,      -1);
            ok = (test_fail == fail_before);
            if (ok) begin
                log_msg($sformatf("[PASS] %s: %s verified (PC=0x00000000, Flags=0000)", cur_test, phase_label));
            end
        end
    endtask

    // Full end-of-test architectural comparison: all 15 registers + all 64 DMEM words
    task check_end_of_test(
        input  string       name,
        input  bit          sentinel_ok,
        input  int          cycles_run,
        input  logic [31:0] dut_rf   [0:14],
        input  logic [31:0] ref_rf   [0:14],
        input  logic [31:0] dut_dmem [0:63],
        input  logic [31:0] ref_dmem [0:63],
        output bit          suite_passed
    );
        int i;
        begin
            if (!sentinel_ok) begin
                total_checks = total_checks + 1;
                test_checks  = test_checks  + 1;
                total_fail   = total_fail   + 1;
                test_fail    = test_fail    + 1;
                log_msg($sformatf("[FAIL] %s: sentinel not reached within %0d cycles", name, cycles_run));
            end

            for (i = 0; i < 15; i = i + 1) begin
                check_vec32($sformatf("End.RF[R%0d]", i), dut_rf[i], ref_rf[i], cycles_run);
            end

            for (i = 0; i < 64; i = i + 1) begin
                check_vec32($sformatf("End.DMEM[%0d]", i), dut_dmem[i], ref_dmem[i], cycles_run);
            end

            suite_passed = (test_fail == 0) && sentinel_ok;
            if (suite_passed) begin
                log_msg($sformatf(
                    "[PASS] %s: %0d cycles, %0d/%0d checks passed (RF[0..14] & DMEM[0..63] exact match)",
                    name, cycles_run, test_pass, test_checks));
            end else begin
                log_msg($sformatf(
                    "[FAIL] %s: %0d cycles, %0d passed, %0d failed out of %0d checks",
                    name, cycles_run, test_pass, test_fail, test_checks));
            end
        end
    endtask

    task print_final_summary(input int suites_passed, input int suites_total);
        begin
            log_msg("\n========================================================================");
            log_msg($sformatf("TOTAL TEST SUITES: %0d/%0d PASSED", suites_passed, suites_total));
            log_msg($sformatf("TOTAL CHECKS:      %0d (PASS=%0d, FAIL=%0d)", total_checks, total_pass, total_fail));
            if ((total_fail == 0) && (suites_passed == suites_total)) begin
                log_msg("OVERALL VERIFICATION STATUS: PASS (0 FAILURES)");
            end else begin
                log_msg($sformatf("OVERALL VERIFICATION STATUS: FAIL (%0d FAILURES)", total_fail));
            end
            log_msg("========================================================================");
        end
    endtask

endmodule
