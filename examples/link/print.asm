.global print
.extern message

.text
print:
    lw   r1, [r0+ptr]
    lbu  r2, [r1]

loop:
    beq  r2, r0, done
    lbu  r3, [r1+1]
    sb   r3, [r0+0x84]
    addi r1, r1, 1
    addi r2, r2, -1
    j    loop

done:
    ret

.data
ptr: .word message
