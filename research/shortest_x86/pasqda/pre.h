using Z = unsigned long;
using B = unsigned char;
using FILE = int;
extern "C" const B packet[], packet_end[];
int pos;
static B output[3141622];
static int dst;
#define printf(...) ((void)0)
#define EOF (-1)
#define SEEK_END 2
#define SEEK_SET 0
#define ceil(x) __builtin_ceil(x)
[[noreturn]] void exit(int x) {
  asm volatile("syscall" ::"a"(60L), "D"((long)x) : "rcx", "r11", "memory");
  __builtin_unreachable();
}
static double log(double x) {
  double y;
  asm("fldln2; fldl %1; fyl2x; fstpl %0" : "=m"(y) : "m"(x) : "st", "st(1)");
  return y;
}
static int tolower(int x) { return x >= 'A' && x <= 'Z' ? x + 32 : x; }
static int isalpha(int x) { return (unsigned)(tolower(x) - 'a') < 26; }
extern "C" Z strlen(const char *p) {
  Z i = 0;
  while (p[i])
    i++;
  return i;
}
extern "C" void *memset(void *p, int v, Z n) {
  void *o = p;
  asm volatile("rep stosb" : "+D"(p), "+c"(n) : "a"(v) : "memory");
  return o;
}
extern "C" void *memcpy(void *p, const void *q, Z n) {
  void *o = p;
  asm volatile("rep movsb" : "+D"(p), "+S"(q), "+c"(n)::"memory");
  return o;
}
extern "C" int memcmp(const void *p, const void *q, Z n) {
  for (Z i = 0; i < n; i++)
    if (((B *)p)[i] != ((B *)q)[i])
      return 1;
  return 0;
}
extern "C" void *memmove(void *p, const void *q, Z n) {
  if ((Z)p <= (Z)q)
    return memcpy(p, q, n);
  if (n) {
    B *d = (B *)p + n - 1;
    const B *s = (const B *)q + n - 1;
    asm volatile("std; rep movsb; cld"
                 : "+D"(d), "+S"(s), "+c"(n)::"memory", "cc");
  }
  return p;
}
void *malloc(Z n) {
  register long r10 asm("r10") = 34, r8 asm("r8") = -1, r9 asm("r9") = 0;
  long x;
  asm volatile("syscall"
               : "=a"(x)
               : "a"(9L), "D"(0L), "S"(n), "d"(3L), "r"(r10), "r"(r8), "r"(r9)
               : "rcx", "r11", "memory");
  if (x < 0)
    exit(2);
  return (void *)x;
}
void *calloc(Z n, Z k) { return malloc(n * k); }
void *operator new(Z n) { return malloc(n); }
void *operator new[](Z n) { return malloc(n); }
void free(void *) {}
int getc(FILE *) { return pos < packet_end - packet ? packet[pos++] : EOF; }
void putc(int c, FILE *) {
  if ((unsigned)dst >= sizeof output)
    exit(3);
  output[dst++] = c;
}
void fseek(FILE *, int k, int wh) {
  pos = (wh == 2 ? packet_end - packet : 0) + k;
}
int ftell(FILE *) { return pos; }
void fread(void *p, int n, int, FILE *) {
  memcpy(p, packet + pos, n);
  pos += n;
}
#define NULL 0
template <class T> void swap(T &a, T &b) {
  T c = a;
  a = b;
  b = c;
}
extern "C" {
void *__dso_handle;
int __cxa_atexit(void (*)(void *), void *, void *) { return 0; }
}
