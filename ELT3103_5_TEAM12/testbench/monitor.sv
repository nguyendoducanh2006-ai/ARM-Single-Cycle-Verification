`timescale 1ns/1ps
// ============================================================================
// monitor.sv - Non-intrusive DUT Signal Monitor & Waveform CSV Logger
// Compatible with ModelSim Intel FPGA Starter Edition 10.5b & 2020.1
// ============================================================================

module monitor (
    input logic clk,
    input logic reset
);

    // Sampled signals exported to scoreboard and coverage
    logic [31:0] mon_pc;
    logic [31:0] mon_instr;
    logic [31:0] mon_srca;
    logic [31:0] mon_srcb;
    logic [31:0] mon_aluresult;
    logic [3:0]  mon_aluflags;
    logic [3:0]  mon_cpsr_flags;
    logic        mon_condex;
    logic        mon_regwrite;
    logic [3:0]  mon_rd;
    logic [31:0] mon_result;
    logic        mon_memwrite;
    logic [31:0] mon_dataadr;
    logic [31:0] mon_writedata;
    logic [31:0] mon_readdata;
    logic        mon_pcsrc;
    logic        mon_memtoreg;
    logic [1:0]  mon_alucontrol;
    logic        mon_reset;
    string       mon_mnemonic;
    int          mon_cycle;

    // Logging control
    int    csv_fd;
    bit    csv_open;
    bit    log_enable;
    bit    log_reset_cycles;
    string active_test_name;

    initial begin
        csv_fd           = 0;
        csv_open         = 1'b0;
        log_enable       = 1'b0;
        log_reset_cycles = 1'b0;
        active_test_name = "none";
        mon_cycle        = 0;
    end

    // Condition code suffix helper
    function string cond_to_str(input logic [3:0] cond);
        case (cond)
            4'b0000: return "EQ";
            4'b0001: return "NE";
            4'b0010: return "CS";
            4'b0011: return "CC";
            4'b0100: return "MI";
            4'b0101: return "PL";
            4'b0110: return "VS";
            4'b0111: return "VC";
            4'b1000: return "HI";
            4'b1001: return "LS";
            4'b1010: return "GE";
            4'b1011: return "LT";
            4'b1100: return "GT";
            4'b1101: return "LE";
            4'b1110: return "";
            default: return "?";
        endcase
    endfunction

    // Instruction mnemonic decoder matching single_cycle_arm_ch7.sv
    function string decode_mnemonic(input logic [31:0] instr);
        logic [3:0] cond;
        logic [1:0] op;
        logic [5:0] funct;
        logic [3:0] cmd;
        logic       s_bit;
        string      csuf;
        string      base;
        begin
            if (instr === 32'h00000000) begin
                return "NOP";
            end
            cond  = instr[31:28];
            op    = instr[27:26];
            funct = instr[25:20];
            cmd   = instr[24:21];
            s_bit = instr[20];
            csuf  = cond_to_str(cond);

            case (op)
                2'b00: begin
                    case (cmd)
                        4'b0100: base = "ADD";
                        4'b0010: base = "SUB";
                        4'b0000: base = "AND";
                        4'b1100: base = "ORR";
                        default: base = "DP_UNK";
                    endcase
                    if (s_bit)
                        return {base, csuf, "S"};
                    else
                        return {base, csuf};
                end
                2'b01: begin
                    if (funct[0])
                        return {"LDR", csuf};
                    else
                        return {"STR", csuf};
                end
                2'b10: begin
                    return {"B", csuf};
                end
                default: return "UNK";
            endcase
        end
    endfunction

    task open_csv(input string path);
        begin
            csv_fd = $fopen(path, "w");
            if (csv_fd == 0) begin
                $display("[ERROR] monitor: cannot open CSV file %s", path);
                $fatal(1, "monitor failed to open waveform CSV");
            end
            csv_open = 1'b1;
            $fwrite(csv_fd,
                "test_name,cycle,time_ns,reset,pc_hex,instr_hex,mnemonic,srca_hex,srcb_hex,aluresult_hex,aluflags_bin,cpsr_flags_bin,condex,regwrite,rd,result_hex,memwrite,dataadr_hex,writedata_hex,readdata_hex,pcsrc\n");
        end
    endtask

    task close_csv();
        begin
            if (csv_open) begin
                $fflush(csv_fd);
                $fclose(csv_fd);
                csv_open = 1'b0;
            end
        end
    endtask

    task begin_test(input string name, input bit enable_reset_log);
        begin
            active_test_name = name;
            mon_cycle        = 0;
            log_reset_cycles = enable_reset_log;
            log_enable       = 1'b1;
        end
    endtask

    task end_test();
        begin
            log_enable       = 1'b0;
            log_reset_cycles = 1'b0;
        end
    endtask

    // Sample DUT state at negedge clk (combinational paths settled before posedge commit)
    always @(negedge clk) begin
        if (log_enable && (!reset || log_reset_cycles)) begin
            mon_reset      = reset;
            mon_pc         = dut.PC;
            mon_instr      = dut.Instr;
            mon_srca       = dut.arm.dp.SrcA;
            mon_srcb       = dut.arm.dp.SrcB;
            mon_aluresult  = dut.arm.dp.ALUResult;
            mon_aluflags   = dut.arm.dp.ALUFlags;
            mon_cpsr_flags = dut.arm.ctrl.cl.Flags;
            mon_condex     = dut.arm.ctrl.cl.CondEx;
            mon_regwrite   = dut.arm.ctrl.RegWrite;
            mon_rd         = dut.Instr[15:12];
            mon_result     = dut.arm.dp.Result;
            mon_memwrite   = dut.MemWrite;
            mon_dataadr    = dut.DataAdr;
            mon_writedata  = dut.WriteData;
            mon_readdata   = dut.ReadData;
            mon_pcsrc      = dut.arm.ctrl.PCSrc;
            mon_memtoreg   = dut.arm.ctrl.MemtoReg;
            mon_alucontrol = dut.arm.ctrl.ALUControl;
            mon_mnemonic   = decode_mnemonic(dut.Instr);

            if (csv_open) begin
                $fwrite(csv_fd,
                    "%s,%0d,%0t,%0b,%08h,%08h,%s,%08h,%08h,%08h,%04b,%04b,%0b,%0b,%0d,%08h,%0b,%08h,%08h,%08h,%0b\n",
                    active_test_name,
                    mon_cycle,
                    $time,
                    mon_reset,
                    mon_pc,
                    mon_instr,
                    mon_mnemonic,
                    mon_srca,
                    mon_srcb,
                    mon_aluresult,
                    mon_aluflags,
                    mon_cpsr_flags,
                    mon_condex,
                    mon_regwrite,
                    mon_rd,
                    mon_result,
                    mon_memwrite,
                    mon_dataadr,
                    mon_writedata,
                    mon_readdata,
                    mon_pcsrc
                );
            end

            mon_cycle = mon_cycle + 1;
        end
    end

endmodule
