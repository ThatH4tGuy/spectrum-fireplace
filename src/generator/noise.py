"""Periodic gradient (Perlin) noise."""
import itertools

import numpy as np


def noise3(x, y, z, period_x, period_y, period_z, seed):
    """Smooth noise at the given coordinates, roughly between -1 and 1.

    The pattern repeats after the given number of units along each axis. That
    is what makes it possible to animate it in a loop without a seam.
    """
    random = np.random.default_rng(seed)
    gradients = random.normal(size=(period_x, period_y, period_z, 3))
    gradients /= np.linalg.norm(gradients, axis=-1, keepdims=True)

    position = np.broadcast_arrays(x, y, z)
    corner = [np.floor(p).astype(int) for p in position]
    offset = [p - c for p, c in zip(position, corner)]
    weight = [_smooth_step(o) for o in offset]

    total = 0
    for dx, dy, dz in itertools.product((0, 1), repeat=3):      # the 8 corners of the unit cube
        gradient = gradients[(corner[0] + dx) % period_x,
                             (corner[1] + dy) % period_y,
                             (corner[2] + dz) % period_z]
        slope = (gradient[..., 0] * (offset[0] - dx)
                 + gradient[..., 1] * (offset[1] - dy)
                 + gradient[..., 2] * (offset[2] - dz))
        total = total + (slope
                         * (weight[0] if dx else 1 - weight[0])
                         * (weight[1] if dy else 1 - weight[1])
                         * (weight[2] if dz else 1 - weight[2]))
    return total * 1.5


def _smooth_step(t):
    """Fade from 0 to 1 with zero slope and curvature at both ends."""
    return t * t * t * (t * (t * 6 - 15) + 10)
