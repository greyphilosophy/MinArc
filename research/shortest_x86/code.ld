ENTRY(start)
SECTIONS {
  . = 0x400000 + 176;
  .text : { *(.text*) *(.rodata*) }
  packet = .;
  .unexpected : { *(.bss*) *(.data*) }
  ASSERT(SIZEOF(.unexpected) == 0, "unexpected data")
  /DISCARD/ : { *(.comment*) *(.note*) *(.eh_frame*) }
}
