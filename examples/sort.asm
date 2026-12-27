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

.macro print_array pointer, exit
    addi r1, r0, pointer
    lbu r2, [r1+0]
    addi r1, r1, 1

    print_array_loop:
        beq r2, r0, exit
        lbu r3, [r1+0]
        addi r4, r0, 10
        bltu r3, r4, print_array_digit
        div r5, r3, r4
        mul r6, r5, r4
        sub r3, r3, r6
        bltu r5, r4, print_array_tens
        div r6, r5, r4
        addi r7, r6, 48
        sb r7, [r0+0x84]
        mul r6, r6, r4
        sub r5, r5, r6
    print_array_tens:
        addi r5, r5, 48
        sb r5, [r0+0x84]
    print_array_digit:
        addi r3, r3, 48
        sb r3, [r0+0x84]
        addi r2, r2, -1
        beq r2, r0, exit
        addi r5, r0, 32
        sb r5, [r0+0x84]
        addi r1, r1, 1
        j print_array_loop
.endm

.text
j main
j handler

.org 0x88
main:
    addi r1, r0, -1 ;len
    addi r13, r0, -1
    addi r2, r0, buffer
    addi r3, r0, 0
    ei

    wait_string:
    bne r1, r3, wait_string

is_in_end:
    di
    @print_array buffer, end_print_in
    end_print_in:
        @print devider, end_print_div
    end_print_div:
        call sort
        @print_array buffer, end_print_sort
    end_print_sort:
        halt

handler:
    beq r1, r13, is_len
    lbu r4, [r0+0x80]
    sb r4, [r2+0]
    addi r3, r3, 1
    addi r2, r2, 1
    iret
    is_len:
    lbu r4, [r0+0x80]
    add r1, r0, r4
    sb  r4, [r2+0]
    addi r2, r2, 1     
    iret

.data 
devider: .pstr '->'
buffer: .space 256



.text 
sort:
addi r1, r0, 0
addi r2, r0, 0
lbu r3,[r0+buffer] ; len
beq r3, r0, end_loop1
addi r13, r3, -1 ; len-1
addi r9, r0, 0

loop1:
addi r9, r9, 1
beq r9, r3, end_loop1
addi r4, r0, buffer
addi r4, r4, 1 
addi r7, r0, 0 ; counter
loop2:
    beq r7, r13, end_loop2
    lbu r5,[r4+0] ; a[i]
    lbu r6,[r4+1] ; a[i+1]
    bge r5, r6, replace
    move:
    addi r4, r4,1
    addi r7, r7,1

    j loop2

replace:
    sb r5, [r4+1]
    sb r6, [r4+0]
    j move


end_loop2:
    
    j loop1
    

end_loop1:
    ret
