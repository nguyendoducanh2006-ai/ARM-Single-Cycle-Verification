`timescale 1ns/1ps
// ============================================================================
// driver.sv - Clock, Reset, and Memory Initialization Driver
// Compatible with ModelSim Intel FPGA Starter Edition 10.5b & 2020.1
// ============================================================================

module driver (
    output logic clk,
    output logic reset
);

    // 10 ns clock period (100 MHz)
    initial begin
        clk = 1'b0;
        forever #5 clk = ~clk;
    end

    initial begin
        reset = 1'b1;
    end

    // Load instruction memory and optional data memory, clear regfile, assert reset
    task load_and_reset(
        input  string       imem_path,
        input  string       dmem_path,
        input  bit          use_dmem_init,
        output logic [31:0] init_dmem [0:63]
    );
        int i;
        begin
            reset = 1'b1;

            // Clear instruction memory and load test program
            for (i = 0; i < 64; i = i + 1) begin
                dut.imem.RAM[i] = 32'h00000000;
            end
            $readmemh(imem_path, dut.imem.RAM);

            // Clear data memory and optionally load initial data
            for (i = 0; i < 64; i = i + 1) begin
                dut.dmem.RAM[i] = 32'h00000000;
            end
            if (use_dmem_init) begin
                $readmemh(dmem_path, dut.dmem.RAM);
            end

            // Copy initial DMEM contents for reference model
            for (i = 0; i < 64; i = i + 1) begin
                init_dmem[i] = dut.dmem.RAM[i];
            end

            // Clear architectural register file R0..R14 before test start
            for (i = 0; i < 15; i = i + 1) begin
                dut.arm.dp.rf.rf[i] = 32'h00000000;
            end

            // Hold reset across 2 rising clock edges, then drop 2 ns after posedge
            // (between posedges, before next negedge)
            repeat (2) @(posedge clk);
            #2;
            reset = 1'b0;
        end
    endtask

    // Mid-simulation hardware reset pulse:
    // Asserts reset=1 for 2 clock cycles WITHOUT clearing rf or dmem,
    // verifying true architectural hardware reset (PC=0, Flags=0).
    task pulse_mid_reset();
        begin
            reset = 1'b1;
            repeat (2) @(posedge clk);
            #2;
            reset = 1'b0;
        end
    endtask

endmodule
