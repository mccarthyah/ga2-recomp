// Browser adapter shares the native v2 checkpoint serializer verbatim.
#include "machine.h"
#include "checkpoint.h"
#include "tile_preview.h"
#include "v25_startup.h"
#include <memory>
#include <sstream>
#include <vector>

namespace {
std::vector<std::uint8_t> program, tiles_web, sprites_web, rgba;
std::unique_ptr<Machine> game;
unsigned frame_web = 0;
std::string error_web;
std::vector<std::uint8_t> read_exact(const char* path, std::size_t size) {
    std::vector<std::uint8_t> result(size);
    std::ifstream file(path, std::ios::binary);
    if (!file.read(reinterpret_cast<char*>(result.data()), size) || file.peek() != std::char_traits<char>::eof())
        throw std::runtime_error(std::string("Invalid or missing file: ") + path);
    return result;
}
template<class F> int guarded(F f) {
    try { error_web.clear(); f(); return 1; }
    catch (const std::exception& e) { error_web = e.what(); }
    catch (const ProtectionUnavailable&) { error_web = "Protection device operation is not implemented"; }
    catch (const EepromDataUnavailable&) { error_web = "Unsupported EEPROM command"; }
    catch (...) { error_web = "Unknown runtime failure"; }
    return 0;
}
void require_game() { if (!game) throw std::runtime_error("Game is not initialized"); }
}
extern "C" {
const char* ga2_error() { return error_web.c_str(); }
unsigned ga2_frame_number() { return frame_web; }
unsigned ga2_pc() { return game ? game->pc : 0; }
int ga2_init() { return guarded([] {
    game.reset();
    program = read_exact("/input/program.bin", 0x200000);
    tiles_web = read_exact("/input/tiles.bin", 0x400000);
    sprites_web = read_exact("/input/sprites.bin", 0x1000000);
    const auto seed = read_exact("/input/settings.bin", 128);
    game = std::make_unique<Machine>(program);
    v25_startup(*game);
    std::copy(seed.begin(), seed.end(), game->eeprom_seed.begin());
    game->scripted_coin_start = true;
    game->eeprom_allow_writes = true;
    game->budget = 11000000;
    frame_web = 0;
}); }
int ga2_boot() { return guarded([] {
    require_game();
    const char* reason = run_reset(*game);
    if (std::string_view(reason) != "instruction budget exhausted")
        throw std::runtime_error(std::string("Guest stopped during boot: ") + reason);
}); }
int ga2_load() { return guarded([] { require_game(); ga2_checkpoint::checkpoint(*game, frame_web, "/input/checkpoint.state", true); }); }
int ga2_save() { return guarded([] { require_game(); ga2_checkpoint::checkpoint(*game, frame_web, "/output.state", false); }); }
int ga2_step(unsigned p1, unsigned p2, unsigned p3, unsigned p4) { return guarded([&] {
    require_game();
    auto& m = *game;
    m.practice_lock_health = (p1 & 4096) != 0;
    m.practice_lock_magic = (p1 & 2048) != 0;
    m.io_inputs[0] = static_cast<std::uint8_t>(~p1);
    m.io_inputs[1] = static_cast<std::uint8_t>(~p2);
    m.ppi_inputs[0] = static_cast<std::uint8_t>(~p3);
    m.ppi_inputs[1] = static_cast<std::uint8_t>(~p4);
    m.ppi_inputs[2] = static_cast<std::uint8_t>(~((p3 >> 8) | ((p4 >> 8) << 1)));
    m.live_service_pressed = (p1 & 256 ? 0x10 : 0) | (p1 & 512 ? 0x04 : 0)
        | (p2 & 256 ? 0x20 : 0) | (p2 & 512 ? 0x08 : 0) | (p1 & 8192 ? 0x02 : 0) | (p1 & 16384 ? 0x01 : 0);
    m.budget += Machine::frame_clocks / 8;
    const char* reason = run_reset(m);
    if (std::string_view(reason) != "instruction budget exhausted") {
        std::ostringstream msg;
        msg << "Guest stopped at 0x" << std::hex << m.pc << ": " << reason;
        if (m.pc == 0x132945) msg << " (object callback 0x" << m.read32(m.r[20] + 2) << ')';
        throw std::runtime_error(msg.str());
    }
    ++frame_web;
}); }
unsigned ga2_width() { return game ? tile_preview::visible_width(*game) : 0; }
const std::uint8_t* ga2_render() {
    if (!guarded([] {
        require_game();
        const unsigned width = tile_preview::visible_width(*game);
        const auto sprite_frame = sprite_preview::render(*game, sprites_web);
        rgba.resize(width * text_layer::height * 4);
        for (unsigned y = 0; y < text_layer::height; ++y) for (unsigned x = 0; x < width; ++x) {
            auto color = tile_preview::pixel_color(*game, tile_preview::pixel_layers(*game, tiles_web, x, y, sprite_frame[y * text_layer::width + x]));
            auto i = (y * width + x) * 4;
            for (unsigned c = 0; c < 3; ++c) { unsigned v = (color >> (5 * c)) & 31; rgba[i + c] = (v << 3) | (v >> 2); }
            rgba[i + 3] = 255;
        }
    })) return nullptr;
    return rgba.data();
}
}
