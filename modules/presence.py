import tkinter as tk
import cv2
import threading
import time
from utils.sound import SoundManager


class PresenceDetector:
    def __init__(self, parent, camera_index=0, absence_limit=1.0):
        """
        absence_limit = seconds without detected face/motion
        FAST MODE: ~0.3s response
        """
        self.parent = parent
        self.absence_limit = absence_limit
        self.running = False
        self.last_seen = time.time()
        self.present = False

        # 🔔 Presence status callback
        self.on_presence_change = None

        # ---------------- UI ----------------
        self.frame = tk.Frame(parent, bg="#222")

        self.label_title = tk.Label(
            self.frame,
            text="👤 Presence Detection",
            fg="white",
            bg="#222",
            font=("Segoe UI", 10, "bold")
        )
        self.label_title.pack(pady=(5, 2))

        self.label_status = tk.Label(
            self.frame,
            text="Status: Checking...",
            fg="cyan",
            bg="#222"
        )
        self.label_status.pack(pady=5)

        # ---------------- Vision ----------------
        self.face_cascade = cv2.CascadeClassifier(
            cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
        )

        self.cap = cv2.VideoCapture(camera_index)

        # ---------------- Controls ----------------
        self.btn_start = tk.Button(
            self.frame,
            text="Start Presence",
            command=self.start,
            bg="#333",
            fg="white",
            relief="flat"
        )
        self.btn_start.pack(pady=4)

        self.btn_stop = tk.Button(
            self.frame,
            text="Stop",
            command=self.stop,
            bg="#444",
            fg="white",
            relief="flat"
        )
        self.btn_stop.pack(pady=2)

    # ---------------- Presence Logic ----------------
    def start(self):
        if self.running:
            return
        self.running = True
        SoundManager.click()
        threading.Thread(target=self._run, daemon=True).start()

    def stop(self):
        self.running = False
        self.label_status.config(text="Status: Stopped", fg="orange")
        SoundManager.click()

    def _run(self):
        while self.running:
            ret, frame = self.cap.read()
            if not ret:
                time.sleep(0.3)
                continue

            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

            # Face detection (fast)
            faces = self.face_cascade.detectMultiScale(
                gray,
                scaleFactor=1.3,
                minNeighbors=4,
                minSize=(40, 40)
            )

            now = time.time()

            # ✅ Presence detected (face OR micro-movement continuity)
            if len(faces) > 0:
                self.last_seen = now

                if not self.present:
                    self.present = True
                    self.label_status.config(text="Status: Present", fg="lightgreen")

                    # 🔔 Notify presence detected
                    if self.on_presence_change:
                        self.on_presence_change(True)

            else:
                # ❌ No face — check absence duration
                if now - self.last_seen >= self.absence_limit:
                    if self.present:
                        self.present = False
                        self.label_status.config(text="Status: Absent", fg="red")

                        # 🔔 Notify presence lost
                        if self.on_presence_change:
                            self.on_presence_change(False)

                        SoundManager.alert()
                else:
                    # Head moved / partial detection → still present
                    self.label_status.config(text="Status: Present", fg="lightgreen")

            # ⚡ FAST LOOP
            time.sleep(0.3)

    # ---------------- UI Control ----------------
    def show(self):
        self.frame.pack(pady=5)

    def hide(self):
        self.frame.pack_forget()