; Suite 3: AND / ORR Bitwise Logic, Immediate & Register Forms, Flag Updates
; Sentinel: MemWrite && DataAdr == 252 && WriteData == 0xA2

00: E04F000F    SUB  R0, R15, R15        ; R0 = 0
04: E5901000    LDR  R1, [R0, #0]        ; R1 = 0x00000000
08: E5902004    LDR  R2, [R0, #4]        ; R2 = 0xFFFFFFFF
0C: E5903008    LDR  R3, [R0, #8]        ; R3 = 0x55555555
10: E590400C    LDR  R4, [R0, #12]       ; R4 = 0xAAAAAAAA
14: E5905010    LDR  R5, [R0, #16]       ; R5 = 0x00000001
18: E5906014    LDR  R6, [R0, #20]       ; R6 = 0x80000000
1C: E5907018    LDR  R7, [R0, #24]       ; R7 = 0x0F0F0F0F
20: E0118002    ANDS R8, R1, R2          ; 0x00000000 & 0xFFFFFFFF = 0 (Z=1)
24: E1919002    ORRS R9, R1, R2          ; 0x00000000 | 0xFFFFFFFF = 0xFFFFFFFF (N=1)
28: E013A004    ANDS R10, R3, R4         ; 0x55555555 & 0xAAAAAAAA = 0 (Z=1)
2C: E193B004    ORRS R11, R3, R4         ; 0x55555555 | 0xAAAAAAAA = 0xFFFFFFFF (N=1)
30: E002C005    AND  R12, R2, R5         ; 0xFFFFFFFF & 0x00000001 = 1
34: E0128006    ANDS R8, R2, R6          ; 0xFFFFFFFF & 0x80000000 = 0x80000000 (N=1)
38: E1859006    ORR  R9, R5, R6          ; 0x00000001 | 0x80000000 = 0x80000001
3C: E207A0FF    AND  R10, R7, #0xFF      ; 0x0F0F0F0F & 0xFF = 0x0000000F
40: E387B0F0    ORR  R11, R7, #0xF0      ; 0x0F0F0F0F | 0xF0 = 0x0F0F0FFF
44: E215C000    ANDS R12, R5, #0x00      ; 1 & 0 = 0 (Z=1)
48: E391C0AA    ORRS R12, R1, #0xAA      ; 0 | 0xAA = 0x000000AA (Z=0)
4C: E0038003    AND  R8, R3, R3          ; 0x55555555 & 0x55555555
50: E1849004    ORR  R9, R4, R4          ; 0xAAAAAAAA | 0xAAAAAAAA
54: E5808020    STR  R8, [R0, #32]       ; dmem[32] = 0x55555555
58: E5809024    STR  R9, [R0, #36]       ; dmem[36] = 0xAAAAAAAA
5C: E580A028    STR  R10, [R0, #40]      ; dmem[40] = 0x0000000F
60: E580B02C    STR  R11, [R0, #44]      ; dmem[44] = 0x0F0F0FFF
64: E580C030    STR  R12, [R0, #48]      ; dmem[48] = 0x000000AA
68: E280E0A2    ADD  R14, R0, #0xA2      ; sentinel code 0xA2
6C: E580E0FC    STR  R14, [R0, #252]     ; end sentinel @ 252
70: EAFFFFFE    B    .                   ; halt self-loop
