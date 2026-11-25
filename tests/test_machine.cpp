#include "machine.h"
#include <cassert>
#include <vector>

int main() {
    const std::vector<std::uint8_t> rom(0x200000);
    Machine machine(rom);

    // The two apertures alias the same RGB555 word. Test both directions
    // through byte writes, including bit 15 and all three channel LSBs.
    machine.write16(0x600000, 0x8421);
    assert(machine.read16(0x648000) == 0xf000);
    machine.write16(0x608000, 0x7fff);
    assert(machine.read16(0x620000) == 0x7fff);
    machine.write8(0x61004e, 0x80);
    machine.write16(0x600004, 0x1234);
    assert(machine.read16(0x604004) == 0x1234);

    machine.write32(0x200000, 0x04030201);
    machine.move_byte_string(0x200000, 3, 0x200001, 3, true);
    assert(machine.read32(0x200000) == 0x03020101);
    assert(machine.r[28] == 0x1fffff && machine.r[27] == 0x200000);
    machine.move_half_string(0x200000, 2, 0x310000, 3, false);
    assert(machine.read32(0x330000) == 0x03020101);
    assert(machine.r[28] == 0x200004 && machine.r[27] == 0x310004);
}
