#include "machine.h"
#include <algorithm>
#include "v25_startup.h"
#include <array>
#include <exception>
#include <iostream>
#include <fstream>
#include <vector>
#include <string_view>

int main(int argc, char** argv) {
    const bool check = argc == 2 && std::string_view(argv[1]) == "--check";
    const bool custom_seed = argc == 3 && std::string_view(argv[1]) == "--eeprom";
    if (argc != 1 && !check && !custom_seed) {
        std::cerr << "Usage: ga2_boot [--check | --eeprom <128-byte RAM dump>]\n";
        return 2;
    }
    std::uint32_t pc = 0xfffff0;
    try {
        std::vector<std::uint8_t> image(0x200000);
        std::ifstream file("build/program.bin", std::ios::binary);
        if (!file.read(reinterpret_cast<char*>(image.data()), image.size()) ||
            file.peek() != std::ifstream::traits_type::eof())
            throw std::runtime_error("expected build/program.bin; run make from the repository root");
        Machine machine(image);
        v25_startup(machine);
        if (custom_seed) {
            std::ifstream seed(argv[2], std::ios::binary);
            if (!seed.read(reinterpret_cast<char*>(machine.eeprom_seed.data()), machine.eeprom_seed.size()) ||
                seed.peek() != std::ifstream::traits_type::eof())
                throw std::runtime_error("EEPROM seed must be exactly 128 bytes");
        }
        if (check) {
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
                      std::string_view(reason) != "opcode 0xdc")) {
            std::cerr << "Reset smoke check failed\n";
            return 1;
        }
    } catch (const std::exception& error) {
        std::cerr << "Runtime failure at 0x" << std::hex << pc << ": " << error.what() << '\n';
        return 1;
    }
}
