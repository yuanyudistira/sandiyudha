import json
from pathlib import Path
from statistics import median
from threading import Event
from time import monotonic
from unittest.mock import patch

from sandiyudha.gateway.adapters import AdapterResponseError
from sandiyudha.operational.gateway import PersonalAdapter, inspect_text, privacy
from sandiyudha.operational.mission import Session
from sandiyudha.operational.profiles import PERSONAL
from sandiyudha.operational.review import CASES, SYSTEM, TEXTS, schema

oracle = json.loads(Path("tests/unit/oa_oracle.json").read_text("utf8"))


def response(name):
    answer = oracle[name]
    content = json.dumps(
        {
            key: {"value": value, "quote": answer["quotes"].get(key)}
            for key, value in answer["facts"].items()
        },
        ensure_ascii=False,
    )
    return json.dumps(
        {
            "model": PERSONAL.alias,
            "usage": {"prompt_tokens": 900, "completion_tokens": 180, "total_tokens": 1080},
            "choices": [
                {"finish_reason": "stop", "message": {"role": "assistant", "content": content}}
            ],
        },
        ensure_ascii=False,
    ).encode()


def check():
    engine = privacy()
    for value in [SYSTEM, json.dumps(schema(), separators=(",", ":")), *TEXTS.values()]:
        inspect_text(engine, value)
    for value in ("Contact case@example.invalid", "Email me at synthetic@example.invalid"):
        try:
            inspect_text(engine, value)
        except AdapterResponseError:
            pass
        else:
            raise RuntimeError("CANARY")
    print("Privacy: 105 sources, system, schema, 2 canaries PASS")


def main():
    check()
    session = Session("0" * 64, active=lambda: True)
    durations = []
    calls = []

    def exchange(self, method, path, timeout, body):
        assert method == "POST" and path == "/chat/completions"
        request = json.loads(body)
        assert request["model"] == PERSONAL.alias
        assert request["messages"] == [
            {"role": "system", "content": SYSTEM},
            {"role": "user", "content": CASES[name]},
        ]
        calls.append(name)
        return response(name)

    with patch.object(PersonalAdapter, "_exchange", exchange):
        for name, text in CASES.items():
            start = monotonic()
            result = session.assess(text, Event())
            assert result.advice.disposition == oracle[name]["disposition"]
            durations.append(round((monotonic() - start) * 1000, 1))
    assert len(calls) == 100
    print(
        "SDK and host transport fixture replay: 100/100, 100 calls, median ms",
        median(durations),
        "p95 ms",
        sorted(durations)[94],
    )


if __name__ == "__main__":
    main()
