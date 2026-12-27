#!/usr/bin/env python3
"""Paints the fire and writes everything that the player needs to build/48/ and build/128/.

    gen.py 48|128

The 48K Spectrum gets one block of data. The 128K Spectrum gets five, one for each bank of
memory that can be switched to $C000, and every block has dictionaries of its own.

    screen.bin      the picture that is shown while the tape is loading
    wall.bin        the dictionary of the cells that return after the flames have passed
    dictionaries0.bin, frames0.bin, ...     the blocks: the other four dictionaries, and the frames
    combinations.bin    what the third byte of a run means: attribute, page of the dictionary
    settings.inc    numbers for the assembler
"""
import sys
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from pathlib import Path
from typing import NamedTuple

import numpy as np
from PIL import Image

import scene
import tiles

FRAMES_PER_SECOND = 50 / 3
PROCESSES = 4


class Machine(NamedTuple):
    blocks: int
    frames: int                         # in a block
    space: int                          # bytes for the frames of a block
    wall_page: int                      # high byte of the address of wall.bin
    dictionary_page: int                # and of the other dictionaries


MACHINES = {'48': Machine(1, 150, 0x7000, 0xd0, 0xd8),
            '128': Machine(5, 42, 0x2000, 0x88, 0xc0)}


def by_lines(dictionary):
    """Bytes of a dictionary: first the top lines of all tiles, then the second lines, ..."""
    return np.packbits(dictionary.reshape(-1, 8, 8), axis=2)[..., 0].T.tobytes()


def screen_file(dots, attributes):
    """The way the Spectrum arranges its screen memory"""
    lines = np.packbits(dots.reshape(24, 32, 8, 8), axis=3)[..., 0]
    return b''.join(lines[third * 8:third * 8 + 8, :, line].reshape(8, 32)[row].tobytes()
                    for third in range(3) for line in range(8) for row in range(8)) + attributes.tobytes()


def picture(dots, attributes):
    """What it looks like, as RGB"""
    paper, ink = attributes >> 3 & 7, attributes & 7
    colour = np.where(dots, ink[:, None], paper[:, None])
    level = np.where(attributes & 64, 255, 205)[:, None]
    rgb = np.stack([(colour >> bit & 1) * level for bit in (1, 2, 0)], -1)
    return np.stack([scene.to_picture(rgb[..., part]) for part in range(3)], -1).astype(np.uint8)


def pack(frames, machine, dictionaries, wall_cells, tolerances):
    """Encode the loop twice: the first frame has to continue what the last one leaves on the screen."""
    combinations = []
    encoder = tiles.Encoder(wall_cells, combinations, frames[0])
    for _ in range(2):
        first_screen = encoder.dots.copy(), encoder.attributes.copy()
        blocks, shown, encoder.errors = [], [], []
        for number, dictionary in enumerate(dictionaries):
            data = b''
            for frame in frames[number * machine.frames:(number + 1) * machine.frames]:
                # The first one ignores the past, so that the second pass ends like the first
                tolerance = tolerances[number] if shown else tiles.IGNORE_OLD
                data += encoder.encode(frame, dictionary, tolerance)
                shown.append((encoder.dots.copy(), encoder.attributes.copy()))
            blocks.append(data)
    return blocks, shown, first_screen, combinations, float(np.mean(encoder.errors))


def main():
    name = sys.argv[1]
    machine, folder = MACHINES[name], Path('build') / name
    folder.mkdir(parents=True, exist_ok=True)
    count = machine.blocks * machine.frames
    with ProcessPoolExecutor(PROCESSES) as pool:
        frames = list(pool.map(partial(scene.paint, count=count, per_second=FRAMES_PER_SECOND),
                               range(count), chunksize=4))
        dictionaries = list(pool.map(tiles.make_dictionaries, [
            frames[start:start + machine.frames] for start in range(0, count, machine.frames)]))

    # Cells that sometimes show the wall and sometimes something else
    is_wall = np.array([frame.kind == scene.WALL for frame in frames])
    changing = np.flatnonzero(is_wall.any(0) & ~is_wall.all(0))
    wall_cells = np.full(len(is_wall[0]), -1)
    wall_cells[changing] = range(len(changing))
    wall = np.zeros((tiles.TILES, 64), bool)
    for cell in changing:
        wall[wall_cells[cell]] = tiles.dots(frames[int(is_wall[:, cell].argmax())])[cell]

    tolerances = [0] * machine.blocks                   # the more, the fewer bytes
    while True:
        blocks, shown, first_screen, combinations, error = pack(
            frames, machine, dictionaries, wall_cells, tolerances)
        too_big = [len(block) > machine.space for block in blocks]
        if not any(too_big):
            break
        tolerances = [value + big for value, big in zip(tolerances, too_big)]
    assert len(combinations) <= 128

    (folder / 'screen.bin').write_bytes(screen_file(*first_screen))
    (folder / 'wall.bin').write_bytes(by_lines(wall))
    for number, (dictionary, data) in enumerate(zip(dictionaries, blocks)):
        parts = b''.join(by_lines(dictionary[kind]) for kind in range(1, scene.KINDS))
        (folder / f'dictionaries{number}.bin').write_bytes(parts)
        (folder / f'frames{number}.bin').write_bytes(data)
    pages = [machine.wall_page] + [machine.dictionary_page + 8 * kind for kind in range(scene.KINDS - 1)]
    (folder / 'combinations.bin').write_bytes(bytes(
        value for colours, kind in combinations for value in (colours, pages[kind])))

    (folder / 'settings.inc').write_text(
        f'FRAMES_PER_BLOCK equ {machine.frames}\nBLOCKS equ {machine.blocks}\n'
        + ''.join(f'BLOCK_{number}_LENGTH equ {len(data)}\n' for number, data in enumerate(blocks)))

    images = [picture(*screen) for screen in shown]
    np.save(folder / 'shown.npy', np.array(images))
    framed = [Image.fromarray(np.pad(image, ((16, 16), (24, 24), (0, 0)))).resize((608, 448), 0)
              for image in images]
    framed[0].save(folder / 'preview.gif', save_all=True, append_images=framed[1:], duration=60, loop=0)
    print(f'{name}K: {count} frames, {count / FRAMES_PER_SECOND:.1f} s, bytes per block '
          f'{[len(block) for block in blocks]} of {machine.space}, tolerance {tolerances}, '
          f'{len(changing)} wall tiles, {len(combinations)} combinations, {error:.1f} wrong dots per cell')


if __name__ == '__main__':
    main()
