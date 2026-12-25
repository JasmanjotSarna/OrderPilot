"""Run from repository root with fixture and worker started separately."""

import json
import os
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

private = Path("load/private")


def profile():
    with urllib.request.urlopen("http://127.0.0.1:8137/profile", timeout=60) as r:
        return json.load(r)


def run(key, n, script="burst", mode="mixed", retry=False):
    if (private / f"{key}.json").exists():
        raise ValueError("Use fresh RUN prefix")
    profile()
    print(key, flush=True)
    log = private / f"{key}.log"
    args = [
        os.getenv("K6", "k6"),
        "run",
        "--quiet",
        "--no-usage-report",
        "-e",
        f"RUN={key}",
        "-e",
        f"USERS={n}",
        "-e",
        f"MODE={mode}",
        "-e",
        f"RETRY={int(retry)}",
        f"load/{script}.js",
    ]
    with log.open("w") as out:
        result = subprocess.run(args, check=False, stdout=out, stderr=subprocess.STDOUT)
    path = private / f"{key}.json"
    if not path.exists():
        raise RuntimeError(log.read_text()[-500:])
    data = json.loads(path.read_text())
    data["profile"] = profile()
    data["refused"] = log.read_text().lower().count("refused")
    data["exit"] = result.returncode
    path.write_text(json.dumps(data, indent=2))
    subprocess.run([sys.executable, "load/measure.py", key], check=True)
    time.sleep(1)


if __name__ == "__main__":
    prefix = sys.argv[1]
    if sys.argv[2] == "burst":
        for n in [1, 10, 25, 50, 100, 250, 500]:
            run(f"{prefix}-{n}", n)
        run(prefix + "-retry", 500, retry=True)
    else:
        for mode in sys.argv[2:]:
            run(f"{prefix}-{mode}", 50, "workflows", mode)
