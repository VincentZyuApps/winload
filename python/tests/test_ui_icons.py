"""Regression tests for built-in icon styling and debug statistics."""
import sys
import types
import unittest

try:
    import psutil  # noqa: F401
except ModuleNotFoundError:
    sys.modules["psutil"] = types.ModuleType("psutil")

try:
    import curses  # noqa: F401
except ModuleNotFoundError:
    curses = types.ModuleType("curses")
    curses.A_BOLD = 1 << 21
    sys.modules["curses"] = curses

from winload.ui.panels import PanelMixin


class IconTests(unittest.TestCase):
    def test_icon_does_not_inherit_bold_and_text_does(self):
        writes = []
        ui = PanelMixin()
        ui._safe_addstr = lambda y, x, text, attr: writes.append((x, text, attr))
        ui._add_styled_icons(0, 0, "⚡ Curr", curses.A_BOLD | 4)
        icon = next(item for item in writes if item[1] == "⚡")
        text = next(item for item in writes if item[1] == " Curr")
        self.assertFalse(icon[2] & curses.A_BOLD)
        self.assertTrue(text[2] & curses.A_BOLD)
        self.assertEqual(text[0], 1)


if __name__ == "__main__":
    unittest.main()
