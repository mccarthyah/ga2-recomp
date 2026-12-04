#pragma once
#include "machine.h"
#include <fstream>
#include <string>
#include <string_view>
#include <type_traits>

namespace ga2_checkpoint {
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

inline void checkpoint(Machine& m, unsigned& frame, const char* path, bool load) {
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

} // namespace ga2_checkpoint
