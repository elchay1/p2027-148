.section .text.boot
.global _start
_start:
    ldr x0, =0x00200000
    mov sp, x0
    bl  main
1:
    nop
    b   1b
