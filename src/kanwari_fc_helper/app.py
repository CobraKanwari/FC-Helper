"""Tkinter desktop UI for Kanwari FC Helper."""

from __future__ import annotations

import argparse
import sys
import threading
import tkinter as tk
from datetime import datetime
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

# Windows taskbar: group under our identity instead of python.exe / pyw.
APP_USER_MODEL_ID = "Kanwari.FCHelper"

from .boosts import TRACKABLE_GROUPS
from .branding import APP_NAME, app_icon_ico, app_icon_png
from .win_taskbar import set_process_app_user_model_id
from .channels import PRESET_CHANNELS, merge_channels, normalize_channel_name
from .contributions import ScanRow, format_charge_label
from .esi import (
    EsiError,
    EsiOfflineError,
    ensure_name_index,
    name_index_ready,
    resolve_system_by_name,
    search_systems,
)
from .scanner import capture_file_baseline, merge_file_baseline, scan_folder
from .pidgin import PidginSessionMonitor, default_pidgin_jabber_hint
from .settings import (
    add_custom_channel,
    get_custom_channels,
    get_log_folder,
    get_pidgin_log_folder,
    remove_custom_channel,
    set_log_folder,
    set_pidgin_log_folder,
)
from .systems import (
    DEFAULT_TITAN_RANGE_LY,
    FIXED_START_SYSTEM,
    TITAN_SKILLS_LEVEL,
    format_distance_ly_de,
    in_titan_range,
)
from .version import VERSION

AUTOCOMPLETE_DELAY_MS = 280
AUTOCOMPLETE_MIN_CHARS = 2
BORDER_THICK = 4
BORDER_GREEN = "#1e8449"
BORDER_RED = "#c0392b"
BORDER_RED_DIM = "#f5b7b1"
BORDER_NEUTRAL = "#c8c8c8"
BLINK_INTERVAL_MS = 450

# Status colors for charge rows
COLOR_MAP = {
    "red": "#c0392b",
    "yellow": "#d4a017",
    "green": "#1e8449",
}

# Coverage grid: Armor | Shield / Info | Skirmish
COVERAGE_GRID: tuple[tuple[str, str], ...] = (
    ("Armor", "Shield"),
    ("Info", "Skirmish"),
)

# Auto-poll interval while the app runs (new links without clicking Scan).
POLL_INTERVAL_MS = 2500

# Readable default size (System-Check beside Boost Channels); still resizable.
WINDOW_GEOMETRY = "900x700"
WINDOW_MINSIZE = (800, 620)


class KanwariFCHelperApp(tk.Tk):
    def __init__(self, initial_folder: Path | None = None) -> None:
        super().__init__()
        self.title(f"{APP_NAME}  v{VERSION}")
        self.geometry(WINDOW_GEOMETRY)
        self.minsize(*WINDOW_MINSIZE)
        self.resizable(True, True)
        self._icon_photo = None  # keep PhotoImage reference alive
        self._apply_window_icon()

        self.log_folder: Path | None = None
        # Session-only: path → byte size at start/reset; scans count only new bytes.
        self.file_baseline: dict[str, int] = {}
        self._baseline_ready = False
        self._last_scan_at: datetime | None = None
        self._poll_after_id: str | None = None
        # Always all groups + preset channels checked at startup; session-only toggles
        # (never persist unchecked boost-group / preset checkboxes across restarts).
        self.group_vars: dict[str, tk.BooleanVar] = {
            name: tk.BooleanVar(value=True) for name in TRACKABLE_GROUPS
        }
        self.group_content: dict[str, ttk.Frame] = {}
        self.channel_vars: dict[str, tk.BooleanVar] = {
            name: tk.BooleanVar(value=True) for name in PRESET_CHANNELS
        }
        self.custom_channels: list[str] = get_custom_channels()
        # Custom channels: checked by default at start / when newly added (session toggle).
        self.custom_channel_vars: dict[str, tk.BooleanVar] = {
            name: tk.BooleanVar(value=True) for name in self.custom_channels
        }
        self._target_ac_after: str | None = None
        self._blink_after: str | None = None
        self._blink_active = False
        self._blink_on = False
        self.pidgin_monitor = PidginSessionMonitor()
        self._last_applied_formup: str | None = None
        # Prefer local cache immediately so typing works without waiting on ESI.
        self._esi_index_ready = name_index_ready()
        self._esi_index_loading = False
        self._autocomplete_query: str = ""
        # Skip full widget rebuild when poll finds nothing new (prevents UI "shake").
        self._last_ui_fingerprint: tuple | None = None

        self._build_ui()
        folder = initial_folder if initial_folder is not None else get_log_folder()
        if folder is not None and folder.is_dir():
            self.log_folder = folder
            self.folder_label.configure(text=str(self.log_folder))
        pidgin = get_pidgin_log_folder()
        if pidgin is not None:
            # Startup stays empty; only pings that arrive after this baseline count.
            self._apply_pidgin_folder(pidgin, persist=False, catch_up=False)
        self._rebuild_custom_rows()
        # First scan captures file-size baseline so historical links start at 0.
        self.refresh_results()
        self._schedule_poll()
        self._warm_esi_name_index()

    def _build_ui(self) -> None:
        pad = {"padx": 10, "pady": 4}

        header = ttk.Frame(self)
        header.pack(fill=tk.X, **pad)
        ttk.Label(
            header,
            text=APP_NAME,
            font=("Segoe UI", 12, "bold"),
        ).pack(side=tk.LEFT, anchor=tk.W)
        ttk.Label(
            header,
            text=f"v{VERSION}",
            font=("Segoe UI", 10),
        ).pack(side=tk.LEFT, anchor=tk.W, padx=(8, 0))

        folder_frame = ttk.Frame(self)
        folder_frame.pack(fill=tk.X, **pad)
        ttk.Button(
            folder_frame,
            text="Eve Log Ordner",
            command=self.choose_folder,
        ).pack(side=tk.LEFT)
        self.folder_label = ttk.Label(
            folder_frame,
            text="Kein Ordner gewählt",
            wraplength=480,
        )
        self.folder_label.pack(side=tk.LEFT, padx=8)

        pidgin_frame = ttk.Frame(self)
        pidgin_frame.pack(fill=tk.X, **pad)
        ttk.Button(
            pidgin_frame,
            text="Pidgin-Log-Ordner wählen…",
            command=self.choose_pidgin_folder,
        ).pack(side=tk.LEFT)
        self.pidgin_folder_label = ttk.Label(
            pidgin_frame,
            text="Kein Pidgin-Ordner gewählt",
            wraplength=480,
        )
        self.pidgin_folder_label.pack(side=tk.LEFT, padx=8)

        self.pidgin_formup_label = ttk.Label(
            self,
            text="Delve911 System: —",
            foreground="#555555",
        )
        self.pidgin_formup_label.pack(anchor=tk.W, padx=10, pady=(0, 4))

        # Same vertical band: Boost Channels (left) + System-Check (right).
        mid_row = ttk.Frame(self)
        mid_row.pack(fill=tk.X, **pad)
        mid_row.columnconfigure(0, weight=1)
        mid_row.columnconfigure(1, weight=0)

        channels = ttk.LabelFrame(
            mid_row,
            text="Boost Channels (Logs mit diesen Channel-Namen)",
        )
        channels.grid(row=0, column=0, sticky=tk.NSEW, padx=(0, 6))
        grid = ttk.Frame(channels)
        grid.pack(padx=8, pady=6, fill=tk.BOTH, expand=True)
        for idx, name in enumerate(PRESET_CHANNELS):
            ttk.Checkbutton(
                grid,
                text=name,
                variable=self.channel_vars[name],
                command=self.on_preset_channels_changed,
            ).grid(row=idx // 3, column=idx % 3, sticky=tk.W, padx=12, pady=2)

        system_check = ttk.LabelFrame(mid_row, text="System-Check")
        system_check.grid(row=0, column=1, sticky=tk.NSEW)
        check_inner = ttk.Frame(system_check)
        check_inner.pack(padx=8, pady=6, fill=tk.BOTH, expand=True)
        ttk.Label(
            check_inner,
            text=f"Start System: {FIXED_START_SYSTEM}",
            font=("Segoe UI", 10, "bold"),
        ).pack(anchor=tk.W)
        ttk.Label(
            check_inner,
            text=(
                f"Titan-Reichweite Skills {TITAN_SKILLS_LEVEL} → "
                f"{format_distance_ly_de(DEFAULT_TITAN_RANGE_LY, digits=1)} LY"
            ),
            font=("Segoe UI", 8),
            foreground="#555555",
        ).pack(anchor=tk.W)

        target_row = ttk.Frame(check_inner)
        target_row.pack(anchor=tk.W, pady=(6, 0), fill=tk.X)
        self.target_border = tk.Frame(
            target_row,
            highlightthickness=BORDER_THICK,
            highlightbackground=BORDER_NEUTRAL,
            highlightcolor=BORDER_NEUTRAL,
            bd=0,
        )
        self.target_border.pack(side=tk.LEFT, fill=tk.X, expand=True)
        self.target_combo = ttk.Combobox(self.target_border, width=18)
        self.target_combo.pack(fill=tk.X, padx=2, pady=2)
        # KeyRelease + KeyPress: Autocomplete muss während Tippens Vorschläge öffnen.
        self.target_combo.bind("<KeyRelease>", self._schedule_target_autocomplete)
        self.target_combo.bind("<KeyPress>", self._schedule_target_autocomplete_soft)
        self.target_combo.bind("<<Paste>>", self._schedule_target_autocomplete_paste)
        self.target_combo.bind("<Return>", self._accept_suggestion_or_check)
        self.target_combo.bind("<Down>", self._move_suggestion_key)
        self.target_combo.bind("<Up>", self._move_suggestion_key)
        self.target_combo.bind("<FocusOut>", self._on_target_focus_out, add="+")
        # ttk's popdown does `focus -force` on the listbox. On Windows the next
        # keystrokes then never reach the entry, so typing stops after the
        # dropdown opens. Leave focus in the field; mouse clicks still select.
        self.bind_class("ComboboxListbox", "<Map>", "")
        ttk.Button(target_row, text="Prüfen", command=self.run_system_check).pack(
            side=tk.LEFT, padx=(6, 0)
        )

        self.system_check_result = ttk.Label(
            check_inner,
            text="Zielsystem eingeben, dann Prüfen / Enter.",
            wraplength=260,
            justify=tk.LEFT,
        )
        self.system_check_result.pack(anchor=tk.W, pady=(4, 0))

        custom = ttk.LabelFrame(self, text="Eigene Channels")
        custom.pack(fill=tk.X, **pad)
        custom_row = ttk.Frame(custom)
        custom_row.pack(fill=tk.X, padx=8, pady=4)
        self.custom_entry = ttk.Entry(custom_row)
        self.custom_entry.pack(side=tk.LEFT, fill=tk.X, expand=True)
        self.custom_entry.bind("<Return>", lambda _e: self.add_custom_channel())
        ttk.Button(custom_row, text="Hinzufügen", command=self.add_custom_channel).pack(
            side=tk.LEFT, padx=(6, 0)
        )
        self.custom_rows = ttk.Frame(custom)
        self.custom_rows.pack(fill=tk.X, padx=8, pady=(0, 6))

        actions = ttk.Frame(self)
        actions.pack(fill=tk.X, **pad)
        ttk.Button(
            actions,
            text="Stand zurücksetzen",
            command=self.reset_stand,
        ).pack(side=tk.LEFT)

        results = ttk.LabelFrame(self, text="Missing Boosts / Coverage")
        results.pack(fill=tk.BOTH, expand=True, **pad)

        canvas = tk.Canvas(results, highlightthickness=0)
        scrollbar = ttk.Scrollbar(results, orient=tk.VERTICAL, command=canvas.yview)
        self.list_frame = ttk.Frame(canvas)
        self.list_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all")),
        )
        self._canvas_window = canvas.create_window(
            (0, 0), window=self.list_frame, anchor=tk.NW
        )
        canvas.configure(yscrollcommand=scrollbar.set)
        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=4, pady=4)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        canvas.bind(
            "<Configure>",
            lambda e: canvas.itemconfigure(self._canvas_window, width=e.width),
        )

        self._canvas = canvas
        self._build_coverage_grid()
        self._bind_mousewheel(results)
        self._bind_mousewheel(canvas)
        self._bind_mousewheel(self.list_frame)
        self.status_bar = ttk.Label(self, text="", relief=tk.SUNKEN, anchor=tk.W)
        self.status_bar.pack(fill=tk.X, side=tk.BOTTOM)

        self.protocol("WM_DELETE_WINDOW", self._on_close)

    def _apply_window_icon(self, *, retry: bool = True) -> None:
        """Use Kanwari FC Helper icon instead of the default Python symbol."""
        try:
            self.update_idletasks()
        except tk.TclError:
            pass

        ico = app_icon_ico()
        if ico is not None:
            ico_path = str(ico.resolve())
            try:
                self.iconbitmap(default=ico_path)
            except tk.TclError:
                try:
                    self.iconbitmap(ico_path)
                except tk.TclError:
                    pass

        png = app_icon_png()
        if png is not None:
            try:
                # Keep PhotoImage on self so Tk does not GC the image.
                self._icon_photo = tk.PhotoImage(file=str(png.resolve()))
                self.iconphoto(True, self._icon_photo)
            except tk.TclError:
                # Some Tk builds cannot load large PNGs; keep ICO-only if that worked.
                self._icon_photo = None

        if retry:
            # One deferred retry after the window is mapped (taskbar icon on Windows).
            def _retry_icon() -> None:
                try:
                    if self.winfo_exists():
                        self._apply_window_icon(retry=False)
                except tk.TclError:
                    pass

            self.after(120, _retry_icon)

    def _build_coverage_grid(self) -> None:
        """Armor/Shield/Info/Skirmish boxes with per-group track checkboxes as titles."""
        grid = ttk.Frame(self.list_frame)
        grid.pack(fill=tk.BOTH, expand=True, padx=4, pady=4)
        grid.columnconfigure(0, weight=1)
        grid.columnconfigure(1, weight=1)
        self._bind_mousewheel(grid)
        self.group_content = {}

        for row_idx, (left, right) in enumerate(COVERAGE_GRID):
            for col_idx, group_name in enumerate((left, right)):
                # tk.Checkbutton as LabelFrame title: box + name both clickable.
                header = tk.Frame(grid)
                tk.Checkbutton(
                    header,
                    text=group_name,
                    variable=self.group_vars[group_name],
                    command=self.refresh_results,
                    onvalue=True,
                    offvalue=False,
                    cursor="hand2",
                    anchor=tk.W,
                    padx=2,
                    pady=0,
                ).pack(side=tk.LEFT)
                box = ttk.LabelFrame(grid, labelwidget=header)
                box.grid(row=row_idx, column=col_idx, sticky="nsew", padx=6, pady=4)
                self._bind_mousewheel(box)
                content = ttk.Frame(box)
                content.pack(fill=tk.BOTH, expand=True, padx=2, pady=2)
                self._bind_mousewheel(content)
                self.group_content[group_name] = content

    def _bind_mousewheel(self, widget: tk.Misc) -> None:
        widget.bind("<MouseWheel>", self._on_mousewheel, add="+")
        widget.bind("<Button-4>", self._on_mousewheel, add="+")
        widget.bind("<Button-5>", self._on_mousewheel, add="+")

    def _on_mousewheel(self, event: tk.Event) -> str | None:
        if event.num == 4 or getattr(event, "delta", 0) > 0:
            self._canvas.yview_scroll(-1, "units")
        elif event.num == 5 or getattr(event, "delta", 0) < 0:
            self._canvas.yview_scroll(1, "units")
        return "break"

    def _schedule_poll(self) -> None:
        if self._poll_after_id is not None:
            try:
                self.after_cancel(self._poll_after_id)
            except tk.TclError:
                pass
        self._poll_after_id = self.after(POLL_INTERVAL_MS, self._auto_poll)

    def _auto_poll(self) -> None:
        self._poll_after_id = None
        try:
            self.refresh_results()
            self._poll_pidgin_formups()
        finally:
            self._schedule_poll()

    def _update_pidgin_formup_label(self, system: str | None = None) -> None:
        name = system if system is not None else self.pidgin_monitor.last_formup
        if name:
            self.pidgin_formup_label.configure(
                text=f"Delve911 System: {name}",
                foreground="#1e8449",
            )
        else:
            self.pidgin_formup_label.configure(
                text="Delve911 System: —",
                foreground="#555555",
            )

    def _apply_pidgin_folder(
        self,
        folder: Path,
        *,
        persist: bool,
        catch_up: bool = True,
    ) -> None:
        if persist:
            set_pidgin_log_folder(folder)
        self.pidgin_monitor.set_folder(folder)
        resolved = self.pidgin_monitor.folder
        label = str(resolved) if resolved is not None else str(folder)
        self.pidgin_folder_label.configure(text=label)
        self._last_applied_formup = None
        self._update_pidgin_formup_label(None)
        # Capture baseline immediately so historical Formups stay ignored for poll.
        self.pidgin_monitor.capture_baseline()
        if catch_up:
            self._catch_up_pidgin_system()

    def _catch_up_pidgin_system(self) -> None:
        latest = self.pidgin_monitor.peek_latest_system()
        if not latest:
            return
        self._apply_formup_and_check(latest)

    def _poll_pidgin_formups(self) -> None:
        new_systems = self.pidgin_monitor.poll_new_formups()
        if not new_systems:
            return
        # Latest Formup wins; apply + Titan-check immediately (no extra wait).
        self._apply_formup_and_check(new_systems[-1])

    def _apply_formup_and_check(self, system: str) -> None:
        """Set Ziel from Delve911 and run the same check as Prüfen right away."""
        system = system.strip()
        if not system:
            return
        self._update_pidgin_formup_label(system)
        already = system.casefold() == (self._last_applied_formup or "").casefold()
        combo_has_same = self.target_combo.get().strip().casefold() == system.casefold()
        if already and combo_has_same:
            return
        self._last_applied_formup = system
        self.target_combo.set(system)
        self.update_idletasks()
        self.run_system_check()

    def _cancel_blink(self) -> None:
        self._blink_active = False
        self._blink_on = False
        if self._blink_after is not None:
            try:
                self.after_cancel(self._blink_after)
            except tk.TclError:
                pass
            self._blink_after = None

    def _set_target_border(self, color: str) -> None:
        self.target_border.configure(
            highlightbackground=color,
            highlightcolor=color,
            highlightthickness=BORDER_THICK,
        )

    def _apply_range_border(self, in_range: bool) -> None:
        self._cancel_blink()
        if in_range:
            self._set_target_border(BORDER_GREEN)
            return
        self._blink_active = True
        self._blink_on = True
        self._set_target_border(BORDER_RED)
        self._blink_after = self.after(BLINK_INTERVAL_MS, self._blink_red_step)

    def _blink_red_step(self) -> None:
        self._blink_after = None
        if not self._blink_active:
            return
        self._blink_on = not self._blink_on
        self._set_target_border(BORDER_RED if self._blink_on else BORDER_RED_DIM)
        self._blink_after = self.after(BLINK_INTERVAL_MS, self._blink_red_step)

    def _on_close(self) -> None:
        self._cancel_blink()
        if self._target_ac_after is not None:
            try:
                self.after_cancel(self._target_ac_after)
            except tk.TclError:
                pass
            self._target_ac_after = None
        if self._poll_after_id is not None:
            try:
                self.after_cancel(self._poll_after_id)
            except tk.TclError:
                pass
            self._poll_after_id = None
        self.destroy()

    def selected_groups(self) -> set[str]:
        return {name for name, var in self.group_vars.items() if var.get()}

    def selected_channels(self) -> set[str]:
        presets = {name for name, var in self.channel_vars.items() if var.get()}
        customs = {
            name
            for name, var in self.custom_channel_vars.items()
            if var.get() and name in self.custom_channels
        }
        return merge_channels(presets, list(customs))

    def _anchor_new_channel_files(self) -> None:
        """When channels change, ignore history in newly matched files."""
        if not self._baseline_ready:
            return
        self.file_baseline = merge_file_baseline(
            self.file_baseline,
            self.log_folder,
            self.selected_channels(),
        )

    def on_preset_channels_changed(self) -> None:
        # Session-only uncheck; next start all presets are checked again.
        self._anchor_new_channel_files()
        self.refresh_results()

    def on_custom_channel_toggled(self) -> None:
        self._anchor_new_channel_files()
        self.refresh_results()

    def _rebuild_custom_rows(self) -> None:
        """Render eigene Channels: [x] Name  🗑"""
        for child in self.custom_rows.winfo_children():
            child.destroy()
        if not self.custom_channels:
            ttk.Label(
                self.custom_rows,
                text="Noch keine eigenen Channels — oben einen Namen eintragen.",
                foreground="#666666",
            ).pack(anchor=tk.W, pady=2)
            return
        for name in self.custom_channels:
            if name not in self.custom_channel_vars:
                self.custom_channel_vars[name] = tk.BooleanVar(value=True)
            row = ttk.Frame(self.custom_rows)
            row.pack(fill=tk.X, pady=1)
            ttk.Checkbutton(
                row,
                text=name,
                variable=self.custom_channel_vars[name],
                command=self.on_custom_channel_toggled,
            ).pack(side=tk.LEFT)
            ttk.Button(
                row,
                text="🗑",
                width=3,
                command=lambda n=name: self.delete_custom_channel(n),
            ).pack(side=tk.RIGHT)

    def add_custom_channel(self) -> None:
        name = normalize_channel_name(self.custom_entry.get())
        if not name:
            return
        if name.casefold() in {c.casefold() for c in PRESET_CHANNELS}:
            messagebox.showinfo(
                APP_NAME,
                f'"{name}" ist bereits ein voreingestellter Channel — bitte oben anhaken.',
            )
            self.custom_entry.delete(0, tk.END)
            return
        before = set(self.custom_channels)
        self.custom_channels = add_custom_channel(name)
        self.custom_entry.delete(0, tk.END)
        for added in self.custom_channels:
            if added not in before:
                self.custom_channel_vars[added] = tk.BooleanVar(value=True)
        self._rebuild_custom_rows()
        self._anchor_new_channel_files()
        self.refresh_results()

    def delete_custom_channel(self, name: str) -> None:
        self.custom_channels = remove_custom_channel(name)
        self.custom_channel_vars.pop(name, None)
        self._rebuild_custom_rows()
        self.refresh_results()

    def _warm_esi_name_index(self) -> None:
        """Load / refresh ESI system-name cache off the UI thread."""
        if self._esi_index_loading:
            return
        self._esi_index_loading = True

        def worker() -> None:
            ok = False
            err: str | None = None
            try:
                ensure_name_index()
                ok = True
            except EsiOfflineError as exc:
                err = str(exc)
            except EsiError as exc:
                err = str(exc)
            except Exception as exc:  # noqa: BLE001 — surface any warm failure
                err = f"Systemliste konnte nicht geladen werden: {exc}"
            self.after(0, lambda: self._on_esi_index_warmed(ok, err))

        threading.Thread(target=worker, daemon=True, name="esi-name-index").start()

    def _on_esi_index_warmed(self, ok: bool, err: str | None) -> None:
        self._esi_index_loading = False
        # Warm may "succeed" on a tiny partial cache — gate on real index size.
        self._esi_index_ready = bool(ok) and name_index_ready()
        if not ok and err:
            # Don't overwrite an active Titan-check result unless still idle.
            current = str(self.system_check_result.cget("text") or "")
            if "Zielsystem eingeben" in current or "Systemliste" in current:
                self.system_check_result.configure(text=err)
            return
        # If user already typed while loading, refresh suggestions now.
        if self.target_combo.get().strip():
            self._run_target_autocomplete()

    def _schedule_target_autocomplete_soft(self, event: tk.Event) -> None:
        """KeyPress: schedule after the character is inserted (via short after)."""
        if event.keysym in (
            "Up",
            "Down",
            "Left",
            "Right",
            "Return",
            "Tab",
            "Escape",
            "Prior",
            "Next",
            "Shift_L",
            "Shift_R",
            "Control_L",
            "Control_R",
            "Alt_L",
            "Alt_R",
        ):
            return
        self._arm_target_autocomplete(delay_ms=AUTOCOMPLETE_DELAY_MS)

    def _schedule_target_autocomplete_paste(self, _event: tk.Event) -> None:
        self._arm_target_autocomplete(delay_ms=50)

    def _schedule_target_autocomplete(self, event: tk.Event) -> None:
        if event.keysym in (
            "Up",
            "Down",
            "Left",
            "Right",
            "Return",
            "Tab",
            "Escape",
            "Prior",
            "Next",
        ):
            return
        self._arm_target_autocomplete(delay_ms=AUTOCOMPLETE_DELAY_MS)

    def _arm_target_autocomplete(self, *, delay_ms: int) -> None:
        if self._target_ac_after is not None:
            try:
                self.after_cancel(self._target_ac_after)
            except tk.TclError:
                pass
        self._target_ac_after = self.after(delay_ms, self._run_target_autocomplete)

    def _post_target_dropdown(self) -> None:
        """Open the Combobox suggestion list (ttk does not do this when values change)."""
        try:
            self.update_idletasks()
            self.tk.call("ttk::combobox::Post", self.target_combo)
        except tk.TclError:
            try:
                # Fallback for older Tcl builds.
                self.target_combo.event_generate("<Button-1>")
            except tk.TclError:
                pass

    def _run_target_autocomplete(self) -> None:
        self._target_ac_after = None
        query = self.target_combo.get().strip()
        self._autocomplete_query = query
        if len(query) < AUTOCOMPLETE_MIN_CHARS:
            self.target_combo.configure(values=())
            self._unpost_target_dropdown()
            return
        if not self._esi_index_ready and self._esi_index_loading:
            self.system_check_result.configure(
                text="Systemliste wird geladen… gleich tippen oder warten."
            )
            self._warm_esi_name_index()
            return
        if not self._esi_index_ready:
            # First keystrokes before warm finished — kick load and retry shortly.
            self.system_check_result.configure(text="Systemliste wird geladen…")
            self._warm_esi_name_index()
            self._arm_target_autocomplete(delay_ms=400)
            return
        try:
            hits = search_systems(query, limit=25)
        except EsiOfflineError as exc:
            self.system_check_result.configure(text=str(exc))
            return
        except EsiError as exc:
            self.system_check_result.configure(text=str(exc))
            return
        # Query may have changed while ESI ran; don't clobber newer input.
        if self.target_combo.get().strip() != query:
            return
        names = [name for _sid, name in hits]
        typed = self.target_combo.get()
        try:
            cursor = self.target_combo.index(tk.INSERT)
        except tk.TclError:
            cursor = len(typed)
        self.target_combo.configure(values=names)
        # Keep what the user typed; only open the suggestion list.
        if self.target_combo.get() != typed:
            self.target_combo.set(typed)
            try:
                self.target_combo.icursor(cursor)
            except tk.TclError:
                pass
        if not names:
            self._unpost_target_dropdown()
            return
        if self.focus_get() == self.target_combo:
            self._post_target_dropdown()

    def _dropdown_open(self) -> bool:
        popdown = f"{self.target_combo}.popdown"
        try:
            return bool(int(self.tk.call("winfo", "ismapped", popdown)))
        except tk.TclError:
            return False

    def _suggestion_listbox(self) -> str | None:
        path = f"{self.target_combo}.popdown.f.l"
        try:
            if not int(self.tk.call("winfo", "exists", path)):
                return None
        except tk.TclError:
            return None
        return path

    def _unpost_target_dropdown(self) -> None:
        try:
            self.tk.call("ttk::combobox::Unpost", self.target_combo)
        except tk.TclError:
            pass

    def _highlighted_suggestion(self) -> str | None:
        lb = self._suggestion_listbox()
        if lb is None or not self._dropdown_open():
            return None
        try:
            selected = self.tk.call(lb, "curselection")
        except tk.TclError:
            return None
        if not selected:
            return None
        idx = int(selected[0])
        values = [str(v) for v in self.target_combo.cget("values")]
        if 0 <= idx < len(values):
            return values[idx]
        return None

    def _move_suggestion_key(self, event: tk.Event) -> str | None:
        """Move the open suggestion highlight without replacing the typed text."""
        if not self._dropdown_open():
            return None
        lb = self._suggestion_listbox()
        if lb is None:
            return None
        try:
            size = int(self.tk.call(lb, "size"))
        except tk.TclError:
            return "break"
        if size <= 0:
            return "break"
        try:
            selected = self.tk.call(lb, "curselection")
        except tk.TclError:
            selected = ()
        idx = int(selected[0]) if selected else 0
        delta = 1 if event.keysym == "Down" else -1
        idx = max(0, min(size - 1, idx + delta))
        try:
            self.tk.call(lb, "selection", "clear", 0, "end")
            self.tk.call(lb, "selection", "set", idx)
            self.tk.call(lb, "activate", idx)
            self.tk.call(lb, "see", idx)
        except tk.TclError:
            pass
        return "break"

    def _on_target_focus_out(self, _event: tk.Event) -> None:
        # Delay so a click on the suggestion list still registers.
        self.after(180, self._unpost_if_target_focus_left)

    def _unpost_if_target_focus_left(self) -> None:
        try:
            if not self.winfo_exists():
                return
            focus = str(self.tk.call("focus") or "")
        except tk.TclError:
            return
        combo = str(self.target_combo)
        popdown = f"{combo}.popdown"
        if focus == combo or focus.startswith(popdown):
            return
        self._unpost_target_dropdown()

    def _accept_suggestion_or_check(self, _event: tk.Event | None = None) -> str:
        """Enter: exact match, otherwise the highlighted suggestion, then Prüfen."""
        typed = self.target_combo.get().strip()
        values = [str(v) for v in self.target_combo.cget("values")]
        exact = next((v for v in values if v.casefold() == typed.casefold()), None)
        if exact:
            self.target_combo.set(exact)
        else:
            highlighted = self._highlighted_suggestion()
            if highlighted:
                self.target_combo.set(highlighted)
        self._unpost_target_dropdown()
        self.run_system_check()
        return "break"

    def run_system_check(self) -> None:
        target_name = self.target_combo.get().strip()
        if not target_name:
            self._cancel_blink()
            self._set_target_border(BORDER_NEUTRAL)
            self.system_check_result.configure(text="Bitte ein Zielsystem eingeben.")
            return

        self.system_check_result.configure(text="Prüfe Systeme über ESI…")
        self.update_idletasks()
        try:
            origin = resolve_system_by_name(FIXED_START_SYSTEM)
            target = resolve_system_by_name(target_name)
            reachable, dist = in_titan_range(
                origin, target, max_ly=DEFAULT_TITAN_RANGE_LY
            )
        except EsiOfflineError as exc:
            self._cancel_blink()
            self._set_target_border(BORDER_NEUTRAL)
            self.system_check_result.configure(text=str(exc))
            return
        except EsiError as exc:
            self._cancel_blink()
            self._set_target_border(BORDER_NEUTRAL)
            self.system_check_result.configure(text=str(exc))
            return

        self.target_combo.set(target.name)
        dist_txt = format_distance_ly_de(dist)
        limit_txt = format_distance_ly_de(DEFAULT_TITAN_RANGE_LY, digits=1)
        self._apply_range_border(reachable)
        if reachable:
            msg = (
                f"In Reichweite — {FIXED_START_SYSTEM} → {target.name}: "
                f"{dist_txt} LY (Limit {limit_txt} LY)."
            )
        else:
            msg = (
                f"Außerhalb der Reichweite — {FIXED_START_SYSTEM} → {target.name}: "
                f"{dist_txt} LY (Limit {limit_txt} LY)."
            )
        self.system_check_result.configure(text=msg)

    def choose_folder(self) -> None:
        path = filedialog.askdirectory(title="Eve Log Ordner")
        if path:
            self.log_folder = Path(path)
            set_log_folder(self.log_folder)
            self.folder_label.configure(text=str(self.log_folder))
            # New folder → fresh file-size baseline (ignore historical links).
            self._baseline_ready = False
            self.file_baseline = {}
            self.refresh_results()

    def choose_pidgin_folder(self) -> None:
        initial = None
        current = get_pidgin_log_folder()
        if current is not None and current.is_dir():
            initial = str(current)
        else:
            hint = default_pidgin_jabber_hint()
            if hint is not None:
                initial = str(hint)
        path = filedialog.askdirectory(
            title="Pidgin-Log-Ordner wählen (Delve911)",
            initialdir=initial,
        )
        if path:
            self._apply_pidgin_folder(Path(path), persist=True)

    def reset_stand(self) -> None:
        """Retake file-size baseline and clear the range check."""
        self._baseline_ready = False
        self.file_baseline = {}
        self._reset_system_check()
        self.refresh_results()

    def _reset_system_check(self) -> None:
        """Clear Zielsystem, Reichweite and the Delve911 system line."""
        if self._target_ac_after is not None:
            try:
                self.after_cancel(self._target_ac_after)
            except tk.TclError:
                pass
            self._target_ac_after = None
        self._unpost_target_dropdown()
        self.target_combo.configure(values=())
        self.target_combo.set("")
        self._autocomplete_query = ""
        self._cancel_blink()
        self._set_target_border(BORDER_NEUTRAL)
        self.system_check_result.configure(
            text="Zielsystem eingeben, dann Prüfen / Enter."
        )
        self._last_applied_formup = None
        self.pidgin_monitor.last_formup = None
        self._update_pidgin_formup_label(None)

    def _scan_with_baseline(self) -> list:
        """Capture file-size baseline on first call, then count only new bytes."""
        groups = self.selected_groups()
        channels = self.selected_channels()
        if not self._baseline_ready:
            self.file_baseline = capture_file_baseline(self.log_folder, channels)
            self._baseline_ready = True
        return scan_folder(
            self.log_folder,
            groups,
            channels=channels,
            file_baseline=self.file_baseline,
        )

    def _add_charge_row(self, parent: tk.Misc, scan_row: ScanRow) -> None:
        row = tk.Frame(parent)
        row.pack(fill=tk.X, padx=2, pady=1)
        tk.Label(
            row,
            text="●",
            fg=COLOR_MAP[scan_row.color],
            font=("Segoe UI", 11),
        ).pack(side=tk.LEFT)
        tk.Label(
            row,
            text=format_charge_label(scan_row),
            fg=COLOR_MAP[scan_row.color],
            font=("Segoe UI", 9),
            anchor=tk.W,
        ).pack(side=tk.LEFT, fill=tk.X)
        self._bind_mousewheel(row)

    @staticmethod
    def _ui_fingerprint(
        results: list[ScanRow],
        groups: set[str],
        channels: set[str],
    ) -> tuple:
        """Stable signature of what the coverage UI would display."""
        rows = tuple(
            (
                r.item.group,
                r.item.label,
                r.hits,
                r.color,
                r.ml_count,
                r.total_links,
            )
            for r in results
        )
        return (tuple(sorted(groups)), tuple(sorted(channels)), rows)

    def _update_status_bar(self, groups: set[str], channels: set[str]) -> None:
        folder_txt = str(self.log_folder) if self.log_folder else "—"
        ch_txt = ", ".join(sorted(channels)) if channels else "keine"
        scan_txt = (
            self._last_scan_at.strftime("%H:%M:%S") if self._last_scan_at else "—"
        )
        self.status_bar.configure(
            text=(
                f"v{VERSION}  |  Monitoring aktiv  |  Letzter Scan: {scan_txt}  |  "
                f"Ordner: {folder_txt}  |  "
                f"Channels: {ch_txt}  |  Gruppen: {', '.join(sorted(groups)) or 'keine'}"
            )
        )

    def refresh_results(self) -> None:
        groups = self.selected_groups()
        channels = self.selected_channels()
        results = self._scan_with_baseline()
        self._last_scan_at = datetime.now()
        fingerprint = self._ui_fingerprint(results, groups, channels)

        # Avoid destroy/recreate every poll — that made the whole window look shaky.
        if fingerprint == self._last_ui_fingerprint:
            self._update_status_bar(groups, channels)
            return
        self._last_ui_fingerprint = fingerprint

        for content in self.group_content.values():
            for child in content.winfo_children():
                child.destroy()

        by_group: dict[str, list[ScanRow]] = {}
        for scan_row in results:
            by_group.setdefault(scan_row.item.group, []).append(scan_row)

        for group_name, content in self.group_content.items():
            if group_name not in groups:
                continue
            for scan_row in by_group.get(group_name, []):
                self._add_charge_row(content, scan_row)

        # Mindlink has no own box — shown as "(N ML)" behind charge links.
        self._update_status_bar(groups, channels)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=APP_NAME)
    parser.add_argument(
        "--log-folder",
        type=Path,
        default=None,
        help="Optional EVE log folder to open on start",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> None:
    # Must run before the first Tk window so the taskbar can use our icon/identity.
    set_process_app_user_model_id(APP_USER_MODEL_ID)
    args = parse_args(argv)
    app = KanwariFCHelperApp(initial_folder=args.log_folder)
    app.mainloop()


if __name__ == "__main__":
    main()
