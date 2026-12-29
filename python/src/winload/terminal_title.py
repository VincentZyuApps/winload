# 🏷️ Updates the terminal window/tab title with sanitized, platform-specific output.
"""Cross-platform terminal title support for winload."""

import os
import sys
from typing import Optional

from .config import RunConfig, TerminalTitleMode, Unit
from .diagnostics import get_version
from .stats import format_speed_unit

MAX_TITLE_CHARS = 160
UPDATE_INTERVAL_SEC = 1.0


def sanitize_title(text: str, ascii_only: bool = False) -> str:
    """Collapse untrusted title text into one bounded, control-free line."""
    output = []
    pending_space = False
    for ch in text:
        if ch.isspace():
            pending_space = bool(output)
            continue
        if _is_disallowed(ch):
            continue
        if ascii_only:
            ch = _ascii_fallback(ch)
        if pending_space and len(output) < MAX_TITLE_CHARS - 1:
            output.append(" ")
        if len(output) >= MAX_TITLE_CHARS:
            break
        output.append(ch)
        pending_space = False
    return "".join(output)


def format_dynamic_title(
    device_name: str,
    address: str,
    incoming_bytes_per_sec: float,
    outgoing_bytes_per_sec: float,
    unit: Unit,
) -> str:
    """Build the live device/speed title shown while monitoring."""
    parts = ["winload"]
    device = f"{device_name} ({address})" if address else device_name
    parts.append(device)
    parts.append(f"↓ {format_speed_unit(incoming_bytes_per_sec, unit)}")
    parts.append(f"↑ {format_speed_unit(outgoing_bytes_per_sec, unit)}")
    return " · ".join(parts)


def screen_active() -> bool:
    """GNU Screen is the only common terminal that needs ASCII titles."""
    return bool(os.environ.get("STY"))


def _is_disallowed(ch: str) -> bool:
    cp = ord(ch)
    if cp < 0x20 or 0x7F <= cp <= 0x9F:
        return True
    if ch in "\u00ad\u034f\u061c\u180e\ufeff":
        return True
    if 0x200B <= cp <= 0x200F or 0x202A <= cp <= 0x202E:
        return True
    if 0x2060 <= cp <= 0x206F or 0xFE00 <= cp <= 0xFE0F:
        return True
    if 0xFFF9 <= cp <= 0xFFFB or 0x1BCA0 <= cp <= 0x1BCA3:
        return True
    return 0xE0100 <= cp <= 0xE01EF


def _ascii_fallback(ch: str) -> str:
    return {
        "↓": "v",
        "↑": "^",
        "·": "|",
        "—": "-",
        "–": "-",
        "…": ".",
    }.get(ch, ch if ch.isascii() else "?")


class TerminalTitle:
    """Owns title rendering, throttling, and platform-specific emission."""

    def __init__(self, config: RunConfig):
        self.mode = config.terminal_title
        self.unit = config.unit
        self.static_title = config.title or f"winload {get_version()}"
        self.enabled = self.mode is not TerminalTitleMode.OFF and _stdout_supported()
        self.last_title: Optional[str] = None
        self.last_update = 0.0

    def update(self, app, now: float) -> None:
        """Emit the current title at most once per second when it changed."""
        if not self.enabled:
            return
        if now - self.last_update < UPDATE_INTERVAL_SEC:
            return
        title = sanitize_title(self._render(app), ascii_only=screen_active())
        self.last_update = now
        if not title or title == self.last_title:
            return
        _write_title(title)
        self.last_title = title

    def restore(self) -> None:
        """Clear the title on POSIX; Windows keeps the last title deliberately."""
        if not self.enabled or os.name == "nt":
            return
        _write_osc("")

    def _render(self, app) -> str:
        if self.mode is TerminalTitleMode.OFF:
            return ""
        if self.mode is TerminalTitleMode.STATIC:
            return self.static_title
        view = app.current_view
        name = (view.name or "").strip()
        if not name or name.startswith("("):
            return self.static_title
        return format_dynamic_title(
            name,
            view.get_addr_str(),
            view.engine.incoming.current,
            view.engine.outgoing.current,
            self.unit,
        )


def _stdout_supported() -> bool:
    stdout = sys.stdout
    if stdout is None or not hasattr(stdout, "isatty") or not stdout.isatty():
        return False
    return os.environ.get("TERM", "").lower() != "dumb"


def _write_title(title: str) -> None:
    if os.name == "nt":
        _write_console_title(title)
    else:
        _write_osc(title)


def _write_osc(title: str) -> None:
    try:
        os.write(1, f"\x1b]0;{title}\x07".encode("utf-8", "replace"))
    except OSError:
        pass


def _write_console_title(title: str) -> None:
    try:
        import ctypes

        kernel32 = ctypes.windll.kernel32
        kernel32.SetConsoleTitleW.argtypes = [ctypes.c_wchar_p]
        kernel32.SetConsoleTitleW.restype = ctypes.c_bool
        kernel32.SetConsoleTitleW(title)
    except Exception:
        pass
