.text
    di
    j    main

.macro print pointer, exit
    addi r1, r0, pointer
    lbu  r2, [r1+0]
    addi r1, r1, 1

print_string:
    beq  r2, r0, exit
    lbu  r3, [r1+0]
    sb   r3, [r0+0x84]
    addi r2, r2, -1
    addi r1, r1, 1
    j    print_string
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

.org 0x88

main:
    ; 0000_0001 FFFF FFFF
    ; 0000_0000 0000 0001
    addi r1, r0, -1
    addi r2, r2, 1
    addi r3, r3, 1
    addi r4, r4, 0
    call get_sum

    ; 0000_0001 0000_0000
    ; 0000_0000 0000_0001
    addi r1, r0, 0
    addi r2, r0, 1
    addi r3, r0, 1
    addi r4, r0, 0
    call get_sub
    halt

get_sum:
    add  r6, r3, r4
    add  r5, r1, r2
    bgeu r5, r1, not_carry_add
    addi r6, r6, 1

not_carry_add:
    @print sum_label, sum_high

sum_high:
    add  r10, r6, r0
    @print_word_hex sum_low

sum_low:
    add  r10, r5, r0
    @print_word_hex sum_end

sum_end:
    addi r12, r0, 10
    sb   r12, [r0+0x84]
    ret

get_sub:
    sub  r5, r1, r2
    sub  r6, r3, r4
    bgeu r1, r2, not_carry_sub
    addi r6, r6, -1

not_carry_sub:
    @print sub_label, sub_high

sub_high:
    add  r10, r6, r0
    @print_word_hex sub_low

sub_low:
    add  r10, r5, r0
    @print_word_hex sub_end

sub_end:
    addi r12, r0, 10
    sb   r12, [r0+0x84]
    ret

.data
sum_label: .pstr 'SUM 0x'
sub_label: .pstr 'SUB 0x'
