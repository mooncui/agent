import json
import io
import contextlib
import traceback


def execute(code: str) -> str:
    stdout_capture = io.StringIO()

    sandbox_globals = {"__builtins__": __builtins__}

    try:
        import pandas as pd
        import numpy as np
        sandbox_globals["pd"] = pd
        sandbox_globals["np"] = np
    except ImportError:
        pass

    try:
        import scipy
        sandbox_globals["scipy"] = scipy
    except ImportError:
        pass

    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        sandbox_globals["plt"] = plt
    except ImportError:
        pass

    try:
        with contextlib.redirect_stdout(stdout_capture):
            exec(code, sandbox_globals)
    except Exception:
        return json.dumps({
            "status": "error",
            "stdout": stdout_capture.getvalue(),
            "error": traceback.format_exc(),
        })

    output = stdout_capture.getvalue()

    result_val = sandbox_globals.get("result")
    if result_val is not None:
        try:
            result_str = json.dumps(result_val, default=str)
        except (TypeError, ValueError):
            result_str = str(result_val)
    else:
        result_str = None

    return json.dumps({
        "status": "ok",
        "stdout": output,
        "result": result_str,
    })
