"""Turns the frames into tiles of 8 x 8 pixels and into the bytes that the player reads.

A frame is a list of runs. A run changes neighbouring cells with the same colours:

    byte 0      bits 0-4: number of cells, bits 5-6: third of the screen,
                bit 7: only the colours change. 0: end of the frame
    byte 1      low byte of the address in screen and attribute memory
    byte 2      number of a combination of colours and dictionary
    then        one byte per cell: number of the tile (not if bit 7 is set)
"""
import numpy as np

from scene import COLUMNS, DITHER, KINDS, WALL

TILES = 256                             # per dictionary
ONLY_COLOURS = 128
LONGEST_RUN = 31
IGNORE_OLD = -64                        # a tolerance: always take the best tile


def attributes(cells):
    """The byte in attribute memory for every cell"""
    return (cells.bright << 6 | cells.paper << 3 | cells.ink).astype(np.uint8)


def dots(cells):
    """Which dots are set, [cell, 64]"""
    return cells.values > DITHER


def make_dictionaries(frames, seed=1):
    """The tiles that represent the frames best, [kind, tile, 64]. The values are averaged, not the
    dots, so that every tile has a clean pattern."""
    random = np.random.default_rng(seed)
    result = np.zeros((KINDS, TILES, 64), bool)
    for kind in range(KINDS):
        if kind == WALL:
            continue
        samples = np.concatenate([frame.values[frame.kind == kind] for frame in frames]).astype(np.float32)
        centres = samples[random.permutation(len(samples))[:TILES]]
        for _ in range(14):
            nearest = _nearest(samples, centres)
            for tile in range(len(centres)):
                members = samples[nearest == tile]
                if len(members):
                    centres[tile] = members.mean(0)
                else:                                               # not used: help where it is worst
                    centres[tile] = samples[random.integers(len(samples))]
        result[kind, :len(centres)] = centres > DITHER
    return result


def _nearest(samples, centres):
    distance = (centres ** 2).sum(1) - 2 * samples @ centres.T
    return distance.argmin(1)


class Encoder:
    """Knows what is on the screen and writes down what has to change."""

    def __init__(self, wall_cells, combinations, first_frame):
        self.wall_cells = wall_cells            # cell -> tile in the dictionary WALL
        self.combinations = combinations        # list of (attribute, kind), grows
        self.dots = dots(first_frame)
        self.attributes = attributes(first_frame)
        self.errors = []

    def encode(self, frame, dictionaries, tolerance):
        """Tolerance: a cell stays as it is if a new tile would improve not more than this number of dots."""
        wanted, colours = dots(frame), attributes(frame)
        tiles, shown = np.zeros(len(wanted), int), wanted.copy()
        for kind in range(KINDS):
            cells = np.flatnonzero(frame.kind == kind)
            if kind == WALL:
                tiles[cells] = self.wall_cells[cells]
            elif len(cells):
                difference = (wanted[cells, None] != dictionaries[kind][None]).sum(2)
                tiles[cells] = difference.argmin(1)
                shown[cells] = dictionaries[kind][tiles[cells]]
        same_colours = colours == self.attributes
        old_error, new_error = (self.dots != wanted).sum(1), (shown != wanted).sum(1)
        allowed = np.where(frame.kind == WALL, 0, tolerance)
        same_dots = (self.dots == shown).all(1) | ((old_error <= new_error + allowed) & same_colours)

        data = self._runs(frame.kind, colours, tiles, same_dots, same_dots & same_colours)
        change = ~same_dots
        self.dots[change] = shown[change]
        self.attributes = colours
        self.errors.append((self.dots != wanted).sum() / max(1, (frame.kind != WALL).sum()))
        return data

    def _runs(self, kind, colours, tiles, same_dots, same):
        def combination(cell, only_colours):
            pair = (int(colours[cell]), WALL if only_colours else int(kind[cell]))
            if pair not in self.combinations:
                self.combinations.append(pair)
            return self.combinations.index(pair)

        data, cell = bytearray(), 0
        while cell < len(same):
            if same[cell]:
                cell += 1
                continue
            only_colours = bool(same_dots[cell])
            number, end, last = combination(cell, only_colours), cell + 1, cell + 1
            limit = min(cell + LONGEST_RUN, (cell // COLUMNS + 1) * COLUMNS)
            # A new run costs three bytes, so a cell that could stay as it is may be drawn again
            while end < limit and end - last < 3 and colours[end] == colours[cell]:
                if only_colours:
                    if not same[end] and not same_dots[end]:
                        break
                elif kind[end] != kind[cell] or (kind[end] == WALL and self.wall_cells[end] < 0):
                    break
                end += 1
                if not same[end - 1]:
                    last = end
            assert only_colours or (tiles[cell:last] >= 0).all()
            data += bytes([(last - cell) | cell // 256 << 5 | (ONLY_COLOURS if only_colours else 0),
                           cell % 256, number])
            if not only_colours:
                data += bytes(tiles[cell:last].tolist())
                same_dots[cell:last] = False                    # they are all drawn
            cell = last
        return bytes(data) + b'\0'
