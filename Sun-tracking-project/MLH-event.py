"""A small desktop app for exploring the sun's position through the day."""

from __future__ import annotations

import math
import tkinter as tk
from datetime import date, datetime, time, timezone
from tkinter import ttk
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


BG = "#0b1118"
PANEL = "#131d28"
PANEL_LIGHT = "#192634"
TEXT = "#f3f5f7"
MUTED = "#91a0ad"
ACCENT = "#ffb454"
LINE = "#30404e"


def solar_position(moment: datetime, latitude: float, longitude: float) -> tuple[float, float]:
    """Return the sun's azimuth (clockwise from north) and elevation in degrees."""
    utc = moment.astimezone(timezone.utc)
    fractional_hour = utc.hour + utc.minute / 60 + utc.second / 3600
    gamma = 2 * math.pi / 365 * (utc.timetuple().tm_yday - 1 + (fractional_hour - 12) / 24)

    equation_of_time = 229.18 * (
        0.000075
        + 0.001868 * math.cos(gamma)
        - 0.032077 * math.sin(gamma)
        - 0.014615 * math.cos(2 * gamma)
        - 0.040849 * math.sin(2 * gamma)
    )
    declination = (
        0.006918
        - 0.399912 * math.cos(gamma)
        + 0.070257 * math.sin(gamma)
        - 0.006758 * math.cos(2 * gamma)
        + 0.000907 * math.sin(2 * gamma)
        - 0.002697 * math.cos(3 * gamma)
        + 0.00148 * math.sin(3 * gamma)
    )

    solar_minutes = (
        utc.hour * 60 + utc.minute + utc.second / 60 + equation_of_time + 4 * longitude
    ) % 1440
    hour_angle = math.radians(solar_minutes / 4 - 180)
    latitude_radians = math.radians(latitude)
    cosine_zenith = (
        math.sin(latitude_radians) * math.sin(declination)
        + math.cos(latitude_radians) * math.cos(declination) * math.cos(hour_angle)
    )
    elevation = 90 - math.degrees(math.acos(max(-1.0, min(1.0, cosine_zenith))))
    azimuth = (
        math.degrees(
            math.atan2(
                math.sin(hour_angle),
                math.cos(hour_angle) * math.sin(latitude_radians)
                - math.tan(declination) * math.cos(latitude_radians),
            )
        )
        + 180
    ) % 360
    return azimuth, elevation


def compass_direction(azimuth: float) -> str:
    directions = ("N", "NE", "E", "SE", "S", "SW", "W", "NW")
    return directions[round(azimuth / 45) % len(directions)]


def format_clock(minutes: int) -> str:
    return f"{minutes // 60:02d}:{minutes % 60:02d}"


class SunTrackerApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Sunpath — Sun Tracker")
        self.root.geometry("1120x760")
        self.root.minsize(850, 650)
        self.root.configure(bg=BG)

        self.zone = ZoneInfo("Europe/London")
        now = datetime.now(self.zone)
        self.selected_date = now.date()
        self.minute = now.hour * 60 + now.minute
        self.latitude = 51.5074
        self.longitude = -0.1278
        self.playing = False
        self.path_points: list[tuple[int, float]] = []

        self.date_var = tk.StringVar(value=self.selected_date.isoformat())
        self.latitude_var = tk.StringVar(value=f"{self.latitude:.4f}")
        self.longitude_var = tk.StringVar(value=f"{self.longitude:.4f}")
        self.timezone_var = tk.StringVar(value="Europe/London")
        self.time_var = tk.StringVar()
        self.elevation_var = tk.StringVar()
        self.azimuth_var = tk.StringVar()
        self.sun_state_var = tk.StringVar()
        self.sunrise_var = tk.StringVar(value="--:--")
        self.sunset_var = tk.StringVar(value="--:--")
        self.daylight_var = tk.StringVar(value="--")
        self.status_var = tk.StringVar(value="Example coordinates: London. Enter yours to explore your sky.")

        self._configure_styles()
        self._build_ui()
        self._refresh_view()

    def _configure_styles(self) -> None:
        style = ttk.Style()
        style.theme_use("clam")
        style.configure(
            "Sun.Horizontal.TScale",
            background=PANEL,
            troughcolor=LINE,
            sliderthickness=18,
        )

    def _build_ui(self) -> None:
        page = tk.Frame(self.root, bg=BG, padx=30, pady=24)
        page.pack(fill="both", expand=True)
        page.grid_columnconfigure(1, weight=1)
        page.grid_rowconfigure(1, weight=1)

        header = tk.Frame(page, bg=BG)
        header.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 20))
        tk.Label(
            header, text="SUNPATH", bg=BG, fg=ACCENT, font=("TkDefaultFont", 11, "bold")
        ).pack(anchor="w")
        tk.Label(
            header,
            text="Follow the sun across your sky",
            bg=BG,
            fg=TEXT,
            font=("TkDefaultFont", 23, "bold"),
        ).pack(anchor="w", pady=(4, 0))

        self._build_controls(page)
        self._build_chart(page)
        self._build_timeline(page)

    def _build_controls(self, parent: tk.Frame) -> None:
        card = tk.Frame(parent, bg=PANEL, padx=20, pady=20, width=300)
        card.grid(row=1, column=0, sticky="nsew", padx=(0, 16))
        card.grid_propagate(False)

        self._section_label(card, "LOCATION")
        self._field_label(card, "Latitude")
        tk.Entry(
            card,
            textvariable=self.latitude_var,
            bg=PANEL_LIGHT,
            fg=TEXT,
            insertbackground=TEXT,
            relief="flat",
            font=("TkDefaultFont", 11),
        ).pack(fill="x", ipady=8, pady=(4, 10))
        self._field_label(card, "Longitude")
        tk.Entry(
            card,
            textvariable=self.longitude_var,
            bg=PANEL_LIGHT,
            fg=TEXT,
            insertbackground=TEXT,
            relief="flat",
            font=("TkDefaultFont", 11),
        ).pack(fill="x", ipady=8, pady=(4, 10))
        self._field_label(card, "Timezone")
        tk.Entry(
            card,
            textvariable=self.timezone_var,
            bg=PANEL_LIGHT,
            fg=TEXT,
            insertbackground=TEXT,
            relief="flat",
            font=("TkDefaultFont", 11),
        ).pack(fill="x", ipady=8, pady=(4, 10))

        tk.Button(
            card,
            text="Update location & date",
            command=self._apply_inputs,
            bg=ACCENT,
            fg="#202020",
            activebackground="#ffc779",
            activeforeground="#202020",
            relief="flat",
            font=("TkDefaultFont", 10, "bold"),
            cursor="hand2",
        ).pack(fill="x", ipady=7, pady=(2, 20))

        self._section_label(card, "DATE")
        date_row = tk.Frame(card, bg=PANEL)
        date_row.pack(fill="x", pady=(5, 20))
        tk.Entry(
            date_row,
            textvariable=self.date_var,
            bg=PANEL_LIGHT,
            fg=TEXT,
            insertbackground=TEXT,
            relief="flat",
            font=("TkDefaultFont", 11),
        ).pack(side="left", fill="x", expand=True, ipady=8)
        tk.Label(
            date_row, text=" YYYY-MM-DD", bg=PANEL, fg=MUTED, font=("TkDefaultFont", 8)
        ).pack(side="left")

        self._section_label(card, "SUN POSITION")
        tk.Label(
            card,
            textvariable=self.elevation_var,
            bg=PANEL,
            fg=ACCENT,
            font=("TkDefaultFont", 34, "bold"),
        ).pack(anchor="w", pady=(4, 0))
        tk.Label(
            card,
            textvariable=self.sun_state_var,
            bg=PANEL,
            fg=TEXT,
            font=("TkDefaultFont", 11),
        ).pack(anchor="w")
        tk.Label(
            card,
            textvariable=self.azimuth_var,
            bg=PANEL,
            fg=MUTED,
            font=("TkDefaultFont", 10),
        ).pack(anchor="w", pady=(4, 18))

        self._section_label(card, "DAYLIGHT")
        stats = tk.Frame(card, bg=PANEL)
        stats.pack(fill="x", pady=(8, 0))
        self._stat(stats, "SUNRISE", self.sunrise_var, 0)
        self._stat(stats, "SUNSET", self.sunset_var, 1)
        self._stat(stats, "TOTAL", self.daylight_var, 2)

    def _build_chart(self, parent: tk.Frame) -> None:
        card = tk.Frame(parent, bg=PANEL, padx=18, pady=18)
        card.grid(row=1, column=1, sticky="nsew")
        card.grid_rowconfigure(1, weight=1)
        card.grid_columnconfigure(0, weight=1)
        tk.Label(
            card, text="TODAY'S SUN PATH", bg=PANEL, fg=TEXT, font=("TkDefaultFont", 11, "bold")
        ).grid(row=0, column=0, sticky="w", pady=(0, 12))
        self.chart = tk.Canvas(card, bg="#101a24", highlightthickness=0)
        self.chart.grid(row=1, column=0, sticky="nsew")
        self.chart.bind("<Configure>", lambda _event: self._draw_chart())

    def _build_timeline(self, parent: tk.Frame) -> None:
        card = tk.Frame(parent, bg=PANEL, padx=18, pady=14)
        card.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(16, 0))
        card.grid_columnconfigure(1, weight=1)

        tk.Button(
            card,
            text="▶  Play",
            command=self._toggle_playback,
            bg=PANEL_LIGHT,
            fg=TEXT,
            activebackground=LINE,
            activeforeground=TEXT,
            relief="flat",
            font=("TkDefaultFont", 10, "bold"),
            cursor="hand2",
            width=10,
        ).grid(row=0, column=0, rowspan=2, padx=(0, 18), ipady=6)
        self.play_button = card.grid_slaves(row=0, column=0)[0]
        tk.Label(
            card, textvariable=self.time_var, bg=PANEL, fg=ACCENT, font=("TkDefaultFont", 18, "bold")
        ).grid(row=0, column=1, sticky="w")
        self.time_scale = ttk.Scale(
            card,
            from_=0,
            to=1439,
            orient="horizontal",
            command=self._on_slider,
            style="Sun.Horizontal.TScale",
        )
        self.time_scale.grid(row=1, column=1, sticky="ew", pady=(8, 0))
        tk.Button(
            card,
            text="Now",
            command=self._jump_to_now,
            bg=PANEL_LIGHT,
            fg=TEXT,
            activebackground=LINE,
            activeforeground=TEXT,
            relief="flat",
            font=("TkDefaultFont", 10, "bold"),
            cursor="hand2",
            width=8,
        ).grid(row=0, column=2, rowspan=2, padx=(16, 0), ipady=6)
        tk.Label(
            parent,
            textvariable=self.status_var,
            bg=BG,
            fg=MUTED,
            font=("TkDefaultFont", 9),
            anchor="w",
        ).grid(row=3, column=0, columnspan=2, sticky="ew", pady=(10, 0))

    @staticmethod
    def _section_label(parent: tk.Frame, text: str) -> None:
        tk.Label(
            parent, text=text, bg=PANEL, fg=MUTED, font=("TkDefaultFont", 9, "bold")
        ).pack(anchor="w")

    @staticmethod
    def _field_label(parent: tk.Frame, text: str) -> None:
        tk.Label(parent, text=text, bg=PANEL, fg=TEXT, font=("TkDefaultFont", 9)).pack(
            anchor="w", pady=(9, 0)
        )

    @staticmethod
    def _stat(parent: tk.Frame, label: str, value: tk.StringVar, column: int) -> None:
        block = tk.Frame(parent, bg=PANEL)
        block.grid(row=0, column=column, sticky="w", padx=(0, 18))
        tk.Label(block, text=label, bg=PANEL, fg=MUTED, font=("TkDefaultFont", 8, "bold")).pack(
            anchor="w"
        )
        tk.Label(block, textvariable=value, bg=PANEL, fg=TEXT, font=("TkDefaultFont", 11, "bold")).pack(
            anchor="w", pady=(4, 0)
        )

    def _apply_inputs(self) -> None:
        try:
            selected_date = date.fromisoformat(self.date_var.get().strip())
            latitude = float(self.latitude_var.get())
            longitude = float(self.longitude_var.get())
            zone = ZoneInfo(self.timezone_var.get().strip())
            if not -90 <= latitude <= 90:
                raise ValueError("Latitude must be between -90 and 90.")
            if not -180 <= longitude <= 180:
                raise ValueError("Longitude must be between -180 and 180.")
        except (ValueError, ZoneInfoNotFoundError) as error:
            self.status_var.set(f"Check your inputs: {error}")
            return

        self.selected_date = selected_date
        self.latitude = latitude
        self.longitude = longitude
        self.zone = zone
        self.status_var.set("Local date and coordinates updated.")
        self._refresh_view()

    def _on_slider(self, value: str) -> None:
        self.minute = int(float(value))
        self._update_position()

    def _refresh_view(self) -> None:
        self.path_points = []
        samples: list[tuple[int, float]] = []
        for minute in range(0, 1441, 5):
            moment = datetime.combine(
                self.selected_date,
                time(minute // 60, minute % 60) if minute < 1440 else time(23, 59),
                tzinfo=self.zone,
            )
            _, elevation = solar_position(moment, self.latitude, self.longitude)
            samples.append((minute, elevation))

        self.path_points = samples
        above = [minute for minute, elevation in samples if elevation >= 0]
        if above:
            sunrise = min(above)
            sunset = max(above)
            self.sunrise_var.set(format_clock(sunrise))
            self.sunset_var.set(format_clock(sunset))
            self.daylight_var.set(format_clock(sunset - sunrise))
        elif max(elevation for _, elevation in samples) < 0:
            self.sunrise_var.set("--:--")
            self.sunset_var.set("--:--")
            self.daylight_var.set("0h 00m")
        else:
            self.sunrise_var.set("00:00")
            self.sunset_var.set("24:00")
            self.daylight_var.set("24h 00m")

        self.time_scale.set(self.minute)
        self._update_position()
        self._draw_chart()

    def _update_position(self) -> None:
        self.time_var.set(format_clock(self.minute))
        moment = datetime.combine(
            self.selected_date, time(self.minute // 60, self.minute % 60), tzinfo=self.zone
        )
        azimuth, elevation = solar_position(moment, self.latitude, self.longitude)
        self.elevation_var.set(f"{elevation:+.1f}°")
        self.sun_state_var.set("Above the horizon" if elevation >= 0 else "Below the horizon")
        self.azimuth_var.set(f"{compass_direction(azimuth)}  ·  {azimuth:03.0f}° azimuth")
        self._draw_chart()

    def _draw_chart(self) -> None:
        if not hasattr(self, "chart"):
            return
        canvas = self.chart
        canvas.delete("all")
        width = canvas.winfo_width()
        height = canvas.winfo_height()
        if width < 100 or height < 100 or not self.path_points:
            return

        left, right, top, bottom = 42, width - 18, 22, height - 34
        plot_width = right - left
        plot_height = bottom - top
        x_at = lambda minute: left + plot_width * minute / 1440
        y_at = lambda elevation: bottom - plot_height * max(0, min(90, elevation)) / 90

        for elevation in (0, 30, 60, 90):
            y = y_at(elevation)
            canvas.create_line(left, y, right, y, fill=LINE, dash=(2, 4))
            canvas.create_text(
                left - 8, y, text=f"{elevation}°", anchor="e", fill=MUTED, font=("TkDefaultFont", 8)
            )

        for hour in range(0, 25, 4):
            x = x_at(hour * 60)
            canvas.create_line(x, top, x, bottom, fill="#22313e", dash=(2, 5))
            canvas.create_text(
                x, bottom + 17, text=f"{hour:02d}:00", fill=MUTED, font=("TkDefaultFont", 8)
            )

        visible_segments: list[float] = []
        for minute, elevation in self.path_points:
            if elevation >= 0:
                visible_segments.extend((x_at(minute), y_at(elevation)))
        if len(visible_segments) >= 4:
            canvas.create_line(
                *visible_segments, fill=ACCENT, width=3, smooth=True, splinesteps=20
            )

        selected_x = x_at(self.minute)
        canvas.create_line(selected_x, top, selected_x, bottom, fill="#f3f5f7", dash=(3, 5))
        moment = datetime.combine(
            self.selected_date, time(self.minute // 60, self.minute % 60), tzinfo=self.zone
        )
        _, current_elevation = solar_position(moment, self.latitude, self.longitude)
        if current_elevation >= 0:
            sun_x, sun_y = selected_x, y_at(current_elevation)
            canvas.create_oval(
                sun_x - 8, sun_y - 8, sun_x + 8, sun_y + 8, fill=ACCENT, outline="#fff0d6", width=2
            )
        else:
            canvas.create_text(
                selected_x, bottom - 14, text="☾", fill=MUTED, font=("TkDefaultFont", 15)
            )

    def _toggle_playback(self) -> None:
        self.playing = not self.playing
        self.play_button.configure(text="❚❚  Pause" if self.playing else "▶  Play")
        if self.playing:
            self._advance_time()

    def _advance_time(self) -> None:
        if not self.playing:
            return
        self.minute = (self.minute + 10) % 1440
        self.time_scale.set(self.minute)
        self._update_position()
        self.root.after(120, self._advance_time)

    def _jump_to_now(self) -> None:
        now = datetime.now(self.zone)
        self.selected_date = now.date()
        self.date_var.set(self.selected_date.isoformat())
        self.minute = now.hour * 60 + now.minute
        self._refresh_view()


def main() -> None:
    root = tk.Tk()
    SunTrackerApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()