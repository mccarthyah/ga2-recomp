#pragma once
#include <algorithm>
#include <array>
#include <bit>
#include <cstdint>
#include <cstdio>
#include <unordered_set>
#include <span>
#include <stdexcept>
#include <unordered_map>

struct EepromDataUnavailable {};
struct ProtectionUnavailable {};

struct Machine {
    explicit Machine(std::span<const std::uint8_t> program) : rom(program) {
        if (rom.size() != 0x200000)
            throw std::runtime_error("expected a 2 MiB program image");
        std::copy_n(rom.begin() + 0x1302f0, eeprom_seed.size(), eeprom_seed.begin());
        // The already-booted reference has the board ROM word at EEPROM index 2.
        std::copy_n(rom.begin() + 0x9fff6, 2, eeprom_seed.begin() + 4);
        pr[7] = 0x70;     // SYCW
        pr[8] = 0xe000;   // TKCW
        pr[15] = 0xf002;  // PSW2
    }

    bool trace_dispatch = false;
    std::unordered_set<std::uint64_t> observed_dispatches;
    void record_dispatch(std::uint32_t site, std::uint32_t target) {
        if (trace_dispatch && observed_dispatches.insert((std::uint64_t{site} << 32) | target).second)
            std::fprintf(stderr, "GA2 dispatch 0x%x 0x%x\n", unsigned(site), unsigned(target));
    }

    std::array<std::uint32_t, 32> r{};
    std::array<std::uint32_t, 29> pr{};
    std::array<std::uint8_t, 0x10000> work_ram{};
    std::array<std::uint8_t, 0x2000> sound_shared{};
    std::array<std::uint8_t, 0x800> v25_shared{};
    bool v25_started = false;
    std::array<std::uint8_t, 0x20000> video_ram{};
    std::array<std::uint8_t, 0x80> mixer_regs{};
    std::array<std::uint8_t, 0x20000> sprite_ram{};
    std::array<std::uint8_t, 8> sprite_control{};
    std::array<std::uint16_t, 0x4000> palette_ram{};
    std::array<std::uint8_t, 16> io_latches{};
    std::array<std::uint8_t, 4> ppi_latches{0, 0, 0, 0x9b}; // 8255 reset: all inputs
    std::array<std::uint8_t, 3> ppi_inputs{0xff, 0xff, 0xff};
    std::array<std::uint8_t, 8> io_inputs{0xff, 0xff, 0xff, 0xff, 0xff, 0xff, 0xff, 0xff};
    std::array<std::uint8_t, 128> eeprom_seed{};
    unsigned eeprom_command_bits = 0;
    std::uint32_t eeprom_command = 0;
    bool stop_at_settings_checkpoint = false;
    bool eeprom_allow_writes = false;
    bool eeprom_write_enabled = false;
    unsigned eeprom_write_bits = 0;
    std::uint16_t eeprom_write_word = 0;
    int eeprom_bit = -1; // READ dummy zero, followed by data MSB first
    unsigned eeprom_first_sample = 0x100;
    std::uint32_t sound_irq_requests = 0;
    std::array<std::uint8_t, 16> irq_control{};
    std::uint32_t psw = 0x10000000;
    std::uint32_t pc = 0xfffff0;
    std::uint64_t executed = 0;
    // Temporary timing scale: eight estimated V60 clocks per lifted operation.
    static constexpr std::uint64_t frame_clocks = 16107950 / 60;
    std::uint64_t next_vblank = frame_clocks * 224 / 262;
    std::uint64_t next_frame = frame_clocks;
    std::array<std::uint64_t, 2> irq_deadline{};
    bool scripted_coin_start = false;
    unsigned live_service_pressed = 0;
    void update_scripted_inputs(unsigned frame) {
        if (!scripted_coin_start) return;
        constexpr unsigned coin1 = 0x04, start1 = 0x10;
        const unsigned pressed = (frame >= 310 && frame < 312 ? coin1 : 0)
            | (frame >= 315 && frame < 317 ? start1 : 0);
        io_inputs[4] = (io_inputs[4] | coin1 | start1 | 0x2b) & ~(pressed | live_service_pressed);
    }

    std::uint32_t boot_poll_tests = 0;
    std::uint32_t boot_poll_exits = 0;
    std::uint32_t boot_first_exit = 0;
    std::uint32_t boot_last_exit = 0;
    std::array<std::uint32_t, 5> board_irq_deliveries{};

    void record_boot_poll_exit() {
        if (boot_poll_exits++ == 0) boot_first_exit = executed;
        boot_last_exit = executed;
    }

    std::uint64_t budget = 40000000;
    std::uint32_t unmapped_writes = 0;
    // 0xd80000-0xdfffff is the board's random-number register (MAME: machine().rand()).
    // Deterministic xorshift so input replays stay reproducible; not MAME's sequence.
    std::uint32_t rng_state = 0x2545f491u;
    std::uint8_t next_random_byte() {
        rng_state ^= rng_state << 13; rng_state ^= rng_state >> 17; rng_state ^= rng_state << 5;
        return static_cast<std::uint8_t>(rng_state >> 8);
    }

    std::uint8_t read8(std::uint32_t address) {
        address &= 0xffffff;
        if (address < 0x200000) return rom[address];
        if (address >= 0xf00000) return rom[address - 0xf00000];
        if (address < 0x300000) return work_ram[address & 0xffff];
        if ((address >> 20) == 3) return video_ram[address & 0x1ffff];
        if ((address >> 20) == 4) return sprite_ram[address & 0x1ffff];
        // Two reference sprite-controller readbacks are constant and do not
        // depend on the as-yet-unmodeled buffer/latch state. Other registers
        // remain unsupported instead of fabricating frame-buffer status.
        if (address >= 0x500002 && address <= 0x500003) return (address & 1) ? 0xff : 0xfd;
        if (address >= 0x50000e && address <= 0x50000f) return (address & 1) ? 0xff : 0xfc;
        if ((address & 0xf10000) == 0x600000) {
            const auto value = palette_bus_word(address, (address >> 1) & 0x3fff);
            return static_cast<std::uint8_t>(value >> (8 * (address & 1)));
        }
        if ((address & 0xf10000) == 0x610000) return mixer_regs[address & 0x7f];
        if ((address >> 20) == 7) return sound_shared[address & 0x1fff];
        if ((address & 0xf00060) == 0xc00000) {
            if (address & 1) return 0xff;
            const auto reg = (address >> 1) & 15;
            if (reg == 12 || reg == 14) return io_latches[14];
            if (reg == 13 || reg == 15) return io_latches[15];
            if (reg >= 8) return static_cast<std::uint8_t>("SEGA"[reg - 8]);
            if (io_latches[15] & (1u << reg)) return io_latches[reg];
            if (reg == 5) {
                // SERVICE34_A bit 7 is EEPROM DO, not an active-low input.
                if ((io_latches[15] & 8) && (io_latches[3] & 0x20))
                    return (io_inputs[5] & 0x7f) | (read_eeprom_port() & 0x80);
            }
            return io_inputs[reg];
        }
        if ((address & 0xf00078) == 0xc00060) {
            if (address & 1) return 0xff;
            return read_ppi((address >> 1) & 3);
        }
        if (address >= 0xa00000 && address <= 0xa00fff) {
            if (address & 1) return 0xff;
            if (!v25_started) throw ProtectionUnavailable{};
            return v25_shared[(address - 0xa00000) >> 1];
        }
        if (address >= 0xd00000 && address < 0xd80000) return 0xff;
        if (address >= 0xd80000 && address < 0xe00000) return next_random_byte();
        throw std::runtime_error("unmodeled program-bus read");
    }

    void write8(std::uint32_t address, std::uint8_t value) {
        address &= 0xffffff;
        if (address >= 0x200000 && address < 0x300000) {
            work_ram[address & 0xffff] = value;
        } else if ((address >> 20) == 3) {
            video_ram[address & 0x1ffff] = value;
        } else if ((address >> 20) == 4) {
            sprite_ram[address & 0x1ffff] = value;
        } else if ((address >> 20) == 5) {
            if (!(address & 1)) sprite_control[(address >> 1) & 7] = value;
        } else if ((address & 0xf10000) == 0x600000) {
            write_palette_byte(address, value);
        } else if ((address & 0xf10000) == 0x610000) {
            mixer_regs[address & 0x7f] = value;
        } else if ((address >> 20) == 7) {
            sound_shared[address & 0x1fff] = value;
        } else if (address >= 0xa00000 && address <= 0xa00fff) {
            if (!(address & 1)) {
                if (!v25_started) throw ProtectionUnavailable{};
                v25_shared[(address - 0xa00000) >> 1] = value;
            }
        } else if ((address & 0xf00060) == 0xc00000) {
            if (!(address & 1)) {
                const auto reg = (address >> 1) & 15;
                if (reg == 3 && (io_latches[15] & 8)) {
                    const auto old = io_latches[3];
                    if ((value & 0x20) && !(old & 0x20)) {
                        eeprom_command = 0;
                        eeprom_command_bits = 0;
                        eeprom_bit = -1;
                        eeprom_write_bits = 0;
                        eeprom_write_word = 0;
                    }
                    if ((value & 0x60) == 0x60 && !(old & 0x40)) {
                        if (eeprom_command_bits == 9) {
                            if ((eeprom_command >> 6) == 6) {
                                eeprom_bit = (eeprom_bit + 1) % 1024;
                            } else if ((eeprom_command >> 6) == 5 && eeprom_write_bits < 16) {
                                eeprom_write_word = (eeprom_write_word << 1) | (value >> 7);
                                if (++eeprom_write_bits == 16 && eeprom_write_enabled && eeprom_allow_writes) {
                                    const auto byte = 2 * (eeprom_command & 63);
                                    eeprom_seed[byte] = eeprom_write_word;
                                    eeprom_seed[byte + 1] = eeprom_write_word >> 8;
                                }
                            }
                        } else if (eeprom_command_bits != 0 || (value & 0x80)) {
                            eeprom_command = (eeprom_command << 1) | (value >> 7);
                            if (++eeprom_command_bits == 9) {
                                if ((eeprom_command >> 4) == 0x13) eeprom_write_enabled = true;
                                if ((eeprom_command >> 4) == 0x10) eeprom_write_enabled = false;
                            }
                        }
                    }
                }
                io_latches[reg] = value;
            }
        } else if ((address & 0xf00078) == 0xc00060) {
            if (!(address & 1)) write_ppi((address >> 1) & 3, value);
        } else if ((address & 0xf0007f) == 0xc00074) {
            ++unmapped_writes; // no expansion device at this address on the ga2 board
        } else if (address >= 0xd00000 && address < 0xd80000) {
            const auto reg = address & 15;
            if (reg >= 12) ++sound_irq_requests;
            else if (reg == 7) irq_control[reg] &= value;
            else {
                irq_control[reg] = value;
                if (reg >= 8) {
                    const auto base = reg & ~1u;
                    const auto duration = irq_control[base] | ((irq_control[base + 1] & 15u) << 8);
                    if (duration) {
                        const auto ticks = base == 8 ? 2048ull * duration
                            : 256ull * duration * 16107950 / 3125000;
                        irq_deadline[(base - 8) / 2] = 8ull * executed + ticks;
                    }
                }
            }
        } else if (address >= 0xd80000 && address < 0xe00000) {
            // random-number register: writes are ignored
        } else if (address >= 0xe00000 && address < 0xf00000) {
            ++unmapped_writes; // System 32 leaves this range unmapped.
        } else {
            throw std::runtime_error("unmodeled program-bus write");
        }
    }

    std::uint16_t read16(std::uint32_t address) {
        const auto low = read8(address);
        return low | (std::uint16_t(read8(address + 1)) << 8);
    }

    void set_half(unsigned dest, std::uint16_t value) {
        r[dest] = (r[dest] & 0xffff0000u) | value;
    }

    static unsigned half_sz(std::uint16_t value) {
        return (value == 0 ? 1u : 0u) | ((value >> 14) & 2u);
    }

    void test_half(std::uint16_t value) {
        psw = (psw & ~15u) | half_sz(value);
    }

    void increment_half_at(std::uint32_t address) {
        const auto before = read16(address);
        const auto value = static_cast<std::uint16_t>(before + 1);
        psw = (psw & ~15u) | half_sz(value) | (before == 0x7fff ? 4u : 0u)
            | (before == 0xffff ? 8u : 0u);
        write16(address, value);
    }

    std::uint16_t add_half_values(std::uint16_t lhs, std::uint16_t source) {
        const unsigned sum = unsigned(lhs) + source;
        const auto result = static_cast<std::uint16_t>(sum);
        const bool overflow = (~(lhs ^ source) & (lhs ^ result) & 0x8000) != 0;
        psw = (psw & ~15u) | half_sz(result) | (overflow ? 4u : 0u) | (sum > 0xffff ? 8u : 0u);
        return result;
    }

    void add_half(unsigned dest, std::uint16_t source) {
        set_half(dest, add_half_values(r[dest], source));
    }

    void add_half_at(std::uint32_t dest, std::uint16_t source) {
        write16(dest, add_half_values(read16(dest), source));
    }

    void not_half(unsigned dest, std::uint16_t source) {
        const auto value = static_cast<std::uint16_t>(~source);
        psw = (psw & ~7u) | half_sz(value);
        set_half(dest, value);
    }

    void not_half_at(std::uint32_t dest, std::uint16_t source) {
        const auto value = static_cast<std::uint16_t>(~source);
        psw = (psw & ~7u) | half_sz(value);
        write16(dest, value);
    }

    void or_half(unsigned dest, std::uint16_t source) {
        const auto value = static_cast<std::uint16_t>(r[dest] | source);
        set_half(dest, value);
        psw = (psw & ~7u) | half_sz(value);
    }

    void or_half_at(std::uint32_t dest, std::uint16_t source) {
        const auto value = static_cast<std::uint16_t>(read16(dest) | source);
        psw = (psw & ~7u) | half_sz(value);
        write16(dest, value);
    }

    void and_half_at(std::uint32_t dest, std::uint16_t source) {
        const auto value = static_cast<std::uint16_t>(read16(dest) & source);
        psw = (psw & ~7u) | half_sz(value);
        write16(dest, value);
    }

    void and_half(unsigned dest, std::uint16_t source) {
        const auto value = static_cast<std::uint16_t>(r[dest] & source);
        set_half(dest, value);
        psw = (psw & ~7u) | half_sz(value);
    }

    void load_postincrement_mov_half(unsigned source, unsigned dest) {
        const auto value = read16(r[source]);
        r[source] += 2;
        set_half(dest, value);
    }

    void load_postincrement_half(unsigned source, unsigned dest) {
        const auto value = read16(r[source]);
        r[source] += 2;
        r[dest] = value;
    }

    void xor_half_at(std::uint32_t dest, std::uint16_t source) {
        const auto value = static_cast<std::uint16_t>(read16(dest) ^ source);
        psw = (psw & ~7u) | half_sz(value);
        write16(dest, value);
    }

    void xor_half(unsigned dest, std::uint16_t source) {
        const auto value = static_cast<std::uint16_t>(r[dest] ^ source);
        set_half(dest, value);
        psw = (psw & ~7u) | half_sz(value);
    }

    void xor_half_postincrement(unsigned dest, unsigned source) {
        const auto value = read16(r[source]);
        r[source] += 2;
        xor_half(dest, value);
    }

    void compare_half(unsigned dest, std::uint16_t source) {
        compare_half_values(static_cast<std::uint16_t>(r[dest]), source);
    }

    void subtract_half(unsigned dest, std::uint16_t source) {
        const auto lhs = static_cast<std::uint16_t>(r[dest]);
        compare_half_values(lhs, source);
        set_half(dest, static_cast<std::uint16_t>(lhs - source));
    }

    void negate_half(unsigned dest, std::uint16_t source) {
        compare_half_values(0, source);
        set_half(dest, static_cast<std::uint16_t>(0 - source));
    }

    void negate_half_at(std::uint32_t dest, std::uint16_t source) {
        compare_half_values(0, source);
        write16(dest, static_cast<std::uint16_t>(0 - source));
    }

    void subtract_half_at(std::uint32_t dest, std::uint16_t source) {
        const auto lhs = read16(dest);
        compare_half_values(lhs, source);
        write16(dest, static_cast<std::uint16_t>(lhs - source));
    }

    void compare_half_values(std::uint16_t lhs, std::uint16_t source) {
        const auto result = static_cast<std::uint16_t>(lhs - source);
        const bool overflow = ((lhs ^ source) & (lhs ^ result) & 0x8000) != 0;
        psw = (psw & ~15u) | half_sz(result) | (overflow ? 4u : 0u) | (lhs < source ? 8u : 0u);
    }

    void multiply_signed_half(unsigned dest, std::int16_t source) {
        const auto product = std::int32_t(static_cast<std::int16_t>(r[dest])) * source;
        const auto result = static_cast<std::uint16_t>(product);
        set_half(dest, result);
        psw = (psw & ~7u) | half_sz(result) | ((static_cast<std::uint32_t>(product) >> 16) ? 4u : 0u);
    }

    void divide_half(unsigned dest, std::int16_t divisor) {
        auto value = static_cast<std::int16_t>(r[dest]);
        const bool overflow = value == -32768 && divisor == -1;
        if (divisor && !overflow) value /= divisor;
        set_half(dest, value);
        psw = (psw & ~7u) | half_sz(value) | (overflow ? 4u : 0u);
    }

    void shift_half_signed_left(unsigned dest, unsigned count) {
        const auto value = r[dest] & 0xffffu;
        const auto upper = value >> (16 - count);
        const auto result = static_cast<std::uint16_t>(value << count);
        const bool overflow = upper != ((value & 0x8000) ? ((1u << count) - 1) : 0);
        set_half(dest, result);
        psw = (psw & ~15u) | half_sz(result) | ((upper & 1) << 3) | (overflow ? 4u : 0u);
    }

    std::uint16_t shift_half_signed_right_value(std::uint16_t value, unsigned count) {
        const auto result = static_cast<std::uint16_t>(static_cast<std::int16_t>(value) >> count);
        psw = (psw & ~15u) | half_sz(result) | (((value >> (count - 1)) & 1u) << 3);
        return result;
    }

    void shift_half_signed_right(unsigned dest, unsigned count) {
        set_half(dest, shift_half_signed_right_value(r[dest], count));
    }

    void shift_half_signed_right_at(std::uint32_t dest, unsigned count) {
        write16(dest, shift_half_signed_right_value(read16(dest), count));
    }

    void shift_half(unsigned dest, int count) {
        const auto value = std::uint32_t(r[dest] & 0xffff);
        bool carry = false;
        std::uint16_t result = value;
        if (count > 0) {
            carry = count <= 16 && ((value >> (16 - count)) & 1);
            result = count < 16 ? static_cast<std::uint16_t>(value << count) : 0;
        } else if (count < 0) {
            const auto right = -count;
            carry = right <= 16 && ((value >> (right - 1)) & 1);
            result = right < 16 ? static_cast<std::uint16_t>(value >> right) : 0;
        }
        set_half(dest, result);
        psw = (psw & ~15u) | half_sz(result) | (carry ? 8u : 0u);
    }

    std::uint32_t read32(std::uint32_t address) {
        std::uint32_t value = 0;
        for (unsigned i = 0; i < 4; ++i)
            value |= std::uint32_t(read8(address + i)) << (8 * i);
        return value;
    }

    void store_predecrement_word(unsigned dest, std::uint32_t value) {
        r[dest] -= 4;
        write32(r[dest], value);
    }

    void push32(std::uint32_t value) { store_predecrement_word(31, value); }

    std::uint32_t pop32() {
        const auto value = read32(r[31]);
        r[31] += 4;
        return value;
    }

    void test_word(std::uint32_t value) {
        psw = (psw & ~15u) | word_sz(value);
    }

    void test_byte(std::uint8_t value) {
        psw &= ~8u;
        set_logic_byte_flags(value);
    }

    void set_logic_byte_flags(std::uint8_t value) {
        psw = (psw & ~7u) | (value == 0 ? 1u : 0u) | ((value >> 6) & 2u);
    }

    void set_byte(unsigned dest, std::uint8_t value) {
        r[dest] = (r[dest] & ~0xffu) | value;
    }

    void compare_byte(std::uint8_t lhs, std::uint8_t source) {
        const auto result = static_cast<std::uint8_t>(lhs - source);
        const bool overflow = ((lhs ^ source) & (lhs ^ result) & 0x80) != 0;
        psw = (psw & ~15u) | (result == 0 ? 1u : 0u) | ((result >> 6) & 2u)
            | (overflow ? 4u : 0u) | (lhs < source ? 8u : 0u);
    }

    void negate_byte(unsigned dest, std::uint8_t source) {
        compare_byte(0, source);
        set_byte(dest, static_cast<std::uint8_t>(0u - source));
    }

    void negate_byte_at(std::uint32_t dest, std::uint8_t source) {
        compare_byte(0, source);
        write8(dest, static_cast<std::uint8_t>(0u - source));
    }

    void subtract_byte(unsigned dest, std::uint8_t source) {
        const auto lhs = static_cast<std::uint8_t>(r[dest]);
        compare_byte(lhs, source);
        set_byte(dest, static_cast<std::uint8_t>(lhs - source));
    }

    void negate_word(unsigned dest, std::uint32_t source) {
        compare_word(0, source);
        r[dest] = 0u - source;
    }

    void subtract_word(unsigned dest, std::uint32_t source) {
        compare_word(r[dest], source);
        r[dest] -= source;
    }

    void compare_word(std::uint32_t lhs, std::uint32_t source) {
        const auto result = lhs - source;
        const bool overflow = ((lhs ^ source) & (lhs ^ result) & 0x80000000u) != 0;
        psw = (psw & ~15u) | (result == 0 ? 1u : 0u) | ((result >> 30) & 2u)
            | (overflow ? 4u : 0u) | (lhs < source ? 8u : 0u);
    }

    std::uint32_t add_word_values(std::uint32_t lhs, std::uint32_t source) {
        const auto result = lhs + source;
        const bool overflow = (~(lhs ^ source) & (lhs ^ result) & 0x80000000u) != 0;
        psw = (psw & ~15u) | (result == 0 ? 1u : 0u) | ((result >> 30) & 2u)
            | (overflow ? 4u : 0u) | (result < lhs ? 8u : 0u);
        return result;
    }

    void add_carry_word(unsigned dest, std::uint32_t source) {
        const auto lhs = r[dest];
        const auto wide = std::uint64_t(lhs) + source + ((psw >> 3) & 1u);
        const auto result = static_cast<std::uint32_t>(wide);
        const bool overflow = (~(lhs ^ source) & (lhs ^ result) & 0x80000000u) != 0;
        r[dest] = result;
        psw = (psw & ~15u) | word_sz(result) | (overflow ? 4u : 0u) | (wide >> 32 ? 8u : 0u);
    }

    void add_word(unsigned dest, std::uint32_t source) {
        r[dest] = add_word_values(r[dest], source);
    }

    void add_word_at(std::uint32_t dest, std::uint32_t source) {
        write32(dest, add_word_values(read32(dest), source));
    }

    void shift_byte(unsigned dest, int count) {
        set_byte(dest, shift_byte_value(r[dest], count));
    }

    std::uint8_t shift_byte_value(std::uint8_t input, int count) {
        const auto value = unsigned(input);
        bool carry = false;
        auto result = value;
        if (count > 0) {
            carry = count <= 8 && ((value >> (8 - count)) & 1);
            result = count < 8 ? value << count : 0u;
        } else if (count < 0) {
            const auto right = -count;
            carry = right <= 8 && ((value >> (right - 1)) & 1);
            result = right < 8 ? value >> right : 0u;
        }
        const auto byte = static_cast<std::uint8_t>(result);
        set_logic_byte_flags(byte);
        psw = (psw & ~8u) | (carry ? 8u : 0u);
        return byte;
    }

    void shift_word_signed_left(unsigned dest, unsigned count) {
        const auto value = r[dest];
        const auto shifted_out = value >> (32 - count);
        const auto sign_bits = (value >> 31) ? ((1u << count) - 1u) : 0u;
        r[dest] = value << count;
        psw = (psw & ~15u) | word_sz(r[dest]) | ((shifted_out & 1u) << 3)
            | (shifted_out != sign_bits ? 4u : 0u);
    }

    void shift_word_signed_right(unsigned dest, unsigned count) {
        const auto value = r[dest];
        const auto result = static_cast<std::uint32_t>(static_cast<std::int32_t>(value) >> count);
        r[dest] = result;
        psw = (psw & ~15u) | word_sz(result) | (((value >> (count - 1)) & 1u) << 3);
    }

    void shift_word(unsigned dest, int count) {
        const auto value = r[dest];
        bool carry = false;
        auto result = value;
        if (count > 0) {
            carry = count <= 32 && ((value >> (32 - count)) & 1);
            result = count < 32 ? value << count : 0u;
        } else if (count < 0) {
            const auto right = -count;
            carry = right <= 32 && ((value >> (right - 1)) & 1);
            result = right < 32 ? value >> right : 0u;
        }
        r[dest] = result;
        psw = (psw & ~15u) | word_sz(result) | (carry ? 8u : 0u);
    }

    void toggle_bit_at(std::uint32_t address, unsigned bit) {
        const auto value = read32(address);
        test_bit(value, bit);
        write32(address, value ^ (1u << bit));
    }

    void set_bit_at(std::uint32_t address, unsigned bit, bool set = true) {
        if (bit >= 32) throw std::runtime_error("unmodeled bit index");
        const auto value = read32(address);
        test_bit(value, bit);
        const auto mask = 1u << bit;
        write32(address, set ? value | mask : value & ~mask);
    }

    void test_bit(std::uint32_t value, unsigned bit) {
        const bool set = (value >> bit) & 1;
        psw = (psw & ~9u) | (set ? 8u : 1u);
    }

    std::uint8_t add_bytes(std::uint8_t lhs, std::uint8_t source) {
        const unsigned sum = unsigned(lhs) + source;
        const auto value = static_cast<std::uint8_t>(sum);
        const bool overflow = (~(lhs ^ source) & (lhs ^ value) & 0x80) != 0;
        set_logic_byte_flags(value);
        psw = (psw & ~8u) | (sum > 0xff ? 8u : 0u) | (overflow ? 4u : 0u);
        return value;
    }

    void add_byte(unsigned dest, std::uint8_t source) {
        set_byte(dest, add_bytes(r[dest], source));
    }

    void decrement_byte_at(std::uint32_t dest) {
        subtract_byte_at(dest, 1);
    }

    void subtract_byte_at(std::uint32_t dest, std::uint8_t source) {
        const auto before = read8(dest);
        const auto value = static_cast<std::uint8_t>(before - source);
        compare_byte(before, source);
        write8(dest, value);
    }

    void add_byte_at(std::uint32_t dest, std::uint8_t source) {
        write8(dest, add_bytes(read8(dest), source));
    }

    void increment_byte_at(std::uint32_t dest) {
        write8(dest, add_bytes(read8(dest), 1));
    }

    void multiply_signed_byte(unsigned dest, std::uint32_t source) {
        const auto product = static_cast<std::int8_t>(r[dest]) * static_cast<std::int8_t>(source);
        logic_byte(dest, static_cast<std::uint8_t>(product));
        if (static_cast<std::uint32_t>(product) >> 8) psw |= 4u;
    }

    void logic_byte(unsigned dest, std::uint8_t value) {
        set_byte(dest, value);
        set_logic_byte_flags(value);
    }

    void not_byte_at(std::uint32_t dest, std::uint8_t source) {
        const auto value = static_cast<std::uint8_t>(~source);
        set_logic_byte_flags(value);
        write8(dest, value);
    }

    void and_byte_at(std::uint32_t dest, std::uint8_t mask) {
        const auto value = static_cast<std::uint8_t>(read8(dest) & mask);
        set_logic_byte_flags(value);
        write8(dest, value);
    }

    void xor_byte_at(std::uint32_t dest, std::uint8_t source) {
        const auto value = static_cast<std::uint8_t>(read8(dest) ^ source);
        write8(dest, value);
        set_logic_byte_flags(value);
    }

    void or_byte_at(std::uint32_t dest, std::uint8_t mask) {
        const auto value = static_cast<std::uint8_t>(read8(dest) | mask);
        set_logic_byte_flags(value);
        write8(dest, value);
    }

    void rotate_half(unsigned dest, int count) {
        set_half(dest, rotate_half_value(r[dest], count));
    }

    std::uint16_t rotate_half_value(std::uint16_t input, int count) {
        const auto value = std::rotl(input, count);
        const bool carry = count > 0 ? (value & 1) != 0 : count < 0 && (value & 0x8000);
        psw = (psw & ~15u) | half_sz(value) | (carry ? 8u : 0u);
        return value;
    }

    void rotate_byte_through_carry(unsigned dest, int count) {
        auto value = static_cast<std::uint8_t>(r[dest]);
        bool carry = count != 0 && (psw & 8);
        for (int i = 0; i < (count < 0 ? -count : count); ++i) {
            const bool shifted = count < 0 ? (value & 1) : (value >> 7);
            value = static_cast<std::uint8_t>(count < 0 ? (value >> 1) | (carry << 7)
                                                       : (value << 1) | static_cast<unsigned>(carry));
            carry = shifted;
        }
        logic_byte(dest, value);
        psw = (psw & ~8u) | (carry ? 8u : 0u);
    }

    void rotate_byte(unsigned dest, int count) {
        const auto value = std::rotl(static_cast<std::uint8_t>(r[dest]), count);
        const bool carry = count > 0 ? (value & 1) != 0 : count < 0 && (value & 0x80);
        logic_byte(dest, value);
        psw = (psw & ~8u) | (carry ? 8u : 0u);
    }

    static unsigned word_sz(std::uint32_t value) {
        return (value == 0 ? 1u : 0u) | ((value >> 30) & 2u);
    }

    void rotate_word(unsigned dest, int count, bool through_carry) {
        auto value = r[dest];
        bool carry = count != 0 && (psw & 8);
        for (int i = 0; i < (count < 0 ? -count : count); ++i) {
            const bool shifted = count < 0 ? (value & 1) : (value >> 31);
            const auto incoming = std::uint32_t(through_carry ? carry : shifted);
            value = count < 0 ? (value >> 1) | (incoming << 31) : (value << 1) | incoming;
            carry = shifted;
        }
        r[dest] = value;
        psw = (psw & ~15u) | word_sz(value) | (carry ? 8u : 0u);
    }

    void or_word(unsigned dest, std::uint32_t source) {
        r[dest] |= source;
        psw = (psw & ~7u) | word_sz(r[dest]);
    }

    void multiply_signed_word(unsigned dest, std::uint32_t source) {
        const auto product = std::int64_t(static_cast<std::int32_t>(r[dest])) * static_cast<std::int32_t>(source);
        r[dest] = static_cast<std::uint32_t>(product);
        psw = (psw & ~7u) | word_sz(r[dest]) | ((static_cast<std::uint64_t>(product) >> 32) ? 4u : 0u);
    }

    void multiply_unsigned_half(unsigned dest, std::uint16_t source) {
        const auto product = std::uint32_t(static_cast<std::uint16_t>(r[dest])) * source;
        const auto value = static_cast<std::uint16_t>(product);
        set_half(dest, value);
        psw = (psw & ~7u) | half_sz(value) | ((product >> 16) ? 4u : 0u);
    }

    void multiply_unsigned_word(unsigned dest, std::uint32_t source) {
        const auto product = std::uint64_t(r[dest]) * source;
        r[dest] = static_cast<std::uint32_t>(product);
        psw = (psw & ~7u) | word_sz(r[dest]) | ((product >> 32) ? 4u : 0u);
    }

    static std::uint32_t reversed_word(std::uint32_t source) {
        return (source << 24) | ((source & 0xff00) << 8)
            | ((source >> 8) & 0xff00) | (source >> 24);
    }

    void reverse_word_bytes(unsigned dest, std::uint32_t source) {
        r[dest] = reversed_word(source);
    }

    void store_reversed_word(unsigned source, unsigned dest) {
        store_postincrement_word_value(reversed_word(r[source]), dest);
    }

    std::uint32_t read_word_postincrement(unsigned source) {
        const auto value = read32(r[source]);
        r[source] += 4;
        return value;
    }

    void exchange_word_at(unsigned source, std::uint32_t dest) {
        const auto value = read32(dest);
        const auto previous = r[source];
        r[source] = value;
        write32(dest, previous);
    }

    void and_word(unsigned dest, std::uint32_t source) {
        const auto value = (r[dest] &= source);
        psw = (psw & ~7u) | (value == 0 ? 1u : 0u) | ((value >> 30) & 2u);
    }

    void or_word_postincrement(unsigned source, unsigned dest) {
        const auto addr = r[dest];
        const auto value = read32(addr) | r[source];
        r[dest] += 4;
        write32(addr, value);
        psw = (psw & ~7u) | word_sz(value);
    }

    void remainder_unsigned_byte(unsigned dest, std::uint8_t divisor) {
        auto value = static_cast<std::uint8_t>(r[dest]);
        if (divisor) value %= divisor;
        r[dest] = (r[dest] & ~0xffu) | value;
        psw = (psw & ~7u) | (value == 0 ? 1u : 0u) | ((value >> 6) & 2u);
    }

    void and_word_at(std::uint32_t dest, std::uint32_t source) {
        const auto value = read32(dest) & source;
        write32(dest, value);
        psw = (psw & ~7u) | word_sz(value);
    }

    void not_word_postincrement(unsigned source, unsigned dest) {
        const auto value = ~r[source];
        store_postincrement_word_value(value, dest);
        psw = (psw & ~7u) | word_sz(value);
    }

    void not_word_at(std::uint32_t dest, std::uint32_t source) {
        const auto value = ~source;
        write32(dest, value);
        psw = (psw & ~7u) | word_sz(value);
    }

    void not_word(unsigned dest, std::uint32_t source) {
        const auto value = ~source;
        r[dest] = value;
        psw = (psw & ~7u) | (value == 0 ? 1u : 0u) | ((value >> 30) & 2u);
    }

    void divide_unsigned_half(unsigned dest, std::uint16_t divisor) {
        auto value = static_cast<std::uint16_t>(r[dest]);
        if (divisor) value /= divisor;
        set_half(dest, value);
        psw = (psw & ~7u) | half_sz(value);
    }

    void divide_unsigned_word(unsigned dest, std::uint32_t divisor) {
        if (divisor) r[dest] /= divisor;
        psw = (psw & ~7u) | word_sz(r[dest]);
    }

    void divide_word(unsigned dest, std::int32_t divisor) {
        const bool overflow = r[dest] == 0x80000000u && divisor == -1;
        if (divisor && !overflow)
            r[dest] = static_cast<std::int32_t>(r[dest]) / divisor;
        psw = (psw & ~7u) | word_sz(r[dest]) | (overflow ? 4u : 0u);
    }

    void divide_unsigned_extended(unsigned dest, std::uint32_t divisor) {
        const auto dividend = (std::uint64_t(r[dest + 1]) << 32) | r[dest];
        r[dest] = static_cast<std::uint32_t>(dividend / divisor);
        r[dest + 1] = static_cast<std::uint32_t>(dividend % divisor);
        psw = (psw & ~3u) | word_sz(r[dest]);
    }

    void xor_word(unsigned source, unsigned dest) {
        logic_xor_word(dest, r[source]);
    }

    void logic_xor_word(unsigned dest, std::uint32_t source) {
        const auto value = (r[dest] ^= source);
        psw = (psw & ~7u) | (value == 0 ? 1u : 0u) | ((value >> 30) & 2u);
    }

    void push_multiple(std::uint32_t mask) {
        if (mask >> 31) push32(psw);
        for (int i = 30; i >= 0; --i)
            if (mask & (1u << i)) push32(r[i]);
    }

    void pop_multiple(std::uint32_t mask) {
        for (unsigned i = 0; i < 31; ++i)
            if (mask & (1u << i)) r[i] = pop32();
        if (mask >> 31) write_psw((psw & 0xffff0000u) | (pop32() & 0xffffu));
    }

    bool poll_board_interrupt() {
        const auto clocks = 8ull * executed;
        if (clocks >= next_vblank) {
            irq_control[7] |= 1;
            next_vblank += frame_clocks;
        }
        if (clocks >= next_frame) {
            irq_control[7] |= 2;
            next_frame += frame_clocks;
        }
        for (unsigned i = 0; i < irq_deadline.size(); ++i) {
            if (irq_deadline[i] && clocks >= irq_deadline[i]) {
                irq_deadline[i] = 0;
                irq_control[7] |= 8u << i;
            }
        }
        const auto pending = irq_control[7] & ~irq_control[6];
        for (unsigned i = 0; i < 5; ++i)
            if (pending & (1u << i)) {
                const auto delivered = enter_maskable_interrupt(0x40 + irq_control[i]);
                if (delivered) {
                    ++board_irq_deliveries[i];
                    if (i == 0) update_scripted_inputs(board_irq_deliveries[0]);
                }
                return delivered;
            }
        return false;
    }

    // Deliver an already acknowledged board IRQ. Timing and arbitration belong
    // to the board scheduler; vector is the full CPU vector (e.g. 0x40).
    bool enter_maskable_interrupt(std::uint8_t vector) {
        if (!(psw & 0x40000u)) return false;
        const auto saved_psw = psw;
        write_psw((psw & ~0x2b070000u) | 0x90000000u);
        push32(saved_psw);
        push32(pc);
        pc = read32((pr[5] & ~0xfffu) + 4u * vector) & 0xffffffu;
        return true;
    }

    void return_from_exception(unsigned frame_size) {
        pc = pop32() & 0xffffff;
        const auto next_psw = pop32();
        r[31] += frame_size;
        write_psw(next_psw);
    }

    void write_psw(std::uint32_t next_psw) {
        const auto stack_bank = [](std::uint32_t status) {
            return (status & 0x10000000) ? 0u : 1u + ((status >> 24) & 3u);
        };
        if (stack_bank(psw) != stack_bank(next_psw)) {
            pr[stack_bank(psw)] = r[31];
            r[31] = pr[stack_bank(next_psw)];
        }
        psw = next_psw;
    }

    void store_predecrement_half(unsigned source, unsigned dest) {
        const auto value = static_cast<std::uint16_t>(r[source]);
        r[dest] -= 2;
        write16(r[dest], value);
    }

    void store_postincrement_half(unsigned source, unsigned dest) {
        const auto value = static_cast<std::uint16_t>(r[source]);
        const auto address = r[dest];
        r[dest] += 2;
        write16(address, value);
    }

    void search_bytes(std::uint32_t source, std::uint32_t length, std::uint8_t value) {
        std::uint32_t i = 0;
        while (i < length && read8(source + i) != value) ++i;
        r[27] = i;
        r[28] = source + i;
        psw = (psw & ~1u) | (i == length ? 1u : 0u);
    }

    void compare_half_strings(std::uint32_t a, unsigned na, std::uint32_t b, unsigned nb) {
        unsigned i = 0;
        bool greater = na > nb;
        const auto count = na < nb ? na : nb;
        for (; i < count; ++i) {
            const auto lhs = read16(a + 2 * i), rhs = read16(b + 2 * i);
            if (lhs != rhs) { greater = lhs > rhs; break; }
        }
        r[28] = na + 2 * i;
        r[27] = nb + 2 * i;
        psw = (psw & ~3u) | (greater ? 2u : 0u) | (i == count && na == nb ? 1u : 0u);
    }

    void skip_matching_halves(std::uint32_t source, std::uint32_t length, std::uint16_t value) {
        std::uint32_t i = 0;
        while (i < length && read16(source + i * 2) == value) ++i;
        r[27] = i;
        r[28] = source + i * 2;
        psw = (psw & ~1u) | (i == length ? 1u : 0u);
    }

    void move_half_string(std::uint32_t source, unsigned source_len,
                          std::uint32_t dest, unsigned dest_len, bool descending) {
        move_string<2>(source, source_len, dest, dest_len, descending);
    }

    void move_byte_string(std::uint32_t source, unsigned source_len,
                          std::uint32_t dest, unsigned dest_len, bool descending) {
        move_string<1>(source, source_len, dest, dest_len, descending);
    }

    void write16(std::uint32_t address, std::uint16_t value) {
        write8(address, static_cast<std::uint8_t>(value));
        write8(address + 1, static_cast<std::uint8_t>(value >> 8));
    }

    void copy_word_postincrement(unsigned source, unsigned dest) {
        const auto value = read32(r[source]);
        r[source] += 4;
        store_postincrement_word_value(value, dest);
    }

    // Opt-in provenance for object callback stops. Key by slot address so
    // writes to one object cannot be mistaken for writes to another.
    struct HandlerWrite { std::uint32_t pc, value; };
    bool practice_lock_health = false;

    void apply_practice_player_damage() {
        if (practice_lock_health) {
            switch (read32(r[31]) & 0xffffffu) {
            case 0x105333: case 0x1087d1: case 0x10b8af: case 0x10e6f3:
                return;
            }
        }
        write8(r[20] + 0x6c, static_cast<std::uint8_t>(r[0]));
    }

    bool practice_lock_magic = false;
    bool trace_handler_writes = false;
    std::unordered_map<std::uint32_t, HandlerWrite> handler_writes;

    void write32(std::uint32_t address, std::uint32_t value) {
        if (trace_handler_writes && address == r[20] + 2 &&
            address >= 0x200000 && address < 0x220000)
            handler_writes[address] = {pc, value};
        for (unsigned i = 0; i < 4; ++i)
            write8(address + i, static_cast<std::uint8_t>(value >> (8 * i)));
    }

    void store_postincrement_word(unsigned source, unsigned dest) {
        store_postincrement_word_value(r[source], dest);
    }

    void store_postincrement_word_value(std::uint32_t value, unsigned dest) {
        const auto address = r[dest];
        r[dest] += 4;
        write32(address, value);
    }

    void store_postincrement_byte(unsigned source, unsigned dest) {
        const auto value = static_cast<std::uint8_t>(r[source]);
        const auto address = r[dest]++;
        write8(address, value);
    }

    std::uint16_t read_half_postincrement(unsigned source) {
        const auto value = read16(r[source]);
        r[source] += 2;
        return value;
    }

    std::uint8_t read_byte_postincrement(unsigned source) {
        const auto value = read8(r[source]);
        ++r[source];
        return value;
    }

    void load_postincrement_byte(unsigned source, unsigned dest) {
        set_byte(dest, read_byte_postincrement(source));
    }

    void load_postincrement_zero_half(unsigned source, unsigned dest) {
        const auto value = read8(r[source]);
        ++r[source];
        set_half(dest, value);
    }

    void copy_byte_to_half_postincrement(unsigned source, unsigned dest) {
        const auto value = read8(r[source]);
        ++r[source];
        const auto address = r[dest];
        r[dest] += 2;
        write16(address, value);
    }

    void copy_postincrement(unsigned source, unsigned dest) {
        const auto value = read8(r[source]);
        ++r[source];
        write8(r[dest]++, value);
    }

private:
    std::uint8_t read_ppi(unsigned reg) const {
        const auto mode = ppi_latches[3];
        if (reg == 3) return mode;
        if (mode & 0x64) throw std::runtime_error("8255 handshake modes are not modeled");
        if (reg < 2) return (mode & (reg == 0 ? 0x10 : 0x02)) ? ppi_inputs[reg] : ppi_latches[reg];
        const unsigned mask = ((mode & 8) ? 0xf0 : 0) | ((mode & 1) ? 0x0f : 0);
        return (ppi_inputs[2] & mask) | (ppi_latches[2] & ~mask);
    }

    void write_ppi(unsigned reg, std::uint8_t value) {
        if (reg != 3) {
            ppi_latches[reg] = value;
        } else if (value & 0x80) {
            ppi_latches = {0, 0, 0, value};
        } else {
            const auto mask = 1u << ((value >> 1) & 7);
            ppi_latches[2] = (ppi_latches[2] & ~mask) | ((value & 1) ? mask : 0);
        }
    }

    template<unsigned Width>
    void move_string(std::uint32_t source, unsigned source_len,
                     std::uint32_t dest, unsigned dest_len, bool descending) {
        const auto count = std::min(source_len, dest_len);
        if (count > 0x100000) throw std::runtime_error("string transfer exceeds runtime limit");
        for (unsigned i = 0; i < count; ++i) {
            const auto offset = Width * (descending ? count - 1 - i : i);
            if constexpr (Width == 2) write16(dest + offset, read16(source + offset));
            else write8(dest + offset, read8(source + offset));
        }
        r[28] = source + Width * (descending ? source_len - count - 1 : count);
        r[27] = dest + Width * (descending ? dest_len - count - 1 : count);
    }

    // The upper palette aperture rearranges the low bit of each RGB555 channel.
    static constexpr std::uint16_t palette_repack(std::uint16_t word, bool to_bus) {
        unsigned result = word & 0x8000;
        for (unsigned i = 0; i < 3; ++i) {
            if (to_bus) {
                const auto channel = (word >> (5 * i)) & 31;
                result |= ((channel & 1) << (12 + i)) | ((channel >> 1) << (4 * i));
            } else {
                const auto low = (word >> (12 + i)) & 1;
                const auto high = (word >> (4 * i)) & 15;
                result |= ((high << 1) | low) << (5 * i);
            }
        }
        return static_cast<std::uint16_t>(result);
    }

    std::uint16_t palette_bus_word(std::uint32_t address, unsigned index) const {
        const auto value = palette_ram[index];
        return (address & 0x8000) ? palette_repack(value, true) : value;
    }

    void write_palette_byte(std::uint32_t address, std::uint8_t value) {
        const auto index = (address >> 1) & 0x3fff;
        const auto shift = 8 * (address & 1);
        const auto merge = [&](unsigned slot) {
            const auto old = palette_bus_word(address, slot);
            const auto word = static_cast<std::uint16_t>((old & ~(0xffu << shift)) | (unsigned(value) << shift));
            palette_ram[slot] = (address & 0x8000) ? palette_repack(word, false) : word;
        };
        merge(index);
        if ((mixer_regs[0x4e] & 0x80) || (mixer_regs[0x4f] & 0x08)) merge(index ^ 0x2000);
    }

    std::uint8_t read_eeprom_port() {
        // Writes complete immediately in this model; polling DO then reads ready.
        if (eeprom_allow_writes && (eeprom_command_bits == 0 || (eeprom_command_bits == 9 && ((eeprom_command >> 4) == 0x10 || (eeprom_command >> 4) == 0x13)) || ((eeprom_command >> 6) == 5 && eeprom_write_bits == 16))) return 0xff;
        if (eeprom_command_bits != 9 || (eeprom_command >> 6) != 6)
            throw EepromDataUnavailable{};
        bool data_out = false;
        if (eeprom_bit >= 0) {
            const auto word = ((eeprom_command & 63) + unsigned(eeprom_bit) / 16) & 63;
            const auto byte = 2 * word + (eeprom_bit % 16 < 8);
            data_out = (eeprom_seed[byte] >> (7 - (eeprom_bit % 8))) & 1;
        }
        const std::uint8_t sample = data_out ? 0xff : 0x7f;
        if (eeprom_first_sample == 0x100) eeprom_first_sample = sample;
        return sample;
    }

    std::span<const std::uint8_t> rom;
};

const char* run_reset(Machine& s);
