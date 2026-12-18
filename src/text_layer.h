#pragma once

#include "machine.h"
#include <ostream>

// Isolated System 32 text plane. Deliberately not a screen compositor.
namespace text_layer {
inline constexpr unsigned width = 416, height = 224;

inline unsigned palette_index(const Machine& m, unsigned x, unsigned y, unsigned screen_width = width) {
    if (x >= screen_width || y >= height) return 0x4000;
    const auto word = [&m](unsigned offset) {
        return unsigned(m.video_ram[offset]) | (unsigned(m.video_ram[offset + 1]) << 8);
    };
    if (word(0x1ff00) & 0x200) {
        x = screen_width - 1 - x;
        y = height - 1 - y;
    }
    const auto control = word(0x1ff5c);
    const auto page = ((control >> 4) & 31) * 4096;
    const auto entry = word(page + 2 * ((y / 8) * 64 + x / 8));
    const auto tile = ((control & 7) << 9) | (entry & 511);
    const auto packed = m.video_ram[tile * 32 + (y % 8) * 4 + (x % 8) / 2];
    const auto pen = (packed >> (x % 2 ? 0 : 4)) & 15;
    if (!pen) return 0x4000; // transparent, outside palette RAM
    const auto color = (entry >> 9) * 16;
    const auto mixer = unsigned(m.mixer_regs[0x20]) | (unsigned(m.mixer_regs[0x21]) << 8);
    return (((mixer & 0xf0) << 6) + ((color >> ((mixer >> 8) & 3)) & 0xfff0) + pen) & 0x3fff;
}

inline unsigned write_ppm(const Machine& m, std::ostream& out) {
    out << "P6\n" << width << ' ' << height << "\n255\n";
    unsigned opaque = 0;
    for (unsigned y = 0; y < height; ++y) {
        for (unsigned x = 0; x < width; ++x) {
            const auto index = palette_index(m, x, y);
            const auto color = index < m.palette_ram.size() ? m.palette_ram[index] : 0;
            opaque += index < m.palette_ram.size();
            for (unsigned shift : {0u, 5u, 10u}) {
                const auto component = (color >> shift) & 31;
                out.put(static_cast<char>((component << 3) | (component >> 2)));
            }
        }
    }
    return opaque;
}
} // namespace text_layer
