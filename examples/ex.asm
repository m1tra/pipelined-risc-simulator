
.text
j main
j handler

main:
addi r4, r0, 5
j main


handler:
addi r1, r0, 0x80
lbu  r2, [r1+0]
sb   r2, [r0+0x84]
halt
