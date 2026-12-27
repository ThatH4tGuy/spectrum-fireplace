"""Paints the fireplace: 256 x 192 pixels, two colours per cell of 8 x 8 pixels, both bright or both not.

A picture is not made of colours but of cells. Every cell has a paper, an ink, and for each
pixel a value from 0 (paper) to 1 (ink), which later becomes a pattern of dots.
"""
from typing import NamedTuple

import numpy as np

from noise import noise3

ROWS, COLUMNS = 24, 32
HEIGHT, WIDTH = ROWS * 8, COLUMNS * 8
Y, X = np.mgrid[0:HEIGHT, 0:WIDTH].astype(float)
NOTHING = 0 * X

BLACK, RED, YELLOW, WHITE = 0, 2, 6, 7
HEAT = (BLACK, RED, YELLOW, WHITE)      # neighbours always go together in one cell

# What a cell shows. Every kind but WALL has a dictionary of tiles.
WALL, FRINGE, FLAME, CORE, EDGE = range(5)
KINDS = 5

# Ordered dithering: a dot is set where the value is above the threshold
_BAYER = np.array([[0, 32, 8, 40, 2, 34, 10, 42], [48, 16, 56, 24, 50, 18, 58, 26],
                   [12, 44, 4, 36, 14, 46, 6, 38], [60, 28, 52, 20, 62, 30, 54, 22],
                   [3, 35, 11, 43, 1, 33, 9, 41], [51, 19, 59, 27, 49, 17, 57, 25],
                   [15, 47, 7, 39, 13, 45, 5, 37], [63, 31, 55, 23, 61, 29, 53, 21]])
DITHER = (_BAYER / 64 + 1 / 128).reshape(64)

FIRE_COLUMNS = range(8, 24)             # flames stay in here
FIRE_ROWS = range(3, 20)
FIRE_FLOOR = 147
EMBERS_ROW = 21

# Burnt places on the logs, only where flames or embers are:
# x, y, half of their width and height, slope of the log, strength, seed
BURNT = ((97, 159, 24, 9, 0.04, 1.0, 1), (135, 155, 20, 8, 0.04, 1.0, 3), (163, 161, 17, 8, 0.04, 1.0, 5),
         (105, 136, 15, 5, -0.26, 0.9, 12), (150, 137, 18, 5, 0.23, 0.95, 4))

# The room: see _paint_room
VIEW_X, VIEW_Y = 128, 84                # what we look at
HALF_WIDTH, EYE_LEVEL = 76, 56          # from there to the side walls and down to the floor
DISTANCE = 200                          # from us to the back wall
FIRE_AT = (0, 14, 150)
BRICK_LENGTH = 24


class Log(NamedTuple):
    x0: float
    y0: float
    x1: float
    y1: float
    radius0: float
    radius1: float
    cut: int                            # the end we can see: 0, 1 or none (-1)
    seed: int


# Those in the back first
LOGS = (Log(104.2, 143.9, 185.8, 149.8, 7.9, 7.9, -1, 3),
        Log(77.8, 142.2, 153.5, 122.7, 8.4, 6.6, 0, 8),
        Log(199.4, 148.2, 117.8, 129.4, 8.4, 6.6, 0, 5),
        Log(63.4, 154.9, 180.7, 159.2, 10.6, 9.2, 0, 2))


class Cells(NamedTuple):
    """A picture. Arrays with one entry per cell, values with 64."""
    kind: np.ndarray
    paper: np.ndarray
    ink: np.ndarray
    bright: np.ndarray
    values: np.ndarray


def to_cells(picture):
    """[192, 256] -> [768, 64]"""
    return picture.reshape(ROWS, 8, COLUMNS, 8).transpose(0, 2, 1, 3).reshape(-1, 64)


def to_picture(cells):
    """[768, 64] -> [192, 256]"""
    return cells.reshape(ROWS, COLUMNS, 8, 8).transpose(0, 2, 1, 3).reshape(HEIGHT, WIDTH)


# ------------------------------------------------------------- what never moves

def _paint_logs():
    """Returns where logs are, how light their bark is, and where the cut ends are."""
    logs, light, cuts = np.zeros(X.shape, bool), 0 * X, np.zeros(X.shape, bool)
    for log in LOGS:
        length = np.hypot(log.x1 - log.x0, log.y1 - log.y0)
        ux, uy = (log.x1 - log.x0) / length, (log.y1 - log.y0) / length
        along = (X - log.x0) * ux + (Y - log.y0) * uy
        across = ((Y - log.y0) * ux - (X - log.x0) * uy) * np.sign(ux)      # negative: upper side
        radius = log.radius0 + (log.radius1 - log.radius0) * np.clip(along / length, 0, 1)
        radius = (radius + noise3(along / 17 + 3, NOTHING + 2, NOTHING, 60, 9, 1, log.seed) * 2.2
                  + noise3(along / 5 + 3, NOTHING + 5, NOTHING, 90, 9, 1, log.seed) * 0.8)

        cut_at, cut_radius = (length, log.radius1) if log.cut == 1 else (0, log.radius0)
        from_centre = np.hypot((along - cut_at) / (cut_radius * 0.52), across / cut_radius)
        cut = (from_centre < 1) & (log.cut >= 0)
        to_far_end = {0: length - along, 1: along, -1: np.minimum(along, length - along)}[log.cut]
        to_far_end = to_far_end + noise3(across / 2.5 + 3, NOTHING + 4, NOTHING, 60, 9, 1, log.seed + 60) * 5 - 2
        inside = np.abs(across) < radius
        body = inside & (along > 0) & (along < length) & (to_far_end > 2.5 * (across / radius) ** 2)

        side = across / radius
        grain = (noise3(along / 26 + 3, across / 1.9 + 20, NOTHING, 40, 60, 1, log.seed + 20)
                 + 0.5 * noise3(along / 9 + 3, across / 1.3 + 20, NOTHING, 90, 90, 1, log.seed + 40))
        bark = (0.40 - 0.34 * np.sin(np.clip(side + 0.05, -1, 1) * np.pi / 2) + grain * 0.95
                + 0.30 * np.clip((side - 0.55) / 0.45, 0, 1))               # light of the embers
        bark = np.where(np.abs(across) > radius - 1.3, 0, bark)
        crack = np.abs(np.arctan2(across / cut_radius, (along - cut_at) / cut_radius) - 0.9) < 0.16
        rings = (np.abs(from_centre - 0.52) < 0.085) | (from_centre < 0.13) | (crack & (from_centre > 0.5))
        bark = np.where(cut, np.where((from_centre > 0.90) | rings, 0, 1), bark)

        outline = (((from_centre < 1.2) & (log.cut >= 0))
                   | ((np.abs(across) < radius + 1.6) & (along > -1) & (along < length + 1)))
        logs |= outline
        cuts = (cuts & ~outline) | cut
        light = np.where(body | cut, np.clip(bark, 0, 1), np.where(outline, 0, light))
    return logs, light, cuts


def _paint_room():
    """The inside of the fireplace in perspective: back wall, side walls and floor, all of bricks.

    We look at the middle of the back wall. Lengths are in dots of the back wall. What is nearer
    to us is larger by a factor, so a point is at (x, y) * factor from the middle of the view.
    """
    across, down = X + 0.5 - VIEW_X, Y + 0.5 - VIEW_Y
    factor = np.maximum.reduce([1 + NOTHING, np.abs(across) / HALF_WIDTH, down / EYE_LEVEL])
    is_floor = (down / EYE_LEVEL >= factor - 1e-9) & (factor > 1)
    is_side = ~is_floor & (factor > 1)
    x, y, depth = across / factor, down / factor, DISTANCE / factor

    # Along and across the rows of bricks, and which wall
    along = np.where(is_side, depth, x)
    rows = np.where(is_floor, depth - DISTANCE, y - EYE_LEVEL)
    wall = np.where(is_floor, 3, np.where(is_side, np.where(across < 0, 1, 2), 0))
    height = np.where(is_floor, 15.0, 10.0)
    row = np.floor(rows / height)
    shifted = along / BRICK_LENGTH + 0.5 * (row % 2) + 40
    dots_along = np.where(is_side, BRICK_LENGTH * factor * np.abs(across) / DISTANCE, BRICK_LENGTH * factor)
    dots_down = np.where(is_floor, height * factor * down / DISTANCE, height * factor)
    joint = (shifted % 1 * dots_along < 1.3) | (rows / height % 1 * dots_down < 1.3)

    tone = noise3(np.floor(shifted) + 0.5, row % 60 + 0.5, wall + 0.5, 90, 60, 4, 5)
    rough = noise3(X / 5 + 3, Y / 4 + 3, NOTHING, 90, 90, 1, 6)

    # The fire lights what is near and what faces it
    to_fire = np.stack([FIRE_AT[0] - x, FIRE_AT[1] - y, FIRE_AT[2] - depth])
    distance = np.sqrt((to_fire ** 2).sum(0))
    facing = np.where(is_floor, -to_fire[1], np.where(is_side, np.abs(to_fire[0]), -to_fire[2]))
    light = np.clip(facing / distance, 0, 1) * (62 / distance) ** 2.2
    light = 1.25 * light / (light + 0.5) + tone * 0.17 + rough * 0.17
    corner = np.minimum(np.abs(np.abs(x) - HALF_WIDTH) + np.where(is_side, DISTANCE - depth, 0),
                        np.abs(y - EYE_LEVEL) + np.where(is_floor, DISTANCE - depth, 0))
    light = light * (0.75 + 0.25 * np.clip(corner / 7, 0, 1))
    to_edge = np.minimum(np.minimum(X, WIDTH - 1 - X) / 26, (HEIGHT - 1 - Y) / 10)
    light = light - 0.55 * (1 - np.clip(to_edge, 0, 1)) - 0.30 * np.clip((50 - Y) / 50, 0, 1)
    return np.where(joint, 0, np.clip(light, 0, 0.94))


_LOGS, _BARK, _CUTS = map(to_cells, _paint_logs())
_WALL = to_cells(_paint_room())
_ROW, _COLUMN = np.divmod(np.arange(ROWS * COLUMNS), COLUMNS)
_IN_FIRE = np.isin(_ROW, FIRE_ROWS) & np.isin(_COLUMN, FIRE_COLUMNS)


# ------------------------------------------------------------------ what burns

class Clock:
    """Turns speeds into whole numbers of cycles, so that the last frame leads to the first."""

    def __init__(self, number, count, per_second):
        self.time = number / count
        self._seconds = count / per_second

    def cycles(self, speed):
        """Speed: cycles per second"""
        return max(1, round(speed * self._seconds))

    def wave(self, speed, start=0.0):
        return np.sin(2 * np.pi * (self.cycles(speed) * self.time + start))

    def rising(self, x, y, speed, seed, layer=0):
        """Noise that moves upwards"""
        cycles = self.cycles(speed)
        return noise3(x + 3, y + cycles * self.time + 9 * cycles, NOTHING + layer, 60, cycles, 6, seed)


def _heat(clock, level):
    """0: nothing, 1: red, 2: yellow, 3: white"""
    height = (FIRE_FLOOR - Y) / 120
    lift = np.clip(height, 0, 1.3) ** 0.8
    sway = (clock.rising(X / 70, Y / 60, 0.83, 11) * 20 + clock.rising(X / 30, Y / 34, 1.67, 12) * 8) * lift
    from_middle = (X + sway - 128) / (48 * (1 - 0.45 * np.clip(height, 0, 1.3)) + 4)
    tongues = (0.84 + 0.34 * clock.rising((X + sway) / 21, Y / 110, 1.25, 13, 2)
               + 0.20 * clock.rising((X + sway) / 11, Y / 50, 2.5, 14, 2))
    top = np.clip(1 - np.abs(from_middle) ** 2.4, 0, 1) * tongues * (0.88 + 0.24 * level)
    heat = np.where((top > 0) & (height > -0.05), (top - np.clip(height, 0, 1.3)) * 5.4, 0)
    heat = heat + clock.rising(X / 9, Y / 15, 4.2, 15, 4) * 0.55 * (heat > 0)
    return np.clip(heat, 0, 2.72)


def _embers(clock, level):
    """The value of the row of cells below the logs: up to 1 red, up to 2 yellow."""
    aside = np.abs(X - 126) / 66
    lump = noise3(X / 4.5 + 3, Y / 3 + 3, NOTHING, 90, 90, 1, 22)
    heap = (Y < 176.5 - 7 * aside ** 3 + 2 * noise3(X / 6 + 3, NOTHING, NOTHING, 90, 9, 1, 24)) & (aside < 1)
    cycles = clock.cycles(0.6)
    glow = (noise3(X / 9 + 3, Y / 6 + 3, NOTHING + cycles * clock.time, 90, 90, cycles, 21) * 0.9
            + 1.72 - aside * 1.1 + (level - 0.5) * 0.4 + lump * 0.4)
    return np.where(heap & (lump < 0.24), np.clip(glow, 0, 2), 0)


def _burning_bark(clock, level):
    """Places where the fire has eaten into the logs. Added to the bark: above 1 it is yellow."""
    glow = 0 * X
    for x, y, width, height, slope, strength, seed in BURNT:
        cracks = noise3(X / 13 + 3, (Y - X * slope) / 2.6 + 3, NOTHING, 60, 90, 1, seed)
        shape = 0.75 - 0.75 * np.hypot((X - x) / width, (Y - y - (X - x) * slope) / height) + 1.1 * cracks
        pulse = 0.85 + 0.25 * clock.wave(0.33, seed / 7) + 0.35 * (level - 0.5)
        glow = np.maximum(glow, np.clip(shape * 2.6, 0, 1.7) * pulse * strength)
    return glow


def _ember_colours(value, most_black=16):
    """The value goes up to 1 (red) and 2 (yellow). Returns the best pair for a cell, and its value from 0 to 1.

    Most black: up to so many black dots may become red, for the sake of a smooth glow.
    """
    if (value > 1.3).sum() < 14:
        return BLACK, RED, value
    if (value < 0.3).sum() < most_black:
        return RED, YELLOW, value - 1
    return BLACK, YELLOW, value / 2


def paint(number, count, per_second):
    """Paint a frame of the loop."""
    clock = Clock(number, count, per_second)
    level = 0.5 + 0.22 * clock.wave(0.42) + 0.16 * clock.wave(1.04, 0.3) + 0.12 * clock.wave(1.9, 0.1)
    heat = to_cells(_heat(clock, level)) * _IN_FIRE[:, None]
    embers = to_cells(_embers(clock, level))
    burning = to_cells(_burning_bark(clock, level)) * ((_BARK > 0) & ~_CUTS)

    count = ROWS * COLUMNS
    kind, paper, ink = np.full(count, WALL), np.full(count, BLACK), np.full(count, RED)
    bright, values = np.zeros(count, int), np.zeros((count, 64))
    for cell in range(count):
        log, warm = _LOGS[cell], heat[cell]
        free = ~log
        average = warm[free].mean() if free.any() else 0
        burns = free.any() and warm[free].max() > 0.45
        from_middle = abs(_COLUMN[cell] - 15.5)
        if _ROW[cell] == EMBERS_ROW and embers[cell].any():
            kind[cell], bright[cell] = EDGE, 1
            paper[cell], ink[cell], value = _ember_colours(embers[cell])
        elif burning[cell].max() > 0.4 and not burns and not _CUTS[cell].any():
            kind[cell], bright[cell] = EDGE, 1
            value = np.where(log, _BARK[cell] * 0.8, _WALL[cell]) + burning[cell]
            paper[cell], ink[cell], value = _ember_colours(value, most_black=16 if _ROW[cell] > 18 else 34)
        elif burns and log.sum() > 5:                               # logs are black against the fire
            step = 1 if average < 1.25 else 2
            kind[cell], ink[cell], bright[cell] = EDGE, HEAT[step], average > 0.95
            value = np.where(free, warm / step, _BARK[cell] * (0.95 if step == 1 else 0.5))
        elif burns:
            high = np.percentile(warm[free], 88)
            bright[cell] = average > 0.95
            if high < 1.15 or average < 0.8:
                kind[cell], value = FRINGE, np.where(warm < 0.35, np.maximum(warm, _WALL[cell]), warm)
            elif average < 2.05:
                kind[cell], paper[cell], ink[cell], value = FLAME, RED, YELLOW, warm - 1
            else:
                kind[cell], paper[cell], ink[cell], value = CORE, YELLOW, WHITE, warm - 2
        elif log.any():
            value = np.where(log, _BARK[cell], _WALL[cell])
            bright[cell] = _CUTS[cell].sum() > 6 or level - from_middle * 0.035 + 0.12 * (_ROW[cell] < 19) > 0.33
        else:
            value = _WALL[cell]
            bright[cell] = value.mean() + (level - 0.5) * 0.5 > 0.62
        values[cell] = np.clip(value, 0, 1)
    return Cells(kind, paper, ink, bright, values)
