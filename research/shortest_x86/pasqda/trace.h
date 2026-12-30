// Diagnostic build only. Emit one little-endian (probability, bit) word
// at every arithmetic decision, before learning from the bit.
static unsigned short decisions[32768];
static unsigned used;
static void flushTrace() {
  for (Z i = 0; i < 2 * used;) {
    long r;
    asm volatile("syscall" : "=a"(r)
                 : "a"(1L), "D"(2L), "S"((B *)decisions + i), "d"(2 * used - i)
                 : "rcx", "r11", "memory");
    if (r == -4) continue;
    if (r <= 0) exit(6);
    i += r;
  }
  used = 0;
}
static void observe(unsigned p, unsigned y) {
  if (p > 4096 || y > 1) exit(7);
  decisions[used++] = (p << 1) | y;
  if (used == 32768) flushTrace();
}
