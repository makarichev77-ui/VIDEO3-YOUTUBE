"""Picture clock shared by the scene, audio mix and final master."""

FPS = 30
DURATION = 60
FRAME_COUNT = FPS * DURATION
PART_LENGTH = 150
# Overlay cues are zero-based, unlike Blender frame numbers.
OPENING_FRAMES = 43
OPENING_FADE = 8
END_CARD_START = 1512
END_INVITE_START = 1650
