#include <cstdlib>
#include <cstdio>
#include <charconv>
#include "machine.h"
#include "tile_preview.h"
#include <algorithm>
#include "v25_startup.h"
#include <array>
#include <exception>
#include <iostream>
#include <fstream>
#include <vector>
#include <type_traits>
#include <string_view>
#include <string>

#ifdef _WIN32
#include <fcntl.h>
#include <io.h>
#endif

namespace {
std::vector<std::uint8_t> load_graphics(const char* path, std::size_t size) {
    std::vector<std::uint8_t> bytes(size);
    std::ifstream source(path, std::ios::binary);
    if (!source.read(reinterpret_cast<char*>(bytes.data()), bytes.size()) ||
        source.peek() != std::ifstream::traits_type::eof())
        throw std::runtime_error(std::string("expected ") + path + "; run make prep");
    return bytes;
}

// Versioned local checkpoint; save only guest state, not host pointers or traces.
template<class F> void checkpoint_fields(Machine& m, unsigned& frame, F field) {
    auto fields = [&](auto&... values) { (field(values), ...); };
    fields(frame, m.r, m.pr, m.work_ram, m.sound_shared, m.v25_shared,
           m.v25_started, m.video_ram, m.mixer_regs, m.sprite_ram, m.sprite_control,
           m.palette_ram, m.io_latches, m.ppi_latches, m.ppi_inputs, m.io_inputs,
           m.eeprom_seed, m.eeprom_command_bits, m.eeprom_command, m.stop_at_settings_checkpoint, m.eeprom_allow_writes,
           m.eeprom_write_enabled, m.eeprom_write_bits, m.eeprom_write_word, m.eeprom_bit, m.eeprom_first_sample,
           m.sound_irq_requests, m.irq_control, m.psw, m.pc, m.executed,
           m.next_vblank, m.next_frame, m.irq_deadline, m.scripted_coin_start, m.live_service_pressed,
           m.boot_poll_tests, m.boot_poll_exits, m.boot_first_exit, m.boot_last_exit, m.board_irq_deliveries,
           m.budget, m.unmapped_writes, m.rng_state, m.practice_lock_health, m.practice_lock_magic);
}

void checkpoint(Machine& m, unsigned& frame, const char* path, bool load) {
    constexpr std::string_view magic = "GA2-WORLD-STATE-2";
    std::fstream file(path, std::ios::binary | (load ? std::ios::in : std::ios::out | std::ios::trunc));
    auto bytes = [&](char* data, std::size_t size) {
        if (load) file.read(data, size);
        else file.write(data, size);
        if (!file) throw std::runtime_error("invalid or inaccessible GA2 checkpoint");
    };
    std::string header(magic);
    bytes(header.data(), header.size());
    const bool legacy = load && header == "GA2-WORLD-STATE-1";
    if (header != magic && !legacy) throw std::runtime_error("incompatible GA2 checkpoint");
    checkpoint_fields(m, frame, [&](auto& value) {
        if constexpr (std::is_same_v<std::remove_reference_t<decltype(value)>, bool>) {
            unsigned char b = value ? 1 : 0;
            bytes(reinterpret_cast<char*>(&b), 1);
            if (b > 1) throw std::runtime_error("invalid GA2 checkpoint flag");
            value = b != 0;
        } else {
            if constexpr (std::is_same_v<std::remove_reference_t<decltype(value)>, std::uint64_t>) {
                if (legacy && (&value == &m.executed || &value == &m.budget)) {
                    std::uint32_t old{};
                    bytes(reinterpret_cast<char*>(&old), sizeof(old));
                    value = old;
                    return;
                }
            }
            bytes(reinterpret_cast<char*>(&value), sizeof(value));
        }
    });
    if (legacy && (m.budget < m.executed || frame > (UINT32_MAX - 11000000u) / (Machine::frame_clocks / 8)))
        throw std::runtime_error("legacy checkpoint exceeds the old 32-bit execution budget; restore an earlier checkpoint");
    if (load && file.peek() != std::char_traits<char>::eof())
        throw std::runtime_error("unexpected data after GA2 checkpoint");
}

int play_stream(Machine& machine) {
#ifdef _WIN32
    // The PPM protocol contains raw RGB bytes, including literal LF bytes.
    if (_setmode(_fileno(stdout), _O_BINARY) == -1)
        throw std::runtime_error("could not set stdout to binary mode");
#endif
    const auto tiles = load_graphics("build/roms/ga2_tiles.bin", 0x400000);
    const auto sprites = load_graphics("build/roms/ga2_sprites.bin", 0x1000000);
    machine.trace_dispatch = std::getenv("GA2_TRACE_DISPATCH") != nullptr;
    machine.trace_handler_writes = std::getenv("GA2_TRACE_HANDLER_WRITES") != nullptr;
    machine.scripted_coin_start = true;
    machine.eeprom_allow_writes = true;
    // Boot in bulk. After Start, every request advances one estimated video frame.
    machine.budget = 11000000;
    unsigned frame_no = 0, save_frame = 0;
    const char* save_path = std::getenv("GA2_SAVE_STATE");
    if (save_path) {
        const char* arg = std::getenv("GA2_SAVE_AFTER");
        if (!arg) throw std::runtime_error("GA2_SAVE_STATE requires GA2_SAVE_AFTER");
        const auto end = arg + std::char_traits<char>::length(arg);
        const auto [ptr, error] = std::from_chars(arg, end, save_frame);
        if (error != std::errc{} || ptr != end || !save_frame)
            throw std::runtime_error("GA2_SAVE_AFTER must be a positive frame count");
    }
    const char* reason;
    if (const char* path = std::getenv("GA2_LOAD_STATE")) {
        checkpoint(machine, frame_no, path, true);
        reason = "instruction budget exhausted";
    } else {
        reason = run_reset(machine);
    }
    // Debug aid: GA2_RAM_DUMP=first:last and GA2_RAM_DUMP_PATH=file append raw work RAM after each frame in range.
    unsigned dump_first = 1, dump_last = 0;
    const bool state_stream = std::getenv("GA2_STATE_STREAM") != nullptr;
    // The guest object update loop at 0x132936 visits slots 0 through 254.
    const unsigned state_slot_limit = std::getenv("GA2_STATE_ALL_OBJECTS") ? 255 : 48;
    std::ofstream ram_dump;
    if (const char* range = std::getenv("GA2_RAM_DUMP"); range && std::getenv("GA2_RAM_DUMP_PATH")) {
        if (std::sscanf(range, "%u:%u", &dump_first, &dump_last) == 2)
            ram_dump.open(std::getenv("GA2_RAM_DUMP_PATH"), std::ios::binary);
    }
    std::string token;
    while (std::string_view(reason) == "instruction budget exhausted" && std::cin >> token) {
        std::array<unsigned, 4> pads{};
        const auto* first = token.data();
        const auto end = first + token.size();
        for (unsigned slot = 0; ; ++slot) {
            const auto last = std::find(first, end, ',');
            const auto [ptr, ec] = std::from_chars(first, last, pads[slot]);
            if (ec != std::errc{} || ptr != last || pads[slot] > (slot == 1 ? 1023u : slot ? 511u : 32767u)
                || (last == end && slot != 0 && slot != 3) || (slot == 3 && last != end))
                throw std::runtime_error("invalid input frame: expected P1 or P1,P2,P3,P4");
            if (last == end) break;
            first = last + 1;
        }
        const auto buttons = pads[0];
        machine.practice_lock_health = (buttons & 4096) != 0;
        machine.practice_lock_magic = (buttons & 2048) != 0;
        machine.io_inputs[0] = static_cast<std::uint8_t>(~buttons);
        machine.io_inputs[1] = static_cast<std::uint8_t>(~pads[1]);
        machine.ppi_inputs[0] = static_cast<std::uint8_t>(~pads[2]);
        machine.ppi_inputs[1] = static_cast<std::uint8_t>(~pads[3]);
        machine.ppi_inputs[2] = static_cast<std::uint8_t>(~((pads[2] >> 8) | ((pads[3] >> 8) << 1)));
        machine.live_service_pressed = (buttons & 256 ? 0x10 : 0) | (buttons & 512 ? 0x04 : 0)
            | (pads[1] & 256 ? 0x20 : 0) | (pads[1] & 512 ? 0x08 : 0) | (buttons & 8192 ? 0x02 : 0) | (buttons & 16384 ? 0x01 : 0);
        machine.budget += Machine::frame_clocks / 8;
        reason = run_reset(machine);
        if (std::string_view(reason) != "instruction budget exhausted") break;
        if (ram_dump.is_open() && frame_no >= dump_first && frame_no <= dump_last)
            ram_dump.write(reinterpret_cast<const char*>(machine.work_ram.data()), machine.work_ram.size());
        if (++frame_no == save_frame && save_path) checkpoint(machine, frame_no, save_path, false);
        if (std::getenv("GA2_TRACE_VIDEO") && !(buttons & 1024)) {
            const auto layers = tile_preview::pixel_layers(machine, tiles, 160, 100);
            std::cerr << "Video frame=" << std::dec << frame_no << std::hex
                      << " control=0x" << tile_preview::word(machine, 0x1ff00)
                      << " disable=0x" << tile_preview::word(machine, 0x1ff02)
                      << " front=0x" << layers.front.index << " back=0x" << layers.back.index
                      << " rgb555=0x" << tile_preview::pixel_color(machine, layers)
                      << std::dec << '\n';
        }
        if (state_stream) {
            // Opt-in (GA2_STATE_STREAM=1): one line of P1 state per frame replaces the ack byte.
            std::cout << std::dec << "S " << machine.read16(0x2000ae) << ' ' << machine.read16(0x2000ac) << ' '
                      << (machine.read16(0x2000c4) & 0xfffu) << ' ' << unsigned(machine.read8(0x2000dd));
            for (unsigned layer = 0; layer < 4; ++layer)
                std::cout << ' ' << (tile_preview::word(machine, 0x1ff12 + 8 * layer) & 1023u);
            std::cout << ' ' << (tile_preview::word(machine, 0x1ff10) & 0xff00u) << " |";
            // Keep the default stream stable; deeper slots are useful in crowded scenes.
            for (unsigned slot = 1; slot < state_slot_limit; ++slot) {
                const auto base = 0x2000a0u + 0xa0u * slot;
                const auto handler = machine.read32(base + 2);
                if (!handler) continue;
                std::cout << ' ' << slot << ':' << std::hex << handler << std::dec << ':'
                          << static_cast<std::int16_t>(machine.read16(base + 0x0e)) << ':'
                          << machine.read16(base + 0x0c) << ':' << (machine.read16(base + 0x24) & 0xfffu) << ':'
                          << unsigned(machine.read8(base + 0x3d));
            }
            std::cout << '\n' << std::flush;
            if (!(buttons & 1024))
                tile_preview::write_ppm(machine, tiles, std::cout, sprites, tile_preview::visible_width(machine));
        } else if (buttons & 1024) std::cout.put('\n');
        else tile_preview::write_ppm(machine, tiles, std::cout, sprites, tile_preview::visible_width(machine));
        std::cout.flush();
    }
    if (std::string_view(reason) == "instruction budget exhausted") return 0;
    std::cerr << "Guest stopped at 0x" << std::hex << machine.pc << ": " << reason << '\n';
    if (machine.pc == 0x11c4ee) std::cerr << "Magic effect callback target: 0x" << machine.r[0] << '\n';
    if (machine.pc == 0x729bc) std::cerr << "Indexed jump offset: 0x" << machine.r[0] << '\n';
    if (machine.pc == 0x64748) std::cerr << "Object tail target: 0x" << machine.r[10] << '\n';
    if (machine.pc == 0x92c1d) std::cerr << "Combat callback target: 0x" << machine.r[0] << '\n';
    if (machine.pc == 0x7280e) std::cerr << "Combat jump target: 0x" << machine.r[10] << '\n';
    if (machine.pc == 0x7659d) std::cerr << "Combat tail target: 0x" << machine.r[10] << '\n';
    if (machine.pc == 0x105315) std::cerr << "Combat tail target: 0x" << machine.r[10] << '\n';
    if (machine.pc == 0x1117da) std::cerr << "Combat tail target: 0x" << machine.r[12] << '\n';
    if (machine.pc == 0x115b78) std::cerr << "Combat callback target: 0x" << machine.r[0] << '\n';
    if (machine.pc == 0x10120d) std::cerr << "Combat tail target: 0x" << machine.r[10] << '\n';
    if (machine.pc == 0x716f1) std::cerr << "Combat callback target: 0x" << machine.r[0] << '\n';
    if (machine.pc == 0x691f3) std::cerr << "Combat callback target: 0x" << machine.r[11] << '\n';
    if (machine.pc == 0x68a55) std::cerr << "Ship callback target: 0x" << machine.r[11] << " (table R15=0x" << machine.r[15] << ")\n";
    if (machine.pc == 0x6c376) std::cerr << "Combat callback target: 0x" << machine.r[10] << '\n';
    if (machine.pc == 0x1087b3 || machine.pc == 0x10b891 || machine.pc == 0x10e6d5) std::cerr << "Alternate character jump target: 0x" << machine.r[10] << '\n';
    if (machine.pc == 0x76f2a) std::cerr << "Combat table offset: 0x" << machine.r[3] << '\n';
    if (machine.pc == 0x111864) std::cerr << "Combat table offset: 0x" << machine.r[0] << '\n';
    if (machine.pc == 0x79d8c || machine.pc == 0x79d97) std::cerr << "Cave table offsets: 0x" << machine.r[1] << ":0x" << machine.r[3] << '\n';
    if (machine.pc == 0x112169) std::cerr << "Combat jump target: 0x" << machine.r[0] << '\n';
    if (machine.pc == 0x138671) std::cerr << "Service callback target: 0x" << (machine.read32(machine.r[25] + 0x31d4) & 0xffffffu) << '\n';
    if (machine.pc == 0x139444) std::cerr << "Assignment callback target: 0x" << machine.r[10] << '\n';
    if (machine.pc == 0x1087f5 || machine.pc == 0x10e717 || machine.pc == 0x10b8d3) std::cerr << "Character call offset: 0x" << machine.r[8] << '\n';
    if (machine.pc == 0x6d2a3) std::cerr << "Combat callback target: 0x" << machine.r[10] << '\n';
    if (machine.pc == 0x732cc || machine.pc == 0x10ef25 || machine.pc == 0x10909d || machine.pc == 0x10c0e2) std::cerr << "Attack table offset: 0x" << machine.r[3] << '\n';
    if (machine.pc == 0x138068) std::cerr << "Menu callback target: 0x" << machine.r[10] << '\n';
    if (machine.pc == 0x64cc5) std::cerr << "Player callback target: 0x" << machine.r[3] << '\n';
    if (machine.pc == 0x64cc5) std::cerr << "Player object: 0x" << machine.r[20] << '\n';
    if (machine.pc == 0x105b3c) std::cerr << "Index R3: 0x" << machine.r[3] << '\n';
    if (machine.pc == 0x134c18) std::cerr << "Gameplay callback target: 0x" << machine.r[10] << '\n';
    if (machine.pc == 0x136c92) std::cerr << "Stream callback target: 0x" << machine.r[10] << " (stream R19=0x" << machine.r[19] << ")\n";
    if (machine.pc == 0x6f776) std::cerr << "Actor callback target: 0x" << machine.r[11] << '\n';
    if (machine.pc == 0x101056) std::cerr << "Stage callback target: 0x" << machine.read32(machine.r[25] + 0x2d0c) << '\n';
    if (machine.pc == 0x132945) {
        const auto slot = machine.r[20] + 2;
        const auto target = machine.read32(slot);
        std::cerr << "Object callback target: 0x" << target << '\n';
        const auto writer = machine.handler_writes.find(slot);
        if (writer != machine.handler_writes.end() && writer->second.value == target)
            std::cerr << "Matching object handler store: 0x" << writer->second.pc
                      << " (slot 0x" << slot << ")\n";
    }
    return 1;
}
} // namespace

int main(int argc, char** argv) {
    bool check = false;
    bool coin_test = false;
    bool stream = false;
    const char* seed_path = nullptr;
    const char* text_path = nullptr;
    const char* tile_path = nullptr;
    for (int i = 1; i < argc; ++i) {
        const std::string_view option = argv[i];
        if (option == "--check" && argc == 2) check = true;
        else if (option == "--play-stream" && !stream) stream = true;
        else if (option == "--coin-test" && !coin_test) coin_test = true;
        else if (option == "--eeprom" && !seed_path && i + 1 < argc) seed_path = argv[++i];
        else if (option == "--dump-text" && !text_path && i + 1 < argc) text_path = argv[++i];
        else if (option == "--dump-tiles" && !tile_path && i + 1 < argc) tile_path = argv[++i];
        else {
            std::cerr << "Usage: ga2_boot [--check | [--eeprom <RAM dump>] [--dump-text <PPM path>] [--dump-tiles <PPM path>] [--coin-test | --play-stream]]\n";
            return 2;
        }
    }
    std::uint32_t pc = 0xfffff0;
    try {
        std::vector<std::uint8_t> image(0x200000);
        std::ifstream file("build/program.bin", std::ios::binary);
        if (!file.read(reinterpret_cast<char*>(image.data()), image.size()) ||
            file.peek() != std::ifstream::traits_type::eof())
            throw std::runtime_error("expected build/program.bin; run make from the repository root");
        Machine machine(image);
        machine.scripted_coin_start = coin_test;
        v25_startup(machine);
        if (seed_path) {
            std::ifstream seed(seed_path, std::ios::binary);
            if (!seed.read(reinterpret_cast<char*>(machine.eeprom_seed.data()), machine.eeprom_seed.size()) ||
                seed.peek() != std::ifstream::traits_type::eof())
                throw std::runtime_error("EEPROM seed must be exactly 128 bytes");
        }
        if (stream) {
            if (!seed_path) throw std::runtime_error("--play-stream requires --eeprom");
            return play_stream(machine);
        }
        if (check) {
            machine.stop_at_settings_checkpoint = true;
            for (unsigned i = 0; i < 48; ++i) {
                if (machine.read16(0xa00100 + 2 * i) != (0xff00u | image[0x1009ff + i]))
                    throw std::runtime_error("V25 startup wake response differs from V60 verification table");
            }
            std::fill_n(machine.work_ram.begin(), 0xa000, 0xa5);
            std::fill_n(machine.work_ram.begin() + 0xac00, 0x5000, 0xa5);
        }
        const char* reason;
        try {
            reason = run_reset(machine);
        } catch (const ProtectionUnavailable&) {
            reason = "V25 protection dual-port RAM is not implemented";
        } catch (const EepromDataUnavailable&) {
            reason = "unsupported 93C46 EEPROM command";
        } catch (...) {
            pc = machine.pc;
            throw;
        }
        std::cout << "Executed " << machine.executed << " native V60 operations\n"
                  << std::hex << "Stopped at 0x" << machine.pc << ": " << reason << '\n'
                  << "SBR=0x" << machine.pr[5] << " SP=0x" << machine.r[31]
                  << " R25=0x" << machine.r[25] << " R10=0x" << machine.r[10] << '\n';
        if (machine.pc == 0x100ff7) std::cout << "Start dispatch index: 0x" << machine.r[2] << '\n';
        if (machine.pc == 0x101056) std::cout << "Stage callback target: 0x" << machine.read32(machine.r[25] + 0x2d0c) << '\n';
        if (machine.pc == 0x132945)
            std::cout << std::hex << "Object callback target: 0x" << machine.read32(machine.r[20] + 2) << '\n';
        if (machine.boot_poll_tests) {
            std::cout << std::dec << "Boot poll: " << machine.boot_poll_tests << " tests, "
                      << machine.boot_poll_exits << " exits; first/last exit operation: "
                      << machine.boot_first_exit << '/' << machine.boot_last_exit << '\n'
                      << "IRQ deliveries (vblank start/end, sound, timer 0/1):";
            for (auto count : machine.board_irq_deliveries) std::cout << ' ' << count;
            std::cout << "\nWork RAM: frame counter 0x20ac20=" << machine.read16(0x20ac20)
                      << ", update counter 0x20ad00=" << machine.read16(0x20ad00)
                      << ", timer byte 0x20ac28=" << unsigned(machine.read8(0x20ac28)) << '\n';
        }
        if (machine.eeprom_command_bits != 0)
            std::cout << std::dec << "EEPROM command bits: " << machine.eeprom_command_bits
                      << std::hex << "; DI bits: 0x" << machine.eeprom_command << "; first port sample: 0x" << machine.eeprom_first_sample << '\n';
        if (machine.pc == 0x130178)
            std::cout << std::hex << "Settings checksum: computed 0x" << (machine.r[0] & 0xffff)
                      << "; saved 0x" << machine.read16(0x20b308) << '\n';
        if (text_path) {
            std::ofstream frame(text_path, std::ios::binary);
            const auto opaque = text_layer::write_ppm(machine, frame);
            frame.close();
            if (!frame) throw std::runtime_error("could not write text-plane PPM");
            std::cout << "Text-plane snapshot: " << text_path << " (" << std::dec << opaque
                      << " nontransparent pixels; not a composited frame)\n";
        }
        if (tile_path) {
            const auto tiles = load_graphics("build/roms/ga2_tiles.bin", 0x400000);
            const auto sprites = load_graphics("build/roms/ga2_sprites.bin", 0x1000000);
            std::ofstream preview(tile_path, std::ios::binary);
            tile_preview::write_ppm(machine, tiles, preview, sprites);
            preview.close();
            if (!preview) throw std::runtime_error("could not write tile preview PPM");
            std::cout << "Partial video composition: " << tile_path << '\n';
        }
        const auto post_clear = [&machine, &image] {
            for (unsigned i = 0xac00; i < 0xfc00; ++i) {
                if (i == 0xb304 || i == 0xb305) {
                    if (machine.work_ram[i] != image[0x9fff6 + i - 0xb304]) return false;
                    continue;
                }
                const auto expected = i >= 0xb300 && i < 0xb380
                    ? image[0x1302f0 + i - 0xb300] : i == 0xac3f ? 0x84 : i == 0xb381 ? 1 : 0;
                if (machine.work_ram[i] != expected) return false;
            }
            return true;
        };
        if (check && (machine.executed != 178609 || machine.pc != 0x130178 ||
                      machine.pr[5] != 0x100000 || machine.r[31] != 0x20fef8 || machine.pr[0] != 0x210000 ||
                      machine.pr[2] != 0x20fe00 || machine.psw != 0 || (machine.r[0] & 0xffff) != 0x1f37 ||
                      machine.r[25] != 0x208000 || machine.r[10] != 0x1005a8 ||
                      machine.r[11] != 0x20b380 || machine.r[1] != 0 ||
                      machine.unmapped_writes != 16 ||
                      machine.irq_control != std::array<std::uint8_t, 16>{
                          0, 1, 2, 3, 4, 0, 0x0e, 0x13, 0xd0, 7, 0x88, 0x13} ||
                      machine.work_ram[0xfff8] != 0x5b ||
                      machine.work_ram[0xfff9] != 0x05 ||
                      machine.work_ram[0xfffa] != 0x10 ||
                      machine.io_latches[14] != 0x84 || machine.io_latches[15] != 0xc8 ||
                      machine.ppi_latches[3] != 0x93 ||
                      machine.read32(machine.r[31]) != 0x13310d ||
                      machine.read32(machine.r[31] + 4) != 0x1008d2 ||
                      std::any_of(machine.work_ram.begin(), machine.work_ram.begin() + 0xa000,
                                  [](auto value) { return value != 0; }) ||
                      !post_clear() || machine.io_latches[3] != 0 ||
                      machine.eeprom_command_bits != 9 || machine.eeprom_command != 0x1bf ||
                      machine.eeprom_first_sample != 0x7f || machine.read32(0x20b300) != 0x41323353 ||
                      std::string_view(reason) != "settings checkpoint")) {
            std::cerr << "Reset smoke check failed\n";
            return 1;
        }
    } catch (const std::exception& error) {
        std::cerr << "Runtime failure at 0x" << std::hex << pc << ": " << error.what() << '\n';
        return 1;
    }
}
