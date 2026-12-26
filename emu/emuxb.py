import os
import tkinter as tk
from tkinter import filedialog, messagebox

if __package__:
    from .core import (
        BIOS_RESET_VECTOR,
        MCPX_BOOTROM_SIZE,
        MAX_BIOS_SIZE,
        CPUExecutionError,
        ExecutionLimitError,
        IOPortAccessError,
        MemoryAccessError,
        XboxCore,
        XBEFormatError,
    )
else:
        from core import (
            BIOS_RESET_VECTOR,
            MCPX_BOOTROM_SIZE,
            MAX_BIOS_SIZE,
            CPUExecutionError,
            ExecutionLimitError,
            IOPortAccessError,
            MemoryAccessError,
            XboxCore,
            XBEFormatError,
        )


COLORS = {
    "background": "#101810",
    "panel": "#1B281D",
    "screen": "#050805",
    "green": "#35B85A",
    "green_light": "#55D879",
    "text": "#F1F4F1",
    "muted": "#A8B5AA",
}

CONTROL_COLORS = {
    "A": "#35B85A",
    "B": "#D84A4A",
    "X": "#4389D8",
    "Y": "#D9B52E",
}


class OriginalXboxEmulatorUI(tk.Tk):
    """Tk frontend for the partial CPU and RAM prototype."""

    def __init__(self):
        super().__init__()
        self.title("Original Xbox Emulator - UI Prototype")
        self.configure(bg=COLORS["background"])
        self.geometry("960x680")
        self.minsize(800, 600)

        self.program_path = None
        self.program_image = None
        self.program_step_started = False
        self.bios_path = None
        self.mcpx_bootrom_path = None
        self.dvd_path = None
        self.eeprom_path = None
        self.xbe_path = None
        self.powered_on = False
        self.active_controls = set()
        self.controller_buttons = {}
        self.core = XboxCore()
        self.key_map = {
            "Up": "D-Pad Up",
            "Down": "D-Pad Down",
            "Left": "D-Pad Left",
            "Right": "D-Pad Right",
            "a": "A",
            "b": "B",
            "x": "X",
            "y": "Y",
            "Return": "Start",
            "BackSpace": "Back",
        }

        self.program_var = tk.StringVar(value="No program selected")
        self.bios_var = tk.StringVar(value="No BIOS loaded")
        self.mcpx_bootrom_var = tk.StringVar(value="MCPX boot ROM: not loaded")
        self.dvd_var = tk.StringVar(value="DVD: No image loaded")
        self.eeprom_var = tk.StringVar(value="EEPROM: 256-byte blank")
        self.screen_var = tk.StringVar(
            value="CPU/MEMORY CORE READY\nLoad a BIOS image or run the built-in CPU test"
        )
        self.status_var = tk.StringVar(
            value="Xbox BIOS boot is incomplete; BIOS and DVD images are user-supplied."
        )

        self._create_menu()
        self._create_layout()
        self.bind_all("<KeyPress>", self._on_key_press)
        self.bind_all("<KeyRelease>", self._on_key_release)
        self.protocol("WM_DELETE_WINDOW", self.close)
        self.update_idletasks()
        width, height = 960, 680
        x = (self.winfo_screenwidth() - width) // 2
        y = (self.winfo_screenheight() - height) // 2
        self.geometry(f"{width}x{height}+{x}+{y}")

    def _create_menu(self):
        menu_bar = tk.Menu(self)
        file_menu = tk.Menu(menu_bar, tearoff=False)
        file_menu.add_command(label="Load BIOS Image...", command=self.select_bios)
        file_menu.add_command(
            label="Load MCPX Boot ROM...",
            command=self.select_mcpx_bootrom,
        )
        file_menu.add_command(
            label="Load Xbox DVD Image...",
            command=self.select_dvd,
        )
        file_menu.add_command(label="Load Xbox EEPROM...", command=self.select_eeprom)
        file_menu.add_command(label="Save Xbox EEPROM...", command=self.save_eeprom)
        file_menu.add_command(label="Select Homebrew/Test File...", command=self.select_program)
        file_menu.add_command(
            label="Run Selected Binary",
            command=self.run_selected_program,
        )
        file_menu.add_command(
            label="Trace Selected Binary",
            command=self.trace_selected_program,
        )
        file_menu.add_command(
            label="Step Selected Binary",
            command=self.step_selected_program,
        )
        file_menu.add_separator()
        file_menu.add_command(label="Exit", command=self.close)
        menu_bar.add_cascade(label="File", menu=file_menu)

        help_menu = tk.Menu(menu_bar, tearoff=False)
        help_menu.add_command(label="About", command=self.show_about)
        help_menu.add_command(
            label="XBE Kernel Imports",
            command=self.show_xbe_import_report,
        )
        help_menu.add_command(
            label="Trace XBE from Entry Point",
            command=self.trace_xbe,
        )
        help_menu.add_command(
            label="Step XBE",
            command=self.step_xbe,
        )
        help_menu.add_command(
            label="Trace BIOS Port I/O",
            command=self.trace_bios_io,
        )
        menu_bar.add_cascade(label="Help", menu=help_menu)
        self.configure(menu=menu_bar)

    def _create_layout(self):
        header = tk.Frame(self, bg=COLORS["background"], padx=20, pady=14)
        header.grid(row=0, column=0, sticky="ew")
        tk.Label(
            header,
            text="ORIGINAL XBOX",
            bg=COLORS["background"],
            fg=COLORS["green_light"],
            font=("Arial", 19, "bold"),
        ).pack(side="left")
        tk.Label(
            header,
            text="PENTIUM III-CLASS X86 ENGINE",
            bg=COLORS["background"],
            fg=COLORS["muted"],
            font=("Arial", 10, "bold"),
        ).pack(side="left", padx=14, pady=(5, 0))

        toolbar = tk.Frame(self, bg=COLORS["panel"], padx=14, pady=10)
        toolbar.grid(row=1, column=0, sticky="ew", padx=16, pady=(0, 12))
        first_button_row = tk.Frame(toolbar, bg=COLORS["panel"])
        first_button_row.pack(fill="x")
        second_button_row = tk.Frame(toolbar, bg=COLORS["panel"])
        second_button_row.pack(fill="x", pady=(6, 0))
        third_button_row = tk.Frame(toolbar, bg=COLORS["panel"])
        third_button_row.pack(fill="x", pady=(6, 0))
        tk.Button(
            first_button_row,
            text="Select Homebrew/Test File",
            command=self.select_program,
            bg=COLORS["green"],
            fg="#071009",
            activebackground=COLORS["green_light"],
            font=("Arial", 10, "bold"),
            relief="flat",
            padx=10,
            pady=6,
        ).pack(side="left")
        tk.Button(
            first_button_row,
            text="Run CPU Test",
            command=self.run_core_test,
            bg="#304333",
            fg=COLORS["text"],
            activebackground="#426449",
            font=("Arial", 10, "bold"),
            relief="flat",
            padx=10,
            pady=6,
        ).pack(side="left", padx=(8, 0))
        tk.Button(
            first_button_row,
            text="Run XBE",
            command=self.run_xbe,
            bg="#304333",
            fg=COLORS["text"],
            activebackground="#426449",
            font=("Arial", 10, "bold"),
            relief="flat",
            padx=10,
            pady=6,
        ).pack(side="left", padx=(8, 0))
        tk.Button(
            second_button_row,
            text="Load BIOS",
            command=self.select_bios,
            bg="#304333",
            fg=COLORS["text"],
            activebackground="#426449",
            font=("Arial", 10, "bold"),
            relief="flat",
            padx=10,
            pady=6,
        ).pack(side="left")
        tk.Button(
            second_button_row,
            text="Load MCPX Boot ROM",
            command=self.select_mcpx_bootrom,
            bg="#304333",
            fg=COLORS["text"],
            activebackground="#426449",
            font=("Arial", 10, "bold"),
            relief="flat",
            padx=10,
            pady=6,
        ).pack(side="left", padx=(8, 0))
        tk.Button(
            second_button_row,
            text="Trace BIOS",
            command=self.trace_bios,
            bg="#304333",
            fg=COLORS["text"],
            activebackground="#426449",
            font=("Arial", 10, "bold"),
            relief="flat",
            padx=10,
            pady=6,
        ).pack(side="left")
        tk.Button(
            second_button_row,
            text="Trace BIOS I/O",
            command=self.trace_bios_io,
            bg="#304333",
            fg=COLORS["text"],
            activebackground="#426449",
            font=("Arial", 10, "bold"),
            relief="flat",
            padx=10,
            pady=6,
        ).pack(side="left", padx=(8, 0))
        tk.Button(
            first_button_row,
            text="Trace XBE",
            command=self.trace_xbe,
            bg="#304333",
            fg=COLORS["text"],
            activebackground="#426449",
            font=("Arial", 10, "bold"),
            relief="flat",
            padx=10,
            pady=6,
        ).pack(side="left", padx=(8, 0))
        tk.Button(
            first_button_row,
            text="Step XBE",
            command=self.step_xbe,
            bg="#304333",
            fg=COLORS["text"],
            activebackground="#426449",
            font=("Arial", 10, "bold"),
            relief="flat",
            padx=10,
            pady=6,
        ).pack(side="left", padx=(8, 0))
        tk.Button(
            second_button_row,
            text="Run BIOS",
            command=self.run_bios,
            bg="#304333",
            fg=COLORS["text"],
            activebackground="#426449",
            font=("Arial", 10, "bold"),
            relief="flat",
            padx=10,
            pady=6,
        ).pack(side="left")
        tk.Button(
            second_button_row,
            text="Step BIOS",
            command=self.step_bios,
            bg="#304333",
            fg=COLORS["text"],
            activebackground="#426449",
            font=("Arial", 10, "bold"),
            relief="flat",
            padx=10,
            pady=6,
        ).pack(side="left", padx=(8, 0))
        tk.Button(
            third_button_row,
            text="Load DVD",
            command=self.select_dvd,
            bg="#304333",
            fg=COLORS["text"],
            activebackground="#426449",
            font=("Arial", 10, "bold"),
            relief="flat",
            padx=10,
            pady=6,
        ).pack(side="left")
        tk.Button(
            third_button_row,
            text="Load EEPROM",
            command=self.select_eeprom,
            bg="#304333",
            fg=COLORS["text"],
            activebackground="#426449",
            font=("Arial", 10, "bold"),
            relief="flat",
            padx=10,
            pady=6,
        ).pack(side="left")
        tk.Button(
            third_button_row,
            text="Save EEPROM",
            command=self.save_eeprom,
            bg="#304333",
            fg=COLORS["text"],
            activebackground="#426449",
            font=("Arial", 10, "bold"),
            relief="flat",
            padx=10,
            pady=6,
        ).pack(side="left", padx=(8, 0))
        self.power_button = tk.Button(
            third_button_row,
            text="Power On",
            command=self.toggle_power,
            bg="#304333",
            fg=COLORS["text"],
            activebackground="#426449",
            font=("Arial", 10, "bold"),
            relief="flat",
            padx=12,
            pady=6,
        )
        self.power_button.pack(side="left", padx=(10, 0))
        tk.Button(
            third_button_row,
            text="Reset",
            command=self.reset_console,
            bg="#304333",
            fg=COLORS["text"],
            activebackground="#426449",
            font=("Arial", 10, "bold"),
            relief="flat",
            padx=12,
            pady=6,
        ).pack(side="left", padx=(8, 0))
        file_status = tk.Frame(toolbar, bg=COLORS["panel"])
        file_status.pack(fill="x", pady=(8, 0))
        tk.Label(
            file_status,
            textvariable=self.bios_var,
            bg=COLORS["panel"],
            fg=COLORS["muted"],
            font=("Arial", 9),
            anchor="e",
            wraplength=700,
        ).pack(fill="x")
        tk.Label(
            file_status,
            textvariable=self.program_var,
            bg=COLORS["panel"],
            fg=COLORS["muted"],
            font=("Arial", 9),
            anchor="e",
            wraplength=700,
        ).pack(fill="x")
        tk.Label(
            file_status,
            textvariable=self.mcpx_bootrom_var,
            bg=COLORS["panel"],
            fg=COLORS["muted"],
            font=("Arial", 9),
            anchor="e",
            wraplength=700,
        ).pack(fill="x")
        tk.Label(
            file_status,
            textvariable=self.dvd_var,
            bg=COLORS["panel"],
            fg=COLORS["muted"],
            font=("Arial", 9),
            anchor="e",
            wraplength=700,
        ).pack(fill="x")
        tk.Label(
            file_status,
            textvariable=self.eeprom_var,
            bg=COLORS["panel"],
            fg=COLORS["muted"],
            font=("Arial", 9),
            anchor="e",
            wraplength=700,
        ).pack(fill="x")

        body = tk.Frame(self, bg=COLORS["background"], padx=16)
        body.grid(row=2, column=0, sticky="nsew")
        body.grid_columnconfigure(0, weight=3)
        body.grid_columnconfigure(1, weight=2)
        body.grid_rowconfigure(0, weight=1)

        display_panel = tk.Frame(body, bg=COLORS["panel"], padx=12, pady=12)
        display_panel.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        display_panel.grid_rowconfigure(0, weight=1)
        display_panel.grid_columnconfigure(0, weight=1)
        self.display = tk.Frame(
            display_panel,
            bg=COLORS["screen"],
            highlightbackground="#344636",
            highlightthickness=1,
        )
        self.display.grid(row=0, column=0, sticky="nsew")
        tk.Label(
            self.display,
            textvariable=self.screen_var,
            bg=COLORS["screen"],
            fg=COLORS["green_light"],
            font=("Consolas", 16, "bold"),
            justify="center",
        ).place(relx=0.5, rely=0.5, anchor="center")
        tk.Label(
            display_panel,
            text="Keyboard: arrows, A/B/X/Y, Enter (Start), Backspace (Back)",
            bg=COLORS["panel"],
            fg=COLORS["muted"],
            font=("Arial", 9),
        ).grid(row=1, column=0, sticky="w", pady=(10, 0))

        controller_panel = tk.Frame(body, bg=COLORS["panel"], padx=12, pady=12)
        controller_panel.grid(row=0, column=1, sticky="nsew")
        for column in range(6):
            controller_panel.grid_columnconfigure(column, weight=1)
        tk.Label(
            controller_panel,
            text="CONTROLLER",
            bg=COLORS["panel"],
            fg=COLORS["text"],
            font=("Arial", 11, "bold"),
        ).grid(row=0, column=0, columnspan=3, pady=(0, 12))

        self._add_controller_button(controller_panel, "D-Pad Up", "UP", 1, 1)
        self._add_controller_button(controller_panel, "D-Pad Left", "LEFT", 2, 0)
        self._add_controller_button(controller_panel, "D-Pad Down", "DOWN", 2, 1)
        self._add_controller_button(controller_panel, "D-Pad Right", "RIGHT", 2, 2)

        self._add_controller_button(controller_panel, "Y", "Y", 1, 4)
        self._add_controller_button(controller_panel, "X", "X", 2, 3)
        self._add_controller_button(controller_panel, "B", "B", 2, 5)
        self._add_controller_button(controller_panel, "A", "A", 3, 4)
        self._add_controller_button(controller_panel, "Back", "BACK", 4, 1)
        self._add_controller_button(controller_panel, "Start", "START", 4, 2)

        tk.Label(
            controller_panel,
            text="On-screen and keyboard controls are visual only.",
            bg=COLORS["panel"],
            fg=COLORS["muted"],
            font=("Arial", 9),
            wraplength=250,
            justify="center",
        ).grid(row=5, column=0, columnspan=6, pady=(18, 0))

        status_bar = tk.Label(
            self,
            textvariable=self.status_var,
            bg="#0B100C",
            fg=COLORS["muted"],
            anchor="w",
            padx=16,
            pady=8,
            font=("Arial", 9),
        )
        status_bar.grid(row=3, column=0, sticky="ew", pady=(10, 0))
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

    def _add_controller_button(self, parent, name, text, row, column):
        color = CONTROL_COLORS.get(name, "#304333")
        button = tk.Button(
            parent,
            text=text,
            command=lambda control=name: self._pulse_control(control),
            width=7 if name.startswith("D-Pad") else 6,
            bg=color,
            fg="#071009" if name in {"A", "Y"} else COLORS["text"],
            activebackground=COLORS["green_light"],
            font=("Arial", 9, "bold"),
            relief="raised",
            bd=2,
            pady=7,
        )
        button.grid(row=row, column=column, padx=3, pady=3, sticky="nsew")
        self.controller_buttons[name] = button

    def select_program(self):
        path = filedialog.askopenfilename(
            parent=self,
            title="Select a legal homebrew or test file",
            filetypes=(
                ("Xbox executable", "*.xbe"),
                ("Binary test program", "*.bin"),
                ("All files", "*.*"),
            ),
        )
        if not path:
            return

        if path.lower().endswith(".xbe"):
            try:
                with open(path, "rb") as xbe_file:
                    xbe_image = xbe_file.read(64 * 1024 * 1024 + 1)
                xbe = self.core.load_xbe(xbe_image)
            except (OSError, TypeError, XBEFormatError) as error:
                messagebox.showerror("XBE Load Error", str(error), parent=self)
                self.status_var.set("XBE load failed.")
                return
            self.program_path = path
            self.program_image = None
            self.program_step_started = False
            self.program_var.set(os.path.basename(path))
            self.xbe_path = path
            try:
                thunk_count = len(self.core.read_xbe_kernel_thunks())
                named_thunks = sum(
                    thunk.name is not None
                    for thunk in self.core.read_xbe_kernel_thunks()
                )
            except (MemoryAccessError, ValueError):
                thunk_count = 0
                named_thunks = 0
            self.screen_var.set(
                f"XBE LOADED\nEntry: 0x{xbe.entry_point:08X}\n"
                f"Sections: {len(xbe.sections)} | "
                f"Kernel thunks: {thunk_count} ({named_thunks} named)"
            )
            self.status_var.set(
                f"XBE loaded at 0x{xbe.image_base:08X}; "
                "execution requires additional Xbox libraries."
            )
            return

        try:
            with open(path, "rb") as program_file:
                program = program_file.read(self.core.memory.size + 1)
            if not program:
                raise ValueError("Binary program is empty.")
            if len(program) > self.core.memory.size:
                raise ValueError(
                    f"Binary program cannot exceed {self.core.memory.size} bytes."
                )
            self.core.load_program(program)
        except (OSError, MemoryAccessError, TypeError, ValueError) as error:
            messagebox.showerror("Program Load Error", str(error), parent=self)
            self.status_var.set("Binary program load failed.")
            return

        self.program_path = path
        self.program_image = program
        self.program_step_started = False
        self.program_var.set(os.path.basename(path))
        self.xbe_path = None
        self.screen_var.set(
            f"BINARY LOADED\n{os.path.basename(path)}\n"
            f"Entry point: 0x00000000"
        )
        self.status_var.set(
            "Binary loaded at address 0; run it from File → Run Selected Binary."
        )

    def select_bios(self):
        path = filedialog.askopenfilename(
            parent=self,
            title="Select a BIOS image you are legally entitled to use",
            filetypes=(
                ("BIOS images", "*.bin *.rom *.bios"),
                ("All files", "*.*"),
            ),
        )
        if not path:
            return

        try:
            with open(path, "rb") as bios_file:
                bios_image = bios_file.read(MAX_BIOS_SIZE + 1)
            reset_vector = self.core.load_bios(bios_image)
        except (OSError, ValueError) as error:
            messagebox.showerror("BIOS Load Error", str(error), parent=self)
            self.status_var.set("BIOS load failed.")
            return

        self.bios_path = path
        self.program_step_started = False
        self.bios_var.set(f"BIOS: {os.path.basename(path)}")
        self.screen_var.set(
            f"BIOS MAPPED READ-ONLY\nReset vector: 0x{reset_vector:08X}\n"
            "BIOS trace starts in 16-bit reset mode"
        )
        self.status_var.set(
            f"BIOS mapped read-only at 0x{reset_vector:08X}; "
            "16-bit BIOS tracing is available."
        )

    def select_mcpx_bootrom(self):
        path = filedialog.askopenfilename(
            parent=self,
            title="Select an MCPX boot ROM image you are legally entitled to use",
            filetypes=(
                ("MCPX boot ROM images", "*.bin *.rom"),
                ("All files", "*.*"),
            ),
        )
        if not path:
            return

        try:
            with open(path, "rb") as bootrom_file:
                bootrom_image = bootrom_file.read(MCPX_BOOTROM_SIZE + 1)
            self.core.load_mcpx_bootrom(bootrom_image)
        except (OSError, TypeError, ValueError) as error:
            messagebox.showerror(
                "MCPX Boot ROM Load Error",
                str(error),
                parent=self,
            )
            self.status_var.set("MCPX boot ROM load failed.")
            return

        self.mcpx_bootrom_path = path
        self.mcpx_bootrom_var.set(
            f"MCPX boot ROM: {os.path.basename(path)}"
        )
        self.screen_var.set(
            f"MCPX BOOT ROM MAPPED\n{MCPX_BOOTROM_SIZE} bytes\n"
            "LPC configuration can disable its overlay"
        )
        self.status_var.set(
            "MCPX boot ROM mapped separately from the main BIOS."
        )

    def select_dvd(self):
        path = filedialog.askopenfilename(
            parent=self,
            title="Select a raw Xbox DVD image you are legally entitled to use",
            filetypes=(
                ("Xbox DVD images", "*.iso *.xiso"),
                ("All files", "*.*"),
            ),
        )
        if not path:
            return

        try:
            self.core.load_dvd_image(path)
        except (OSError, TypeError, ValueError) as error:
            messagebox.showerror("DVD Image Load Error", str(error), parent=self)
            self.status_var.set("DVD image load failed.")
            return

        self.dvd_path = path
        self.dvd_var.set(f"DVD: {os.path.basename(path)}")
        self.screen_var.set(
            f"DVD IMAGE MOUNTED\n{os.path.basename(path)}\n"
            "Read-only ATAPI drive"
        )
        self.status_var.set(
            "Raw Xbox DVD image mounted; full BIOS boot is not yet supported."
        )

    def select_eeprom(self):
        path = filedialog.askopenfilename(
            parent=self,
            title="Load a 256-byte Xbox EEPROM image",
            filetypes=(
                ("EEPROM images", "*.bin *.eeprom"),
                ("All files", "*.*"),
            ),
        )
        if not path:
            return

        try:
            with open(path, "rb") as eeprom_file:
                eeprom_image = eeprom_file.read(257)
            self.core.load_eeprom(eeprom_image)
        except (OSError, ValueError) as error:
            messagebox.showerror("EEPROM Load Error", str(error), parent=self)
            self.status_var.set("EEPROM load failed.")
            return

        self.eeprom_path = path
        self.eeprom_var.set(f"EEPROM: {os.path.basename(path)}")
        self.status_var.set(
            "Loaded 256-byte Xbox EEPROM at I2C address 0x54."
        )

    def save_eeprom(self):
        path = filedialog.asksaveasfilename(
            parent=self,
            title="Save Xbox EEPROM image",
            defaultextension=".bin",
            filetypes=(
                ("EEPROM images", "*.bin"),
                ("All files", "*.*"),
            ),
        )
        if not path:
            return

        try:
            with open(path, "wb") as eeprom_file:
                eeprom_file.write(self.core.save_eeprom())
        except OSError as error:
            messagebox.showerror("EEPROM Save Error", str(error), parent=self)
            self.status_var.set("EEPROM save failed.")
            return

        self.eeprom_path = path
        self.eeprom_var.set(f"EEPROM: {os.path.basename(path)}")
        self.status_var.set("Saved 256-byte Xbox EEPROM.")

    def _ready_screen(self):
        if self.bios_path is not None:
            dvd_status = (
                f"\nDVD image: {os.path.basename(self.dvd_path)}"
                if self.dvd_path is not None
                else "\nDVD image: none"
            )
            bootrom_status = (
                f"\nMCPX boot ROM: {os.path.basename(self.mcpx_bootrom_path)}"
                if self.mcpx_bootrom_path is not None
                else "\nMCPX boot ROM: none"
            )
            return (
                f"BIOS MAPPED READ-ONLY\nReset vector: 0x{BIOS_RESET_VECTOR:08X}\n"
                "BIOS trace starts in 16-bit reset mode"
                f"{dvd_status}"
                f"{bootrom_status}"
            )
        return "CPU/MEMORY CORE READY\nRun the built-in CPU test"

    def toggle_power(self):
        self.powered_on = not self.powered_on
        self.program_step_started = False
        if self.powered_on:
            self.core.reset()
            self.power_button.configure(text="Power Off", bg=COLORS["green"])
            self.screen_var.set(self._ready_screen())
            self.status_var.set("Powered on - CPU and RAM prototype ready")
        else:
            self.core.reset()
            self.power_button.configure(text="Power On", bg="#304333")
            self.status_var.set("Powered off")
            self.screen_var.set("POWERED OFF\nCPU and RAM reset")
            self.active_controls.clear()
            for button in self.controller_buttons.values():
                button.configure(relief="raised")

    def reset_console(self):
        self.core.reset()
        self.program_step_started = False
        self.active_controls.clear()
        for button in self.controller_buttons.values():
            button.configure(relief="raised")
        if not self.powered_on:
            self.status_var.set("Power on the console first")
        else:
            self.screen_var.set(self._ready_screen())
            if self.bios_path is None:
                self.status_var.set("CPU and RAM reset")
            else:
                self.status_var.set(
                    f"CPU reset to BIOS vector 0x{BIOS_RESET_VECTOR:08X}; "
                    "full Xbox BIOS boot is not yet supported."
                )

    def close(self):
        self.core.close()
        self.destroy()

    def run_core_test(self):
        if not self.powered_on:
            self.status_var.set("Power on the console before running the CPU test")
            return

        self.program_step_started = False
        program = bytes.fromhex(
            "B82A000000"  # MOV EAX, 42
            "A300010000"  # MOV [0x100], EAX
            "B800000000"  # MOV EAX, 0
            "A100010000"  # MOV EAX, [0x100]
            "F4"          # HLT
        )
        self.core.load_program(program)
        instructions = self.core.run()
        eax = self.core.cpu.registers["EAX"]
        ram_value = self.core.memory.read_u32(0x100)
        self.screen_var.set(
            f"CPU/MEMORY TEST PASSED\nEAX = {eax} | RAM[0x100] = {ram_value}\n"
            + self._cpu_register_summary()
        )
        self.status_var.set(f"Test halted after {instructions} instructions.")

    def run_selected_program(self):
        if self.program_image is None or self.xbe_path is not None:
            self.status_var.set("Load a binary program before running it")
            return
        if not self.powered_on:
            self.status_var.set("Power on the console before running the program")
            return

        self.program_step_started = False
        try:
            self.core.load_program(self.program_image)
            instructions = self.core.run()
        except (
            CPUExecutionError,
            ExecutionLimitError,
            IOPortAccessError,
            MemoryAccessError,
            ValueError,
        ) as error:
            self.screen_var.set("PROGRAM EXECUTION STOPPED\nSee error details")
            self.status_var.set(f"Program execution stopped: {error}")
            messagebox.showerror(
                "Program Execution Stopped",
                f"{error}\n\n{self._cpu_register_summary()}",
                parent=self,
            )
            return

        self.screen_var.set(
            f"PROGRAM HALTED\n{instructions} instructions executed\n"
            + self._cpu_register_summary()
        )
        self.status_var.set(
            f"Binary program halted after {instructions} instructions."
        )

    def step_selected_program(self):
        if self.program_image is None or self.xbe_path is not None:
            self.status_var.set("Load a binary program before stepping it")
            return
        if not self.powered_on:
            self.status_var.set("Power on the console before stepping the program")
            return

        try:
            if not self.program_step_started:
                self.core.load_program(self.program_image)
                self.program_step_started = True
            trace_lines = self.core.cpu.trace(max_instructions=1)
        except (MemoryAccessError, TypeError, ValueError) as error:
            self.program_step_started = False
            self.screen_var.set("BINARY SINGLE-STEP STOPPED\nSee error details")
            self.status_var.set(f"Binary single-step stopped: {error}")
            messagebox.showerror(
                "Binary Single-Step Stopped", str(error), parent=self
            )
            return

        self.screen_var.set(
            "BINARY SINGLE-STEP\n"
            + "\n".join(trace_lines)
            + "\n"
            + self._cpu_register_summary()
        )
        if any("ERROR:" in line for line in trace_lines):
            self.status_var.set(trace_lines[-1])
        elif any("halted" in line.lower() for line in trace_lines):
            self.status_var.set("Binary program halted.")
        else:
            self.status_var.set("Executed one binary instruction.")

    def show_xbe_import_report(self):
        if self.xbe_path is None or self.core.xbe is None:
            messagebox.showinfo(
                "XBE Kernel Imports",
                "Load an XBE before requesting its kernel import report.",
                parent=self,
            )
            return

        report_window = tk.Toplevel(self)
        report_window.title("XBE Kernel Imports")
        report_window.geometry("760x420")
        report_window.transient(self)
        report_window.grid_rowconfigure(0, weight=1)
        report_window.grid_columnconfigure(0, weight=1)

        output = tk.Text(
            report_window,
            wrap="none",
            font=("Consolas", 10),
            bg=COLORS["screen"],
            fg=COLORS["green_light"],
            padx=10,
            pady=10,
        )
        output.grid(row=0, column=0, sticky="nsew")
        scrollbar = tk.Scrollbar(
            report_window,
            orient="vertical",
            command=output.yview,
        )
        scrollbar.grid(row=0, column=1, sticky="ns")
        horizontal_scrollbar = tk.Scrollbar(
            report_window,
            orient="horizontal",
            command=output.xview,
        )
        horizontal_scrollbar.grid(row=1, column=0, sticky="ew")
        output.configure(
            xscrollcommand=horizontal_scrollbar.set,
            yscrollcommand=scrollbar.set,
        )
        output.insert("1.0", self.core.get_xbe_import_report())
        output.configure(state="disabled")
        self.status_var.set("Opened XBE kernel import report.")

    def _show_trace_window(self, title, trace_lines):
        trace_window = tk.Toplevel(self)
        trace_window.title(title)
        trace_window.geometry("760x420")
        trace_window.transient(self)
        trace_window.grid_rowconfigure(0, weight=1)
        trace_window.grid_columnconfigure(0, weight=1)

        output = tk.Text(
            trace_window,
            wrap="none",
            font=("Consolas", 10),
            bg=COLORS["screen"],
            fg=COLORS["green_light"],
            padx=10,
            pady=10,
        )
        output.grid(row=0, column=0, sticky="nsew")
        scrollbar = tk.Scrollbar(
            trace_window, orient="vertical", command=output.yview
        )
        scrollbar.grid(row=0, column=1, sticky="ns")
        horizontal_scrollbar = tk.Scrollbar(
            trace_window,
            orient="horizontal",
            command=output.xview,
        )
        horizontal_scrollbar.grid(row=1, column=0, sticky="ew")
        output.configure(
            xscrollcommand=horizontal_scrollbar.set,
            yscrollcommand=scrollbar.set,
        )
        output.insert("1.0", "\n".join(trace_lines))
        output.configure(state="disabled")
        tk.Button(
            trace_window,
            text="Save Trace...",
            command=lambda: self.save_trace(trace_lines),
            bg="#304333",
            fg=COLORS["text"],
            activebackground="#426449",
            font=("Arial", 10, "bold"),
            relief="flat",
            padx=10,
            pady=6,
        ).grid(row=2, column=0, columnspan=2, sticky="e", pady=(8, 0))

    def save_trace(self, trace_lines):
        path = filedialog.asksaveasfilename(
            parent=self,
            title="Save execution trace",
            defaultextension=".txt",
            filetypes=(("Text files", "*.txt"), ("All files", "*.*")),
        )
        if not path:
            return

        try:
            with open(path, "w", encoding="utf-8") as trace_file:
                trace_file.write("\n".join(trace_lines))
        except OSError as error:
            messagebox.showerror("Trace Save Error", str(error), parent=self)
            self.status_var.set("Trace save failed.")
            return

        self.status_var.set("Saved execution trace.")

    @staticmethod
    def _format_cpu_register_summary(eip, registers):
        flags = registers["EFLAGS"]
        flag_names = (
            ("CF", 0),
            ("PF", 2),
            ("AF", 4),
            ("ZF", 6),
            ("SF", 7),
            ("TF", 8),
            ("IF", 9),
            ("DF", 10),
            ("OF", 11),
        )
        return "\n".join(
            (
                f"EIP={eip:08X} EFLAGS={flags:08X}",
                " ".join(
                    f"{name}={(flags >> bit) & 1}"
                    for name, bit in flag_names
                ),
                " ".join(
                    f"{name}={registers[name]:08X}"
                    for name in ("EAX", "EBX", "ECX", "EDX")
                ),
                " ".join(
                    f"{name}={registers[name]:08X}"
                    for name in ("ESI", "EDI", "EBP", "ESP")
                ),
            )
        )

    def _cpu_register_summary(self):
        cpu = self.core.cpu
        registers = dict(cpu.registers)
        registers["EFLAGS"] = cpu.eflags
        return self._format_cpu_register_summary(cpu.eip, registers)

    def trace_selected_program(self):
        if self.program_image is None or self.xbe_path is not None:
            self.status_var.set("Load a binary program before tracing it")
            return
        if not self.powered_on:
            self.status_var.set("Power on the console before tracing the program")
            return

        self.program_step_started = False
        try:
            self.core.load_program(self.program_image)
            trace_lines = self.core.cpu.trace()
        except (MemoryAccessError, TypeError, ValueError) as error:
            self.status_var.set(f"Binary trace stopped: {error}")
            messagebox.showerror("Binary Trace Stopped", str(error), parent=self)
            return

        self._show_trace_window("Binary Program Trace", trace_lines)
        self.screen_var.set("BINARY TRACE COMPLETE\nSee trace window for instructions")
        self.status_var.set("Traced up to 32 instructions from address 0.")

    def run_xbe(self):
        if self.xbe_path is None or self.core.xbe is None:
            self.status_var.set("Load an XBE file before running it")
            return
        if not self.powered_on:
            self.status_var.set("Power on the console before running the XBE")
            return

        self.program_step_started = False
        try:
            instructions = self.core.run_xbe()
        except (
            CPUExecutionError,
            ExecutionLimitError,
            IOPortAccessError,
            MemoryAccessError,
            ValueError,
        ) as error:
            self.screen_var.set("XBE EXECUTION STOPPED\nSee error details")
            self.status_var.set(f"XBE execution stopped: {error}")
            messagebox.showerror(
                "XBE Execution Stopped",
                f"{error}\n\n{self._cpu_register_summary()}",
                parent=self,
            )
            return

        self.screen_var.set(
            f"XBE HALTED\n{instructions} instructions executed\n"
            + self._cpu_register_summary()
        )
        self.status_var.set(
            "XBE halted; Xbox runtime services are not fully emulated."
        )

    def trace_xbe(self):
        if self.xbe_path is None or self.core.xbe is None:
            self.status_var.set("Load an XBE file before tracing it")
            return
        if not self.powered_on:
            self.status_var.set("Power on the console before tracing the XBE")
            return

        self.program_step_started = False
        trace_lines = self.core.trace_xbe()
        self._show_trace_window("XBE Entry Point Trace", trace_lines)
        self.screen_var.set("XBE TRACE COMPLETE\nSee trace window for instructions")
        self.status_var.set(
            "Traced up to 32 instructions from the XBE entry point."
        )

    def step_xbe(self):
        if self.xbe_path is None or self.core.xbe is None:
            self.status_var.set("Load an XBE file before stepping it")
            return
        if not self.powered_on:
            self.status_var.set("Power on the console before stepping the XBE")
            return

        try:
            trace_lines = self.core.step_xbe()
        except (
            CPUExecutionError,
            ExecutionLimitError,
            IOPortAccessError,
            MemoryAccessError,
            ValueError,
        ) as error:
            self.screen_var.set("XBE SINGLE-STEP STOPPED\nSee error details")
            self.status_var.set(f"XBE single-step stopped: {error}")
            messagebox.showerror(
                "XBE Single-Step Stopped", str(error), parent=self
            )
            return

        self.screen_var.set(
            "XBE SINGLE-STEP\n"
            + "\n".join(trace_lines)
            + "\n"
            + self._cpu_register_summary()
        )
        if any("ERROR:" in line for line in trace_lines):
            self.status_var.set(trace_lines[-1])
        elif any("halted" in line.lower() for line in trace_lines):
            self.status_var.set("XBE execution halted.")
        else:
            self.status_var.set("Executed one XBE instruction.")

    def trace_bios(self):
        if self.bios_path is None:
            self.status_var.set("Load a BIOS image before tracing it")
            return
        if not self.powered_on:
            self.status_var.set("Power on the console before tracing the BIOS")
            return

        trace_lines = self.core.trace_bios()
        self._show_trace_window("BIOS Reset Vector Trace", trace_lines)
        self.screen_var.set("BIOS TRACE COMPLETE\nSee trace window for instructions")
        self.status_var.set(
            "Traced up to 32 instructions from real-mode F000:FFF0; "
            "Xbox-specific hardware is still missing."
        )

    def trace_bios_io(self):
        if self.bios_path is None:
            self.status_var.set("Load a BIOS image before tracing its I/O")
            return
        if not self.powered_on:
            self.status_var.set("Power on the console before tracing BIOS I/O")
            return

        io_lines = self.core.trace_bios_io()
        self._show_trace_window("BIOS Port I/O Trace", io_lines)
        operation_count = sum(
            " IN" in line or " OUT" in line
            for line in io_lines
        )
        stopped_with_error = bool(
            io_lines and io_lines[-1].startswith("STOP")
        )
        self.screen_var.set(
            f"BIOS I/O TRACE {'STOPPED' if stopped_with_error else 'COMPLETE'}\n"
            f"{operation_count} port operations\n"
            "See trace window for addresses and values"
        )
        if stopped_with_error:
            self.status_var.set(io_lines[-1])
        else:
            self.status_var.set(
                f"Captured {operation_count} BIOS port I/O operations."
            )

    def run_bios(self):
        if self.bios_path is None:
            self.status_var.set("Load a BIOS image before running it")
            return
        if not self.powered_on:
            self.status_var.set("Power on the console before running the BIOS")
            return

        try:
            instructions = self.core.run_bios()
        except (
            CPUExecutionError,
            ExecutionLimitError,
            IOPortAccessError,
            MemoryAccessError,
            ValueError,
        ) as error:
            self.screen_var.set("BIOS EXECUTION STOPPED\nSee error details")
            self.status_var.set(f"BIOS execution stopped: {error}")
            eip, registers = self.core.get_bios_cpu_state()
            messagebox.showerror(
                "BIOS Execution Stopped",
                f"{error}\n\n"
                f"{self._format_cpu_register_summary(eip, registers)}",
                parent=self,
            )
            return

        eip, registers = self.core.get_bios_cpu_state()
        self.screen_var.set(
            f"BIOS HALTED\n{instructions} instructions executed\n"
            + self._format_cpu_register_summary(eip, registers)
        )
        self.status_var.set(
            "BIOS reached HLT; this does not confirm a successful Xbox boot."
        )

    def step_bios(self):
        if self.bios_path is None:
            self.status_var.set("Load a BIOS image before stepping it")
            return
        if not self.powered_on:
            self.status_var.set("Power on the console before stepping the BIOS")
            return

        trace_lines = self.core.step_bios()
        eip, registers = self.core.get_bios_cpu_state()
        self.screen_var.set(
            "BIOS SINGLE-STEP\n"
            + "\n".join(trace_lines)
            + "\n"
            + self._format_cpu_register_summary(eip, registers)
        )
        if any("ERROR:" in line for line in trace_lines):
            self.status_var.set(trace_lines[-1])
        elif any("halted" in line.lower() for line in trace_lines):
            self.status_var.set("BIOS execution halted.")
        else:
            self.status_var.set("Executed one BIOS instruction.")

    def _pulse_control(self, control):
        self._press_control(control)
        self.after(140, lambda: self._release_control(control))

    def _press_control(self, control):
        if control in self.active_controls:
            return
        self.active_controls.add(control)
        button = self.controller_buttons.get(control)
        if button is not None:
            button.configure(relief="sunken")
        self.status_var.set(f"{control} pressed - visual input only")

    def _release_control(self, control):
        self.active_controls.discard(control)
        button = self.controller_buttons.get(control)
        if button is not None:
            button.configure(relief="raised")

    def _on_key_press(self, event):
        control = self.key_map.get(event.keysym, self.key_map.get(event.keysym.lower()))
        if control is not None:
            self._press_control(control)

    def _on_key_release(self, event):
        control = self.key_map.get(event.keysym, self.key_map.get(event.keysym.lower()))
        if control is not None:
            self._release_control(control)

    def show_about(self):
        messagebox.showinfo(
            "About",
            "Original Xbox emulator prototype.\n"
            "This build uses Unicorn's Pentium III-class 32-bit x86 engine, RAM, and "
            "user-supplied BIOS mapping. BIOS tracing starts at F000:FFF0 in 16-bit "
            "real mode and can follow a BIOS into protected mode; bounded BIOS "
            "execution and single-stepping are available from the reset vector. "
            "Xbox PCI identities and LPC boot-ROM control are partially implemented, "
            "and the SMBus controller has a synthetic I/O and EEPROM model with "
            "256-byte EEPROM load/save support. The separate MCPX boot-ROM overlay "
            "can be loaded and controlled through LPC configuration. A read-only "
            "ATAPI PIO drive can read raw Xbox DVD images using XDVDFS. "
            "XBE loading and execution are partial, with only a small number of "
            "kernel exports implemented. A complete BIOS boot, Xbox runtime loading, "
            "graphics, audio, and most chipset behavior are not implemented.",
            parent=self,
        )


if __name__ == "__main__":
    OriginalXboxEmulatorUI().mainloop()