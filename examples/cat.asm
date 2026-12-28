.text
    j    main
    j    handler

.org 0x88

main:
    beq  r3, r0, main
    halt

handler:
    lbu  r4, [r0+0x80]
    beq  r1, r0, is_len

    sb   r4, [r0+0x84]
    addi r1, r1, -1
    iret

is_len:
    beq  r4, r0, eof
    add  r1, r0, r4
    iret

eof:
    addi r3, r0, 1
    iret
