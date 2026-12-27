; Sound of the 48K version. A crackle is a handful of clicks with random gaps. The speaker
; knows only on and off: the shorter it is on, the quieter is the click.

SPEAKER         equ $10

start_sound:
stop_sound:
        ret

every_frame_sound:
        jp change_mood

; Takes no longer than 15000 T-states
crackle:
        call random
        and 15
        add a,4
        ld d,a                          ; length of the click
        call random
        cp 20
        jr nc,next_click
        ld a,d                          ; now and then a loud one
        add a,12
        ld d,a
next_click:
        ld a,SPEAKER
        out ($FE),a
        ld b,d
click:
        djnz click
        xor a
        out ($FE),a
        call random
        and 63
        inc a
        ld b,a
gap:
        djnz gap
        ld a,d
        srl a
        srl a
        inc a
        ld e,a
        ld a,d
        sub e
        ld d,a
        cp 3
        jr nc,next_click
        ret
