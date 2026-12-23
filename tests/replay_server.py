"""The real server on recorded answers, started as its own process by test_server.py."""

from collections.abc import Mapping

import pytest

import server
from bps_core.client import BpsClient
from bps_core.errors import BpsError
from bps_core.service import Service
from conftest import NOW, Replay

replay = Replay(record=False)


def transport(url: str, headers: Mapping[str, str]) -> tuple[int, Mapping[str, str], bytes]:
    try:
        return replay(url, headers)
    except pytest.fail.Exception as missing:
        # As an ordinary failure it reaches the test, instead of ending this process.
        raise BpsError("unexpected", str(missing)) from None


server.service = Service(BpsClient(transport=transport, now=lambda: NOW))
server.main()
