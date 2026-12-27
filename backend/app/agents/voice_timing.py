"""Shared voice pipeline timing — browser WebRTC demo (VoiceChat)."""

# Echo from speakers into the mic falsely triggers barge-in → cut/restart audio ("stutter").
ECHO_GUARD_MS = 1200
BARGE_IN_DEBOUNCE_MS = 450
THINKING_FILLER_DELAY_MS = 800

MONOLOGUE_CONTINUATION_MS = 4000
MONOLOGUE_MERGE_MS = 5000
MONOLOGUE_FINALIZE_MS = 4200
SHORT_FINALIZE_MS = 600

VAD_SILENCE_MS_DEFAULT = 1800
VAD_PREFIX_MS_DEFAULT = 400
# Slightly less sensitive: fewer false "user speaking" while agent audio plays
VAD_THRESHOLD_DEFAULT = 0.65

ECHO_GUARD_SEC = ECHO_GUARD_MS / 1000
BARGE_IN_DEBOUNCE_SEC = BARGE_IN_DEBOUNCE_MS / 1000
THINKING_FILLER_DELAY_SEC = THINKING_FILLER_DELAY_MS / 1000
MONOLOGUE_CONTINUATION_SEC = MONOLOGUE_CONTINUATION_MS / 1000
MONOLOGUE_FINALIZE_SEC = MONOLOGUE_FINALIZE_MS / 1000
SHORT_FINALIZE_SEC = SHORT_FINALIZE_MS / 1000


def voice_timing_payload() -> dict:
    return {
        "echoGuardMs": ECHO_GUARD_MS,
        "bargeInDebounceMs": BARGE_IN_DEBOUNCE_MS,
        "thinkingFillerDelayMs": THINKING_FILLER_DELAY_MS,
        "monologueContinuationMs": MONOLOGUE_CONTINUATION_MS,
        "monologueMergeMs": MONOLOGUE_MERGE_MS,
        "monologueFinalizeMs": MONOLOGUE_FINALIZE_MS,
        "shortFinalizeMs": SHORT_FINALIZE_MS,
    }