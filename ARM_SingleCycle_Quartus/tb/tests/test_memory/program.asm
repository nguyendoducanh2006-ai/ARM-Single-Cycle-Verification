; Suite 4: LDR / STR Multi-Address, Pre-Indexed Offset, Overwrite & Read-Back
; Sentinel: MemWrite && DataAdr == 252 && WriteData == 0xA3

00: E04F000F    SUB  R0, R15, R15        ; R0 = 0
04: E5901000    LDR  R1, [R0, #0]        ; R1 = 0x00000000 (zero pattern)
08: E5902004    LDR  R2, [R0, #4]        ; R2 = 0xCAFEBABE
0C: E5903008    LDR  R3, [R0, #8]        ; R3 = 0x12345678
10: E590400C    LDR  R4, [R0, #12]       ; R4 = 0xDEADBEEF
14: E2805020    ADD  R5, R0, #32         ; R5 = base 0x20
18: E2826001    ADD  R6, R2, #1          ; R6 = 0xCAFEBABF
1C: E5802010    STR  R2, [R0, #16]       ; dmem[16] = 0xCAFEBABE
20: E5803014    STR  R3, [R0, #20]       ; dmem[20] = 0x12345678
24: E5854000    STR  R4, [R5, #0]        ; dmem[32] = 0xDEADBEEF
28: E5856004    STR  R6, [R5, #4]        ; dmem[36] = 0xCAFEBABF
2C: E280705A    ADD  R7, R0, #0x5A       ; R7 = 0x0000005A
30: E5807010    STR  R7, [R0, #16]       ; OVERWRITE dmem[16] = 0x0000005A
34: E0448003    SUB  R8, R4, R3          ; R8 = 0xCC796877
38: E5858000    STR  R8, [R5, #0]        ; OVERWRITE dmem[32] = 0xCC796877
3C: E5909010    LDR  R9, [R0, #16]       ; read-back dmem[16] = 0x0000005A
40: E590A014    LDR  R10, [R0, #20]      ; read-back dmem[20] = 0x12345678
44: E595B000    LDR  R11, [R5, #0]       ; read-back dmem[32] = 0xCC796877
48: E595C004    LDR  R12, [R5, #4]       ; read-back dmem[36] = 0xCAFEBABF
4C: E059D007    SUBS R13, R9, R7         ; verify overwrite read-back == 0
50: E280E0A3    ADD  R14, R0, #0xA3      ; sentinel code 0xA3
54: E580E0FC    STR  R14, [R0, #252]     ; end sentinel @ 252
58: EAFFFFFE    B    .                   ; halt self-loop
