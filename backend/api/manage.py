import time

"""Trusted operator commands. Use a separate database for each environment."""

import argparse
import sqlite3
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from api import main as m


def import_old(db: Session):
    if m.hosted or m.auth != "local" or m.engine.dialect.name != "sqlite":
        raise SystemExit("Legacy import only supports dedicated local SQLite")
    path = m.root.parent / ("demo.db" if m.demo else "orders.db")
    if not path.is_file():
        raise SystemExit("Original file not found")
    tables = (m.Product, m.Customer, m.Order, m.Export)
    if any(db.scalar(select(table.id)) for table in tables):
        raise SystemExit("Target must be empty")
    source = sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)
    source.row_factory = sqlite3.Row
    try:
        for table in tables:
            for old in source.execute("SELECT * FROM " + table.__tablename__):
                data = dict(old)
                if "business_id" in data:
                    raise SystemExit("Only Phase 1 files are supported")
                if "demo" in data:
                    data["demo"] = bool(data["demo"])
                    if data["demo"] != m.demo:
                        raise SystemExit("Demo flag mismatch")
                for field in ("aliases", "lines"):
                    if field in data:
                        data[field] = m.json.loads(data[field])
                db.add(table(business_id=1, **data))
            db.flush()
        m.tenant(db, 1)
        for product in db.scalars(m.scoped(db, m.Product)):
            m.index_product(db, product)
        db.commit()
    finally:
        source.close()


def run():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "action",
        choices=[
            "grant",
            "purge",
            "import-legacy",
            "backup",
            "restore-check",
            "reindex",
            "ai-on",
            "ai-off",
        ],
    )
    parser.add_argument("--business", type=int)
    parser.add_argument("--name")
    parser.add_argument("--user", type=UUID)
    parser.add_argument("--role", choices=["owner", "operator", "viewer"])
    parser.add_argument("--file")
    args = parser.parse_args()
    if args.action == "restore-check":
        if m.engine.dialect.name != "sqlite":
            raise SystemExit("Use pg_restore for PostgreSQL")
        if not args.file:
            raise SystemExit("Provide --file path to SQLite backup")
        src = sqlite3.connect(args.file)
        mem = sqlite3.connect(":memory:")
        try:
            src.backup(mem)
            if mem.execute("PRAGMA integrity_check").fetchone() != ("ok",):
                raise RuntimeError("Backup failed integrity_check")
            if mem.execute("PRAGMA foreign_key_check").fetchall():
                raise RuntimeError("Backup failed foreign_key_check")
            counts = {
                t: mem.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
                for t in ("businesses", "products", "orders", "customers")
            }
            print("RESTORE_OK", counts)
        finally:
            mem.close()
            src.close()
        return
    if args.action == "backup":
        if m.engine.dialect.name != "sqlite":
            raise SystemExit("Use pg_dump")
        path = (
            m.folder
            / "backups"
            / (("demo-" if m.demo else "orders-") + m.now().replace(":", "-") + ".db")
        )
        path.parent.mkdir(parents=True, exist_ok=True)
        with m.engine.connect() as dbconn:
            out = sqlite3.connect(path)
            try:
                dbconn.connection.driver_connection.backup(out)
                if out.execute("PRAGMA integrity_check").fetchone() != ("ok",):
                    raise RuntimeError("Invalid backup")
            finally:
                out.close()
        print(path)
        return
    m.init()
    with Session(m.engine, expire_on_commit=False) as db:
        if args.action == "import-legacy":
            import_old(db)
            return
        if args.action == "purge":
            for bid in db.scalars(select(m.Lane.id)).all():
                m.tenant(db, bid)
                db.info["actor"] = "retention"
                if m.storage == "supabase":
                    stale = m.scoped(db, m.Receipt).where(
                        m.Receipt.kind == "upload",
                        m.Receipt.created < time.time() - 10800,
                        m.Receipt.target != "purged",
                        m.Receipt.target != "",
                    )
                    for receipt in db.scalars(stale):
                        m.store.apply("DELETE", f"{bid}/incoming/{receipt.key}")
                        receipt.target = "purged"
                    db.commit()
                    m.tenant(db, bid)
                files = db.scalars(
                    m.scoped(db, m.Attachment).where(m.Attachment.created < m.cutoff())
                ).all()
                for file in files:
                    m.tenant(db, bid)
                    m.erase(db, file)
            return
        if args.business:
            m.tenant(db, args.business)
        business = db.get(m.Business, args.business) if args.business else None
        if args.action == "grant":
            if not args.user or not args.role or m.auth != "supabase":
                raise SystemExit("Require Supabase UUID and role")
            if (
                not business
                and not args.business
                and args.name
                and args.role == "owner"
            ):
                business = m.provision(db, args.name)
                db.add(business)
                db.flush()
        if not business:
            raise SystemExit("Business missing")
        db.info.update(actor="admin-cli", bid=business.id)
        if args.action == "reindex":
            db.refresh(business, with_for_update=True)
            cursor = 0
            while True:
                batch = list(
                    db.scalars(
                        m.scoped(db, m.Product)
                        .where(m.Product.id > cursor)
                        .order_by(m.Product.id)
                        .limit(250)
                    )
                )
                if not batch:
                    break
                m.reindex_batch(db, batch)
                cursor = batch[-1].id
            m.audit(db, "catalogue.reindex", business.id)
        elif args.action == "grant":
            db.merge(
                m.Membership(
                    business_id=business.id, subject=str(args.user), role=args.role
                )
            )
            m.audit(db, "grant." + args.role, str(args.user))
        else:
            business.ai_enabled = args.action == "ai-on"
            m.audit(db, args.action, business.id)
        db.commit()
        print("Business", business.id)


if __name__ == "__main__":
    run()
