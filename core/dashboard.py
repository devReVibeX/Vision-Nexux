import tkinter as tk


class Dashboard:
    def __init__(self):
        # -------------------- Separate Window --------------------
        self.win = tk.Toplevel()
        self.win.title("Dashboard")
        self.win.geometry("220x180+50+50")
        self.win.attributes("-topmost", True)
        self.win.configure(bg="#111")

        # Allow resize & minimize
        self.win.resizable(True, True)

        # -------------------- Content Frame --------------------
        self.frame = tk.Frame(self.win, bg="#111")
        self.frame.pack(fill="both", expand=True, padx=8, pady=8)

        title = tk.Label(
            self.frame,
            text="📊 Dashboard",
            fg="white",
            bg="#111",
            font=("Segoe UI", 10, "bold")
        )
        title.pack(pady=(5, 10))

        # -------------------- Status Labels --------------------
        self.status_camera = self._status_label("📷 Camera", "OFF", "red")
        self.status_focus = self._status_label("🎯 Focus", "STOPPED", "orange")
        self.status_idle = self._status_label("💤 Idle", "ACTIVE", "lightgreen")
        self.status_presence = self._status_label("👤 Presence", "UNKNOWN", "cyan")

    def _status_label(self, text, value, color):
        frame = tk.Frame(self.frame, bg="#111")
        frame.pack(fill="x", pady=2)

        tk.Label(frame, text=text, fg="white", bg="#111").pack(side="left")
        lbl_value = tk.Label(frame, text=value, fg=color, bg="#111")
        lbl_value.pack(side="right")

        return lbl_value

    # -------------------- Update Methods --------------------
    def set_camera(self, on: bool):
        self.status_camera.config(
            text="ON" if on else "OFF",
            fg="lightgreen" if on else "red"
        )

    def set_focus(self, running: bool):
        self.status_focus.config(
            text="RUNNING" if running else "STOPPED",
            fg="cyan" if running else "orange"
        )

    def set_idle(self, idle: bool):
        self.status_idle.config(
            text="IDLE" if idle else "ACTIVE",
            fg="red" if idle else "lightgreen"
        )

    def set_presence(self, present: bool):
        self.status_presence.config(
            text="PRESENT" if present else "ABSENT",
            fg="lightgreen" if present else "red"
        )

    # -------------------- Window Control --------------------
    def show(self):
        self.win.deiconify()
        self.win.lift()

    def hide(self):
        self.win.withdraw()