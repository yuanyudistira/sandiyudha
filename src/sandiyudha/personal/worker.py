"""One cooperative operation per Tk window. Only the event thread touches widgets."""

from queue import SimpleQueue
from threading import Event, Thread
from time import monotonic


class ReviewFailure(str):
    """A safe operator message for a review that did not deliver advice."""


class Worker:
    def __init__(self, root, status, display, on_stop, *, expiry_ms=300000, delivery=None):
        self.delivery = delivery
        self.root = root
        self.status = status
        self.display = display
        self.on_stop = on_stop
        self.thread = None
        self.signal = None
        self.pending = SimpleQueue()
        self.stopped = False
        self.closing = None
        self.kind = None
        self.timer = None
        self.expiry = root.after(expiry_ms, self.stop) if expiry_ms is not None else None
        self.schedule = None

    def start(self, label, work):
        if self.stopped or self.thread is not None:
            return False
        self.kind = label
        self.signal = Event()
        self.status.set(label + "  ·  Running")
        self.display("")

        def execute():
            try:
                if not self.signal.is_set():
                    value = work(self.signal)
                    if not self.signal.is_set():
                        self.pending.put(value)
            except Exception:
                self.pending.put(None)

        self.thread = Thread(target=execute, name="personal-review", daemon=False)
        try:
            self.thread.start()
        except RuntimeError:
            self.thread = None
            self.signal = None
            if self.delivery is not None:
                self.delivery("failed", None)
            else:
                self.status.set("Failed  ·  Worker unavailable")
            return False
        self.timer = self.root.after(20, self.poll)
        return True

    def cancel(self):
        if self.thread is not None and not self.stopped:
            self.signal.set()
            self.status.set("Cancelling  ·  Waiting for active work")
            self.display("")

    def stop(self):
        if self.stopped:
            return
        self.stopped = True
        if self.expiry is not None:
            self.root.after_cancel(self.expiry)
        if self.schedule is not None:
            self.root.after_cancel(self.schedule)
        if self.signal:
            self.signal.set()
        self.on_stop()
        self.display("")
        self.status.set("Draining  ·  Waiting for active work" if self.thread else "Stopped")

    def close(self):
        self.stop()
        if self.thread is None:
            self.root.destroy()
        else:
            self.closing = monotonic() + 2

    def poll(self):
        if self.thread.is_alive():
            if self.closing is not None and monotonic() >= self.closing:
                self.root.destroy()
            else:
                self.timer = self.root.after(20, self.poll)
            return
        self.thread.join(timeout=0)
        self.thread = None
        value = None if self.pending.empty() else self.pending.get_nowait()
        if self.stopped:
            self.status.set("Stopped")
        elif self.delivery is not None:
            if self.signal.is_set():
                self.delivery("cancelled", None)
            elif value is None or isinstance(value, ReviewFailure):
                self.delivery("failed", None)
            else:
                self.delivery("completed", value)
        elif self.signal.is_set():
            self.status.set("Cancelled")
        elif value is None:
            self.status.set("Failed  ·  Review unavailable")
        elif isinstance(value, ReviewFailure):
            self.display(value)
            self.status.set(self.kind + "  ·  Failed")
        else:
            self.display(value)
            self.status.set(self.kind + "  ·  Completed")
        self.kind = None
        self.signal = None
        if self.closing is not None:
            self.root.destroy()
