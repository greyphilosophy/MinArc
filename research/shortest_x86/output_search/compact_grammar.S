// SysV x86-64. Append 3 or 6 keys, preserving the order of sequence.h
// and learned.h (BOUNDARY=1, FEATURES=3, HISTORY=16, RELATION=1).
// rdi = output, esi = byte position, edx = completed word, ecx = prior byte.
// Two independent instances, sharing code but never a successor slot.
.intel_syntax noprefix
.equ head, 0
.equ key, 4
.equ left, 8
.equ depth, 12
.equ tag, 16                 // shifted extension flag or shifted kind
.equ prior, 24
.equ operand, 20
.equ recent, 24
.equ table, 40
.equ stride, table+4096*4
.bss
.balign 8
state: .zero stride
#if AUGMENT
       .zero table+16384*4
freq:  .zero 65536*4
rules: .zero 65536*32        // 3 votes, 3 types, last, where
#endif
.text
// Install a new head. eax is the table mask. Return prior in r9d.
// Both history formulas drop all but the previous word on shift by 16.
.Linstall:
    mov r9d,[rbx+key]
    mov [rbx+r9*4+table],edx
    mov r9d,[rbx+head]
    mov [rbx+head],edx
    mov DWORD PTR [rbx+depth],0
    mov r10d,r9d
    shl r10d,16
    or r10d,edx
    xor r10d,r9d
    imul r10d,r10d,0x7feb352d
    mov r11d,r10d
    shr r11d,15
    xor r10d,r11d
    and eax,r10d
    mov [rbx+key],eax
    ret

// Emit role|head. Return role, head and successor.
.Lrole:
    mov eax,[rbx+depth]
    shl eax,20
    or eax,r8d
    mov r9d,[rbx+head]
    mov r10d,[rbx+key]
    mov r10d,[rbx+r10*4+table]
    or eax,[rbx+tag]
    mov r11d,eax
    or r11d,r9d
    mov [rdi],r11d
    add rdi,12
    ret

.global compact_grammar
.type compact_grammar,@function
compact_grammar:
    push rbx
    mov edx,edx                 // zero extend the field before indexed loads
    mov ebx,OFFSET FLAT:state
    shl ecx,24
    mov r8d,esi
    and r8d,1
    shl r8d,24
    jnz .Lseq
    test esi,esi
    jz .Lseq
    cmp DWORD PTR [rbx+left],0
    je .Lopcode
    dec DWORD PTR [rbx+left]
    inc DWORD PTR [rbx+depth]
    mov [rbx+operand],edx
    jmp .Lflag
.Lopcode:
    mov eax,4095
    call .Linstall
    shr r9d,12
    shl r9d,26
    mov [rbx+prior],r9d
    mov eax,edx
    shr eax,12
    cmp eax,6
    jne .Lmode
    test dl,dl
    sete al
    jmp .Llength
.Lmode:
    // Modes 5, 6 and the first five entries of 7 are exactly 40..60.
    // Low 6 bits 60 with size 2 is the single low byte 188.
    mov eax,edx
    and eax,63
    cmp al,57
    je .Ltwo
    cmp dl,188
    je .Ltwo
    sub al,40
    cmp al,21
    setb al
    jmp .Llength
.Ltwo:
    mov al,2
.Llength:
    mov [rbx+left],eax
.Lflag:
    xor eax,eax
    cmp DWORD PTR [rbx+left],0
    setne al
    shl eax,19
    mov [rbx+tag],eax
.Lseq:
    call .Lrole
    or r10d,[rbx+prior]
    or r10d,eax
    mov [rdi-4],r10d
    or eax,ecx
    mov r10d,edx
    sub r10d,[rbx+operand]
    movzx r10d,r10w
    and r9d,0xf1f8
    xor r9d,r10d
    or eax,r9d
    mov [rdi-8],eax
#if AUGMENT
    mov ebx,OFFSET FLAT:state+stride
    push rbp
    push rdi
    push rcx
    imul ebp,[rbx+head],32
    add ebp,OFFSET FLAT:rules+24
    cmp esi,1
    jbe .Lskip
    test r8d,r8d
    jz .Lupdate
.Lskip:
    jmp .Lemit
.Lupdate:
    // Delayed vote uses three frequencies before incrementing this word.
    mov edi,OFFSET FLAT:freq
    cmp esi,8
    jb .Lrotate
    mov eax,[rbx+recent+4]
    mov eax,[rdi+rax*4]
    mov ecx,[rdi+rdx*4]
    mov r9d,[rbx+recent]
    mov edi,[rdi+r9*4]
    call .Lbest
    imul r9d,[rbx+recent+8],32
    inc DWORD PTR [rules+r9+rax*4]
.Lrotate:
    inc DWORD PTR [freq+rdx*4]
    mov rax,[rbx+recent]
    mov [rbx+recent+4],rax
    mov [rbx+recent],edx
    cmp DWORD PTR [rbx+left],0
    jne .Loperand
    mov eax,16383
    call .Linstall
    imul ebp,edx,32
    add ebp,OFFSET FLAT:rules
    call .Lcounts
    mov [rbx+left],eax
    call .Lcounts
    shl eax,16
    mov [rbx+tag],eax
    jmp .Lemit
.Loperand:
    dec DWORD PTR [rbx+left]
    inc DWORD PTR [rbx+depth]
    mov eax,[rbp+0]
    mov ecx,[rbp+4]
    mov [rbp+0],edx
    mov [rbp+4],esi
    test ecx,ecx
    jz .Lemit
    sub ecx,esi
    cmp eax,edx
    jne .Lrel
    inc DWORD PTR [rbp-12]
    jmp .Lemit
.Lrel:
    add ecx,eax
    cmp cx,dx
    jne .Lupper
    inc DWORD PTR [rbp-8]
    jmp .Lemit
.Lupper:
    cmp ah,dh
    jne .Lemit
    inc DWORD PTR [rbp-4]
.Lemit:
    pop rcx
    pop rdi
    call .Lrole
    mov edx,[rbp+0]
    cmp BYTE PTR [rbx+tag+2],1
    jb .Lpred
    ja .Lmask
    add edx,[rbp+4]
    sub edx,esi
    sub edx,2
    movzx edx,dx
    jmp .Lpred
.Lmask:
    xor dl,dl
.Lpred:
    or eax,edx
    mov [rdi-8],eax
    cmp DWORD PTR [rbx+left],0
    cmovne r10d,edx
    or ecx,r10d
    mov [rdi-4],ecx
    pop rbp
#endif
    pop rbx
    ret

#if AUGMENT
.Lcounts:
    // Walk votes and types consecutively. After two calls rbp points at last.
    mov eax,[rbp]
    mov edi,[rbp+4]
    mov ecx,[rbp+8]
    add ebp,12
.Lbest:
    // Strict improvements only. cmov preserves flags for the first index.
    cmp eax,edi
    cmovb eax,edi
    setb dil
    cmp eax,ecx
    movzx eax,dil
    jae .Ldone
    mov al,2
.Ldone:
    ret
#endif
.size compact_grammar,.-compact_grammar
.section .note.GNU-stack,"",@progbits
