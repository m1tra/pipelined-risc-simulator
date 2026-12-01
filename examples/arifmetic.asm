.text
di
j main



.org 0x88
main:
; 0000_0001 FFFF FFFF
; 0000_0000 0000 0001
lui r1, 0xFFFFF
addi r1, r1, 0xFFF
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

    add r6, r3,r4
    add r5, r1, r2

    bgeu r5, r1, not_carry_add

    addi r6, r6, 1

    not_carry_add:

    sw r6, [r0+0x84]
    sw r5, [r0+0x84]
    
    ret

get_sub:

    sub r5, r1, r2
    sub r6, r3, r4

    bgeu r1, r2, not_carry_sub

    addi r6, r6, -1

    not_carry_sub:

    sw r6, [r0+0x84]
    sw r5, [r0+0x84]
    
    ret