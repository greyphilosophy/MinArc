.section .stream,"a"
.global packet,packet_end
packet:
.incbin "payload"
packet_end:
.section .note.GNU-stack,"",@progbits
