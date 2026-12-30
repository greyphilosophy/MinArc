.section .rodata
.global packet
packet:
.incbin "payload"
.global packet_end
packet_end:
.section .note.GNU-stack,"",@progbits
#ifdef LEVEL
.section .rodata
.global program
program:
.incbin "program"
.global tile
tile:
.incbin "tile"
#endif
