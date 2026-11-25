#pragma once
#include <array>
#include <cstdint>
#include <span>
#include <stdexcept>

struct Machine {
    explicit Machine(std::span<const std::uint8_t> program) : rom(program) {
        if (rom.size() != 0x200000)
            throw std::runtime_error("expected a 2 MiB program image");
        pr[7] = 0x70;     // SYCW
        pr[8] = 0xe000;   // TKCW
        pr[15] = 0xf002;  // PSW2
    }

    std::array<std::uint32_t, 32> r{};
    std::array<std::uint32_t, 29> pr{};
    std::array<std::uint8_t, 0x10000> work_ram{};
    std::array<std::uint8_t, 0x2000> sound_shared{};
    std::array<std::uint8_t, 16> io_latches{};
    std::array<std::uint8_t, 4> ppi_latches{};
    std::uint32_t sound_irq_requests = 0;
    std::array<std::uint8_t, 16> irq_control{};
    std::uint32_t psw = 0x10000000;
    std::uint32_t pc = 0xfffff0;
    std::uint32_t executed = 0;
    std::uint32_t budget = 500000;
    std::uint32_t unmapped_writes = 0;

    std::uint8_t read8(std::uint32_t address) const {
        address &= 0xffffff;
        if (address < 0x200000) return rom[address];
        if (address >= 0xf00000) return rom[address - 0xf00000];
        if (address < 0x300000) return work_ram[address & 0xffff];
        if ((address >> 20) == 7) return sound_shared[address & 0x1fff];
        throw std::runtime_error("unmodeled program-bus read");
    }

    void write8(std::uint32_t address, std::uint8_t value) {
        address &= 0xffffff;
        if (address >= 0x200000 && address < 0x300000) {
            work_ram[address & 0xffff] = value;
        } else if ((address >> 20) == 7) {
            sound_shared[address & 0x1fff] = value;
        } else if ((address & 0xf00060) == 0xc00000) {
            if (!(address & 1)) io_latches[(address >> 1) & 15] = value;
        } else if ((address & 0xf00078) == 0xc00060) {
            if (!(address & 1)) ppi_latches[(address >> 1) & 3] = value;
        } else if (address >= 0xd00000 && address < 0xd80000) {
            const auto reg = address & 15;
            if (reg >= 12) ++sound_irq_requests;
            else if (reg == 7) irq_control[reg] &= value;
            else irq_control[reg] = value;
        } else if (address >= 0xe00000 && address < 0xf00000) {
            ++unmapped_writes; // System 32 leaves this range unmapped.
        } else {
            throw std::runtime_error("unmodeled program-bus write");
        }
    }

    std::uint32_t read32(std::uint32_t address) const {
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

    void xor_word(unsigned source, unsigned dest) {
        const auto value = (r[dest] ^= r[source]);
        psw = (psw & ~7u) | (value == 0 ? 1u : 0u) | ((value >> 30) & 2u);
    }

    void return_from_exception(unsigned frame_size) {
        pc = pop32() & 0xffffff;
        const auto next_psw = pop32();
        r[31] += frame_size;
        const auto stack_bank = [](std::uint32_t status) {
            return (status & 0x10000000) ? 0u : 1u + ((status >> 24) & 3u);
        };
        if (stack_bank(psw) != stack_bank(next_psw)) {
            pr[stack_bank(psw)] = r[31];
            r[31] = pr[stack_bank(next_psw)];
        }
        psw = next_psw;
    }

    void write32(std::uint32_t address, std::uint32_t value) {
        for (unsigned i = 0; i < 4; ++i)
            write8(address + i, static_cast<std::uint8_t>(value >> (8 * i)));
    }

    void store_postincrement_word(unsigned source, unsigned dest) {
        const auto value = r[source];
        const auto address = r[dest];
        r[dest] += 4;
        write32(address, value);
    }

    void copy_postincrement(unsigned source, unsigned dest) {
        const auto value = read8(r[source]);
        ++r[source];
        write8(r[dest]++, value);
    }

private:
    std::span<const std::uint8_t> rom;
};

const char* run_reset(Machine& s);
