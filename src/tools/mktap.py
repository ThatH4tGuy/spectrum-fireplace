#!/usr/bin/env python3
"""Writes a tape image that starts by itself.

    mktap.py 48|128 BUILD_FOLDER OUTPUT.tap
"""
import sys
from pathlib import Path

CLEAR, BORDER, PAPER, INK, CLS, LOAD, CODE, SCREEN, USR = (
    b'\xfd', b'\xe7', b'\xda', b'\xd9', b'\xfb', b'\xef', b'\xaf', b'\xaa', b'\xc0')
POKE, VAL, LET, IF, THEN, PRINT = b'\xf4', b'\xb0', b'\xf1', b'\xfa', b'\xcb', b'\xf5'
PROGRAM, BYTES = 0, 3

# Address of the output routine of the screen: the first value keeps LOAD from writing into the picture
HIDE_MESSAGES, SHOW_MESSAGES = 111, 244


def value(number):
    """A number in a BASIC program, without its hidden five bytes"""
    return VAL + f'"{number}"'.encode()


def line(number, *commands):
    text = b':'.join(commands) + b'\r'
    return number.to_bytes(2, 'big') + len(text).to_bytes(2, 'little') + text


def tape_block(flag, data):
    body = bytes([flag]) + data
    parity = 0
    for byte in body:
        parity ^= byte
    return (len(body) + 1).to_bytes(2, 'little') + body + bytes([parity])


def tape_file(kind, name, data, first, second):
    header = (bytes([kind]) + name.ljust(10).encode() + len(data).to_bytes(2, 'little')
              + first.to_bytes(2, 'little') + second.to_bytes(2, 'little'))
    return tape_block(0, header) + tape_block(255, data)


def main():
    machine, folder, output = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3])
    is_48 = machine == '48'
    read = lambda name: (folder / name).read_bytes()
    program_start, entry = (0xd000, 0xf800) if is_48 else (0x8000, 0x8000)

    load = LOAD + b'""' + CODE
    basic = (line(10, CLEAR + value(24575), BORDER + value(0), PAPER + value(0), INK + value(0), CLS)
             + line(20, LOAD + b'""' + SCREEN, POKE + value(23739) + b',' + value(HIDE_MESSAGES), load,
                    *([load] if is_48 else []))
             + line(30, LET + b'a=' + USR + value(entry), POKE + value(23739) + b',' + value(SHOW_MESSAGES),
                    BORDER + value(7), PAPER + value(7), INK + value(0), CLS)
             + line(40, IF + b'a' + THEN + PRINT + b'"Sorry, this needs a Spectrum 128"'))

    tape = tape_file(PROGRAM, 'Fireplace', basic, 10, len(basic))
    tape += tape_file(BYTES, 'picture', read('screen.bin'), 0x4000, 0x8000)
    if is_48:
        tape += tape_file(BYTES, 'fire', read('frames0.bin'), 0x6000, 0x8000)
    tape += tape_file(BYTES, 'player', read('player.bin'), program_start, 0x8000)
    if not is_48:
        for number in range(5):
            tape += tape_block(255, read(f'dictionaries{number}.bin') + read(f'frames{number}.bin'))
    output.write_bytes(tape)
    print(f'{output}: {len(tape)} bytes, about {len(tape) * 8 / 1500 / 60:.1f} minutes from a real tape')


if __name__ == '__main__':
    main()
