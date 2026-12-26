"""Pentium III-class x86 engine, memory, and port-I/O prototype."""

import struct

if __package__:
    from .dvd import XboxDVDImage
else:
    from dvd import XboxDVDImage

from unicorn import (
    Uc,
    UcError,
    UC_ARCH_X86,
    UC_HOOK_CODE,
    UC_HOOK_INSN,
    UC_HOOK_MEM_READ,
    UC_HOOK_MEM_READ_UNMAPPED,
    UC_HOOK_MEM_WRITE,
    UC_HOOK_MEM_WRITE_UNMAPPED,
    UC_MODE_16,
    UC_MODE_32,
    UC_MEM_READ_UNMAPPED,
    UC_MEM_WRITE_UNMAPPED,
    UC_PROT_ALL,
    UC_PROT_EXEC,
    UC_PROT_READ,
    UC_PROT_WRITE,
)
from unicorn.x86_const import (
    UC_CPU_X86_PENTIUM3,
    UC_X86_REG_CR0,
    UC_X86_REG_CS,
    UC_X86_REG_DS,
    UC_X86_REG_EAX,
    UC_X86_REG_EBP,
    UC_X86_REG_EBX,
    UC_X86_REG_ECX,
    UC_X86_REG_EDI,
    UC_X86_REG_EDX,
    UC_X86_REG_EFLAGS,
    UC_X86_REG_ES,
    UC_X86_REG_FS,
    UC_X86_REG_GS,
    UC_X86_REG_EIP,
    UC_X86_INS_IN,
    UC_X86_INS_OUT,
    UC_X86_REG_ESI,
    UC_X86_REG_ESP,
    UC_X86_REG_SS,
)


RAM_SIZE = 64 * 1024 * 1024
ADDRESS_SPACE_SIZE = 1 << 32
BIOS_RESET_VECTOR = ADDRESS_SPACE_SIZE - 16
MAX_BIOS_SIZE = 16 * 1024 * 1024
MCPX_BOOTROM_SIZE = 512
DEFAULT_XBE_STACK_SIZE = 64 * 1024
UINT32_MASK = 0xFFFFFFFF
PAGE_SIZE = 4096
REAL_MODE_BIOS_END = 0x100000
REAL_MODE_BIOS_ALIAS_START = 0xC0000
REAL_MODE_BIOS_CS = 0xF000
REAL_MODE_RESET_IP = 0xFFF0
PENTIUM3_RESET_CR0 = 0x60000010
MCPX_BOOTROM_BASE = ADDRESS_SPACE_SIZE - MCPX_BOOTROM_SIZE
MCPX_BOOTROM_ALIAS_BASE = REAL_MODE_BIOS_END - MCPX_BOOTROM_SIZE
XBOX_PCI_IDENTITIES = (
    (0, 0, 0, 0x10DE, 0x02A5, 0xA1, 0x0600),
    (0, 1, 0, 0x10DE, 0x01B2, 0xB2, 0x0601),
    (0, 1, 1, 0x10DE, 0x01B4, 0xB1, 0x0C05),
    (0, 9, 0, 0x8086, 0x7010, 0x00, 0x0101),
)
XBOX_KERNEL_EXPORT_NAMES = {
    51: "InterlockedCompareExchange",
    52: "InterlockedDecrement",
    53: "InterlockedIncrement",
    54: "InterlockedExchange",
    55: "InterlockedExchangeAdd",
    56: "InterlockedFlushSList",
    57: "InterlockedPopEntrySList",
    58: "InterlockedPushEntrySList",
    92: "KeAlertResumeThread",
    93: "KeAlertThread",
    94: "KeBoostPriorityThread",
    95: "KeBugCheck",
    96: "KeBugCheckEx",
    97: "KeCancelTimer",
    98: "KeConnectInterrupt",
    99: "KeDelayExecutionThread",
    100: "KeDisconnectInterrupt",
    101: "KeEnterCriticalRegion",
    103: "KeGetCurrentIrql",
    104: "KeGetCurrentThread",
    105: "KeInitializeApc",
    106: "KeInitializeDeviceQueue",
    107: "KeInitializeDpc",
    108: "KeInitializeEvent",
    109: "KeInitializeInterrupt",
    110: "KeInitializeMutant",
    111: "KeInitializeQueue",
    112: "KeInitializeSemaphore",
    113: "KeInitializeTimerEx",
    114: "KeInsertByKeyDeviceQueue",
    115: "KeInsertDeviceQueue",
    116: "KeInsertHeadQueue",
    117: "KeInsertQueue",
    118: "KeInsertQueueApc",
    119: "KeInsertQueueDpc",
    121: "KeIsExecutingDpc",
    122: "KeLeaveCriticalRegion",
    123: "KePulseEvent",
    124: "KeQueryBasePriorityThread",
    125: "KeQueryInterruptTime",
    126: "KeQueryPerformanceCounter",
    127: "KeQueryPerformanceFrequency",
    128: "KeQuerySystemTime",
    129: "KeRaiseIrqlToDpcLevel",
    130: "KeRaiseIrqlToSynchLevel",
    131: "KeReleaseMutant",
    132: "KeReleaseSemaphore",
    133: "KeRemoveByKeyDeviceQueue",
    134: "KeRemoveDeviceQueue",
    135: "KeRemoveEntryDeviceQueue",
    136: "KeRemoveQueue",
    137: "KeRemoveQueueDpc",
    138: "KeResetEvent",
    139: "KeRestoreFloatingPointState",
    140: "KeResumeThread",
    141: "KeRundownQueue",
    142: "KeSaveFloatingPointState",
    143: "KeSetBasePriorityThread",
    144: "KeSetDisableBoostThread",
    145: "KeSetEvent",
    146: "KeSetEventBoostPriority",
    147: "KeSetPriorityProcess",
    148: "KeSetPriorityThread",
    149: "KeSetTimer",
    150: "KeSetTimerEx",
    151: "KeStallExecutionProcessor",
    152: "KeSuspendThread",
    153: "KeSynchronizeExecution",
    155: "KeTestAlertThread",
    160: "KfRaiseIrql",
    161: "KfLowerIrql",
    165: "MmAllocateContiguousMemory",
    166: "MmAllocateContiguousMemoryEx",
    167: "MmAllocateSystemMemory",
    168: "MmClaimGpuInstanceMemory",
    169: "MmCreateKernelStack",
    170: "MmDeleteKernelStack",
    171: "MmFreeContiguousMemory",
    172: "MmFreeSystemMemory",
    173: "MmGetPhysicalAddress",
    174: "MmIsAddressValid",
    175: "MmLockUnlockBufferPages",
    176: "MmLockUnlockPhysicalPage",
    177: "MmMapIoSpace",
    178: "MmPersistContiguousMemory",
    179: "MmQueryAddressProtect",
    180: "MmQueryAllocationSize",
    181: "MmQueryStatistics",
    182: "MmSetAddressProtect",
    183: "MmUnmapIoSpace",
    184: "NtAllocateVirtualMemory",
    185: "NtCancelTimer",
    186: "NtClearEvent",
    187: "NtClose",
    188: "NtCreateDirectoryObject",
    189: "NtCreateEvent",
    190: "NtCreateFile",
    191: "NtCreateIoCompletion",
    192: "NtCreateMutant",
    193: "NtCreateSemaphore",
    194: "NtCreateTimer",
    195: "NtDeleteFile",
    196: "NtDeviceIoControlFile",
    197: "NtDuplicateObject",
    198: "NtFlushBuffersFile",
    199: "NtFreeVirtualMemory",
    200: "NtFsControlFile",
    201: "NtOpenDirectoryObject",
    202: "NtOpenFile",
    203: "NtOpenSymbolicLinkObject",
    204: "NtProtectVirtualMemory",
    205: "NtPulseEvent",
    206: "NtQueueApcThread",
    207: "NtQueryDirectoryFile",
    208: "NtQueryDirectoryObject",
    209: "NtQueryEvent",
    210: "NtQueryFullAttributesFile",
    211: "NtQueryInformationFile",
    212: "NtQueryIoCompletion",
    213: "NtQueryMutant",
    214: "NtQuerySemaphore",
    215: "NtQuerySymbolicLinkObject",
    216: "NtQueryTimer",
    217: "NtQueryVirtualMemory",
    218: "NtQueryVolumeInformationFile",
    219: "NtReadFile",
    220: "NtReadFileScatter",
    221: "NtReleaseMutant",
    222: "NtReleaseSemaphore",
    223: "NtRemoveIoCompletion",
    224: "NtResumeThread",
}
XBOX_KERNEL_THUNK_HANDLERS = {
    52: (0, None),
    53: (0, None),
    101: (0, None),
    103: (0, 0),
    121: (0, 0),
    122: (0, None),
    155: (4, 0),
}
XBOX_KERNEL_INTERLOCKED_THUNK_OPERATIONS = {
    52: -1,
    53: 1,
}
REGISTER_NAMES = ("EAX", "ECX", "EDX", "EBX", "ESP", "EBP", "ESI", "EDI")
IO_CONTEXT_REGISTER_NAMES = (
    "EAX",
    "EBX",
    "ECX",
    "EDX",
    "ESI",
    "EDI",
    "EBP",
    "ESP",
)
UNICORN_REGISTER_IDS = {
    "EAX": UC_X86_REG_EAX,
    "ECX": UC_X86_REG_ECX,
    "EDX": UC_X86_REG_EDX,
    "EBX": UC_X86_REG_EBX,
    "ESP": UC_X86_REG_ESP,
    "EBP": UC_X86_REG_EBP,
    "ESI": UC_X86_REG_ESI,
    "EDI": UC_X86_REG_EDI,
}


class MemoryAccessError(ValueError):
    """Raised when an access falls outside installed RAM."""


class UnsupportedInstructionError(RuntimeError):
    """Raised when the CPU encounters an instruction it does not implement."""


class ExecutionLimitError(RuntimeError):
    """Raised when execution does not halt within the requested instruction limit."""


class CPUExecutionError(RuntimeError):
    """Raised when the x86 engine cannot execute an instruction or memory access."""


class UnsupportedKernelExportError(CPUExecutionError):
    """Raised when an XBE calls a kernel export without an implementation."""


class IOPortAccessError(RuntimeError):
    """Raised when an x86 IN or OUT instruction targets an unhandled port."""


class XBEFormatError(ValueError):
    """Raised when an XBE image has an invalid or unsupported layout."""


class XBESection:
    def __init__(
        self,
        flags,
        virtual_address,
        virtual_size,
        raw_address,
        raw_size,
    ):
        self.flags = flags
        self.virtual_address = virtual_address
        self.virtual_size = virtual_size
        self.raw_address = raw_address
        self.raw_size = raw_size
        self.executable = bool(flags & 0x04)


class XBEKernelThunk:
    def __init__(self, address, raw_value):
        self.address = address
        self.raw_value = raw_value
        self.ordinal = raw_value & 0x7FFFFFFF if raw_value & 0x80000000 else None
        self.name = (
            XBOX_KERNEL_EXPORT_NAMES.get(self.ordinal)
            if self.ordinal is not None
            else None
        )

    def report_line(self):
        if self.ordinal is None:
            return (
                f"0x{self.address:08X}  RAW 0x{self.raw_value:08X}  "
                "UNRESOLVED"
            )
        name = self.name if self.name is not None else "UNRESOLVED"
        return (
            f"0x{self.address:08X}  ORDINAL 0x{self.ordinal:04X}  {name}"
        )


class XBEImage:
    def __init__(
        self,
        image_base,
        entry_point,
        sections,
        stack_address,
        library_count,
        kernel_thunk_address,
    ):
        self.image_base = image_base
        self.entry_point = entry_point
        self.sections = tuple(sections)
        self.stack_address = stack_address
        self.library_count = library_count
        self.kernel_thunk_address = kernel_thunk_address


class IOPortBus:
    """Dispatches byte, word, and dword x86 port-I/O operations."""

    def __init__(self):
        self._ports = {}

    @staticmethod
    def _validate_access(port, size):
        if not isinstance(port, int) or not 0 <= port <= 0xFFFF:
            raise ValueError("I/O port must be a 16-bit integer.")
        if size not in (1, 2, 4):
            raise ValueError("I/O access size must be 1, 2, or 4 bytes.")
        if port + size > 0x10000:
            raise ValueError("I/O access cannot extend past port 0xFFFF.")

    def register(self, port, read=None, write=None):
        self._validate_access(port, 1)
        if read is None and write is None:
            raise ValueError("Register at least one I/O port handler.")
        if read is not None and not callable(read):
            raise TypeError("I/O read handler must be callable.")
        if write is not None and not callable(write):
            raise TypeError("I/O write handler must be callable.")
        if port in self._ports:
            raise ValueError(f"I/O port 0x{port:04X} is already registered.")
        self._ports[port] = (read, write)

    def has_read_handler(self, port):
        handlers = self._ports.get(port)
        return handlers is not None and handlers[0] is not None

    def has_write_handler(self, port):
        handlers = self._ports.get(port)
        return handlers is not None and handlers[1] is not None

    def read(self, port, size):
        self._validate_access(port, size)
        handlers = self._ports.get(port)
        if handlers is None or handlers[0] is None:
            raise IOPortAccessError(
                f"Unhandled IN from I/O port 0x{port:04X} ({size}-byte access)."
            )
        value = handlers[0](port, size)
        if not isinstance(value, int) or not 0 <= value < 1 << (size * 8):
            raise ValueError(
                f"I/O read handler returned an invalid {size}-byte value."
            )
        return value

    def write(self, port, size, value):
        self._validate_access(port, size)
        handlers = self._ports.get(port)
        if handlers is None or handlers[1] is None:
            raise IOPortAccessError(
                f"Unhandled OUT to I/O port 0x{port:04X} ({size}-byte access)."
            )
        if not isinstance(value, int) or not 0 <= value < 1 << (size * 8):
            raise ValueError(
                f"I/O write value does not fit in {size} byte(s)."
            )
        handlers[1](port, size, value)


class ATAPIDVDDrive:
    """Polling-based ATAPI packet device for a read-only Xbox DVD image."""

    PRIMARY_BASE = 0x1F0
    CONTROL_PORT = 0x3F6
    DRIVE_ADDRESS_PORT = 0x3F7
    STATUS_ERROR = 0x01
    STATUS_DRQ = 0x08
    STATUS_SEEK_COMPLETE = 0x10
    STATUS_READY = 0x40
    STATUS_IDLE = STATUS_READY | STATUS_SEEK_COMPLETE
    STATUS_DATA = STATUS_IDLE | STATUS_DRQ
    STATUS_FAILED = STATUS_IDLE | STATUS_ERROR
    ERROR_ABORT = 0x04
    COMMAND_IDENTIFY_PACKET = 0xA1
    COMMAND_PACKET = 0xA0

    def __init__(self, io_bus):
        self.io_bus = io_bus
        self.image = None
        for offset in range(8):
            io_bus.register(
                self.PRIMARY_BASE + offset,
                read=lambda _port, size, offset=offset: self._read(
                    offset, size
                ),
                write=lambda _port, size, value, offset=offset: self._write(
                    offset, size, value
                ),
            )
        io_bus.register(
            self.CONTROL_PORT,
            read=self._read_control,
            write=self._write_control,
        )
        io_bus.register(
            self.DRIVE_ADDRESS_PORT,
            read=lambda _port, size: self._read_drive_address(size),
            write=lambda _port, size, _value: self._ignore_drive_address_write(
                size
            ),
        )
        self.reset()

    def insert(self, image):
        if not isinstance(image, XboxDVDImage):
            raise TypeError("ATAPI media must be an XboxDVDImage.")
        previous = self.image
        self.image = image
        self.reset()
        return previous

    def eject(self):
        previous = self.image
        self.image = None
        self.reset()
        return previous

    def reset(self):
        self._registers = bytearray(8)
        self._error = 0
        self._status = self.STATUS_IDLE
        self._control = 0
        self._phase = "idle"
        self._packet = bytearray()
        self._data_buffer = b""
        self._data_position = 0
        self._response_data = b""
        self._response_position = 0
        self._host_transfer_limit = 0xFFFE
        self._read_lba = 0
        self._read_blocks_remaining = 0
        self._read_sector = None
        self._read_sector_position = 0
        self._sense_key = 0
        self._sense_asc = 0
        self._sense_ascq = 0

    def _read(self, offset, size):
        if offset == 0:
            return self._read_data(size)
        if size != 1:
            raise IOPortAccessError(
                f"ATAPI register access must be byte-sized (offset 0x{offset:02X})."
            )
        if offset == 1:
            return self._error
        if offset == 2:
            return self._registers[offset]
        if offset in (3, 4, 5, 6):
            return self._registers[offset]
        return self._status

    def _write(self, offset, size, value):
        if offset == 0:
            self._write_data(size, value)
            return
        if size != 1:
            raise IOPortAccessError(
                f"ATAPI register access must be byte-sized (offset 0x{offset:02X})."
            )
        if offset == 1:
            self._registers[offset] = value
        elif offset in (2, 3, 4, 5, 6):
            self._registers[offset] = value
        else:
            self._execute_ata_command(value)

    def _read_control(self, _port, size):
        if size != 1:
            raise IOPortAccessError("ATAPI control access must be byte-sized.")
        return self._status

    def _write_control(self, _port, size, value):
        if size != 1:
            raise IOPortAccessError("ATAPI control access must be byte-sized.")
        was_reset = bool(self._control & 0x04)
        self._control = value
        is_reset = bool(value & 0x04)
        if is_reset:
            self._status = 0
            self._phase = "reset"
        elif was_reset:
            self.reset()

    def _read_drive_address(self, size):
        if size != 1:
            raise IOPortAccessError("ATAPI drive-address access must be byte-sized.")
        return 0

    @staticmethod
    def _ignore_drive_address_write(size):
        if size != 1:
            raise IOPortAccessError("ATAPI drive-address access must be byte-sized.")

    def _execute_ata_command(self, command):
        self._error = 0
        if command == self.COMMAND_PACKET:
            self._host_transfer_limit = self._get_host_transfer_limit()
            self._packet.clear()
            self._phase = "packet"
            self._status = self.STATUS_DATA
            self._registers[2] = 0x01
            return
        if command == self.COMMAND_IDENTIFY_PACKET:
            self._host_transfer_limit = 512
            self._start_response(self._identify_packet())
            return
        self._fail(0x05, 0x20)

    def _write_data(self, size, value):
        if size not in (1, 2, 4):
            raise IOPortAccessError("ATAPI data access must be 1, 2, or 4 bytes.")
        if self._phase != "packet":
            self._fail(0x05, 0x24)
            return
        self._packet.extend(value.to_bytes(size, "little"))
        if len(self._packet) > 12:
            self._fail(0x05, 0x24)
        elif len(self._packet) == 12:
            self._execute_packet(bytes(self._packet))

    def _read_data(self, size):
        if size not in (1, 2, 4):
            raise IOPortAccessError("ATAPI data access must be 1, 2, or 4 bytes.")
        if not self._data_buffer:
            return (1 << (size * 8)) - 1
        end = min(self._data_position + size, len(self._data_buffer))
        value = self._data_buffer[self._data_position : end]
        if len(value) < size:
            value += b"\x00" * (size - len(value))
        self._data_position = end
        if self._data_position == len(self._data_buffer):
            self._finish_data_phase()
        return int.from_bytes(value, "little")

    def _get_host_transfer_limit(self):
        value = self._registers[4] | (self._registers[5] << 8)
        return min(value or 0xFFFE, 0xFFFE)

    def _set_byte_count(self, value):
        self._registers[4] = value & 0xFF
        self._registers[5] = (value >> 8) & 0xFF

    def _start_response(self, payload):
        self._response_data = bytes(payload)
        self._response_position = 0
        if not self._response_data:
            self._complete()
            return
        self._start_response_chunk()

    def _start_response_chunk(self):
        end = min(
            self._response_position + self._host_transfer_limit,
            len(self._response_data),
        )
        self._data_buffer = self._response_data[self._response_position : end]
        self._response_position = end
        self._data_position = 0
        self._phase = "response"
        self._registers[2] = 0x02
        self._set_byte_count(len(self._data_buffer))
        self._status = self.STATUS_DATA

    def _start_read(self, lba, block_count):
        if self.image is None:
            self._fail(0x02, 0x3A)
            return
        self._read_lba = lba
        self._read_blocks_remaining = block_count
        self._read_sector = None
        self._read_sector_position = 0
        if block_count == 0:
            self._complete()
        else:
            self._start_read_chunk()

    def _start_read_chunk(self):
        if self._read_sector is None or (
            self._read_sector_position >= len(self._read_sector)
        ):
            if self._read_blocks_remaining == 0:
                self._complete()
                return
            try:
                self._read_sector = self.image.read_sectors(self._read_lba, 1)
            except (OSError, ValueError):
                self._fail(0x05, 0x21)
                return
            self._read_lba += 1
            self._read_blocks_remaining -= 1
            self._read_sector_position = 0

        end = min(
            self._read_sector_position + self._host_transfer_limit,
            len(self._read_sector),
        )
        self._data_buffer = self._read_sector[self._read_sector_position : end]
        self._read_sector_position = end
        self._data_position = 0
        self._phase = "read"
        self._registers[2] = 0x02
        self._set_byte_count(len(self._data_buffer))
        self._status = self.STATUS_DATA

    def _finish_data_phase(self):
        self._data_buffer = b""
        self._data_position = 0
        if self._phase == "read":
            self._start_read_chunk()
        elif self._phase == "response":
            if self._response_position < len(self._response_data):
                self._start_response_chunk()
            else:
                self._complete()

    def _execute_packet(self, packet):
        self._packet.clear()
        command = packet[0]
        if command == 0x00:
            if self.image is None:
                self._fail(0x02, 0x3A)
            else:
                self._complete()
        elif command == 0x03:
            response = bytearray(18)
            response[0] = 0x70
            response[2] = self._sense_key
            response[7] = 10
            response[12] = self._sense_asc
            response[13] = self._sense_ascq
            self._sense_key = 0
            self._sense_asc = 0
            self._sense_ascq = 0
            self._start_response(response[: packet[4]])
        elif command == 0x12:
            response = bytearray(36)
            response[0] = 0x05
            response[1] = 0x80
            response[2] = 0x05
            response[3] = 0x02
            response[4] = 31
            response[8:16] = b"XBOX    "
            response[16:32] = b"DVD-ROM         "
            response[32:36] = b"1.0 "
            self._start_response(response[: packet[4]])
        elif command == 0x25:
            if self.image is None:
                self._fail(0x02, 0x3A)
            else:
                last_lba = max(
                    0,
                    self.image.size // XboxDVDImage.SECTOR_SIZE - 1,
                )
                response = last_lba.to_bytes(4, "big") + (
                    XboxDVDImage.SECTOR_SIZE.to_bytes(4, "big")
                )
                self._start_response(response)
        elif command == 0x28:
            lba = int.from_bytes(packet[2:6], "big")
            block_count = int.from_bytes(packet[7:9], "big")
            self._start_read(lba, block_count)
        elif command == 0x43:
            self._execute_read_toc(packet)
        elif command == 0x5A:
            response = bytearray(8)
            response[0:2] = (6).to_bytes(2, "big")
            response[2] = 0x70
            allocation = int.from_bytes(packet[7:9], "big")
            self._start_response(response[:allocation])
        elif command in (0x1B, 0x1E):
            self._complete()
        else:
            self._fail(0x05, 0x20)

    def _execute_read_toc(self, packet):
        if self.image is None:
            self._fail(0x02, 0x3A)
            return
        if packet[2] & 0x0F:
            self._fail(0x05, 0x24)
            return

        last_lba = max(
            0,
            self.image.size // XboxDVDImage.SECTOR_SIZE - 1,
        )
        response = bytearray(20)
        response[0:2] = (18).to_bytes(2, "big")
        response[2] = 1
        response[3] = 1
        response[5] = 0x14
        response[6] = 1
        response[13] = 0x14
        response[14] = 0xAA
        if packet[1] & 0x02:
            self._write_msf_address(response, 8, 0)
            self._write_msf_address(response, 16, last_lba)
        else:
            response[8:12] = (0).to_bytes(4, "big")
            response[16:20] = last_lba.to_bytes(4, "big")
        allocation = int.from_bytes(packet[7:9], "big")
        self._start_response(response[:allocation])

    @staticmethod
    def _write_msf_address(response, offset, lba):
        absolute_frame = max(0, lba + 150)
        minute, frame = divmod(absolute_frame, 75 * 60)
        second, frame = divmod(frame, 75)
        response[offset + 1] = min(minute, 255)
        response[offset + 2] = second
        response[offset + 3] = frame

    @staticmethod
    def _identify_packet():
        response = bytearray(512)
        struct.pack_into("<H", response, 0, 0x8580)
        struct.pack_into("<H", response, 98, 0x0200)
        for offset, text, length in (
            (54, "DVD-ROM", 40),
            (46, "1.0", 8),
            (20, "XBOX", 20),
        ):
            encoded = text.ljust(length).encode("ascii")
            for index in range(0, length, 2):
                response[offset + index] = encoded[index + 1]
                response[offset + index + 1] = encoded[index]
        return response

    def _complete(self):
        self._phase = "idle"
        self._data_buffer = b""
        self._data_position = 0
        self._response_data = b""
        self._response_position = 0
        self._read_blocks_remaining = 0
        self._read_sector = None
        self._registers[2] = 0x03
        self._set_byte_count(0)
        self._error = 0
        self._status = self.STATUS_IDLE

    def _fail(self, sense_key, asc):
        self._sense_key = sense_key
        self._sense_asc = asc
        self._sense_ascq = 0
        self._phase = "idle"
        self._packet.clear()
        self._data_buffer = b""
        self._response_data = b""
        self._read_blocks_remaining = 0
        self._read_sector = None
        self._registers[2] = 0x03
        self._error = self.ERROR_ABORT
        self._status = self.STATUS_FAILED


class I2CDevice:
    """Minimal byte-addressable I2C/SMBus device."""

    def __init__(self, address, data=b"\x00" * 256):
        if not isinstance(address, int) or not 0 <= address <= 0x7F:
            raise ValueError("I2C address must be in the range 0-127.")
        if not isinstance(data, (bytes, bytearray, memoryview)):
            raise TypeError("I2C device data must be bytes-like.")
        self.address = address
        self.data = bytearray(data)

    def read_byte(self, command):
        if not 0 <= command < len(self.data):
            raise ValueError("I2C command address is outside device data.")
        return self.data[command]

    def write_byte(self, command, value):
        if not 0 <= command < len(self.data):
            raise ValueError("I2C command address is outside device data.")
        if not 0 <= value <= 0xFF:
            raise ValueError("I2C byte value must fit in 8 bits.")
        self.data[command] = value


class SMBusController:
    """Small AMD756-style SMBus register block with attached I2C devices."""

    BASE_PORT = 0xC000
    REGION_SIZE = 32
    STATUS = 0x00
    CONTROL = 0x02
    ADDRESS = 0x04
    DATA0 = 0x06
    DATA1 = 0x07
    COMMAND = 0x08
    BLOCK_DATA = 0x09
    CONTROL_PROTOCOL_MASK = 0x07
    CONTROL_START = 0x08
    CONTROL_ABORT = 0x20
    CONTROL_READ_MASK = 0x1F
    PROTOCOL_BYTE_DATA = 0x02
    STATUS_ABORT = 0x01
    STATUS_PROTOCOL_ERROR = 0x04
    STATUS_HOST_CYCLE = 0x10
    STATUS_CLEAR_MASK = 0x37

    def __init__(self, io_bus):
        self.io_bus = io_bus
        self.registers = bytearray(self.REGION_SIZE)
        self.devices = {}
        for offset in range(self.REGION_SIZE):
            port = self.BASE_PORT + offset
            io_bus.register(
                port,
                read=lambda _port, size, offset=offset:
                    self._read(offset, size),
                write=lambda _port, size, value, offset=offset:
                    self._write(offset, size, value),
            )

    def add_device(self, address, device):
        if not isinstance(device, I2CDevice):
            raise TypeError("SMBus device must be an I2CDevice.")
        if address != device.address:
            raise ValueError("SMBus address does not match I2C device address.")
        if address in self.devices:
            raise ValueError(f"I2C device 0x{address:02X} is already registered.")
        self.devices[address] = device

    def reset(self):
        self.registers[:] = b"\x00" * self.REGION_SIZE

    def _read(self, offset, size):
        if size != 1:
            raise IOPortAccessError(
                f"SMBus register access must be byte-sized (offset 0x{offset:02X})."
            )
        if offset == self.CONTROL:
            return self.registers[offset] & self.CONTROL_READ_MASK
        return self.registers[offset]

    def _write(self, offset, size, value):
        if size != 1:
            raise IOPortAccessError(
                f"SMBus register access must be byte-sized (offset 0x{offset:02X})."
            )
        if offset == self.STATUS:
            self.registers[offset] = (
                0
                if value & self.STATUS_CLEAR_MASK
                else self.STATUS_HOST_CYCLE
            )
            return

        self.registers[offset] = value
        if offset == self.CONTROL:
            if value & self.CONTROL_ABORT:
                self.registers[self.STATUS] |= self.STATUS_ABORT
            if value & self.CONTROL_START:
                self._execute_transaction()

    def _execute_transaction(self):
        protocol = (
            self.registers[self.CONTROL] & self.CONTROL_PROTOCOL_MASK
        )
        if protocol != self.PROTOCOL_BYTE_DATA:
            self.registers[self.STATUS] |= self.STATUS_PROTOCOL_ERROR
            return

        address_byte = self.registers[self.ADDRESS]
        device_address = (address_byte >> 1) & 0x7F
        is_read = bool(address_byte & 1)
        device = self.devices.get(device_address)

        if device is None:
            self.registers[self.STATUS] |= self.STATUS_PROTOCOL_ERROR
            return

        command = self.registers[self.COMMAND]
        try:
            if is_read:
                self.registers[self.DATA0] = device.read_byte(command)
            else:
                device.write_byte(command, self.registers[self.DATA0])
        except ValueError:
            self.registers[self.STATUS] |= self.STATUS_PROTOCOL_ERROR
            return

        self.registers[self.STATUS] |= self.STATUS_HOST_CYCLE


class PCIConfigMechanism1:
    """Basic PCI configuration access through ports 0xCF8-0xCFF."""

    ADDRESS_PORT = 0xCF8
    DATA_PORT = 0xCFC
    ADDRESS_ENABLE = 1 << 31
    ADDRESS_MASK = 0x80FFFFFC
    CONFIG_SPACE_SIZE = 256
    READ_ONLY_OFFSETS = frozenset(range(4)) | frozenset((8, 9, 10, 11, 14))
    BAR_OFFSETS = frozenset(range(0x10, 0x28, 4))

    def __init__(self, io_bus):
        self._io_bus = io_bus
        self._address = 0
        self._devices = {}
        self._device_defaults = {}
        self._write_handlers = {}
        self._reset_handlers = {}
        self._bar_masks = {}
        self._bar_sizes = {}
        self._bar_probes = set()
        for port in range(self.ADDRESS_PORT, self.DATA_PORT + 4):
            io_bus.register(port, read=self._read_port, write=self._write_port)

    def add_device(
        self,
        bus,
        device,
        function,
        config_space,
        write_handler=None,
        reset_handler=None,
        bar_sizes=None,
    ):
        if not isinstance(bus, int) or not 0 <= bus <= 0xFF:
            raise ValueError("PCI bus number must be in the range 0-255.")
        if not isinstance(device, int) or not 0 <= device <= 0x1F:
            raise ValueError("PCI device number must be in the range 0-31.")
        if not isinstance(function, int) or not 0 <= function <= 7:
            raise ValueError("PCI function number must be in the range 0-7.")
        if not isinstance(config_space, (bytes, bytearray, memoryview)):
            raise TypeError("PCI configuration space must be bytes-like.")
        config = bytes(config_space)
        if len(config) != self.CONFIG_SPACE_SIZE:
            raise ValueError("PCI configuration space must be exactly 256 bytes.")
        if write_handler is not None and not callable(write_handler):
            raise TypeError("PCI config write handler must be callable.")
        if reset_handler is not None and not callable(reset_handler):
            raise TypeError("PCI reset handler must be callable.")
        if bar_sizes is None:
            bar_sizes = {}
        if not isinstance(bar_sizes, dict):
            raise TypeError("PCI BAR sizes must be a mapping of offsets to sizes.")

        validated_bar_masks = {}
        for offset, size in bar_sizes.items():
            if offset not in self.BAR_OFFSETS:
                raise ValueError("PCI BAR offset must be an aligned BAR register.")
            if (
                not isinstance(size, int)
                or size < 4
                or size > ADDRESS_SPACE_SIZE
                or size & (size - 1)
            ):
                raise ValueError(
                    "PCI BAR size must be a power of two from 4 bytes to 4 GiB."
                )
            bar_value = int.from_bytes(config[offset : offset + 4], "little")
            flag_mask = 0x3 if bar_value & 1 else 0xF
            validated_bar_masks[offset] = (
                (UINT32_MASK & ~(size - 1) & ~flag_mask)
                | (bar_value & flag_mask)
            )

        key = (bus, device, function)
        if key in self._devices:
            raise ValueError(
                f"PCI function {bus:02X}:{device:02X}.{function} is already registered."
            )
        self._devices[key] = bytearray(config)
        self._device_defaults[key] = config
        for offset, mask in validated_bar_masks.items():
            self._bar_masks[(key, offset)] = mask
            self._bar_sizes[(key, offset)] = bar_sizes[offset]
        if write_handler is not None:
            self._write_handlers[key] = write_handler
        if reset_handler is not None:
            self._reset_handlers[key] = reset_handler

    def reset(self):
        self._address = 0
        self._bar_probes.clear()
        for key, config in self._device_defaults.items():
            self._devices[key][:] = config
        for handler in self._reset_handlers.values():
            handler()

    def _read_port(self, port, size):
        if port < self.DATA_PORT:
            lane = port - self.ADDRESS_PORT
            if lane + size > 4:
                raise IOPortAccessError(
                    "PCI configuration address access crosses port 0xCFB."
                )
            value = (self._address >> (lane * 8)) & ((1 << (size * 8)) - 1)
            return value

        lane = port - self.DATA_PORT
        if lane + size > 4:
            raise IOPortAccessError(
                "PCI configuration data access crosses port 0xCFF."
            )
        if not self._address & self.ADDRESS_ENABLE:
            return (1 << (size * 8)) - 1

        device_key = (
            (self._address >> 16) & 0xFF,
            (self._address >> 11) & 0x1F,
            (self._address >> 8) & 0x07,
        )
        config_offset = (self._address & 0xFC) + lane
        config = self._devices.get(device_key)
        if config is None or config_offset + size > self.CONFIG_SPACE_SIZE:
            return (1 << (size * 8)) - 1
        payload = bytearray()
        for offset in range(config_offset, config_offset + size):
            bar_offset = offset & ~0x03
            bar_key = (device_key, bar_offset)
            if bar_key in self._bar_probes:
                mask = self._bar_masks[bar_key]
                payload.append((mask >> (8 * (offset - bar_offset))) & 0xFF)
            else:
                payload.append(config[offset])
        return int.from_bytes(payload, "little")

    def _write_port(self, port, size, value):
        if port < self.DATA_PORT:
            lane = port - self.ADDRESS_PORT
            if lane + size > 4:
                raise IOPortAccessError(
                    "PCI configuration address access crosses port 0xCFB."
                )
            mask = ((1 << (size * 8)) - 1) << (lane * 8)
            self._address = (self._address & ~mask) | (value << (lane * 8))
            self._address &= self.ADDRESS_MASK
            return

        lane = port - self.DATA_PORT
        if lane + size > 4:
            raise IOPortAccessError(
                "PCI configuration data access crosses port 0xCFF."
            )
        if not self._address & self.ADDRESS_ENABLE:
            return

        device_key = (
            (self._address >> 16) & 0xFF,
            (self._address >> 11) & 0x1F,
            (self._address >> 8) & 0x07,
        )
        config_offset = (self._address & 0xFC) + lane
        config = self._devices.get(device_key)
        if config is None or config_offset + size > self.CONFIG_SPACE_SIZE:
            return

        access_size = size
        if size == 4 and config_offset in self.BAR_OFFSETS:
            bar_key = (device_key, config_offset)
            if bar_key in self._bar_masks:
                if value == UINT32_MASK:
                    self._bar_probes.add(bar_key)
                    return
                self._bar_probes.discard(bar_key)
                original = int.from_bytes(
                    config[config_offset : config_offset + 4],
                    "little",
                )
                flag_mask = 0x3 if original & 1 else 0xF
                bar_size = self._bar_sizes[bar_key]
                address_mask = UINT32_MASK & ~(bar_size - 1) & ~flag_mask
                value = (value & address_mask) | (original & flag_mask)
        else:
            for bar_key in tuple(self._bar_probes):
                if (
                    bar_key[0] == device_key
                    and config_offset < bar_key[1] + 4
                    and config_offset + size > bar_key[1]
                ):
                    self._bar_probes.discard(bar_key)

        payload = value.to_bytes(access_size, "little")
        for index, byte in enumerate(payload):
            offset = config_offset + index
            if offset not in self.READ_ONLY_OFFSETS:
                config[offset] = byte
        handler = self._write_handlers.get(device_key)
        if handler is not None:
            handler(config_offset, size, value)


class Memory:
    def __init__(self, size=RAM_SIZE, pci_hole=False):
        if not isinstance(size, int) or size <= 0:
            raise ValueError("Memory size must be a positive integer.")
        if size >= ADDRESS_SPACE_SIZE:
            raise ValueError("RAM size must fit in the 32-bit address space.")
        if not isinstance(pci_hole, bool):
            raise TypeError("PCI memory hole state must be a boolean.")
        self.size = size
        self._pci_hole_enabled = pci_hole
        self._data = bytearray(size)
        self._rom_base = None
        self._rom_data = None
        self._rom_alias_base = None
        self._rom_alias_data = None
        self._bios_rom_enabled = True
        self._mcpx_bootrom_base = MCPX_BOOTROM_BASE
        self._mcpx_bootrom_alias_base = MCPX_BOOTROM_ALIAS_BASE
        self._mcpx_bootrom_data = None
        self._mcpx_bootrom_enabled = True
        self._xbe_page_permissions = {}
        self._write_observers = []

    def _mcpx_bootrom_is_active(self):
        return (
            self._bios_rom_enabled
            and self._mcpx_bootrom_enabled
            and self._rom_data is not None
            and self._mcpx_bootrom_data is not None
        )

    def is_pci_hole_address(self, address):
        if (
            not self._pci_hole_enabled
            or not isinstance(address, int)
            or not self.size <= address < ADDRESS_SPACE_SIZE
        ):
            return False
        if (
            self._bios_rom_enabled
            and self._rom_alias_data is not None
            and self._rom_alias_base <= address < REAL_MODE_BIOS_END
        ):
            return False
        if (
            self._bios_rom_enabled
            and self._rom_data is not None
            and self._rom_base <= address < self._rom_base + len(self._rom_data)
        ):
            return False
        return True

    def is_pci_hole_range(self, address, length):
        if length <= 0 or address + length > ADDRESS_SPACE_SIZE:
            return False
        return all(
            self.is_pci_hole_address(current)
            for current in range(address, address + length)
        )

    def add_write_observer(self, observer):
        self._write_observers.append(observer)

    def _validate_range(self, address, length):
        if not isinstance(address, int) or not isinstance(length, int):
            raise TypeError("Memory address and length must be integers.")
        if address < 0 or length < 0 or address + length > ADDRESS_SPACE_SIZE:
            raise MemoryAccessError(
                f"Invalid 32-bit memory range 0x{address:X}-0x{address + length:X}."
            )

    def is_mapped(self, address):
        if not isinstance(address, int) or not 0 <= address < ADDRESS_SPACE_SIZE:
            return False
        if self._mcpx_bootrom_is_active() and (
            self._mcpx_bootrom_alias_base <= address < REAL_MODE_BIOS_END
            or self._mcpx_bootrom_base <= address < ADDRESS_SPACE_SIZE
        ):
            return True
        if (
            self._bios_rom_enabled
            and self._rom_alias_data is not None
            and self._rom_alias_base <= address < REAL_MODE_BIOS_END
        ):
            return True
        if address < self.size:
            return True
        return (
            self._bios_rom_enabled
            and self._rom_data is not None
            and self._rom_base <= address < self._rom_base + len(self._rom_data)
        )

    def read(self, address, length):
        self._validate_range(address, length)
        end = address + length
        result = bytearray()
        cursor = address
        while cursor < end:
            if (
                self._mcpx_bootrom_is_active()
                and self._mcpx_bootrom_alias_base
                <= cursor
                < REAL_MODE_BIOS_END
            ):
                next_address = min(end, REAL_MODE_BIOS_END)
                offset = cursor - self._mcpx_bootrom_alias_base
                result.extend(
                    self._mcpx_bootrom_data[
                        offset : offset + next_address - cursor
                    ]
                )
            elif (
                self._mcpx_bootrom_is_active()
                and self._mcpx_bootrom_base
                <= cursor
                < ADDRESS_SPACE_SIZE
            ):
                next_address = min(end, ADDRESS_SPACE_SIZE)
                offset = cursor - self._mcpx_bootrom_base
                result.extend(
                    self._mcpx_bootrom_data[
                        offset : offset + next_address - cursor
                    ]
                )
            elif (
                self._bios_rom_enabled
                and self._rom_alias_data is not None
                and self._rom_alias_base <= cursor < REAL_MODE_BIOS_END
            ):
                next_address = min(end, REAL_MODE_BIOS_END)
                if (
                    self._mcpx_bootrom_is_active()
                    and cursor < self._mcpx_bootrom_alias_base
                ):
                    next_address = min(
                        next_address,
                        self._mcpx_bootrom_alias_base,
                    )
                offset = cursor - self._rom_alias_base
                result.extend(
                    self._rom_alias_data[offset : offset + next_address - cursor]
                )
            elif (
                self._bios_rom_enabled
                and self._rom_data is not None
                and self._rom_base <= cursor < self._rom_base + len(self._rom_data)
            ):
                next_address = min(end, self._rom_base + len(self._rom_data))
                if (
                    self._mcpx_bootrom_is_active()
                    and cursor < self._mcpx_bootrom_base
                ):
                    next_address = min(next_address, self._mcpx_bootrom_base)
                offset = cursor - self._rom_base
                result.extend(self._rom_data[offset : offset + next_address - cursor])
            elif cursor < self.size:
                next_address = min(end, self.size)
                if self._rom_alias_base is not None and cursor < self._rom_alias_base:
                    next_address = min(next_address, self._rom_alias_base)
                if self._rom_base is not None and cursor < self._rom_base:
                    next_address = min(next_address, self._rom_base)
                result.extend(self._data[cursor:next_address])
            elif self.is_pci_hole_address(cursor):
                next_address = end
                if self._bios_rom_enabled:
                    if (
                        self._rom_alias_data is not None
                        and cursor < self._rom_alias_base
                    ):
                        next_address = min(next_address, self._rom_alias_base)
                    if self._rom_base is not None and cursor < self._rom_base:
                        next_address = min(next_address, self._rom_base)
                result.extend(b"\x00" * (next_address - cursor))
            else:
                raise MemoryAccessError(
                    f"Memory range 0x{cursor:X}-0x{end:X} is not mapped."
                )
            cursor = next_address
        return bytes(result)

    def write(self, address, data):
        if not isinstance(data, (bytes, bytearray, memoryview)):
            raise TypeError("Memory data must be bytes-like.")
        payload = bytes(data)
        self._validate_range(address, len(payload))
        end = address + len(payload)
        if self._mcpx_bootrom_is_active() and (
            (
                address < REAL_MODE_BIOS_END
                and end > self._mcpx_bootrom_alias_base
            )
            or (
                address < ADDRESS_SPACE_SIZE
                and end > self._mcpx_bootrom_base
            )
        ):
            raise MemoryAccessError("Mapped MCPX boot ROM is read-only.")
        if (
            self._bios_rom_enabled
            and self._rom_alias_data is not None
            and address < REAL_MODE_BIOS_END
            and end > self._rom_alias_base
        ):
            raise MemoryAccessError("Mapped BIOS ROM alias is read-only.")
        if (
            self._bios_rom_enabled
            and self._rom_data is not None
            and address < self._rom_base + len(self._rom_data)
            and end > self._rom_base
        ):
            raise MemoryAccessError("Mapped BIOS ROM is read-only.")
        if end > self.size and self._pci_hole_enabled:
            ram_end = min(end, self.size)
            if address < ram_end:
                ram_payload = payload[: ram_end - address]
                self._data[address:ram_end] = ram_payload
                if ram_payload:
                    for observer in tuple(self._write_observers):
                        observer(address, ram_payload)
            return
        if end > self.size:
            raise MemoryAccessError(
                f"Memory range 0x{address:X}-0x{end:X} is outside RAM."
            )
        self._data[address:end] = payload
        if payload:
            for observer in tuple(self._write_observers):
                observer(address, payload)

    def read_u8(self, address):
        return self.read(address, 1)[0]

    def read_u32(self, address):
        return int.from_bytes(self.read(address, 4), "little")

    def write_u32(self, address, value):
        if not isinstance(value, int):
            raise TypeError("32-bit memory values must be integers.")
        self.write(address, (value & UINT32_MASK).to_bytes(4, "little"))

    def map_rom(self, address, image):
        if not isinstance(image, (bytes, bytearray, memoryview)):
            raise TypeError("ROM image must be bytes-like.")
        rom_data = bytes(image)
        if not rom_data:
            raise ValueError("ROM image cannot be empty.")
        if self._mcpx_bootrom_data is not None and len(rom_data) < MCPX_BOOTROM_SIZE:
            raise ValueError(
                "BIOS image must contain at least 512 bytes when an MCPX boot ROM is loaded."
            )
        self._validate_range(address, len(rom_data))
        if address < self.size:
            raise MemoryAccessError("ROM mapping cannot overlap RAM.")
        self._rom_base = address
        self._rom_data = rom_data
        self._bios_rom_enabled = True
        self._mcpx_bootrom_enabled = True
        alias_size = min(
            len(rom_data),
            REAL_MODE_BIOS_END - REAL_MODE_BIOS_ALIAS_START,
        )
        alias_data = rom_data[-alias_size:]
        self._rom_alias_base = REAL_MODE_BIOS_END - len(alias_data)
        self._rom_alias_data = alias_data

    def map_mcpx_bootrom(self, image):
        if not isinstance(image, (bytes, bytearray, memoryview)):
            raise TypeError("MCPX boot ROM image must be bytes-like.")
        bootrom_data = bytes(image)
        if len(bootrom_data) != MCPX_BOOTROM_SIZE:
            raise ValueError(
                f"MCPX boot ROM image must be exactly {MCPX_BOOTROM_SIZE} bytes."
            )
        if self._rom_data is not None and len(self._rom_data) < MCPX_BOOTROM_SIZE:
            raise ValueError(
                "BIOS image must contain at least 512 bytes to map an MCPX boot ROM."
            )
        self._mcpx_bootrom_data = bootrom_data
        self._mcpx_bootrom_enabled = True

    def set_bios_rom_enabled(self, enabled):
        if not isinstance(enabled, bool):
            raise TypeError("BIOS ROM enabled state must be a boolean.")
        self._bios_rom_enabled = enabled

    def set_mcpx_bootrom_enabled(self, enabled):
        if not isinstance(enabled, bool):
            raise TypeError("MCPX boot ROM enabled state must be a boolean.")
        self._mcpx_bootrom_enabled = enabled

    def set_xbe_section_permissions(self, sections):
        page_permissions = {}
        for section in sections:
            if section.virtual_size == 0:
                continue
            start = section.virtual_address & ~(PAGE_SIZE - 1)
            end = (section.virtual_address + section.virtual_size + PAGE_SIZE - 1) & ~(
                PAGE_SIZE - 1
            )
            permissions = UC_PROT_READ
            if section.flags & 0x01:
                permissions |= UC_PROT_WRITE
            if section.flags & 0x04:
                permissions |= UC_PROT_EXEC
            for page in range(start, end, PAGE_SIZE):
                page_permissions[page] = (
                    page_permissions.get(page, 0) | permissions
                )
        self._xbe_page_permissions = page_permissions


class CPU:
    """Executes a deliberately limited subset of 32-bit x86 instructions."""

    def __init__(self, memory):
        self.memory = memory
        self.registers = {name: 0 for name in REGISTER_NAMES}
        self.eip = 0
        self.halted = False

    def reset(self, entry_point=0):
        if not isinstance(entry_point, int):
            raise TypeError("Entry point must be an integer.")
        if not self.memory.is_mapped(entry_point):
            raise MemoryAccessError("Entry point must be in mapped memory.")
        for register in self.registers:
            self.registers[register] = 0
        self.eip = entry_point
        self.halted = False

    def _fetch_u8(self):
        value = self.memory.read_u8(self.eip)
        self.eip = (self.eip + 1) & UINT32_MASK
        return value

    def _fetch_u32(self):
        value = self.memory.read_u32(self.eip)
        self.eip = (self.eip + 4) & UINT32_MASK
        return value

    def step(self):
        if self.halted:
            return "HLT"

        instruction_address = self.eip
        opcode = self._fetch_u8()

        if opcode == 0x90:
            return "NOP"
        if opcode == 0xF4:
            self.halted = True
            return "HLT"
        if 0xB8 <= opcode <= 0xBF:
            register = REGISTER_NAMES[opcode - 0xB8]
            self.registers[register] = self._fetch_u32()
            return f"MOV {register}, imm32"
        if 0x40 <= opcode <= 0x47:
            register = REGISTER_NAMES[opcode - 0x40]
            self.registers[register] = (self.registers[register] + 1) & UINT32_MASK
            return f"INC {register}"
        if 0x48 <= opcode <= 0x4F:
            register = REGISTER_NAMES[opcode - 0x48]
            self.registers[register] = (self.registers[register] - 1) & UINT32_MASK
            return f"DEC {register}"
        if opcode == 0x05:
            self.registers["EAX"] = (
                self.registers["EAX"] + self._fetch_u32()
            ) & UINT32_MASK
            return "ADD EAX, imm32"
        if opcode == 0x2D:
            self.registers["EAX"] = (
                self.registers["EAX"] - self._fetch_u32()
            ) & UINT32_MASK
            return "SUB EAX, imm32"
        if opcode == 0xA1:
            address = self._fetch_u32()
            self.registers["EAX"] = self.memory.read_u32(address)
            return "MOV EAX, [moffs32]"
        if opcode == 0xA3:
            address = self._fetch_u32()
            self.memory.write_u32(address, self.registers["EAX"])
            return "MOV [moffs32], EAX"
        if opcode == 0xEB:
            offset = self._fetch_u8()
            if offset >= 0x80:
                offset -= 0x100
            self.eip = (self.eip + offset) & UINT32_MASK
            return "JMP rel8"
        if opcode == 0xE9:
            offset = self._fetch_u32()
            if offset >= 0x80000000:
                offset -= 0x100000000
            self.eip = (self.eip + offset) & UINT32_MASK
            return "JMP rel32"

        raise UnsupportedInstructionError(
            f"Unsupported opcode 0x{opcode:02X} at 0x{instruction_address:08X}."
        )

    def run(self, max_instructions=10000):
        if not isinstance(max_instructions, int) or max_instructions <= 0:
            raise ValueError("Instruction limit must be a positive integer.")

        for executed in range(1, max_instructions + 1):
            if self.halted:
                return executed - 1
            self.step()
            if self.halted:
                return executed

        raise ExecutionLimitError(
            f"CPU did not halt within {max_instructions} instructions."
        )

    def trace(self, max_instructions=32):
        if not isinstance(max_instructions, int) or max_instructions <= 0:
            raise ValueError("Instruction limit must be a positive integer.")

        lines = []
        for _ in range(max_instructions):
            if self.halted:
                lines.append("Trace stopped: CPU is halted.")
                return lines

            instruction_address = self.eip
            opcode = None
            try:
                opcode = self.memory.read_u8(instruction_address)
                instruction = self.step()
            except (MemoryAccessError, UnsupportedInstructionError) as error:
                opcode_text = f"{opcode:02X}" if opcode is not None else "??"
                lines.append(
                    f"{instruction_address:08X}: {opcode_text} ERROR: {error}"
                )
                return lines

            lines.append(
                f"{instruction_address:08X}: {opcode:02X} {instruction}"
            )
            if self.halted:
                lines.append("Trace stopped: CPU halted.")
                return lines

        lines.append(f"Trace limit reached ({max_instructions} instructions).")
        return lines


class UnicornCPU:
    """Pentium III-class x86 engine backed by Unicorn."""

    def __init__(self, memory, mode=UC_MODE_32, bios_reset=False, io_bus=None):
        if mode not in (UC_MODE_16, UC_MODE_32):
            raise ValueError("Unicorn CPU mode must be 16-bit or 32-bit.")
        if bios_reset and mode != UC_MODE_16:
            raise ValueError("BIOS reset mode requires a 16-bit CPU engine.")
        self.memory = memory
        self.io_bus = io_bus if io_bus is not None else IOPortBus()
        self.mode = mode
        self.bios_reset = bios_reset
        self.engine = Uc(UC_ARCH_X86, mode)
        self.engine.ctl_set_cpu_model(UC_CPU_X86_PENTIUM3)
        self.registers = {name: 0 for name in REGISTER_NAMES}
        self.eip = 0
        self.halted = False
        self._ram_mappings = []
        self._rom_mappings = []
        self._rom_identity = object()
        self._instruction_count = 0
        self._pci_hole_pages = set()
        self._last_opcode = None
        self._trace_lines = None
        self._memory_error = None
        self._io_error = None
        self._fault_address = None
        self._current_instruction_address = 0
        self._current_instruction_bytes = b""
        self._io_trace = None
        self._io_context = []
        self._io_context_ports = set()
        self._mapping_dirty = False
        self._syncing_from_engine = False

        self._ram_mapped_size = self._round_up(memory.size)
        self._refresh_memory_mappings()
        memory.add_write_observer(self._sync_backing_memory_write)
        self.engine.hook_add(UC_HOOK_CODE, self._on_instruction)
        self.engine.hook_add(UC_HOOK_MEM_READ, self._on_memory_read)
        self.engine.hook_add(UC_HOOK_MEM_WRITE, self._on_memory_write)
        self.engine.hook_add(
            UC_HOOK_MEM_READ_UNMAPPED
            | UC_HOOK_MEM_WRITE_UNMAPPED,
            self._on_unmapped_memory_access,
        )
        self.engine.hook_add(
            UC_HOOK_INSN,
            self._on_port_in,
            begin=1,
            end=0,
            aux1=UC_X86_INS_IN,
        )
        self.engine.hook_add(
            UC_HOOK_INSN,
            self._on_port_out,
            begin=1,
            end=0,
            aux1=UC_X86_INS_OUT,
        )
        self.reset()

    @staticmethod
    def _round_up(size):
        return (size + PAGE_SIZE - 1) & ~(PAGE_SIZE - 1)

    def _refresh_memory_mappings(self):
        rom_identity = (
            self.memory._rom_base,
            id(self.memory._rom_data),
            self.memory._rom_alias_base,
            id(self.memory._rom_alias_data),
            self.memory._bios_rom_enabled,
            self.memory._mcpx_bootrom_base,
            self.memory._mcpx_bootrom_alias_base,
            id(self.memory._mcpx_bootrom_data),
            self.memory._mcpx_bootrom_enabled,
            tuple(sorted(self.memory._xbe_page_permissions.items())),
        )
        if rom_identity == self._rom_identity:
            return

        pci_hole_mappings = [
            (address, PAGE_SIZE) for address in self._pci_hole_pages
        ]
        for address, size in (
            self._rom_mappings + self._ram_mappings + pci_hole_mappings
        ):
            self.engine.mem_unmap(address, size)
        self._rom_mappings = []
        self._ram_mappings = []
        self._pci_hole_pages.clear()

        excluded_ranges = []
        if self.memory._bios_rom_enabled and self.memory._rom_alias_data is not None:
            alias_start = self.memory._rom_alias_base & ~(PAGE_SIZE - 1)
            alias_end = self._round_up(REAL_MODE_BIOS_END)
            excluded_ranges.append((alias_start, alias_end))

        rom_mapping = None
        if self.memory._bios_rom_enabled and self.memory._rom_data is not None:
            rom_start = self.memory._rom_base & ~(PAGE_SIZE - 1)
            rom_end = self._round_up(
                self.memory._rom_base + len(self.memory._rom_data)
            )
            if rom_start < self._ram_mapped_size:
                raise MemoryAccessError("BIOS mapping overlaps page-aligned RAM.")
            excluded_ranges.append((rom_start, rom_end))
            rom_mapping = (rom_start, rom_end)

        excluded_ranges.sort()
        merged_ranges = []
        for start, end in excluded_ranges:
            if merged_ranges and start <= merged_ranges[-1][1]:
                merged_ranges[-1] = (
                    merged_ranges[-1][0],
                    max(merged_ranges[-1][1], end),
                )
            else:
                merged_ranges.append((start, end))

        ram_ranges = []
        cursor = 0
        for start, end in merged_ranges:
            if start < self._ram_mapped_size:
                if cursor < start:
                    ram_ranges.append((cursor, start))
                cursor = max(cursor, min(end, self._ram_mapped_size))
        if cursor < self._ram_mapped_size:
            ram_ranges.append((cursor, self._ram_mapped_size))

        for start, end in ram_ranges:
            if start >= end:
                continue
            size = end - start
            self.engine.mem_map(start, size, UC_PROT_ALL)
            self._ram_mappings.append((start, size))
            data_end = min(end, self.memory.size)
            if start < data_end:
                self.engine.mem_write(start, self.memory.read(start, data_end - start))

        if self.memory._bios_rom_enabled and self.memory._rom_alias_data is not None:
            alias_base = self.memory._rom_alias_base
            alias_start = alias_base & ~(PAGE_SIZE - 1)
            alias_end = self._round_up(REAL_MODE_BIOS_END)
            alias_size = alias_end - alias_start
            alias_page = bytearray(alias_size)
            ram_prefix_end = min(alias_base, self.memory.size, alias_end)
            if alias_start < ram_prefix_end:
                alias_page[: ram_prefix_end - alias_start] = self.memory._data[
                    alias_start:ram_prefix_end
                ]
            alias_offset = alias_base - alias_start
            alias_page[
                alias_offset : alias_offset + len(self.memory._rom_alias_data)
            ] = self.memory._rom_alias_data
            if self.memory._mcpx_bootrom_is_active():
                bootrom_offset = (
                    self.memory._mcpx_bootrom_alias_base - alias_start
                )
                alias_page[
                    bootrom_offset : bootrom_offset + MCPX_BOOTROM_SIZE
                ] = self.memory._mcpx_bootrom_data
            self.engine.mem_map(alias_start, alias_size, UC_PROT_ALL)
            self.engine.mem_write(alias_start, bytes(alias_page))
            self.engine.mem_protect(
                alias_start, alias_size, UC_PROT_READ | UC_PROT_EXEC
            )
            self._rom_mappings.append((alias_start, alias_size))

        if rom_mapping is not None:
            rom_start, rom_end = rom_mapping
            rom_size = rom_end - rom_start
            rom_page = bytearray(rom_size)
            rom_prefix_end = min(self.memory._rom_base, self.memory.size, rom_end)
            if rom_start < rom_prefix_end:
                rom_page[: rom_prefix_end - rom_start] = self.memory._data[
                    rom_start:rom_prefix_end
                ]
            rom_offset = self.memory._rom_base - rom_start
            rom_page[
                rom_offset : rom_offset + len(self.memory._rom_data)
            ] = self.memory._rom_data
            if self.memory._mcpx_bootrom_is_active():
                bootrom_offset = self.memory._mcpx_bootrom_base - rom_start
                rom_page[
                    bootrom_offset : bootrom_offset + MCPX_BOOTROM_SIZE
                ] = self.memory._mcpx_bootrom_data
            self.engine.mem_map(rom_start, rom_size, UC_PROT_ALL)
            self.engine.mem_write(rom_start, bytes(rom_page))
            self.engine.mem_protect(
                rom_start, rom_size, UC_PROT_READ | UC_PROT_EXEC
            )
            self._rom_mappings.append((rom_start, rom_size))

        for address, permissions in self.memory._xbe_page_permissions.items():
            self.engine.mem_protect(address, PAGE_SIZE, permissions)

        self._rom_identity = rom_identity

    def _sync_backing_memory_write(self, address, data):
        if self._syncing_from_engine:
            return
        self._refresh_memory_mappings()
        self.engine.mem_write(address, data)
        self.engine.ctl_remove_cache(address, address + len(data))

    def _on_instruction(self, engine, address, size, _user_data):
        self._current_instruction_address = address
        self._current_instruction_bytes = b""
        if self._mapping_dirty:
            engine.emu_stop()
            return

        if not 1 <= size <= 15:
            self._fault_address = address
            try:
                self._last_opcode = self.memory.read_u8(address)
            except MemoryAccessError as error:
                self._memory_error = error
                engine.emu_stop()
            return

        try:
            instruction_bytes = self.memory.read(address, size)
        except MemoryAccessError as error:
            self._memory_error = error
            engine.emu_stop()
            return

        self._current_instruction_bytes = instruction_bytes
        self._instruction_count += 1
        self._last_opcode = instruction_bytes[0] if instruction_bytes else None
        if self._io_trace is not None:
            register_state = tuple(
                (
                    name,
                    engine.reg_read(UNICORN_REGISTER_IDS[name]) & UINT32_MASK,
                )
                for name in IO_CONTEXT_REGISTER_NAMES
            )
            self._io_context.append((address, register_state))
            if len(self._io_context) > 8:
                del self._io_context[0]
        if self._trace_lines is not None:
            encoded = " ".join(f"{byte:02X}" for byte in instruction_bytes)
            self._trace_lines.append(
                f"{address:08X}: {encoded} x86 instruction"
            )

        if self._last_opcode == 0xF4:
            self.halted = True
            if self.mode == UC_MODE_16 and not (
                engine.reg_read(UC_X86_REG_CR0) & 1
            ):
                code_segment = engine.reg_read(UC_X86_REG_CS)
                next_ip = address - (code_segment << 4) + size
                engine.reg_write(UC_X86_REG_EIP, next_ip & 0xFFFF)
            else:
                engine.reg_write(UC_X86_REG_EIP, (address + size) & UINT32_MASK)
            engine.emu_stop()

    def _on_memory_read(self, _engine, _access, address, size, _value, _user_data):
        try:
            if self.memory.is_pci_hole_range(address, size):
                self.memory.read(address, size)
                _engine.mem_write(address, b"\x00" * size)
                if self._io_trace is not None:
                    self._io_trace.append(
                        f"{self._current_instruction_address:08X}: "
                        f"MEM READ 0x{address:08X} ({size} byte(s)) "
                        "from unassigned PCI space -> zero"
                    )
                return
            self.memory.read(address, size)
        except MemoryAccessError as error:
            self._memory_error = error
            _engine.emu_stop()

    def _on_memory_write(self, _engine, _access, address, size, value, _user_data):
        try:
            self._syncing_from_engine = True
            if self.memory.is_pci_hole_range(address, size):
                self.memory.write(address, value.to_bytes(size, "little"))
                if self._io_trace is not None:
                    self._io_trace.append(
                        f"{self._current_instruction_address:08X}: "
                        f"MEM WRITE 0x{address:08X} "
                        f"({size} byte(s), value 0x{value:0{size * 2}X}) "
                        "to unassigned PCI space"
                    )
                return
            self.memory.write(address, value.to_bytes(size, "little"))
        except MemoryAccessError as error:
            self._memory_error = MemoryAccessError(
                f"{error} Write at 0x{address:08X} ({size} byte(s), "
                f"value 0x{value:0{size * 2}X}) from instruction "
                f"0x{self._current_instruction_address:08X}."
            )
            if self._io_trace is not None:
                self._io_trace.append(
                    f"{self._current_instruction_address:08X}: "
                    f"MEM WRITE 0x{address:08X} "
                    f"({size} byte(s), value 0x{value:0{size * 2}X}) "
                    f"ERROR: {error}"
                )
            _engine.emu_stop()
        finally:
            self._syncing_from_engine = False

    def _on_unmapped_memory_access(
        self,
        engine,
        access,
        address,
        size,
        _value,
        _user_data,
    ):
        if self.memory.is_pci_hole_address(address):
            page_address = address & ~(PAGE_SIZE - 1)
            if page_address not in self._pci_hole_pages:
                engine.mem_map(
                    page_address,
                    PAGE_SIZE,
                    UC_PROT_READ | UC_PROT_WRITE,
                )
                engine.mem_write(page_address, b"\x00" * PAGE_SIZE)
                self._pci_hole_pages.add(page_address)
            return True

        access_names = {
            UC_MEM_READ_UNMAPPED: "read",
            UC_MEM_WRITE_UNMAPPED: "write",
        }
        access_name = access_names.get(access, "memory access")
        access_detail = f"{size} byte(s)"
        if access == UC_MEM_WRITE_UNMAPPED:
            access_detail += (
                f", value 0x{_value & ((1 << (size * 8)) - 1):0{size * 2}X}"
            )
        opcode = " ".join(
            f"{byte:02X}" for byte in self._current_instruction_bytes
        )
        opcode_detail = f" (bytes {opcode})" if opcode else ""
        self._memory_error = MemoryAccessError(
            f"Unmapped memory {access_name} at 0x{address:08X} "
            f"({access_detail}) from instruction "
            f"0x{self._current_instruction_address:08X}"
            f"{opcode_detail}."
        )
        self._fault_address = self._current_instruction_address
        engine.emu_stop()
        return False

    def _on_port_in(self, engine, port, size, _user_data):
        try:
            value = self.io_bus.read(port, size)
        except IOPortAccessError as error:
            if self.bios_reset and not self.io_bus.has_read_handler(port):
                value = (1 << (size * 8)) - 1
                if self._io_trace is not None:
                    self._io_trace.append(
                        f"{self._current_instruction_address:08X}: "
                        f"IN{size * 8} 0x{port:04X} UNASSIGNED "
                        f"-> 0x{value:0{size * 2}X} (open bus)"
                    )
                    self._append_io_context(port)
                return value
            if self._io_trace is not None:
                self._io_trace.append(
                    f"{self._current_instruction_address:08X}: "
                    f"IN{size * 8} 0x{port:04X} ERROR: {error}"
                )
                self._append_io_context()
            self._io_error = error
            engine.emu_stop()
            return (1 << (size * 8)) - 1
        if self._io_trace is not None:
            self._io_trace.append(
                f"{self._current_instruction_address:08X}: "
                f"IN{size * 8} 0x{port:04X} -> 0x{value:0{size * 2}X}"
            )
        return value

    def _on_port_out(self, engine, port, size, value, _user_data):
        try:
            rom_mapping_enabled = (
                self.memory._bios_rom_enabled,
                self.memory._mcpx_bootrom_enabled,
            )
            self.io_bus.write(port, size, value)
            if self._io_trace is not None:
                self._io_trace.append(
                    f"{self._current_instruction_address:08X}: "
                    f"OUT{size * 8} 0x{port:04X} <- 0x{value:0{size * 2}X}"
                )
            if (
                self.memory._bios_rom_enabled,
                self.memory._mcpx_bootrom_enabled,
            ) != rom_mapping_enabled:
                self._mapping_dirty = True
        except IOPortAccessError as error:
            if self.bios_reset and not self.io_bus.has_write_handler(port):
                if self._io_trace is not None:
                    self._io_trace.append(
                        f"{self._current_instruction_address:08X}: "
                        f"OUT{size * 8} 0x{port:04X} "
                        f"0x{value:0{size * 2}X} UNASSIGNED "
                        "(write ignored)"
                    )
                    self._append_io_context(port)
                return
            if self._io_trace is not None:
                self._io_trace.append(
                    f"{self._current_instruction_address:08X}: "
                    f"OUT{size * 8} 0x{port:04X} "
                    f"0x{value:0{size * 2}X} ERROR: {error}"
                )
                self._append_io_context()
            self._io_error = error
            engine.emu_stop()

    def _append_io_context(self, port):
        if port in self._io_context_ports:
            return
        self._io_context_ports.add(port)
        self._append_recent_registers("the I/O access")

    def _append_recent_registers(self, context):
        self._io_trace.append(
            f"Recent CPU registers before {context} "
            "(last 8 instructions):"
        )
        for address, values in self._io_context:
            registers = " ".join(
                f"{name}={value:08X}" for name, value in values
            )
            self._io_trace.append(f"  {address:08X}: {registers}")

    def _sync_registers_to_engine(self):
        for name, register_id in UNICORN_REGISTER_IDS.items():
            self.engine.reg_write(register_id, self.registers[name] & UINT32_MASK)
        self.engine.reg_write(UC_X86_REG_EIP, self.eip & UINT32_MASK)

    def _sync_registers_from_engine(self):
        for name, register_id in UNICORN_REGISTER_IDS.items():
            self.registers[name] = self.engine.reg_read(register_id) & UINT32_MASK
        self.eip = self.engine.reg_read(UC_X86_REG_EIP) & UINT32_MASK

    @property
    def eflags(self):
        return self.engine.reg_read(UC_X86_REG_EFLAGS) & UINT32_MASK

    def reset(self, entry_point=None):
        if entry_point is None:
            entry_point = REAL_MODE_RESET_IP if self.bios_reset else 0
        if not isinstance(entry_point, int):
            raise TypeError("Entry point must be an integer.")
        mapped_entry = (
            (REAL_MODE_BIOS_CS << 4) + entry_point
            if self.bios_reset
            else entry_point
        )
        if not self.memory.is_mapped(mapped_entry):
            raise MemoryAccessError("Entry point must be in mapped memory.")

        self._refresh_memory_mappings()
        for register in self.registers:
            self.registers[register] = 0
        self.eip = entry_point
        self.halted = False
        self._instruction_count = 0
        self._io_context.clear()
        self._io_context_ports.clear()
        self._fault_address = None
        self._mapping_dirty = False
        self.engine.reg_write(UC_X86_REG_EFLAGS, 0x2)
        if self.bios_reset:
            self.engine.reg_write(UC_X86_REG_CR0, PENTIUM3_RESET_CR0)
        if self.mode == UC_MODE_16:
            self.engine.reg_write(
                UC_X86_REG_CS, REAL_MODE_BIOS_CS if self.bios_reset else 0
            )
            for segment_register in (
                UC_X86_REG_DS,
                UC_X86_REG_ES,
                UC_X86_REG_FS,
                UC_X86_REG_GS,
                UC_X86_REG_SS,
            ):
                self.engine.reg_write(segment_register, 0)
        self._sync_registers_to_engine()

    def _execute(self, instruction_limit):
        self._refresh_memory_mappings()
        self._sync_registers_to_engine()
        self._instruction_count = 0
        self._last_opcode = None
        self._memory_error = None
        self._io_error = None
        self._fault_address = None
        self._mapping_dirty = False
        execution_error = None
        while True:
            remaining = instruction_limit - self._instruction_count
            if remaining <= 0:
                break
            try:
                self.engine.emu_start(
                    self.eip,
                    ADDRESS_SPACE_SIZE,
                    count=remaining,
                )
            except UcError as error:
                execution_error = error
                break
            self._sync_registers_from_engine()
            if self._memory_error is not None or self._io_error is not None:
                break
            if self._mapping_dirty:
                self._mapping_dirty = False
                self._refresh_memory_mappings()
                continue
            break

        self._sync_registers_from_engine()

        if self._memory_error is not None:
            raise self._memory_error
        if self._io_error is not None:
            raise self._io_error
        if execution_error is not None:
            address = (
                self._fault_address if self._fault_address is not None else self.eip
            )
            try:
                opcode = self.memory.read_u8(address)
                opcode_text = f"0x{opcode:02X}"
            except MemoryAccessError:
                opcode_text = "unmapped instruction"
            raise CPUExecutionError(
                f"CPU error at 0x{address:08X} ({opcode_text}): {execution_error}"
            ) from execution_error
        return self._instruction_count

    def step(self):
        if self.halted:
            return "HLT"
        self._execute(1)
        if self.halted:
            return "HLT"
        if self._last_opcode == 0x90:
            return "NOP"
        return "x86 instruction"

    def run(self, max_instructions=10000):
        if not isinstance(max_instructions, int) or max_instructions <= 0:
            raise ValueError("Instruction limit must be a positive integer.")
        if self.halted:
            return 0

        executed = self._execute(max_instructions)
        if self.halted:
            return executed
        if executed >= max_instructions:
            raise ExecutionLimitError(
                f"CPU did not halt within {max_instructions} instructions."
            )
        return executed

    def trace(self, max_instructions=32):
        if not isinstance(max_instructions, int) or max_instructions <= 0:
            raise ValueError("Instruction limit must be a positive integer.")

        lines = []
        if self.halted:
            return ["Trace stopped: CPU is halted."]

        self._trace_lines = lines
        try:
            executed = self._execute(max_instructions)
        except (CPUExecutionError, IOPortAccessError, MemoryAccessError) as error:
            lines.append(f"ERROR: {error}")
            return lines
        finally:
            self._trace_lines = None

        if self.halted:
            lines.append("Trace stopped: CPU halted.")
        elif executed >= max_instructions:
            lines.append(f"Trace limit reached ({max_instructions} instructions).")
        return lines


class XboxCore:
    """CPU, RAM, port-I/O bus, and a user-supplied BIOS mapping."""

    EEPROM_ADDRESS = 0x54
    EEPROM_SIZE = 256

    def __init__(self, ram_size=RAM_SIZE):
        self.memory = Memory(ram_size, pci_hole=True)
        self.io_bus = IOPortBus()
        self.smbus = SMBusController(self.io_bus)
        self.dvd_drive = ATAPIDVDDrive(self.io_bus)
        self.eeprom = I2CDevice(
            self.EEPROM_ADDRESS,
            b"\x00" * self.EEPROM_SIZE,
        )
        self.smbus.add_device(self.EEPROM_ADDRESS, self.eeprom)
        self.pci = PCIConfigMechanism1(self.io_bus)
        self._register_xbox_pci_identities()
        self.cpu = UnicornCPU(self.memory, io_bus=self.io_bus)
        self._bios_cpu = None
        self.bios_base = None
        self.bios_size = 0
        self.mcpx_bootrom_size = 0
        self.xbe = None
        self._xbe_execution_started = False

    def _register_xbox_pci_identities(self):
        for (
            bus,
            device,
            function,
            vendor_id,
            device_id,
            revision,
            class_code,
        ) in XBOX_PCI_IDENTITIES:
            config = bytearray(self.pci.CONFIG_SPACE_SIZE)
            config[0:2] = vendor_id.to_bytes(2, "little")
            config[2:4] = device_id.to_bytes(2, "little")
            config[8] = revision
            config[10:12] = class_code.to_bytes(2, "little")
            if (bus, device, function) == (0, 9, 0):
                config[4:6] = (0x0001).to_bytes(2, "little")
                config[9] = 0x80
            if (bus, device, function) == (0, 1, 1):
                config[0x14:0x18] = (
                    self.smbus.BASE_PORT | 1
                ).to_bytes(4, "little")
            if (bus, device, function) == (0, 1, 0):
                self.pci.add_device(
                    bus,
                    device,
                    function,
                    config,
                    write_handler=self._write_lpc_config,
                    reset_handler=self._reset_lpc,
                )
            elif (bus, device, function) == (0, 1, 1):
                self.pci.add_device(
                    bus,
                    device,
                    function,
                    config,
                    bar_sizes={0x14: self.smbus.REGION_SIZE},
                )
            else:
                self.pci.add_device(bus, device, function, config)

    def _write_lpc_config(self, offset, _size, value):
        if offset == 0x80 and value & 0x02:
            self.memory.set_mcpx_bootrom_enabled(False)

    def _reset_lpc(self):
        self.memory.set_mcpx_bootrom_enabled(True)

    def load_program(self, program, address=0):
        self.memory.write(address, program)
        self.cpu.reset(address)
        self._xbe_execution_started = False

    def load_bios(self, image):
        if not isinstance(image, (bytes, bytearray, memoryview)):
            raise TypeError("BIOS image must be bytes-like.")
        bios_image = bytes(image)
        if len(bios_image) < 16:
            raise ValueError("BIOS image must contain at least 16 bytes for the reset vector.")
        if len(bios_image) > MAX_BIOS_SIZE:
            raise ValueError(f"BIOS image cannot exceed {MAX_BIOS_SIZE // (1024 * 1024)} MiB.")

        bios_base = ADDRESS_SPACE_SIZE - len(bios_image)
        self.memory.map_rom(bios_base, bios_image)
        self.bios_base = bios_base
        self.bios_size = len(bios_image)
        self.reset()
        return BIOS_RESET_VECTOR

    def load_mcpx_bootrom(self, image):
        self.memory.map_mcpx_bootrom(image)
        self.mcpx_bootrom_size = MCPX_BOOTROM_SIZE
        self.reset()

    def load_eeprom(self, image):
        if not isinstance(image, (bytes, bytearray, memoryview)):
            raise TypeError("EEPROM image must be bytes-like.")
        payload = bytes(image)
        if len(payload) != self.EEPROM_SIZE:
            raise ValueError(
                f"Xbox EEPROM image must be exactly {self.EEPROM_SIZE} bytes."
            )
        self.eeprom.data[:] = payload

    def load_dvd_image(self, path):
        image = XboxDVDImage(path)
        previous = self.dvd_drive.insert(image)
        if previous is not None:
            previous.close()
        return image

    def unload_dvd_image(self):
        image = self.dvd_drive.eject()
        if image is not None:
            image.close()

    def close(self):
        self.unload_dvd_image()

    def save_eeprom(self):
        return bytes(self.eeprom.data)

    def read_xbe_kernel_thunks(self, max_entries=4096):
        if self.xbe is None:
            raise ValueError("Load an XBE before reading kernel thunks.")
        if not isinstance(max_entries, int) or max_entries <= 0:
            raise ValueError("Kernel thunk entry limit must be a positive integer.")
        address = self.xbe.kernel_thunk_address
        if address == 0:
            return ()

        thunks = []
        for index in range(max_entries):
            entry_address = address + index * 4
            if not self.memory.is_mapped(entry_address):
                break
            value = self.memory.read_u32(entry_address)
            if value == 0:
                break
            thunks.append(XBEKernelThunk(entry_address, value))
        return tuple(thunks)

    def get_xbe_import_report(self):
        if self.xbe is None:
            raise ValueError("Load an XBE before requesting its import report.")
        thunks = self.read_xbe_kernel_thunks()
        header = (
            f"XBE Entry Point: 0x{self.xbe.entry_point:08X}\n"
            f"XBE Image Base: 0x{self.xbe.image_base:08X}\n"
            f"Kernel Thunk Table: 0x{self.xbe.kernel_thunk_address:08X}\n"
            f"Thunk Entries: {len(thunks)}\n"
        )
        if not thunks:
            return header + "\nNo kernel thunk entries found."
        return header + "\n" + "\n".join(thunk.report_line() for thunk in thunks)

    def load_xbe(self, image):
        if not isinstance(image, (bytes, bytearray, memoryview)):
            raise TypeError("XBE image must be bytes-like.")
        payload = bytes(image)
        if payload[0:4] != b"XBEH":
            raise XBEFormatError("Invalid XBE signature.")
        if len(payload) < 0x15C:
            raise XBEFormatError("XBE header is truncated.")

        image_base = struct.unpack_from("<I", payload, 0x104)[0]
        header_size = struct.unpack_from("<I", payload, 0x108)[0]
        image_size = struct.unpack_from("<I", payload, 0x10C)[0]
        section_count = struct.unpack_from("<I", payload, 0x11C)[0]
        section_headers_address = struct.unpack_from("<I", payload, 0x120)[0]
        encoded_entry = struct.unpack_from("<I", payload, 0x128)[0]
        entry_point = encoded_entry ^ 0xA8FC57AB
        stack_commit = struct.unpack_from("<I", payload, 0x130)[0]
        kernel_thunk_address = struct.unpack_from("<I", payload, 0x158)[0]

        if header_size < 0x15C or header_size > len(payload):
            raise XBEFormatError("XBE header size is outside the file.")
        if section_count > 4096:
            raise XBEFormatError("XBE section count is unreasonable.")
        if image_size == 0:
            raise XBEFormatError("XBE image size is zero.")
        if image_base + image_size > ADDRESS_SPACE_SIZE:
            raise XBEFormatError("XBE image range exceeds the 32-bit address space.")
        if stack_commit == 0:
            stack_commit = DEFAULT_XBE_STACK_SIZE
        if stack_commit > self.memory.size:
            raise XBEFormatError("XBE stack size exceeds installed RAM.")
        stack_address = self.memory.size & ~0xF
        stack_base = stack_address - stack_commit
        if stack_base < 0:
            raise XBEFormatError("XBE stack does not fit in installed RAM.")

        section_table_offset = section_headers_address - image_base
        if section_headers_address < image_base:
            section_table_offset = section_headers_address
        if section_table_offset < 0:
            section_table_offset = 0

        section_entry_size = 0x24
        section_table_end = section_table_offset + section_count * section_entry_size
        if section_count and section_table_end > header_size:
            raise XBEFormatError("XBE section table exceeds the declared header.")
        if section_count and section_table_end > len(payload):
            raise XBEFormatError("XBE section table is outside the file.")

        sections = []
        for index in range(section_count):
            offset = section_table_offset + index * section_entry_size
            flags = struct.unpack_from("<I", payload, offset)[0]
            virtual_address = struct.unpack_from("<I", payload, offset + 4)[0]
            virtual_size = struct.unpack_from("<I", payload, offset + 8)[0]
            raw_address = struct.unpack_from("<I", payload, offset + 12)[0]
            raw_size = struct.unpack_from("<I", payload, offset + 16)[0]
            if raw_address + raw_size > len(payload):
                raise XBEFormatError(
                    f"XBE section {index} raw data is outside the file."
                )
            if virtual_address < image_base:
                raise XBEFormatError(
                    f"XBE section {index} virtual address is below the image base."
                )
            if virtual_address + virtual_size > image_base + image_size:
                raise XBEFormatError(
                    f"XBE section {index} exceeds the declared image range."
                )
            if virtual_address + virtual_size > ADDRESS_SPACE_SIZE:
                raise XBEFormatError(
                    f"XBE section {index} range exceeds the 32-bit address space."
                )
            if virtual_address + virtual_size > self.memory.size:
                raise XBEFormatError(
                    f"XBE section {index} does not fit in installed RAM."
                )
            if raw_size > virtual_size:
                raise XBEFormatError(
                    f"XBE section {index} raw size exceeds virtual size."
                )
            sections.append(
                XBESection(
                    flags,
                    virtual_address,
                    virtual_size,
                    raw_address,
                    raw_size,
                )
            )

        sorted_sections = sorted(
            sections,
            key=lambda section: section.virtual_address,
        )
        for previous, current in zip(sorted_sections, sorted_sections[1:]):
            if (
                previous.virtual_address + previous.virtual_size
                > current.virtual_address
            ):
                raise XBEFormatError("XBE virtual sections overlap.")
        for section in sections:
            section_end = section.virtual_address + section.virtual_size
            if (
                section.virtual_address < stack_address
                and section_end > stack_base
            ):
                raise XBEFormatError(
                    "XBE section overlaps the reserved launch stack."
                )

        if entry_point < image_base:
            raise XBEFormatError("Decoded XBE entry point is below the image base.")
        if entry_point >= image_base + image_size:
            raise XBEFormatError("Decoded XBE entry point is outside the image.")
        if not any(
            section.executable
            and
            section.virtual_address
            <= entry_point
            < section.virtual_address + section.virtual_size
            for section in sections
        ):
            raise XBEFormatError(
                "XBE entry point is not inside an executable loaded section."
            )
        if (
            kernel_thunk_address != 0
            and (
                kernel_thunk_address < image_base
                or kernel_thunk_address >= image_base + image_size
            )
        ):
            raise XBEFormatError("XBE kernel thunk table is outside the image.")

        for section in sections:
            if section.raw_size:
                self.memory.write(
                    section.virtual_address,
                    payload[section.raw_address : section.raw_address + section.raw_size],
                )
            if section.virtual_size > section.raw_size:
                zero_address = section.virtual_address + section.raw_size
                zero_size = section.virtual_size - section.raw_size
                self.memory.write(zero_address, b"\x00" * zero_size)
        self.memory.write(stack_base, b"\x00" * stack_commit)
        self.memory.set_xbe_section_permissions(sections)

        xbe = XBEImage(
            image_base,
            entry_point,
            sections,
            stack_address,
            0,
            kernel_thunk_address,
        )
        self.xbe = xbe
        self._xbe_execution_started = False
        self.cpu.reset(entry_point)
        self.cpu.registers["ESP"] = stack_address
        return xbe

    def reset(self, entry_point=None):
        if entry_point is None:
            entry_point = BIOS_RESET_VECTOR if self.bios_base is not None else 0
        self.pci.reset()
        self.smbus.reset()
        self.dvd_drive.reset()
        self.cpu.reset(entry_point)
        self._xbe_execution_started = False
        if self._bios_cpu is not None:
            self._bios_cpu.reset()

    def run(self, max_instructions=10000):
        return self.cpu.run(max_instructions)

    def start_xbe(self):
        if self.xbe is None:
            raise ValueError("Load an XBE before starting it.")
        self.reset(entry_point=self.xbe.entry_point)
        self.cpu.registers["ESP"] = self.xbe.stack_address
        self._xbe_execution_started = True

    def step_xbe(self):
        if self.xbe is None:
            raise ValueError("Load an XBE before stepping it.")
        if not self._xbe_execution_started:
            self.start_xbe()
        return self.cpu.trace(max_instructions=1)

    def trace_xbe(self, max_instructions=32):
        if self.xbe is None:
            raise ValueError("Load an XBE before tracing it.")
        if not isinstance(max_instructions, int) or max_instructions <= 0:
            raise ValueError("Trace instruction limit must be a positive integer.")
        self.start_xbe()
        return self.cpu.trace(max_instructions)

    def _dispatch_xbe_kernel_thunk(self, thunk):
        handler = XBOX_KERNEL_THUNK_HANDLERS.get(thunk.ordinal)
        if handler is None:
            return False

        argument_bytes, return_value = handler
        stack_pointer = self.cpu.registers["ESP"]
        return_address = self.memory.read_u32(stack_pointer)
        operation = XBOX_KERNEL_INTERLOCKED_THUNK_OPERATIONS.get(thunk.ordinal)
        if operation is not None:
            address = self.cpu.registers["ECX"]
            return_value = (
                self.memory.read_u32(address) + operation
            ) & UINT32_MASK
            self.memory.write_u32(address, return_value)
        if return_value is not None:
            self.cpu.registers["EAX"] = return_value
        self.cpu.registers["ESP"] = stack_pointer + 4 + argument_bytes
        self.cpu.eip = return_address
        return True

    def run_xbe(self, max_instructions=10000):
        if self.xbe is None:
            raise ValueError("Load an XBE before running it.")
        if not isinstance(max_instructions, int) or max_instructions <= 0:
            raise ValueError("Instruction limit must be a positive integer.")
        self.start_xbe()
        instructions_executed = 0
        while instructions_executed < max_instructions:
            try:
                instructions_executed += self.cpu.run(
                    max_instructions - instructions_executed
                )
                return instructions_executed
            except CPUExecutionError as error:
                instructions_executed += self.cpu._instruction_count
                fault_address = self.cpu.eip
                thunk = next(
                    (
                        entry
                        for entry in self.read_xbe_kernel_thunks()
                        if entry.raw_value == fault_address
                        and entry.ordinal is not None
                    ),
                    None,
                )
                if thunk is None:
                    raise
                if self._dispatch_xbe_kernel_thunk(thunk):
                    if instructions_executed >= max_instructions:
                        raise ExecutionLimitError(
                            f"CPU did not halt within {max_instructions} instructions."
                        ) from error
                    continue

                export_name = thunk.name or "unknown export"
                raise UnsupportedKernelExportError(
                    f"XBE called unsupported kernel export ordinal "
                    f"0x{thunk.ordinal:04X} ({export_name}) at "
                    f"0x{fault_address:08X}."
                ) from error
        raise ExecutionLimitError(
            f"CPU did not halt within {max_instructions} instructions."
        )

    def _get_bios_cpu(self):
        if self.bios_base is None:
            raise ValueError("Load a BIOS image before running or tracing it.")
        if self._bios_cpu is None:
            self._bios_cpu = UnicornCPU(
                self.memory,
                mode=UC_MODE_16,
                bios_reset=True,
                io_bus=self.io_bus,
            )
        return self._bios_cpu

    def run_bios(self, max_instructions=10000):
        if self.bios_base is None:
            raise ValueError("Load a BIOS image before running it.")
        if not isinstance(max_instructions, int) or max_instructions <= 0:
            raise ValueError("Instruction limit must be a positive integer.")
        return self._get_bios_cpu().run(max_instructions)

    def trace_bios_io(self, max_instructions=10000):
        if self.bios_base is None:
            raise ValueError("Load a BIOS image before tracing its I/O.")
        if not isinstance(max_instructions, int) or max_instructions <= 0:
            raise ValueError("Instruction limit must be a positive integer.")

        cpu = self._get_bios_cpu()
        self.reset()
        events = []
        cpu._io_trace = events
        try:
            instructions = cpu.run(max_instructions)
        except (
            CPUExecutionError,
            ExecutionLimitError,
            IOPortAccessError,
            MemoryAccessError,
        ) as error:
            if isinstance(error, ExecutionLimitError):
                cpu._append_recent_registers("the instruction limit")
            events.append(
                f"STOP EIP={cpu.eip:08X} after {cpu._instruction_count} "
                f"instruction(s): {error}"
            )
        else:
            events.append(
                f"HALT EIP={cpu.eip:08X} after {instructions} instruction(s)."
            )
        finally:
            cpu._io_trace = None
        return events

    def step_bios(self):
        lines = self._get_bios_cpu().trace(1)
        if lines and lines[-1].startswith("Trace limit reached"):
            return lines[:-1]
        return lines

    def get_bios_cpu_state(self):
        cpu = self._get_bios_cpu()
        registers = dict(cpu.registers)
        registers["EFLAGS"] = cpu.eflags
        return cpu.eip, registers

    def trace_bios(self, max_instructions=32):
        bios_cpu = self._get_bios_cpu()
        bios_cpu.reset()
        return bios_cpu.trace(max_instructions)
