; Suite 1: Exact Harris & Harris Chapter 7 Textbook Program (memfile.dat)
; Sentinel: MemWrite && DataAdr == 100 && WriteData == 7

00: E04F000F    SUB  R0, R15, R15        ; R0 = 0
04: E2802005    ADD  R2, R0, #5          ; R2 = 5
08: E280300C    ADD  R3, R0, #12         ; R3 = 12
0C: E2437009    SUB  R7, R3, #9          ; R7 = 3
10: E1874002    ORR  R4, R7, R2          ; R4 = 3 | 5 = 7
14: E0035004    AND  R5, R3, R4          ; R5 = 12 & 7 = 4
18: E0855004    ADD  R5, R5, R4          ; R5 = 4 + 7 = 11
1C: E0558007    SUBS R8, R5, R7          ; R8 = 11 - 3 = 8 (Z=0, C=1)
20: 0A00000C    BEQ  0x58 (end)          ; NOT taken (Z=0)
24: E0538004    SUBS R8, R3, R4          ; R8 = 12 - 7 = 5 (N=0, V=0 -> GE)
28: AA000000    BGE  0x30 (around)       ; TAKEN -> skip 0x2C
2C: E2805000    ADD  R5, R0, #0          ; skipped
30: E0578002    SUBS R8, R7, R2          ; around: R8 = 3 - 5 = -2 (N=1, V=0 -> LT)
34: B2857001    ADDLT R7, R5, #1         ; R7 = 11 + 1 = 12
38: E0477002    SUB  R7, R7, R2          ; R7 = 12 - 5 = 7
3C: E5837054    STR  R7, [R3, #84]       ; mem[12 + 84 = 96] = 7
40: E5902060    LDR  R2, [R0, #96]       ; R2 = mem[96] = 7
44: E08FF000    ADD  R15, R15, R0        ; PC <- PC+8 = 0x4C (skip 0x48)
48: E280200E    ADD  R2, R0, #14         ; skipped
4C: EA000001    B    0x58 (end)          ; TAKEN -> skip 0x50, 0x54
50: E280200D    ADD  R2, R0, #13         ; skipped
54: E280200A    ADD  R2, R0, #10         ; skipped
58: E5802064    STR  R2, [R0, #100]      ; end: mem[100] = 7 (sentinel)
