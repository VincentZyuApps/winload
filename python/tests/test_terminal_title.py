# Verifies terminal-title sanitization, formatting, and mode selection.
import unittest
from types import SimpleNamespace

from winload.config import RunConfig, TerminalTitleMode, Unit
from winload.terminal_title import (
    MAX_TITLE_CHARS,
    TerminalTitle,
    format_dynamic_title,
    sanitize_title,
)


class TerminalTitleTests(unittest.TestCase):
    def test_sanitize_strips_control_and_invisible_characters(self):
        self.assertEqual(
            sanitize_title("  Project\t|\nWorking\x1b\x07\u009d\u009c |  Thread  "),
            "Project | Working | Thread",
        )
        self.assertEqual(
            sanitize_title(
                "Pro\u202ej\u2066e\u200fc\u061ct\u200b \ufeffT\u2060itle"
            ),
            "Project Title",
        )

    def test_sanitize_truncates_to_limit(self):
        self.assertEqual(len(sanitize_title("a" * (MAX_TITLE_CHARS + 10))), MAX_TITLE_CHARS)

    def test_sanitize_ascii_fallback_for_screen(self):
        self.assertEqual(
            sanitize_title("winload · eth0 · ↓ 3.32 Mbit/s", ascii_only=True),
            "winload | eth0 | v 3.32 Mbit/s",
        )

    def test_format_dynamic_title(self):
        self.assertEqual(
            format_dynamic_title("eth0", "192.168.1.2", 415_000.0, 1_140_000.0, Unit.BIT),
            "winload · eth0 (192.168.1.2) · ↓ 3.17 MBit/s · ↑ 8.70 MBit/s",
        )

    def test_modes_render_expected_titles(self):
        view = SimpleNamespace(
            name="eth0",
            get_addr_str=lambda: "",
            engine=SimpleNamespace(
                incoming=SimpleNamespace(current=0.0),
                outgoing=SimpleNamespace(current=0.0),
            ),
        )
        app = SimpleNamespace(current_view=view)

        dynamic = TerminalTitle(RunConfig(terminal_title=TerminalTitleMode.DYNAMIC))
        self.assertEqual(dynamic._render(app), "winload · eth0 · ↓ 0.00 Bit/s · ↑ 0.00 Bit/s")

        static = TerminalTitle(
            RunConfig(terminal_title=TerminalTitleMode.STATIC, title="custom monitor")
        )
        self.assertEqual(static._render(app), "custom monitor")

        off = TerminalTitle(RunConfig(terminal_title=TerminalTitleMode.OFF))
        self.assertEqual(off._render(app), "")

    def test_placeholder_device_falls_back_to_static_title(self):
        view = SimpleNamespace(name="(no device)", get_addr_str=lambda: "")
        title = TerminalTitle(
            RunConfig(terminal_title=TerminalTitleMode.DYNAMIC, title="winload test")
        )
        self.assertEqual(title._render(SimpleNamespace(current_view=view)), "winload test")


if __name__ == "__main__":
    unittest.main()
