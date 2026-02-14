try:
    import winsound  # Windows only
except ImportError:
    winsound = None


def play_beep(frequency=1000, duration=500):
    """
    Play a simple beep sound (Windows).
    """
    if winsound:
        winsound.Beep(frequency, duration)
    else:
        print("🔔 Beep (sound not supported on this OS)")


class SoundManager:
    @staticmethod
    def click():
        play_beep(1200, 80)

    @staticmethod
    def focus_start():
        play_beep(1000, 150)

    @staticmethod
    def alert():
        play_beep(700, 300)