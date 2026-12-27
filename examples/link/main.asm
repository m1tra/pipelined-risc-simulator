.extern print
.global message

.text
    call print
    halt

.data
message: .pstr "OK"
