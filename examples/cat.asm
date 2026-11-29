
.text
j main
j handler

main:
bne r3, r0, loop
addi r3, r0, 3 ; потенциально бесконечный ввод - изменить константу на любое другое число
loop:
beq r3,r5,end
j loop


handler:
addi r1, r0, 0x80
lbu  r2, [r1+0]
sb   r2, [r0+0x84]
addi r5, r5, 1
iret

end:
halt

