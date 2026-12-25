"""Read only synthetic local job metrics using tenant transactions."""

import json
import os
import sys
import time
from pathlib import Path
from urllib.parse import urlparse

import psycopg

cfg = urlparse(os.environ["DATABASE_URL"])
assert cfg.hostname == "127.0.0.1" and cfg.path == "/bench"
run = sys.argv[1]
path = Path("load/private") / (run + ".json")
metrics = json.loads(path.read_text())
count = (metrics.get("accepted") or {}).get("count", 0)


def percentiles(values):
    values = sorted(values)

    def at(p):
        x = (len(values) - 1) * p
        i = int(x)
        return round(
            1000
            * (values[i] + (values[min(i + 1, len(values) - 1)] - values[i]) * (x - i)),
            2,
        )

    return [at(p) for p in (0.5, 0.95, 0.99)] if values else []


with psycopg.connect(os.environ["DATABASE_URL"].replace("+psycopg", "")) as db:
    until = time.time() + 600
    while time.time() < until:
        with db.transaction():
            queued = db.execute("SELECT count(*) FROM dispatch").fetchone()[0]
        if not queued:
            break
        time.sleep(1)
    rows = []
    for bid in range(1, 101):
        with db.transaction():
            db.execute("SELECT set_config('pilot.tenant',%s,true)", (str(bid),))
            rows.extend(
                db.execute(
                    "SELECT status,started-created,duration,finished-created,tokens FROM jobs WHERE key LIKE %s",
                    (run + "-%",),
                ).fetchall()
            )
result = {
    "submitted": count,
    "jobs": len(rows),
    "review": sum(r[0] == "Review Required" for r in rows),
    "tokens": sum(r[4] for r in rows),
}
for i, key in enumerate(["wait", "process", "finish"], 1):
    result[key] = percentiles([r[i] for r in rows if r[i] is not None])
metrics["queue"] = result
print(result, flush=True)
path.write_text(json.dumps(metrics, indent=2))
