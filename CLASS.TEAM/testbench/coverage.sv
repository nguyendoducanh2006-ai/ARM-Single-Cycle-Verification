`timescale 1ns/1ps
// ============================================================================
// coverage.sv - Pure SystemVerilog Functional Coverage Tracker & Reporter
// Compatible with ModelSim Intel FPGA Starter Edition 10.5b & 2020.1
// (No covergroup/coverpoint constructs used)
// ============================================================================

module coverage;

    // 1) Instruction coverage (7 core instructions + extra branch forms)
    int cov_add;
    int cov_sub;
    int cov_and;
    int cov_orr;
    int cov_ldr;
    int cov_str;
    int cov_beq;
    int cov_b_uncond;
    int cov_b_cond_other;

    // 2) Branch coverage
    int cov_beq_taken;
    int cov_beq_not_taken;
    int cov_branch_forward;
    int cov_branch_backward;
    int cov_rd_r15;

    // 3) Memory coverage
    int cov_ldr_count;
    int cov_ldr_distinct_addrs;
    int cov_ldr_zero_data;
    int cov_ldr_nonzero_data;
    int cov_str_count;
    int cov_str_distinct_addrs;
    int cov_str_overwrite;
    int cov_raw_read_after_write;

    bit ldr_addr_global [0:63];
    bit str_addr_global [0:63];
    int str_count_per_test [0:63];

    // 4) Operand & ALU flag coverage
    int cov_op_zero;
    int cov_op_equal;
    int cov_op_diff;
    int cov_op_pos;
    int cov_op_neg;
    int cov_alu_overflow;
    int cov_alu_carry;
    int cov_pat_all_zero;
    int cov_pat_all_one;
    int cov_pat_alt;
    int cov_pat_single_1s;

    // 5) Integration & Reset coverage
    int cov_integration_pass;
    int cov_startup_reset;
    int cov_mid_reset_restart;

    initial begin
        int i;
        cov_add                  = 0;
        cov_sub                  = 0;
        cov_and                  = 0;
        cov_orr                  = 0;
        cov_ldr                  = 0;
        cov_str                  = 0;
        cov_beq                  = 0;
        cov_b_uncond             = 0;
        cov_b_cond_other         = 0;
        cov_beq_taken            = 0;
        cov_beq_not_taken        = 0;
        cov_branch_forward       = 0;
        cov_branch_backward      = 0;
        cov_rd_r15               = 0;
        cov_ldr_count            = 0;
        cov_ldr_distinct_addrs   = 0;
        cov_ldr_zero_data        = 0;
        cov_ldr_nonzero_data     = 0;
        cov_str_count            = 0;
        cov_str_distinct_addrs   = 0;
        cov_str_overwrite        = 0;
        cov_raw_read_after_write = 0;
        cov_op_zero              = 0;
        cov_op_equal             = 0;
        cov_op_diff              = 0;
        cov_op_pos               = 0;
        cov_op_neg               = 0;
        cov_alu_overflow         = 0;
        cov_alu_carry            = 0;
        cov_pat_all_zero         = 0;
        cov_pat_all_one          = 0;
        cov_pat_alt              = 0;
        cov_pat_single_1s        = 0;
        cov_integration_pass     = 0;
        cov_startup_reset        = 0;
        cov_mid_reset_restart    = 0;

        for (i = 0; i < 64; i = i + 1) begin
            ldr_addr_global[i]    = 1'b0;
            str_addr_global[i]    = 1'b0;
            str_count_per_test[i] = 0;
        end
    end

    function bit is_single_one_bit(input logic [31:0] v);
        return (v != 32'h00000000) && ((v & (v - 32'd1)) == 32'h00000000);
    endfunction

    task start_test();
        int i;
        begin
            for (i = 0; i < 64; i = i + 1) begin
                str_count_per_test[i] = 0;
            end
        end
    endtask

    task record_startup_reset(input bit passed);
        begin
            if (passed) cov_startup_reset = cov_startup_reset + 1;
        end
    endtask

    task record_mid_reset(input bit passed);
        begin
            if (passed) cov_mid_reset_restart = cov_mid_reset_restart + 1;
        end
    endtask

    task record_integration_pass(input bit passed);
        begin
            if (passed) cov_integration_pass = cov_integration_pass + 1;
        end
    endtask

    // Sample one active cycle (!reset)
    task sample_cycle(
        input logic [31:0] instr,
        input logic        condex,
        input logic [31:0] srca,
        input logic [31:0] srcb,
        input logic [31:0] aluresult,
        input logic [3:0]  aluflags,
        input logic [31:0] readdata,
        input logic [31:0] writedata
    );
        logic [3:0]  cond;
        logic [1:0]  op;
        logic [5:0]  funct;
        logic [3:0]  cmd, rd;
        logic [29:0] word_idx;
        begin
            cond  = instr[31:28];
            op    = instr[27:26];
            funct = instr[25:20];
            cmd   = instr[24:21];
            rd    = instr[15:12];

            // 1) Instruction & Branch coverage
            if (op == 2'b00 && condex) begin
                case (cmd)
                    4'b0100: cov_add = cov_add + 1;
                    4'b0010: cov_sub = cov_sub + 1;
                    4'b0000: cov_and = cov_and + 1;
                    4'b1100: cov_orr = cov_orr + 1;
                    default: ;
                endcase
                if (rd == 4'hF) begin
                    cov_rd_r15 = cov_rd_r15 + 1;
                end
            end else if (op == 2'b01 && condex) begin
                word_idx = aluresult[31:2];
                if (funct[0]) begin
                    cov_ldr       = cov_ldr + 1;
                    cov_ldr_count = cov_ldr_count + 1;
                    if (word_idx < 30'd64) begin
                        if (!ldr_addr_global[word_idx]) begin
                            ldr_addr_global[word_idx] = 1'b1;
                            cov_ldr_distinct_addrs    = cov_ldr_distinct_addrs + 1;
                        end
                        if (str_count_per_test[word_idx] > 0) begin
                            cov_raw_read_after_write = cov_raw_read_after_write + 1;
                        end
                    end
                    if (readdata == 32'h00000000)
                        cov_ldr_zero_data = cov_ldr_zero_data + 1;
                    else
                        cov_ldr_nonzero_data = cov_ldr_nonzero_data + 1;
                end else begin
                    cov_str       = cov_str + 1;
                    cov_str_count = cov_str_count + 1;
                    if (word_idx < 30'd64) begin
                        if (!str_addr_global[word_idx]) begin
                            str_addr_global[word_idx] = 1'b1;
                            cov_str_distinct_addrs    = cov_str_distinct_addrs + 1;
                        end
                        if (str_count_per_test[word_idx] >= 1) begin
                            cov_str_overwrite = cov_str_overwrite + 1;
                        end
                        str_count_per_test[word_idx] = str_count_per_test[word_idx] + 1;
                    end
                end
            end else if (op == 2'b10) begin
                if (cond == 4'b0000) begin
                    cov_beq = cov_beq + 1;
                    if (condex)
                        cov_beq_taken = cov_beq_taken + 1;
                    else
                        cov_beq_not_taken = cov_beq_not_taken + 1;
                end else if (cond == 4'b1110) begin
                    if (condex) cov_b_uncond = cov_b_uncond + 1;
                end else begin
                    cov_b_cond_other = cov_b_cond_other + 1;
                end

                if (condex) begin
                    if (instr[23])
                        cov_branch_backward = cov_branch_backward + 1;
                    else
                        cov_branch_forward = cov_branch_forward + 1;
                end
            end

            // 4) Operand & ALU flag coverage (evaluated on executed DP instructions)
            if (op == 2'b00 && condex) begin
                if ((srca == 32'h00000000) || (srcb == 32'h00000000))
                    cov_op_zero = cov_op_zero + 1;
                if (srca == srcb)
                    cov_op_equal = cov_op_equal + 1;
                else
                    cov_op_diff = cov_op_diff + 1;

                if (($signed(srca) > 0) || ($signed(srcb) > 0))
                    cov_op_pos = cov_op_pos + 1;
                if ((srca[31] == 1'b1) || (srcb[31] == 1'b1))
                    cov_op_neg = cov_op_neg + 1;

                // ALUFlags = {N, Z, C, V}
                if (aluflags[0] == 1'b1)
                    cov_alu_overflow = cov_alu_overflow + 1;
                if (aluflags[1] == 1'b1)
                    cov_alu_carry = cov_alu_carry + 1;

                if ((srca == 32'h00000000) || (srcb == 32'h00000000))
                    cov_pat_all_zero = cov_pat_all_zero + 1;
                if ((srca == 32'hFFFFFFFF) || (srcb == 32'hFFFFFFFF))
                    cov_pat_all_one = cov_pat_all_one + 1;
                if ((srca == 32'h55555555) || (srca == 32'hAAAAAAAA) ||
                    (srcb == 32'h55555555) || (srcb == 32'hAAAAAAAA))
                    cov_pat_alt = cov_pat_alt + 1;
                if (is_single_one_bit(srca) || is_single_one_bit(srcb))
                    cov_pat_single_1s = cov_pat_single_1s + 1;
            end
        end
    endtask

    function string status_tag(input bit met);
        return met ? "[MET ]" : "[MISS]";
    endfunction

    task write_report(input string path);
        int fd;
        int met_items;
        int total_items;
        real pct;
        begin
            fd = $fopen(path, "w");
            if (fd == 0) begin
                $display("[ERROR] coverage: cannot open report file %s", path);
                $fatal(1, "coverage failed to open coverage_summary.txt");
            end

            total_items = 33;
            met_items   = 0;

            if (cov_add                  > 0)  met_items++;
            if (cov_sub                  > 0)  met_items++;
            if (cov_and                  > 0)  met_items++;
            if (cov_orr                  > 0)  met_items++;
            if (cov_ldr                  > 0)  met_items++;
            if (cov_str                  > 0)  met_items++;
            if (cov_beq                  > 0)  met_items++;
            if (cov_beq_taken            > 0)  met_items++;
            if (cov_beq_not_taken        > 0)  met_items++;
            if (cov_branch_forward       > 0)  met_items++;
            if (cov_branch_backward      > 0)  met_items++;
            if (cov_b_uncond             > 0)  met_items++;
            if (cov_rd_r15               > 0)  met_items++;
            if (cov_ldr_distinct_addrs   >= 2) met_items++;
            if (cov_ldr_zero_data        > 0)  met_items++;
            if (cov_ldr_nonzero_data     > 0)  met_items++;
            if (cov_str_distinct_addrs   >= 3) met_items++;
            if (cov_str_overwrite        > 0)  met_items++;
            if (cov_raw_read_after_write > 0)  met_items++;
            if (cov_op_zero              > 0)  met_items++;
            if (cov_op_equal             > 0)  met_items++;
            if (cov_op_diff              > 0)  met_items++;
            if (cov_op_pos               > 0)  met_items++;
            if (cov_op_neg               > 0)  met_items++;
            if (cov_alu_overflow         > 0)  met_items++;
            if (cov_alu_carry            > 0)  met_items++;
            if (cov_pat_all_zero         > 0)  met_items++;
            if (cov_pat_all_one          > 0)  met_items++;
            if (cov_pat_alt              > 0)  met_items++;
            if (cov_pat_single_1s        > 0)  met_items++;
            if (cov_integration_pass     > 0)  met_items++;
            if (cov_startup_reset        > 0)  met_items++;
            if (cov_mid_reset_restart    > 0)  met_items++;

            pct = (100.0 * met_items) / total_items;

            $fwrite(fd, "========================================================================\n");
            $fwrite(fd, "ARM SINGLE-CYCLE CPU FUNCTIONAL COVERAGE SUMMARY\n");
            $fwrite(fd, "========================================================================\n\n");

            $fwrite(fd, "[1] INSTRUCTION COVERAGE (7/7 Core Subset + Extra Branches)\n");
            $fwrite(fd, "  %s ADD  executed              : %0d\n", status_tag(cov_add > 0),  cov_add);
            $fwrite(fd, "  %s SUB  executed              : %0d\n", status_tag(cov_sub > 0),  cov_sub);
            $fwrite(fd, "  %s AND  executed              : %0d\n", status_tag(cov_and > 0),  cov_and);
            $fwrite(fd, "  %s ORR  executed              : %0d\n", status_tag(cov_orr > 0),  cov_orr);
            $fwrite(fd, "  %s LDR  executed              : %0d\n", status_tag(cov_ldr > 0),  cov_ldr);
            $fwrite(fd, "  %s STR  executed              : %0d\n", status_tag(cov_str > 0),  cov_str);
            $fwrite(fd, "  %s BEQ  encountered           : %0d\n", status_tag(cov_beq > 0),  cov_beq);
            $fwrite(fd, "  [INFO] Unconditional B executed    : %0d\n", cov_b_uncond);
            $fwrite(fd, "  [INFO] Other cond B (BNE/BGE/BLT)  : %0d\n\n", cov_b_cond_other);

            $fwrite(fd, "[2] BRANCH & CONTROL-FLOW COVERAGE\n");
            $fwrite(fd, "  %s BEQ taken                   : %0d\n", status_tag(cov_beq_taken > 0),       cov_beq_taken);
            $fwrite(fd, "  %s BEQ not-taken               : %0d\n", status_tag(cov_beq_not_taken > 0),   cov_beq_not_taken);
            $fwrite(fd, "  %s Forward branch taken        : %0d\n", status_tag(cov_branch_forward > 0),  cov_branch_forward);
            $fwrite(fd, "  %s Backward branch taken       : %0d\n", status_tag(cov_branch_backward > 0), cov_branch_backward);
            $fwrite(fd, "  %s Unconditional B taken       : %0d\n", status_tag(cov_b_uncond > 0),        cov_b_uncond);
            $fwrite(fd, "  %s DP write to Rd=R15 (PC)     : %0d\n\n", status_tag(cov_rd_r15 > 0),        cov_rd_r15);

            $fwrite(fd, "[3] MEMORY ACCESS COVERAGE (DMEM)\n");
            $fwrite(fd, "  [INFO] Total LDR count             : %0d\n", cov_ldr_count);
            $fwrite(fd, "  %s Distinct LDR addrs (>=2)    : %0d\n", status_tag(cov_ldr_distinct_addrs >= 2), cov_ldr_distinct_addrs);
            $fwrite(fd, "  %s LDR read zero data          : %0d\n", status_tag(cov_ldr_zero_data > 0),         cov_ldr_zero_data);
            $fwrite(fd, "  %s LDR read non-zero data      : %0d\n", status_tag(cov_ldr_nonzero_data > 0),      cov_ldr_nonzero_data);
            $fwrite(fd, "  [INFO] Total STR count             : %0d\n", cov_str_count);
            $fwrite(fd, "  %s Distinct STR addrs (>=3)    : %0d\n", status_tag(cov_str_distinct_addrs >= 3), cov_str_distinct_addrs);
            $fwrite(fd, "  %s STR overwrite same addr     : %0d\n", status_tag(cov_str_overwrite > 0),         cov_str_overwrite);
            $fwrite(fd, "  %s LDR read-after-write (RAW)  : %0d\n\n", status_tag(cov_raw_read_after_write > 0), cov_raw_read_after_write);

            $fwrite(fd, "[4] OPERAND & ALU FLAG COVERAGE\n");
            $fwrite(fd, "  %s Zero operand                : %0d\n", status_tag(cov_op_zero > 0),       cov_op_zero);
            $fwrite(fd, "  %s Equal operands (SrcA==SrcB) : %0d\n", status_tag(cov_op_equal > 0),      cov_op_equal);
            $fwrite(fd, "  %s Different operands (A!=B)   : %0d\n", status_tag(cov_op_diff > 0),       cov_op_diff);
            $fwrite(fd, "  %s Positive operand            : %0d\n", status_tag(cov_op_pos > 0),        cov_op_pos);
            $fwrite(fd, "  %s Negative operand            : %0d\n", status_tag(cov_op_neg > 0),        cov_op_neg);
            $fwrite(fd, "  %s Signed overflow (V=1)       : %0d\n", status_tag(cov_alu_overflow > 0),  cov_alu_overflow);
            $fwrite(fd, "  %s Carry out (C=1)             : %0d\n", status_tag(cov_alu_carry > 0),     cov_alu_carry);
            $fwrite(fd, "  %s Pattern all-0 (0x00000000)  : %0d\n", status_tag(cov_pat_all_zero > 0),  cov_pat_all_zero);
            $fwrite(fd, "  %s Pattern all-1 (0xFFFFFFFF)  : %0d\n", status_tag(cov_pat_all_one > 0),   cov_pat_all_one);
            $fwrite(fd, "  %s Pattern alt (0x5555/0xAAAA) : %0d\n", status_tag(cov_pat_alt > 0),       cov_pat_alt);
            $fwrite(fd, "  %s Pattern single-bit 1s       : %0d\n\n", status_tag(cov_pat_single_1s > 0), cov_pat_single_1s);

            $fwrite(fd, "[5] INTEGRATION & RESET COVERAGE\n");
            $fwrite(fd, "  %s Integration suite pass      : %0d\n", status_tag(cov_integration_pass > 0),  cov_integration_pass);
            $fwrite(fd, "  %s Startup reset verified      : %0d\n", status_tag(cov_startup_reset > 0),     cov_startup_reset);
            $fwrite(fd, "  %s Mid-run reset & restart     : %0d\n\n", status_tag(cov_mid_reset_restart > 0), cov_mid_reset_restart);

            $fwrite(fd, "========================================================================\n");
            $fwrite(fd, "OVERALL COVERAGE: %0d / %0d ITEMS MET (%.1f%%)\n", met_items, total_items, pct);
            $fwrite(fd, "========================================================================\n");

            $fflush(fd);
            $fclose(fd);
            $display("[COVERAGE] Report written to %s: %0d/%0d items met (%.1f%%)",
                     path, met_items, total_items, pct);
        end
    endtask

endmodule
