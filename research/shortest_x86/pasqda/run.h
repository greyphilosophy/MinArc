using Init = void (*)();
extern "C" Init initBegin[], initEnd[];
extern "C" __attribute__((noreturn, force_align_arg_pointer)) void start() {
  for (Init *f = initBegin; f != initEnd; f++)
    (*f)();
  FILE file = 0;
  read_dict(false);
  readEOLstream(&file);
  e = new Transformer();
  e->start(DECOMPRESS, &file);
  for (auto &row : table) {
    ss = row[0];
    dst = row[1];
    if (ss == 513216)
      picModel = new PicModel();
    decode(&file, &file, ss);
    if (dst != row[1] + row[0])
      exit(4);
    restrt = 1;
    if (ss == 610856)
      e->sn();
  }
  for (Z i = 0; i < sizeof output;) {
    long r;
    asm volatile("syscall"
                 : "=a"(r)
                 : "a"(1L), "D"(1L), "S"(output + i), "d"(sizeof output - i)
                 : "rcx", "r11", "memory");
    if (r == -4)
      continue;
    if (r <= 0)
      exit(5);
    i += r;
  }
  exit(0);
}
