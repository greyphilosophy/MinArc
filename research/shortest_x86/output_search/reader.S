.ifndef LIT
.set LIT,128
.set SPLIT,192
.set COMPACT,0
.endif
.global _start
.ifdef PREDICT
.global emit,packet
.endif
.bss
buffer: .skip SIZE
.text
_start:
.ifdef PREDICT
    call decode
    ud2
emit:
    mov %rdi,%rsi
.endif
    mov $buffer,%edi
.ifndef PREDICT
    mov $stream,%esi
.endif
next:
    lodsb
    movzbl %al,%ecx
.if MASK & 2
    cmp $SPLIT,%al
    jae copy
.endif
.if MASK & 1
    cmp $LIT,%al
    jae affine
.endif
    inc %ecx
    rep movsb
    jmp check
.if MASK & 1
affine:
    sub $(LIT-3),%ecx
    lodsw
again:
    stosb
    add %ah,%al
    loop again
    jmp check
.endif
.if MASK & 2
copy:
    sub $(SPLIT-4),%ecx
    movzwl (%rsi),%edx
.if COMPACT
    add $2,%esi
    btr $15,%edx
    jnc near
    movzbl (%rsi),%eax
    inc %esi
    shl $15,%eax
    or %eax,%edx
near:
.else
    movzbl 2(%rsi),%eax
    shl $16,%eax
    or %eax,%edx
    add $3,%esi
.endif
    push %rsi
    mov %edi,%esi
    sub %edx,%esi
    rep movsb
    pop %rsi
.endif
check:
    cmp $buffer+SIZE,%edi
    jb next
    mov $buffer,%esi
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
stream:
packet:
    .incbin "packet"
