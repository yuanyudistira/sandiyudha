"""In-memory loader for a fixed lab bundle, delivered via an anonymous stdin pipe."""

import base64
import json
import sys
import types


def main():
    request = json.loads(base64.b64decode(input(), validate=True))
    for name in ("native", "watch", "baseline", "accounts"):
        module = types.ModuleType(name)
        sys.modules[name] = module
        exec(compile(request["files"][name], name, "exec"), module.__dict__)  # noqa: S102
    sys.modules["accounts"].run(request["config"], request["source"])


try:
    main()
except Exception as error:
    tb = error.__traceback__
    while tb.tb_next:
        tb = tb.tb_next
    print(
        json.dumps(
            {
                "kind": "stop",
                "type": type(error).__name__,
                "line": tb.tb_lineno,
                "winerror": getattr(error, "winerror", None),
                "reason": str(error)
                if isinstance(error, RuntimeError)
                and str(error).replace("_", "").isalpha()
                and str(error).isupper()
                else "CLOSED",
            }
        ),
        flush=True,
    )
    sys.exit(1)
