#pragma once

#include "text_layer.h"
#include <algorithm>
#include <span>

// Partial compositor: backdrop, text and the two zooming tile planes.
namespace tile_preview {
inline unsigned word(const Machine& m, unsigned offset) {
    return unsigned(m.video_ram[offset]) | (unsigned(m.video_ram[offset + 1]) << 8);
}

inline unsigned mix(const Machine& m, unsigned reg, unsigned pixel) {
    const auto mixer = unsigned(m.mixer_regs[reg]) | (unsigned(m.mixer_regs[reg + 1]) << 8);
    return (((mixer & 0xf0) << 6) + ((pixel >> ((mixer >> 8) & 3)) & 0xfff0)
            + (pixel & 15)) & 0x3fff;
}

inline unsigned zoom_pixel(const Machine& m, std::span<const std::uint8_t> tiles,
                           unsigned layer, unsigned x, unsigned y) {
    const auto control = word(m, 0x1ff00);
    const bool global_flip = control & 0x200;
    const bool local_flip = control & (1u << layer);
    if (global_flip != local_flip) x = text_layer::width - 1 - x;
    if (global_flip != (local_flip && !(control & 0x100))) y = text_layer::height - 1 - y;
    const auto step_x = std::max(0x80u, word(m, 0x1ff50 + 4 * layer) & 0xfff);
    const auto step_y = control & 0x4000 ? std::max(0x80u, word(m, 0x1ff52 + 4 * layer) & 0xfff) : step_x;
    const auto coordinate = [](unsigned p, unsigned dst_step, unsigned center, unsigned start, unsigned fraction) {
        const auto bits = dst_step == 0x200 ? 9u : 10u;
        const auto sign = 1u << (bits - 1);
        center &= (sign * 2) - 1;
        const auto signed_center = (center ^ sign) - sign;
        const auto step = (0x200u << 20) / dst_step;
        return ((start << 20) + (fraction << 4) + (p - signed_center) * step) >> 20;
    };
    x = coordinate(x, step_x, word(m, 0x1ff30 + 4 * layer), word(m, 0x1ff12 + 8 * layer) & 1023,
                   word(m, 0x1ff10 + 8 * layer) & 0xff00) & 1023;
    y = coordinate(y, step_y, word(m, 0x1ff32 + 4 * layer), word(m, 0x1ff16 + 8 * layer) & 511,
                   word(m, 0x1ff14 + 8 * layer) & 0xfe00) & 511;
    const auto pages = word(m, 0x1ff40 + 4 * layer + 2 * (y / 256));
    const auto page = (pages >> (8 * (x / 512))) & 127;
    const auto entry = word(m, page * 1024 + 2 * (((y & 255) / 16) * 32 + ((x & 511) / 16)));
    const auto bank = ((control >> 10) & 1) | ((m.io_latches[7] & 1) << 1);
    const auto tile = (bank << 13) | (entry & 0x1fff);
    x = (x & 15) ^ ((entry & 0x4000) ? 15 : 0);
    y = (y & 15) ^ ((entry & 0x8000) ? 15 : 0);
    constexpr unsigned x_bytes[] = {0,0,2,2,1,1,3,3,4,4,6,6,5,5,7,7};
    const auto offset = tile * 128 + y * 8 + x_bytes[x];
    if (offset >= tiles.size()) return 0x4000;
    const auto pen = (tiles[offset] >> (x & 1 ? 0 : 4)) & 15;
    return pen ? mix(m, 0x22 + 2 * layer, (((entry >> 4) & 0x1ff) << 4) | pen) : 0x4000;
}

inline unsigned pixel(const Machine& m, std::span<const std::uint8_t> tiles, unsigned x, unsigned y) {
    const auto backdrop = word(m, 0x1ff5e);
    const auto line = (word(m, 0x1ff00) & 0x200) ? text_layer::height - 1 - y : y;
    auto color = mix(m, 0x2c, (backdrop & 0x1e00) + ((backdrop & 0x8000) ? ((backdrop + line) & 511) : 0));
    unsigned best = 8;
    const auto disables = word(m, 0x1ff02), layer_disables = word(m, 0x1ff8e);
    for (unsigned layer = 0; layer < 3; ++layer) {
        const auto disable_bit = layer ? layer - 1 : 4;
        if ((disables & (1u << disable_bit)) || (layer_disables & (1u << layer))) continue;
        const auto priority = m.mixer_regs[0x20 + 2 * layer] & 15;
        const auto rank = priority * 8 + 6 - layer;
        if (!priority || rank <= best) continue;
        const auto index = layer ? zoom_pixel(m, tiles, layer - 1, x, y) : text_layer::palette_index(m, x, y);
        if (index < 0x4000) { color = index; best = rank; }
    }
    return color;
}

inline void write_ppm(const Machine& m, std::span<const std::uint8_t> tiles, std::ostream& out) {
    out << "P6\n" << text_layer::width << ' ' << text_layer::height << "\n255\n";
    for (unsigned y = 0; y < text_layer::height; ++y)
        for (unsigned x = 0; x < text_layer::width; ++x) {
            const auto color = m.palette_ram[pixel(m, tiles, x, y)];
            for (unsigned shift : {0u, 5u, 10u}) {
                const auto component = (color >> shift) & 31;
                out.put(static_cast<char>((component << 3) | (component >> 2)));
            }
        }
}
} // namespace tile_preview
