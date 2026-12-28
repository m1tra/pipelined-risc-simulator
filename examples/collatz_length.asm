; - n even: n = n // 2
; - n odd: n = 3 * n + 1

    j    main
    j    handler

.org 0x88

handler:
    lbu  r13, [r0+0x80]
    sw   r13, [r0+val]
    iret

main:
    beq  r13, r0, main

find_length:
    di
    addi r1, r0, 0                  ; counter
    addi r4, r0, 1

get_len:
    lw   r2, [r0+val]
    beq  r2, r4, end
    addi r1, r1, 1
    and  r3, r2, r4                 ; 111 & 001 1
    beq  r4, r3, odd
    call is_even
    j    get_len

odd:
    call is_odd
    j    get_len

end:
    sb   r1, [r0+0x84]
    halt

is_even:
    addi r3, r0, 2
    div  r2, r2, r3
    sw   r2, [r0+val]
    ret

is_odd:
    addi r3, r0, 3
    mul  r2, r2, r3
    addi r2, r2, 1
    sw   r2, [r0+val]
    ret

.data
val: .word 0
