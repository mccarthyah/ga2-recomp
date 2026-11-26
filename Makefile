PYTHON ?= python3
CXX ?= c++
CXXFLAGS ?= -O2 -Wall -Wextra -Wpedantic
ROM ?= ga2.zip

.PHONY: all run test prep verify clean FORCE
all: build/ga2_boot build/program.bin

build:
	mkdir -p $@

# Revalidate even if ROM points to a different archive with an older timestamp.
build/reset.cpp build/program.bin &: tools/recompile.py tools/ga2_rom.py tools/ga2_manifest.json $(ROM) FORCE | build
	$(PYTHON) tools/recompile.py "$(ROM)" build/reset.cpp.tmp --image build/program.bin.tmp
	cmp -s build/reset.cpp.tmp build/reset.cpp || mv build/reset.cpp.tmp build/reset.cpp
	mv build/program.bin.tmp build/program.bin
	rm -f build/reset.cpp.tmp

build/v25_startup.h: tools/lift_v25_startup.py tools/ga2_v25.py tools/ga2_rom.py tools/ga2_manifest.json $(ROM) FORCE | build
	$(PYTHON) tools/lift_v25_startup.py "$(ROM)" $@.tmp
	cmp -s $@.tmp $@ || mv $@.tmp $@
	rm -f $@.tmp

build/ga2_boot: src/main.cpp src/machine.h src/text_layer.h src/tile_preview.h build/reset.cpp build/v25_startup.h
	$(CXX) $(CPPFLAGS) $(CXXFLAGS) -std=c++20 -Isrc -Ibuild src/main.cpp build/reset.cpp $(LDFLAGS) -o $@

run: all
	./build/ga2_boot

build/test_machine: tests/test_machine.cpp src/machine.h src/text_layer.h src/tile_preview.h | build
	$(CXX) $(CPPFLAGS) $(CXXFLAGS) -std=c++20 -Isrc $< $(LDFLAGS) -o $@

test: all build/test_machine
	$(PYTHON) tools/prep_ga2.py "$(ROM)" --verify-only
	$(PYTHON) -m unittest discover -s tests
	./build/test_machine
	./build/ga2_boot --check

prep:
	$(PYTHON) tools/prep_ga2.py "$(ROM)"

verify:
	$(PYTHON) tools/prep_ga2.py "$(ROM)" --verify-only

clean:
	rm -rf build
