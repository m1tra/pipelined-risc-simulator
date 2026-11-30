; TODO прокинуть в другой файл этот макрос для демонстрации импортов

.macro print pointer, exit
    addi r1, r0, pointer ; what_pointer
    addi r13, r0, -1 ; error
    lbu r2, [r1+0] ; len
    addi r1, r1, 1

    print_string:
    
        beq r2, r0, exit
        lbu r3, [r1+0]
        sb r3, [r0+0x84]
        addi r2, r2, -1
        addi r1,r1,1
        j print_string
    
.endm

.text
j main
j handler

main:
    addi r1, r0, -1 ;len
    addi r13, r0, -1
    addi r2, r0, buffer
    addi r3, r0, 0

    wait_string:
    j wait_string

is_end:
    @print buffer, end_print

end_print:
    halt

handler:
    beq r1, r13, is_len
    lbu r4, [r0+0x80]
    sb r4, [r2+0]
    addi r3, r3, 1
    beq r1, r3, is_end
    addi r2, r2, 1
    iret
    is_len:
    lbu r4, [r0+0x80]
    add r1, r0, r4
    sb  r4, [r2+0]
    addi r2, r2, 1     
    iret

.data 
buffer: .byte 0x00


