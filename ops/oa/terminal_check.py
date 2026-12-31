"""Separate optional-dependency suite. Use the client plus terminal lock."""

import asyncio
import sys

from sandiyudha.operational.microsoft import exercise_pkce
from sandiyudha.operational.terminal import Assistant


async def check():
    if not __debug__:
        raise RuntimeError("Assertions required")
    sys.addaudithook(deny)
    assert exercise_pkce() == "REAUTHENTICATION_REQUIRED"
    app = Assistant()
    async with app.run_test(size=(130, 42)) as pilot:
        await pilot.pause()
        await pilot.press("tab", "ctrl+r")
        await app.workers.wait_for_complete()
        assert len(app.desk.history) == 1
        await pilot.press("ctrl+y")
        await app.workers.wait_for_complete()
        assert app.desk.preview, str(app.query_one("#status").content)
        # Preview changes the layout. Wait for refresh, then require actual hit delivery.
        await pilot.pause()
        assert not app.query_one("#confirm").disabled
        assert await pilot.click("#confirm", offset=(3, 1)), "confirmation click missed"
        await pilot.pause()
        await app.workers.wait_for_complete()
        assert app.desk.preview is None, str(app.query_one("#status").content)
        assert "confirm complete" in str(app.query_one("#status").content)
        assert await pilot.click("#settings", offset=(3, 1))
        await pilot.pause()
        assert await pilot.click("#disconnect", offset=(3, 1))
        await pilot.press("escape", "ctrl+e")
        assert app.desk.closed and not app.desk.history


if __name__ == "__main__":

    def deny(event, args):
        if event.startswith(("socket.connect", "socket.getaddrinfo", "subprocess.Popen")):
            raise RuntimeError("NETWORK_OR_PROCESS")

    asyncio.run(check())
    print("Textual keyboard, mock PKCE rejection, preview, stop PASS")
