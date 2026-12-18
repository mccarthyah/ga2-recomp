// Controlled native render only; never edits the checkpoint on disk.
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

int main(int argc, char** argv) {
    if (argc != 7) throw std::runtime_error("usage: probe state program tiles sprites mode output.ppm");
    const auto program = read_file(argv[2]), tiles = read_file(argv[3]), sprites = read_file(argv[4]);
    Machine machine(program);
    unsigned frame = 0;
    ga2_checkpoint::checkpoint(machine, frame, argv[1], true);
    if (frame != 1558) throw std::runtime_error("expected native frame 1558");
    const int mode = std::atoi(argv[5]);
    if (mode == 1 || mode == 3) {
        // Force the normally hidden NBG3 to use NBG0's pages, with high priority.
        machine.mixer_regs[0x28] = (machine.mixer_regs[0x28] & 0xf0) | 15;
        for (unsigned i = 0; i < 4; ++i) machine.video_ram[0x1ff4c + i] = machine.video_ram[0x1ff40 + i];
    }
    if (mode == 1) machine.video_ram[0x1ff01] |= 0x20;
    if (mode == 2) machine.sprite_control[2] |= 1;
    if (mode == 4) machine.sprite_control[2] |= 2;
    if (mode == 5) machine.sprite_control[2] |= 3;
    if (mode < 0 || mode > 5) throw std::runtime_error("unsupported experiment mode");
    std::ofstream output(argv[6], std::ios::binary);
    tile_preview::write_ppm(machine, tiles, output, sprites, 320);
    if (!output) throw std::runtime_error("cannot write output");
}
