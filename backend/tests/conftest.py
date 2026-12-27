import sys
from pathlib import Path

_TESTS = Path(__file__).resolve().parent
if str(_TESTS) not in sys.path:
    sys.path.insert(0, str(_TESTS))


def pytest_configure(config) -> None:
    config.addinivalue_line("markers", "live_llm: optional net Gemini (CI skips)")
