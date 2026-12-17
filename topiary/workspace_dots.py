"""WorkspaceDots: tiny grid of dots showing the active GNOME workspace.

Reads the index from the winctl extension over D-Bus (one gdbus call per
poll). The grid size comes from the pane config, e.g. "3x2" = 3 columns, 2 rows.
"""
from __future__ import annotations

import asyncio

from rich.text import Text
from textual.widgets import Static

_DOT = "\u00b7"
_ACTIVE = "\u25cf"
_GDBUS = (
    "gdbus", "call", "--session", "-d", "net.clb.WinCtl",
    "-o", "/net/clb/WinCtl", "-m", "net.clb.WinCtl.GetActiveWorkspaceIndex",
)


def parse_grid(spec: str) -> tuple[int, int]:
    """Parse "COLSxROWS" into (cols, rows)."""
    cols, _, rows = spec.lower().partition("x")
    return max(1, int(cols)), max(1, int(rows or 1))


def parse_index(output: str) -> int | None:
    """Parse gdbus output like "(1,)" into 1."""
    text = output.strip().strip("()").rstrip(",").strip()
    try:
        return int(text)
    except ValueError:
        return None


def render_grid(cols: int, rows: int, active: int | None) -> Text:
    lines = []
    for r in range(rows):
        cells = []
        for c in range(cols):
            on = active == r * cols + c
            cells.append(Text(_ACTIVE if on else _DOT, style="bold" if on else "dim"))
        lines.append(Text(" ").join(cells))
    return Text("\n").join(lines)


class WorkspaceDots(Static):
    DEFAULT_CSS = """
    WorkspaceDots {
        layer: overlay;
        dock: right;
        height: 2;
        background: transparent;
    }
    """

    def __init__(self, spec: str, *, poll_sec: float = 1.0, **kwargs) -> None:
        self._cols, self._rows = parse_grid(spec)
        super().__init__(render_grid(self._cols, self._rows, None), **kwargs)
        self._poll_sec = poll_sec
        self._active: int | None = None
        self.styles.width = self._cols * 2  # dots, gaps and one column of margin

    def on_mount(self) -> None:
        self.set_interval(self._poll_sec, self._poll)
        self.call_later(self._poll)

    async def _poll(self) -> None:
        proc = None
        try:
            proc = await asyncio.create_subprocess_exec(
                *_GDBUS,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.DEVNULL,
            )
            out, _ = await asyncio.wait_for(proc.communicate(), timeout=2)
        except (OSError, asyncio.TimeoutError):
            if proc is not None and proc.returncode is None:
                proc.kill()
            return
        index = parse_index(out.decode(errors="replace"))
        if index != self._active:
            self._active = index
            self.update(render_grid(self._cols, self._rows, index))
