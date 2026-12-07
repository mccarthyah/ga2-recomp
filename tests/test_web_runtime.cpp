// Exercise the actual browser adapter as native C++ without requiring Emscripten.
#include "../web/runtime.cpp"
#include <cassert>
#include <sstream>
#include <string>

// ga2_render does not execute the guest; this satisfies the unused boot/step exports.
const char* run_reset(Machine&) { return "instruction budget exhausted"; }

static void expect_native_frame() {
    const auto width = ga2_width();
    const auto* pixels = ga2_render();
    assert(pixels);
    std::ostringstream ppm;
    tile_preview::write_ppm(*game, tiles_web, ppm, sprites_web, width);
    const auto data = ppm.str();
    const auto header = std::string("P6\n") + std::to_string(width) + " 224\n255\n";
    assert(data.size() == header.size() + width * 224 * 3);
    assert(data.compare(0, header.size(), header) == 0);
    for (unsigned i = 0; i < width * 224; ++i) {
        for (unsigned c = 0; c < 3; ++c)
            assert(pixels[4 * i + c] == static_cast<unsigned char>(data[header.size() + 3 * i + c]));
        assert(pixels[4 * i + 3] == 255);
    }
}

int main() {
    program.assign(0x200000, 0);
    tiles_web.assign(1, 0);
    sprites_web = {0x12, 0, 0, 0};
    game = std::make_unique<Machine>(program);
    auto& m = *game;
    m.write16(0x31ff02, 0x003f); // only backdrop and sprites
    m.write16(0x400000, 0x010a);
    m.write16(0x400002, 0x0102);
    m.write16(0x400004, 1);
    m.write16(0x400006, 8);
    m.write16(0x400008, 5);
    m.write16(0x40000a, 10);
    m.write16(0x40000e, 0x20);
    m.write16(0x400010, 0xc000);
    m.mixer_regs[0] = 4;
    m.palette_ram[0] = 0x03e0;
    m.palette_ram[0x21] = 0x001f;
    m.palette_ram[0x22] = 0x7c00;
    for (const unsigned width : {320u, 416u}) {
        m.write16(0x31ff00, width == 416 ? 0x8000 : 0);
        m.sprite_control[6] = width == 416;
        m.io_latches[14] = 2;
        for (unsigned flip = 0; flip < 4; ++flip) {
            m.sprite_control[2] = flip;
            expect_native_frame();
            const unsigned x = flip & 1 ? width - 11 : 10;
            const unsigned y = flip & 2 ? 218 : 5;
            const auto* pixels = ga2_render();
            const auto i = (y * width + x) * 4;
            assert(pixels[i] == 255 && pixels[i + 1] == 0 && pixels[i + 2] == 0 && pixels[i + 3] == 255);
        }
        m.io_latches[14] = 0;
        expect_native_frame();
        const auto* pixels = ga2_render();
        for (unsigned i = 0; i < width * 224; ++i)
            assert(pixels[i * 4] == 0 && pixels[i * 4 + 1] == 0 && pixels[i * 4 + 2] == 0 && pixels[i * 4 + 3] == 255);
    }
}
