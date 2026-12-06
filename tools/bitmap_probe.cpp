// Artificial bitmap setups for one native frame; the checkpoint is not edited.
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
    for (unsigned i = 0; i < 0x1000; ++i)
        m.write16(0x300000 + 2 * i, (i * 13 ^ (i >> 3) ^ 0xa3c5) & 0xffff);
    for (unsigned i = 0; i < 256; ++i)
        m.palette_ram[0x1000 + i] = (i * 3 & 31) | ((i * 7 & 31) << 5) | ((i * 11 & 31) << 10);
    m.write16(0x31ff02, tile_preview::word(m, 0x1ff02) & ~0x20u);
    m.write16(0x31ff00, (tile_preview::word(m, 0x1ff00) & ~0x800u) |
                         ((mode == 2 || mode == 8) ? 0x800 : 0) |
                         ((mode == 6 || mode == 9 || mode == 10) ? 0x200 : 0));
    m.write16(0x31ff88, mode == 8 ? 507 : 0);
    m.write16(0x31ff8a, mode == 8 ? 250 : (mode == 9 || mode == 10) ? 329 : 0);
    // Row 511 includes control RAM. Normalize this otherwise-different page
    // selector when the flipped wrap experiment samples it as bitmap data.
    if (mode == 9 || mode == 10) m.write16(0x31ff4c, 0x0800);
    m.write16(0x31ff8c, 0x100);
    m.mixer_regs[0x2a] = mode == 7 ? 1 : 15;
    m.mixer_regs[0x2b] = 0;
    m.mixer_regs[0x3a] = mode == 5 ? 0xc0 : 0;
    m.mixer_regs[0x3b] = mode == 5 ? 0x3f : 0;
    if (mode == 5) m.mixer_regs[0x4f] = 0x0b;
    if (mode == 3 || mode == 4 || mode == 9 || mode == 10) {
        m.write16(0x31ff02, tile_preview::word(m, 0x1ff02) | 0x8000 | ((mode == 4 || mode == 10) ? 0x400 : 0));
        m.write16(0x31ff80, 40); m.write16(0x31ff82, 5);
        m.write16(0x31ff84, 230); m.write16(0x31ff86, 40);
    }
}

int main(int argc, char** argv) {
    if (argc != 7) throw std::runtime_error("usage: probe state program tiles sprites mode output.ppm");
    const auto program = read_file(argv[2]), tiles = read_file(argv[3]), sprites = read_file(argv[4]);
    Machine machine(program);
    unsigned frame = 0;
    ga2_checkpoint::checkpoint(machine, frame, argv[1], true);
    if (frame != 1558) throw std::runtime_error("expected native frame 1558");
    const int mode = std::atoi(argv[5]);
    if (mode < 0 || mode > 10) throw std::runtime_error("unsupported experiment mode");
    setup(machine, mode);
    std::ofstream output(argv[6], std::ios::binary);
    tile_preview::write_ppm(machine, tiles, output, sprites, 320);
    if (!output) throw std::runtime_error("cannot write output");
}
