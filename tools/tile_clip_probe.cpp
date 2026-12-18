// Artificial clipping setups for a single native frame; the input state is never edited.
#include "checkpoint.h"
#include "tile_preview.h"
#include <cstdlib>
#include <fstream>
#include <iterator>
#include <stdexcept>
#include <vector>

static std::vector<std::uint8_t> read_file(const char* path) {
    std::ifstream file(path, std::ios::binary);
    if (!file) throw std::runtime_error("cannot open input");
    return {std::istreambuf_iterator<char>(file), {}};
}

static void setup(Machine& m, int mode) {
    if (!mode) return;
    const auto set = [&](unsigned offset, unsigned value) { m.write16(0x300000 + offset, value); };
    if (mode == 8 || mode == 10) {
        set(0x1ff00, tile_preview::word(m, 0x1ff00) | 0x200);
        if (mode == 8) set(0x1ff02, tile_preview::word(m, 0x1ff02) | 0x10);
        return;
    }
    const auto rect = [&](unsigned i, unsigned x0, unsigned y0, unsigned x1, unsigned y1) {
        set(0x1ff60 + 8 * i, x0); set(0x1ff62 + 8 * i, y0);
        set(0x1ff64 + 8 * i, x1); set(0x1ff66 + 8 * i, y1);
    };
    if (mode == 11 || mode == 12) {
        rect(0, 40, 35, 180, 185);
        unsigned enable = (tile_preview::word(m, 0x1ff02) | 0x1000) & ~0x80u;
        if (mode == 12) enable |= 0x80;
        set(0x1ff02, enable);
        set(0x1ff06, (tile_preview::word(m, 0x1ff06) & 0xff0f) | 0x10);
        return;
    }
    unsigned enable = tile_preview::word(m, 0x1ff02) | 0x800;
    if (mode == 2 || mode == 6) enable |= 0x40;
    else enable &= ~0x40u;
    if (mode == 7) enable |= 0x10;
    set(0x1ff02, enable);
    rect(0, 40, 35, 180, 185); rect(1, 130, 60, 280, 160);
    rect(2, 0, 0, 319, 223); rect(3, 0, 0, 319, 223);
    const unsigned mask = mode <= 2 || mode == 7 || mode == 9 ? 1 : mode == 3 ? 3 : mode == 4 || mode == 13 ? 4 : mode == 5 ? 8 : 12;
    set(0x1ff06, (tile_preview::word(m, 0x1ff06) & 0xfff0) | mask);
    if ((mode >= 4 && mode <= 6) || mode == 13) {
        set(0x1ff04, 0xf000 | (mode == 4 || mode == 13 ? 0x10 : mode == 5 ? 0x20 : 0x30));
        for (unsigned y = 0; y < 224; ++y) {
            set(0x1e000 + 2 * y, y % 13 ? 20 + y % 60 : 0xffff);
            set(0x1e400 + 2 * y, 160 + y % 30);
            set(0x1e200 + 2 * y, 150 + y % 20);
            set(0x1e600 + 2 * y, y % 17 ? 260 + y % 30 : 0xffff);
        }
    }
    if (mode == 7 || mode == 9 || mode == 13) set(0x1ff00, tile_preview::word(m, 0x1ff00) | 0x200);
}

int main(int argc, char** argv) {
    if (argc != 7) throw std::runtime_error("usage: probe state program tiles sprites mode output.ppm");
    const auto program = read_file(argv[2]), tiles = read_file(argv[3]), sprites = read_file(argv[4]);
    Machine machine(program);
    unsigned frame = 0;
    ga2_checkpoint::checkpoint(machine, frame, argv[1], true);
    if (frame != 1558) throw std::runtime_error("expected native frame 1558");
    const int mode = std::atoi(argv[5]);
    if (mode < 0 || mode > 13) throw std::runtime_error("unsupported experiment mode");
    setup(machine, mode);
    std::ofstream output(argv[6], std::ios::binary);
    tile_preview::write_ppm(machine, tiles, output, sprites, 320);
    if (!output) throw std::runtime_error("cannot write output");
}
