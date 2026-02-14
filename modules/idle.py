import tkinter as tk
import time
import threading


class IdleDetector:
    def __init__(self, parent, idle_limit=2):
        """
        FAST MODE:
        idle_limit = 2 seconds
        response time ≈ 0.3–1 sec
        """
        self.parent = parent
        self.idle_limit = idle_limit

        self.last_activity = time.time()
        self.running = False
        self.idle = False

        # 🔔 Idle status callback
        self.on_idle_change = None

        # ---------------- UI ----------------
        self.frame = tk.Frame(parent, bg="#222")

        self.label = tk.Label(
            self.frame,
            text="💤 Idle: ACTIVE",
            fg="lightgreen",
            bg="#222",
            font=("Segoe UI", 10, "bold")
        )
        self.label.pack(pady=5)

        # ---------------- Activity Bindings ----------------
        parent.bind_all("<Any-KeyPress>", self._activity)
        parent.bind_all("<Any-Button>", self._activity)
        parent.bind_all("<Motion>", self._activity)

    # ---------------- Activity Tracking ----------------
    def _activity(self, event=None):
        self.last_activity = time.time()

    # ---------------- Idle Detection Loop ----------------
    def _run(self):
        while self.running:
            idle_time = time.time() - self.last_activity

            if idle_time >= self.idle_limit:
                if not self.idle:
                    self.idle = True
                    self.label.config(text="💤 Idle: YES", fg="red")

                    # 🔔 Notify idle started
                    if self.on_idle_change:
                        self.on_idle_change(True)
            else:
                if self.idle:
                    self.idle = False
                    self.label.config(text="💤 Idle: ACTIVE", fg="lightgreen")

                    # 🔔 Notify idle ended
                    if self.on_idle_change:
                        self.on_idle_change(False)

            # ⚡ FAST LOOP
            time.sleep(0.3)

    # ---------------- UI Control ----------------
    def show(self):
        self.frame.pack(pady=5)

        if not self.running:
            self.running = True
            threading.Thread(target=self._run, daemon=True).start()

    def hide(self):
        self.running = False
        self.frame.pack_forget()