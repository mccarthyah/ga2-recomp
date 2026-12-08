#pragma once

#include "sprite_preview.h"
#include <algorithm>
#include <span>

// Partial compositor: backdrop, text, four tile planes, bitmap and live sprites.
namespace tile_preview {
inline unsigned word(const Machine& m, unsigned offset) {
    return unsigned(m.video_ram[offset]) | (unsigned(m.video_ram[offset + 1]) << 8);
}

inline unsigned visible_width(const Machine& m) {
    return word(m, 0x1ff00) & 0x8000 ? 416u : 320u;
}

inline unsigned mix(const Machine& m, unsigned reg, unsigned pixel) {
    const auto mixer = unsigned(m.mixer_regs[reg]) | (unsigned(m.mixer_regs[reg + 1]) << 8);
    return (((mixer & 0xf0) << 6) + ((pixel >> ((mixer >> 8) & 3)) & 0xfff0)
            + (pixel & 15)) & 0x3fff;
}

// The four tile planes select a union of clipping windows; the bitmap uses
// window 4. Windows 2 and 3 can take their horizontal bounds from the per-line
// table while vertical bounds still come from the window registers. Coordinates
// here are screen coordinates, before any layer-specific flip or scroll.
inline bool tile_visible(const Machine& m, unsigned layer, unsigned x, unsigned y, unsigned screen_width = 0) {
    if (!screen_width) screen_width = visible_width(m);
    const unsigned modes = word(m, 0x1ff02);
    if (!(modes & (1u << (11 + layer)))) return true;
    const unsigned control = word(m, 0x1ff00), row = word(m, 0x1ff04);
    if (control & 0x200) {
        x = screen_width - 1 - x;
        y = text_layer::height - 1 - y;
    }
    const unsigned mask = layer == 4 ? 16 : (word(m, 0x1ff06) >> (4 * layer)) & 15;
    bool inside = false;
    for (unsigned window = 0; window < 5 && !inside; ++window) {
        if (!(mask & (1u << window))) continue;
        const unsigned base = 0x1ff60 + 8 * window;
        if (y < (word(m, base + 2) & 255) || y > (word(m, base + 6) & 255)) continue;
        unsigned left = word(m, base), right = word(m, base + 4);
        if (window >= 2 && window <= 3 && (row & (1u << (window + 2)))) {
            const unsigned table = (row >> 10) * 0x800 + (window - 2) * 0x200 + y * 2;
            left = word(m, table);
            right = word(m, table + 0x400);
            if (left == 0xffff || right == 0xffff) continue;
        }
        left &= 0x1ff;
        right &= 0x1ff;
        inside = x >= left && x <= right;
    }
    return (modes & (1u << (6 + layer))) ? !inside : inside;
}

inline unsigned tile_pixel(const Machine& m, std::span<const std::uint8_t> tiles,
                           unsigned layer, unsigned x, unsigned y, unsigned screen_width = 0) {
    if (!screen_width) screen_width = visible_width(m);
    const auto control = word(m, 0x1ff00);
    const bool global_flip = control & 0x200;
    const bool local_flip = control & (1u << layer);
    if (global_flip != local_flip) x = screen_width - 1 - x;
    if (global_flip != (local_flip && !(control & 0x100))) y = text_layer::height - 1 - y;
    if (layer < 2) {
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
    } else {
        const auto row = word(m, 0x1ff04);
        const auto row_base = (row >> 10) * 0x800;
        const auto yscroll = word(m, 0x1ff16 + 8 * layer) & 511;
        x += (word(m, 0x1ff12 + 8 * layer) & 1023) - (word(m, 0x1ff30 + 4 * layer) & 511);
        if (!(row & (1u << (layer + 2)))) {
            if (row & (1u << (layer - 2))) x += word(m, row_base + (layer - 2) * 512 + y * 2) & 1023;
            if (row & (1u << layer)) y = word(m, row_base + layer * 512 + y * 2);
        }
        x &= 1023;
        y = (y + yscroll) & 511;
    }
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

// Bitmap pixels are little-endian packed nibbles or bytes in the lower 128 KiB
// of video RAM. The reference wraps at 512x512 in 4bpp, 512x256 in 8bpp.
inline unsigned bitmap_pixel(const Machine& m, unsigned x, unsigned y) {
    const bool bpp8 = word(m, 0x1ff00) & 0x800;
    x = (x + word(m, 0x1ff88)) & 511;
    y = (y + word(m, 0x1ff8a)) & (bpp8 ? 255 : 511);
    const unsigned pen = bpp8 ? m.video_ram[y * 512 + x]
                              : (word(m, y * 256 + (x / 4) * 2) >> (4 * (x & 3))) & 15;
    if (!pen) return 0x4000;
    const unsigned base = (word(m, 0x1ff8c) << 4) & (bpp8 ? 0x1ff00 : 0x1fff0);
    return mix(m, 0x2a, base | pen);
}

struct Sample { unsigned index, rank, layer; };
struct PixelLayers {
    Sample front, back;
    unsigned sprite_priority;
    // A shadow sprite affects layers below its priority without being a
    // visible palette pixel itself. Bit-15 shadowing can also accompany a
    // visible sprite. This is separate from the palette index returned by pixel().
    unsigned sprite_rank = 0;
    bool sprite_shadow = false;
};

inline PixelLayers pixel_layers(const Machine& m, std::span<const std::uint8_t> tiles, unsigned x, unsigned y,
                                unsigned sprite = 0xffff, unsigned screen_width = 0) {
    if (!screen_width) screen_width = visible_width(m);
    const auto backdrop = word(m, 0x1ff5e);
    const auto line = (word(m, 0x1ff00) & 0x200) ? text_layer::height - 1 - y : y;
    auto color = mix(m, 0x2c, (backdrop & 0x1e00) + ((backdrop & 0x8000) ? ((backdrop + line) & 511) : 0));
    PixelLayers layers{{color, 8, 7}, {color, 0, 7}, 0};
    const auto insert = [&](Sample sample) {
        if (sample.rank > layers.front.rank) {
            layers.back = layers.front;
            layers.front = sample;
        } else if (sample.rank > layers.back.rank) {
            layers.back = sample;
        }
    };
    const auto disables = word(m, 0x1ff02), layer_disables = word(m, 0x1ff8e);
    const auto control = word(m, 0x1ff00);
    for (unsigned layer = 0; layer < 6; ++layer) {
        const auto disable_bit = layer == 0 ? 4 : layer == 5 ? 5 : layer - 1;
        // The reference also suppresses NBG2/3 for these control bits.
        if ((disables & (1u << disable_bit)) || (layer_disables & (1u << layer)) ||
            (layer >= 3 && layer <= 4 && (control & (1u << (layer + 9))))) continue;
        const auto priority = m.mixer_regs[0x20 + 2 * layer] & 15;
        const auto rank = priority * 8 + 6 - layer;
        if (!priority || rank <= layers.back.rank) continue;
        if (layer && !tile_visible(m, layer - 1, x, y, screen_width)) continue;
        const auto index = layer == 0 ? text_layer::palette_index(m, x, y, screen_width)
                         : layer == 5 ? bitmap_pixel(m, x, y)
                                      : tile_pixel(m, tiles, layer - 1, x, y, screen_width);
        if (index < 0x4000) insert({index, rank, layer});
    }
    if (sprite != 0xffff) {
        const unsigned mode = m.mixer_regs[0x4c] & 15;
        const unsigned shift = (mode < 4 ? 15u : mode < 12 ? 14u : 13u) - (mode & 3);
        const unsigned group = (sprite >> shift) & ((2u << (mode & 3)) - 1);
        const unsigned reg = group * 2;
        layers.sprite_priority = m.mixer_regs[reg] & 15;
        const auto rank = layers.sprite_priority * 8u + 7;
        const unsigned pen_mask = ((1u << shift) - 1) & 0x3fff;
        const unsigned pen = sprite & pen_mask;
        const bool visible = (sprite & 0x7fff) != 0x7fff;
        const bool shadow_pen = visible && (pen & 0x7ffe) == (0x7ffe & pen_mask);
        layers.sprite_rank = rank;
        layers.sprite_shadow = shadow_pen || ((mode & 4) && !(sprite & 0x8000));
        if (visible && !shadow_pen && rank > layers.back.rank) {
            const unsigned base = (m.mixer_regs[(mode & 3) == 3 ? 0x4c : reg] & 0xf0) << 6;
            color = (base + ((pen >> (m.mixer_regs[reg + 1] & 3)) & 0xfff0) + (pen & 15)) & 0x3fff;
            insert({color, rank, 6});
        }
    }
    return layers;
}

inline unsigned pixel(const Machine& m, std::span<const std::uint8_t> tiles,
                      unsigned x, unsigned y, unsigned sprite = 0xffff) {
    return pixel_layers(m, tiles, x, y, sprite).front.index;
}

// Select one of two signed RGB offset banks, or no offsets. Grayscale modes
// are approximated like the pinned reference, which also leaves them unfinished.
inline unsigned color_offset_bank(const Machine& m, unsigned layer) {
    const unsigned control = m.mixer_regs[0x3e] | (unsigned(m.mixer_regs[0x3f]) << 8);
    const unsigned bit = layer == 7 ? 8 : layer;
    const bool enabled = (control >> bit) & 1;
    const bool flag = layer == 7 ? (control & 0x4000) : layer == 6 ? (m.mixer_regs[0x4d] & 0x80)
                                                                  : (m.mixer_regs[0x31 + 2 * layer] & 0x40);
    const unsigned mode = ((control >> 14) & 2) | unsigned(enabled);
    if (mode == 1) return 2;
    if (mode == 2) return flag ? 0 : 2;
    return flag ? 0 : 1;
}

inline int color_component(const Machine& m, const Sample& sample, unsigned channel) {
    const unsigned color = m.palette_ram[sample.index];
    const unsigned bank = color_offset_bank(m, sample.layer);
    int offset = 0;
    if (bank < 2) {
        const unsigned value = m.mixer_regs[0x40 + 6 * bank + 2 * channel] & 63;
        offset = int(value ^ 32) - 32;
    }
    return int((color >> (5 * channel)) & 31) + offset;
}

// System 32 blending uses the next visible layer, not just any layer in the mask.
inline unsigned pixel_color(const Machine& m, const PixelLayers& layers) {
    bool blend = false;
    bool scans_back = false;
    if ((m.mixer_regs[0x4f] & 8) && layers.front.layer < 6) {
        const unsigned reg = 0x30 + 2 * layers.front.layer;
        const unsigned config = m.mixer_regs[reg] | (unsigned(m.mixer_regs[reg + 1]) << 8);
        // The reference scans for a second pixel whenever any blend target is
        // enabled, even when that particular second layer is not blended.
        scans_back = (config & 0x3fc0) != 0;
        blend = config & (1u << (6 + layers.back.layer));
        if (blend && layers.back.layer == 6) {
            const unsigned mode = (config >> 4) & 3, value = config & 15, priority = layers.sprite_priority;
            if ((mode == 0 && priority != value) || (mode == 1 && priority > value)
                || (mode == 2 && priority < value)) blend = false;
        }
    }
    // Offsets apply separately to both layers before blending; shadowing and
    // clamping follow blending. Intermediate channels can be negative or >31.
    const bool shadow = layers.sprite_shadow && (layers.sprite_rank >= layers.front.rank ||
                                                   (scans_back && layers.sprite_rank >= layers.back.rank));
    const int weight = (m.mixer_regs[0x4f] & 7) + 1;
    unsigned result = 0;
    for (unsigned channel = 0; channel < 3; ++channel) {
        int value = color_component(m, layers.front, channel);
        if (blend) value = (value * (8 - weight) + color_component(m, layers.back, channel) * weight) >> 3;
        if (shadow) value >>= 1;
        result |= unsigned(std::clamp(value, 0, 31)) << (5 * channel);
    }
    return result;
}

// The sprite controller flips the scanout, not the sprite drawing commands.
// Until sprite control latching is modeled, this uses the live control register.
inline unsigned sprite_scanout(const Machine& m, std::span<const std::uint16_t> frame,
                               unsigned x, unsigned y, unsigned width) {
    if (frame.empty()) return 0xffff;
    if (m.sprite_control[2] & 1) x = width - 1 - x;
    if (m.sprite_control[2] & 2) y = text_layer::height - 1 - y;
    return frame[y * text_layer::width + x];
}

// Both native PPM and browser RGBA output use this composition path, so
// display blanking, sprite scanout, clipping and mixing cannot drift apart.
template<class RowConsumer>
inline void render_rows(const Machine& m, std::span<const std::uint8_t> tiles,
                        std::span<const std::uint8_t> sprites, unsigned width, RowConsumer consume) {
    if (width > text_layer::width || !width) throw std::runtime_error("invalid video width");
    std::array<std::uint16_t, text_layer::width> row{};
    // I/O CNT bit 1 blanks the complete display, including backdrop and sprites.
    if (!(m.io_latches[14] & 2)) {
        for (unsigned y = 0; y < text_layer::height; ++y) consume(y, std::span<const std::uint16_t>(row.data(), width));
        return;
    }
    const auto sprite_frame = sprites.empty() ? std::vector<std::uint16_t>{} : sprite_preview::render(m, sprites);
    for (unsigned y = 0; y < text_layer::height; ++y) {
        for (unsigned x = 0; x < width; ++x)
            row[x] = static_cast<std::uint16_t>(pixel_color(m, pixel_layers(m, tiles, x, y,
                                                        sprite_scanout(m, sprite_frame, x, y, width), width)));
        consume(y, std::span<const std::uint16_t>(row.data(), width));
    }
}

inline unsigned component8(unsigned color, unsigned channel) {
    const auto value = (color >> (5 * channel)) & 31;
    return (value << 3) | (value >> 2);
}

inline void write_ppm(const Machine& m, std::span<const std::uint8_t> tiles, std::ostream& out,
                      std::span<const std::uint8_t> sprites = {}, unsigned width = text_layer::width) {
    if (width > text_layer::width || !width) throw std::runtime_error("invalid video width");
    out << "P6\n" << width << ' ' << text_layer::height << "\n255\n";
    std::array<char, text_layer::width * 3> row{};
    render_rows(m, tiles, sprites, width, [&](unsigned, std::span<const std::uint16_t> colors) {
        for (unsigned x = 0; x < width; ++x)
            for (unsigned channel = 0; channel < 3; ++channel)
                row[3 * x + channel] = static_cast<char>(component8(colors[x], channel));
        out.write(row.data(), width * 3);
    });
}

inline void write_rgba(const Machine& m, std::span<const std::uint8_t> tiles,
                       std::span<const std::uint8_t> sprites, unsigned width, std::span<std::uint8_t> out) {
    if (width > text_layer::width || !width || out.size() != width * text_layer::height * 4)
        throw std::runtime_error("invalid RGBA video buffer size");
    render_rows(m, tiles, sprites, width, [&](unsigned y, std::span<const std::uint16_t> colors) {
        for (unsigned x = 0; x < width; ++x) {
            const auto i = (y * width + x) * 4;
            for (unsigned channel = 0; channel < 3; ++channel) out[i + channel] = component8(colors[x], channel);
            out[i + 3] = 255;
        }
    });
}
} // namespace tile_preview
