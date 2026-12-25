"""Grow only the loopback benchmark fixture. Run after the comparable bursts."""

import os
import sys
from pathlib import Path
from urllib.parse import urlparse

import psycopg
from run import run

url = os.environ["DATABASE_URL"]
cfg = urlparse(url)
if (cfg.hostname, cfg.username, cfg.path) != ("127.0.0.1", "pilot", "/bench"):
    raise RuntimeError("Use a disposable loopback fixture")
with psycopg.connect(url.replace("+psycopg", "")) as db:
    for bid in range(101, 1001):
        with db.transaction():
            db.execute("SELECT set_config('pilot.tenant',%s,true)", (str(bid),))
            db.execute(
                "INSERT INTO businesses(id,name,ai_enabled) VALUES (%s,%s,false) ON CONFLICT DO NOTHING",
                (bid, f"Idle test {bid}"),
            )
            db.execute(
                "INSERT INTO lanes(id,served) VALUES (%s,0) ON CONFLICT DO NOTHING",
                (bid,),
            )
            db.execute(
                "INSERT INTO memberships(business_id,subject,role) VALUES (%s,%s,'owner') ON CONFLICT DO NOTHING",
                (bid, f"idle-{bid}"),
            )
    plans = []
    for bid, size in enumerate((100, 1000, 10000, 50000), 97):
        with db.transaction():
            db.execute("SELECT set_config('pilot.tenant',%s,true)", (str(bid),))
            start = db.execute(
                "SELECT count(*) FROM products WHERE business_id=%s", (bid,)
            ).fetchone()[0]
            if start > size:
                raise ValueError("Unexpected fixture size")
            db.execute(
                """WITH seeded AS (
                INSERT INTO products(business_id,sku,name,aliases,demo)
                SELECT %s,'W'||i,'Wire red '||i,'[]'::json,true FROM generate_series(%s::integer,%s::integer) i
                RETURNING id,sku,name,business_id)
                INSERT INTO product_terms(business_id,term,product_id)
                SELECT business_id,t,id FROM seeded CROSS JOIN LATERAL unnest(ARRAY[lower(sku),lower(name)]) t""",
                (bid, start, size - 1),
            )
            assert (
                db.execute(
                    "SELECT count(*) FROM products WHERE business_id=%s", (bid,)
                ).fetchone()[0]
                == size
            )
            for stmt in [
                "SELECT id FROM orders WHERE business_id=%s ORDER BY created DESC,id DESC LIMIT 25",
                "SELECT id FROM products WHERE business_id=%s AND lower(name) LIKE '%%wire%%' ORDER BY id LIMIT 26",
                "SELECT product_id FROM product_terms WHERE business_id=%s AND term='w1'",
                "SELECT count(*) FROM receipts WHERE business_id=%s AND kind='order'",
            ]:
                plans.extend(
                    r[0] for r in db.execute("EXPLAIN ANALYZE " + stmt, (bid,))
                )
    Path("load/private/planafter.log").write_text("\n".join(plans))
for mode in ["97", "98", "99", "100", "shared", "uneven"]:
    run(sys.argv[1] + "-" + mode, 50, "workflows", mode)
