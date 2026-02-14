import tkinter as tk
import time
import threading
from utils.sound import SoundManager


class FocusTimer:
    def __init__(self, parent):
        self.parent = parent
        self.running = False
        self.remaining = 0

        # 🔔 Status callback
        self.on_status_change = None

        self.frame = tk.Frame(parent, bg="#222")

        self.label_title = tk.Label(
            self.frame, text="🎯 Focus Timer",
            fg="white", bg="#222", font=("Segoe UI", 10, "bold")
        )
        self.label_title.pack(pady=(5, 2))

        self.label_time = tk.Label(
            self.frame, text="00:00",
            fg="cyan", bg="#222", font=("Segoe UI", 16)
        )
        self.label_time.pack(pady=5)

        self.btn_start = tk.Button(
            self.frame, text="Start 25 min",
            command=self.start_focus,
            bg="#333", fg="white", relief="flat"
        )
        self.btn_start.pack(pady=5)

        self.btn_stop = tk.Button(
            self.frame, text="Stop",
            command=self.stop_focus,
            bg="#444", fg="white", relief="flat"
        )
        self.btn_stop.pack(pady=3)

    # ---------------- Timer Logic ----------------
    def start_focus(self, minutes=25):
        if self.running:
            return

        self.running = True
        self.remaining = minutes * 60

        # 🔔 Notify focus started
        if self.on_status_change:
            self.on_status_change(True)

        SoundManager.focus_start()
        threading.Thread(target=self._run_timer, daemon=True).start()

    def stop_focus(self):
        self.running = False

        # 🔔 Notify focus stopped
        if self.on_status_change:
            self.on_status_change(False)

        SoundManager.alert()

    def _run_timer(self):
        while self.running and self.remaining > 0:
            mins = self.remaining // 60
            secs = self.remaining % 60
            self.label_time.config(text=f"{mins:02d}:{secs:02d}")
            time.sleep(1)
            self.remaining -= 1

        if self.remaining <= 0 and self.running:
            self.running = False
            self.label_time.config(text="DONE")

            # 🔔 Notify focus ended naturally
            if self.on_status_change:
                self.on_status_change(False)

            SoundManager.alert()

    # ---------------- UI Control ----------------
    def show(self):
        self.frame.pack(pady=5)

    def hide(self):
        self.frame.pack_forget()