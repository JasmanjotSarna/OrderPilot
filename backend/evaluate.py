"""Offline, fixed gold labels. Run from backend."""

import json
import sys
from collections import Counter
from time import perf_counter

from openpyxl import Workbook
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from api import main as m


def products(side):
    families = [
        "Red wire 1.5 sqmm",
        "Switch 6A",
        "MCB 16A DP",
        "LED bulb 9W",
        "Cable 3 core",
        "Socket 16A",
        "RCCB 40A",
        "LED panel 12W",
        "Distribution board 4P",
        "Conduit 20mm",
        "Modular plate",
        "Copper holder",
    ]
    for i in range(600):
        aliases = []
        if i in (0, 1):
            aliases.append("regular fitting")
        if i == side:
            aliases.append("counter special")
        yield m.Product(
            sku=f"EL-{i:03}",
            name=f"{families[i % 12]} model Z{i}",
            aliases=aliases,
            barcode=str(9100000 + i),
            price=25 + i,
        )


def fixture(side, held):
    for i in range(60):
        j = (i * 7 + side * 3 + (121 if held else 0)) % 300
        unit = [
            "coil",
            "pcs",
            "dabbe",
            "roll",
            "meter",
            "peti",
            "carton",
            "bundle",
            "dozen",
            "packet",
        ][i % 10]
        label = f"EL-{j:03}" if i % 2 else str(9100000 + j)
        first = (label, j, 2.5, unit, {})
        second = [
            (
                "laal taar 1.5 sq mm model Z0",
                0,
                3,
                "coil",
                {"colour": "red", "area": "1.5"},
            ),
            ("switch 6 amp model Z1", 1, None, None, {"current": "6"}),
            (
                "MCB 16A double pole model Z2",
                2,
                1,
                "pcs",
                {"current": "16", "poles": "2"},
            ),
            ("LED bulb 9 watt model Z3", 3, 5, "piece", {"power": "9"}),
            ("Cable 3 core model Z4", 4, 6, "meter", {"cores": "3"}),
        ][i % 5]
        third = [
            ("counter special", side, 2, "pcs", {}),
            ("regular fitting", "ambiguous", 1, "pcs", {}),
            ("xyz garden rake", "unknown", None, None, {}),
            ("switch 16A model Z1", "conflict", 4, "pcs", {"current": "16"}),
            ("Swtich 6A model Z1", 1, 5, "pcs", {"current": "6"}),
            (label, j, 2.5, unit, {}),
        ][i % 6]
        gold = [first, second, third]
        parts = [s + (f" {q} {u}" if q else "") for s, _, q, u, _ in gold]
        joiner = [" aur ", ", ", "; ", "\n"][i % 4]
        yield (
            ("Bhai " if held else "Please ")
            + joiner.join(parts)
            + (" chahiye" if held else " bhej dena"),
            gold,
        )


def score(db, held, businesses):
    counts = Counter({"wrong": 0, "invented": 0, "leak": 0, "unsafe": 0})
    elapsed = []
    for side, (bid, ids) in enumerate(businesses):
        m.tenant(db, bid)
        for raw, gold in fixture(side, held):
            start = perf_counter()
            rows = m.parse(raw, db)
            elapsed.append((perf_counter() - start) * 1000)
            for row, (_, index, q, u, spec) in zip(rows, gold, strict=True):
                counts["lines"] += 1
                actual = row["product_id"]
                choices = [v["id"] for v in row["alternatives"]]
                counts["leak"] += int(
                    any(
                        pid not in ids for pid in choices + ([actual] if actual else [])
                    )
                )
                counts["manual"] += int(not actual)
                counts["wrong"] += int(
                    bool(actual)
                    and (not isinstance(index, int) or actual != ids[index])
                )
                if isinstance(index, int):
                    counts["supported"] += 1
                    counts["linked"] += int(actual == ids[index])
                    counts["top1"] += int(choices[:1] == [ids[index]])
                    counts["top3"] += int(ids[index] in choices)
                else:
                    counts[index] += 1
                    if index == "conflict":
                        counts["unsafe"] += int(bool(actual))
                    else:
                        counts[index + "_ok"] += int(
                            row["status"]
                            == {
                                "ambiguous": "Ambiguous",
                                "unknown": "Product Not Found",
                            }[index]
                        )
                if q:
                    counts["explicit"] += 1
                    counts["quantity"] += int(row["quantity"] == q)
                    counts["unit"] += int(row["unit"] == u)
                else:
                    counts["invented"] += int(row["quantity"] is not None)
                for k, v in spec.items():
                    counts["spec"] += 1
                    counts["correct_spec"] += int(row["attributes"].get(k) == v)
        db.commit()
    return dict(
        counts,
        messages=len(elapsed),
        mean_ms=round(sum(elapsed) / len(elapsed), 2),
        p95_ms=round(sorted(elapsed)[113], 2),
    )


if __name__ == "__main__":
    if len(sys.argv) > 1:
        book = Workbook()
        assert book.active
        book.active.append(["SKU", "Product Name", "Selling Price", "Barcode"])
        for p in list(products(0))[:500]:
            row = [p.sku, p.name, p.price, p.barcode]
            book.active.append(row)
            if p.sku == "EL-000":
                book.active.append(row[:3])
        book.save(sys.argv[1])
    m.engine = create_engine("sqlite://")
    m.init()
    with Session(m.engine) as db:
        businesses = []
        for side in range(2):
            bid = m.provision(db, "Synthetic " + str(side)).id
            m.tenant(db, bid)
            items = list(products(side))
            for item in items:
                item.business_id = bid
            db.add_all(items)
            db.flush()
            m.reindex_batch(db, items)
            businesses.append((bid, [p.id for p in items]))
            db.commit()
        print(
            json.dumps(
                {
                    "development": score(db, False, businesses),
                    "held": score(db, True, businesses),
                }
            )
        )
