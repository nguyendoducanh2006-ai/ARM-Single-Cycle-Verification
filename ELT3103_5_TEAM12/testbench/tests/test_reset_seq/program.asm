; Suite 7: Sequential Program for Mid-Run Reset & Clean Restart Verification
; Run 6 cycles -> PC=0x18, Flags=1000 -> assert reset -> verify PC=0, Flags=0 -> restart
; Sentinel: MemWrite && DataAdr == 252 && WriteData == 0xA6

00: E04F000F    SUB  R0, R15, R15        ; 0x00: R0 = 0
04: E2801001    ADD  R1, R0, #1          ; 0x04: R1 = 1
08: E2512002    SUBS R2, R1, #2          ; 0x08: R2 = -1, Flags = 1000 (N=1)
0C: E2812002    ADD  R2, R1, #2          ; 0x0C: R2 = 3 (Flags stays 1000)
10: E2823003    ADD  R3, R2, #3          ; 0x10: R3 = 6
14: E5801000    STR  R1, [R0, #0]        ; 0x14: dmem[0] = 1 (cycle 6 ends here)
18: E5802004    STR  R2, [R0, #4]        ; 0x18: dmem[4] = 3
1C: E5803008    STR  R3, [R0, #8]        ; 0x1C: dmem[8] = 6
20: E2834004    ADD  R4, R3, #4          ; 0x20: R4 = 10
24: E580400C    STR  R4, [R0, #12]       ; 0x24: dmem[12] = 10
28: E2845005    ADD  R5, R4, #5          ; 0x28: R5 = 15
2C: E5805010    STR  R5, [R0, #16]       ; 0x2C: dmem[16] = 15
30: E5906008    LDR  R6, [R0, #8]        ; 0x30: R6 = 6
34: E0857006    ADD  R7, R5, R6          ; 0x34: R7 = 21
38: E207800F    AND  R8, R7, #0x0F       ; 0x38: R8 = 5
3C: E38890A0    ORR  R9, R8, #0xA0       ; 0x3C: R9 = 0xA5
40: E280E0A6    ADD  R14, R0, #0xA6      ; 0x40: sentinel code 0xA6
44: E580E0FC    STR  R14, [R0, #252]     ; 0x44: end sentinel @ 252
48: EAFFFFFE    B    .                   ; 0x48: halt self-loop
