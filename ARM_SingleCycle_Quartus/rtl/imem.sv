`timescale 1ns/1ps
// Instruction memory, 64 x 32-bit words.
// The program image is loaded from memfile.dat, one ARM instruction per line.
module imem(
    input  logic [31:0] a,
    output logic [31:0] rd
);
    logic [31:0] RAM [63:0];

    initial begin
        $readmemh("memfile.dat", RAM);
    end

    assign rd = RAM[a[7:2]]; // word aligned (64 words)
endmodule
