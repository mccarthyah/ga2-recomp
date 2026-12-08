#pragma once

#include "text_layer.h"
#include <span>
#include <vector>

namespace sprite_preview {
// Draw into an existing sprite surface. Transparent pixels leave the surface
// untouched and shadow commands modify it; control is an explicit snapshot.
inline void render_into(const Machine& m, std::span<const std::uint8_t> rom,
                        std::span<std::uint16_t> frame, const std::array<std::uint8_t, 8>& control) {
    constexpr int width = text_layer::width, height = text_layer::height;
    if (frame.size() != width * height) throw std::runtime_error("invalid sprite surface size");
    auto word = [&](unsigned offset) { return unsigned(m.sprite_ram[offset & 0x1ffff]) |
        (unsigned(m.sprite_ram[(offset + 1) & 0x1ffff]) << 8); };
    auto signed12 = [](unsigned v) { return int(v & 0x7ff) - int(v & 0x800); };
    struct Rect {
        int l, r, t, b;
        bool contains(int x, int y) const { return x >= l && x <= r && y >= t && y <= b; }
    };
    const Rect screen{0, (control[6] & 1) ? width - 1 : 319, 0, height - 1};
    Rect in = screen, out{0, -1, 0, -1};
    int xoff = 0, yoff = 0;
    unsigned entry = 0;
    for (unsigned count = 0; count < 8192; ++count) {
        const unsigned base = (entry++ & 8191) * 16;
        unsigned d[8];
        for (unsigned i = 0; i < 8; ++i) d[i] = word(base + 2 * i);
        const auto flags = d[0];
        switch (flags >> 14) {
        case 3: return;
        case 2:
            if (flags & 0x2000) { xoff = signed12(d[2]); yoff = signed12(d[1]); }
            entry = flags & 8191;
            continue;
        case 1:
            if (flags & 0x1000) in = {signed12(d[2]), signed12(d[3]), signed12(d[0]), signed12(d[1])};
            if (flags & 0x2000) out = {signed12(d[6]), signed12(d[7]), signed12(d[4]), signed12(d[5])};
            continue;
        }
        const bool indirect = flags & 0x2000, local = flags & 0x1000, ram = flags & 0x400, bpp8 = flags & 0x200;
        const bool shadow = (flags & 0x0800) && (control[5] & 1);
        // Indirect palette transparency depends on the sprite control mode;
        // in 8bpp mode the low nibble comes from the pixel, not the table.
        constexpr unsigned transparency_masks[4][4] = {
            {0x7fff, 0x3fff, 0x1fff, 0x0fff}, {0x3fff, 0x1fff, 0x0fff, 0x07ff},
            {0x3fff, 0x1fff, 0x0fff, 0x07ff}, {0x1fff, 0x0fff, 0x07ff, 0x03ff}
        };
        unsigned transmask = transparency_masks[control[4] & 3][control[5] & 3];
        if (bpp8) transmask &= 0xfff0;
        if (indirect && local) entry += 2;
        const unsigned stride = (d[1] >> (bpp8 ? 0 : 1)) & 63, sh = d[1] >> 8;
        const int dw = d[3] & 1023, dh = d[2] & 1023;
        if (!stride || !sh || !dw || !dh) continue;
        auto adjust = [](unsigned mode, int size) { return mode == 2 ? 0 : mode == 1 ? size - 1 : (size - 1) / 2; };
        const int x0 = signed12(d[5]) + ((flags & 16) ? xoff : 0) - adjust(flags & 3, dw);
        const int y0 = signed12(d[4]) + ((flags & 32) ? yoff : 0) - adjust((flags >> 2) & 3, dh);
        const unsigned addr = d[6] | ((d[2] & 0xf000) << 4);
        const unsigned bank = ((d[3] >> 11) & 1) | ((d[3] >> 13) & 2);
        const unsigned per_word = bpp8 ? 4 : 8, pen_mask = bpp8 ? 255 : 15;
        const unsigned xs = ((stride * per_word) << 16) / dw, ys = (sh << 16) / dh;
        const unsigned palette = local ? base + 16 : (d[7] & 8191) * 16;
        for (int dy = 0; dy < dh; ++dy) {
            const int y = y0 + ((flags & 128) ? dh - 1 - dy : dy);
            if (y < screen.t || y > screen.b || y < in.t || y > in.b) continue;
            const unsigned row = addr + ((dy * ys) >> 16) * stride;
            int dx = 0;
            for (unsigned sx = 0; sx < stride * per_word && dx < dw; ++sx) {
                const unsigned a = row + sx / per_word;
                // Both canonical ROM loads and sprite RAM pixel words display MSB first.
                const unsigned byte = (sx % per_word) >> (bpp8 ? 0 : 1);
                const unsigned p = (bank << 22) + ((a & 0xfffff) * 4) + byte;
                const unsigned data = ram ? m.sprite_ram[(a * 4 + byte) & 0x1ffff] : p < rom.size() ? rom[p] : 0;
                const unsigned pen = (data >> (!bpp8 && !(sx & 1) ? 4 : 0)) & pen_mask;
                const bool end = !(flags & 256) && pen == pen_mask;
                auto color = d[7] & (bpp8 ? 0xff00 : 0xfff0);
                if (indirect) color = word(palette + 2 * (bpp8 ? pen >> 4 : pen)) & (bpp8 ? 0xfff0 : 0xffff);
                if (indirect && bpp8) color |= pen & 15;
                if (indirect && (control[5] & 1)) color |= 0x8000;
                if (!indirect) color |= pen;
                if ((m.mixer_regs[0x4c] & 12) && !indirect) color |= 0x8000;
                const bool word_edge = sx % per_word == 0 || sx % per_word == per_word - 1;
                const bool pixel_allowed = word_edge && !(flags & 256) ? pen != pen_mask : pen != 0;
                const bool opaque = indirect ? (color & transmask) != transmask : pen != 0;
                for (; dx < dw && ((dx * xs) >> 16) == sx; ++dx) {
                    const int x = x0 + ((flags & 64) ? dw - 1 - dx : dx);
                    if (pixel_allowed && opaque && screen.contains(x,y) && in.contains(x,y) && !out.contains(x,y)) {
                        auto& target = frame[y * width + x];
                        if (shadow) target &= 0x7fff;
                        else target = color;
                    }
                }
                if (end && sx % per_word == per_word - 1) break;
            }
        }
    }
}

// Live-list diagnostic: starts with a transparent surface and does not model
// sprite buffer swaps. Used by the current compositor.
inline std::vector<std::uint16_t> render(const Machine& m, std::span<const std::uint8_t> rom) {
    std::vector<std::uint16_t> frame(text_layer::width * text_layer::height, 0xffff);
    render_into(m, rom, frame, m.sprite_control);
    return frame;
}
} // namespace sprite_preview
