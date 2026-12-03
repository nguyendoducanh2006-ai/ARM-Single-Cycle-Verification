; Suite 6: Full 7-Instruction Data-Dependent Integration Program
; Covers ADD, SUB, AND, ORR, LDR, STR, BEQ (not-taken + taken), B
; Sentinel: MemWrite && DataAdr == 252 && WriteData == 0xA5

00: E04F000F    SUB  R0, R15, R15        ; R0 = 0
04: E5901000    LDR  R1, [R0, #0]        ; R1 = 20
08: E5902004    LDR  R2, [R0, #4]        ; R2 = 15
0C: E0813002    ADD  R3, R1, R2          ; R3 = 20 + 15 = 35
10: E2434005    SUB  R4, R3, #5          ; R4 = 35 - 5 = 30
14: E204500F    AND  R5, R4, #0x0F       ; R5 = 30 & 0x0F = 14
18: E3856010    ORR  R6, R5, #0x10       ; R6 = 14 | 0x10 = 30
1C: E5806010    STR  R6, [R0, #16]       ; dmem[16] = 30
20: E5907010    LDR  R7, [R0, #16]       ; R7 = 30 (read-back)
24: E2578014    SUBS R8, R7, #20         ; R8 = 10 (Z=0)
28: 0A000000    BEQ  0x30                ; NOT TAKEN (Z=0)
2C: E0877008    ADD  R7, R7, R8          ; R7 = 30 + 10 = 40
30: E2579028    SUBS R9, R7, #40         ; R9 = 0 (Z=1)
34: 0A000000    BEQ  0x3C                ; TAKEN -> skip trap
38: E2807063    ADD  R7, R0, #99         ; TRAP (skipped)
3C: E5807014    STR  R7, [R0, #20]       ; dmem[20] = 40
40: EA000000    B    0x48                ; forward B -> skip trap
44: E2807058    ADD  R7, R0, #88         ; TRAP (skipped)
48: E590A014    LDR  R10, [R0, #20]      ; R10 = 40 (read-back)
4C: E28AE07D    ADD  R14, R10, #0x7D     ; R14 = 40 + 125 = 0xA5
50: E580E0FC    STR  R14, [R0, #252]     ; end sentinel @ 252
54: EAFFFFFE    B    .                   ; halt self-loop
