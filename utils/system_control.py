import ctypes

def volume_up():
    ctypes.windll.user32.keybd_event(0xAF, 0, 0, 0)

def volume_down():
    ctypes.windll.user32.keybd_event(0xAE, 0, 0, 0)

brightness = 0

def brightness_up():
    global brightness
    brightness += 10

def brightness_down():
    global brightness
    brightness -= 10

def toggle_camera():
    print("Camera toggled")