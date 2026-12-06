// Diagnostic only: render the archived opening checkpoint, optionally forcing
// its player sprite to be a shadow command. This does not run guest code or
// change the checkpoint on disk.
#include "checkpoint.h"
#include "tile_preview.h"

#include <fstream>
#include <iostream>
#include <iterator>
#include <stdexcept>
#include <string_view>
#include <vector>

static std::vector<std::uint8_t> read_file(const char* path) {
    std::ifstream in(path, std::ios::binary);
    if (!in) throw std::runtime_error("cannot open input file");
    return {std::istreambuf_iterator<char>(in), {}};
}

int main(int argc, char** argv) {
    try {
        if (argc != 7 || (std::string_view(argv[6]) != "0" && std::string_view(argv[6]) != "1"))
            throw std::runtime_error("usage: probe checkpoint program tiles sprites output.ppm force-shadow-0-or-1");
        auto program = read_file(argv[2]);
        auto tiles = read_file(argv[3]);
        auto sprites = read_file(argv[4]);
        Machine machine(program);
        unsigned frame = 0;
        ga2_checkpoint::checkpoint(machine, frame, argv[1], true);
        // This is deliberately restricted to the documented frame and command.
        if (frame != 1535 || machine.sprite_ram[0x8030] != 0x44 || machine.sprite_ram[0x8031] != 0)
            throw std::runtime_error("unexpected opening frame or sprite command");
        if (std::string_view(argv[6]) == "1") machine.sprite_ram[0x8031] |= 8;
        std::ofstream out(argv[5], std::ios::binary);
        if (!out) throw std::runtime_error("cannot open output file");
        tile_preview::write_ppm(machine, tiles, out, sprites, tile_preview::visible_width(machine));
        if (!out) throw std::runtime_error("cannot write output file");
    } catch (const std::exception& e) {
        std::cerr << e.what() << '\n';
        return 1;
    }
}
