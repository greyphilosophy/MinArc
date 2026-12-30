__attribute__((noreturn)) static inline void emit_bytes(const unsigned char *data) {
#ifdef RESULT_LENGTH
    unsigned long left=RESULT_LENGTH;
#else
    unsigned long left=LENGTH;
#endif
    while (left) {
        long result;
        __asm__ volatile("syscall":"=a"(result):"a"(1L),"D"(1L),"S"(data),"d"(left)
                         :"rcx","r11","memory");
        if (result==-4) continue;
        if (result<=0) break;
        left-=result;
        data+=result;
    }
    __asm__ volatile("syscall"::"a"(60L),"D"((long)(left!=0)):"rcx","r11","memory");
    __builtin_unreachable();
}
