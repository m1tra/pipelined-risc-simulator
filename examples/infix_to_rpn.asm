.text
    j    wait_input
    j    handler

.org 0x88

handler:
    lbu  r4, [r0+0x80]
    sb   r4, [r3+string]
    bne  r3, r0, received
    addi r1, r4, 1                  ; length including the length byte

received:
    addi r3, r3, 1
    iret

wait_input:
    beq  r3, r0, wait_input
    bne  r3, r1, wait_input
    di

main:
    addi r1, r0, string
    lbu  r2, [r1+0]                 ; len string
    addi r1, r1, 1

    addi r5, r0, stack_buf
    addi r6, r0, stack_buf
    addi r15, r0, result_buf
    addi r13, r0, 0

    addi r7, r0, '('
    addi r8, r0, ')'
    addi r9, r0, '+'
    addi r10, r0, '-'
    addi r11, r0, '*'
    addi r12, r0, '/'

parse_letters:
    beq  r2, r0, end_parse_letters
    lbu  r3, [r1+0]
    addi r1, r1, 1
    addi r2, r2, -1

    addi r4, r0, ' '
    bne  r3, r4, is_not_space
    addi r13, r0, 0
    j    parse_letters

is_not_space:
    addi r4, r0, '0'
    blt  r3, r4, not_number
    addi r4, r0, ':'                ; 9+1
    blt  r3, r4, is_number

not_number:
    addi r13, r0, 0
    beq  r3, r7, left_bracket
    beq  r3, r8, right_bracket
    beq  r3, r9, is_operand
    beq  r3, r10, is_operand
    beq  r3, r11, is_operand
    beq  r3, r12, is_operand
    j    end_with_err

is_number:
    addi r4, r0, 1
    beq  r13, r4, number_continue
    addi r4, r0, result_buf
    beq  r15, r4, number_continue
    addi r4, r0, ' '
    sb   r4, [r15+0]
    addi r15, r15, 1

number_continue:
    sb   r3, [r15+0]
    addi r15, r15, 1
    addi r13, r0, 1
    j    parse_letters

left_bracket:
    sb   r3, [r6+0]
    addi r6, r6, 1
    j    parse_letters

is_operand:
is_op_loop:
    beq  r6, r5, push_operand
    addi r6, r6, -1
    lbu  r4, [r6+0]
    beq  r4, r7, skip_operand

    beq  r3, r11, new_is_high
    beq  r3, r12, new_is_high
    j    pop_operator

new_is_high:
    beq  r4, r11, pop_operator
    beq  r4, r12, pop_operator
    j    skip_operand

pop_operator:
    addi r14, r0, result_buf
    beq  r15, r14, emit_popped_operator
    addi r14, r0, ' '
    sb   r14, [r15+0]
    addi r15, r15, 1

emit_popped_operator:
    sb   r4, [r15+0]
    addi r15, r15, 1
    j    is_op_loop

skip_operand:
    addi r6, r6, 1

push_operand:
    sb   r3, [r6+0]
    addi r6, r6, 1
    j    parse_letters

right_bracket:
is_br_loop:
    beq  r6, r5, end_with_err
    addi r6, r6, -1
    lbu  r4, [r6+0]
    beq  r4, r7, parse_letters

    addi r14, r0, result_buf
    beq  r15, r14, emit_br_operator
    addi r14, r0, ' '
    sb   r14, [r15+0]
    addi r15, r15, 1

emit_br_operator:
    sb   r4, [r15+0]
    addi r15, r15, 1
    j    is_br_loop

end_parse_letters:
print_ops:
    beq  r6, r5, end_parse
    addi r6, r6, -1
    lbu  r4, [r6+0]
    beq  r4, r7, end_with_err

    addi r14, r0, result_buf
    beq  r15, r14, emit_stack_operator
    addi r14, r0, ' '
    sb   r14, [r15+0]
    addi r15, r15, 1

emit_stack_operator:
    sb   r4, [r15+0]
    addi r15, r15, 1
    j    print_ops

end_parse:
    add  r4, r0, r15                ; end of result
    addi r15, r0, result_buf

print_output:
    beq  r15, r4, end
    lbu  r3, [r15+0]
    sb   r3, [r0+0x84]
    addi r15, r15, 1
    j    print_output

end_with_err:
    addi r1, r0, -1
    halt

end:
    halt

.data
string:     .space 256
stack_buf:  .space 255
result_buf: .space 510
