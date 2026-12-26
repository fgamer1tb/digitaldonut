import unittest
from unittest.mock import mock_open, patch

from emu.emuxb import OriginalXboxEmulatorUI
from emu.core import CPUExecutionError, XBEFormatError


class _Variable:
    def __init__(self, value):
        self.value = value

    def set(self, value):
        self.value = value


class _Core:
    def __init__(self):
        self.xbe = object()
        self.memory = type("Memory", (), {"size": 4096})()
        self.loaded_program = None
        self.loaded_dvd = None
        self.loaded_mcpx_bootrom = None
        self.load_program_calls = 0
        self.step_xbe_calls = 0
        self.cpu = type(
            "CPU",
            (),
            {
                "trace_limits": [],
                "registers": {
                    "EAX": 0,
                    "EBX": 0,
                    "ECX": 0,
                    "EDX": 0,
                    "ESI": 0,
                    "EDI": 0,
                    "EBP": 0,
                    "ESP": 0,
                    "EFLAGS": 2,
                },
                "eip": 0x10800,
                "eflags": 2,
                "trace": lambda cpu, max_instructions=32: (
                    cpu.trace_limits.append(max_instructions) or ["00: 90 NOP"]
                ),
            },
        )()

    def load_xbe(self, image):
        raise XBEFormatError("Invalid XBE signature.")

    def load_program(self, program):
        self.loaded_program = program
        self.load_program_calls += 1

    def load_dvd_image(self, path):
        self.loaded_dvd = path

    def load_mcpx_bootrom(self, image):
        self.loaded_mcpx_bootrom = image

    def run(self):
        return 1

    def run_bios(self):
        return 2

    def trace_bios_io(self):
        return [
            "000FFFF0: IN8 0x0060 -> 0x1C",
            "HALT EIP=000FFFF1 after 2 instruction(s).",
        ]

    def step_xbe(self):
        self.step_xbe_calls += 1
        return ["00010800: 90 NOP"]

    def step_bios(self):
        return ["000FFFF0: 90 NOP"]

    def get_bios_cpu_state(self):
        return 0x000FFFF1, dict(self.cpu.registers)


class ProgramSelectionTests(unittest.TestCase):
    def setUp(self):
        self.ui = OriginalXboxEmulatorUI.__new__(OriginalXboxEmulatorUI)
        self.ui.core = _Core()
        self.ui.program_path = "old.xbe"
        self.ui.bios_path = None
        self.ui.dvd_path = None
        self.ui.mcpx_bootrom_path = None
        self.ui.powered_on = False
        self.ui.program_var = _Variable("old.xbe")
        self.ui.dvd_var = _Variable("DVD: No image loaded")
        self.ui.mcpx_bootrom_var = _Variable("MCPX boot ROM: not loaded")
        self.ui.xbe_path = "old.xbe"
        self.ui.screen_var = _Variable("")
        self.ui.status_var = _Variable("")

    @patch("emu.emuxb.messagebox.showerror")
    @patch("emu.emuxb.filedialog.askopenfilename", return_value="invalid.xbe")
    @patch("builtins.open", mock_open(read_data=b"bad"))
    def test_failed_xbe_selection_keeps_existing_selection(self, *_):
        self.ui.select_program()

        self.assertEqual(self.ui.program_path, "old.xbe")
        self.assertEqual(self.ui.program_var.value, "old.xbe")
        self.assertEqual(self.ui.xbe_path, "old.xbe")
        self.assertIsNotNone(self.ui.core.xbe)

    @patch("emu.emuxb.filedialog.askopenfilename", return_value="program.bin")
    @patch("builtins.open", mock_open(read_data=b"\xF4"))
    def test_selecting_binary_disables_run_of_previous_xbe(self, _):
        self.ui.select_program()
        self.ui.run_xbe()

        self.assertEqual(self.ui.program_path, "program.bin")
        self.assertEqual(self.ui.program_var.value, "program.bin")
        self.assertEqual(self.ui.core.loaded_program, b"\xF4")
        self.assertIsNone(self.ui.xbe_path)
        self.assertEqual(self.ui.status_var.value, "Load an XBE file before running it")

    @patch("emu.emuxb.filedialog.askopenfilename", return_value="mcpx.bin")
    @patch("builtins.open", mock_open(read_data=b"\xCC" * 512))
    def test_select_mcpx_bootrom_loads_separate_image(self, *_):
        self.ui.select_mcpx_bootrom()

        self.assertEqual(self.ui.mcpx_bootrom_path, "mcpx.bin")
        self.assertEqual(self.ui.core.loaded_mcpx_bootrom, b"\xCC" * 512)
        self.assertEqual(
            self.ui.mcpx_bootrom_var.value,
            "MCPX boot ROM: mcpx.bin",
        )
        self.assertIn("mapped separately", self.ui.status_var.value)

    @patch("emu.emuxb.filedialog.askopenfilename", return_value="program.bin")
    @patch("builtins.open", mock_open(read_data=b"\xF4"))
    def test_selected_binary_can_be_run(self, *_):
        self.ui.powered_on = True
        self.ui.select_program()

        self.ui.run_selected_program()

        self.assertEqual(
            self.ui.status_var.value,
            "Binary program halted after 1 instructions.",
        )
        self.assertIn("EIP=00010800", self.ui.screen_var.value)

    @patch("emu.emuxb.filedialog.askopenfilename", return_value="program.bin")
    @patch("builtins.open", mock_open(read_data=b"\xF4"))
    def test_selected_binary_can_be_traced(self, *_):
        self.ui.powered_on = True
        self.ui.select_program()
        shown_trace = {}
        self.ui._show_trace_window = lambda title, lines: shown_trace.update(
            title=title,
            lines=lines,
        )

        self.ui.trace_selected_program()

        self.assertEqual(shown_trace["title"], "Binary Program Trace")
        self.assertEqual(shown_trace["lines"], ["00: 90 NOP"])
        self.assertEqual(
            self.ui.status_var.value,
            "Traced up to 32 instructions from address 0.",
        )

    @patch("emu.emuxb.filedialog.askopenfilename", return_value="program.bin")
    @patch("builtins.open", mock_open(read_data=b"\x90\xF4"))
    def test_binary_steps_preserve_position_between_clicks(self, *_):
        self.ui.powered_on = True
        self.ui.select_program()

        self.ui.step_selected_program()
        self.ui.step_selected_program()

        self.assertEqual(self.ui.core.cpu.trace_limits, [1, 1])
        self.assertEqual(self.ui.core.load_program_calls, 2)
        self.assertEqual(
            self.ui.status_var.value,
            "Executed one binary instruction.",
        )

    def test_xbe_success_status_reports_halt_not_instruction_limit(self):
        self.ui.powered_on = True
        self.ui.core.run_xbe = lambda: 5

        self.ui.run_xbe()

        self.assertEqual(
            self.ui.status_var.value,
            "XBE halted; Xbox runtime services are not fully emulated.",
        )
        self.assertIn("EIP=00010800", self.ui.screen_var.value)

    @patch("emu.emuxb.messagebox.showerror")
    def test_run_xbe_error_dialog_includes_registers(self, showerror):
        self.ui.powered_on = True

        def fail_run():
            raise CPUExecutionError("Unsupported instruction")

        self.ui.core.run_xbe = fail_run
        self.ui.run_xbe()

        self.assertIn("Unsupported instruction", showerror.call_args[0][1])
        self.assertIn("EIP=00010800", showerror.call_args[0][1])
        self.assertIn("EAX=00000000", showerror.call_args[0][1])

    @patch("emu.emuxb.messagebox.showerror")
    def test_run_binary_error_dialog_includes_registers(self, showerror):
        self.ui.powered_on = True
        self.ui.program_image = b"\xCC"
        self.ui.xbe_path = None

        def fail_run():
            raise CPUExecutionError("Unsupported instruction")

        self.ui.core.run = fail_run
        self.ui.run_selected_program()

        self.assertIn("Unsupported instruction", showerror.call_args[0][1])
        self.assertIn("EIP=00010800", showerror.call_args[0][1])
        self.assertIn("EAX=00000000", showerror.call_args[0][1])

    @patch("emu.emuxb.messagebox.showerror")
    def test_run_bios_error_dialog_includes_registers(self, showerror):
        self.ui.powered_on = True
        self.ui.bios_path = "bios.bin"

        def fail_run():
            raise CPUExecutionError("Unhandled I/O port")

        self.ui.core.run_bios = fail_run
        self.ui.run_bios()

        self.assertIn("Unhandled I/O port", showerror.call_args[0][1])
        self.assertIn("EIP=000FFFF1", showerror.call_args[0][1])
        self.assertIn("EAX=00000000", showerror.call_args[0][1])

    def test_step_xbe_shows_one_instruction(self):
        self.ui.powered_on = True

        self.ui.step_xbe()

        self.assertEqual(self.ui.core.step_xbe_calls, 1)
        self.assertIn("XBE SINGLE-STEP\n00010800: 90 NOP", self.ui.screen_var.value)
        self.assertIn("EIP=00010800", self.ui.screen_var.value)
        self.assertIn("EAX=00000000", self.ui.screen_var.value)
        self.assertIn("EFLAGS=00000002", self.ui.screen_var.value)
        self.assertIn(
            "CF=0 PF=0 AF=0 ZF=0 SF=0 TF=0 IF=0 DF=0 OF=0",
            self.ui.screen_var.value,
        )
        self.assertEqual(
            self.ui.status_var.value,
            "Executed one XBE instruction.",
        )

    def test_run_bios_shows_final_registers(self):
        self.ui.powered_on = True
        self.ui.bios_path = "bios.bin"

        self.ui.run_bios()

        self.assertIn("BIOS HALTED\n2 instructions executed", self.ui.screen_var.value)
        self.assertIn("EIP=000FFFF1", self.ui.screen_var.value)
        self.assertIn("EAX=00000000", self.ui.screen_var.value)

    def test_trace_bios_io_displays_captured_operations(self):
        self.ui.powered_on = True
        self.ui.bios_path = "bios.bin"
        shown_trace = {}
        self.ui._show_trace_window = lambda title, lines: shown_trace.update(
            title=title,
            lines=lines,
        )

        self.ui.trace_bios_io()

        self.assertEqual(shown_trace["title"], "BIOS Port I/O Trace")
        self.assertIn("IN8 0x0060 -> 0x1C", shown_trace["lines"][0])
        self.assertIn("1 port operations", self.ui.screen_var.value)
        self.assertIn("Captured 1 BIOS port I/O operations", self.ui.status_var.value)

    def test_step_bios_shows_instruction_and_registers(self):
        self.ui.powered_on = True
        self.ui.bios_path = "bios.bin"

        self.ui.step_bios()

        self.assertIn("BIOS SINGLE-STEP\n000FFFF0: 90 NOP", self.ui.screen_var.value)
        self.assertIn("EIP=000FFFF1", self.ui.screen_var.value)
        self.assertIn("EAX=00000000", self.ui.screen_var.value)
        self.assertEqual(
            self.ui.status_var.value,
            "Executed one BIOS instruction.",
        )

    @patch("emu.emuxb.filedialog.asksaveasfilename", return_value="trace.txt")
    def test_save_trace_writes_lines_to_text_file(self, _):
        with patch("builtins.open", mock_open()) as open_file:
            self.ui.save_trace(["first instruction", "second instruction"])

        open_file.assert_called_once_with("trace.txt", "w", encoding="utf-8")
        open_file().write.assert_called_once_with(
            "first instruction\nsecond instruction"
        )
        self.assertEqual(self.ui.status_var.value, "Saved execution trace.")

    def test_save_trace_cancel_does_not_create_file(self):
        with (
            patch("emu.emuxb.filedialog.asksaveasfilename", return_value=""),
            patch("builtins.open", mock_open()) as open_file,
        ):
            self.ui.save_trace(["instruction"])

        open_file.assert_not_called()
        self.assertEqual(self.ui.status_var.value, "")

    def test_save_trace_reports_write_error(self):
        with (
            patch(
                "emu.emuxb.filedialog.asksaveasfilename",
                return_value="trace.txt",
            ),
            patch("builtins.open", side_effect=OSError("disk full")),
            patch("emu.emuxb.messagebox.showerror") as showerror,
        ):
            self.ui.save_trace(["instruction"])

        showerror.assert_called_once()
        self.assertIn("disk full", showerror.call_args[0][1])
        self.assertEqual(self.ui.status_var.value, "Trace save failed.")

    @patch("emu.emuxb.filedialog.askopenfilename", return_value="disc.iso")
    def test_select_dvd_mounts_image_and_updates_status(self, _):
        self.ui.select_dvd()

        self.assertEqual(self.ui.core.loaded_dvd, "disc.iso")
        self.assertEqual(self.ui.dvd_path, "disc.iso")
        self.assertEqual(self.ui.dvd_var.value, "DVD: disc.iso")
        self.assertIn("DVD IMAGE MOUNTED", self.ui.screen_var.value)
        self.assertIn("full BIOS boot is not yet supported", self.ui.status_var.value)

    @patch("emu.emuxb.messagebox.showerror")
    @patch("emu.emuxb.filedialog.askopenfilename", return_value="bad.iso")
    def test_failed_dvd_mount_keeps_previous_selection(self, _dialog, showerror):
        self.ui.dvd_path = "old.iso"
        self.ui.dvd_var.set("DVD: old.iso")

        def fail_load(_path):
            raise ValueError("No XDVDFS volume descriptor found.")

        self.ui.core.load_dvd_image = fail_load
        self.ui.select_dvd()

        self.assertEqual(self.ui.dvd_path, "old.iso")
        self.assertEqual(self.ui.dvd_var.value, "DVD: old.iso")
        showerror.assert_called_once()
        self.assertIn("No XDVDFS", showerror.call_args[0][1])


if __name__ == "__main__":
    unittest.main()
