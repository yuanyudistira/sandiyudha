"""Offline interactive and pipe entry points. Never echo untrusted input."""

import sys
from threading import Event

from .desk import TASKS, Desk, review
from .services import Binding


def run(argv):
    desk = Desk()
    try:
        if argv == ["auth", "status"]:
            print("Synthetic session only | persistent and live authentication BLOCKED")
        elif argv in (["connections", "list"], ["status"], ["config"]):
            print(*desk.connections.describe(), sep="\n")
        elif argv == ["chat"]:
            return chat(desk)
        elif argv == ["vault", "test"]:
            from .vault import self_test

            print(self_test())
        else:
            return 2
        return 0
    finally:
        desk.close()


def chat(desk):
    if sys.stdin.isatty():
        print("Synthetic offline | /help | /exit")
    while desk.active():
        line = sys.stdin.readline(2002)
        if not line or line.strip() == "/exit":
            return 0
        if len(line) > 2001 or not desk.active(touch=True):
            return 2
        text = line.strip()
        try:
            if text == "/help":
                print("/status /connect /disconnect /history /clear /exit")
                print("Task | synthetic input", *TASKS, sep="\n")
            elif text in ("/settings", "/status", "/connections", "/model", "/doctor"):
                print(*desk.connections.describe(), sep="\n")
            elif text in ("/connect", "/disconnect"):
                binding = Binding("personal", "lab-a", "test-a")
                desk.configure(binding, disconnect=text == "/disconnect")
                print(desk.connections.status(binding))
            elif text in ("/history", "/missions"):
                print(*(t.assessment.intent for t in desk.history), sep="\n")
            elif text == "/clear":
                desk.change()
                desk.history.clear()
            elif text in ("/vault", "/auth", "/agents", "/tools", "/approvals"):
                print("Session only | external actions BLOCKED")
            else:
                task, body = text.split("|", 1)
                turn = review(task.strip(), body.strip(), Event(), clock=desk.clock)
                desk.commit(turn, desk.revision)
                print(turn.assessment.intent, turn.assessment.disposition, turn.draft)
        except Exception:
            print("REJECTED")
            if not sys.stdin.isatty():
                return 2
    return 2
