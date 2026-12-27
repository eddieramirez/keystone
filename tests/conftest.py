import asyncio
import sys
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest


@pytest.fixture
def mqtt_client(monkeypatch):
    client = AsyncMock()
    client.__aenter__.return_value = client
    monkeypatch.setitem(sys.modules, "aiomqtt", SimpleNamespace(Client=Mock(return_value=client)))
    return client


@pytest.fixture
async def advance_clock(monkeypatch):
    """Freeze the event loop clock and run due timers when the test advances it."""
    loop = asyncio.get_running_loop()
    now = loop.time()
    monkeypatch.setattr(loop, "time", lambda: now)

    async def advance(seconds):
        nonlocal now
        now += seconds
        tick = loop.create_future()
        loop.call_at(now, tick.set_result, None)
        await tick

    return advance


@pytest.fixture
def watchdog(tmp_path):
    """The process-wide GPU watchdog, configured on a temp state dir with a recording handler."""
    from keystone.ort_runtime import GPU_WATCHDOG

    calls: list[int] = []
    GPU_WATCHDOG.reset()
    GPU_WATCHDOG.handler = calls.append
    GPU_WATCHDOG.configure(tmp_path, enabled=True, max_restarts=3, window_minutes=30)
    yield GPU_WATCHDOG, calls
    GPU_WATCHDOG.reset()
