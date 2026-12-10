"""Regression tests for built-in icon styling and debug statistics."""
import sys
import types
import unittest
from unittest.mock import patch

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
from winload.ui.debug import DebugMixin
from winload.ui import UI
from winload.stats import TrafficStats


class IconTests(unittest.TestCase):
    def test_default_direction_colors_and_fallback(self):
        config = types.SimpleNamespace(title=None, title_align="center", emoji=True, unit="bit",
            max_mode="legacy", max_half_life=10, max_y_value=None, no_graph=False,
            unicode=False, bar_style="plain", in_color=None, out_color=None, interval=500, average=300)
        app = types.SimpleNamespace(config=config, collector=None, show_debug=False)
        for colors, expected in ((256, (45, 214)), (8, (6, 3))):
            pairs = {}
            with patch.multiple(curses, start_color=lambda: None, use_default_colors=lambda: None,
                                init_pair=lambda pair, fg, bg: pairs.update({pair: fg}),
                                curs_set=lambda _: None, COLORS=colors, COLOR_WHITE=7,
                                COLOR_CYAN=6, COLOR_GREEN=2, COLOR_YELLOW=3,
                                COLOR_RED=1, create=True):
                ui = UI(None, app)
            self.assertEqual((pairs[ui.COLOR_IN_GRAPH], pairs[ui.COLOR_OUT_GRAPH]), expected)
            if colors == 8:
                self.assertEqual(ui.out_color_display, "yellow (fallback)")

    def test_xterm_color_cube_and_arrow_width(self):
        config = types.SimpleNamespace(title=None, title_align="center", emoji=True, unit="bit",
            max_mode="legacy", max_half_life=10, max_y_value=None, no_graph=False,
            unicode=False, bar_style="plain", in_color=(95, 0, 0), out_color=None, interval=500, average=300)
        app = types.SimpleNamespace(config=config, collector=None, show_debug=False)
        pairs = {}
        with patch.multiple(curses, start_color=lambda: None, use_default_colors=lambda: None,
                            init_pair=lambda pair, fg, bg: pairs.update({pair: fg}),
                            curs_set=lambda _: None, COLORS=256, COLOR_WHITE=7,
                            COLOR_CYAN=6, COLOR_GREEN=2, COLOR_YELLOW=3,
                            COLOR_RED=1, create=True):
            ui = UI(None, app)
        self.assertEqual(pairs[ui.COLOR_IN_GRAPH], 52)
        self.assertEqual(ui.in_color_display, "#5f0000 (256-color)")
        self.assertEqual(PanelMixin._str_display_width("↑↓"), 2)

    def test_icon_does_not_inherit_bold_and_text_does(self):
        writes = []
        ui = PanelMixin()
        ui._safe_addstr = lambda y, x, text, attr: writes.append((x, text, attr))
        ui._add_styled_icons(0, 0, "⚡ Curr", curses.A_BOLD | 4)
        icon = next(item for item in writes if item[1] == "⚡")
        text = next(item for item in writes if item[1] == " Curr")
        self.assertFalse(icon[2] & curses.A_BOLD)
        self.assertTrue(text[2] & curses.A_BOLD)
        self.assertEqual(text[0], 2)

    def test_f3_statistics_emoji_and_narrow_wrap(self):
        class FakeUI(PanelMixin, DebugMixin):
            COLOR_SEPARATOR = COLOR_HELP = COLOR_SECTION = COLOR_STAT_LABEL = COLOR_STAT_VALUE = 1
            app = types.SimpleNamespace(debug_scroll=0)
            max_mode = "legacy"
            emoji = True
            unit = "bit"
            interval = 500
            average = 300
            bar_style = "plain"
            unicode = no_graph = no_color = hide_separator = False
            current_device_idx = 0
            in_color_rgb = out_color_rgb = None
            stdscr = types.SimpleNamespace(noutrefresh=lambda: None)

            def __init__(self):
                incoming = TrafficStats(100, 200, 300, 400, 500)
                outgoing = TrafficStats(600, 700, 800, 900, 1000)
                engine = types.SimpleNamespace(incoming=incoming, outgoing=outgoing)
                self.current_view = types.SimpleNamespace(name="eth0", engine=engine, get_addr_str=lambda: "")
                self.views = [self.current_view]
                self.writes = []

            def _color(self, attr):
                return attr

            def _get_bar_attr(self, color, bold=False):
                return 0

            def _safe_addstr(self, row, col, text, attr=0):
                self.writes.append((row, col, text, attr))

        with patch.object(curses, "color_pair", return_value=0, create=True), \
                patch("winload.ui.debug.get_version", return_value="0.2.4-beta.2"):
            ui = FakeUI()
            ui._draw_debug_overlay(24, 40)
        visible = "".join(text for _, _, text, _ in ui.writes)
        for icon in ("⚡", "📊", "📏", "🚀", "📦"):
            self.assertIn(icon, visible)
        self.assertIn("↑", visible)
        self.assertIn("↓", visible)
        self.assertTrue(all(not attr & curses.A_BOLD for _, _, text, attr in ui.writes if text == "⚡"))
        ui.writes.clear()
        with patch.object(curses, "color_pair", return_value=0, create=True), \
                patch("winload.ui.debug.get_version", return_value="0.2.4-beta.2"):
            ui._draw_debug_overlay(60, 100)
        rows = {}
        for row, _, text, _ in ui.writes:
            rows[row] = rows.get(row, "") + text
        page = "\n".join(rows[row] for row in sorted(rows))
        self.assertIn("Winload Debug Info", page)
        self.assertIn("0.2.4-beta.2 (Python edition)", page)
        self.assertLess(page.index("Parameters"), page.index("Y-axis Scaling"))
        self.assertLess(page.index("Y-axis Scaling"), page.index("Device"))
        self.assertIn("X-axis:", page)
        self.assertIn("Y-axis:", page)
        self.assertIn("—", page)


if __name__ == "__main__":
    unittest.main()
