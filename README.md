# Fireplace for the ZX Spectrum

A cosy fire for the ZX Spectrum, with 48K and 128K. It is a small relative of the [C64 fireplace](https://github.com/ThatH4tGuy/c64-fireplace) and the one for the Amiga 1200.

![Fireplace](docs/fireplace.gif)

## Running it

To just use it, take `release/spectrum-fireplace.zip`. The `README.txt` inside explains how to start it.

| File | For | Loop | Sound |
|---|---|---|---|
| `fireplace-128.tap` | 128K, +2, +2A, +2B, +3 | 210 frames, 12.6 seconds | sound chip |
| `fireplace-48.tap` | 48K | 150 frames, 9 seconds | beeper, only crackles |

| Key | Effect |
|---|---|
| M | sound on and off |
| N | only the background sound on and off (128K) |
| Q | back to BASIC |

## How it works

- **Two colours per cell.** The Spectrum has 256 x 192 dots, but each cell of 8 x 8 dots can only have two colours, both bright or both not. The heat of the fire goes from black to red, yellow and white, so two neighbours are always enough. Everything in between is made of patterns of dots.
- **Perspective.** The walls and the hearth are only red and black, so they do not care about the cells: they are bricks on a back wall, two side walls and a floor, seen in perspective. How bright they are depends on the distance to the fire and on whether they face it.
- **Glowing wood.** The logs have cracks that glow where flames or embers are close. Each spot fades and flares up at its own pace.
- **Tiles.** The flames are calculated on the PC. Every cell with fire is replaced by the most similar of 256 tiles. There are four such dictionaries: flames in front of the wall, red to yellow, yellow to white, and everything on and around the logs, like their edges, their glowing cracks and the embers. The tiles are averages of the brightness, not of the dots, so their patterns stay clean.
- **Only the changes.** A frame is a list of cells that differ from the frame before, about 180 bytes. Cells of the wall that only get brighter or darker cost no more than their colours.
- **Behind the beam.** There is no second screen. The drawing starts when the beam of the TV has nearly finished the picture, and it is done before the beam comes back to the same place, so there is no tearing. That happens at every third interrupt, which makes 16.7 frames per second.
- **Memory of the 128K.** Five banks take turns at `$C000`. Each holds 42 frames and dictionaries that were made for them.
- **Sound.** Crackles come at random times, and every few seconds the fire changes between silent, calm and lively. On the 48K they are clicks of the beeper, and shorter clicks are quieter. On the 128K they are short bursts of noise above a soft hiss that rises and falls.

## Building

| Tool | Used for |
|---|---|
| Python 3 with NumPy and Pillow | the generator |
| [Pasmo](https://pasmo.speccy.org/) | assembler |
| GNU make, `zip` | |
| [Fuse](https://fuse-emulator.sourceforge.net/) | only for `make run` |

| Command | Result |
|---|---|
| `make` | both tape files and the zip in `release/` |
| `make run`, `make run MACHINE=48` | starts one of them in Fuse |

Pasmo accepts some instructions that the Z80 does not have, like `bit 7,ixh`, without a warning.

## Files

```
src/generator/      Python: makes the pictures and the data
  gen.py            the main script, writes everything to build/
  scene.py          paints the room, logs, flames and embers
  tiles.py          dictionaries, and the list of changes for each frame
  noise.py          Perlin noise, from the C64 version
src/player/         Z80 assembler (Pasmo), one source for both machines
  fireplace.asm     main loop, drawing, keyboard
  load.asm          loads the five banks of the 128K version
  random.asm        random numbers, and when it crackles
  beeper.asm        sound of the 48K
  soundchip.asm     sound of the 128K
src/tools/
  mktap.py          writes the tape files, with the BASIC program that loads the rest
docs/               the moving picture above, a copy of build/128/preview.gif
release/            what is published. README.txt is written by hand
```

## Tested with

Fuse, as 48K, 128K, +2, +2A and +3, with the original ROMs, and The Spectrum by Retro Games. Not on an original Spectrum.

## License

Public domain, as far as the law allows: [CC0 1.0 Universal](https://creativecommons.org/publicdomain/zero/1.0/). This goes for the code, the pictures and the sound. Copy, change, share and sell them as you like. You do not have to ask or to give credit. There is no warranty.
