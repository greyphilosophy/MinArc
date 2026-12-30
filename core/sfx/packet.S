.section .rodata
.global packet
packet:
.incbin "payload"
.global packet_end
packet_end:
.section .note.GNU-stack,"",@progbits
