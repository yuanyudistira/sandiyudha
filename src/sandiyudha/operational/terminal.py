"""Optional Textual client for the same offline Desk. No external dispatcher."""

import asyncio
from threading import Event
from typing import ClassVar

from textual.app import App, ComposeResult
from textual.binding import Binding as Key
from textual.widgets import Button, Footer, Header, Markdown, Select, Static, TextArea

from .desk import TASKS, Desk, review
from .services import Binding


class Assistant(App):
    ENABLE_COMMAND_PALETTE = False
    TITLE = "SandiYudha · Offline"
    BINDINGS: ClassVar = [
        Key("ctrl+r", "review", "Review", priority=True),
        Key("ctrl+y", "preview", "Preview", priority=True),
        Key("ctrl+e", "stop", "Emergency stop", priority=True),
        ("escape", "cancel", "Cancel"),
        Key("ctrl+q", "quit", "Exit", priority=True),
    ]
    CSS = """
    .buttons {height: 3;}
    TextArea {height: 5;}
    #result {height: 1fr; overflow-y: auto;}
    #status {color: $accent;}
    #preview {height: 6; overflow-y: auto;}
    Button {width: 1fr;}
    """

    def __init__(self):
        super().__init__()
        self.desk = Desk()
        self.signal = Event()
        self.binding = Binding("personal", "lab-a", "test-a")
        self.pending = False

    def compose(self) -> ComposeResult:
        from textual.containers import Horizontal

        yield Header()
        yield Static(
            "Synthetic only · Lokal · USD 0 · No external execution", id="status", markup=False
        )
        yield Select([(name, name) for name in TASKS], value="Akses", allow_blank=False, id="task")
        yield TextArea(TASKS["Akses"], id="source")
        with Horizontal(classes="buttons"):
            yield Button("Review", id="review", variant="primary")
            yield Button("Preview", id="inspect")
            yield Button("Confirm simulation", id="confirm", disabled=True)
            yield Button("Test key", id="settings")
            yield Button("Disconnect", id="disconnect")
            yield Button("Stop", id="stop", variant="error")
        yield Markdown("**Offline** · SandiRaksa · Human review required", id="result")
        yield Static("", id="preview", markup=False)
        yield Footer()

    def on_mount(self):
        self.desk.startup.start()
        self.set_interval(0.25, self.tick)

    def tick(self):
        if not self.desk.active():
            self.exit()
        elif self.desk.preview and self.desk.clock() >= self.desk.preview.expires:
            self.action_cancel()

    def on_unmount(self):
        self.signal.set()
        self.desk.close()

    def action_stop(self):
        self.signal.set()
        self.desk.close()
        self.exit()

    def action_cancel(self):
        self.signal.set()
        self.desk.change()
        self.query_one("#confirm", Button).disabled = True
        self.query_one("#preview", Static).update("")
        self.query_one("#result", Markdown).update("**Offline** · Review required")

    def on_text_area_changed(self):
        self.action_cancel()
        self.desk.active(touch=True)

    def on_select_changed(self, event):
        if event.value in TASKS:
            self.action_cancel()
            self.query_one(TextArea).load_text(TASKS[event.value])

    def on_button_pressed(self, event):
        op = event.button.id
        if op == "stop":
            self.action_stop()
        elif op in ("settings", "disconnect"):
            self.action_cancel()
            self.desk.configure(self.binding, disconnect=op == "disconnect")
            self.query_one("#preview", Static).update(
                "Settings · synthetic session only\n" + "\n".join(self.desk.connections.describe())
            )
        elif op in ("review", "inspect", "confirm"):
            self.begin(op)

    def action_review(self):
        self.begin("review")

    def action_preview(self):
        self.begin("inspect")

    def begin(self, op):
        if self.pending or not self.desk.active(touch=True):
            return
        self.pending = True
        self.signal = Event()
        self.run_worker(self.execute(op, self.signal), exit_on_error=False)

    async def execute(self, op, signal):
        info = self.query_one("#status", Static)
        info.update(f"Offline · {op} · running")
        source = self.query_one(TextArea).text
        task = self.query_one(Select).value
        try:
            if signal.is_set() or self.desk.closed:
                return
            if op == "review":
                self.desk.change()
                operation = None
            else:
                if not self.desk.history or self.desk.history[-1].source != source:
                    raise ValueError("stale")
                operation = (
                    self.desk.preview_work()
                    if op == "inspect"
                    else self.desk.confirmation_work(human=True)
                )
            revision = self.desk.revision
            value = (
                await asyncio.to_thread(review, task, source, signal)
                if op == "review"
                else await asyncio.to_thread(operation, signal)
            )
            if signal.is_set() or revision != self.desk.revision or not self.desk.active():
                return
            if op == "review":
                self.desk.commit(value, revision)
                result = value.assessment
                self.query_one("#result", Markdown).update(
                    f"**{result.disposition}** · {result.intent}\n\n"
                    f"Risks · {', '.join(result.risks)}\n\n{value.draft}"
                )
            elif op == "inspect":
                self.desk.authorization, self.desk.preview = value
                p = self.desk.preview
                self.query_one("#preview", Static).update(
                    f"Simulation · {p.model} · {p.destination} · {p.policy} · "
                    f"USD {p.estimate_micro_usd / 1e6:.3f} · 120s\n{p.digest}\n{p.body}"
                )
            else:
                self.query_one("#preview", Static).update("Simulation consumed · no transmission")
            info.update(f"Offline · {op} complete · {len(self.desk.history)} turns · USD 0")
        except Exception:
            self.desk.change()
            self.query_one("#preview", Static).update("")
            info.update("Blocked · check input, previous review and SDK")
        finally:
            self.pending = False
            if self.is_running:
                self.query_one("#confirm", Button).disabled = self.desk.preview is None
                if signal.is_set():
                    info.update("Cancelled · review again")


if __name__ == "__main__":
    Assistant().run()
