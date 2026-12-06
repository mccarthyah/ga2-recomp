#include "machine.h"
#include "tile_preview.h"
#include <sstream>
#include <cassert>
#include <vector>

int main() {
    const std::vector<std::uint8_t> rom(0x200000);
    Machine machine(rom);
    {
        Machine logic(rom);
        logic.write32(0x200500, 0x12345678);
        logic.psw = 0x107;
        logic.and_word_at(0x200500, 0x00ff00ff);
        assert(logic.read32(0x200500) == 0x00340078);
        assert(logic.psw == 0x100);
        logic.r[1] = 0x80000000;
        logic.r[10] = 0x200500;
        logic.or_word_postincrement(1, 10);
        assert(logic.read32(0x200500) == 0x80340078);
        assert(logic.r[10] == 0x200504);
        assert(logic.psw == 0x102);
    }

    machine.r[20] = 0x20ff00;
    machine.pc = 0x60405;
    machine.write32(0x20ff02, 0x604fe);
    assert(machine.handler_writes.empty());
    machine.trace_handler_writes = true;
    machine.write32(0x20ff02, 0x604fe);
    machine.pc = 0x60455;
    machine.write32(0x20ff06, 0x6053f);
    assert(machine.handler_writes.size() == 1);
    assert(machine.handler_writes.at(0x20ff02).pc == 0x60405);
    assert(machine.handler_writes.at(0x20ff02).value == 0x604fe);
    machine.write32(0x20ff02, 0x6053f);
    assert(machine.handler_writes.at(0x20ff02).pc == 0x60455);
    assert(machine.read32(0x20ff02) == 0x6053f);
    machine.trace_handler_writes = false;
    machine.handler_writes.clear();
    machine.r[20] = machine.pc = 0;

    machine.r[20] = 0x200500;
    machine.r[31] = 0x200600;
    machine.r[0] = 8;
    machine.write8(0x20056c, 12);
    machine.practice_lock_health = true;
    for (auto caller : {0x105333u, 0x1087d1u, 0x10b8afu, 0x10e6f3u}) {
        machine.write32(machine.r[31], caller);
        machine.apply_practice_player_damage();
        assert(machine.read8(0x20056c) == 12);
    }
    machine.write32(machine.r[31], 0x728e6);
    machine.apply_practice_player_damage();
    assert(machine.read8(0x20056c) == 8);
    machine.practice_lock_health = false;
    machine.write32(machine.r[31], 0x105333);
    machine.r[0] = 4;
    machine.apply_practice_player_damage();
    assert(machine.read8(0x20056c) == 4);
    machine.r.fill(0);

    machine.write8(0xa00101, 0x42); // disconnected high byte lane
    assert(machine.read8(0xa00101) == 0xff);
    bool intercepted = false;
    try { machine.read8(0xa00100); }
    catch (const ProtectionUnavailable&) { intercepted = true; }
    assert(intercepted);
    machine.v25_started = true;
    machine.write16(0xa00100, 0xaa42);
    assert(machine.v25_shared[0x80] == 0x42);
    assert(machine.read16(0xa00100) == 0xff42);

    // SET1 reports the old bit, even though it writes the new value.
    machine.psw = 6;
    machine.set_bit_at(0x200000, 31);
    assert(machine.read32(0x200000) == 0x80000000u && machine.psw == 7);
    machine.set_bit_at(0x200000, 31);
    assert(machine.psw == 14);
    machine.test_word(machine.read32(0x200000));
    assert(machine.psw == 2);
    machine.test_word(0);
    assert(machine.psw == 1);

    machine.set_bit_at(0x200000, 31, false);
    assert(machine.read32(0x200000) == 0 && machine.psw == 8);

    // Entry banks the stack, clears IE and pushes a frame RETIS can restore.
    Machine irq(rom);
    irq.pr[0] = 0x210000;
    irq.pr[5] = 0x200123;
    irq.r[31] = 0x20fefc;
    irq.pc = 0x13350b;
    irq.psw = 3;
    assert(!irq.enter_maskable_interrupt(0x40));
    irq.write32(0x200100, 0x1005a8);
    irq.psw |= 0x40000;
    assert(irq.enter_maskable_interrupt(0x40));
    assert(irq.pc == 0x1005a8 && irq.r[31] == 0x20fff8 && irq.psw == 0x90000003);
    assert(irq.read32(0x20fff8) == 0x13350b && irq.read32(0x20fffc) == 0x40003);
    irq.return_from_exception(0);
    assert(irq.pc == 0x13350b && irq.r[31] == 0x20fefc && irq.psw == 0x40003);

    irq.push_multiple(5);
    irq.r[0] = 123;
    irq.r[2] = 456;
    irq.pop_multiple(5);
    assert(irq.r[0] == 0 && irq.r[2] == 0 && irq.r[31] == 0x20fefc);

    irq.irq_control[6] = 1; // mask vblank start, not the timer
    irq.next_vblank = 1;
    irq.irq_deadline[1] = 8;
    irq.irq_control[4] = 4;
    irq.write32(0x200110, 0x100750);
    irq.executed = 1;
    assert(irq.poll_board_interrupt() && irq.pc == 0x100750);
    assert(irq.irq_control[7] == 0x11);
    irq.write8(0xd00007, 0xef);
    assert(irq.irq_control[7] == 1);

    // Long practice routes cross the old 32-bit instruction budget.
    irq.executed = (1ull << 32) + 1;
    irq.budget = irq.executed + 2;
    irq.next_vblank = irq.next_frame = 8ull * irq.executed + 1;
    irq.irq_deadline[0] = 8ull * irq.executed;
    irq.irq_control[6] = 0xff;
    irq.irq_control[7] = 0;
    assert(!irq.poll_board_interrupt());
    assert(irq.irq_control[7] == 8 && irq.irq_deadline[0] == 0 && irq.budget > irq.executed);

    machine.r[0] = 0x12340001;
    machine.psw = 4;
    machine.rotate_half(0, -1);
    assert(machine.r[0] == 0x12348000 && machine.psw == 10);
    machine.r[0] = 0;
    machine.r[1] = 1;
    machine.divide_unsigned_extended(0, 10);
    assert(machine.r[0] == 429496729 && machine.r[1] == 6 && machine.psw == 8);

    machine.r[0] = 0x12340080;
    machine.psw = 8;
    machine.rotate_byte_through_carry(0, 1);
    assert(machine.r[0] == 0x12340001 && machine.psw == 8);
    machine.rotate_byte_through_carry(0, -1);
    assert(machine.r[0] == 0x12340080 && machine.psw == 10);

    machine.r[9] = static_cast<std::uint32_t>(-19);
    machine.psw = 12;
    machine.divide_word(9, 6);
    assert(machine.r[9] == 0xfffffffdu && machine.psw == 10);
    machine.r[9] = 0x80000000u;
    machine.divide_word(9, -1);
    assert(machine.r[9] == 0x80000000u && machine.psw == 14);

    machine.write16(0x200022, 1);
    machine.psw = 9;
    machine.write32(0x200040, 0x44332211);
    machine.psw = 8;
    machine.search_bytes(0x200040, 4, 0x33);
    assert(machine.r[27] == 2 && machine.r[28] == 0x200042 && machine.psw == 8);
    machine.search_bytes(0x200040, 4, 0xff);
    assert(machine.r[27] == 4 && machine.r[28] == 0x200044 && machine.psw == 9);
    machine.skip_matching_halves(0x200020, 3, 0);
    assert(machine.r[27] == 1 && machine.r[28] == 0x200022 && machine.psw == 8);
    machine.skip_matching_halves(0x200020, 1, 0);
    assert(machine.r[27] == 1 && machine.r[28] == 0x200022 && machine.psw == 9);

    Machine text(rom);
    text.write16(0x31ff5c, 0x10); // map page 1, graphics bank 0
    text.write16(0x301000, 0x0201); // color 1, tile 1
    text.write8(0x300020, 0xa0); // first source pixel pen A, second transparent
    text.palette_ram[0x1a] = 31;
    assert(text_layer::palette_index(text, 0, 0) == 0x1a);
    assert(text_layer::palette_index(text, 1, 0) == 0x4000);
    text.write16(0x31ff00, 0x200);
    assert(text_layer::palette_index(text, 319, 223, 320) == 0x1a);
    assert(text_layer::palette_index(text, 415, 223) == 0x1a);
    assert(text_layer::palette_index(text, 318, 223, 320) == 0x4000);
    text.write16(0x31ff00, 0);
    std::ostringstream ppm;
    assert(text_layer::write_ppm(text, ppm) == 1);
    const std::string header = "P6\n416 224\n255\n";
    assert(ppm.str().size() == header.size() + 416 * 224 * 3);
    assert(ppm.str().starts_with(header + std::string("\xff\0\0", 3)));

    std::vector<std::uint8_t> tiles(256);
    text.write16(0x31ff40, 2);
    text.write16(0x31ff50, 0x200);
    text.write16(0x300800, 1);
    tiles[128 + 2] = 0xb0; // hardware X offset 2 selects byte 2
    text.mixer_regs[0x22] = 2;
    assert(tile_preview::pixel(text, tiles, 2, 0) == 0xb);
    text.write16(0x31ff02, 1); // disable NBG0
    assert(tile_preview::pixel(text, tiles, 2, 0) == 0);
    text.mixer_regs[0x20] = 1;
    assert(tile_preview::pixel(text, tiles, 0, 0) == 0x1a);

    // Tile clipping uses unions of inclusive windows, with clip-in/out modes.
    Machine clip(rom);
    clip.write16(0x31ff60, 10); clip.write16(0x31ff62, 20);
    clip.write16(0x31ff64, 30); clip.write16(0x31ff66, 40);
    clip.write16(0x31ff68, 25); clip.write16(0x31ff6a, 25);
    clip.write16(0x31ff6c, 50); clip.write16(0x31ff6e, 45);
    clip.write16(0x31ff06, 0x3333); // windows 0 and 1 on each tile layer
    assert(tile_preview::tile_visible(clip, 0, 1, 1)); // disabled clipping
    for (unsigned layer = 0; layer < 4; ++layer) {
        clip.write16(0x31ff02, 1u << (11 + layer));
        assert(tile_preview::tile_visible(clip, layer, 10, 20));
        assert(tile_preview::tile_visible(clip, layer, 30, 40));
        assert(tile_preview::tile_visible(clip, layer, 50, 45));
        assert(!tile_preview::tile_visible(clip, layer, 9, 20));
        assert(!tile_preview::tile_visible(clip, layer, 51, 45));
        assert(!tile_preview::tile_visible(clip, layer, 20, 19));
        clip.write16(0x31ff02, (1u << (11 + layer)) | (1u << (6 + layer)));
        assert(!tile_preview::tile_visible(clip, layer, 25, 25));
        assert(tile_preview::tile_visible(clip, layer, 9, 20));
    }
    clip.write16(0x31ff02, 0x800); // NBG0 clip inside
    clip.write16(0x31ff06, 0);
    assert(!tile_preview::tile_visible(clip, 0, 10, 20));
    clip.write16(0x31ff02, 0x840);
    assert(tile_preview::tile_visible(clip, 0, 10, 20));
    clip.write16(0x31ff02, 0x800);
    clip.write16(0x31ff06, 1);
    clip.write16(0x31ff00, 0x200); // global flip, 320 pixels
    assert(tile_preview::tile_visible(clip, 0, 309, 203));
    assert(!tile_preview::tile_visible(clip, 0, 308, 204));
    clip.write16(0x31ff00, 0x8200); // same flip, 416 pixels
    assert(tile_preview::tile_visible(clip, 0, 405, 203));
    assert(!tile_preview::tile_visible(clip, 0, 404, 204));
    clip.write16(0x31ff00, 0);
    // Per-line windows 2/3 override only horizontal bounds, with FFFF blank.
    clip.write16(0x31ff70, 1); clip.write16(0x31ff72, 20);
    clip.write16(0x31ff74, 2); clip.write16(0x31ff76, 40);
    clip.write16(0x31ff78, 1); clip.write16(0x31ff7a, 20);
    clip.write16(0x31ff7c, 2); clip.write16(0x31ff7e, 40);
    clip.write16(0x31ff04, 0x4030); // table at 0x8000, both line windows
    clip.write16(0x308000 + 2 * 25, 100); clip.write16(0x308400 + 2 * 25, 110);
    clip.write16(0x308200 + 2 * 25, 200); clip.write16(0x308600 + 2 * 25, 210);
    clip.write16(0x31ff06, 0x000c);
    assert(tile_preview::tile_visible(clip, 0, 100, 25));
    assert(tile_preview::tile_visible(clip, 0, 110, 25));
    assert(tile_preview::tile_visible(clip, 0, 200, 25));
    assert(!tile_preview::tile_visible(clip, 0, 199, 25));
    assert(!tile_preview::tile_visible(clip, 0, 100, 19));
    clip.write16(0x308000 + 2 * 25, 0xffff);
    assert(!tile_preview::tile_visible(clip, 0, 100, 25));
    assert(tile_preview::tile_visible(clip, 0, 200, 25));
    clip.write16(0x308600 + 2 * 25, 0xffff);
    assert(!tile_preview::tile_visible(clip, 0, 200, 25));
    clip.write16(0x308600 + 2 * 25, 199); // reversed range
    assert(!tile_preview::tile_visible(clip, 0, 200, 25));
    clip.write16(0x308600 + 2 * 25, 210);
    clip.write16(0x31ff00, 0x200);
    assert(tile_preview::tile_visible(clip, 0, 119, 198));
    assert(!tile_preview::tile_visible(clip, 0, 120, 198));
    Machine clipped_layer(rom);
    clipped_layer.write16(0x31ff40, 2);
    clipped_layer.write16(0x31ff50, 0x200);
    clipped_layer.write16(0x300800, 1);
    clipped_layer.mixer_regs[0x22] = 2;
    clipped_layer.write16(0x31ff02, 0x800);
    clipped_layer.write16(0x31ff06, 1);
    clipped_layer.write16(0x31ff64, 1);
    assert(tile_preview::pixel_layers(clipped_layer, tiles, 2, 0).front.layer == 7);
    clipped_layer.write16(0x31ff64, 2);
    assert(tile_preview::pixel_layers(clipped_layer, tiles, 2, 0).front.layer == 1);

    // Bitmap nibble/byte packing, wrap, transparency, priority and window 4.
    Machine bitmap(rom);
    bitmap.write16(0x300000, 0x4321);
    bitmap.write16(0x31ff8c, 0x123);
    bitmap.mixer_regs[0x2a] = 2;
    assert(tile_preview::bitmap_pixel(bitmap, 0, 0) == 0x1231);
    assert(tile_preview::bitmap_pixel(bitmap, 1, 0) == 0x1232);
    assert(tile_preview::bitmap_pixel(bitmap, 2, 0) == 0x1233);
    assert(tile_preview::bitmap_pixel(bitmap, 3, 0) == 0x1234);
    assert(tile_preview::bitmap_pixel(bitmap, 4, 0) == 0x4000);
    assert(tile_preview::pixel_layers(bitmap, {}, 0, 0).front.layer == 5);
    bitmap.write16(0x31ff02, 0x20);
    assert(tile_preview::pixel_layers(bitmap, {}, 0, 0).front.layer == 7);
    bitmap.write16(0x31ff02, 0x8000);
    bitmap.write16(0x31ff80, 1); bitmap.write16(0x31ff82, 0);
    bitmap.write16(0x31ff84, 2); bitmap.write16(0x31ff86, 0);
    assert(tile_preview::pixel_layers(bitmap, {}, 0, 0).front.layer == 7);
    assert(tile_preview::pixel_layers(bitmap, {}, 1, 0).front.layer == 5);
    bitmap.write16(0x31ff02, 0x8400);
    assert(tile_preview::pixel_layers(bitmap, {}, 0, 0).front.layer == 5);
    assert(tile_preview::pixel_layers(bitmap, {}, 1, 0).front.layer == 7);
    bitmap.write16(0x31ff02, 0);
    bitmap.write16(0x31ff00, 0x800); // 8bpp, 256 source rows
    bitmap.write16(0x300000, 0xa321);
    assert(tile_preview::bitmap_pixel(bitmap, 0, 0) == 0x1221);
    assert(tile_preview::bitmap_pixel(bitmap, 1, 0) == 0x12a3);
    bitmap.write16(0x31ff88, 0x1ff);
    bitmap.write16(0x31ff8a, 0xff);
    assert(tile_preview::bitmap_pixel(bitmap, 1, 1) == 0x1221);
    bitmap.write16(0x31ff00, 0xa00); // bitmap scanout itself is not flipped
    assert(tile_preview::bitmap_pixel(bitmap, 1, 1) == 0x1221);
    bitmap.palette_ram[1] = 0x001f;
    bitmap.palette_ram[2] = 0x03e0;
    bitmap.mixer_regs[0x3b] = 0x20; // bitmap blends with backdrop
    bitmap.mixer_regs[0x4f] = 0x0b;
    const tile_preview::PixelLayers bitmap_blend{{1, 41, 5}, {2, 8, 7}, 0};
    assert(tile_preview::pixel_color(bitmap, bitmap_blend) == (15 | (15 << 5)));

    // Control bits independently suppress NBG2 and NBG3.
    Machine bitmap_mode(rom);
    bitmap_mode.write16(0x300800, 1);
    bitmap_mode.write16(0x31ff48, 2);
    bitmap_mode.write16(0x31ff4c, 2);
    bitmap_mode.mixer_regs[0x26] = 2;
    bitmap_mode.mixer_regs[0x28] = 3;
    assert(tile_preview::pixel_layers(bitmap_mode, tiles, 2, 0).front.layer == 4);
    bitmap_mode.write16(0x31ff00, 0x2000);
    assert(tile_preview::pixel_layers(bitmap_mode, tiles, 2, 0).front.layer == 3);
    bitmap_mode.write16(0x31ff00, 0x3000);
    assert(tile_preview::pixel_layers(bitmap_mode, tiles, 2, 0).front.layer == 7);
    bitmap_mode.write16(0x31ff00, 0x1000);
    assert(tile_preview::pixel_layers(bitmap_mode, tiles, 2, 0).front.layer == 4);

    // Sprite flips affect scanout; 320-wide mode still has a 416-pixel stride.
    std::vector<std::uint16_t> scanout(416 * 224, 0xffff);
    scanout[0] = 0x111;
    scanout[319] = 0x222;
    scanout[223 * 416] = 0x333;
    scanout[223 * 416 + 319] = 0x444;
    scanout[415] = 0x555;
    assert(tile_preview::sprite_scanout(bitmap_mode, scanout, 0, 0, 320) == 0x111);
    bitmap_mode.sprite_control[2] = 1;
    assert(tile_preview::sprite_scanout(bitmap_mode, scanout, 0, 0, 320) == 0x222);
    assert(tile_preview::sprite_scanout(bitmap_mode, scanout, 0, 0, 416) == 0x555);
    bitmap_mode.sprite_control[2] = 2;
    assert(tile_preview::sprite_scanout(bitmap_mode, scanout, 0, 0, 320) == 0x333);
    bitmap_mode.sprite_control[2] = 3;
    assert(tile_preview::sprite_scanout(bitmap_mode, scanout, 0, 0, 320) == 0x444);
    assert(tile_preview::sprite_scanout(bitmap_mode, {}, 0, 0, 320) == 0xffff);

    // NBG3 is a green overlay in Scene 2; maximum blend weight reveals NBG0.
    const tile_preview::PixelLayers blend{{1, 82, 4}, {2, 37, 1}, 0};
    text.palette_ram[1] = 0x03e0;
    text.palette_ram[2] = 0x7c00;
    text.mixer_regs[0x38] = 0x80; // NBG3 blends with NBG0
    assert(tile_preview::pixel_color(text, blend) == 0x03e0);
    text.mixer_regs[0x4f] = 0x0b;
    assert(tile_preview::pixel_color(text, blend) == ((15 << 5) | (15 << 10)));
    text.mixer_regs[0x4f] = 0x0f;
    assert(tile_preview::pixel_color(text, blend) == 0x7c00);
    text.mixer_regs[0x38] = 0;
    assert(tile_preview::pixel_color(text, blend) == 0x03e0);
    text.mixer_regs[0x4f] = 0;

    // Signed RGB offsets are selected independently per layer. Mode 1 is the
    // reference's unfinished grayscale case, which applies no RGB offset.
    Machine offsets(rom);
    offsets.mixer_regs[0x40] = 0x38; // bank 0: -8, +5, +31
    offsets.mixer_regs[0x42] = 5;
    offsets.mixer_regs[0x44] = 31;
    offsets.mixer_regs[0x46] = 5;    // bank 1: +5, -1, -32
    offsets.mixer_regs[0x48] = 63;
    offsets.mixer_regs[0x4a] = 32;
    offsets.palette_ram[1] = 10 | (20 << 5) | (8 << 10);
    const tile_preview::PixelLayers offset_text{{1, 30, 0}, {0, 8, 7}, 0};
    assert(tile_preview::pixel_color(offsets, offset_text) == (15 | (19 << 5)));
    offsets.mixer_regs[0x31] = 0x40; // text chooses bank 0
    assert(tile_preview::pixel_color(offsets, offset_text) == (2 | (25 << 5) | (31 << 10)));
    offsets.mixer_regs[0x3e] = 1; // mode 1: no offset
    assert(tile_preview::pixel_color(offsets, offset_text) == offsets.palette_ram[1]);
    offsets.mixer_regs[0x3e] = 0;
    offsets.mixer_regs[0x3f] = 0x80; // mode 2: flag selects bank 0 or no offset
    assert(tile_preview::pixel_color(offsets, offset_text) == (2 | (25 << 5) | (31 << 10)));
    offsets.mixer_regs[0x31] = 0;
    assert(tile_preview::pixel_color(offsets, offset_text) == offsets.palette_ram[1]);
    offsets.mixer_regs[0x3e] = 1; // mode 3, flag clear selects bank 1
    assert(tile_preview::pixel_color(offsets, offset_text) == (15 | (19 << 5)));
    offsets.mixer_regs[0x3e] = 0;
    offsets.mixer_regs[0x3f] = 0;
    const tile_preview::PixelLayers offset_sprite{{1, 30, 6}, {0, 8, 7}, 0};
    assert(tile_preview::pixel_color(offsets, offset_sprite) == (15 | (19 << 5)));
    offsets.mixer_regs[0x4d] = 0x80; // sprite selects bank 0
    assert(tile_preview::pixel_color(offsets, offset_sprite) == (2 | (25 << 5) | (31 << 10)));
    const tile_preview::PixelLayers offset_backdrop{{1, 8, 7}, {0, 0, 7}, 0};
    assert(tile_preview::pixel_color(offsets, offset_backdrop) == (15 | (19 << 5)));
    offsets.mixer_regs[0x3f] = 0x40; // backdrop selects bank 0
    assert(tile_preview::pixel_color(offsets, offset_backdrop) == (2 | (25 << 5) | (31 << 10)));
    // Each ordinary layer uses its own enable bit and flag register.
    offsets.mixer_regs.fill(0);
    for (unsigned layer = 0; layer < 6; ++layer) {
        offsets.mixer_regs[0x31 + 2 * layer] = 0x40;
        assert(tile_preview::color_offset_bank(offsets, layer) == 0);
        offsets.mixer_regs[0x3e] = 1 << layer;
        assert(tile_preview::color_offset_bank(offsets, layer) == 2);
        offsets.mixer_regs[0x3e] = 0;
        offsets.mixer_regs[0x31 + 2 * layer] = 0;
    }
    offsets.mixer_regs[0x40] = 0x38;
    offsets.mixer_regs[0x42] = 5;
    offsets.mixer_regs[0x44] = 31;
    offsets.mixer_regs[0x46] = 5;
    offsets.mixer_regs[0x48] = 63;
    offsets.mixer_regs[0x4a] = 32;

    // Offsets are applied before blending, shadow and clamping. In particular,
    // 35 and -6 must blend to 14 rather than clamping to 31 and 0 first.
    offsets.mixer_regs[0x3f] = 0;
    offsets.mixer_regs[0x30] = 0x80; // text blends with NBG0
    offsets.mixer_regs[0x31] = 0;    // first layer uses bank 1
    offsets.mixer_regs[0x33] = 0x40; // second layer uses bank 0
    offsets.mixer_regs[0x4f] = 0x0b; // equal blend weights
    offsets.palette_ram[1] = 30;
    offsets.palette_ram[2] = 2;
    tile_preview::PixelLayers offset_blend{{1, 30, 0}, {2, 20, 1}, 0};
    assert(tile_preview::pixel_color(offsets, offset_blend) == (14 | (2 << 5)));
    offset_blend.sprite_rank = 40;
    offset_blend.sprite_shadow = true;
    assert(tile_preview::pixel_color(offsets, offset_blend) == (7 | (1 << 5)));

    // A one-word ROM sprite exercises canonical byte order, transparency and the mixer.
    text.write16(0x400000, 0x010a);
    text.write16(0x400002, 0x0102);
    text.write16(0x400004, 1);
    text.write16(0x400006, 8);
    text.write16(0x400008, 5);
    text.write16(0x40000a, 10);
    text.write16(0x40000e, 0x20);
    text.write16(0x400010, 0xc000);
    const std::array<std::uint8_t, 4> sprite_rom{0x12, 0, 0, 0};
    const auto sprite_frame = sprite_preview::render(text, sprite_rom);
    assert(sprite_frame[5 * 416 + 10] == 0x21 && sprite_frame[5 * 416 + 11] == 0x22);
    assert(sprite_frame[5 * 416 + 12] == 0xffff);
    text.mixer_regs[0] = 4;
    assert(tile_preview::pixel(text, tiles, 10, 5, sprite_frame[5 * 416 + 10]) == 0x21);
    text.palette_ram[0x21] = 0x001f;
    text.sprite_control[2] = 1;
    text.io_latches[14] = 2;
    std::ostringstream flipped_ppm;
    tile_preview::write_ppm(text, tiles, flipped_ppm, sprite_rom, 320);
    const auto flipped = flipped_ppm.str();
    const auto flipped_pixel = std::string("P6\n320 224\n255\n").size() + 3 * (5 * 320 + 309);
    assert(flipped.substr(flipped_pixel, 3) == std::string("\xff\0\0", 3));
    text.io_latches[14] = 0; // CNT display blank overrides every layer
    std::ostringstream blank_ppm;
    tile_preview::write_ppm(text, tiles, blank_ppm, sprite_rom, 320);
    const auto blank = blank_ppm.str();
    const std::string blank_header = "P6\n320 224\n255\n";
    assert(blank == blank_header + std::string(320 * 224 * 3, '\0'));
    text.io_latches[14] = 2;
    text.sprite_control[2] = 0;

    // Shadow drawing modifies the existing sprite buffer, rather than writing
    // the shadow command's palette index. Its bit also works over blank pixels.
    Machine shadow_cmd(rom);
    shadow_cmd.mixer_regs[0x4c] = 0x0e;
    shadow_cmd.sprite_control[5] = 1;
    for (unsigned i = 0; i < 2; ++i) {
        const unsigned base = 0x400000 + 16 * i;
        shadow_cmd.write16(base, i ? 0x090a : 0x010a);
        shadow_cmd.write16(base + 2, 0x0102);
        shadow_cmd.write16(base + 4, 1);
        shadow_cmd.write16(base + 6, 8);
        shadow_cmd.write16(base + 8, 5);
        shadow_cmd.write16(base + 10, 10);
        shadow_cmd.write16(base + 12, i);
        shadow_cmd.write16(base + 14, i ? 0x40 : 0x20);
    }
    shadow_cmd.write16(0x400020, 0xc000);
    std::array<std::uint8_t, 8> command_rom{0x10, 0, 0, 0, 0x12, 0, 0, 0};
    auto cmd_frame = sprite_preview::render(shadow_cmd, command_rom);
    assert(cmd_frame[5 * 416 + 10] == 0x0021 && cmd_frame[5 * 416 + 11] == 0x7fff);
    shadow_cmd.sprite_control[5] = 0;
    cmd_frame = sprite_preview::render(shadow_cmd, command_rom);
    assert(cmd_frame[5 * 416 + 10] == 0x8041 && cmd_frame[5 * 416 + 11] == 0x8042);

    // An existing surface can survive transparent pixels and receive shadows.
    // The supplied control snapshot, not later live writes, controls drawing.
    Machine surface_cmd(rom);
    surface_cmd.mixer_regs[0x4c] = 0x0e;
    surface_cmd.write16(0x400000, 0x090a);
    surface_cmd.write16(0x400002, 0x0102);
    surface_cmd.write16(0x400004, 1);
    surface_cmd.write16(0x400006, 8);
    surface_cmd.write16(0x400008, 5);
    surface_cmd.write16(0x40000a, 10);
    surface_cmd.write16(0x40000c, 1);
    surface_cmd.write16(0x40000e, 0x40);
    surface_cmd.write16(0x400010, 0xc000);
    std::vector<std::uint16_t> surface(416 * 224, 0x8123);
    auto snapshot = surface_cmd.sprite_control;
    snapshot[5] = 1;
    sprite_preview::render_into(surface_cmd, command_rom, surface, snapshot);
    assert(surface[5 * 416 + 10] == 0x0123 && surface[5 * 416 + 11] == 0x0123);
    assert(surface[5 * 416 + 12] == 0x8123 && surface[0] == 0x8123);
    surface_cmd.sprite_control[5] = 1;
    snapshot[5] = 0;
    sprite_preview::render_into(surface_cmd, command_rom, surface, snapshot);
    assert(surface[5 * 416 + 10] == 0x8041 && surface[5 * 416 + 11] == 0x8042);
    assert(surface[5 * 416 + 12] == 0x8123);
    bool rejected_surface = false;
    try { sprite_preview::render_into(surface_cmd, command_rom, std::span<std::uint16_t>(surface).first(1), snapshot); }
    catch (const std::runtime_error&) { rejected_surface = true; }
    assert(rejected_surface);

    // Indirect shadows honor the control-dependent palette transparency mask.
    // Unlike direct mode, a zero pixel at a non-opaque word edge can select
    // palette entry zero; an interior zero remains transparent.
    shadow_cmd.sprite_control[5] = 1;
    shadow_cmd.write16(0x400010, 0x280a);
    shadow_cmd.write16(0x400400, 0x0011);
    shadow_cmd.write16(0x400402, 0x3fff);
    shadow_cmd.write16(0x400404, 0x0002);
    command_rom[4] = 0x01;
    command_rom[5] = 0x20;
    cmd_frame = sprite_preview::render(shadow_cmd, command_rom);
    assert(cmd_frame[5 * 416 + 10] == 0x0021);
    assert(cmd_frame[5 * 416 + 11] == 0xffff);
    assert(cmd_frame[5 * 416 + 12] == 0x7fff);
    assert(cmd_frame[5 * 416 + 13] == 0xffff);
    // Normal indirect drawing preserves the mode's bit-15 flag.
    shadow_cmd.write16(0x400010, 0x200a);
    cmd_frame = sprite_preview::render(shadow_cmd, command_rom);
    assert(cmd_frame[5 * 416 + 10] == 0x8011 && cmd_frame[5 * 416 + 11] == 0xffff);
    assert(cmd_frame[5 * 416 + 12] == 0x8002);
    shadow_cmd.sprite_control[5] = 0;
    shadow_cmd.sprite_control[4] = 1;
    cmd_frame = sprite_preview::render(shadow_cmd, command_rom);
    assert(cmd_frame[5 * 416 + 10] == 0x0011 && cmd_frame[5 * 416 + 11] == 0xffff);

    // 8bpp indirect transparency ignores the low pixel nibble.
    shadow_cmd.sprite_control[5] = 1;
    shadow_cmd.sprite_control[4] = 0;
    shadow_cmd.write16(0x400010, 0x2a0a);
    shadow_cmd.write16(0x400012, 0x0101);
    shadow_cmd.write16(0x400016, 4);
    command_rom[4] = 0; command_rom[5] = 0x10; command_rom[6] = 0x21; command_rom[7] = 0;
    cmd_frame = sprite_preview::render(shadow_cmd, command_rom);
    assert(cmd_frame[5 * 416 + 10] == 0x0021 && cmd_frame[5 * 416 + 11] == 0xffff);
    // The table's low nibble is ignored, so entry 2 must be nontransparent.
    assert(cmd_frame[5 * 416 + 12] == 0x7fff && cmd_frame[5 * 416 + 13] == 0x7fff);

    // Exercise every control-mode transparency mask in both pixel formats.
    Machine indirect_mask(rom);
    indirect_mask.write16(0x400000, 0x210a);
    indirect_mask.write16(0x400002, 0x0102);
    indirect_mask.write16(0x400004, 1);
    indirect_mask.write16(0x400006, 8);
    indirect_mask.write16(0x400008, 5);
    indirect_mask.write16(0x40000a, 10);
    indirect_mask.write16(0x40000e, 0x40);
    indirect_mask.write16(0x400010, 0xc000);
    constexpr unsigned masks[4][4] = {
        {0x7fff, 0x3fff, 0x1fff, 0x0fff}, {0x3fff, 0x1fff, 0x0fff, 0x07ff},
        {0x3fff, 0x1fff, 0x0fff, 0x07ff}, {0x1fff, 0x0fff, 0x07ff, 0x03ff}
    };
    for (unsigned bpp8 = 0; bpp8 < 2; ++bpp8) {
        indirect_mask.write16(0x400000, bpp8 ? 0x230a : 0x210a);
        indirect_mask.write16(0x400002, bpp8 ? 0x0101 : 0x0102);
        indirect_mask.write16(0x400006, bpp8 ? 4 : 8);
        const std::array<std::uint8_t, 4> pixels{static_cast<std::uint8_t>(bpp8 ? 0x11 : 0x10), 0, 0, 0};
        for (unsigned a = 0; a < 4; ++a) for (unsigned b = 0; b < 4; ++b) {
            indirect_mask.sprite_control[4] = a;
            indirect_mask.sprite_control[5] = b;
            const unsigned mask = masks[a][b] & (bpp8 ? 0xfff0 : 0xffff);
            indirect_mask.write16(0x400402, mask);
            assert(sprite_preview::render(indirect_mask, pixels)[5 * 416 + 10] == 0xffff);
            indirect_mask.write16(0x400402, mask & ~0x10);
            const unsigned expected = (mask & ~0x10) | (bpp8 ? 1 : 0) | ((b & 1) ? 0x8000 : 0);
            assert(sprite_preview::render(indirect_mask, pixels)[5 * 416 + 10] == expected);
        }
    }

    // A sprite shadow pen selects the next visible layer, not a black palette
    // entry. Shadowing halves each RGB555 channel independently.
    Machine shadow(rom);
    shadow.mixer_regs[0x4c] = 0x0e; // group mode 14: 11-bit sprite pen
    shadow.mixer_regs[4] = 2;       // group 2 outranks the backdrop
    shadow.palette_ram[0] = 0x7fff;
    auto shadow_layers = tile_preview::pixel_layers(shadow, {}, 0, 0, 0x97fe);
    assert(shadow_layers.front.layer == 7 && shadow_layers.sprite_shadow);
    assert(tile_preview::pixel_color(shadow, shadow_layers) == 0x3def);
    shadow_layers = tile_preview::pixel_layers(shadow, {}, 0, 0, 0x97ff);
    assert(shadow_layers.front.layer == 7 && shadow_layers.sprite_shadow);
    assert(tile_preview::pixel_color(shadow, shadow_layers) == 0x3def);
    shadow.mixer_regs[14] = 2; // transparent sprite pixel with its shadow bit cleared
    shadow_layers = tile_preview::pixel_layers(shadow, {}, 0, 0, 0x7fff);
    assert(shadow_layers.front.layer == 7 && shadow_layers.sprite_shadow);
    assert(tile_preview::pixel_color(shadow, shadow_layers) == 0x3def);
    shadow.mixer_regs[4] = 0;       // marker is behind the backdrop
    shadow_layers = tile_preview::pixel_layers(shadow, {}, 0, 0, 0x97fe);
    assert(tile_preview::pixel_color(shadow, shadow_layers) == 0x7fff);
    shadow.mixer_regs[4] = 2;
    shadow.palette_ram[0x7fd] = 0x001f;
    shadow_layers = tile_preview::pixel_layers(shadow, {}, 0, 0, 0x97fd);
    assert(shadow_layers.front.layer == 6 && !shadow_layers.sprite_shadow);
    assert(tile_preview::pixel_color(shadow, shadow_layers) == 0x001f);
    shadow_layers = tile_preview::pixel_layers(shadow, {}, 0, 0, 0x17fd);
    assert(shadow_layers.front.layer == 6 && shadow_layers.sprite_shadow);
    assert(tile_preview::pixel_color(shadow, shadow_layers) == 0x000f);
    shadow.mixer_regs[0x4c] = 8; // mode 8 does not use bit 15 as a shadow flag
    shadow.mixer_regs[0] = 2;
    shadow.palette_ram[0x1234] = 0x001f;
    shadow_layers = tile_preview::pixel_layers(shadow, {}, 0, 0, 0x1234);
    assert(!shadow_layers.sprite_shadow && tile_preview::pixel_color(shadow, shadow_layers) == 0x001f);
    shadow_layers = tile_preview::pixel_layers(shadow, {}, 0, 0, 0xffff);
    assert(!shadow_layers.sprite_shadow && tile_preview::pixel_color(shadow, shadow_layers) == 0x7fff);

    // A shadow behind the top tile is only encountered if blending scans
    // below that tile, even when the chosen back layer is not blended.
    shadow.palette_ram[1] = 0x001f;
    const tile_preview::PixelLayers behind{{1, 30, 0}, {0, 8, 7}, 0, 23, true};
    shadow.mixer_regs[0x4f] = 0;
    assert(tile_preview::pixel_color(shadow, behind) == 0x001f);
    shadow.mixer_regs[0x4f] = 8;
    shadow.mixer_regs[0x30] = 0x80;
    assert(tile_preview::pixel_color(shadow, behind) == 0x000f);
    shadow.mixer_regs[0x30] = 0;
    assert(tile_preview::pixel_color(shadow, behind) == 0x001f);

    // The two apertures alias the same RGB555 word. Test both directions
    // through byte writes, including bit 15 and all three channel LSBs.
    machine.write16(0x600000, 0x8421);
    assert(machine.read16(0x648000) == 0xf000);
    machine.write16(0x608000, 0x7fff);
    assert(machine.read16(0x620000) == 0x7fff);
    machine.write8(0x61004e, 0x80);
    machine.write16(0x600004, 0x1234);
    assert(machine.read16(0x604004) == 0x1234);

    machine.r[4] = 0x80000000;
    machine.psw = 8;
    machine.rotate_word(4, 1, true);
    assert(machine.r[4] == 1 && (machine.psw & 15) == 8);
    machine.rotate_word(4, -1, false);
    assert(machine.r[4] == 0x80000000 && (machine.psw & 15) == 10);
    machine.r[4] = 0xffffffff;
    machine.multiply_unsigned_word(4, 2);
    assert(machine.r[4] == 0xfffffffe && (machine.psw & 15) == 14);
    machine.r[4] = 0x12345678;
    machine.r[5] = 0x200020;
    machine.store_reversed_word(4, 5);
    assert(machine.read32(0x200020) == 0x78563412 && machine.r[5] == 0x200024);

    machine.write8(0xc00066, 0x93);
    assert(machine.read8(0xc00060) == 0xff && machine.read8(0xc00062) == 0xff);
    assert(machine.read8(0xc00064) == 0x0f);
    machine.write8(0xce8066, 0x0f); // BSR: set output bit 7 through the mirror
    assert(machine.read8(0xc00064) == 0x8f && machine.read8(0xc00066) == 0x93);
    machine.write8(0xc00066, 0x93);
    assert(machine.read8(0xc00064) == 0x0f && machine.read8(0xc00065) == 0xff);
    machine.r[4] = 0x80000001;
    machine.shift_word(4, 1);
    assert(machine.r[4] == 2 && (machine.psw & 15) == 8);
    machine.test_bit(2, 0);
    assert((machine.psw & 15) == 1);

    // The reference status and unknown-register reads are constant; control
    // and buffer status readbacks require the still-unmodeled sprite latch.
    assert(machine.read16(0x500002) == 0xfffd);
    assert(machine.read16(0x50000e) == 0xfffc);
    machine.write16(0x500002, 0x1234);
    machine.write16(0x50000e, 0xffff);
    assert(machine.read16(0x500002) == 0xfffd);
    assert(machine.read16(0x50000e) == 0xfffc);
    bool unmodeled_sprite_status = false;
    try { (void)machine.read16(0x500000); } catch (const std::runtime_error&) { unmodeled_sprite_status = true; }
    assert(unmodeled_sprite_status);

    // Sprite control is on the low byte lane; sprite-list RAM is mirrored.
    machine.write16(0x5abc04, 0x1234);
    assert(machine.sprite_control[2] == 0x34 && machine.sprite_control[3] == 0);
    machine.write32(0x400000, 0x12345678);
    assert(machine.read32(0x420000) == 0x12345678);
    machine.r[19] = 0x200010;
    machine.r[18] = 0x500002;
    machine.write8(0x200010, 0x81);
    machine.copy_byte_to_half_postincrement(19, 18);
    assert(machine.sprite_control[1] == 0x81);
    assert(machine.r[19] == 0x200011 && machine.r[18] == 0x500004);
    machine.psw = 12;
    machine.not_half_at(0x400000, 0x8000);
    assert(machine.read16(0x400000) == 0x7fff && (machine.psw & 15) == 8);

    machine.write8(0x200030, 0x7f);
    machine.increment_byte_at(0x200030);
    assert(machine.read8(0x200030) == 0x80 && (machine.psw & 15) == 6);
    machine.write8(0x200030, 0xff);
    machine.increment_byte_at(0x200030);
    assert(machine.read8(0x200030) == 0 && (machine.psw & 15) == 9);
    machine.r[4] = 0x12340080;
    machine.negate_byte(4, machine.r[4]);
    assert(machine.r[4] == 0x12340080 && (machine.psw & 15) == 14);
    machine.r[4] = 0x12340081;
    machine.shift_byte(4, -1);
    assert(machine.r[4] == 0x12340040 && (machine.psw & 15) == 8);

    machine.write32(0x200000, 0x04030201);
    machine.move_byte_string(0x200000, 3, 0x200001, 3, true);
    assert(machine.read32(0x200000) == 0x03020101);
    assert(machine.r[28] == 0x1fffff && machine.r[27] == 0x200000);
    machine.move_half_string(0x200000, 2, 0x310000, 3, false);
    assert(machine.read32(0x330000) == 0x03020101);
    assert(machine.r[28] == 0x200004 && machine.r[27] == 0x310004);
    // Random register reads are repeatable after reset; writes do not advance it.
    machine.rng_state = 0x2545f491u;
    const auto random_first = machine.read8(0xd80000);
    const auto random_second = machine.read8(0xdfffff);
    machine.rng_state = 0x2545f491u;
    machine.write32(0xd80000, 0xffffffffu);
    assert(machine.read8(0xd80000) == random_first);
    assert(machine.read8(0xdfffff) == random_second);

}
