; Sound of the 128K version. Channel A: the fire, a soft noise that rises and falls.
; Channel B: crackles, short bursts of a brighter noise. Both share one noise generator.

NOISE_PITCH     equ 6
MIXER           equ 7
FIRE_VOLUME     equ 8
CRACKLE_VOLUME  equ 9

LOWEST_PITCH    equ 31
LOUDEST_FIRE    equ 4

start_sound:
        ld de,MIXER * 256 + %00100111   ; noise for A and B, no tones
        call set_register
        ld de,NOISE_PITCH * 256 + LOWEST_PITCH
        call set_register
stop_sound:
        ld de,CRACKLE_VOLUME * 256
        call set_register
        ld de,FIRE_VOLUME * 256
; D: number, E: value. Keeps DE and HL.
set_register:
        ld bc,$FFFD
        out (c),d
        ld b,$BF
        out (c),e
        ret

every_frame_sound:
        call change_mood
        ld a,(sound_on)
        or a
        jr z,stop_sound
        ld a,(background_on)
        or a
        ld de,FIRE_VOLUME * 256
        jr z,set_register
        call random
        cp 90                           ; one step up or down, or neither
        ld hl,fire_volume_now
        ld e,(hl)
        jr nc,maybe_quieter
        ld a,e
        cp LOUDEST_FIRE
        jr nc,set_fire_volume
        inc e
        jr set_fire_volume
maybe_quieter:
        cp 180
        jr nc,set_fire_volume
        dec e
        jr nz,set_fire_volume
        inc e
set_fire_volume:
        ld (hl),e
        ld d,FIRE_VOLUME
        jr set_register
fire_volume_now:
        db 2

; Takes no longer than 40000 T-states
crackle:
        call random
        and 7
        inc a
        ld e,a
        ld d,NOISE_PITCH
        call set_register
        call random
        and 7
        add a,5
        ld e,a                          ; volume, 5 to 12
        call random
        and 127
        add a,20
        ld l,a                          ; how long each step takes
        ld d,CRACKLE_VOLUME
quieter:
        call set_register
        ld b,l
hold:
        djnz hold
        dec e
        dec e
        ld a,e
        cp 3
        jr nc,quieter
        ld e,0
        call set_register
        ld de,NOISE_PITCH * 256 + LOWEST_PITCH
        jp set_register
