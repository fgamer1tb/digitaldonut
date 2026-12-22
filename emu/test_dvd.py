import struct
import tempfile
import unittest
from pathlib import Path

from .core import XboxCore
from .dvd import XboxDVDImage


def _make_test_dvd(path, xbe=b"XBEHtest", partition_offset=0):
    image = bytearray(
        partition_offset + 36 * XboxDVDImage.SECTOR_SIZE
    )
    descriptor_offset = partition_offset + (
        XboxDVDImage.VOLUME_DESCRIPTOR_SECTOR * XboxDVDImage.SECTOR_SIZE
    )
    image[
        descriptor_offset : descriptor_offset + len(XboxDVDImage.VOLUME_MAGIC)
    ] = XboxDVDImage.VOLUME_MAGIC
    struct.pack_into("<II", image, descriptor_offset + 20, 33, 28)

    directory_offset = partition_offset + 33 * XboxDVDImage.SECTOR_SIZE
    filename = b"default.xbe"
    struct.pack_into(
        "<HHIIBB",
        image,
        directory_offset,
        0,
        0,
        34,
        len(xbe),
        0,
        len(filename),
    )
    image[directory_offset + 14 : directory_offset + 14 + len(filename)] = (
        filename
    )
    file_offset = partition_offset + 34 * XboxDVDImage.SECTOR_SIZE
    image[file_offset : file_offset + len(xbe)] = xbe
    path.write_bytes(image)


def _issue_packet(core, packet):
    core.io_bus.write(0x1F4, 1, 0x00)
    core.io_bus.write(0x1F5, 1, 0x08)
    core.io_bus.write(0x1F7, 1, 0xA0)
    for offset in range(0, 12, 2):
        core.io_bus.write(
            0x1F0,
            2,
            int.from_bytes(packet[offset : offset + 2], "little"),
        )


def _read_data(core, length):
    return b"".join(
        core.io_bus.read(0x1F0, 2).to_bytes(2, "little")
        for _ in range(length // 2)
    )


def _out_byte_instruction(port, value):
    return (
        b"\xBA"
        + port.to_bytes(2, "little")
        + b"\xB0"
        + bytes((value,))
        + b"\xEE"
    )


def _out_word_instruction(port, value):
    return (
        b"\xBA"
        + port.to_bytes(2, "little")
        + b"\xB8"
        + value.to_bytes(2, "little")
        + b"\xEF"
    )


def _packet_start_instructions():
    code = bytearray()
    code.extend(_out_byte_instruction(0x1F4, 0))
    code.extend(_out_byte_instruction(0x1F5, 8))
    code.extend(_out_byte_instruction(0x1F7, 0xA0))
    return code


def _packet_instructions(packet):
    code = _packet_start_instructions()
    for offset in range(0, 12, 2):
        code.extend(
            _out_word_instruction(
                0x1F0,
                int.from_bytes(packet[offset : offset + 2], "little"),
            )
        )
    return code


def _read10_using_sector_from_memory(address):
    code = _packet_start_instructions()
    code.extend(_out_word_instruction(0x1F0, 0x0028))
    code.extend(_out_word_instruction(0x1F0, 0))
    code.extend(b"\xA1" + address.to_bytes(2, "little"))
    code.extend(b"\xC1\xE0\x08")
    code.extend(b"\xBA\xF0\x01\xEF")
    code.extend(_out_word_instruction(0x1F0, 0))
    code.extend(_out_word_instruction(0x1F0, 1))
    code.extend(_out_word_instruction(0x1F0, 0))
    return code


def _read_sector_into(address):
    return (
        b"\xBA\xF0\x01\xBF"
        + address.to_bytes(2, "little")
        + b"\xED\xAB" * (XboxDVDImage.SECTOR_SIZE // 2)
    )


class XboxDVDImageTests(unittest.TestCase):
    def test_reads_file_from_xdvdfs_directory(self):
        expected = b"XBEHhomebrew"
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "disc.iso"
            _make_test_dvd(path, expected)

            with XboxDVDImage(path) as image:
                self.assertEqual(image.read_file("DEFAULT.XBE"), expected)
                self.assertEqual(
                    image.read_sectors(34, 1)[: len(expected)],
                    expected,
                )

    def test_rejects_image_without_xdvdfs_volume_descriptor(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "invalid.iso"
            path.write_bytes(b"\x00" * (34 * XboxDVDImage.SECTOR_SIZE))

            with self.assertRaisesRegex(ValueError, "No XDVDFS"):
                XboxDVDImage(path)

    def test_finds_xdvdfs_after_a_partition_offset(self):
        partition_offset = XboxDVDImage.PARTITION_OFFSETS[-2]
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "partitioned.iso"
            _make_test_dvd(path, partition_offset=partition_offset)

            with XboxDVDImage(path) as image:
                self.assertEqual(image.partition_offset, partition_offset)
                self.assertEqual(image.read_file("default.xbe"), b"XBEHtest")

    def test_rejects_file_extent_outside_dvd_image(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "truncated.iso"
            _make_test_dvd(path)
            image = bytearray(path.read_bytes())
            directory_offset = 33 * XboxDVDImage.SECTOR_SIZE
            struct.pack_into("<I", image, directory_offset + 4, 1000)
            path.write_bytes(image)

            with XboxDVDImage(path) as dvd:
                with self.assertRaisesRegex(ValueError, "XDVDFS file"):
                    dvd.read_file("default.xbe")

    def test_atapi_reads_capacity_and_dvd_sectors(self):
        expected = b"XBEHbootable"
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "disc.iso"
            _make_test_dvd(path, expected)
            core = XboxCore(ram_size=4096)
            try:
                core.load_dvd_image(path)
                core.reset()

                capacity = b"\x25" + b"\x00" * 11
                _issue_packet(core, capacity)
                self.assertEqual(
                    _read_data(core, 8),
                    (35).to_bytes(4, "big")
                    + XboxDVDImage.SECTOR_SIZE.to_bytes(4, "big"),
                )

                read_xbe_sector = bytearray(12)
                read_xbe_sector[0] = 0x28
                read_xbe_sector[2:6] = (34).to_bytes(4, "big")
                read_xbe_sector[7:9] = (1).to_bytes(2, "big")
                _issue_packet(core, read_xbe_sector)
                sector = _read_data(core, XboxDVDImage.SECTOR_SIZE)
                self.assertEqual(sector[: len(expected)], expected)
            finally:
                core.close()

    def test_atapi_reports_no_media_through_request_sense(self):
        core = XboxCore(ram_size=4096)
        self.addCleanup(core.close)

        _issue_packet(core, b"\x00" + b"\x00" * 11)
        self.assertEqual(core.io_bus.read(0x1F7, 1), 0x51)

        request_sense = bytearray(12)
        request_sense[0] = 0x03
        request_sense[4] = 18
        _issue_packet(core, request_sense)
        sense = _read_data(core, 18)
        self.assertEqual(sense[2], 0x02)
        self.assertEqual(sense[12], 0x3A)

    def test_atapi_identifies_as_a_dvd_device(self):
        core = XboxCore(ram_size=4096)

        core.io_bus.write(0x1F7, 1, 0xA1)
        identify = _read_data(core, 512)
        self.assertEqual(int.from_bytes(identify[:2], "little"), 0x8580)
        model = b"".join(
            identify[index + 1 : index + 2] + identify[index : index + 1]
            for index in range(54, 94, 2)
        )
        self.assertIn(b"DVD-ROM", model)

        inquiry = bytearray(12)
        inquiry[0] = 0x12
        inquiry[4] = 36
        _issue_packet(core, inquiry)
        response = _read_data(core, 36)
        self.assertEqual(response[0], 0x05)
        self.assertIn(b"DVD-ROM", response)

    def test_16_bit_bios_reads_capacity_and_sector_from_dvd(self):
        expected_xbe = b"XBEHbootable"
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "disc.iso"
            _make_test_dvd(path, expected_xbe)

            bios_code = bytearray(b"\x31\xC0\x8E\xD8")
            bios_code.extend(_packet_instructions(b"\x25" + b"\x00" * 11))
            bios_code.extend(
                b"\xBA\xF0\x01"
                + b"".join(
                    b"\xED\xA3" + (0x2000 + index * 2).to_bytes(2, "little")
                    for index in range(4)
                )
            )
            read_xbe_sector = bytearray(12)
            read_xbe_sector[0] = 0x28
            read_xbe_sector[2:6] = (34).to_bytes(4, "big")
            read_xbe_sector[7:9] = (1).to_bytes(2, "big")
            bios_code.extend(_packet_instructions(read_xbe_sector))
            bios_code.extend(b"\xBA\xF0\x01\xED\xA3\x08\x20\xF4")

            bios = bytearray(0x10000)
            bios[0x100 : 0x100 + len(bios_code)] = bios_code
            bios[-16:-11] = bytes.fromhex("EA000100F0")

            core = XboxCore(ram_size=64 * 1024)
            try:
                core.load_dvd_image(path)
                core.load_bios(bios)
                instructions = core.run_bios(max_instructions=1000)

                self.assertTrue(core._bios_cpu.halted)
                self.assertLess(instructions, 1000)
                self.assertEqual(
                    core.memory.read(0x2000, 10),
                    b"\x00\x00\x00\x23\x00\x00\x08\x00XB",
                )
            finally:
                core.close()

    def test_16_bit_bios_walks_xdvdfs_and_reads_default_xbe(self):
        expected_xbe = b"XBEHbootable"
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "disc.iso"
            _make_test_dvd(path, expected_xbe)

            bios_code = bytearray(b"\x31\xC0\x8E\xD8\x8E\xC0")
            descriptor_read = bytearray(12)
            descriptor_read[0] = 0x28
            descriptor_read[5] = 32
            descriptor_read[8] = 1
            bios_code.extend(_packet_instructions(descriptor_read))
            bios_code.extend(_read_sector_into(0x2000))
            bios_code.extend(_read10_using_sector_from_memory(0x2014))
            bios_code.extend(_read_sector_into(0x2800))
            bios_code.extend(_read10_using_sector_from_memory(0x2804))
            bios_code.extend(_read_sector_into(0x3000))
            bios_code.append(0xF4)

            bios = bytearray(0x10000)
            bios[0x100 : 0x100 + len(bios_code)] = bios_code
            bios[-16:-11] = bytes.fromhex("EA000100F0")

            core = XboxCore(ram_size=64 * 1024)
            try:
                core.load_dvd_image(path)
                core.load_bios(bios)
                instructions = core.run_bios(max_instructions=10000)

                self.assertTrue(core._bios_cpu.halted)
                self.assertLess(instructions, 10000)
                self.assertEqual(
                    core.memory.read(0x2000, len(XboxDVDImage.VOLUME_MAGIC)),
                    XboxDVDImage.VOLUME_MAGIC,
                )
                self.assertEqual(core.memory.read_u32(0x2014), 33)
                self.assertEqual(core.memory.read_u32(0x2804), 34)
                self.assertEqual(
                    core.memory.read(0x280E, len(b"default.xbe")),
                    b"default.xbe",
                )
                self.assertEqual(
                    core.memory.read(0x3000, len(expected_xbe)),
                    expected_xbe,
                )
            finally:
                core.close()


if __name__ == "__main__":
    unittest.main()
