// Diagnostic hybrid: one checkpoint's sprite state, the next one's tile RAM.
// This intentionally creates a non-natural state; it is not a runtime fix.
#include "checkpoint.h"
#include "tile_preview.h"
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
    if (argc != 7) throw std::runtime_error("usage: probe sprite-state next-tile-state program tiles sprites output.ppm");
    const auto program = read_file(argv[3]), tiles = read_file(argv[4]), sprites = read_file(argv[5]);
    Machine first(program), next(program);
    unsigned first_frame = 0, next_frame = 0;
    ga2_checkpoint::checkpoint(first, first_frame, argv[1], true);
    ga2_checkpoint::checkpoint(next, next_frame, argv[2], true);
    if (next_frame != first_frame + 1) throw std::runtime_error("expected consecutive checkpoints");
    first.video_ram = next.video_ram;
    std::ofstream output(argv[6], std::ios::binary);
    tile_preview::write_ppm(first, tiles, output, sprites, 320);
    if (!output) throw std::runtime_error("cannot write output");
}
