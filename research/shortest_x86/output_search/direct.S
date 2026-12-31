.global _start,emit,packet
.text
_start:
    call decode
    ud2
emit:
    mov %rdi,%rsi
    mov $SIZE,%edx
write:
    mov $1,%eax
    mov %eax,%edi
    syscall
    test %eax,%eax
    jle fail
    add %eax,%esi
    sub %eax,%edx
    jne write
    xor %edi,%edi
    jmp exit
fail:
    mov $1,%edi
exit:
    mov $60,%eax
    syscall
packet:
    .incbin "packet"
