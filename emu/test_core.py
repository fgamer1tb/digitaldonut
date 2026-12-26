import struct
import unittest

from unicorn import UC_MODE_16
from unicorn.x86_const import UC_CPU_X86_PENTIUM3

from .core import (
    BIOS_RESET_VECTOR,
    CPU,
    CPUExecutionError,
    ExecutionLimitError,
    I2CDevice,
    IOPortAccessError,
    MCPX_BOOTROM_ALIAS_BASE,
    MCPX_BOOTROM_BASE,
    MCPX_BOOTROM_SIZE,
    Memory,
    MemoryAccessError,
    UnsupportedInstructionError,
    UnsupportedKernelExportError,
    UnicornCPU,
    XboxCore,
    XBEFormatError,
)


def _make_test_xbe(
    entry_point=0x10800,
    section_address=0x10800,
    section_flags=0x04,
    section_data=b"\x90\x90\x90\x90\xF4",
    section_virtual_size=0,
):
    image_base = 0x10000
    payload = bytearray(max(0x205, 0x200 + len(section_data)))
    payload[0:4] = b"XBEH"
    struct.pack_into("<I", payload, 0x104, image_base)
    struct.pack_into("<I", payload, 0x108, 0x194)
    struct.pack_into("<I", payload, 0x10C, 0x50000)
    struct.pack_into("<I", payload, 0x11C, 1)
    struct.pack_into("<I", payload, 0x120, image_base + 0x170)
    struct.pack_into("<I", payload, 0x128, entry_point ^ 0xA8FC57AB)
    struct.pack_into("<I", payload, 0x130, 0x1000)
    struct.pack_into("<I", payload, 0x158, 0x10900)
    struct.pack_into("<I", payload, 0x170, section_flags)
    struct.pack_into("<I", payload, 0x174, section_address)
    struct.pack_into(
        "<I",
        payload,
        0x178,
        max(8, len(section_data), section_virtual_size),
    )
    struct.pack_into("<I", payload, 0x17C, 0x200)
    struct.pack_into("<I", payload, 0x180, len(section_data))
    payload[0x200 : 0x200 + len(section_data)] = section_data
    return payload


class MemoryTests(unittest.TestCase):
    def test_reads_and_writes_little_endian_values(self):
        memory = Memory(16)
        memory.write_u32(4, 0x12345678)

        self.assertEqual(memory.read(4, 4), b"\x78\x56\x34\x12")
        self.assertEqual(memory.read_u32(4), 0x12345678)

    def test_rejects_access_outside_ram(self):
        memory = Memory(8)

        with self.assertRaises(MemoryAccessError):
            memory.read(7, 2)

        with self.assertRaises(MemoryAccessError):
            memory.write(-1, b"x")

    def test_pci_hole_reads_zero_and_discards_writes(self):
        memory = Memory(4096, pci_hole=True)
        address = 0x08FF0000

        self.assertTrue(memory.is_pci_hole_address(address))
        self.assertEqual(memory.read(address, 4), b"\x00" * 4)
        memory.write(address, b"\x78\x56\x34\x12")
        self.assertEqual(memory.read(address, 4), b"\x00" * 4)

    def test_mapped_rom_is_readable_but_not_writable(self):
        memory = Memory(4096)
        rom = b"\x90" * 32
        rom_base = (1 << 32) - len(rom)
        memory.map_rom(rom_base, rom)

        self.assertEqual(memory.read(rom_base, len(rom)), rom)
        with self.assertRaisesRegex(MemoryAccessError, "read-only"):
            memory.write(rom_base, b"\xF4")

    def test_bios_rom_is_aliased_into_real_mode_address_space(self):
        memory = Memory(4096)
        rom = bytes(range(32))
        rom_base = (1 << 32) - len(rom)
        memory.map_rom(rom_base, rom)

        self.assertEqual(memory.read(0x100000 - len(rom), len(rom)), rom)
        with self.assertRaisesRegex(MemoryAccessError, "alias is read-only"):
            memory.write(0x100000 - len(rom), b"\x00")

    def test_large_bios_alias_does_not_hide_low_ram(self):
        memory = Memory(2 * 1024 * 1024)
        rom = b"\xA5" * (1024 * 1024)
        rom_base = (1 << 32) - len(rom)
        memory.map_rom(rom_base, rom)

        self.assertEqual(memory.read(0x10000, 1), b"\x00")
        memory.write(0x10000, b"\x5A")
        self.assertEqual(memory.read(0x10000, 1), b"\x5A")
        self.assertEqual(memory.read(0xC0000, 1), b"\xA5")
        with self.assertRaisesRegex(MemoryAccessError, "alias is read-only"):
            memory.write(0xC0000, b"\x00")


class CpuTests(unittest.TestCase):
    def test_mcpx_bootrom_must_be_exactly_512_bytes(self):
        core = XboxCore(ram_size=4096)

        with self.assertRaisesRegex(ValueError, "exactly 512 bytes"):
            core.load_mcpx_bootrom(b"\x00" * (MCPX_BOOTROM_SIZE - 1))

        self.assertEqual(core.mcpx_bootrom_size, 0)

    def test_mcpx_bootrom_can_be_loaded_before_the_bios(self):
        core = XboxCore(ram_size=4096)
        bootrom = b"\x5A" * MCPX_BOOTROM_SIZE

        core.load_mcpx_bootrom(bootrom)
        self.assertFalse(core.memory.is_mapped(MCPX_BOOTROM_BASE))

        core.load_bios(b"\x33" * 4096)

        self.assertEqual(
            core.memory.read(MCPX_BOOTROM_BASE, MCPX_BOOTROM_SIZE),
            bootrom,
        )
        self.assertEqual(
            core.memory.read(MCPX_BOOTROM_ALIAS_BASE, MCPX_BOOTROM_SIZE),
            bootrom,
        )

    def test_small_bios_rejection_preserves_existing_mapping(self):
        core = XboxCore(ram_size=4096)
        bios = b"\x33" * 4096
        bootrom = b"\x5A" * MCPX_BOOTROM_SIZE
        core.load_bios(bios)
        core.load_mcpx_bootrom(bootrom)
        previous_base = core.bios_base

        with self.assertRaisesRegex(ValueError, "at least 512 bytes"):
            core.load_bios(b"\x90" * 16)

        self.assertEqual(core.bios_base, previous_base)
        self.assertEqual(core.bios_size, len(bios))
        self.assertEqual(
            core.memory.read(MCPX_BOOTROM_BASE, MCPX_BOOTROM_SIZE),
            bootrom,
        )

    def test_arithmetic_and_register_instructions(self):
        core = XboxCore(ram_size=4096)
        core.load_program(bytes.fromhex("B80500000005030000002D020000004048F4"))

        self.assertEqual(core.run(), 6)
        self.assertEqual(core.cpu.registers["EAX"], 6)

    def test_cpu_eflags_reports_zero_flag_after_equal_comparison(self):
        core = XboxCore(ram_size=4096)
        core.load_program(bytes.fromhex("B80100000083F801F4"))

        core.run()

        self.assertTrue(core.cpu.eflags & 0x40)

    def test_program_can_store_and_reload_a_value(self):
        core = XboxCore(ram_size=4096)
        program = bytes.fromhex(
            "B82A000000"  # MOV EAX, 42
            "A300010000"  # MOV [0x100], EAX
            "B800000000"  # MOV EAX, 0
            "A100010000"  # MOV EAX, [0x100]
            "F4"          # HLT
        )

        core.load_program(program)
        executed = core.run()

        self.assertEqual(executed, 5)
        self.assertTrue(core.cpu.halted)
        self.assertEqual(core.cpu.registers["EAX"], 42)
        self.assertEqual(core.memory.read_u32(0x100), 42)

    def test_unicorn_cpu_executes_modrm_instructions(self):
        core = XboxCore(ram_size=4096)
        core.load_program(bytes.fromhex("B82A00000031DB43F4"))

        self.assertEqual(
            core.cpu.engine.ctl_get_cpu_model(), UC_CPU_X86_PENTIUM3
        )
        self.assertEqual(core.run(), 4)
        self.assertEqual(core.cpu.registers["EAX"], 42)
        self.assertEqual(core.cpu.registers["EBX"], 1)

    def test_cpu_instructions_use_registered_io_port_handlers(self):
        core = XboxCore(ram_size=4096)
        port_state = {"value": 0}
        core.io_bus.register(
            0x42,
            read=lambda _port, _size: port_state["value"],
            write=lambda _port, _size, value: port_state.update(value=value),
        )
        core.load_program(bytes.fromhex("BA42000000B07BEE30C0ECF4"))

        self.assertEqual(core.run(), 6)
        self.assertEqual(port_state["value"], 0x7B)
        self.assertEqual(core.cpu.registers["EAX"] & 0xFF, 0x7B)

    def test_cpu_io_handlers_receive_dword_accesses(self):
        core = XboxCore(ram_size=4096)
        port_state = {"value": 0}
        core.io_bus.register(
            0x80,
            read=lambda _port, size: port_state["value"] if size == 4 else 0,
            write=lambda _port, size, value: port_state.update(
                value=value if size == 4 else 0
            ),
        )
        core.load_program(bytes.fromhex("BA80000000B834125678EF31C0EDF4"))

        self.assertEqual(core.run(), 6)
        self.assertEqual(port_state["value"], 0x78561234)
        self.assertEqual(core.cpu.registers["EAX"], 0x78561234)

    def test_unhandled_io_port_is_reported_instead_of_defaulted(self):
        core = XboxCore(ram_size=4096)
        core.load_program(bytes.fromhex("BA34120000ECF4"))

        with self.assertRaisesRegex(IOPortAccessError, "Unhandled IN.*0x1234"):
            core.run()

        core.cpu.reset(0)
        trace = core.cpu.trace()
        self.assertIn("Unhandled IN from I/O port 0x1234", trace[-1])

    def test_unhandled_io_output_is_reported(self):
        core = XboxCore(ram_size=4096)
        core.load_program(bytes.fromhex("BA34120000B07BEEF4"))

        with self.assertRaisesRegex(IOPortAccessError, "Unhandled OUT.*0x1234"):
            core.run()

    def test_pci_config_mechanism_reads_and_writes_registered_device(self):
        core = XboxCore(ram_size=4096)
        config = bytearray(256)
        config[0:4] = bytes.fromhex("34127856")
        core.pci.add_device(0, 2, 0, config)
        program = bytes.fromhex(
            "BAF80C0000"      # MOV EDX, 0xCF8
            "B804100080"      # MOV EAX, 0x80001004
            "EF"              # OUT DX, EAX (select config offset 4)
            "BAFC0C0000"      # MOV EDX, 0xCFC
            "B878563412"      # MOV EAX, 0x12345678
            "EF"              # OUT DX, EAX
            "BAF80C0000"      # MOV EDX, 0xCF8
            "B804100080"      # MOV EAX, 0x80001004
            "EF"              # OUT DX, EAX (reselect config offset 4)
            "BAFC0C0000"      # MOV EDX, 0xCFC
            "ED"              # IN EAX, DX
            "F4"              # HLT
        )
        core.load_program(program)

        self.assertEqual(core.run(), 12)
        self.assertEqual(core.cpu.registers["EAX"], 0x12345678)

    def test_pci_config_reads_all_ones_for_an_absent_device(self):
        core = XboxCore(ram_size=4096)
        program = bytes.fromhex(
            "BAF80C0000"      # MOV EDX, 0xCF8
            "B800180080"      # MOV EAX, 0x80001800
            "EF"              # OUT DX, EAX
            "BAFC0C0000"      # MOV EDX, 0xCFC
            "ED"              # IN EAX, DX
            "F4"              # HLT
        )
        core.load_program(program)

        self.assertEqual(core.run(), 6)
        self.assertEqual(core.cpu.registers["EAX"], 0xFFFFFFFF)

    def test_pci_config_address_reserved_bits_read_as_zero(self):
        core = XboxCore(ram_size=4096)
        program = bytes.fromhex(
            "BAF80C0000"      # MOV EDX, 0xCF8
            "B803080080"      # MOV EAX, 0x80000803
            "EF"              # OUT DX, EAX
            "ED"              # IN EAX, DX
            "F4"              # HLT
        )
        core.load_program(program)

        self.assertEqual(core.run(), 5)
        self.assertEqual(core.cpu.registers["EAX"], 0x80000800)

    def test_xbox_pci_chipset_identities(self):
        core = XboxCore(ram_size=4096)

        def read_config_dword(address):
            program = (
                bytes.fromhex("BAF80C0000B8")
                + address.to_bytes(4, "little")
                + bytes.fromhex("EFBAFC0C0000EDF4")
            )
            core.load_program(program)
            core.run()
            return core.cpu.registers["EAX"]

        expected = (
            (0x80000000, 0x02A510DE),
            (0x80000008, 0x060000A1),
            (0x80000800, 0x01B210DE),
            (0x80000808, 0x060100B2),
            (0x80000900, 0x01B410DE),
            (0x80000908, 0x0C0500B1),
            (0x80004800, 0x70108086),
            (0x80004808, 0x01018000),
        )
        for address, value in expected:
            with self.subTest(address=hex(address)):
                self.assertEqual(read_config_dword(address), value)

    def test_smbus_pci_bar1_exposes_xbox_io_region(self):
        core = XboxCore(ram_size=4096)
        program = bytes.fromhex(
            "BAF80C0000"      # MOV EDX, 0xCF8
            "B814090080"      # MOV EAX, 0x80000914 (SMBus BAR1)
            "EF"              # OUT DX, EAX
            "BAFC0C0000"      # MOV EDX, 0xCFC
            "ED"              # IN EAX, DX
            "F4"              # HLT
        )
        core.load_program(program)

        self.assertEqual(core.run(), 6)
        self.assertEqual(core.cpu.registers["EAX"], 0x0000C001)

    def test_smbus_pci_bar_reports_its_size_to_firmware(self):
        core = XboxCore(ram_size=4096)
        program = bytes.fromhex(
            "BAF80C0000"      # MOV EDX, 0xCF8
            "B814090080"      # Select the SMBus BAR1
            "EF"
            "BAFC0C0000"      # MOV EDX, 0xCFC
            "B8FFFFFFFF"      # Probe BAR sizing
            "EF"
            "ED"              # Read the BAR mask
            "A300010000"      # Save the probe result
            "B801C00000"      # Restore BAR1 to 0xC001
            "EF"
            "F4"
        )
        core.load_program(program)

        self.assertEqual(core.run(), 11)
        self.assertEqual(core.memory.read_u32(0x100), 0xFFFFFFE1)
        core.io_bus.write(0xCF8, 4, 0x80000914)
        self.assertEqual(core.io_bus.read(0xCFC, 4), 0x0000C001)

    def test_smbus_can_read_and_write_attached_eeprom(self):
        core = XboxCore(ram_size=4096)
        eeprom = I2CDevice(0x55, b"\xAA" * 256)
        core.smbus.add_device(0x55, eeprom)

        core.io_bus.write(core.smbus.ADDRESS + core.smbus.BASE_PORT, 1, 0xAA)
        core.io_bus.write(core.smbus.COMMAND + core.smbus.BASE_PORT, 1, 0x10)
        core.io_bus.write(core.smbus.DATA0 + core.smbus.BASE_PORT, 1, 0x42)
        core.io_bus.write(core.smbus.CONTROL + core.smbus.BASE_PORT, 1, 0x0A)

        self.assertEqual(eeprom.read_byte(0x10), 0x42)
        self.assertEqual(
            core.io_bus.read(core.smbus.STATUS + core.smbus.BASE_PORT, 1),
            core.smbus.STATUS_HOST_CYCLE,
        )

        core.io_bus.write(core.smbus.ADDRESS + core.smbus.BASE_PORT, 1, 0xAB)
        core.io_bus.write(core.smbus.COMMAND + core.smbus.BASE_PORT, 1, 0x10)
        core.io_bus.write(core.smbus.CONTROL + core.smbus.BASE_PORT, 1, 0x0A)

        self.assertEqual(
            core.io_bus.read(core.smbus.DATA0 + core.smbus.BASE_PORT, 1),
            0x42,
        )
        self.assertEqual(
            core.io_bus.read(core.smbus.STATUS + core.smbus.BASE_PORT, 1),
            core.smbus.STATUS_HOST_CYCLE,
        )

    def test_smbus_amd756_byte_data_register_layout(self):
        core = XboxCore(ram_size=4096)
        program = bytes.fromhex(
            "BA04C00000B0A8EE"  # Address the default EEPROM at 0x54
            "BA08C00000B010EE"  # Select EEPROM byte offset 0x10
            "BA06C00000B042EE"  # Set the byte-data payload
            "BA02C00000B00AEE"  # Start an AMD756 byte-data transaction
            "F4"
        )
        core.load_program(program)

        self.assertEqual(core.run(), 13)
        self.assertEqual(core.eeprom.read_byte(0x10), 0x42)
        self.assertEqual(
            core.io_bus.read(core.smbus.STATUS + core.smbus.BASE_PORT, 1),
            core.smbus.STATUS_HOST_CYCLE,
        )

    def test_smbus_masks_control_read_and_reports_abort(self):
        core = XboxCore(ram_size=4096)

        core.io_bus.write(core.smbus.CONTROL + core.smbus.BASE_PORT, 1, 0xE0)

        self.assertEqual(
            core.io_bus.read(core.smbus.CONTROL + core.smbus.BASE_PORT, 1),
            0,
        )
        self.assertEqual(
            core.io_bus.read(core.smbus.STATUS + core.smbus.BASE_PORT, 1),
            core.smbus.STATUS_ABORT,
        )

    def test_smbus_reports_unsupported_protocol(self):
        core = XboxCore(ram_size=4096)

        core.io_bus.write(core.smbus.CONTROL + core.smbus.BASE_PORT, 1, 0x09)

        self.assertEqual(
            core.io_bus.read(core.smbus.STATUS + core.smbus.BASE_PORT, 1),
            core.smbus.STATUS_PROTOCOL_ERROR,
        )

    def test_smbus_reports_missing_i2c_device(self):
        core = XboxCore(ram_size=4096)

        core.io_bus.write(core.smbus.ADDRESS + core.smbus.BASE_PORT, 1, 0xAA)
        core.io_bus.write(core.smbus.COMMAND + core.smbus.BASE_PORT, 1, 0x10)
        core.io_bus.write(core.smbus.CONTROL + core.smbus.BASE_PORT, 1, 0x0A)

        self.assertEqual(
            core.io_bus.read(core.smbus.STATUS + core.smbus.BASE_PORT, 1),
            core.smbus.STATUS_PROTOCOL_ERROR,
        )
        core.io_bus.write(core.smbus.STATUS + core.smbus.BASE_PORT, 1, 0x04)
        self.assertEqual(
            core.io_bus.read(core.smbus.STATUS + core.smbus.BASE_PORT, 1),
            0,
        )

    def test_xbox_core_has_default_256_byte_eeprom(self):
        core = XboxCore(ram_size=4096)

        self.assertEqual(core.eeprom.address, 0x54)
        self.assertEqual(len(core.save_eeprom()), 256)

    def test_load_and_save_eeprom_image(self):
        core = XboxCore(ram_size=4096)
        image = bytes(range(256))

        core.load_eeprom(image)

        self.assertEqual(core.save_eeprom(), image)

    def test_reset_preserves_eeprom_contents(self):
        core = XboxCore(ram_size=4096)
        core.load_eeprom(bytes([0x42] * 256))

        core.reset()

        self.assertEqual(core.save_eeprom(), bytes([0x42] * 256))

    def test_load_xbe_maps_section_and_decoded_entry_point(self):
        core = XboxCore(ram_size=256 * 1024)
        image_base = 0x10000
        virtual_address = 0x10800
        payload = _make_test_xbe()

        xbe = core.load_xbe(payload)

        self.assertEqual(xbe.image_base, image_base)
        self.assertEqual(xbe.entry_point, virtual_address)
        self.assertEqual(xbe.stack_address, core.memory.size & ~0xF)
        self.assertEqual(core.memory.read(virtual_address, 5), b"\x90\x90\x90\x90\xF4")
        self.assertEqual(core.memory.read(virtual_address + 5, 3), b"\x00" * 3)
        self.assertEqual(core.cpu.eip, virtual_address)
        core.memory.write_u32(0x10900, 0x80000001)
        core.memory.write_u32(0x10904, 0x80000002)
        core.memory.write_u32(0x10908, 0x12345678)
        core.memory.write_u32(0x1090C, 0)
        thunks = core.read_xbe_kernel_thunks()
        self.assertEqual(
            [thunk.ordinal for thunk in thunks],
            [1, 2, None],
        )
        core.memory.write_u32(0x10900, 0x80000033)
        core.memory.write_u32(0x10904, 0x800000FF)
        core.memory.write_u32(0x10908, 0)
        resolved = core.read_xbe_kernel_thunks()
        self.assertEqual(resolved[0].name, "InterlockedCompareExchange")
        self.assertIsNone(resolved[1].name)
        report = core.get_xbe_import_report()
        self.assertIn("InterlockedCompareExchange", report)
        self.assertIn("UNRESOLVED", report)
        self.assertEqual(
            [thunk.address for thunk in thunks],
            [0x10900, 0x10904, 0x10908],
        )
        core.reset()
        self.assertNotEqual(core.cpu.eip, virtual_address)
        self.assertEqual(core.cpu.registers["ESP"], 0)
        instructions = core.run_xbe()
        self.assertEqual(instructions, 5)
        self.assertEqual(core.cpu.eip, virtual_address + 5)
        self.assertEqual(core.cpu.registers["ESP"], xbe.stack_address)
        self.assertTrue(core.cpu.halted)

    def test_load_xbe_rejects_entry_outside_loaded_sections_without_writes(self):
        core = XboxCore(ram_size=256 * 1024)
        payload = _make_test_xbe(entry_point=0x11000)

        with self.assertRaisesRegex(
            XBEFormatError,
            "not inside an executable loaded section",
        ):
            core.load_xbe(payload)

        self.assertEqual(core.memory.read(0x10800, 8), b"\x00" * 8)
        self.assertIsNone(core.xbe)

    def test_load_xbe_rejects_sections_outside_installed_ram(self):
        core = XboxCore(ram_size=256 * 1024)
        payload = _make_test_xbe(
            entry_point=0x40000,
            section_address=0x40000,
        )

        with self.assertRaisesRegex(XBEFormatError, "does not fit in installed RAM"):
            core.load_xbe(payload)

        self.assertIsNone(core.xbe)

    def test_load_xbe_rejects_section_outside_declared_image_range(self):
        core = XboxCore(ram_size=256 * 1024)
        payload = _make_test_xbe()
        struct.pack_into("<I", payload, 0x10C, 0x800)

        with self.assertRaisesRegex(XBEFormatError, "exceeds the declared image range"):
            core.load_xbe(payload)

        self.assertEqual(core.memory.read(0x10800, 8), b"\x00" * 8)

    def test_load_xbe_requires_executable_entry_section(self):
        core = XboxCore(ram_size=256 * 1024)
        payload = _make_test_xbe(section_flags=0x02)

        with self.assertRaisesRegex(XBEFormatError, "executable loaded section"):
            core.load_xbe(payload)

        self.assertEqual(core.memory.read(0x10800, 8), b"\x00" * 8)

    def test_xbe_read_only_section_rejects_guest_write(self):
        core = XboxCore(ram_size=256 * 1024)
        code = bytes.fromhex("B82A000000A310080100F4")
        core.load_xbe(
            _make_test_xbe(section_data=code, section_virtual_size=0x20)
        )

        with self.assertRaisesRegex(CPUExecutionError, "CPU error"):
            core.run_xbe()

    def test_xbe_writable_section_allows_guest_write(self):
        core = XboxCore(ram_size=256 * 1024)
        code = bytes.fromhex("B82A000000A310080100F4")
        core.load_xbe(
            _make_test_xbe(
                section_flags=0x05,
                section_data=code,
                section_virtual_size=0x20,
            )
        )

        self.assertEqual(core.run_xbe(), 3)
        self.assertEqual(core.memory.read(0x10810, 4), b"\x2A\x00\x00\x00")

    def test_run_xbe_reports_unsupported_kernel_export_by_name(self):
        core = XboxCore(ram_size=256 * 1024)
        code = bytes.fromhex("FF1500090100F4")
        core.load_xbe(
            _make_test_xbe(section_data=code, section_virtual_size=16)
        )
        core.memory.write_u32(0x10900, 0x80000033)

        with self.assertRaisesRegex(
            UnsupportedKernelExportError,
            "ordinal 0x0033 \\(InterlockedCompareExchange\\)",
        ):
            core.run_xbe()

    def test_run_xbe_emulates_interlocked_decrement(self):
        core = XboxCore(ram_size=256 * 1024)
        code = bytes.fromhex("B920090100FF1500090100F4")
        xbe = core.load_xbe(
            _make_test_xbe(section_data=code, section_virtual_size=16)
        )
        core.memory.write_u32(0x10900, 0x80000034)
        core.memory.write_u32(0x10920, 0)

        instructions = core.run_xbe()

        self.assertEqual(instructions, 3)
        self.assertEqual(core.memory.read_u32(0x10920), 0xFFFFFFFF)
        self.assertEqual(core.cpu.registers["EAX"], 0xFFFFFFFF)
        self.assertEqual(core.cpu.registers["ESP"], xbe.stack_address)
        self.assertTrue(core.cpu.halted)

    def test_run_xbe_emulates_interlocked_increment(self):
        core = XboxCore(ram_size=256 * 1024)
        code = bytes.fromhex("B920090100FF1500090100F4")
        xbe = core.load_xbe(
            _make_test_xbe(section_data=code, section_virtual_size=16)
        )
        core.memory.write_u32(0x10900, 0x80000035)
        core.memory.write_u32(0x10920, 0xFFFFFFFF)

        instructions = core.run_xbe()

        self.assertEqual(instructions, 3)
        self.assertEqual(core.memory.read_u32(0x10920), 0)
        self.assertEqual(core.cpu.registers["EAX"], 0)
        self.assertEqual(core.cpu.registers["ESP"], xbe.stack_address)
        self.assertTrue(core.cpu.halted)

    def test_trace_xbe_starts_at_entry_point_and_initializes_stack(self):
        core = XboxCore(ram_size=256 * 1024)
        xbe = core.load_xbe(_make_test_xbe())
        core.reset()

        trace = core.trace_xbe()

        self.assertIn(f"{xbe.entry_point:08X}: 90", trace[0])
        self.assertEqual(trace[-1], "Trace stopped: CPU halted.")
        self.assertEqual(core.cpu.registers["ESP"], xbe.stack_address)

    def test_step_xbe_advances_one_instruction_and_reset_restarts(self):
        core = XboxCore(ram_size=256 * 1024)
        xbe = core.load_xbe(_make_test_xbe())
        core.reset()

        first_step = core.step_xbe()
        second_step = core.step_xbe()

        self.assertIn(f"{xbe.entry_point:08X}: 90", first_step[0])
        self.assertIn(f"{xbe.entry_point + 1:08X}: 90", second_step[0])
        self.assertEqual(core.cpu.eip, xbe.entry_point + 2)
        self.assertEqual(core.cpu.registers["ESP"], xbe.stack_address)

        core.reset()
        restarted_step = core.step_xbe()

        self.assertIn(f"{xbe.entry_point:08X}: 90", restarted_step[0])
        self.assertEqual(core.cpu.eip, xbe.entry_point + 1)

    def test_run_xbe_emulates_ke_get_current_irql_at_passive_level(self):
        core = XboxCore(ram_size=256 * 1024)
        code = bytes.fromhex("FF1500090100F4")
        xbe = core.load_xbe(
            _make_test_xbe(section_data=code, section_virtual_size=16)
        )
        core.memory.write_u32(0x10900, 0x80000067)

        instructions = core.run_xbe()

        self.assertEqual(instructions, 2)
        self.assertEqual(core.cpu.registers["EAX"], 0)
        self.assertEqual(core.cpu.registers["ESP"], xbe.stack_address)
        self.assertEqual(core.cpu.eip, xbe.entry_point + len(code))
        self.assertTrue(core.cpu.halted)

    def test_run_xbe_treats_ke_enter_critical_region_as_no_op(self):
        core = XboxCore(ram_size=256 * 1024)
        code = bytes.fromhex("B82A000000FF1500090100F4")
        xbe = core.load_xbe(
            _make_test_xbe(section_data=code, section_virtual_size=16)
        )
        core.memory.write_u32(0x10900, 0x80000065)

        instructions = core.run_xbe()

        self.assertEqual(instructions, 3)
        self.assertEqual(core.cpu.registers["EAX"], 42)
        self.assertEqual(core.cpu.registers["ESP"], xbe.stack_address)
        self.assertEqual(core.cpu.eip, xbe.entry_point + len(code))
        self.assertTrue(core.cpu.halted)

    def test_run_xbe_treats_ke_leave_critical_region_as_no_op(self):
        core = XboxCore(ram_size=256 * 1024)
        code = bytes.fromhex("B82A000000FF1500090100F4")
        xbe = core.load_xbe(
            _make_test_xbe(section_data=code, section_virtual_size=16)
        )
        core.memory.write_u32(0x10900, 0x8000007A)

        instructions = core.run_xbe()

        self.assertEqual(instructions, 3)
        self.assertEqual(core.cpu.registers["EAX"], 42)
        self.assertEqual(core.cpu.registers["ESP"], xbe.stack_address)
        self.assertEqual(core.cpu.eip, xbe.entry_point + len(code))
        self.assertTrue(core.cpu.halted)

    def test_run_xbe_reports_not_executing_a_dpc(self):
        core = XboxCore(ram_size=256 * 1024)
        code = bytes.fromhex("B82A000000FF1500090100F4")
        xbe = core.load_xbe(
            _make_test_xbe(section_data=code, section_virtual_size=16)
        )
        core.memory.write_u32(0x10900, 0x80000079)

        instructions = core.run_xbe()

        self.assertEqual(instructions, 3)
        self.assertEqual(core.cpu.registers["EAX"], 0)
        self.assertEqual(core.cpu.registers["ESP"], xbe.stack_address)
        self.assertEqual(core.cpu.eip, xbe.entry_point + len(code))
        self.assertTrue(core.cpu.halted)

    def test_run_xbe_reports_no_pending_thread_alert(self):
        core = XboxCore(ram_size=256 * 1024)
        code = bytes.fromhex("B82A0000006A00FF1500090100F4")
        xbe = core.load_xbe(
            _make_test_xbe(section_data=code, section_virtual_size=16)
        )
        core.memory.write_u32(0x10900, 0x8000009B)

        instructions = core.run_xbe()

        self.assertEqual(instructions, 4)
        self.assertEqual(core.cpu.registers["EAX"], 0)
        self.assertEqual(core.cpu.registers["ESP"], xbe.stack_address)
        self.assertEqual(core.cpu.eip, xbe.entry_point + len(code))
        self.assertTrue(core.cpu.halted)

    def test_run_xbe_keeps_instruction_limit_across_kernel_calls(self):
        core = XboxCore(ram_size=256 * 1024)
        code = bytes.fromhex("FF1500090100F4")
        core.load_xbe(
            _make_test_xbe(section_data=code, section_virtual_size=16)
        )
        core.memory.write_u32(0x10900, 0x80000067)

        with self.assertRaisesRegex(ExecutionLimitError, "within 1 instructions"):
            core.run_xbe(max_instructions=1)

    def test_load_xbe_rejects_section_overlapping_launch_stack(self):
        core = XboxCore(ram_size=256 * 1024)
        payload = _make_test_xbe(
            entry_point=0x3FFF0,
            section_address=0x3FFF0,
        )

        with self.assertRaisesRegex(XBEFormatError, "reserved launch stack"):
            core.load_xbe(payload)

    def test_run_xbe_requires_a_loaded_executable(self):
        core = XboxCore(ram_size=4096)

        with self.assertRaisesRegex(ValueError, "Load an XBE"):
            core.run_xbe()

    def test_load_xbe_rejects_invalid_signature(self):
        core = XboxCore(ram_size=256 * 1024)

        with self.assertRaisesRegex(XBEFormatError, "Invalid XBE signature"):
            core.load_xbe(b"\x00" * 0x150)

    def test_lpc_config_write_disables_mcpx_overlay_only(self):
        core = XboxCore(ram_size=2 * 1024 * 1024)
        bios = b"\x11" * 0x10000
        bootrom = b"\xCC" * MCPX_BOOTROM_SIZE
        core.load_bios(bios)
        core.load_mcpx_bootrom(bootrom)
        self.assertEqual(
            core.memory.read(MCPX_BOOTROM_BASE, MCPX_BOOTROM_SIZE),
            bootrom,
        )
        self.assertEqual(
            core.memory.read(MCPX_BOOTROM_ALIAS_BASE, MCPX_BOOTROM_SIZE),
            bootrom,
        )
        with self.assertRaisesRegex(MemoryAccessError, "MCPX boot ROM"):
            core.memory.write(MCPX_BOOTROM_BASE, b"\x00")
        program = bytes.fromhex(
            "A100FEFFFF"      # Read the overlay at its high physical mapping
            "A300010000"      # Preserve the physical-mapping value in RAM
            "A100FE0F00"      # Read the overlay through its real-mode alias
            "A304010000"      # Preserve the alias value in RAM
            "BAF80C0000"      # MOV EDX, 0xCF8
            "B880080080"      # Select LPC configuration offset 0x80
            "EF"              # OUT DX, EAX
            "BAFC0C0000"      # MOV EDX, 0xCFC
            "B802000000"      # Disable the MCPX boot-ROM overlay
            "EF"              # OUT DX, EAX
            "A100FEFFFF"      # Read the underlying BIOS at the high mapping
            "F4"              # HLT
        )
        core.load_program(program)

        self.assertEqual(core.run(), 12)
        self.assertTrue(core.memory._bios_rom_enabled)
        self.assertFalse(core.memory._mcpx_bootrom_enabled)
        self.assertTrue(core.memory.is_mapped(BIOS_RESET_VECTOR))
        self.assertEqual(core.memory.read_u32(0x100), 0xCCCCCCCC)
        self.assertEqual(core.memory.read_u32(0x104), 0xCCCCCCCC)
        self.assertEqual(core.cpu.registers["EAX"], 0x11111111)
        self.assertEqual(
            core.memory.read(MCPX_BOOTROM_BASE, MCPX_BOOTROM_SIZE),
            bios[-MCPX_BOOTROM_SIZE:],
        )

    def test_reset_restores_mcpx_overlay_and_lpc_configuration(self):
        core = XboxCore(ram_size=2 * 1024 * 1024)
        core.load_bios(b"\x90" * 0x10000)
        bootrom = b"\xCC" * MCPX_BOOTROM_SIZE
        core.load_mcpx_bootrom(bootrom)
        disable_program = bytes.fromhex(
            "BAF80C0000B880080080EFBAFC0C0000B802000000EFF4"
        )
        core.load_program(disable_program)
        core.run()
        self.assertFalse(core.memory._mcpx_bootrom_enabled)

        core.reset()

        self.assertTrue(core.memory._bios_rom_enabled)
        self.assertTrue(core.memory._mcpx_bootrom_enabled)
        self.assertTrue(core.memory.is_mapped(BIOS_RESET_VECTOR))
        self.assertEqual(
            core.memory.read(MCPX_BOOTROM_ALIAS_BASE, MCPX_BOOTROM_SIZE),
            bootrom,
        )
        read_config_program = bytes.fromhex(
            "BAF80C0000"      # MOV EDX, 0xCF8
            "B880080080"      # MOV EAX, 0x80000880
            "EF"              # OUT DX, EAX
            "BAFC0C0000"      # MOV EDX, 0xCFC
            "ED"              # IN EAX, DX
            "F4"              # HLT
        )
        core.load_program(read_config_program)

        core.run()

        self.assertEqual(core.cpu.registers["EAX"], 0)

    def test_instruction_limit_stops_an_infinite_jump(self):
        core = XboxCore(ram_size=4096)
        core.load_program(bytes.fromhex("EBFE"))  # JMP to itself

        with self.assertRaises(ExecutionLimitError):
            core.run(max_instructions=5)

    def test_unsupported_opcode_reports_its_address(self):
        memory = Memory(16)
        memory.write(0, b"\xCC")
        cpu = CPU(memory)

        with self.assertRaisesRegex(UnsupportedInstructionError, "0x00000000"):
            cpu.step()

    def test_trace_reports_opcodes_and_stops_at_unsupported_instruction(self):
        memory = Memory(16)
        memory.write(0, b"\x90\xCC")
        cpu = CPU(memory)

        trace = cpu.trace()

        self.assertIn("00000000: 90 NOP", trace[0])
        self.assertIn("00000001: CC ERROR:", trace[1])
        self.assertIn("Unsupported opcode 0xCC at 0x00000001", trace[1])
        self.assertEqual(len(trace), 2)

    def test_trace_reports_when_its_instruction_limit_is_reached(self):
        memory = Memory(16)
        memory.write(0, b"\x90\x90")
        cpu = CPU(memory)

        trace = cpu.trace(max_instructions=1)

        self.assertEqual(trace[-1], "Trace limit reached (1 instructions).")

    def test_bios_maps_at_reset_vector_and_cpu_fetches_from_rom(self):
        core = XboxCore(ram_size=4096)
        bios = bytearray(256)
        bios[-16] = 0x90

        reset_vector = core.load_bios(bios)

        self.assertEqual(reset_vector, BIOS_RESET_VECTOR)
        self.assertEqual(core.cpu.eip, BIOS_RESET_VECTOR)
        self.assertEqual(core.memory.read_u8(BIOS_RESET_VECTOR), 0x90)
        self.assertEqual(core.cpu.step(), "NOP")
        self.assertEqual(core.cpu.eip, BIOS_RESET_VECTOR + 1)

    def test_trace_reports_invalid_x86_instruction(self):
        core = XboxCore(ram_size=4096)
        core.load_program(b"\x0F\x0B")

        trace = core.cpu.trace()

        self.assertIn("00000000", trace[0])
        self.assertIn("0x0F", trace[0])
        self.assertIn("Invalid instruction", trace[0])

    def test_trace_starts_at_bios_reset_vector(self):
        core = XboxCore(ram_size=4096)
        bios = bytearray(32)
        bios[-16:-14] = b"\x90\xF4"
        core.load_bios(bios)

        trace = core.cpu.trace()

        self.assertIn(f"{BIOS_RESET_VECTOR:08X}: 90", trace[0])
        self.assertIn("Trace stopped: CPU halted.", trace[-1])

    def test_run_bios_executes_from_reset_vector_until_hlt(self):
        core = XboxCore(ram_size=4096)
        bios = bytearray(32)
        bios[-16] = 0xF4
        core.load_bios(bios)

        instructions = core.run_bios()

        self.assertEqual(instructions, 1)
        self.assertTrue(core._bios_cpu.halted)

    def test_run_bios_reports_instruction_limit(self):
        core = XboxCore(ram_size=4096)
        bios = bytearray(32)
        bios[-16:-14] = b"\xEB\xFE"
        core.load_bios(bios)

        with self.assertRaises(ExecutionLimitError):
            core.run_bios(max_instructions=4)

    def test_bios_single_step_preserves_cpu_position(self):
        core = XboxCore(ram_size=4096)
        bios = bytearray(32)
        bios[-16:-13] = b"\x90\x90\xF4"
        core.load_bios(bios)

        first_step = core.step_bios()
        eip, registers = core.get_bios_cpu_state()
        instructions = core.run_bios()

        self.assertIn("000FFFF0: 90", first_step[0])
        self.assertEqual(eip, 0xFFF1)
        self.assertEqual(registers["EAX"], 0)
        self.assertTrue("EFLAGS" in registers)
        self.assertEqual(instructions, 2)
        self.assertTrue(core._bios_cpu.halted)

    def test_real_mode_bios_trace_follows_far_jump(self):
        core = XboxCore(ram_size=4096)
        bios = bytearray(0x10000)
        bios[0] = 0xF4
        bios[-16:-11] = bytes.fromhex("EA000000F0")
        core.load_bios(bios)

        trace = core.trace_bios()

        self.assertIn("000FFFF0: EA 00 00 00 F0", trace[0])
        self.assertIn("000F0000: F4", trace[1])
        self.assertEqual(trace[-1], "Trace stopped: CPU halted.")

    def test_real_mode_bios_can_enter_protected_mode(self):
        core = XboxCore(ram_size=4096)
        bios = bytearray(0x10000)
        setup = bytes.fromhex(
            "B800F0"          # MOV AX, 0xF000
            "8ED8"            # MOV DS, AX
            "0F01160001"      # LGDT [0x0100]
            "0F20C0"          # MOV EAX, CR0
            "6683C801"        # OR EAX, 1
            "0F22C0"          # MOV CR0, EAX
            "66EA20000F000800"  # JMP far 0x08:0x000F0020
        )
        bios[: len(setup)] = setup
        protected_code = bytes.fromhex(
            "BAF80C0000"      # MOV EDX, 0xCF8
            "B800000080"      # MOV EAX, 0x80000000
            "EF"              # OUT DX, EAX
            "BAFC0C0000"      # MOV EDX, 0xCFC
            "ED"              # IN EAX, DX
            "F4"              # HLT
        )
        bios[0x20 : 0x20 + len(protected_code)] = protected_code
        bios[0x100:0x106] = bytes.fromhex("170010010F00")
        bios[0x110:0x128] = bytes.fromhex(
            "0000000000000000FFFF0000009ACF00FFFF00000092CF00"
        )
        bios[-16:-11] = bytes.fromhex("EA000000F0")
        core.load_bios(bios)

        trace = core.trace_bios()

        self.assertIn("000FFFF0: EA 00 00 00 F0", trace[0])
        self.assertIn("000F0014: 66 EA", trace[7])
        self.assertIn("000F0020: BA F8 0C 00 00", trace[8])
        self.assertEqual(core._bios_cpu.registers["EAX"], 0x02A510DE)
        self.assertEqual(trace[-1], "Trace stopped: CPU halted.")

    def test_real_mode_bios_can_probe_and_restore_smbus_pci_bar(self):
        core = XboxCore(ram_size=4096)
        bios = bytearray(0x10000)
        probe_code = bytes.fromhex(
            "BAF80C"                    # MOV DX, 0xCF8
            "66B814090080"              # MOV EAX, SMBus BAR1 address
            "66EF"                      # OUT DX, EAX
            "BAFC0C"                    # MOV DX, 0xCFC
            "66B8FFFFFFFF"              # Probe the BAR size
            "66EF"
            "66ED"                      # IN EAX, DX
            "66A30002"                  # Save the mask to RAM
            "66B801C00000"              # Restore BAR1 to 0xC001
            "66EF"
            "F4"
        )
        bios[0x100 : 0x100 + len(probe_code)] = probe_code
        bios[-16:-11] = bytes.fromhex("EA000100F0")
        core.load_bios(bios)

        io_trace = core.trace_bios_io(max_instructions=100)

        self.assertIn(
            "OUT32 0x0CF8 <- 0x80000914",
            "\n".join(io_trace),
        )
        self.assertIn(
            "IN32 0x0CFC -> 0xFFFFFFE1",
            "\n".join(io_trace),
        )
        self.assertTrue(io_trace[-1].startswith("HALT"))
        self.assertEqual(core.memory.read_u32(0x200), 0xFFFFFFE1)
        core.io_bus.write(0xCF8, 4, 0x80000914)
        self.assertEqual(core.io_bus.read(0xCFC, 4), 0x0000C001)

    def test_bios_io_trace_logs_unassigned_port_read_as_open_bus(self):
        core = XboxCore(ram_size=4096)
        bios = bytearray(0x10000)
        bios[0x100:0x105] = bytes.fromhex("BA3412ECF4")
        bios[-16:-11] = bytes.fromhex("EA000100F0")
        core.load_bios(bios)

        io_trace = core.trace_bios_io(max_instructions=100)

        self.assertTrue(
            any(
                "IN8 0x1234 UNASSIGNED -> 0xFF (open bus)" in line
                for line in io_trace
            )
        )
        self.assertTrue(
            any("EDX=00001234" in line for line in io_trace)
        )
        self.assertTrue(io_trace[-1].startswith("HALT"))

    def test_bios_io_trace_ignores_unassigned_port_writes(self):
        core = XboxCore(ram_size=4096)
        bios = bytearray(0x10000)
        bios[0x100:0x107] = bytes.fromhex("BA3412B07BEEF4")
        bios[-16:-11] = bytes.fromhex("EA000100F0")
        core.load_bios(bios)

        io_trace = core.trace_bios_io(max_instructions=100)

        self.assertTrue(
            any(
                "OUT8 0x1234 0x7B UNASSIGNED (write ignored)" in line
                for line in io_trace
            )
        )
        self.assertTrue(io_trace[-1].startswith("HALT"))

    def test_bios_io_trace_reports_bios_rom_write_details(self):
        core = XboxCore(ram_size=4096)
        bios = bytearray(0x10000)
        write_code = bytes.fromhex("66B8785634126766A300000F00F4")
        bios[0x100 : 0x100 + len(write_code)] = write_code
        bios[-16:-11] = bytes.fromhex("EA000100F0")
        core.load_bios(bios)

        io_trace = core.trace_bios_io(max_instructions=100)

        self.assertIn("Mapped BIOS ROM alias is read-only", io_trace[-1])
        self.assertIn("Write at 0x000F0000", io_trace[-1])
        self.assertIn("value 0x12345678", io_trace[-1])
        self.assertIn("instruction 0x000F0106", io_trace[-1])

    def test_cpu_trace_reports_unmapped_memory_access_address(self):
        memory = Memory(4096)
        memory.write(0x100, bytes.fromhex("A10020F4"))
        cpu = UnicornCPU(memory, mode=UC_MODE_16)
        cpu.reset(entry_point=0x100)

        trace = cpu.trace(max_instructions=100)

        self.assertIn("Unmapped memory read at 0x00002000", trace[-1])
        self.assertIn("instruction 0x00000100", trace[-1])

    def test_cpu_trace_reports_unmapped_write_value_and_opcode(self):
        memory = Memory(4096)
        memory.write(0x100, bytes.fromhex("B83412A30020F4"))
        cpu = UnicornCPU(memory, mode=UC_MODE_16)
        cpu.reset(entry_point=0x100)

        trace = cpu.trace(max_instructions=100)

        self.assertIn("Unmapped memory write at 0x00002000", trace[-1])
        self.assertIn("value 0x1234", trace[-1])
        self.assertIn("instruction 0x00000103 (bytes A3 00 20)", trace[-1])

    def test_bios_io_trace_discards_unassigned_pci_memory_writes(self):
        core = XboxCore(ram_size=4096)
        bios = bytearray(0x10000)
        write_code = bytes.fromhex("6766C7050000FF0878563412F4")
        bios[0x100 : 0x100 + len(write_code)] = write_code
        bios[-16:-11] = bytes.fromhex("EA000100F0")
        core.load_bios(bios)

        io_trace = core.trace_bios_io(max_instructions=100)

        self.assertTrue(io_trace[-1].startswith("HALT"))
        self.assertTrue(
            any(
                "MEM WRITE 0x08FF0000" in line
                and "to unassigned PCI space" in line
                for line in io_trace
            )
        )
        self.assertEqual(core.memory.read(0x08FF0000, 4), b"\x00" * 4)

    def test_bios_io_trace_includes_context_when_instruction_limit_is_reached(self):
        core = XboxCore(ram_size=4096)
        bios = bytearray(0x10000)
        bios[0x100:0x102] = bytes.fromhex("EBFE")
        bios[-16:-11] = bytes.fromhex("EA000100F0")
        core.load_bios(bios)

        io_trace = core.trace_bios_io(max_instructions=6)

        self.assertTrue(io_trace[-1].startswith("STOP EIP="))
        self.assertTrue(
            any(
                line.startswith("  000F0100:")
                for line in io_trace
            )
        )
        self.assertTrue(
            any(
                line.startswith(
                    "Recent CPU registers before the instruction limit"
                )
                for line in io_trace
            )
        )

    def test_reset_returns_to_loaded_bios_vector(self):
        core = XboxCore(ram_size=4096)
        core.load_bios(b"\x90" * 32)
        core.cpu.registers["EAX"] = 42

        core.reset()

        self.assertEqual(core.cpu.eip, BIOS_RESET_VECTOR)
        self.assertEqual(core.cpu.registers["EAX"], 0)

    def test_bios_must_cover_the_reset_vector(self):
        core = XboxCore(ram_size=4096)

        with self.assertRaisesRegex(ValueError, "at least 16 bytes"):
            core.load_bios(b"\x00" * 15)

        self.assertEqual(core.cpu.eip, 0)

    def test_reset_clears_registers_but_preserves_ram(self):
        core = XboxCore(ram_size=4096)
        core.memory.write_u32(0x100, 42)
        core.cpu.registers["EAX"] = 99
        core.cpu.halted = True

        core.reset()

        self.assertEqual(core.cpu.registers["EAX"], 0)
        self.assertFalse(core.cpu.halted)
        self.assertEqual(core.memory.read_u32(0x100), 42)


if __name__ == "__main__":
    unittest.main()
