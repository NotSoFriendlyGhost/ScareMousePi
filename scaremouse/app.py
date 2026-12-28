"""The touchscreen interface."""

import time
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

from .arduino import Event
from .recording import Recording
from .sound import Sound

POLL_MS = 20
DRAW_SECONDS = 0.1
RECONNECT_SECONDS = 1
START_TIMEOUT_SECONDS = 8  # An Uno takes about two seconds to start, then sets its zero

BACKGROUND = "#f5f6f8"
PANEL = "#ffffff"
TEXT = "#1b1f27"
MUTED = "#5c6472"
ACCENT = "#c2412d"
FONT = "Helvetica"


class App(tk.Tk):
    def __init__(self, arduino, demo=False):
        super().__init__()
        self.arduino = arduino
        self.demo = demo
        self.sound = None
        self.recording = None
        self.saved = True
        self.state_name = "idle"  # idle, starting or collecting
        self.requested_at = 0.0
        self.last_draw = 0.0
        self.last_connect = 0.0

        self.title("ScareMouse")
        self.geometry("800x480")  # The official Raspberry Pi touchscreen
        self.minsize(720, 440)
        self.configure(background=BACKGROUND)
        self.protocol("WM_DELETE_WINDOW", self.close)
        self._style()
        self._build()
        self._refresh()
        self.after(POLL_MS, self._tick)

    # Layout

    def _style(self):
        style = ttk.Style(self)
        style.theme_use("clam")  # The same on every system, unlike the default themes
        style.configure("TFrame", background=BACKGROUND)
        style.configure("TLabel", background=BACKGROUND, foreground=TEXT, font=(FONT, 13))
        style.configure("Title.TLabel", font=(FONT, 22, "bold"))
        style.configure("Muted.TLabel", foreground=MUTED, font=(FONT, 12))
        style.configure(
            "TButton", font=(FONT, 15), padding=12, background=PANEL, foreground=TEXT,
            bordercolor="#c9ced8", focuscolor=MUTED,
        )
        style.map("TButton", background=[("active", "#e9ecf1")], foreground=[("disabled", "#a2a9b5")])
        style.configure("Main.TButton", background=ACCENT, foreground="#ffffff", bordercolor=ACCENT)
        style.map(
            "Main.TButton",
            background=[("disabled", "#e4e7ec"), ("active", "#a33423")],
            foreground=[("disabled", "#868e9c")],
            bordercolor=[("disabled", "#e4e7ec")],
        )

    def _build(self):
        self.columnconfigure(1, weight=1)
        self.rowconfigure(0, weight=1)

        side = ttk.Frame(self, padding=(20, 16))
        side.grid(row=0, column=0, sticky=tk.NS)
        side.rowconfigure(7, weight=1)

        ttk.Label(side, text="ScareMouse", style="Title.TLabel").grid(sticky=tk.W)
        ttk.Label(side, text="Acoustic startle reflex", style="Muted.TLabel").grid(
            sticky=tk.W, pady=(0, 16)
        )
        self.sound_button = ttk.Button(side, text="Choose sound", command=self.choose_sound)
        self.sound_button.grid(sticky=tk.EW)
        self.sound_label = ttk.Label(side, style="Muted.TLabel", wraplength=200)
        self.sound_label.grid(sticky=tk.W, pady=(4, 12))
        self.trial_button = ttk.Button(side, style="Main.TButton", command=self.toggle_trial)
        self.trial_button.grid(sticky=tk.EW)
        self.save_button = ttk.Button(side, text="Save spreadsheet", command=self.save)
        self.save_button.grid(sticky=tk.EW, pady=(10, 0))
        self.status_label = ttk.Label(side, wraplength=200)
        self.status_label.grid(sticky=tk.W, pady=(14, 0))
        self.arduino_label = ttk.Label(side, style="Muted.TLabel", wraplength=200)
        self.arduino_label.grid(row=8, sticky=tk.SW)

        figure = Figure(layout="constrained", facecolor=PANEL)
        self.axes = figure.add_subplot(111, facecolor=PANEL)
        self.axes.set_xlabel("Time (s)", color=MUTED)
        self.axes.set_ylabel("Load cell reading", color=MUTED)
        self.axes.tick_params(colors=MUTED)
        self.axes.grid(color="#e6e9ee")
        self.axes.spines[["top", "right"]].set_visible(False)
        self.axes.spines[["left", "bottom"]].set_color("#c9ced8")
        (self.line,) = self.axes.plot([], [], color=ACCENT, linewidth=1.5)
        self.axes.set_xlim(0, 10)
        self.axes.set_ylim(-10, 10)
        self.canvas = FigureCanvasTkAgg(figure, master=self)
        self.canvas.get_tk_widget().grid(row=0, column=1, sticky=tk.NSEW, padx=(0, 16), pady=16)

    # What the buttons do

    def choose_sound(self):
        path = filedialog.askopenfilename(
            title="Choose a sound", filetypes=[("Sound files", "*.wav *.flac"), ("All files", "*")]
        )
        if path:
            self.load_sound(path)

    def load_sound(self, path):
        try:
            self.sound = Sound(path)
        except (OSError, RuntimeError) as error:
            messagebox.showerror("Could not open the sound", str(error))
        self._refresh()

    def toggle_trial(self):
        if self.state_name != "idle":
            self._finish("Stopped")
        elif self.saved or messagebox.askokcancel(
            "Replace the last trial?", "The last trial has not been saved. Start a new one anyway?"
        ):
            self.state_name = "starting"
            self.requested_at = time.monotonic()
            self.arduino.start()
            self._refresh("Setting the load cell to zero...")

    def save(self):
        path = filedialog.asksaveasfilename(
            defaultextension=".xlsx",
            filetypes=[("Excel files", "*.xlsx")],
            initialfile=f"startle {self.recording.started:%Y-%m-%d %H-%M-%S}.xlsx",
        )
        if not path:
            return
        try:
            self.recording.save(path)
        except OSError as error:
            messagebox.showerror("Could not save", str(error))
            return
        self.saved = True
        self._refresh("Saved")

    def close(self):
        if not self.saved and not messagebox.askokcancel(
            "Quit without saving?", "The last trial has not been saved."
        ):
            return
        if self.sound:
            self.sound.stop()
        self.arduino.stop()
        self.arduino.close()
        self.destroy()

    # Running a trial

    def _tick(self):
        now = time.monotonic()
        if not self.arduino.connected and now - self.last_connect > RECONNECT_SECONDS:
            self.last_connect = now
            if self.arduino.connect():
                self._refresh()

        for message in self.arduino.poll():
            self._handle(message)

        if self.state_name != "idle" and not self.arduino.connected:
            self._finish("The Arduino was unplugged")
        elif self.state_name == "starting" and now - self.requested_at > START_TIMEOUT_SECONDS:
            self._finish("The Arduino did not answer")
        elif self.state_name == "collecting":
            if not self.sound.playing:
                self._finish("Done")
            elif now - self.last_draw > DRAW_SECONDS:
                self.last_draw = now
                self._draw()

        self.after(POLL_MS, self._tick)

    def _handle(self, message):
        if not isinstance(message, Event):
            if self.state_name == "collecting":
                self.recording.add(message)
        elif message.name == "START" and self.state_name == "starting":
            # The Arduino's clock is at zero now, so this is when the sound has to start.
            try:
                self.sound.play()
            except Exception as error:  # PortAudio has its own error type
                self._finish("The sound could not be played")
                messagebox.showerror("Could not play the sound", str(error))
                return
            self.recording = Recording(self.sound.path, simulated=self.demo)
            self.saved = False
            self.state_name = "collecting"
            self._refresh("Collecting...")
        elif message.name == "READY" and self.state_name == "starting":
            self.arduino.start()  # It was still starting up and missed the first request
        elif message.name == "READY" and self.state_name == "collecting":
            self._finish("The Arduino restarted")
        elif message.name == "STOP" and self.state_name == "collecting":
            self._finish("Stopped at the Arduino")
        elif message.name == "ERROR" and self.state_name != "idle":
            self._finish(message.detail)

    def _finish(self, status):
        """End the trial, or the attempt to start one, and keep what was recorded."""
        was_collecting = self.state_name == "collecting"
        self.state_name = "idle"
        self.arduino.stop()
        if was_collecting:
            self.sound.stop()
            count = len(self.recording.times)
            self.saved = count == 0
            status = f"{status}: {count} readings, {self.recording.rate:.0f} per second"
            self._draw()
        self._refresh(status)

    # Showing the state

    def _draw(self):
        times, values = self.recording.times, self.recording.values
        self.line.set_data(times, values)
        if times:
            self.axes.set_xlim(0, max(10, times[-1]))
            low, high = min(-10, *values), max(10, *values)
            margin = (high - low) * 0.05
            self.axes.set_ylim(low - margin, high + margin)
        self.canvas.draw_idle()

    def _refresh(self, status=None):
        idle = self.state_name == "idle"
        ready = self.sound is not None and self.arduino.connected
        has_data = self.recording is not None and bool(self.recording.times)

        self.trial_button.configure(text="Start" if idle else "Stop")
        self._enable(self.trial_button, ready or not idle)
        self._enable(self.sound_button, idle)
        self._enable(self.save_button, idle and has_data)
        self.sound_label.configure(
            text=f"{Path(self.sound.path).name}, {self.sound.seconds:.0f} s" if self.sound else "No sound chosen"
        )
        if self.demo:
            self.arduino_label.configure(text="Demo: these readings are made up")
        else:
            self.arduino_label.configure(
                text="Arduino connected" if self.arduino.connected else "Arduino not connected"
            )
        if status is not None:
            self.status_label.configure(text=status)

    @staticmethod
    def _enable(button, enabled):
        button.state(["!disabled" if enabled else "disabled"])
