# make          both tape images and the zip, in release/
# make run      starts the 128K version in the emulator Fuse (make run MACHINE=48)
# make clean

MACHINE = 128
VERSIONS = 48 128

GENERATOR = $(wildcard src/generator/*.py)
PLAYER    = $(wildcard src/player/*.asm)

all: release/spectrum-fireplace.zip

release/spectrum-fireplace.zip: $(VERSIONS:%=release/fireplace-%.tap) release/README.txt
	rm -f $@
	cd release && zip -q -X spectrum-fireplace.zip README.txt $(VERSIONS:%=fireplace-%.tap)

build/%/settings.inc: $(GENERATOR)
	python3 src/generator/gen.py $*

build/%/player.bin: build/%/settings.inc $(PLAYER)
	pasmo -I build/$* -I src/player --equ MACHINE=$* src/player/fireplace.asm $@ build/$*/symbols.txt

release/fireplace-%.tap: build/%/player.bin src/tools/mktap.py
	mkdir -p release
	python3 src/tools/mktap.py $* build/$* $@

run: release/fireplace-$(MACHINE).tap
	fuse-sdl --machine $(MACHINE) --tape $< --auto-load

clean:
	rm -rf build

.PRECIOUS: build/%/settings.inc build/%/player.bin
.PHONY: all run clean
