// MinArc's 32-mask prefix reader, scalar SSE2. The linked segment sizes
// include every table, filter parameter and arithmetic termination byte.
.intel_syntax noprefix
.bss
.balign 16
counts: .skip 33554432
weights: .skip 819200
masks: .skip 256
features: .skip 128
cells: .skip 128
banks: .skip 16
outbuf: .skip LENGTH
.text
.global start
start:
    cld
    mov esi,offset digits
    mov edi,offset masks
    xor eax,eax
1:  lodsb
    cmp al,66
    je 2f
    shl QWORD PTR [rdi],8
    mov [rdi],al
    jmp 1b
2:  add edi,8
    cmp esi,offset digits_end
    jb 1b
    mov eax,[prior]
    mov edi,offset weights
    mov ecx,6400*32
    rep stosd
    mov r15d,offset packet
    mov r14d,[r15]
    bswap r14d
    add r15d,4
    xor r12d,r12d
    or r13d,-1
    mov rbx,0x9e3779b97f4a7c15
    xor r8d,r8d
    mov r9d,offset outbuf
.byte_loop:
    mov r10d,1
    xor r11d,r11d
.bit_loop:
    mov edi,offset banks
    mov eax,r10d
    shl eax,7
    add eax,offset weights
    stosd
    mov edx,r8d
    mov ecx,256
3:  movzx eax,dl
    lea eax,[r11+rax*8]
    add eax,ecx
    shl eax,7
    add eax,offset weights
    stosd
    shr edx,8
    add ecx,2048
    cmp ecx,6400
    jb 3b

    xor ecx,ecx
    movss xmm5,[alpha]
.feature:
    mov rax,[masks+rcx*8]
    and rax,r8
    imul rax,rbx
    lea rax,[rax+rcx+1]
    imul rax,rbx
    add rax,r10
    imul rax,rbx
    shr rax,42
    lea eax,[counts+rax*8]
    mov [cells+rcx*4],eax
    movss xmm0,[rax+4]
    addss xmm0,xmm5
    movd edx,xmm0
    movss xmm0,[rax]
    addss xmm0,xmm5
    movd eax,xmm0
    sub edx,eax
    cvtsi2ss xmm0,edx
    movss [features+rcx*4],xmm0
    inc ecx
    cmp ecx,32
    jb .feature

    // Preserve C summation order, including between the four banks.
    xorps xmm1,xmm1
    xor edx,edx
4:  mov edi,[banks+rdx]
    xor ecx,ecx
5:  movss xmm0,[features+rcx]
    mulss xmm0,[rdi+rcx]
    addss xmm1,xmm0
    add ecx,4
    cmp cl,128
    jb 5b
    add edx,4
    cmp edx,16
    jb 4b
    minss xmm1,[upper]
    maxss xmm1,[lower]
    cvttss2si eax,xmm1
    add eax,0x3f800000
    movd xmm1,eax
    movss xmm0,[one]
    addss xmm0,xmm1
    divss xmm1,xmm0
    movss xmm0,[scale]
    mulss xmm0,xmm1
    cvttss2si eax,xmm0
    inc eax
    mov edx,r13d
    sub edx,r12d
    imul rax,rdx
    shr rax,16
    add eax,r12d
    xor ebp,ebp
    cmp r14d,eax
    setbe bpl
    cmovbe r13d,eax
    lea eax,[rax+1]
    cmova r12d,eax
    lea r10d,[rbp+r10*2]

    cvtsi2ss xmm2,ebp
    subss xmm2,xmm1
    mulss xmm2,[rate]
    xor edx,edx
6:  mov edi,[banks+rdx]
    movss xmm1,[rates+rdx]
    mulss xmm1,xmm2
    shufps xmm1,xmm1,0
    xor ecx,ecx
7:  movaps xmm0,[features+rcx]
    mulps xmm0,xmm1
    addps xmm0,[rdi+rcx]
    movaps [rdi+rcx],xmm0
    add ecx,16
    cmp cl,128
    jb 7b
    add edx,4
    cmp edx,16
    jb 6b

    xor ecx,ecx
8:  mov edi,[cells+rcx]
    lea edi,[rdi+rbp*4]
    movss xmm0,[one]
    addss xmm0,[rdi]
    movss [rdi],xmm0
    xor edi,4
    movss xmm0,[decay]
    mulss xmm0,[rdi]
    addss xmm0,[one]
    minss xmm0,[rdi]
    movss [rdi],xmm0
    add ecx,4
    cmp cl,128
    jb 8b

9:  mov eax,r12d
    xor eax,r13d
    shr eax,24
    jnz .next
    shl r12d,8
    shl r13d,8
    or r13b,255
    shl r14d,8
    mov r14b,[r15]
    inc r15
    jmp 9b
.next:
    inc r11d
    cmp r11d,8
    jb .bit_loop
    shl r8,8
    movzx eax,r10b
    or r8,rax
    mov [r9],al
    inc r9
    cmp r9d,offset outbuf+LENGTH
    jb .byte_loop
    cmp r15d,offset packet+PACKED
    jne .fail
#ifdef FILTER_SIZE
    mov edi,offset outbuf
.filter:
    mov eax,[rdi]
    and eax,0xfffffffe
    cmp eax,232
    // Check bytes 1 and 2 for zero, byte 3 for nonzero.
    jbe .advance
    and eax,0xffffff
    cmp eax,232
    jne .advance
    mov eax,[rdi+1]
    bswap eax
    sub eax,edi
    add eax,offset outbuf-5
    mov [rdi+1],eax
    add edi,4
.advance:
    inc edi
    cmp edi,offset outbuf+FILTER_SIZE-4
    jb .filter
#endif
#ifdef CHECK
    mov edi,1
#else
    mov eax,319
    mov edi,offset name
    mov esi,1
    syscall
    mov edi,eax
#endif
    mov esi,offset outbuf
    mov edx,LENGTH
    call .send
    mov esi,r15d
    mov edx,offset packet_end
    sub edx,esi
    call .send
#ifdef CHECK
    xor edi,edi
    mov eax,60
    syscall
#else
    xor r10d,r10d
    push r10
    push offset name
    mov rdx,rsp
    mov esi,offset name+6
    mov r8d,4096
    mov eax,322
    syscall
#endif
.fail:
    ud2
.send:
    mov eax,1
    syscall
    cmp eax,-4
    je .send
    test eax,eax
    jle .fail
    add rsi,rax
    sub rdx,rax
    jnz .send
    ret
name: .asciz "minarc"
prior: .float 0.014
alpha: .float 0.05
upper: .float 120000000
lower: .float -120000000
one: .float 1
scale: .float 65534
rate: .float 1e-10
rates: .float 0.32,2,1.48,1.24
decay: .float 0.09
digits: .incbin "digits"
digits_end:
.global packet,packet_end
packet: .incbin "payload"
packet_end:
.section .note.GNU-stack,"",@progbits
