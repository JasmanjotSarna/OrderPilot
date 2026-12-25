"""Reconcile acknowledged synthetic writes to receipts and export aggregate evidence."""
import json
import os
import sys
from collections import defaultdict
from pathlib import Path
from urllib.parse import urlparse

import psycopg

url=os.environ["DATABASE_URL"]
cfg=urlparse(url)
if (cfg.hostname,cfg.username,cfg.path)!=("127.0.0.1","pilot","/bench"):
    raise RuntimeError("Use a disposable loopback fixture")
results={}
for prefix in sys.argv[1:]:
    for path in Path("load/private").glob(prefix+"-*.json"):
        summary=json.loads(path.read_text())
        if "profile" in summary:results[path.stem]=summary
if not results:raise RuntimeError("Pass completed run prefixes")
saved=defaultdict(list)
with psycopg.connect(url.replace("+psycopg","")) as db:
    for bid in range(1,101):
        with db.transaction():
            db.execute("SELECT set_config('pilot.tenant',%s,true)",(str(bid),))
            for key,order in db.execute("""SELECT r.key,o.id FROM receipts r
                LEFT JOIN orders o ON o.business_id=r.business_id AND o.id=r.target::int
                WHERE r.business_id=%s AND r.kind='order'""",(bid,)):
                for name in results:
                    if key.startswith(name+"-"):
                        saved[name].append((bid,key,order))
                        break
for name,summary in results.items():
    records=saved[name]
    distinct_keys={(bid,k) for bid,k,_ in records}
    distinct_orders={oid for _,_,oid in records if oid is not None}
    acknowledged=summary.get("orders_saved",{}).get("count",0)
    if "submit_ms" in summary:acknowledged=summary["accepted"]["count"]
    summary["integrity"]={"acknowledged_minimum":acknowledged,"receipts":len(records),
        "repeat_keys":len(records)-len(distinct_keys),"distinct_orders":len(distinct_orders),
        "missing_targets":sum(oid is None for _,_,oid in records)}
    if acknowledged!=len(distinct_orders):print(name,summary["integrity"])
Path("load/phase4-results.json").write_text(json.dumps(results,sort_keys=True,indent=2)+"\n")
print(len(results),"runs",sum(len(v) for v in saved.values()),"receipts")

