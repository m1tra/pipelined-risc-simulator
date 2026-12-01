; Convert an infix expression into Reverse Polish Notation.
; The recommended algorithm is the shunting-yard algorithm: numbers go
; directly to the output, operators are pushed to a stack and popped
; from it according to their priority.
; Examples:
; - "1 + 2 * 3" -> "1 2 3 * +"
; - "(1 + 2) * 3" -> "1 2 + 3 *"
; - Allowed tokens: non-negative decimal numbers, `+`, `-`, `*`, `/`,
;   parentheses and spaces.
; - Priority: `*` and `/` are higher than `+` and `-`, operators with
;   the same priority are left associative.
; - Output tokens are separated by exactly one space.
; - Result string should be represented as a correct C string.
; - Buffer size for the result -- `0x40`, starts from `0x00`.
; - End of input -- new line.
; - Unknown character or unbalanced parentheses: return -1.
; Python example args:
;     input (str): The input string till new line.
; Returns:
;     tuple: A tuple containing the RPN string and the remaining input.



