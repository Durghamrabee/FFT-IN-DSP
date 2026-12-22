import sys
import tkinter as tk
from tkinter import font as tkfont
from tkinter import messagebox
from tkinter import ttk
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

from fft_core import complex_full_str
from fft_renderer import ButterflyDiagramRenderer, SpectrumRenderer


class FFTAppLayoutMixin:
    def _build_ui(self):
        self.ui = {
            "bg": "#f7fbff",
            "panel": "#ffffff",
            "panel_alt": "#f8fbff",
            "panel_soft": "#eaf2ff",
            "border": "#d8e5f8",
            "text": "#06162e",
            "muted": "#5d7191",
            "accent": "#2f6df6",
            "accent_hover": "#1d4ed8",
            "accent_soft": "#e8f0ff",
            "success": "#16a34a",
            "warning": "#d97706",
            "danger": "#dc2626",
            "header": "#ffffff",
            "header_panel": "#eef5ff",
            "header_text": "#06162e",
            "header_muted": "#6b7f9f",
            "canvas_bg": "#fbfcfe",
            "input_bg": "#ffffff",
        }
        self.root.configure(bg=self.ui["bg"])
        self._configure_font_palette()
        self._configure_styles()
        self.app_version = "1.0"
        self.developer_name = "Eng. Durgham"
        self.developer_handle = "DurghamRabee"
        self.topbar_title_var = tk.StringVar(value="FFT Butterfly Workspace")
        self.topbar_subtitle_var = tk.StringVar(value="Configure, run, inspect, and export FFT results.")

        self.shell = tk.Frame(self.root, bg=self.ui["bg"])
        self.shell.pack(fill="both", expand=True)
        self.shell.grid_columnconfigure(0, weight=0, minsize=220)
        self.shell.grid_columnconfigure(1, weight=1)
        self.shell.grid_rowconfigure(0, weight=1)

        self._build_app_header(self.shell)

        self.main_shell = tk.Frame(self.shell, bg=self.ui["bg"])
        self.main_shell.grid(row=0, column=1, sticky="nsew", padx=(18, 18), pady=18)
        self.main_shell.grid_columnconfigure(0, weight=1)
        self.main_shell.grid_rowconfigure(1, weight=1)

        self._build_content_topbar(self.main_shell)

        self.view_host = tk.Frame(
            self.main_shell,
            bg=self.ui["panel"],
            highlightthickness=1,
            highlightbackground=self.ui["border"],
        )
        self.view_host.grid(row=1, column=0, sticky="nsew")
        self.view_host.grid_columnconfigure(0, weight=1)
        self.view_host.grid_rowconfigure(0, weight=1)

        self.setup_view = tk.Frame(self.view_host, bg=self.ui["panel"])
        self.results_view = tk.Frame(self.view_host, bg=self.ui["panel"])
        self.about_view = tk.Frame(self.view_host, bg=self.ui["panel"])
        for frame in (self.setup_view, self.results_view, self.about_view):
            frame.grid(row=0, column=0, sticky="nsew")
            frame.grid_columnconfigure(0, weight=1)
            frame.grid_rowconfigure(0, weight=1)

        self._build_setup_view(self.setup_view)
        self._build_results_view(self.results_view)
        self._build_about_view(self.about_view)
        self._build_status_bar(self.main_shell)
        self._bind_app_scroll_events()
        self._show_setup_view()

    def _asset_path(self, relative_path):
        if hasattr(sys, "_MEIPASS"):
            return Path(sys._MEIPASS) / relative_path
        return Path(__file__).resolve().parents[1] / relative_path

    def _load_header_logo(self):
        icon_path = self._asset_path(Path("assets") / "app_icon_preview.png")
        if not icon_path.exists():
            return None
        try:
            image = tk.PhotoImage(file=str(icon_path))
            scale = max(1, image.width() // 56)
            return image.subsample(scale, scale)
        except tk.TclError:
            return None

    def _pick_font_family(self, candidates):
        available = {family.lower(): family for family in tkfont.families(self.root)}
        for family in candidates:
            if family.lower() in available:
                return available[family.lower()]
        return candidates[-1]

    def _configure_font_palette(self):
        self.app_font_family = self._pick_font_family(("Sugi", "Segoe UI", "Arial"))
        self.mono_font_family = self._pick_font_family(("Cascadia Mono", "Consolas", "Courier New"))
        self.ui_fonts = {
            "stage": (self.app_font_family, 8),
            "stage_bold": (self.app_font_family, 8, "bold"),
            "small": (self.app_font_family, 9),
            "small_bold": (self.app_font_family, 9, "bold"),
            "toolbar": (self.app_font_family, 9),
            "toolbar_bold": (self.app_font_family, 9, "bold"),
            "body": (self.app_font_family, 10),
            "button_bold": (self.app_font_family, 10, "bold"),
            "badge": (self.app_font_family, 10, "bold"),
            "card_label": (self.app_font_family, 11, "bold"),
            "strong": (self.app_font_family, 12, "bold"),
            "header_title": (self.app_font_family, 20, "bold"),
            "app_title": (self.app_font_family, 23, "bold"),
            "mono_small": (self.mono_font_family, 9),
            "mono": (self.mono_font_family, 10),
        }

        default_fonts = {
            "TkDefaultFont": 10,
            "TkTextFont": 10,
            "TkMenuFont": 9,
            "TkHeadingFont": 9,
            "TkCaptionFont": 10,
            "TkSmallCaptionFont": 9,
            "TkIconFont": 9,
            "TkTooltipFont": 9,
        }
        for font_name, size in default_fonts.items():
            try:
                tkfont.nametofont(font_name).configure(family=self.app_font_family, size=size)
            except tk.TclError:
                pass

        plt.rcParams["font.family"] = self.app_font_family
        plt.rcParams["font.sans-serif"] = [self.app_font_family, "Segoe UI", "Arial"]

    def _configure_styles(self):
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except Exception:
            pass

        panel = self.ui["panel"]
        panel_alt = self.ui["panel_alt"]
        panel_soft = self.ui["panel_soft"]
        border = self.ui["border"]
        text = self.ui["text"]
        muted = self.ui["muted"]
        accent = self.ui["accent"]
        accent_hover = self.ui["accent_hover"]

        style.configure("Root.TFrame", background=self.ui["bg"])
        style.configure("Panel.TFrame", background=panel)
        style.configure("PanelAlt.TFrame", background=panel_alt)
        style.configure("Header.TFrame", background=self.ui["header"])
        style.configure("Topbar.TFrame", background=panel)
        style.configure(
            "Card.TLabelframe",
            background=panel,
            bordercolor=border,
            borderwidth=1,
            relief="solid",
        )
        style.configure(
            "Card.TLabelframe.Label",
            background=panel,
            foreground=text,
            font=self.ui_fonts["card_label"],
        )
        style.configure("Panel.TLabel", background=panel, foreground=text, font=self.ui_fonts["body"])
        style.configure("PanelAlt.TLabel", background=panel_alt, foreground=text, font=self.ui_fonts["body"])
        style.configure("PanelAltSmall.TLabel", background=panel_alt, foreground=muted, font=self.ui_fonts["small"])
        style.configure("PanelAltStrong.TLabel", background=panel_alt, foreground=text, font=self.ui_fonts["small_bold"])
        style.configure("PanelSmall.TLabel", background=panel, foreground=muted, font=self.ui_fonts["small"])
        style.configure("PanelStrong.TLabel", background=panel, foreground=text, font=self.ui_fonts["strong"])
        style.configure("SidebarTitle.TLabel", background=panel, foreground=text, font=self.ui_fonts["header_title"])
        style.configure("SidebarMeta.TLabel", background=panel, foreground=muted, font=self.ui_fonts["body"])
        style.configure("SidebarSection.TLabel", background=panel, foreground=accent, font=self.ui_fonts["small_bold"])
        style.configure("TopbarTitle.TLabel", background=panel, foreground=text, font=self.ui_fonts["strong"])
        style.configure("TopbarMeta.TLabel", background=panel, foreground=muted, font=self.ui_fonts["small"])
        style.configure("HeaderTitle.TLabel", background=self.ui["header"], foreground=self.ui["header_text"], font=self.ui_fonts["header_title"])
        style.configure("HeaderMeta.TLabel", background=self.ui["header"], foreground=self.ui["header_muted"], font=self.ui_fonts["small"])
        style.configure(
            "HeaderBadge.TLabel",
            background=self.ui["header_panel"],
            foreground=self.ui["header_text"],
            font=self.ui_fonts["badge"],
            padding=(14, 8),
            borderwidth=1,
            relief="solid",
        )
        style.configure(
            "Modern.Treeview",
            background=self.ui["input_bg"],
            fieldbackground=self.ui["input_bg"],
            foreground=text,
            rowheight=28,
            bordercolor=border,
            borderwidth=1,
            font=self.ui_fonts["small"],
        )
        style.configure(
            "Modern.Treeview.Heading",
            background=panel_soft,
            foreground=text,
            font=self.ui_fonts["small_bold"],
        )
        style.configure(
            "Modern.TCombobox",
            foreground=text,
            fieldbackground=self.ui["input_bg"],
            background=self.ui["input_bg"],
            arrowsize=14,
            padding=7,
            font=self.ui_fonts["body"],
        )
        style.configure(
            "Compact.TEntry",
            foreground=text,
            fieldbackground=self.ui["input_bg"],
            insertcolor=text,
            padding=(8, 6),
            font=self.ui_fonts["body"],
        )
        style.configure(
            "Accent.TButton",
            background=accent,
            foreground="white",
            font=self.ui_fonts["button_bold"],
            padding=(14, 9),
            borderwidth=0,
        )
        style.configure(
            "Subtle.TButton",
            background=panel_soft,
            foreground=text,
            font=self.ui_fonts["body"],
            padding=(12, 9),
            borderwidth=0,
        )
        style.configure(
            "Nav.TButton",
            background=panel,
            foreground=text,
            font=self.ui_fonts["button_bold"],
            padding=(14, 10),
            borderwidth=0,
            anchor="w",
        )
        style.configure(
            "ActiveNav.TButton",
            background=self.ui["accent_soft"],
            foreground=accent,
            font=self.ui_fonts["button_bold"],
            padding=(14, 10),
            borderwidth=0,
            anchor="w",
        )
        style.configure(
            "Toolbar.TButton",
            background=panel_soft,
            foreground=text,
            font=self.ui_fonts["toolbar"],
            padding=(10, 7),
            borderwidth=0,
        )
        style.configure(
            "Primary.Toolbar.TButton",
            background=accent,
            foreground="white",
            font=self.ui_fonts["toolbar_bold"],
            padding=(10, 7),
            borderwidth=0,
        )
        style.configure(
            "Stage.TButton",
            background=panel_alt,
            foreground=text,
            font=self.ui_fonts["stage"],
            padding=(2, 4),
            borderwidth=0,
        )
        style.configure(
            "ActiveStage.TButton",
            background=accent,
            foreground="white",
            font=self.ui_fonts["stage_bold"],
            padding=(2, 4),
            borderwidth=0,
        )
        style.configure(
            "Toolbar.TMenubutton",
            background=panel_soft,
            foreground=text,
            font=self.ui_fonts["toolbar"],
            padding=(10, 7),
            borderwidth=0,
        )
        style.configure(
            "Primary.Toolbar.TMenubutton",
            background=accent,
            foreground="white",
            font=self.ui_fonts["toolbar_bold"],
            padding=(7, 7),
            borderwidth=0,
        )
        style.map("Accent.TButton", background=[("active", accent_hover), ("disabled", panel_soft)])
        style.map("Subtle.TButton", background=[("active", "#d7dde5"), ("disabled", panel_soft)])
        style.map("Nav.TButton", background=[("active", panel_soft), ("disabled", panel)])
        style.map("ActiveNav.TButton", background=[("active", self.ui["accent_soft"]), ("disabled", self.ui["accent_soft"])])
        style.map("Toolbar.TButton", background=[("active", "#d7dde5"), ("disabled", panel_soft)])
        style.map("Primary.Toolbar.TButton", background=[("active", accent_hover), ("disabled", panel_soft)])
        style.map("Stage.TButton", background=[("active", "#d7dde5"), ("disabled", panel_soft)])
        style.map("ActiveStage.TButton", background=[("active", accent_hover), ("disabled", panel_soft)])
        style.map("Toolbar.TMenubutton", background=[("active", "#d7dde5"), ("disabled", panel_soft)])
        style.map("Primary.Toolbar.TMenubutton", background=[("active", accent_hover), ("disabled", panel_soft)])
        style.configure("Panel.Vertical.TScrollbar", background=panel_soft, troughcolor=panel_alt)
        style.configure("Clean.TCheckbutton", background=panel, foreground=text, font=self.ui_fonts["body"])
        style.map("Clean.TCheckbutton", background=[("active", panel)])
        style.configure("CleanAlt.TCheckbutton", background=panel_alt, foreground=text, font=self.ui_fonts["small"])
        style.map("CleanAlt.TCheckbutton", background=[("active", panel_alt)])
        style.configure("Result.TNotebook", background=panel, borderwidth=0, tabmargins=(0, 0, 0, 0))
        style.configure("Result.TNotebook.Tab", background=panel_soft, foreground=muted, font=self.ui_fonts["small_bold"], padding=(16, 8))
        style.map(
            "Result.TNotebook.Tab",
            background=[("selected", self.ui["header"]), ("active", "#d7dde5")],
            foreground=[("selected", self.ui["header_text"]), ("active", text)],
        )

    def _build_app_header(self, parent):
        sidebar = tk.Frame(
            parent,
            bg=self.ui["panel"],
            highlightthickness=1,
            highlightbackground=self.ui["border"],
        )
        sidebar.grid(row=0, column=0, sticky="nsew", padx=(18, 0), pady=18)
        sidebar.grid_columnconfigure(0, weight=1)
        sidebar.grid_rowconfigure(2, weight=1)

        self.header_logo_image = self._load_header_logo()
        brand = tk.Frame(sidebar, bg=self.ui["panel"])
        brand.grid(row=0, column=0, sticky="ew", padx=18, pady=(20, 18))
        brand.grid_columnconfigure(1, weight=1)
        if self.header_logo_image is not None:
            tk.Label(brand, image=self.header_logo_image, bg=self.ui["panel"], bd=0).grid(
                row=0,
                column=0,
                rowspan=2,
                sticky="w",
                padx=(0, 10),
            )
        else:
            tk.Label(
                brand,
                text="FFT",
                bg=self.ui["header_panel"],
                fg=self.ui["header_text"],
                font=self.ui_fonts["badge"],
                padx=10,
                pady=8,
            ).grid(row=0, column=0, rowspan=2, sticky="w", padx=(0, 10))
        ttk.Label(brand, text="FFT IN DSP", style="SidebarTitle.TLabel").grid(row=0, column=1, sticky="w")
        ttk.Label(brand, text="Signal workspace", style="SidebarMeta.TLabel").grid(row=1, column=1, sticky="w", pady=(4, 0))

        self.view_badge_var = tk.StringVar(value="Input Setup")
        self.nav_buttons = {}
        nav = tk.Frame(sidebar, bg=self.ui["panel"])
        nav.grid(row=1, column=0, sticky="ew", padx=18)
        nav.grid_columnconfigure(0, weight=1)
        ttk.Label(nav, text="Workspace", style="SidebarSection.TLabel").grid(row=0, column=0, sticky="w", pady=(0, 8))
        self._build_nav_button(nav, "setup", "Input Setup", self._show_setup_view, row=1)
        self._build_nav_button(nav, "results", "Results", self._show_results_or_prompt, row=2)
        self._build_nav_button(nav, "compare", "Compare", self._open_compare_view, row=3)
        self._build_nav_button(nav, "report", "Build Report", self._build_report_package, row=4)
        self._build_nav_button(nav, "about", "About", self._show_about_view, row=5)

        bottom = tk.Frame(sidebar, bg=self.ui["panel"])
        bottom.grid(row=3, column=0, sticky="ew", padx=18, pady=(10, 18))
        bottom.grid_columnconfigure(0, weight=1)
        self._build_nav_button(bottom, "reset", "Reset Workspace", self._reset_workspace_view, row=0)
        tk.Label(
            bottom,
            textvariable=self.view_badge_var,
            bg=self.ui["accent_soft"],
            fg=self.ui["accent"],
            font=self.ui_fonts["badge"],
            padx=10,
            pady=7,
        ).grid(row=1, column=0, sticky="ew", pady=(12, 0))

    def _build_nav_button(self, parent, key, text, command, row):
        button = ttk.Button(parent, text=text, style="Nav.TButton", command=command)
        button.grid(row=row, column=0, sticky="ew", pady=4)
        self.nav_buttons[key] = button

    def _set_active_nav(self, key):
        for nav_key, button in getattr(self, "nav_buttons", {}).items():
            button.configure(style="ActiveNav.TButton" if nav_key == key else "Nav.TButton")

    def _show_results_or_prompt(self):
        if self.last_run_payload:
            self._show_results_view()
            return
        self.status_var.set("Run FFT first, then open Results.")
        messagebox.showinfo("Results", "Run the FFT first, then open the results workspace.")

    def _build_content_topbar(self, parent):
        topbar = tk.Frame(
            parent,
            bg=self.ui["panel"],
            highlightthickness=1,
            highlightbackground=self.ui["border"],
            padx=16,
            pady=14,
        )
        topbar.grid(row=0, column=0, sticky="ew", pady=(0, 14))
        topbar.grid_columnconfigure(1, weight=1)

        title_box = tk.Frame(topbar, bg=self.ui["panel"])
        title_box.grid(row=0, column=0, sticky="w", padx=(0, 16))
        ttk.Label(title_box, textvariable=self.topbar_title_var, style="TopbarTitle.TLabel").pack(anchor="w")
        ttk.Label(title_box, textvariable=self.topbar_subtitle_var, style="TopbarMeta.TLabel").pack(anchor="w", pady=(3, 0))

        context_box = tk.Frame(
            topbar,
            bg=self.ui["panel_alt"],
            highlightthickness=1,
            highlightbackground=self.ui["border"],
            padx=12,
            pady=9,
        )
        context_box.grid(row=0, column=1, sticky="ew", padx=(0, 12))
        context_box.grid_columnconfigure(0, weight=1)
        ttk.Label(context_box, textvariable=self.mode_hint_var, style="PanelAltSmall.TLabel").grid(row=0, column=0, sticky="ew")

        ttk.Button(topbar, text="Setup", style="Subtle.TButton", command=self._show_setup_view, width=10).grid(row=0, column=2, padx=(0, 8))
        ttk.Button(topbar, text="Run FFT", style="Accent.TButton", command=self._run, width=10).grid(row=0, column=3, padx=(0, 8))
        ttk.Button(topbar, text="Results", style="Subtle.TButton", command=self._show_results_or_prompt, width=10).grid(row=0, column=4)

    def _build_status_bar(self, parent):
        status = tk.Frame(parent, bg=self.ui["panel"], bd=0, highlightthickness=1, highlightbackground=self.ui["border"])
        status.grid(row=2, column=0, sticky="ew", padx=18, pady=(0, 10))
        status.grid_columnconfigure(0, weight=1)
        tk.Label(
            status,
            textvariable=self.status_var,
            bg=self.ui["panel"],
            fg=self.ui["muted"],
            font=self.ui_fonts["small"],
            anchor="w",
            padx=10,
            pady=6,
        ).grid(row=0, column=0, sticky="ew")

    def _show_setup_view(self):
        self.view_badge_var.set("Input Setup")
        self.topbar_title_var.set("FFT Butterfly Workspace")
        self.topbar_subtitle_var.set("Configure, run, inspect, and export FFT results.")
        self._set_active_nav("setup")
        if hasattr(self, "header_setup_button"):
            self.header_setup_button.grid_remove()
        self.results_view.grid_remove()
        self.about_view.grid_remove()
        self.setup_view.grid(row=0, column=0, sticky="nsew")
        self.setup_view.tkraise()
        if hasattr(self, "app_canvas"):
            self.app_canvas.yview_moveto(0.0)
        self.root.update_idletasks()

    def _show_results_view(self):
        self.view_badge_var.set("Results")
        self.topbar_title_var.set("FFT Results Workspace")
        self.topbar_subtitle_var.set("Inspect the butterfly diagram, stage steps, spectrum, and final outputs.")
        self._set_active_nav("results")
        self.setup_view.grid_remove()
        self.about_view.grid_remove()
        self.results_view.grid(row=0, column=0, sticky="nsew")
        self.results_view.tkraise()
        if hasattr(self, "header_setup_button"):
            self.header_setup_button.grid()
        self.root.update_idletasks()
        self.root.after(50, self._position_workspace_sash)

    def _show_about_view(self):
        self.view_badge_var.set("About")
        self.topbar_title_var.set("About FFT IN DSP")
        self.topbar_subtitle_var.set("Application version and developer information.")
        self._set_active_nav("about")
        if hasattr(self, "header_setup_button"):
            self.header_setup_button.grid_remove()
        self.setup_view.grid_remove()
        self.results_view.grid_remove()
        self.about_view.grid(row=0, column=0, sticky="nsew")
        self.about_view.tkraise()
        if hasattr(self, "about_canvas"):
            self.about_canvas.yview_moveto(0.0)
        self.root.update_idletasks()

    def _build_about_view(self, parent):
        parent.grid_columnconfigure(0, weight=1)
        parent.grid_columnconfigure(1, weight=0)
        parent.grid_rowconfigure(0, weight=1)

        self.about_canvas = tk.Canvas(
            parent,
            bg=self.ui["panel"],
            borderwidth=0,
            highlightthickness=0,
            yscrollincrement=24,
        )
        self.about_canvas.grid(row=0, column=0, sticky="nsew")
        about_scrollbar = ttk.Scrollbar(
            parent,
            orient="vertical",
            command=self.about_canvas.yview,
            style="Panel.Vertical.TScrollbar",
        )
        about_scrollbar.grid(row=0, column=1, sticky="ns", padx=(10, 0))
        self.about_canvas.configure(yscrollcommand=about_scrollbar.set)

        about_shell = tk.Frame(self.about_canvas, bg=self.ui["panel"], padx=18, pady=18)
        self.about_scroll_content = about_shell
        self.about_scroll_window = self.about_canvas.create_window((0, 0), window=about_shell, anchor="nw")
        about_shell.grid_columnconfigure(0, weight=1)
        about_shell.bind("<Configure>", lambda event: self._sync_about_scroll_area())
        self.about_canvas.bind("<Configure>", lambda event: self._sync_about_scroll_area())

        ttk.Label(about_shell, text="About", style="SidebarSection.TLabel").grid(row=0, column=0, sticky="w")
        ttk.Label(about_shell, text="FFT IN DSP", style="PanelStrong.TLabel").grid(row=1, column=0, sticky="w", pady=(8, 0))
        ttk.Label(
            about_shell,
            text="Version and developer information.",
            style="PanelSmall.TLabel",
        ).grid(row=2, column=0, sticky="w", pady=(4, 18))

        profile = tk.Frame(
            about_shell,
            bg=self.ui["panel_alt"],
            highlightthickness=1,
            highlightbackground=self.ui["border"],
            padx=24,
            pady=28,
        )
        profile.grid(row=3, column=0, sticky="ew")
        profile.grid_columnconfigure(1, weight=1)

        self.about_logo_image = self._load_header_logo()
        logo_tile = tk.Frame(
            profile,
            bg=self.ui["accent_soft"],
            highlightthickness=1,
            highlightbackground="#bcd2ff",
            width=88,
            height=88,
        )
        logo_tile.grid(row=0, column=0, rowspan=4, sticky="nw", padx=(0, 24))
        logo_tile.grid_propagate(False)
        if self.about_logo_image is not None:
            tk.Label(logo_tile, image=self.about_logo_image, bg=self.ui["accent_soft"], bd=0).place(relx=0.5, rely=0.5, anchor="center")
        else:
            tk.Label(
                logo_tile,
                text="FFT",
                bg=self.ui["accent_soft"],
                fg=self.ui["accent"],
                font=self.ui_fonts["header_title"],
            ).place(relx=0.5, rely=0.5, anchor="center")

        tk.Label(
            profile,
            text="FFT IN DSP",
            bg=self.ui["panel_alt"],
            fg=self.ui["text"],
            font=self.ui_fonts["header_title"],
        ).grid(row=0, column=1, sticky="w")
        tk.Label(
            profile,
            text=f"Version {self.app_version}",
            bg=self.ui["accent_soft"],
            fg=self.ui["accent"],
            font=self.ui_fonts["badge"],
            padx=12,
            pady=4,
        ).grid(row=1, column=1, sticky="w", pady=(8, 0))
        tk.Label(
            profile,
            text=f"Developed by {self.developer_name}",
            bg=self.ui["panel_alt"],
            fg=self.ui["text"],
            font=self.ui_fonts["strong"],
        ).grid(row=2, column=1, sticky="w", pady=(12, 0))
        self._build_developer_contact_row(profile, 3, "Instagram", self.developer_handle)
        self._build_developer_contact_row(profile, 4, "Telegram", self.developer_handle)

        cards = tk.Frame(about_shell, bg=self.ui["panel"])
        cards.grid(row=4, column=0, sticky="ew", pady=(16, 0))
        for column in range(3):
            cards.grid_columnconfigure(column, weight=1, uniform="about_cards")
        self._build_about_info_card(cards, 0, "Application", "FFT IN DSP")
        self._build_about_info_card(cards, 1, "Version", self.app_version)
        self._build_about_info_card(cards, 2, "Developer", self.developer_name)

    def _build_developer_contact_row(self, parent, row, label, value):
        contact = tk.Frame(parent, bg=self.ui["panel_alt"])
        contact.grid(row=row, column=1, sticky="w", pady=(10 if row == 3 else 6, 0))
        tk.Label(
            contact,
            text=label,
            bg=self.ui["panel_alt"],
            fg=self.ui["muted"],
            font=self.ui_fonts["small"],
            width=10,
            anchor="w",
        ).grid(row=0, column=0, sticky="w")
        tk.Label(
            contact,
            text=value,
            bg=self.ui["panel_alt"],
            fg=self.ui["text"],
            font=self.ui_fonts["small_bold"],
        ).grid(row=0, column=1, sticky="w", padx=(8, 0))

    def _build_about_info_card(self, parent, column, label, value):
        card = tk.Frame(
            parent,
            bg=self.ui["panel_alt"],
            highlightthickness=1,
            highlightbackground=self.ui["border"],
            padx=16,
            pady=14,
        )
        card.grid(row=0, column=column, sticky="ew", padx=(0 if column == 0 else 8, 0))
        ttk.Label(card, text=label, style="PanelAltSmall.TLabel").grid(row=0, column=0, sticky="w")
        ttk.Label(card, text=value, style="PanelAltStrong.TLabel").grid(row=1, column=0, sticky="w", pady=(8, 0))

    def _sync_about_scroll_area(self):
        if not hasattr(self, "about_canvas") or not hasattr(self, "about_scroll_window"):
            return

        canvas_width = self.about_canvas.winfo_width()
        canvas_height = self.about_canvas.winfo_height()
        requested_height = self.about_scroll_content.winfo_reqheight()
        self.about_canvas.itemconfigure(
            self.about_scroll_window,
            width=max(1, canvas_width),
            height=max(canvas_height, requested_height),
        )
        self.about_canvas.configure(scrollregion=self.about_canvas.bbox("all"))

    def _build_setup_view(self, parent):
        parent.grid_columnconfigure(0, weight=1)
        parent.grid_columnconfigure(1, weight=0)
        parent.grid_rowconfigure(0, weight=1)

        self.app_canvas = tk.Canvas(
            parent,
            bg=self.ui["panel"],
            borderwidth=0,
            highlightthickness=0,
            yscrollincrement=24,
        )
        self.app_canvas.grid(row=0, column=0, sticky="nsew")
        app_scrollbar = ttk.Scrollbar(
            parent,
            orient="vertical",
            command=self.app_canvas.yview,
            style="Panel.Vertical.TScrollbar",
        )
        app_scrollbar.grid(row=0, column=1, sticky="ns", padx=(10, 0))
        self.app_canvas.configure(yscrollcommand=app_scrollbar.set)

        setup_shell = tk.Frame(self.app_canvas, bg=self.ui["panel"])
        self.setup_scroll_content = setup_shell
        self.setup_scroll_window = self.app_canvas.create_window((0, 0), window=setup_shell, anchor="nw")
        setup_shell.grid_columnconfigure(0, weight=0, minsize=380)
        setup_shell.grid_columnconfigure(1, weight=1)
        setup_shell.grid_rowconfigure(0, weight=1)
        setup_shell.bind("<Configure>", lambda event: self._sync_setup_scroll_area())
        self.app_canvas.bind("<Configure>", lambda event: self._sync_setup_scroll_area())

        left = tk.Frame(setup_shell, bg=self.ui["panel"])
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        left.grid_columnconfigure(0, weight=1)

        self._build_setup_card(left)
        self._build_report_options_card(left)
        self._build_setup_action_card(left)

        self._build_input_card(setup_shell)

    def _sync_setup_scroll_area(self):
        if not hasattr(self, "app_canvas") or not hasattr(self, "setup_scroll_window"):
            return

        canvas_width = self.app_canvas.winfo_width()
        canvas_height = self.app_canvas.winfo_height()
        requested_height = self.setup_scroll_content.winfo_reqheight()
        self.app_canvas.itemconfigure(
            self.setup_scroll_window,
            width=max(1, canvas_width),
            height=max(canvas_height, requested_height),
        )
        self.app_canvas.configure(scrollregion=self.app_canvas.bbox("all"))

    def _bind_app_scroll_events(self):
        self.root.bind_all("<MouseWheel>", self._on_app_mousewheel, add="+")
        self.root.bind_all("<Button-4>", self._on_app_mousewheel_linux, add="+")
        self.root.bind_all("<Button-5>", self._on_app_mousewheel_linux, add="+")

    def _build_setup_card(self, parent):
        cfg = ttk.LabelFrame(parent, text="1. FFT Settings", padding=16, style="Card.TLabelframe")
        cfg.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        cfg.grid_columnconfigure(1, weight=1)

        ttk.Label(cfg, text="Technique", style="Panel.TLabel").grid(row=0, column=0, sticky="w", pady=(0, 9))
        self.tech_var = tk.StringVar(value="DIT-FFT")
        self.tech_combo = ttk.Combobox(
            cfg,
            textvariable=self.tech_var,
            values=list(self.tech_map.keys()),
            state="readonly",
            style="Modern.TCombobox",
        )
        self.tech_combo.grid(row=0, column=1, sticky="ew", padx=(12, 0), pady=(0, 9))
        self.tech_combo.bind("<<ComboboxSelected>>", self._on_tech_change)

        ttk.Label(cfg, text="Size N", style="Panel.TLabel").grid(row=1, column=0, sticky="w", pady=(0, 9))
        self.n_var = tk.StringVar(value="8")
        self.n_combo = ttk.Combobox(
            cfg,
            textvariable=self.n_var,
            values=[str(v) for v in self.valid_sizes],
            state="readonly",
            style="Modern.TCombobox",
        )
        self.n_combo.grid(row=1, column=1, sticky="ew", padx=(12, 0), pady=(0, 9))
        self.n_combo.bind("<<ComboboxSelected>>", self._on_size_change)

        ttk.Label(cfg, text="Preset", style="Panel.TLabel").grid(row=2, column=0, sticky="w", pady=(0, 10))
        self.preset_combo = ttk.Combobox(
            cfg,
            textvariable=self.preset_var,
            values=["Ramp", "Impulse", "All Ones", "Alternating", "Sine", "Cosine", "Complex Tone", "Random"],
            state="readonly",
            style="Modern.TCombobox",
        )
        self.preset_combo.grid(row=2, column=1, sticky="ew", padx=(12, 0), pady=(0, 10))

        self.mode_hint_label = ttk.Label(
            cfg,
            textvariable=self.mode_hint_var,
            style="PanelSmall.TLabel",
            justify="left",
            wraplength=330,
        )
        self.mode_hint_label.grid(row=3, column=0, columnspan=2, sticky="ew", pady=(4, 0))

    def _build_report_options_card(self, parent):
        report = ttk.LabelFrame(parent, text="2. Report Options", padding=16, style="Card.TLabelframe")
        report.grid(row=1, column=0, sticky="ew", pady=(0, 12))
        report.grid_columnconfigure(1, weight=1)

        ttk.Label(report, text="Detail", style="Panel.TLabel").grid(row=0, column=0, sticky="w", pady=(0, 9))
        self.report_detail_combo = ttk.Combobox(
            report,
            textvariable=self.report_detail_var,
            values=["Summary", "Detailed", "Full Math"],
            state="readonly",
            style="Modern.TCombobox",
        )
        self.report_detail_combo.grid(row=0, column=1, sticky="ew", padx=(12, 0), pady=(0, 9))

        ttk.Checkbutton(
            report,
            text="Include result snapshots",
            variable=self.report_include_diagram_var,
            style="Clean.TCheckbutton",
        ).grid(row=1, column=0, columnspan=2, sticky="w", pady=2)
        ttk.Checkbutton(
            report,
            text="Include stage appendix",
            variable=self.report_include_appendix_var,
            style="Clean.TCheckbutton",
        ).grid(row=2, column=0, columnspan=2, sticky="w", pady=2)
        ttk.Checkbutton(
            report,
            text="Also export .tex source",
            variable=self.report_auto_compile_var,
            style="Clean.TCheckbutton",
        ).grid(row=3, column=0, columnspan=2, sticky="w", pady=(2, 8))

        ttk.Label(
            report,
            textvariable=self.report_engine_var,
            style="PanelSmall.TLabel",
            justify="left",
            wraplength=330,
        ).grid(row=4, column=0, columnspan=2, sticky="ew")

    def _build_setup_action_card(self, parent):
        actions = ttk.LabelFrame(parent, text="3. Run", padding=16, style="Card.TLabelframe")
        actions.grid(row=2, column=0, sticky="ew")
        for column in range(2):
            actions.grid_columnconfigure(column, weight=1)

        ttk.Button(actions, text="Fill Example", style="Subtle.TButton", command=self._fill_example).grid(row=0, column=0, sticky="ew", padx=(0, 6), pady=(0, 8))
        ttk.Button(actions, text="Apply Preset", style="Subtle.TButton", command=self._apply_preset).grid(row=0, column=1, sticky="ew", padx=(6, 0), pady=(0, 8))
        ttk.Button(actions, text="Clear Inputs", style="Subtle.TButton", command=self._clear_inputs).grid(row=1, column=0, sticky="ew", padx=(0, 6))
        ttk.Button(actions, text="Run FFT", style="Accent.TButton", command=self._run).grid(row=1, column=1, sticky="ew", padx=(6, 0))

    def _build_input_card(self, parent):
        input_card = ttk.LabelFrame(parent, text="Input Samples x(n)", padding=16, style="Card.TLabelframe")
        input_card.grid(row=0, column=1, sticky="nsew")
        input_card.grid_columnconfigure(0, weight=1)
        input_card.grid_rowconfigure(1, weight=1)

        top = ttk.Frame(input_card, style="Panel.TFrame")
        top.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 10))
        top.grid_columnconfigure(0, weight=1)
        top.grid_columnconfigure(1, weight=0)
        ttk.Label(
            top,
            text="Use real or complex values such as 4, -1.5, or 3+2j.",
            style="PanelSmall.TLabel",
            anchor="w",
        ).grid(row=0, column=0, sticky="ew")
        self.vector_entry = ttk.Entry(
            top,
            textvariable=self.vector_input_var,
            style="Compact.TEntry",
        )
        self.vector_entry.grid(row=1, column=0, sticky="ew", pady=(7, 0), padx=(0, 8))
        self.vector_entry.bind("<Return>", lambda event: self._apply_vector_input())
        ttk.Button(
            top,
            text="Parse",
            style="Subtle.TButton",
            command=self._apply_vector_input,
            width=10,
        ).grid(row=1, column=1, sticky="ew", pady=(7, 0))

        self.input_canvas = tk.Canvas(
            input_card,
            borderwidth=0,
            highlightthickness=0,
            bg=self.ui["panel_alt"],
        )
        self.input_canvas.grid(row=1, column=0, sticky="nsew")

        input_scrollbar = ttk.Scrollbar(
            input_card,
            orient="vertical",
            command=self.input_canvas.yview,
            style="Panel.Vertical.TScrollbar",
        )
        input_scrollbar.grid(row=1, column=1, sticky="ns", padx=(10, 0))
        self.input_canvas.configure(yscrollcommand=input_scrollbar.set)

        self.inputs_container = ttk.Frame(self.input_canvas, style="Panel.TFrame")
        self.inputs_window = self.input_canvas.create_window((0, 0), window=self.inputs_container, anchor="nw")
        self.inputs_container.bind(
            "<Configure>",
            lambda e: self.input_canvas.configure(scrollregion=self.input_canvas.bbox("all")),
        )
        self.input_canvas.bind(
            "<Configure>",
            lambda e: self.input_canvas.itemconfig(self.inputs_window, width=e.width),
        )

    def _build_results_view(self, parent):
        parent.grid_columnconfigure(0, weight=1)
        parent.grid_rowconfigure(2, weight=1)

        summary = tk.Frame(
            parent,
            bg=self.ui["panel"],
            highlightthickness=1,
            highlightbackground=self.ui["border"],
            padx=12,
            pady=10,
        )
        summary.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        summary.grid_columnconfigure(0, weight=0)
        summary.grid_columnconfigure(1, weight=1)
        tk.Frame(summary, bg=self.ui["accent"], width=4).grid(row=0, column=0, rowspan=2, sticky="ns", padx=(0, 12))
        ttk.Label(summary, textvariable=self.result_box_title_var, style="PanelStrong.TLabel").grid(row=0, column=1, sticky="w")
        ttk.Label(summary, textvariable=self.result_box_meta_var, style="PanelSmall.TLabel").grid(row=1, column=1, sticky="ew", pady=(3, 0))
        self.result_error_badge = tk.Label(
            summary,
            textvariable=self.result_box_error_var,
            bg=self.ui["accent_soft"],
            fg=self.ui["accent_hover"],
            font=self.ui_fonts["badge"],
            padx=12,
            pady=7,
        )
        self.result_error_badge.grid(row=0, column=2, rowspan=2, sticky="e", padx=(12, 0))

        toolbar_panel = tk.Frame(
            parent,
            bg=self.ui["panel"],
            highlightthickness=1,
            highlightbackground=self.ui["border"],
            padx=10,
            pady=10,
        )
        toolbar_panel.grid(row=1, column=0, sticky="ew", pady=(0, 10))
        toolbar_panel.grid_columnconfigure(0, weight=1)
        self._build_result_toolbar(toolbar_panel)

        self.workspace_pane = tk.PanedWindow(
            parent,
            orient=tk.HORIZONTAL,
            sashwidth=8,
            sashrelief="flat",
            bg=self.ui["border"],
            bd=0,
        )
        self.workspace_pane.grid(row=2, column=0, sticky="nsew")

        plot_area = tk.Frame(
            self.workspace_pane,
            bg=self.ui["canvas_bg"],
            bd=0,
            highlightthickness=1,
            highlightbackground=self.ui["border"],
        )
        plot_area.grid_columnconfigure(0, weight=1)
        plot_area.grid_rowconfigure(0, weight=1)

        self.result_notebook = ttk.Notebook(plot_area, style="Result.TNotebook")
        self.result_notebook.grid(row=0, column=0, sticky="nsew")

        self.diagram_tab = tk.Frame(self.result_notebook, bg=self.ui["canvas_bg"])
        self.spectrum_tab = tk.Frame(self.result_notebook, bg=self.ui["canvas_bg"])
        self.result_notebook.add(self.diagram_tab, text="Diagram")
        self.result_notebook.add(self.spectrum_tab, text="Spectrum")

        self.fig = plt.Figure(figsize=(12, 6.8), dpi=100)
        self.ax = self.fig.add_subplot(111)
        self.fig.patch.set_facecolor(self.ui["canvas_bg"])
        self.canvas = FigureCanvasTkAgg(self.fig, master=self.diagram_tab)
        self.canvas.get_tk_widget().pack(fill="both", expand=True)
        self.renderer = ButterflyDiagramRenderer(self.fig, self.ax, self.canvas)
        self.canvas.mpl_connect("scroll_event", self._on_plot_scroll)
        self.canvas.mpl_connect("button_press_event", self._on_plot_button_press)
        self.canvas.mpl_connect("motion_notify_event", self._on_plot_motion)
        self.canvas.mpl_connect("button_release_event", self._on_plot_button_release)

        self.spectrum_fig = plt.Figure(figsize=(12, 5.2), dpi=100)
        self.spectrum_axes = self.spectrum_fig.subplots(1, 2)
        self.spectrum_fig.patch.set_facecolor(self.ui["canvas_bg"])
        self.spectrum_canvas = FigureCanvasTkAgg(self.spectrum_fig, master=self.spectrum_tab)
        self.spectrum_canvas.get_tk_widget().pack(fill="both", expand=True)
        self.spectrum_renderer = SpectrumRenderer(self.spectrum_fig, self.spectrum_axes, self.spectrum_canvas)

        side_panel = self._build_scrollable_result_side(self.workspace_pane)
        side_panel.grid_columnconfigure(0, weight=1)
        side_panel.grid_rowconfigure(1, weight=1, minsize=260)
        self._build_inspector_panel(side_panel)
        self._build_result_panel(side_panel)

        self.workspace_pane.add(plot_area, minsize=620)
        self.workspace_pane.add(self.result_side_shell, minsize=330)
        self.root.after(250, self._position_workspace_sash)

    def _build_scrollable_result_side(self, parent):
        shell = tk.Frame(parent, bg=self.ui["panel"])
        self.result_side_shell = shell
        shell.grid_columnconfigure(0, weight=1)
        shell.grid_rowconfigure(0, weight=1)

        self.result_side_canvas = tk.Canvas(
            shell,
            bg=self.ui["panel"],
            borderwidth=0,
            highlightthickness=0,
            yscrollincrement=24,
        )
        self.result_side_canvas.grid(row=0, column=0, sticky="nsew")
        result_side_scrollbar = ttk.Scrollbar(
            shell,
            orient="vertical",
            command=self.result_side_canvas.yview,
            style="Panel.Vertical.TScrollbar",
        )
        result_side_scrollbar.grid(row=0, column=1, sticky="ns", padx=(8, 0))
        self.result_side_canvas.configure(yscrollcommand=result_side_scrollbar.set)

        self.result_side_content = tk.Frame(self.result_side_canvas, bg=self.ui["panel"])
        self.result_side_window = self.result_side_canvas.create_window(
            (0, 0),
            window=self.result_side_content,
            anchor="nw",
        )
        self.result_side_content.bind("<Configure>", lambda event: self._sync_result_side_scroll_area())
        self.result_side_canvas.bind("<Configure>", lambda event: self._sync_result_side_scroll_area())
        return self.result_side_content

    def _sync_result_side_scroll_area(self):
        if not hasattr(self, "result_side_canvas") or not hasattr(self, "result_side_window"):
            return

        canvas_width = self.result_side_canvas.winfo_width()
        canvas_height = self.result_side_canvas.winfo_height()
        requested_height = self.result_side_content.winfo_reqheight()
        self.result_side_canvas.itemconfigure(
            self.result_side_window,
            width=max(1, canvas_width),
            height=max(canvas_height, requested_height),
        )
        self.result_side_canvas.configure(scrollregion=self.result_side_canvas.bbox("all"))

    def _build_result_toolbar(self, parent):
        toolbar = tk.Frame(parent, bg=self.ui["panel"])
        toolbar.grid(row=0, column=0, sticky="ew")
        toolbar.grid_columnconfigure(0, weight=1, uniform="result_toolbar")
        toolbar.grid_columnconfigure(1, weight=1, uniform="result_toolbar")
        toolbar.grid_columnconfigure(2, weight=2, uniform="result_toolbar")

        view_group = tk.Frame(
            toolbar,
            bg=self.ui["panel_alt"],
            highlightthickness=1,
            highlightbackground=self.ui["border"],
            padx=10,
            pady=8,
        )
        view_group.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        for column in range(3):
            view_group.grid_columnconfigure(column, weight=1)
        ttk.Label(view_group, text="View", style="PanelAltStrong.TLabel").grid(
            row=0,
            column=0,
            columnspan=3,
            sticky="w",
            pady=(0, 6),
        )
        ttk.Checkbutton(
            view_group,
            text="Values",
            variable=self.show_values_var,
            style="CleanAlt.TCheckbutton",
            command=self._redraw_last_diagram,
        ).grid(row=1, column=0, sticky="w", padx=(0, 8))
        ttk.Checkbutton(
            view_group,
            text="Twiddles",
            variable=self.show_twiddles_var,
            style="CleanAlt.TCheckbutton",
            command=self._redraw_last_diagram,
        ).grid(row=1, column=1, sticky="w", padx=8)
        ttk.Checkbutton(
            view_group,
            text="Step",
            variable=self.step_mode_var,
            style="CleanAlt.TCheckbutton",
            command=self._toggle_step_mode,
        ).grid(row=1, column=2, sticky="w", padx=(8, 0))

        stage_group = tk.Frame(
            toolbar,
            bg=self.ui["panel_alt"],
            highlightthickness=1,
            highlightbackground=self.ui["border"],
            padx=10,
            pady=8,
        )
        stage_group.grid(row=0, column=1, sticky="nsew", padx=8)
        for column in range(3):
            stage_group.grid_columnconfigure(column, weight=1)
        ttk.Label(stage_group, text="Stage", style="PanelAltStrong.TLabel").grid(
            row=0,
            column=0,
            columnspan=3,
            sticky="w",
            pady=(0, 6),
        )
        self.prev_stage_button = ttk.Button(stage_group, text="<", style="Toolbar.TButton", command=self._previous_stage, width=4)
        self.prev_stage_button.grid(row=1, column=0, sticky="ew", padx=(0, 5))
        self.next_stage_button = ttk.Button(stage_group, text=">", style="Toolbar.TButton", command=self._next_stage, width=4)
        self.next_stage_button.grid(row=1, column=1, sticky="ew", padx=5)
        ttk.Button(stage_group, text="Cmp", style="Toolbar.TButton", command=self._open_compare_view, width=5).grid(row=1, column=2, sticky="ew", padx=(5, 0))
        self.prev_stage_button.state(["disabled"])
        self.next_stage_button.state(["disabled"])
        self.stage_steps_frame = tk.Frame(stage_group, bg=self.ui["panel_alt"])
        self.stage_steps_frame.grid(row=2, column=0, columnspan=3, sticky="ew", pady=(8, 0))

        export_group = tk.Frame(
            toolbar,
            bg=self.ui["panel_alt"],
            highlightthickness=1,
            highlightbackground=self.ui["border"],
            padx=10,
            pady=8,
        )
        export_group.grid(row=0, column=2, sticky="nsew", padx=(8, 0))
        for column in range(5):
            export_group.grid_columnconfigure(column, weight=1, uniform="tools")
        ttk.Label(export_group, text="Tools", style="PanelAltStrong.TLabel").grid(
            row=0,
            column=0,
            columnspan=5,
            sticky="w",
            pady=(0, 6),
        )
        actions = [
            ("Zoom +", self._zoom_in_view),
            ("Zoom -", self._zoom_out_view),
            ("Fit", self._reset_plot_view),
            ("Draw", self._redraw_last_diagram),
        ]
        for column, (text, command) in enumerate(actions):
            left_pad = 0 if column == 0 else 5
            ttk.Button(export_group, text=text, style="Toolbar.TButton", command=command, width=8).grid(
                row=1,
                column=column,
                sticky="ew",
                padx=(left_pad, 5),
            )

        export_menu_button = ttk.Menubutton(
            export_group,
            text="Export",
            style="Primary.Toolbar.TMenubutton",
            width=7,
        )
        export_menu_button.grid(row=1, column=len(actions), sticky="ew", padx=(5, 0))
        export_menu = tk.Menu(export_menu_button, tearoff=False, font=self.ui_fonts["small"])
        export_menu.add_command(label="Save PNG", command=self._save_png)
        export_menu.add_command(label="Save PDF", command=self._save_pdf)
        export_menu.add_command(label="Export CSV", command=self._export_results_csv)
        export_menu.add_separator()
        export_menu.add_command(label="Build Report", command=self._build_report_package)
        export_menu_button.configure(menu=export_menu)

        ttk.Label(
            parent,
            textvariable=self.stage_focus_var,
            style="PanelSmall.TLabel",
            justify="left",
        ).grid(row=1, column=0, sticky="ew", pady=(8, 0))

    def _build_inspector_panel(self, parent):
        inspector = ttk.LabelFrame(parent, text="Butterfly Inspector", padding=12, style="Card.TLabelframe")
        inspector.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        inspector.grid_columnconfigure(0, weight=1)

        ttk.Label(inspector, textvariable=self.inspector_title_var, style="PanelStrong.TLabel").grid(row=0, column=0, sticky="ew")
        ttk.Label(
            inspector,
            textvariable=self.inspector_meta_var,
            style="PanelSmall.TLabel",
            justify="left",
            wraplength=285,
        ).grid(row=1, column=0, sticky="ew", pady=(4, 8))
        for row, variable in enumerate(
            (self.inspector_inputs_var, self.inspector_outputs_var, self.inspector_rule_var),
            start=2,
        ):
            tk.Label(
                inspector,
                textvariable=variable,
                bg=self.ui["panel"],
                fg=self.ui["text"],
                font=self.ui_fonts["mono_small"] if row < 4 else self.ui_fonts["small"],
                justify="left",
                wraplength=285,
                anchor="w",
            ).grid(row=row, column=0, sticky="ew", pady=(0, 4))

    def _build_result_panel(self, parent):
        result = ttk.LabelFrame(parent, text="Final Outputs", padding=12, style="Card.TLabelframe")
        result.grid(row=1, column=0, sticky="nsew")
        result.grid_columnconfigure(0, weight=1)
        result.grid_rowconfigure(0, weight=1)

        cards_host = tk.Frame(result, bg=self.ui["panel"])
        cards_host.grid(row=0, column=0, sticky="nsew")
        cards_host.grid_columnconfigure(0, weight=1)
        cards_host.grid_rowconfigure(0, weight=1)

        self.result_cards_canvas = tk.Canvas(
            cards_host,
            height=132,
            bg=self.ui["panel"],
            highlightthickness=0,
            borderwidth=0,
        )
        self.result_cards_canvas.grid(row=0, column=0, sticky="nsew")

        result_cards_scrollbar = ttk.Scrollbar(
            cards_host,
            orient="vertical",
            command=self.result_cards_canvas.yview,
            style="Panel.Vertical.TScrollbar",
        )
        result_cards_scrollbar.grid(row=0, column=1, sticky="ns", padx=(10, 0))
        self.result_cards_canvas.configure(yscrollcommand=result_cards_scrollbar.set)

        self.result_cards_container = tk.Frame(self.result_cards_canvas, bg=self.ui["panel"])
        self.result_cards_window = self.result_cards_canvas.create_window((0, 0), window=self.result_cards_container, anchor="nw")
        self.result_cards_container.bind(
            "<Configure>",
            lambda e: self.result_cards_canvas.configure(scrollregion=self.result_cards_canvas.bbox("all")),
        )
        self.result_cards_canvas.bind(
            "<Configure>",
            lambda e: self.result_cards_canvas.itemconfig(self.result_cards_window, width=e.width),
        )

    def _position_workspace_sash(self):
        if not hasattr(self, "workspace_pane"):
            return
        try:
            orient = str(self.workspace_pane.cget("orient"))
            if orient == "horizontal":
                width = self.workspace_pane.winfo_width()
                if width > 0:
                    self.workspace_pane.sash_place(0, int(width * 0.72), 0)
                return

            height = self.workspace_pane.winfo_height()
            if height > 0:
                self.workspace_pane.sash_place(0, 0, int(height * 0.70))
        except tk.TclError:
            pass

    def _set_results_placeholder(self):
        self._set_result_box_placeholder()
        self._set_inspector_placeholder()

    def _clear_result_cards(self):
        for widget in self.result_cards_container.winfo_children():
            widget.destroy()

    def _build_result_card(self, parent, title, value, row, column, accent_color):
        card = tk.Frame(
            parent,
            bg=self.ui["panel_alt"],
            bd=0,
            highlightthickness=1,
            highlightbackground=self.ui["border"],
            padx=10,
            pady=8,
        )
        card.grid(row=row, column=column, sticky="nsew", padx=5, pady=5)

        tk.Frame(card, bg=accent_color, height=3).pack(fill="x", anchor="n", pady=(0, 8))

        tk.Label(
            card,
            text=title,
            bg=self.ui["panel_alt"],
            fg=accent_color,
            font=self.ui_fonts["badge"],
        ).pack(anchor="w")
        tk.Label(
            card,
            text=value,
            bg=self.ui["panel_alt"],
            fg=self.ui["text"],
            font=self.ui_fonts["mono_small"],
            justify="left",
            wraplength=245,
        ).pack(anchor="w", pady=(4, 0))

    def _set_result_box_placeholder(self):
        self.result_box_title_var.set("Final FFT Outputs")
        self.result_box_meta_var.set("Awaiting run")
        self.result_box_error_var.set("Max difference: -")
        self._clear_result_cards()

        for col in range(8):
            self.result_cards_container.grid_columnconfigure(col, weight=0, uniform="")
        self.result_cards_container.grid_columnconfigure(0, weight=1)

        placeholder = tk.Frame(
            self.result_cards_container,
            bg=self.ui["panel_alt"],
            bd=0,
            highlightthickness=1,
            highlightbackground=self.ui["border"],
            padx=12,
            pady=10,
        )
        placeholder.grid(row=0, column=0, sticky="ew", padx=5, pady=5)
        tk.Label(
            placeholder,
            text="No output yet.",
            bg=self.ui["panel_alt"],
            fg=self.ui["muted"],
            font=self.ui_fonts["body"],
            justify="left",
        ).pack(anchor="w")
        self.result_cards_canvas.yview_moveto(0.0)

    def _result_card_columns(self, count):
        if count <= 4:
            return 2
        return 1

    def _populate_result_cards(self, values):
        self._clear_result_cards()
        count = len(values)
        columns = max(1, self._result_card_columns(count))
        palette = ["#2f6df6", "#0f766e", "#7c3aed", "#d97706", "#be123c", "#16a34a"]

        for col in range(8):
            self.result_cards_container.grid_columnconfigure(col, weight=0, uniform="")
        for col in range(columns):
            self.result_cards_container.grid_columnconfigure(col, weight=1, uniform="result_col")

        for idx, value in enumerate(values):
            row = idx // columns
            column = idx % columns
            self._build_result_card(
                self.result_cards_container,
                f"X({idx})",
                complex_full_str(value),
                row,
                column,
                palette[idx % len(palette)],
            )

        self.result_cards_canvas.yview_moveto(0.0)
