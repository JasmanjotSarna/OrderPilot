"""Synthetic loopback fixture. Never included in the backend image."""

import os
import sys
import time
from pathlib import Path
from urllib.parse import urlparse
from uuid import uuid4

import uvicorn
from fastapi import HTTPException, Request
from sqlalchemy.orm import Session

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "backend"))
config = urlparse(os.environ["DATABASE_URL"])
assert (
    config.hostname == "127.0.0.1"
    and config.path == "/bench"
    and config.username == "pilot"
)
os.environ.update(
    AUTH_PROVIDER="local",
    APP_ENV="local",
    AI_PROVIDER="ollama",
    ORDERPILOT_DEMO="0",
    STORAGE_PROVIDER="local",
    AI_PROVIDER_RPM="5000",
    AI_PROVIDER_TPM="50000000",
    AI_DAILY_REQUESTS="10000",
    AI_CONCURRENCY="8",
    API_HOST="127.0.0.1",
)
from api import main as m
from api import worker


def fake_ai(*args):
    time.sleep(0.10)
    return 0, 80


m.adapters.suggest = fake_ai
if __name__ == "__main__" and "worker" in sys.argv:
    worker.run()
    sys.exit()


class MockStore(m.adapters.LocalStore):
    def __init__(self):
        super().__init__(root / "load/private")
        self.links = {}

    def sign(self, key):
        token = uuid4().hex
        staging = "http://127.0.0.1:8137/object/" + token
        self.links[token] = key
        return staging


store = MockStore()
m.store = store
m.storage = "supabase"


@m.app.put("/object/{token}")
async def put(token: str, request: Request):
    key = store.links.pop(token, None)
    if not key:
        raise HTTPException(403)
    store.apply("POST", key, await request.body())
    return {}


def principal(request: Request):
    i = int(request.headers["x-vu"])
    if not 1 <= i <= 500:
        raise HTTPException(403)
    return f"synthetic-{i}", (i - 1) % 100 + 1


m.app.dependency_overrides[m.identity] = principal
m.init()
with Session(m.engine, expire_on_commit=False) as db:
    for bid in range(1, 101):
        m.tenant(db, bid)
        business = db.get(m.Business, bid)
        if not business:
            business = m.Business(id=bid, name=f"Test {bid}", ai_enabled=True)
            db.add(business)
            db.add(m.Lane(id=bid))
            db.flush()
        business.ai_enabled = True
        if not db.scalar(m.scoped(db, m.Product).limit(1)):
            for i in range(bid, 501, 100):
                db.add(
                    m.Membership(
                        business_id=bid, subject=f"synthetic-{i}", role="owner"
                    )
                )
            products = [
                m.Product(
                    business_id=bid,
                    sku=f"W{i}",
                    name=f"Wire red {i}",
                    aliases=[f"taar {i}"],
                )
                for i in range(100)
            ]
            db.add_all(products)
            db.flush()
            db.add_all(
                m.Term(business_id=bid, term=s.lower(), product_id=p.id)
                for p in products
                for s in [p.sku, p.name, *p.aliases]
            )
        db.commit()
from profile_local import instrument

instrument(m)
print("Synthetic fixture ready", flush=True)
uvicorn.run(m.app, host="127.0.0.1", port=8137, access_log=False, backlog=4096, timeout_keep_alive=15)
