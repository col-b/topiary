import unittest
from unittest.mock import patch

from textual.app import App

from topiary.config import PaneConfig
from topiary.panes.command import CommandPane
from topiary.workspace_dots import WorkspaceDots, parse_grid, parse_index, render_grid


class ParseTests(unittest.TestCase):
    def test_grid_and_index(self):
        self.assertEqual(parse_grid("3x2"), (3, 2))
        self.assertEqual(parse_index("(4,)\n"), 4)
        self.assertIsNone(parse_index("garbage"))

    def test_render_marks_active_cell(self):
        text = render_grid(3, 2, 4)
        self.assertEqual(text.plain, "\u00b7 \u00b7 \u00b7\n\u00b7 \u25cf \u00b7")


class Harness(App):
    def __init__(self, pane):
        super().__init__()
        self.pane = pane

    def compose(self):
        yield self.pane


class OverlayTests(unittest.IsolatedAsyncioTestCase):
    async def test_dots_sit_top_right_without_shrinking_output(self):
        cfg = PaneConfig(id="user", title="user", command="true", workspace_dots="3x2")
        pane = CommandPane(cfg, id="user", start_immediately=False)
        with patch.object(WorkspaceDots, "_poll", return_value=None):
            async with Harness(pane).run_test(size=(40, 10)) as pilot:
                await pilot.pause()
                dots = pane.query_one(WorkspaceDots)
                out = pane.query_one("#output")
                self.assertEqual(out.region.width, pane.content_size.width)
                self.assertEqual(dots.region.y, out.region.y)
                self.assertEqual(dots.region.right, out.region.right)
                self.assertEqual(dots.region.height, 2)


if __name__ == "__main__":
    unittest.main()
