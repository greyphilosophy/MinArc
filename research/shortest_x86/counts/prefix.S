// MinArc's 32-mask prefix reader, scalar SSE2. The linked segment sizes
// include every table, filter parameter and arithmetic termination byte.
.intel_syntax noprefix
.bss
.balign 16
counts: .skip 33554432
weights: .skip 819200
cells: .skip 128
banks: .skip 16
features: .skip 128
masks: .skip 256
outbuf: .skip LENGTH
.text
.global start
start:
    cld
    mov esi,offset digits
    mov edi,offset masks
    push 32
    pop rcx
1: lodsb
    cmp al,66
    je 2f
    shl QWORD PTR [rdi],8
    mov [rdi],al
    jmp 1b
2: add edi,8
    loop 1b
    push rdi
    sub esi,NDIGITS+16
#ifdef MOVING
    movss xmm6,[rsi-16]
#endif
    mov eax,[rsi-32]
    mov edi,offset weights
    mov ecx,6400*32
    rep stosd
    lea ebx,[rdi+32]
    lea r15d,[rsi+NDIGITS+20]; mov r14d,[r15-4]; bswap r14d
    xor ebp,ebp
    or r13d,-1
    mov r9,0x9e3779b97f4a7c15
    xor r8d,r8d
    pop rdi
    push rdi
.byte_loop:
#ifdef MOVING
    cmp edi,offset outbuf+FILTER_SIZE
    jb 20f
    mov rax,[rdi-25]
    shl r8,40
    shrd r8,rax,40
20:
#endif
    push rdi
    push 1; pop r10
    xor r11d,r11d
.bit_loop:
    lea edi,[rbx+96]
    mov eax,r10d
    shl eax,7
    add eax,offset weights
    stosd
    mov edx,r8d
    xor ecx,ecx; inc ch
3:  movzx eax,dl
    lea eax,[r11+rax*8]
    add eax,ecx
    shl eax,7
    add eax,offset weights
    stosd
    shr edx,8
    add ch,8
    cmp ch,25
    jb 3b
    xor ecx,ecx
    movss xmm5,[rsi-28]
.feature:
    mov rax,[rbx+240+rcx*8]
    and rax,r8
#ifdef SLOT
    cmp ecx,SLOT
    jne 21f
    popcnt rax,rax
#ifdef DIFFERENCE
    movzx edx,r8b
    popcnt edx,edx
    sub rax,rdx
#endif
21:
#endif
#ifdef WALSH
    cmp ecx,14
    jne 11f
    popcnt rax,rax
    and eax,1
11:
#endif
    imul rax,r9
    lea rax,[rax+rcx+1]
    imul rax,r9
    add rax,r10
    imul rax,r9
    shr rax,42
    lea eax,[counts+rax*8]
    mov [rbx-32+rcx*4],eax
    movss xmm0,[rax+4]
    addss xmm0,xmm5
    movd edx,xmm0
    movss xmm0,[rax]
    addss xmm0,xmm5
    movd eax,xmm0
    sub edx,eax
    cvtsi2ss xmm0,edx
    movss [rbx+112+rcx*4],xmm0
    inc ecx
    cmp ecx,32
    jb .feature
    // Preserve C summation order, including between the four banks.
    xorps xmm1,xmm1
    push 112; pop rdx
4:  mov edi,[rbx+96+rdx-112]
    xor ecx,ecx
5:  movss xmm0,[rbx+112+rcx]
    mulss xmm0,[rdi+rcx]
    addss xmm1,xmm0
    add cl,4
    jns 5b
    add dl,4
    jno 4b
    minss xmm1,[rsi-24]
    maxss xmm1,[rsi-20]
    cvttss2si eax,xmm1
    add eax,0x3f800000
    movd xmm1,eax
#ifdef MOVING
    movaps xmm0,xmm6
#else
    movss xmm0,[rsi-16]
#endif
    addss xmm0,xmm1
    divss xmm1,xmm0
    movss xmm0,[rsi-12]
    mulss xmm0,xmm1
    cvttss2si eax,xmm0
    inc eax
    mov edx,r13d
    sub edx,ebp
    imul rax,rdx
    shr rax,16
    add eax,ebp
    xor r12d,r12d
    cmp r14d,eax
    setbe r12b
    cmovbe r13d,eax
    lea eax,[rax+1]
    cmova ebp,eax
    lea r10d,[r12+r10*2]
    cvtsi2ss xmm2,r12d
    subss xmm2,xmm1
    mulss xmm2,[rsi-8]
    push 112; pop rdx
6:  mov edi,[rbx+96+rdx-112]
    movss xmm1,[rsi-116+rdx]
    mulss xmm1,xmm2
    shufps xmm1,xmm1,0
    xor ecx,ecx
7:
    movaps xmm0,[rbx+112+rcx]
    mulps xmm0,xmm1
    addps xmm0,[rdi+rcx]
    movaps [rdi+rcx],xmm0
    add cl,16
    jns 7b
    add dl,4
    jno 6b
    xor ecx,ecx
8:  mov edi,[rbx-32+rcx]
    lea edi,[rdi+r12*4]
#ifdef MOVING
    movaps xmm0,xmm6
#else
    movss xmm0,[rsi-16]
#endif
    addss xmm0,[rdi]
    movss [rdi],xmm0
    xor edi,4
    movss xmm0,[rsi+12]
    mulss xmm0,[rdi]
#ifdef MOVING
    addss xmm0,xmm6
#else
    addss xmm0,[rsi-16]
#endif
    minss xmm0,[rdi]
    movss [rdi],xmm0
    add cl,4
    jns 8b
9:  mov eax,ebp
    xor eax,r13d
    shr eax,24
    jnz .next
    shl ebp,8
    shl r13d,8
#ifdef SMALL
    mov r13b,255
#else
    or r13b,255
#endif
    shl r14d,8
    mov r14b,[r15]
    inc r15
    jmp 9b
.next:
    inc r11d
    cmp r11d,8
    .byte 15,130; .long .bit_loop - . - 4
    shl r8,8
#ifdef SMALL
    xchg eax,r10d
    mov r8b,al
    pop rdi
    stosb
#else
    mov r8b,r10b; pop rdi; mov [rdi],r10b
    inc edi
#endif
    cmp edi,offset outbuf+LENGTH
    .byte 15,130; .long .byte_loop - . - 4
    cmp r15d,offset packet+PACKED
    jne .fail
#ifdef FILTER_SIZE
    pop rdi
    push rdi
.filter:
    mov eax,[rdi]; and al,254
#ifdef MOVING
    sub eax,232
#else
    cmp eax,232
#endif
    // Check bytes 1 and 2 for zero, byte 3 for nonzero.
    jbe .advance
    shl eax,8
#ifndef MOVING
    cmp eax,59392
#endif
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
#ifdef PIVOT
    // Restore baseline plus the signed deviations predicted by a row.
    // The template precedes the first coded residual and is unchanged.
    mov edi,offset outbuf+FILTER_SIZE+25*(ANCHOR+1)
    mov ecx,191-ANCHOR
.row:
    cmp BYTE PTR [rdi+PIVOT],VALUE
    jne .skiprow
    push rcx
    mov ecx,25
.addcol:
    mov al,[outbuf+FILTER_SIZE+25*ANCHOR-1+rcx]
    add [rdi+rcx-1],al
    loop .addcol
    sub BYTE PTR [rdi+PIVOT],VALUE
    pop rcx
.skiprow:
    add edi,25
    loop .row
#endif
#ifdef CHECK
    mov edi,1
#else
    mov eax,319
    lea edi,[rsi-34]
    push 1; pop rsi
    syscall
    xchg edi,eax
#endif
    pop rsi
    mov edx,LENGTH
    call .send
    mov esi,r15d
    mov edx,TAIL_BYTES
    call .send
#ifdef CHECK
    xor edi,edi
    mov eax,60
    syscall
#else
    xor r10d,r10d
    push rdx
#ifdef MOVING
    push rsp; pop rsi
#endif
    push offset name
    push rsp; pop rdx
#ifndef MOVING
    lea rsi,[rdx+8]
#endif
    mov r8d,4096
    mov eax,322
    syscall
#endif
.fail:
    ud2
.send:
    push 1; pop rax
    syscall
    cmp eax,-4
    je .send
    test eax,eax
    jle .fail
#ifdef MOVING
    add esi,eax
    sub edx,eax
#else
    add rsi,rax
    sub rdx,rax
#endif
    jnz .send
    ret
name: .asciz "m"
prior: .float 0.014
#ifdef MOVING
alpha: .float 0.11
#else
alpha: .float 0.05
#endif
upper: .float 120000000
lower: .float -120000000
one: .float 1
scale: .float 65534
rate: .float SPEED
#ifdef MOVING
rates: .float 0.6,2,1.25,1.24
decay: .float 0.04
#else
rates: .float 0.32,2,1.48,1.24
decay: .float 0.09
#endif
digits: .incbin "digits"
digits_end:
.global packet,packet_end
packet: .incbin "payload"
packet_end:
.section .note.GNU-stack,"",@progbits
