"""The key window on Windows, opened the way AI agents run commands: hidden, empty input, collected output."""

from __future__ import annotations

import ctypes
import os
import subprocess
import sys
import time
from pathlib import Path

import pytest

import bps

if sys.platform != "win32":
    pytest.skip("opens a real window, which only the CI of Windows shows", allow_module_level=True)

KEY = "falsekey1234567890"
WM_KEYDOWN, WM_CHAR = 0x0100, 0x0102
ENTER = 0x0D


def test_the_window_appears_and_takes_the_key(tmp_path: Path) -> None:
    user32 = ctypes.WinDLL("user32")
    user32.FindWindowW.restype = user32.GetWindow.restype = ctypes.c_void_p
    # The closed proxy keeps the false key on this computer.
    environment = {**os.environ, "XDG_CONFIG_HOME": str(tmp_path), "HTTPS_PROXY": "http://127.0.0.1:9"}
    hidden = subprocess.STARTUPINFO(dwFlags=subprocess.STARTF_USESHOWWINDOW, wShowWindow=subprocess.SW_HIDE)
    with subprocess.Popen(  # noqa: S603
        [sys.executable, bps.__file__, "set-key"],
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        env=environment,
        startupinfo=hidden,
        creationflags=subprocess.CREATE_NO_WINDOW,
    ) as run:
        try:
            window = _visible_window(user32)
            entry = ctypes.c_void_p(user32.GetWindow(window, 5))  # 5: its first child
            for character in KEY:
                user32.PostMessageW(entry, WM_CHAR, ord(character), 0)
            user32.PostMessageW(entry, WM_KEYDOWN, ENTER, 0)
            shown = run.communicate(timeout=60)[0]
        finally:
            run.kill()
    assert '"saved"' in shown
    assert KEY not in shown
    assert (tmp_path / "acuandata" / "bps_api_key").read_text().strip() == KEY


def _visible_window(user32: ctypes.CDLL) -> ctypes.c_void_p:
    for _ in range(60):
        window = ctypes.c_void_p(user32.FindWindowW(None, "AcuanData"))
        if window and user32.IsWindowVisible(window):
            time.sleep(1)  # until it takes keys
            return window
        time.sleep(0.5)
    pytest.fail("No visible window appeared.")
