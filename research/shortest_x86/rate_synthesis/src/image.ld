ENTRY(start)
PHDRS {
  code PT_LOAD FILEHDR PHDRS FLAGS(5);
  ram PT_LOAD FLAGS(6);
  stack PT_GNU_STACK FLAGS(6);
}
SECTIONS {
  . = 0x400000 + SIZEOF_HEADERS;
  .text : { codeStart = .; *(.text*) codeEnd = .; . = ALIGN(8); initBegin = .; *(.init_array*) initEnd = .; *(.rodata*) prefixEnd = .; } :code
  .unsupported : { *(.init_array .init_array.* .ctors .ctors.*) }
  ASSERT(SIZEOF(.unsupported) == 0, "tiny reader requires zero-initialized storage")
  . = ALIGN(32) + 4096;
  .data : { *(.data .data.*) fixedEnd = .; *(.stream) } :ram
  .bss : { *(.bss*) } :ram
  /DISCARD/ : { *(.comment*) *(.note*) *(.eh_frame*) }
}
