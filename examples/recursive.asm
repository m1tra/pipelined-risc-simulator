.macro push reg
    addi sp, sp, -4
    sw   reg, [sp+0]
.endm

.macro pop reg
    lw   reg, [sp+0]
    addi sp, sp, 4
.endm

.macro print_word_hex exit
    add  r11, r10, r0
    addi r7, r0, 28
    addi r8, r0, 15
    addi r9, r0, 10

print_word_hex_loop:
    srl  r10, r11, r7
    and  r10, r10, r8
    bltu r10, r9, print_word_hex_digit
    addi r10, r10, 55
    j    print_word_hex_emit

print_word_hex_digit:
    addi r10, r10, 48

print_word_hex_emit:
    sb   r10, [r0+0x84]
    beq  r7, r0, exit
    addi r7, r7, -4
    j    print_word_hex_loop
.endm

.text
    j    main

.org 0x88

main:
    addi r1, r0, 10
    addi r2, r0, 1
    addi sp, r0, 0x3FF
    addi r4, r0, 1

    call recursive
    add  r10, r4, r0
    @print_word_hex after_print

after_print:
    halt

recursive:
    beq  r2, r1, back

    @push 1
    addi r1, r1, -1

    @push 15
    call recursive
    @pop 15
    @pop 5
    mul  r4, r4, r5

back:
    ret
