`timescale 1ns/1ps
// Data memory, 64 x 32-bit words (Harris & Harris HDL Example 7.14)
module dmem(
    input  logic        clk, we,
    input  logic [31:0] a, wd,
    output logic [31:0] rd
);
    logic [31:0] RAM [63:0];

    assign rd = RAM[a[7:2]]; // word aligned (64 words)

    always_ff @(posedge clk)
        if (we) RAM[a[7:2]] <= wd;
endmodule
