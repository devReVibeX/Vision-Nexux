import tkinter as tk
import cv2
from PIL import Image, ImageTk
import time


class CameraOverlay:
    def __init__(self):
        # ---------------- Window ----------------
        self.win = tk.Toplevel()
        self.win.title("Camera")
        self.win.geometry("240x180+900+60")
        self.win.attributes("-topmost", True)
        self.win.attributes("-alpha", 0.85)
        self.win.configure(bg="black")

        # Borderless overlay
        self.win.overrideredirect(True)

        # Drag support
        self.win.bind("<Button-1>", self.start_move)
        self.win.bind("<B1-Motion>", self.do_move)

        self.label = tk.Label(self.win, bg="black")
        self.label.pack(fill="both", expand=True)

        # ---------------- Camera ----------------
        self.cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

        # ---------------- Motion Detection ----------------
        self.prev_gray = None
        self.last_action = 0

        self.running = True
        self.update()

    # ---------------- Drag Logic ----------------
    def start_move(self, event):
        self.x = event.x
        self.y = event.y

    def do_move(self, event):
        x = self.win.winfo_pointerx() - self.x
        y = self.win.winfo_pointery() - self.y
        self.win.geometry(f"+{x}+{y}")

    # ---------------- Main Camera Loop ----------------
    def update(self):
        if not self.running:
            return

        ret, frame = self.cap.read()
        if not ret:
            self.win.after(30, self.update)
            return

        frame = cv2.flip(frame, 1)
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

        if self.prev_gray is not None:
            diff = cv2.absdiff(self.prev_gray, gray)
            _, thresh = cv2.threshold(diff, 25, 255, cv2.THRESH_BINARY)
            motion = cv2.countNonZero(thresh)

            # 🔥 Strong motion detection (gesture placeholder)
            if motion > 4000 and time.time() - self.last_action > 0.5:
                print("✋ Motion detected")
                self.last_action = time.time()

        self.prev_gray = gray

        frame = cv2.resize(frame, (240, 180))
        img = ImageTk.PhotoImage(
            Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
        )
        self.label.img = img
        self.label.config(image=img)

        self.win.after(30, self.update)

    # ---------------- Window Control ----------------
    def hide(self):
        self.win.withdraw()

    def show(self):
        self.win.deiconify()
        self.win.lift()

    def close(self):
        self.running = False
        if self.cap:
            self.cap.release()
        self.win.destroy()