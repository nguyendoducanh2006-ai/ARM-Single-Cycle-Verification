; Suite 2: ADD / SUB Boundary, Overflow (V=1), Carry (C=1), Zero & Equal Operands
; Sentinel: MemWrite && DataAdr == 252 && WriteData == 0xA1

00: E04F000F    SUB  R0, R15, R15        ; R0 = 0
04: E5901000    LDR  R1, [R0, #0]        ; R1 = 0x00000000
08: E5902004    LDR  R2, [R0, #4]        ; R2 = 0x7FFFFFFF (INT_MAX)
0C: E5903008    LDR  R3, [R0, #8]        ; R3 = 0x80000000 (INT_MIN)
10: E590400C    LDR  R4, [R0, #12]       ; R4 = 0xFFFFFFFF (-1)
14: E5905010    LDR  R5, [R0, #16]       ; R5 = 0x00000001 (+1)
18: E5906014    LDR  R6, [R0, #20]       ; R6 = 0xFFFFFFFB (-5)
1C: E5907018    LDR  R7, [R0, #24]       ; R7 = 0x00000005 (+5)
20: E2918000    ADDS R8, R1, #0          ; 0 + 0 = 0 (Z=1,C=0,V=0)
24: E0979001    ADDS R9, R7, R1          ; 5 + 0 = 5
28: E251A000    SUBS R10, R1, #0         ; 0 - 0 = 0 (Z=1,C=1,V=0)
2C: E0578007    SUBS R8, R7, R7          ; 5 - 5 = 0 (Z=1,C=1)
30: E0569006    SUBS R9, R6, R6          ; -5 - (-5) = 0 (Z=1,C=1)
34: E086A007    ADD  R10, R6, R7         ; -5 + 5 = 0
38: E286B00A    ADD  R11, R6, #10        ; -5 + 10 = 5
3C: E241C005    SUB  R12, R1, #5         ; 0 - 5 = 0xFFFFFFFB (-5)
40: E2558002    SUBS R8, R5, #2          ; 1 - 2 = 0xFFFFFFFF (-1, N=1,C=0)
44: E5808020    STR  R8, [R0, #32]       ; dmem[32] = 0xFFFFFFFF
48: E0929005    ADDS R9, R2, R5          ; 0x7FFFFFFF+1 = 0x80000000 (N=1,V=1)
4C: E5809024    STR  R9, [R0, #36]       ; dmem[36] = 0x80000000
50: E053A005    SUBS R10, R3, R5         ; 0x80000000-1 = 0x7FFFFFFF (C=1,V=1)
54: E580A028    STR  R10, [R0, #40]      ; dmem[40] = 0x7FFFFFFF
58: E590B01C    LDR  R11, [R0, #28]      ; R11 = 0xFFFFFFFE (-2)
5C: E05BC002    SUBS R12, R11, R2        ; -2 - 0x7FFFFFFF = 0x7FFFFFFF (V=1)
60: E580C02C    STR  R12, [R0, #44]      ; dmem[44] = 0x7FFFFFFF
64: E0948005    ADDS R8, R4, R5          ; 0xFFFFFFFF+1 = 0 (Z=1,C=1,V=0)
68: E5808030    STR  R8, [R0, #48]       ; dmem[48] = 0x00000000
6C: E294900A    ADDS R9, R4, #10         ; 0xFFFFFFFF+10 = 9 (C=1,V=0)
70: E5809034    STR  R9, [R0, #52]       ; dmem[52] = 0x00000009
74: E280E0A1    ADD  R14, R0, #0xA1      ; sentinel code 0xA1
78: E580E0FC    STR  R14, [R0, #252]     ; end sentinel @ 252
7C: EAFFFFFE    B    .                   ; halt self-loop
