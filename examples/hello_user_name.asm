; > What is your name?
; < Alice
; > Hello, Alice!

.macro print pointer, exit
    addi r1, r0, pointer            ; what_pointer
    addi r13, r0, -1                ; error
    lbu  r2, [r1+0]                 ; len
    addi r1, r1, 1

print_string:
    beq  r2, r0, exit
    lbu  r3, [r1+0]
    sb   r3, [r0+0x84]
    addi r2, r2, -1
    addi r1, r1, 1
    j    print_string
.endm

.text
    j    main
    j    handler

.org 0x88

.data
what_string:    .pstr 'What is your name?\n'
greet_string:   .pstr 'Hello, '

.text
main:
    di
    @print what_string, input

input:
    addi r1, r0, -1                 ; len
    addi r2, r0, user_name_buff     ; pointer
    addi r3, r0, 0                  ; ch counter
    addi r4, r0, 0                  ; current letter
    ei

wait_input:
    beq  r1, r3, end
    j    wait_input

end:
    di
    @print greet_string, name_string

name_string:
    @print user_name_buff, end_halt

end_halt:
    addi r4, r0, '!'
    sb   r4, [r0+0x84]
    halt

handler:
    beq  r1, r13, is_len
    lbu  r4, [r0+0x80]
    sb   r4, [r2+0]
    addi r3, r3, 1
    addi r2, r2, 1
    iret

is_len:
    lbu  r4, [r0+0x80]
    add  r1, r0, r4
    sb   r4, [r2+0]
    addi r2, r2, 1
    iret

.data
user_name_buff: .space 256
