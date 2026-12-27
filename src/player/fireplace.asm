; Fireplace for the ZX Spectrum. One source for two programs (pasmo --equ MACHINE=...):
;
;   48      48K, crackles on the beeper. All data is in memory at once.
;   128     128K, sound chip. Five blocks of data are switched to $C000 one after the other.
;
; Every third interrupt a new frame of the fire is drawn. It goes straight to the screen that
; is shown: the drawing starts when the beam of the TV is already some way down the picture,
; and stays behind it, so nobody sees a half-finished frame.
;
; The generator (src/generator) describes the format of the data in tiles.py.

        include "settings.inc"

VIDEO_FRAMES    equ 3                   ; per frame of the fire
KEY_M           equ 4
KEY_N           equ 8
START_DELAY     equ 2000                ; x 26 T-states from the interrupt to the drawing
SCREEN_PAGE     equ $40
ATTRIBUTE_PAGE  equ $58

        if MACHINE = 48
FRAMES          equ $6000
WALL_TILES      equ $D000
DICTIONARIES    equ $D800
CODE_PAGE       equ $F8
        else
WALL_TILES      equ $8800
DICTIONARIES    equ $C000
FRAMES          equ $E000
CODE_PAGE       equ $80
        endif

COMBINATIONS_PAGE equ CODE_PAGE + 4
VECTORS_PAGE    equ CODE_PAGE + 5       ; 257 times the same byte
HANDLER_PAGE    equ CODE_PAGE + 6       ; the interrupt handler is at $xxxx with xx = this
STACK           equ CODE_PAGE * 256 + $7F0

        if MACHINE = 48
        org WALL_TILES
        incbin "wall.bin"
        incbin "dictionaries0.bin"
        endif

        org CODE_PAGE * 256

        if MACHINE = 128
        include "load.asm"
        endif

start:
        di
        ld (basic_stack),sp
        ld sp,STACK
        xor a
        out ($FE),a                     ; black border
        call start_sound

        ld hl,VECTORS_PAGE * 256        ; interrupt mode 2, whatever is on the data bus
        ld de,VECTORS_PAGE * 256 + 1
        ld bc,256
        ld (hl),HANDLER_PAGE
        ldir
        ld a,VECTORS_PAGE
        ld i,a
        im 2
        ei

; ------------------------------------------------------------------ main loop

restart:
        if MACHINE = 128
        xor a
        ld (block),a
next_block:
        ld a,(block)
        ld e,a
        ld d,0
        ld hl,banks
        add hl,de
        ld a,(hl)
        call select_bank
        endif
        ld hl,FRAMES
        ld (stream),hl
        ld a,FRAMES_PER_BLOCK
        ld (frames_left),a

next_frame:
        ld a,(ticks)                    ; there is time for crackles until the last interrupt
        cp VIDEO_FRAMES - 1
        jr nc,wait_for_interrupt
        call maybe_crackle
        jr next_frame
wait_for_interrupt:
        halt
        ld a,(ticks)
        cp VIDEO_FRAMES
        jr c,wait_for_interrupt
        xor a
        ld (ticks),a

        ld bc,START_DELAY
wait_for_beam:
        dec bc
        ld a,b
        or c
        jr nz,wait_for_beam
        call draw_frame
        call every_frame_sound
        call read_keys                  ; does not come back if it is time to quit

        ld hl,frames_left
        dec (hl)
        jr nz,next_frame
        if MACHINE = 128
        ld hl,block
        inc (hl)
        ld a,(hl)
        cp BLOCKS
        jr nz,next_block
        endif
        jr restart

; ------------------------------------------------------------------ drawing

; Reads the runs of a frame. BC: the data, IXL: cells left
draw_frame:
        ld bc,(stream)
next_run:
        ld a,(bc)
        inc bc
        or a
        jr z,frame_done
        ld ixh,a
        and 31
        ld ixl,a
        ld a,ixh
        rlca
        rlca
        rlca
        and 3
        ld h,a                          ; third of the screen
        ld a,(bc)
        inc bc
        ld l,a
        ld a,h
        add a,ATTRIBUTE_PAGE
        ld d,a
        ld e,l

        ld a,(bc)                       ; the colours
        inc bc
        push hl
        add a,a
        ld l,a
        ld h,COMBINATIONS_PAGE
        ld a,(hl)
        inc l
        ld h,(hl)                       ; page of the dictionary
        push bc
        ld b,ixl
set_colour:
        ld (de),a
        inc e
        djnz set_colour
        pop bc
        ld a,h
        ld (dictionary + 1),a
        pop hl

        ld a,ixh                        ; only the colours?
        rla
        jr c,next_run

        ld a,h                          ; the dots
        add a,a
        add a,a
        add a,a
        add a,SCREEN_PAGE
        ld (top_line + 1),a
        ld h,a
next_cell:
        ld a,(bc)
        inc bc
        ld e,a
dictionary:
        ld d,0
        rept 7
        ld a,(de)
        ld (hl),a
        inc d
        inc h
        endm
        ld a,(de)
        ld (hl),a
        inc l
top_line:
        ld h,0
        dec ixl
        jp nz,next_cell
        jp next_run

frame_done:
        ld (stream),bc
        ret

; ------------------------------------------------------------------ keyboard

read_keys:
        ld a,$FB                        ; Q
        in a,($FE)
        rra
        jr nc,quit
        ld a,$7F                        ; the row with M and N: 0 for a key that is down
        in a,($FE)
        cpl
        and KEY_M + KEY_N
        ld hl,keys_down
        ld b,(hl)
        ld (hl),a
        xor b
        and (hl)                        ; those that were not down before
        ld b,a
        and KEY_M
        ld hl,sound_on
        call nz,switch
        if MACHINE = 128
        ld a,b
        and KEY_N
        ld hl,background_on
        call nz,switch
        endif
        ret
switch:
        ld a,(hl)
        xor 1
        ld (hl),a
        ret

; Back to BASIC. IY was never touched.
quit:
        di
        call stop_sound
        if MACHINE = 128
        xor a
        call select_bank
        endif
        ld sp,(basic_stack)
        ld a,$3F
        ld i,a
        im 1
        ld bc,0                         ; the result of USR: no error
        ei
        ret

        include "random.asm"
        if MACHINE = 48
        include "beeper.asm"
        else
        include "soundchip.asm"
        endif

; ------------------------------------------------------------------ variables

basic_stack:    dw 0
stream:         dw 0
frames_left:    db 0
ticks:          db 0
keys_down:      db 0
sound_on:       db 1
        if MACHINE = 128
background_on:  db 1
        endif

        if $ > COMBINATIONS_PAGE * 256
        error "The code is too long"
        endif

        org COMBINATIONS_PAGE * 256
        incbin "combinations.bin"

        org HANDLER_PAGE * 257
        push af
        ld a,(ticks)
        inc a
        ld (ticks),a
        pop af
        ei
        ret

        if MACHINE = 128
        org WALL_TILES
        incbin "wall.bin"
        endif
        end
