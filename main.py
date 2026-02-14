import cv2
import time
import numpy as np
import winsound
from datetime import datetime
import mediapipe as mp
import platform

# ================= PLATFORM DETECTION =================
IS_WINDOWS = platform.system() == 'Windows'

# ================= SOUND =================
def beep():
    if IS_WINDOWS:
        try:
            winsound.Beep(900, 120)
        except:
            print('\a')  # Fallback beep
    else:
        print('\a')  # Mac/Linux beep

def alert():
    if IS_WINDOWS:
        try:
            winsound.Beep(700, 300)
        except:
            print('\a\a')
    else:
        print('\a\a')

def warning_sound():
    """Warning sound for drowsy state"""
    if IS_WINDOWS:
        try:
            winsound.Beep(800, 200)  # Medium pitch, medium duration
        except:
            print('\a')
    else:
        print('\a')

# ================= CAMERA OPTIMIZATION =================
print("🔄 Initializing camera...")
cap = cv2.VideoCapture(0)

# Fast camera initialization
if not cap.isOpened():
    print("❌ Error: Camera not accessible")
    exit()

# Optimized settings for fast loading
cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
cap.set(cv2.CAP_PROP_FPS, 30)
cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)  # Reduce buffer for faster loading

print("✅ Camera initialized successfully!")

# ================= MEDIAPIPE HANDS =================
mp_hands = mp.solutions.hands
hands = mp_hands.Hands(
    static_image_mode=False,
    max_num_hands=2,
    min_detection_confidence=0.6,
    min_tracking_confidence=0.6,
    model_complexity=0  # Faster model
)

# ================= CASCADES =================
face_cascade = cv2.CascadeClassifier(
    cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
)
eye_cascade = cv2.CascadeClassifier(
    cv2.data.haarcascades + "haarcascade_eye.xml"
)

# ================= STATE =================
last_face_time = time.time()
eye_closed_start = None
last_alert_time = 0
last_gesture_time = 0
last_gesture_detected = "AWAITING INPUT..."
frame_count = 0
terminal_log = []
scan_line_y = 0
fps_history = []

# Sleep detection state
sleep_warning_count = 0
is_sleeping = False
sleep_start_time = None
last_focus_loss_alert = 0

# Head pose detection
head_down_start = None
head_down_detected = False

# ================= WINDOW =================
cv2.namedWindow("VISION NEXUS", cv2.WINDOW_NORMAL)

print("╔═══════════════════════════════════════════════════════════════╗")
print("║         █ █ █ █▀ █ █▀█ █▄ █   █▄ █ █▀▀ ▀▄▀ █ █ █▀            ║")
print("║         ▀▄▀ █ ▄█ █ █▄█ █ ▀█   █ ▀█ ██▄ █ █ █▄█ ▄█            ║")
print("╠═══════════════════════════════════════════════════════════════╣")
print("║  COMPUTER VISION SYSTEM: ONLINE                               ║")
print("║  HAND TRACKING: ACTIVE                                        ║")
print("║  SLEEP DETECTION: ARMED                                       ║")
print("║  PLATFORM: %-51s║" % platform.system())
print("╠═══════════════════════════════════════════════════════════════╣")
print("║  GESTURES: FIST • INDEX • PEACE • THREE • FOUR • OPEN         ║")
print("║  CONTROLS: [Q] EXIT  [F] FULLSCREEN  [R] RESET                ║")
print("╚═══════════════════════════════════════════════════════════════╝")

def log_terminal(message, level="INFO"):
    """Terminal logging"""
    timestamp = datetime.now().strftime("%H:%M:%S")
    symbols = {
        "INFO": "▶", 
        "SUCCESS": "✓", 
        "WARNING": "⚠", 
        "ERROR": "✖", 
        "GESTURE": "◆",
        "HAND": "✋",
        "SLEEP": "😴"
    }
    
    log_msg = f"[{timestamp}] {symbols.get(level, '▶')} {message}"
    print(log_msg)
    
    global terminal_log
    terminal_log.append((log_msg, level))
    if len(terminal_log) > 7:
        terminal_log.pop(0)

# ================= FINGER COUNTING =================
def count_fingers(hand_landmarks):
    """Improved accurate finger counting"""
    fingers = []
    
    # Landmark indices
    tip_ids = [4, 8, 12, 16, 20]  # Thumb, Index, Middle, Ring, Pinky
    
    # Get hand landmarks
    thumb_tip = hand_landmarks.landmark[4]
    index_mcp = hand_landmarks.landmark[5]
    
    # Determine if left or right hand
    is_right_hand = thumb_tip.x < index_mcp.x
    
    # 1. THUMB - Horizontal check
    thumb_ip = hand_landmarks.landmark[3]
    thumb_mcp = hand_landmarks.landmark[2]
    
    if is_right_hand:
        # Right hand - thumb up if tip is LEFT of IP joint
        if thumb_tip.x < thumb_ip.x - 0.02:
            fingers.append(1)
        else:
            fingers.append(0)
    else:
        # Left hand - thumb up if tip is RIGHT of IP joint
        if thumb_tip.x > thumb_ip.x + 0.02:
            fingers.append(1)
        else:
            fingers.append(0)
    
    # 2. INDEX, MIDDLE, RING, PINKY - Vertical check
    for tip_id in tip_ids[1:]:
        tip_y = hand_landmarks.landmark[tip_id].y
        pip_y = hand_landmarks.landmark[tip_id - 2].y
        mcp_y = hand_landmarks.landmark[tip_id - 3].y
        
        # Finger is UP if tip is ABOVE pip joint
        if tip_y < pip_y - 0.04:
            fingers.append(1)
        else:
            fingers.append(0)
    
    total = sum(fingers)
    
    # Debug: Make sure we're counting correctly
    # 0 = fist, 1 = index only, 2 = peace, etc.
    return total

def detect_gesture_from_fingers(finger_count):
    """Gesture mapping"""
    gestures = {
        0: ("FIST", "🔇 MUTE", (120, 120, 255)),
        1: ("INDEX", "⏯ PLAY/PAUSE", (0, 255, 255)),
        2: ("PEACE", "🔉 VOL DOWN", (255, 255, 0)),
        3: ("THREE", "🔊 VOL UP", (0, 255, 0)),
        4: ("FOUR", "🔆 BRIGHT UP", (255, 180, 0)),
        5: ("OPEN", "🔅 BRIGHT DOWN", (255, 100, 255))
    }
    return gestures.get(finger_count, ("UNKNOWN", "NONE", (255, 255, 255)))

# ================= CRYSTAL CLEAR TEXT =================
def draw_text(img, text, x, y, color, size=0.7, thickness=2, shadow=True):
    """Crystal clear text rendering"""
    font = cv2.FONT_HERSHEY_SIMPLEX
    
    if shadow:
        # Black shadow for contrast
        cv2.putText(img, text, (x+2, y+2), font, size, (0, 0, 0), thickness+2, cv2.LINE_AA)
    
    # Main text - crisp and clear
    cv2.putText(img, text, (x, y), font, size, color, thickness, cv2.LINE_AA)

# ================= UI ELEMENTS =================
def draw_scan_line(img, w, h):
    """Single scan line"""
    global scan_line_y
    scan_line_y = (scan_line_y + 5) % h
    cv2.line(img, (0, scan_line_y), (w, scan_line_y), (0, 255, 255), 2)

def draw_corners(img, x, y, w, h, color, size=30, thickness=3):
    """Sharp corner brackets"""
    # Top-left
    cv2.line(img, (x, y), (x+size, y), color, thickness)
    cv2.line(img, (x, y), (x, y+size), color, thickness)
    # Top-right
    cv2.line(img, (x+w, y), (x+w-size, y), color, thickness)
    cv2.line(img, (x+w, y), (x+w, y+size), color, thickness)
    # Bottom-left
    cv2.line(img, (x, y+h), (x+size, y+h), color, thickness)
    cv2.line(img, (x, y+h), (x, y+h-size), color, thickness)
    # Bottom-right
    cv2.line(img, (x+w, y+h), (x+w-size, y+h), color, thickness)
    cv2.line(img, (x+w, y+h), (x+w, y+h-size), color, thickness)

def create_header(img, w, h, fps):
    """Crisp header"""
    # Dark background
    cv2.rectangle(img, (0, 0), (w, 70), (0, 0, 0), -1)
    
    # Yellow border
    cv2.line(img, (0, 70), (w, 70), (0, 255, 255), 3)
    
    # Title
    draw_text(img, "V I S I O N   N E X U S", 25, 48, (0, 255, 255), 1.4, 3)
    
    # Status
    cv2.circle(img, (w-250, 28), 10, (0, 255, 0), -1)
    draw_text(img, "ONLINE", w-230, 35, (0, 255, 0), 0.7, 2)
    
    # FPS
    draw_text(img, f"FPS: {fps}", w-220, 58, (0, 255, 255), 0.65, 2)
    
    # Time
    timestamp = datetime.now().strftime("%H:%M:%S")
    draw_text(img, timestamp, w-120, 58, (255, 255, 0), 0.65, 2)

def draw_gesture_panel(img, w, h):
    """Crystal clear gesture guide"""
    px, py = w - 450, 85
    pw, ph = 430, 380
    
    # Background
    overlay = img.copy()
    cv2.rectangle(overlay, (px, py), (px+pw, py+ph), (10, 60, 100), -1)
    cv2.addWeighted(overlay, 0.7, img, 0.3, 0, img)
    
    # Border
    cv2.rectangle(img, (px, py), (px+pw, py+ph), (0, 255, 255), 5)
    draw_corners(img, px, py, pw, ph, (0, 255, 255), 35, 3)
    
    # Header
    draw_text(img, "GESTURE PROTOCOLS", px+20, py+38, (0, 255, 255), 0.9, 2)
    cv2.line(img, (px+15, py+48), (px+pw-15, py+48), (0, 255, 255), 2)
    
    # Gestures
    gestures = [
        ("FIST (0)", "MUTE", (120, 120, 255)),
        ("INDEX (1)", "PLAY/PAUSE", (0, 255, 255)),
        ("PEACE (2)", "VOL DOWN", (255, 255, 0)),
        ("THREE (3)", "VOL UP", (0, 255, 0)),
        ("FOUR (4)", "BRIGHT UP", (255, 180, 0)),
        ("OPEN (5)", "BRIGHT DOWN", (255, 100, 255))
    ]
    
    y = py + 80
    for gesture, action, color in gestures:
        draw_text(img, gesture, px+20, y, (255, 255, 255), 0.6, 2)
        cv2.arrowedLine(img, (px+200, y-8), (px+240, y-8), color, 2, tipLength=0.4)
        draw_text(img, action, px+250, y, color, 0.65, 2)
        y += 50

def draw_terminal(img, w, h):
    """Clear terminal panel"""
    tx, ty = 25, h - 205
    tw, th = w - 490, 185
    
    # Background
    overlay = img.copy()
    cv2.rectangle(overlay, (tx, ty), (tx+tw, ty+th), (0, 20, 0), -1)
    cv2.addWeighted(overlay, 0.8, img, 0.2, 0, img)
    
    # Border
    cv2.rectangle(img, (tx, ty), (tx+tw, ty+th), (0, 255, 150), 5)
    draw_corners(img, tx, ty, tw, th, (0, 255, 150), 30, 3)
    
    # Header
    cv2.rectangle(img, (tx, ty), (tx+tw, ty+38), (0, 30, 0), -1)
    draw_text(img, "SYSTEM LOG", tx+15, ty+26, (0, 255, 200), 0.75, 2)
    
    # Logs
    y = ty + 68
    for log_msg, level in terminal_log:
        colors = {
            "ERROR": (120, 120, 255),
            "WARNING": (0, 255, 255),
            "SUCCESS": (0, 255, 150),
            "GESTURE": (255, 150, 255),
            "HAND": (255, 200, 0),
            "SLEEP": (255, 100, 100),
            "INFO": (0, 255, 200)
        }
        color = colors.get(level, (0, 255, 200))
        draw_text(img, log_msg, tx+15, y, color, 0.48, 1, False)
        y += 24

def draw_status_card(img, x, y, label, value, color):
    """Sharp status cards"""
    cw, ch = 300, 70
    
    # Background
    overlay = img.copy()
    cv2.rectangle(overlay, (x, y), (x+cw, y+ch), (10, 10, 25), -1)
    cv2.addWeighted(overlay, 0.7, img, 0.3, 0, img)
    
    # Border
    cv2.rectangle(img, (x, y), (x+cw, y+ch), color, 4)
    
    # Text
    draw_text(img, label, x+12, y+28, (240, 240, 240), 0.55, 2)
    draw_text(img, value, x+12, y+53, color, 0.75, 2)

def draw_hand_skeleton(img, hand_landmarks, w, h, hand_idx=0):
    """Clean hand skeleton"""
    connections = [
        (0, 1), (1, 2), (2, 3), (3, 4),
        (0, 5), (5, 6), (6, 7), (7, 8),
        (0, 9), (9, 10), (10, 11), (11, 12),
        (0, 13), (13, 14), (14, 15), (15, 16),
        (0, 17), (17, 18), (18, 19), (19, 20),
        (5, 9), (9, 13), (13, 17)
    ]
    
    colors = [(0, 255, 255), (255, 100, 255)]
    line_color = colors[hand_idx % 2]
    dot_color = (0, 0, 255) if hand_idx == 0 else (255, 0, 255)
    
    # Lines
    for start_idx, end_idx in connections:
        start = hand_landmarks.landmark[start_idx]
        end = hand_landmarks.landmark[end_idx]
        sx, sy = int(start.x * w), int(start.y * h)
        ex, ey = int(end.x * w), int(end.y * h)
        cv2.line(img, (sx, sy), (ex, ey), line_color, 5)
    
    # Dots
    for idx, landmark in enumerate(hand_landmarks.landmark):
        x, y = int(landmark.x * w), int(landmark.y * h)
        radius = 14 if idx in [4, 8, 12, 16, 20] else 9
        cv2.circle(img, (x, y), radius, dot_color, -1)
        cv2.circle(img, (x, y), radius+2, (255, 255, 255), 2)
    
    # Wrist
    wrist = hand_landmarks.landmark[0]
    wx, wy = int(wrist.x * w), int(wrist.y * h)
    cv2.circle(img, (wx, wy), 18, dot_color, -1)
    cv2.circle(img, (wx, wy), 21, (255, 255, 255), 2)

# ================= SLEEP DETECTION =================
def detect_sleep(eyes_closed_duration, head_down=False):
    """Advanced sleep detection with head pose"""
    global sleep_warning_count, is_sleeping, sleep_start_time
    
    # Head down for 2+ seconds = sleeping
    if head_down:
        if eyes_closed_duration > 2.0:
            if not is_sleeping:
                is_sleeping = True
                sleep_start_time = time.time()
                return "SLEEPING"
            return "SLEEPING"
        elif eyes_closed_duration > 1.0:
            return "DROWSY"
    
    # Eyes closed for 2+ seconds = sleeping
    if eyes_closed_duration > 2.0:
        if not is_sleeping:
            sleep_warning_count += 1
            if sleep_warning_count >= 2:
                is_sleeping = True
                sleep_start_time = time.time()
                return "SLEEPING"
        else:
            return "SLEEPING"
    elif eyes_closed_duration > 1.0:
        return "DROWSY"
    else:
        sleep_warning_count = 0
        is_sleeping = False
        sleep_start_time = None
    
    return "ALERT"

def detect_head_down(face_rect, frame_height):
    """Detect if head is bowed down"""
    x, y, w, h = face_rect
    face_center_y = y + h // 2
    
    # If face is in lower 60% of frame, head is likely down
    if face_center_y > frame_height * 0.4:
        return True
    
    # Check face aspect ratio - wider than tall suggests tilted head
    if w > h * 1.3:
        return True
    
    return False

# ================= MAIN LOOP =================
log_terminal("System initialized", "SUCCESS")
log_terminal("Hand tracking ready", "SUCCESS")

fps_start_time = time.time()
fps = 0
fullscreen = False

while True:
    ret, frame = cap.read()
    if not ret:
        continue

    frame = cv2.flip(frame, 1)
    
    # Light sharpening for crystal clarity
    kernel = np.array([[0,-0.3,0], [-0.3,2.2,-0.3], [0,-0.3,0]])
    frame = cv2.filter2D(frame, -1, kernel)
    
    h, w = frame.shape[:2]
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    now = time.time()
    frame_count += 1
    
    # FPS
    fps_history.append(1 / (now - fps_start_time))
    fps_start_time = now
    if len(fps_history) > 20:
        fps_history.pop(0)
    fps = int(np.mean(fps_history))
    
    draw_scan_line(frame, w, h)
    create_header(frame, w, h, fps)
    
    # ============ FACE & SLEEP DETECTION ============
    faces = face_cascade.detectMultiScale(gray, 1.1, 5, minSize=(100, 100))
    face_visible = len(faces) > 0
    
    sleep_status = "ALERT"
    head_is_down = False
    
    if face_visible:
        (x, y, fw, fh) = faces[0]
        last_face_time = now
        
        # Detect head down position
        head_is_down = detect_head_down((x, y, fw, fh), h)
        
        if head_is_down:
            if head_down_start is None:
                head_down_start = now
                log_terminal("Head down detected", "WARNING")
            
            head_down_duration = now - head_down_start
            if head_down_duration > 2.0:
                if now - last_alert_time > 2:
                    alert()
                    last_alert_time = now
                    log_terminal("⚠ HEAD DOWN - SLEEPING!", "SLEEP")
                    sleep_status = "SLEEPING"
            elif head_down_duration > 1.0:
                if now - last_alert_time > 3:
                    warning_sound()
                    last_alert_time = now
                    log_terminal("⚠ Head down warning!", "WARNING")
        else:
            head_down_start = None
        
        # Face box with color based on head position
        box_color = (255, 120, 0) if head_is_down else (0, 255, 0)
        draw_corners(frame, x-5, y-5, fw+10, fh+10, box_color, 30, 3)
        cv2.rectangle(frame, (x-5, y-5), (x+fw+5, y+fh+5), box_color, 2)
        
        if head_is_down:
            draw_text(frame, "HEAD DOWN!", x, y-10, (255, 120, 0), 0.6, 2)
        else:
            draw_text(frame, "FACE LOCKED", x, y-10, (0, 255, 0), 0.6, 2)
        
        # Eye detection
        roi_gray = gray[y:y+fh, x:x+fw]
        eyes = eye_cascade.detectMultiScale(roi_gray, 1.05, 7, minSize=(25, 25))
        
        if len(eyes) == 0:
            if eye_closed_start is None:
                eye_closed_start = now
                log_terminal("Eyes closed detected", "WARNING")
            
            eyes_closed_duration = now - eye_closed_start
            sleep_status = detect_sleep(eyes_closed_duration, head_is_down)
            
            if sleep_status == "SLEEPING":
                if now - last_alert_time > 2:
                    alert()
                    last_alert_time = now
                    log_terminal("⚠ SLEEP DETECTED - WAKE UP!", "SLEEP")
            elif sleep_status == "DROWSY":
                if now - last_alert_time > 3:
                    warning_sound()
                    last_alert_time = now
                    log_terminal("⚠ Drowsiness detected - Warning!", "WARNING")
        else:
            eye_closed_start = None
            sleep_warning_count = 0
            is_sleeping = False
            
            # Eye tracking
            for i, (ex, ey, ew, eh) in enumerate(eyes[:2]):
                cx, cy = x + ex + ew//2, y + ey + eh//2
                
                # Circles
                cv2.circle(frame, (cx, cy), ew//2 + 4, (0, 255, 255), 3)
                
                # Pulsing center
                pulse = int(abs(np.sin(now * 4) * 5) + 12)
                cv2.circle(frame, (cx, cy), pulse, (0, 255, 255), -1)
                
                # Crosshair
                clen = ew//2 + 18
                cv2.line(frame, (cx-clen, cy), (cx-ew//2-3, cy), (0, 255, 255), 3)
                cv2.line(frame, (cx+ew//2+3, cy), (cx+clen, cy), (0, 255, 255), 3)
                cv2.line(frame, (cx, cy-clen), (cx, cy-ew//2-3), (0, 255, 255), 3)
                cv2.line(frame, (cx, cy+ew//2+3), (cx, cy+clen), (0, 255, 255), 3)
                
                draw_text(frame, f"EYE_{i+1}", cx-35, cy-ew//2-12, (0, 255, 255), 0.55, 2)
    else:
        eye_closed_start = None
        head_down_start = None
        
        # Focus loss alert - face not visible for 3 seconds
        if now - last_face_time > 3:
            if now - last_focus_loss_alert > 5:
                warning_sound()
                last_focus_loss_alert = now
                log_terminal("⚠ FOCUS LOST - No face detected!", "WARNING")
            sleep_status = "FOCUS LOST"
    
    # ============ HAND DETECTION ZONE ============
    zx1, zx2 = 50, w - 480
    zy1, zy2 = 90, h - 225
    
    # Zone overlay
    overlay = frame.copy()
    cv2.rectangle(overlay, (zx1, zy1), (zx2, zy2), (20, 50, 70), -1)
    cv2.addWeighted(overlay, 0.15, frame, 0.85, 0, frame)
    
    # Zone border
    cv2.rectangle(frame, (zx1, zy1), (zx2, zy2), (0, 200, 255), 4)
    draw_corners(frame, zx1, zy1, zx2-zx1, zy2-zy1, (0, 255, 255), 40, 3)
    
    # Hand detection
    rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    results = hands.process(rgb_frame)
    
    hands_detected = 0
    if results.multi_hand_landmarks:
        hands_detected = len(results.multi_hand_landmarks)
        
        for hand_idx, hand_landmarks in enumerate(results.multi_hand_landmarks):
            # Always draw skeleton
            draw_hand_skeleton(frame, hand_landmarks, w, h, hand_idx)
            
            # Finger counting
            finger_count = count_fingers(hand_landmarks)
            gesture_name, gesture_action, gesture_color = detect_gesture_from_fingers(finger_count)
            
            # Palm position
            palm = hand_landmarks.landmark[0]
            px, py = int(palm.x * w), int(palm.y * h)
            
            # Info display
            info_y = py - 70 if py > h//2 else py + 70
            
            draw_text(frame, f"FINGERS: {finger_count}", px-80, info_y, (255, 255, 0), 1.0, 3)
            draw_text(frame, gesture_action, px-100, info_y + 35, gesture_color, 0.9, 2)
            
            # Log gestures
            if now - last_gesture_time > 0.8:
                last_gesture_detected = f"{gesture_name} ({finger_count}F) - {gesture_action}"
                log_terminal(f"Hand {hand_idx+1}: {finger_count}F → {gesture_action}", "HAND")
                beep()
                last_gesture_time = now
    
    # ============ STATUS CARDS ============
    cx, cy = 25, 90
    
    draw_status_card(frame, cx, cy, "FACIAL SCAN",
                    "✓ LOCKED" if face_visible else "⌛ SEARCHING",
                    (0, 255, 120) if face_visible else (120, 120, 255))
    
    # Sleep status card with focus lost
    sleep_colors = {
        "ALERT": (0, 255, 120),
        "DROWSY": (0, 255, 255),
        "SLEEPING": (120, 120, 255),
        "FOCUS LOST": (255, 120, 0)
    }
    sleep_display = {
        "ALERT": "✓ ALERT",
        "DROWSY": "⚠ DROWSY",
        "SLEEPING": "😴 SLEEPING",
        "FOCUS LOST": "⚠ FOCUS LOST"
    }
    draw_status_card(frame, cx, cy+82, "SLEEP STATUS",
                    sleep_display.get(sleep_status, "✓ ALERT"),
                    sleep_colors.get(sleep_status, (0, 255, 120)))
    
    focus_active = face_visible and sleep_status == "ALERT"
    draw_status_card(frame, cx, cy+164, "FOCUS MODE",
                    "✓ ENGAGED" if focus_active else "⌛ STANDBY",
                    (0, 255, 255) if focus_active else (255, 200, 0))
    
    draw_status_card(frame, cx, cy+246, "HANDS",
                    f"✋ {hands_detected} ACTIVE" if hands_detected > 0 else "⌛ AWAITING",
                    (255, 120, 255) if hands_detected > 0 else (150, 150, 150))
    
    # ============ PANELS ============
    draw_gesture_panel(frame, w, h)
    draw_terminal(frame, w, h)
    
    # ============ CONTROLS ============
    draw_text(frame, "[Q] EXIT  [F] FULLSCREEN  [R] RESET", 25, h-12, (255, 255, 0), 0.65, 2)
    
    # ============ DISPLAY ============
    cv2.imshow("VISION NEXUS", frame)
    
    key = cv2.waitKey(1) & 0xFF
    if key == ord('q'):
        log_terminal("System shutdown", "INFO")
        print("\n╔═══════════════════════════════════════════════════════════════╗")
        print("║              VISION NEXUS TERMINATED                          ║")
        print("╚═══════════════════════════════════════════════════════════════╝")
        break
    elif key == ord('f'):
        fullscreen = not fullscreen
        if fullscreen:
            cv2.setWindowProperty("VISION NEXUS", cv2.WND_PROP_FULLSCREEN, cv2.WINDOW_FULLSCREEN)
            log_terminal("Fullscreen activated", "SUCCESS")
        else:
            cv2.setWindowProperty("VISION NEXUS", cv2.WND_PROP_FULLSCREEN, cv2.WINDOW_NORMAL)
            log_terminal("Windowed mode", "SUCCESS")
    elif key == ord('r'):
        terminal_log.clear()
        sleep_warning_count = 0
        is_sleeping = False
        head_down_start = None
        eye_closed_start = None
        log_terminal("System reset complete", "SUCCESS")

cap.release()
hands.close()
cv2.destroyAllWindows()