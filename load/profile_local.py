"""Loopback-only timing probes. Never record SQL text, values, tokens or request bodies."""

import time
from collections import defaultdict
from threading import Lock, Thread

import psutil
from sqlalchemy import event


def instrument(m):
    values = defaultdict(list)
    mutex = Lock()

    def add(key, value):
        with mutex:
            values[key].append(value)

    def timing(key, start):
        add(key, (time.perf_counter() - start) * 1000)

    connect = m.engine.pool.connect

    def timed_connect():
        start = time.perf_counter()
        try:
            return connect()
        finally:
            timing("pool_ms", start)

    m.engine.pool.connect = timed_connect

    @event.listens_for(m.engine, "before_cursor_execute")
    def before(conn, cursor, stmt, params, ctx, many):
        ctx.probe = time.perf_counter()

    @event.listens_for(m.engine, "after_cursor_execute")
    def after(conn, cursor, stmt, params, ctx, many):
        timing("sql_ms", ctx.probe)
        if "FOR UPDATE" in stmt:
            timing("lock_query_ms", ctx.probe)

    @event.listens_for(m.engine, "begin")
    def begin(conn):
        conn.info["txn"] = time.perf_counter()

    @event.listens_for(m.engine, "commit")
    @event.listens_for(m.engine, "rollback")
    def end(conn):
        if "txn" in conn.info:
            timing("transaction_ms", conn.info.pop("txn"))

    @m.app.middleware("http")
    async def request_time(request, call_next):
        start = time.perf_counter()
        response = await call_next(request)
        route = request.scope.get("route")
        if route:
            timing("route " + route.path, start)
        return response

    def sample():
        proc = psutil.Process()
        while True:
            add("host_cpu_pct", psutil.cpu_percent(interval=0.5))
            add("api_cpu_pct", proc.cpu_percent())
            add("api_rss_mb", proc.memory_info().rss / 1048576)
            add("pool_busy", m.engine.pool.checkedout())
            for p in psutil.process_iter(["name"]):
                if p.info["name"] in ("k6.exe", "k6"):
                    try:
                        add("k6_rss_mb", p.memory_info().rss / 1048576)
                        add("k6_cpu_pct", p.cpu_percent())
                    except psutil.Error:
                        pass

    Thread(target=sample, daemon=True).start()

    @m.app.get("/profile")
    def profile():
        with mutex:
            samples = dict(values)
            values.clear()
        result = {}
        for k, v in samples.items():
            v.sort()
            result[k] = [
                len(v),
                *[round(v[int((len(v) - 1) * i)], 3) for i in (0.5, 0.95, 0.99, 1)],
            ]
        return result
