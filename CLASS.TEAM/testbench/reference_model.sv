`timescale 1ns/1ps
// ============================================================================
// reference_model.sv - Independent Golden Software Model of ARM Subset
// Matches single_cycle_arm_ch7.sv ISA & architectural state semantics
// Compatible with ModelSim Intel FPGA Starter Edition 10.5b & 2020.1
// ============================================================================

module reference_model;

    // Architectural state
    logic [31:0] ref_PC;
    logic [31:0] ref_RF   [0:14];
    logic [3:0]  ref_Flags;       // {N, Z, C, V}
    logic [31:0] ref_DMEM [0:63];

    // Predicted combinational & next-state outputs for current cycle
    logic [31:0] exp_SrcA;
    logic [31:0] exp_SrcB;
    logic [31:0] exp_ALUResult;
    logic [3:0]  exp_ALUFlags;
    logic [31:0] exp_WriteData;
    logic [31:0] exp_ReadData;
    logic [31:0] exp_Result;
    logic        exp_MemWrite;
    logic        exp_RegWrite;
    logic        exp_PCSrc;
    logic        exp_CondEx;
    logic [31:0] exp_PCNext;
    logic [3:0]  exp_FlagsNext;
    logic [3:0]  exp_Rd;

    // Initialize full architectural state at start of a test
    task init_state(input logic [31:0] init_dmem [0:63]);
        int i;
        begin
            ref_PC    = 32'h00000000;
            ref_Flags = 4'b0000;
            for (i = 0; i < 15; i = i + 1) begin
                ref_RF[i] = 32'h00000000;
            end
            for (i = 0; i < 64; i = i + 1) begin
                ref_DMEM[i] = init_dmem[i];
            end
        end
    endtask

    // Hardware reset behavior: clears PC and CPSR Flags, preserves RF and DMEM
    task on_reset();
        begin
            ref_PC    = 32'h00000000;
            ref_Flags = 4'b0000;
        end
    endtask

    // Evaluate ARM condition code against {N, Z, C, V}
    function logic eval_cond(input logic [3:0] cond, input logic [3:0] flags);
        logic n, z, c, v, ge;
        begin
            {n, z, c, v} = flags;
            ge = (n == v);
            case (cond)
                4'b0000: return z;             // EQ
                4'b0001: return ~z;            // NE
                4'b0010: return c;             // CS
                4'b0011: return ~c;            // CC
                4'b0100: return n;             // MI
                4'b0101: return ~n;            // PL
                4'b0110: return v;             // VS
                4'b0111: return ~v;            // VC
                4'b1000: return c & ~z;        // HI
                4'b1001: return ~(c & ~z);     // LS
                4'b1010: return ge;            // GE
                4'b1011: return ~ge;           // LT
                4'b1100: return ~z & ge;       // GT
                4'b1101: return ~(~z & ge);    // LE
                4'b1110: return 1'b1;          // AL
                default: return 1'bx;
            endcase
        end
    endfunction

    // Decode and predict expected outputs for current instruction
    task predict_cycle(input logic [31:0] instr);
        logic [3:0]  cond;
        logic [1:0]  op;
        logic [5:0]  funct;
        logic [3:0]  rn, rd, rm;
        logic [1:0]  reg_src, imm_src, alu_ctrl, flag_w, flag_write;
        logic        alu_src, mem_to_reg, reg_w, mem_w, branch, alu_op, pcs;
        logic [31:0] pc_plus4, pc_plus8, ext_imm;
        logic [3:0]  ra1, ra2;
        logic [32:0] alu_tmp;
        logic        n_flag, z_flag, c_flag, v_flag;
        logic [29:0] word_idx;
        begin
            cond  = instr[31:28];
            op    = instr[27:26];
            funct = instr[25:20];
            rn    = instr[19:16];
            rd    = instr[15:12];
            rm    = instr[3:0];

            exp_Rd = rd;

            // Default decoded control signals
            reg_src    = 2'b00;
            imm_src    = 2'b00;
            alu_src    = 1'b0;
            mem_to_reg = 1'b0;
            reg_w      = 1'b0;
            mem_w      = 1'b0;
            branch     = 1'b0;
            alu_op     = 1'b0;
            alu_ctrl   = 2'b00;
            flag_w     = 2'b00;

            case (op)
                2'b00: begin
                    // Data-processing (register or immediate)
                    reg_src    = 2'b00;
                    imm_src    = 2'b00;
                    alu_src    = funct[5];
                    mem_to_reg = 1'b0;
                    reg_w      = 1'b1;
                    mem_w      = 1'b0;
                    branch     = 1'b0;
                    alu_op     = 1'b1;
                end
                2'b01: begin
                    // Memory access: LDR (funct[0]=1) / STR (funct[0]=0)
                    // Note: MemtoReg=1 for both LDR and STR in RTL (don't care for STR since RegW=0)
                    if (funct[0]) begin
                        reg_src    = 2'b00;
                        imm_src    = 2'b01;
                        alu_src    = 1'b1;
                        mem_to_reg = 1'b1;
                        reg_w      = 1'b1;
                        mem_w      = 1'b0;
                        branch     = 1'b0;
                        alu_op     = 1'b0;
                    end else begin
                        reg_src    = 2'b10;
                        imm_src    = 2'b01;
                        alu_src    = 1'b1;
                        mem_to_reg = 1'b1;
                        reg_w      = 1'b0;
                        mem_w      = 1'b1;
                        branch     = 1'b0;
                        alu_op     = 1'b0;
                    end
                end
                2'b10: begin
                    // Branch
                    reg_src    = 2'b01;
                    imm_src    = 2'b10;
                    alu_src    = 1'b1;
                    mem_to_reg = 1'b0;
                    reg_w      = 1'b0;
                    mem_w      = 1'b0;
                    branch     = 1'b1;
                    alu_op     = 1'b0;
                end
                default: begin
                    reg_src    = 2'bxx;
                    imm_src    = 2'bxx;
                    alu_src    = 1'bx;
                    mem_to_reg = 1'bx;
                    reg_w      = 1'bx;
                    mem_w      = 1'bx;
                    branch     = 1'bx;
                    alu_op     = 1'bx;
                end
            endcase

            if (alu_op) begin
                case (funct[4:1])
                    4'b0100: alu_ctrl = 2'b00; // ADD
                    4'b0010: alu_ctrl = 2'b01; // SUB
                    4'b0000: alu_ctrl = 2'b10; // AND
                    4'b1100: alu_ctrl = 2'b11; // ORR
                    default: alu_ctrl = 2'bxx;
                endcase
                flag_w[1] = funct[0];
                flag_w[0] = funct[0] && ((alu_ctrl == 2'b00) || (alu_ctrl == 2'b01));
            end

            pcs = ((rd == 4'hF) && reg_w) || branch;

            // Datapath computation
            pc_plus4 = ref_PC + 32'd4;
            pc_plus8 = ref_PC + 32'd8;

            ra1 = reg_src[0] ? 4'hF : rn;
            ra2 = reg_src[1] ? rd   : rm;

            exp_SrcA      = (ra1 == 4'hF) ? pc_plus8 : ref_RF[ra1];
            exp_WriteData = (ra2 == 4'hF) ? pc_plus8 : ref_RF[ra2];

            case (imm_src)
                2'b00:   ext_imm = {24'b0, instr[7:0]};
                2'b01:   ext_imm = {20'b0, instr[11:0]};
                2'b10:   ext_imm = {{6{instr[23]}}, instr[23:0], 2'b00};
                default: ext_imm = 32'hxxxxxxxx;
            endcase

            exp_SrcB = alu_src ? ext_imm : exp_WriteData;

            // ALU execution
            c_flag  = 1'b0;
            v_flag  = 1'b0;
            alu_tmp = 33'b0;
            case (alu_ctrl)
                2'b00: begin
                    alu_tmp       = {1'b0, exp_SrcA} + {1'b0, exp_SrcB};
                    exp_ALUResult = alu_tmp[31:0];
                    c_flag        = alu_tmp[32];
                    v_flag        = (~(exp_SrcA[31] ^ exp_SrcB[31])) & (exp_ALUResult[31] ^ exp_SrcA[31]);
                end
                2'b01: begin
                    alu_tmp       = {1'b0, exp_SrcA} + {1'b0, ~exp_SrcB} + 33'd1;
                    exp_ALUResult = alu_tmp[31:0];
                    c_flag        = alu_tmp[32];
                    v_flag        = (exp_SrcA[31] ^ exp_SrcB[31]) & (exp_ALUResult[31] ^ exp_SrcA[31]);
                end
                2'b10: begin
                    exp_ALUResult = exp_SrcA & exp_SrcB;
                end
                2'b11: begin
                    exp_ALUResult = exp_SrcA | exp_SrcB;
                end
                default: begin
                    exp_ALUResult = 32'hxxxxxxxx;
                end
            endcase

            n_flag       = exp_ALUResult[31];
            z_flag       = (exp_ALUResult == 32'h00000000);
            exp_ALUFlags = {n_flag, z_flag, c_flag, v_flag};

            // Data memory combinational read
            word_idx = exp_ALUResult[31:2];
            if (word_idx < 30'd64)
                exp_ReadData = ref_DMEM[word_idx];
            else
                exp_ReadData = 32'h00000000;

            exp_Result = mem_to_reg ? exp_ReadData : exp_ALUResult;

            // Condition gating
            exp_CondEx   = eval_cond(cond, ref_Flags);
            exp_RegWrite = reg_w  & exp_CondEx;
            exp_MemWrite = mem_w  & exp_CondEx;
            exp_PCSrc    = pcs    & exp_CondEx;
            flag_write   = flag_w & {2{exp_CondEx}};

            exp_PCNext          = exp_PCSrc ? exp_Result : pc_plus4;
            exp_FlagsNext[3:2]  = flag_write[1] ? exp_ALUFlags[3:2] : ref_Flags[3:2];
            exp_FlagsNext[1:0]  = flag_write[0] ? exp_ALUFlags[1:0] : ref_Flags[1:0];
        end
    endtask

    // Commit architectural state at rising clock edge
    task commit_cycle();
        logic [29:0] word_idx;
        begin
            ref_PC    = exp_PCNext;
            ref_Flags = exp_FlagsNext;
            if (exp_RegWrite && (exp_Rd != 4'hF)) begin
                ref_RF[exp_Rd] = exp_Result;
            end
            if (exp_MemWrite) begin
                word_idx = exp_ALUResult[31:2];
                if (word_idx < 30'd64) begin
                    ref_DMEM[word_idx] = exp_WriteData;
                end
            end
        end
    endtask

endmodule
