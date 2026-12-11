SECTIONS
{
    ORIGINAL_FRAME_CALL = 0x80006754;
    UNIT_GET_ITEM_SHOWING = 0x800BA69C;
    UNIT_GET_ITEM_SHOWING_CONTINUE = 0x800BA6A4;
    PROCESS_FIND = 0x8000BCA4;
    . = 0x80004BE0;
    .text : { *(.text) }
    /DISCARD/ : { *(.comment) *(.note*) *(.eh_frame*) }
}
