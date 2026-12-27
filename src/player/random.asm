; Random numbers, and when it crackles

; A: 0-255. Keeps BC and DE.
random:
        ld hl,(random_seed)
        ld a,h
        rra
        ld a,l
        rra
        xor h
        ld h,a
        ld a,l
        rra
        ld a,h
        rra
        xor l
        ld l,a
        xor h
        ld h,a
        ld (random_seed),hl
        ret
random_seed:
        dw 41

; Call it as often as possible. The higher 'mood', the more crackles.
maybe_crackle:
        ld a,(sound_on)
        or a
        ret z
        call random
        cp 9
        ret nc
        call random
        ld b,a
        ld a,r                          ; two numbers in a row are not independent enough
        rrca
        rrca
        xor b
        ld hl,mood
        cp (hl)
        ret nc
        jp crackle

; Call it once per frame of the fire. Every half to four seconds the mood changes.
change_mood:
        ld hl,mood_time
        dec (hl)
        ret nz
        call random
        and 63
        add a,8
        ld (mood_time),a
        call random
        and 7
        ld e,a
        ld d,0
        ld hl,moods
        add hl,de
        ld a,(hl)
        ld (mood),a
        ret
moods:
        db 0,0,1,1,1,2,2,5              ; from silent to lively
mood:
        db 1
mood_time:
        db 20
