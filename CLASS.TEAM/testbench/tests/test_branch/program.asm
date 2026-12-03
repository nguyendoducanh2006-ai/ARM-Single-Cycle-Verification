; Suite 5: Branch Verification (BEQ taken & not-taken, forward B, BGE, BLT, backward BNE loop)
; Sentinel: MemWrite && DataAdr == 252 && WriteData == 0xA4

00: E04F000F    SUB  R0, R15, R15        ; R0 = 0
04: E2801005    ADD  R1, R0, #5          ; R1 = 5
08: E2802005    ADD  R2, R0, #5          ; R2 = 5
0C: E2803000    ADD  R3, R0, #0          ; R3 = 0
10: E0514002    SUBS R4, R1, R2          ; 5 - 5 = 0 (Z=1)
14: 0A000001    BEQ  0x20                ; TAKEN -> skip traps
18: E2833063    ADD  R3, R3, #99         ; TRAP (skipped)
1C: E2833063    ADD  R3, R3, #99         ; TRAP (skipped)
20: E2833001    ADD  R3, R3, #1          ; R3 = 1
24: E2514003    SUBS R4, R1, #3          ; 5 - 3 = 2 (Z=0, N=0, V=0)
28: 0A000001    BEQ  0x34                ; NOT TAKEN (fall through)
2C: E2833002    ADD  R3, R3, #2          ; R3 = 3
30: EA000000    B    0x38                ; forward unconditional B
34: E2833063    ADD  R3, R3, #99         ; TRAP (skipped)
38: AA000000    BGE  0x40                ; TAKEN (N==V)
3C: E2833063    ADD  R3, R3, #99         ; TRAP (skipped)
40: E2504004    SUBS R4, R0, #4          ; 0 - 4 = -4 (N=1, V=0)
44: BA000000    BLT  0x4C                ; TAKEN (N!=V)
48: E2833063    ADD  R3, R3, #99         ; TRAP (skipped)
4C: E2805003    ADD  R5, R0, #3          ; R5 = 3 loop iterations
50: E283300A    ADD  R3, R3, #10         ; loop: R3 += 10
54: E2555001    SUBS R5, R5, #1          ; R5 -= 1
58: 1AFFFFFC    BNE  0x50                ; backward loop (taken x2, not-taken x1)
5C: E5803000    STR  R3, [R0, #0]        ; dmem[0] = 33 (0x21)
60: E280E0A4    ADD  R14, R0, #0xA4      ; sentinel code 0xA4
64: E580E0FC    STR  R14, [R0, #252]     ; end sentinel @ 252
68: EAFFFFFE    B    .                   ; halt self-loop
