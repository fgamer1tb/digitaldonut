# Emulator CPU

The emulator uses Unicorn's Pentium III-class x86 engine in 32-bit mode.
Install the dependency from the repository root and launch the UI:

```powershell
python -m pip install -r emu\requirements.txt
python -m emu
```

Use the same Python interpreter to install dependencies and launch the UI. For
example, with Python 3.15 selected through the Windows launcher:

```powershell
py -3.15 -m pip install -r emu\requirements.txt
py -3.15 -m emu
```

Windows users can also double-click `run-emulator.bat` from the repository
root. Run all emulator tests with the same interpreter using
`python -m unittest emu.test_core emu.test_emuxb emu.test_dvd`.

## Quick start

1. Launch the UI from the repository root and click **Power On** before running,
   tracing, or stepping a program.
2. Select a raw `.bin` file with **File → Select Homebrew/Test File...**. Use
   **File → Run Selected Binary**, **Trace Selected Binary**, or
   **Step Selected Binary**. The binary is loaded at address `0`.
3. Select an `.xbe` file the same way. Use **Run XBE**, **Trace XBE**, or
   **Step XBE** on the toolbar to inspect it. Trace and step are also available
   from the **Help** menu.
4. To inspect a BIOS, use **Load BIOS** and optionally load a separate
   512-byte MCPX image with **Load MCPX Boot ROM**. You can also mount an Xbox
   DVD image with **Load DVD**, then use **Trace BIOS**, **Run BIOS**, or
   **Step BIOS**. BIOS execution and DVD access do not yet mean the Xbox booted.

## Execution limits

The **Run** actions stop at `HLT` or after 10,000 instructions and report an
error if the limit is reached first. The **Trace** actions execute up to 32
instructions from their starting point. Each **Step** action executes one
instruction unless the CPU has halted or encounters an error.

The UI can load and run a raw `.bin` test program from address `0` in flat
32-bit mode using **File → Run Selected Binary**, trace up to 32 instructions
using **File → Trace Selected Binary**, or single-step it using **File → Step
Selected Binary**. Successive single steps preserve CPU position. This is not
XBE loading and does not provide an Xbox runtime.

The program-test CPU runs in flat 32-bit mode. BIOS tracing uses a separate
16-bit real-mode CPU starting at `F000:FFF0`, with the BIOS mirrored into the
real-mode address space. At most the BIOS's final 256 KiB are aliased into
`0xC0000`-`0xFFFFF`, leaving lower RAM accessible. Unicorn follows the BIOS's
GDT load, `CR0.PE` change, and far jump into protected mode. The reset-vector
alias approximates the processor's hidden reset CS base; it is not a complete
hardware reset model.

The CPU routes x86 `IN` and `OUT` instructions through `XboxCore.io_bus`.
PCI configuration mechanism 1 is registered at `0xCF8`-`0xCFF`; test devices
can be added with `XboxCore.pci.add_device`. Other unhandled ports stop
execution with an error in the normal CPU mode. During BIOS execution,
unassigned port reads return all ones and writes are ignored, matching xemu's
open-bus behavior ([source](https://github.com/xemu-project/xemu/blob/master/system/ioport.c)).
The core registers PCI identities for the Xbox host
bridge (`10DE:02A5`, revision `A1`) at `00:00.0`, LPC bridge (`10DE:01B2`,
revision `B2`) at `00:01.0`, and SMBus controller (`10DE:01B4`, revision `B1`)
at `00:01.1`. These PCI identities, LPC boot-ROM control, and minimal SMBus
transactions are supported, but most Xbox chipset behavior is not. An optional
512-byte MCPX boot ROM overlays the end of the BIOS at `0xFFFFFE00` and its
real-mode alias at `0x000FFE00`. The LPC bridge control at configuration offset
`0x80` disables only this overlay when bit 1 is set, revealing the main BIOS
bytes underneath; system reset reenables the overlay. The SMBus controller
exposes a 32-byte I/O region at `0xC000` through
PCI BAR1 and supports AMD756 byte-data transactions using the host address,
command, data, and start-bit registers. Success and protocol-error status are
modeled; other transaction types and interrupt signaling are not. PCI BAR1
sizing probes return the correct 32-byte I/O mask, but relocating the BAR is
not modeled yet. `I2CDevice` instances, including the synthetic EEPROM, can be
accessed by the guest SMBus address register.
`XboxCore` also attaches a default 256-byte EEPROM at I2C address `0x54`.
Unassigned memory above RAM is currently modeled as zero-filled PCI space;
writes are discarded so firmware can probe it without treating the range as
additional RAM. This is a placeholder for PCI memory devices not yet modeled.
The UI can load or save this EEPROM as a 256-byte binary image.
The read-only `XboxDVDImage` reader validates raw Xbox DVD images, reads
2048-byte sectors, and extracts files such as `default.xbe` from XDVDFS. An
ATAPI packet device is exposed at the legacy primary IDE ports and PCI
`00:09.0`; its polling PIO path supports device identification, inquiry,
capacity, TOC, sense, and sector reads. DMA and IDE interrupts are not modeled.
This does not complete BIOS DVD boot: additional Xbox chipset devices,
firmware-specific boot behavior, graphics, and kernel handoff remain missing.
The XBE loader validates the `XBEH` header, decodes the entry point, and maps
section raw data into Xbox virtual memory. It rejects section overlaps,
out-of-RAM sections, and entry points outside loaded sections before mapping
any bytes. It initializes ESP from the XBE stack-commit size (or a 64 KiB
default), reserves that RAM from section placement, and requires the entry
point to lie in an executable section. XBE section flags also set guest page
permissions: sections are readable, and writable/executable bits follow the
section header. The loader also records the XBE kernel thunk table address and
can enumerate sentinel-terminated thunk entries.
Kernel thunks marked with `0x80000000` are decoded to numeric Xbox kernel ordinals;
unmarked entries remain identified as raw unresolved values.
Verified names are available for a bounded set of common Xbox kernel exports;
other ordinals remain visibly unresolved rather than guessed.
The UI Help menu can open an XBE kernel import report with thunk addresses,
ordinals, and resolved or unresolved names.
When an XBE calls an unimplemented kernel thunk, execution stops with its
ordinal and known export name instead of only reporting an unmapped address.
`InterlockedDecrement` and `InterlockedIncrement` update the 32-bit value
addressed by ECX and return the updated value; guest thread concurrency is not
modeled.
`KeGetCurrentIrql` is minimally emulated as passive-level (`0`) because
interrupt levels are not modeled. `KeEnterCriticalRegion` and
`KeLeaveCriticalRegion` are no-ops because thread and APC delivery are not
modeled. `KeIsExecutingDpc` returns false because DPC execution is not
modeled. `KeTestAlertThread` returns false and removes its 4-byte `AlertMode`
argument from the guest stack; thread alert state is not modeled. Xbox runtime
loading is not implemented.
These IDs and revisions follow [xemu's Xbox PCI definitions](https://github.com/xemu-project/xemu/blob/master/hw/xbox/xbox_pci.c)
and [PCI ID definitions](https://github.com/xemu-project/xemu/blob/master/include/hw/pci/pci_ids.h).

The UI can run the BIOS from its 16-bit reset vector for up to 10,000
instructions, stopping at `HLT` or reporting an execution error/limit. This is
for observing BIOS behavior and does not mean the Xbox has booted successfully.
The Step BIOS control executes one instruction at a time. Run BIOS continues
from the current position; Reset restarts execution at the BIOS reset vector.
**Trace BIOS I/O** resets the platform and runs from the BIOS reset vector,
recording each guest `IN` and `OUT` with its instruction address, port, value,
including explicit open-bus behavior for unassigned ports. It records general
registers for the last eight instructions around those accesses to help identify
their source without dumping BIOS instruction bytes. A rejected BIOS memory
write includes its target, value, and source instruction address. If the
instruction limit is reached, the trace also includes recent register state.
Run XBE resets the CPU to the loaded XBE's entry point before execution, even
if the console was powered on or reset after the XBE was loaded.
The Help menu can single-step an XBE one instruction at a time, preserving its
CPU position between steps and restarting from the entry point after reset.
BIOS, binary, and XBE single-step output includes EIP, EFLAGS, the individual
x86 status flags, and general-purpose register values. Successful CPU, BIOS,
and XBE runs also show the final register state. Run error dialogs include the
current EIP, EFLAGS, status flags, and general-purpose registers to help
diagnose where execution stopped.
The Help menu can trace up to 32 executed instructions starting from the XBE
entry point; this also resets the CPU and initializes the XBE stack. Trace
windows can save their contents to a text file.

## Troubleshooting

If launch fails with `ModuleNotFoundError: No module named 'unicorn'`, install
the dependency for the same Python interpreter used to launch the UI. On
Windows, `py -0p` lists installed interpreters. For Python 3.15, run:

```powershell
py -3.15 -m pip install -r emu\requirements.txt
py -3.15 -c "import unicorn; print(unicorn.__version__)"
py -3.15 -m emu
```

Replace `3.15` with the interpreter version you intend to use.

This is not a complete Original Xbox emulator. XBE loading and execution are
partial; most kernel services and runtime loading are not implemented. Most
chipset behavior, graphics, and audio are also missing, so most commercial games
will not run. Loading, tracing, or running a BIOS does not mean it has booted.
