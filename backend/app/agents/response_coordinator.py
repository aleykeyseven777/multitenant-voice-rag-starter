"""Single-response-per-turn guard for xAI voice bridges."""


class ResponseCoordinator:
    def __init__(self) -> None:
        self.turn_id = 0
        self.response_issued = False
        self.awaiting_tool_follow_up = False

    def on_speech_started(self) -> None:
        self.turn_id += 1
        self.response_issued = False
        self.awaiting_tool_follow_up = False

    def can_create_response(self, reason: str) -> bool:
        if reason == "greeting":
            return True
        if reason == "tool_follow_up":
            return self.awaiting_tool_follow_up and not self.response_issued
        if reason == "filler":
            return not self.response_issued and not self.awaiting_tool_follow_up
        return not self.response_issued

    def mark_requested(self, reason: str) -> None:
        if reason != "greeting":
            self.awaiting_tool_follow_up = False
        self.response_issued = True

    def on_tool_output_sent(self) -> None:
        self.awaiting_tool_follow_up = True
        self.response_issued = False

    def on_response_done(self) -> None:
        self.response_issued = False
        self.awaiting_tool_follow_up = False