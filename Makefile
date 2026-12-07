PYTHON ?= python3
CXX ?= c++
CXXFLAGS ?= -O2 -Wall -Wextra -Wpedantic
# Optimizing the very large generated control-flow graph is expensive; keep
# the renderer optimized and make the translated unit independently tunable.
LIFT_CXXFLAGS ?= -O0
ROM ?= ga2.zip

.PHONY: all run test prep verify clean FORCE
all: build/ga2_boot build/program.bin

build:
	mkdir -p $@

# Revalidate even if ROM points to a different archive with an older timestamp.
build/reset.cpp build/program.bin &: tools/recompile.py tools/ga2_rom.py tools/ga2_manifest.json $(ROM) FORCE | build
	$(PYTHON) tools/recompile.py "$(ROM)" build/reset.cpp.tmp --partitioned --image build/program.bin.tmp
	cmp -s build/reset.cpp.tmp build/reset.cpp || mv build/reset.cpp.tmp build/reset.cpp
	mv build/program.bin.tmp build/program.bin
	rm -f build/reset.cpp.tmp

build/v25_startup.h: tools/lift_v25_startup.py tools/ga2_v25.py tools/ga2_rom.py tools/ga2_manifest.json $(ROM) FORCE | build
	$(PYTHON) tools/lift_v25_startup.py "$(ROM)" $@.tmp
	cmp -s $@.tmp $@ || mv $@.tmp $@
	rm -f $@.tmp

build/reset.o: build/reset.cpp src/machine.h
	$(CXX) $(CPPFLAGS) $(CXXFLAGS) $(LIFT_CXXFLAGS) -std=c++20 -Isrc -Ibuild -c $< -o $@

build/ga2_boot: src/main.cpp src/checkpoint.h src/machine.h src/text_layer.h src/tile_preview.h src/sprite_preview.h build/reset.o build/v25_startup.h
	$(CXX) $(CPPFLAGS) $(CXXFLAGS) -std=c++20 -Isrc -Ibuild src/main.cpp build/reset.o $(LDFLAGS) -o $@

run: all
	./build/ga2_boot

build/test_machine: tests/test_machine.cpp src/machine.h src/text_layer.h src/tile_preview.h src/sprite_preview.h | build
	$(CXX) $(CPPFLAGS) $(CXXFLAGS) -std=c++20 -Isrc $< $(LDFLAGS) -o $@

build/test_web_runtime: tests/test_web_runtime.cpp web/runtime.cpp src/machine.h src/checkpoint.h src/text_layer.h src/tile_preview.h src/sprite_preview.h build/v25_startup.h | build
	$(CXX) $(CPPFLAGS) $(CXXFLAGS) -std=c++20 -Isrc -Ibuild $< $(LDFLAGS) -o $@

test: all build/test_machine build/test_web_runtime
	$(PYTHON) tools/prep_ga2.py "$(ROM)" --output build/roms
	$(PYTHON) -m unittest discover -s tests
	./build/test_machine
	./build/test_web_runtime
	./build/ga2_boot --check
	$(PYTHON) tools/check_gameplay_regressions.py --exe ./build/ga2_boot

prep:
	$(PYTHON) tools/prep_ga2.py "$(ROM)"

verify:
	$(PYTHON) tools/prep_ga2.py "$(ROM)" --verify-only

clean:
	rm -rf build
