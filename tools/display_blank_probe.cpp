// Render an archived native checkpoint with an artificial CNT display bit.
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
    if (argc != 7) throw std::runtime_error("usage: probe state program tiles sprites blank output.ppm");
    const auto program = read_file(argv[2]), tiles = read_file(argv[3]), sprites = read_file(argv[4]);
    Machine machine(program);
    unsigned frame = 0;
    ga2_checkpoint::checkpoint(machine, frame, argv[1], true);
    if (frame != 1558) throw std::runtime_error("expected native frame 1558");
    const int blank = std::atoi(argv[5]);
    if (blank != 0 && blank != 1) throw std::runtime_error("blank must be 0 or 1");
    if (blank) machine.io_latches[14] &= ~2u;
    std::ofstream output(argv[6], std::ios::binary);
    tile_preview::write_ppm(machine, tiles, output, sprites, 320);
    if (!output) throw std::runtime_error("cannot write output");
}
