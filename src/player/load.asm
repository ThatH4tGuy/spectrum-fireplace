; First part of the 128K version: loads the blocks of data from the tape into their banks.
; Returns to BASIC with 1 if there are no banks, otherwise goes on with the fire.

LD_BYTES        equ $0556               ; loads a block without a header
BANK_PORT       equ $7FFD
BANKM           equ $5B5C               ; what BASIC has written to it

        ld hl,$C000                     ; does bank 1 differ from bank 0?
        ld a,1
        call select_bank
        ld (hl),$55
        xor a
        call select_bank
        ld (hl),$AA
        inc a
        call select_bank
        ld a,(hl)
        cp $55
        jr z,has_banks
        ld bc,1
        ret

has_banks:
        ld hl,banks
        ld de,block_lengths
load_block:
        ld a,(hl)
        call select_bank
        inc hl
        push hl
        ex de,hl
        ld e,(hl)
        inc hl
        ld d,(hl)
        inc hl
        push hl
        ld ix,DICTIONARIES
        ld a,$FF
        scf
        call LD_BYTES
        jr nc,tape_error
        pop de
        pop hl
        ld a,(hl)
        cp $FF
        jr nz,load_block
        jr start

tape_error:
        xor a
        call select_bank
        rst 8                           ; "R Tape loading error"
        db $1A

banks:
        db 0,1,3,4,6,$FF
block_lengths:
        dw $2000 + BLOCK_0_LENGTH, $2000 + BLOCK_1_LENGTH, $2000 + BLOCK_2_LENGTH
        dw $2000 + BLOCK_3_LENGTH, $2000 + BLOCK_4_LENGTH
block:
        db 0

; A: bank to be seen at $C000. Changes BC.
select_bank:
        push af
        ld b,a
        ld a,(BANKM)
        and $F8
        or b
        ld bc,BANK_PORT
        out (c),a
        pop af
        ret
