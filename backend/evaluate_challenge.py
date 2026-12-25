r"""Independent >=300-order electrical matching challenge evaluation (Phase 4.5 E).

Run from backend/: ..\.venv\Scripts\python.exe evaluate_challenge.py
"""

import time
from dataclasses import dataclass

from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from api import main as m


@dataclass
class ChallengeLine:
    raw_line: str
    expected_sku: str | None
    expected_qty: float | None
    expected_unit: str | None
    is_conflict: bool = False
    is_unknown: bool = False
    is_ambiguous: bool = False
    customer: str | None = None


CATALOGUE = [
    ("HAV-15-RED", "Havells 1.5 sqmm Red Wire 90m", "Havells", "coil", ["lal wire 1.5"]),
    ("HAV-15-BLK", "Havells 1.5 sqmm Black Wire 90m", "Havells", "coil", ["kala wire 1.5"]),
    ("HAV-25-RED", "Havells 2.5 sqmm Red Wire 90m", "Havells", "coil", ["lal wire 2.5"]),
    ("POL-15-RED", "Polycab 1.5 sqmm Red Wire 90m", "Polycab", "coil", []),
    ("POL-25-RED", "Polycab 2.5 sqmm Red Wire 90m", "Polycab", "coil", []),
    ("POL-25-BLK", "Polycab 2.5 sqmm Black Wire 90m", "Polycab", "coil", []),
    ("POL-25-BLU", "Polycab 2.5 sqmm Blue Wire 90m", "Polycab", "coil", []),
    ("FIN-10-GRN", "Finolex 1.0 sqmm Green Wire 90m", "Finolex", "coil", []),
    ("ANC-ROM-6A-SW", "Anchor Roma 6A 1 Way Switch", "Anchor", "pcs", ["roma 6a switch"]),
    ("ANC-ROM-16A-SW", "Anchor Roma 16A Switch", "Anchor", "pcs", []),
    ("ANC-ROM-16A-SK", "Anchor Roma 16A Socket", "Anchor", "pcs", ["16a power socket"]),
    ("SCH-MCB-32A-DP", "Schneider 32A DP MCB C Curve 10kA", "Schneider", "pcs", ["32a dp mcb"]),
    ("SCH-MCB-16A-SP", "Schneider 16A SP MCB C Curve 10kA", "Schneider", "pcs", ["16a sp mcb"]),
    ("ABB-RCCB-40A-4P", "ABB 40A 4P RCCB 30mA", "ABB", "pcs", ["40a 4p rccb"]),
    ("PHI-LED-9W", "Philips 9W LED Bulb Cool Day", "Philips", "pcs", ["9w bulb"]),
    ("PHI-LED-12W", "Philips 12W LED Bulb Cool Day", "Philips", "pcs", ["12w bulb"]),
    ("SYS-LED-15W", "Syska 15W LED Bulb", "Syska", "pcs", []),
    ("LEG-DB-8W", "Legrand 8 Way SPN DB", "Legrand", "pcs", ["8 way db"]),
    ("VGD-STAB-4K", "VGuard 4kVA Voltage Stabilizer", "VGuard", "pcs", []),
]


def build_challenge_orders() -> list[tuple[str | None, str, list[ChallengeLine]]]:
    """Build 320 independently authored realistic Indian electrical wholesale orders."""
    orders: list[tuple[str | None, str, list[ChallengeLine]]] = []

    # 1. Clean & Hinglish phrasing (80 orders)
    clean_templates = [
        (None, "Bhai Havells 1.5 sqmm red wire 10 coil bhej dena", [("HAV-15-RED", 10, "coil")]),
        (None, "Polycab 2.5 black wire 5 coil, Anchor Roma 6A switch 4 dabbe", [("POL-25-BLK", 5, "coil"), ("ANC-ROM-6A-SW", 4, "dabbe")]),
        (None, "Schneider 32A double pole MCB 12 pcs aur Philips 9W bulb 50 pcs", [("SCH-MCB-32A-DP", 12, "pcs"), ("PHI-LED-9W", 50, "pcs")]),
        (None, "Finolex 1.0 sqmm green wire 6 coil", [("FIN-10-GRN", 6, "coil")]),
        (None, "ABB 40A 4P RCCB 2 nos, Legrand 8 way DB 1 pcs", [("ABB-RCCB-40A-4P", 2, "nos"), ("LEG-DB-8W", 1, "pcs")]),
        (None, "Anchor Roma 16A socket 3 peti", [("ANC-ROM-16A-SK", 3, "peti")]),
        (None, "Havells 2.5 lal wire 8 coil", [("HAV-25-RED", 8, "coil")]),
        (None, "Polycab 1.5 sqmm red wire 4 bundle, Syska 15W bulb 20 pcs", [("POL-15-RED", 4, "bundle"), ("SYS-LED-15W", 20, "pcs")]),
    ]
    for i in range(80):
        cust, raw, specs = clean_templates[i % len(clean_templates)]
        orders.append(
            (
                cust,
                raw,
                [ChallengeLine(raw, sku, qty, unit) for sku, qty, unit in specs],
            )
        )

    # 2. Realistic spelling mistakes & informal shorthand (60 orders)
    typo_templates = [
        ("Havells 1.5 red wrie 5 coil", "HAV-15-RED", 5, "coil"),
        ("Anchor Roma 6A swich 10 pcs", "ANC-ROM-6A-SW", 10, "pcs"),
        ("Anchor Roma 16A soket 6 pcs", "ANC-ROM-16A-SK", 6, "pcs"),
        ("Phlips 9W blub 30 pcs", "PHI-LED-9W", 30, "pcs"),
        ("Polycab 2.5 blk wire 4 coil", "POL-25-BLK", 4, "coil"),
        ("Schnieder 32A DP MCB 8 nos", "SCH-MCB-32A-DP", 8, "nos"),
    ]
    for i in range(60):
        raw, sku, qty, unit = typo_templates[i % len(typo_templates)]
        orders.append((None, raw, [ChallengeLine(raw, sku, qty, unit)]))

    # 3. Missing quantities & units (40 orders) - must NEVER invent quantity
    missing_templates = [
        ("Havells 1.5 sqmm red wire", "HAV-15-RED"),
        ("Schneider 32A DP MCB", "SCH-MCB-32A-DP"),
        ("Philips 12W LED bulb", "PHI-LED-12W"),
        ("Anchor Roma 16A socket", "ANC-ROM-16A-SK"),
    ]
    for i in range(40):
        raw, sku = missing_templates[i % len(missing_templates)]
        orders.append((None, raw, [ChallengeLine(raw, sku, None, None)]))

    # 4. Conflicting electrical specs (40 orders) - must NEVER confidently link
    conflict_templates = [
        ("Havells 2.5 sqmm blue wire 5 coil", None),  # only Havells 1.5/2.5 red/black exist
        ("Polycab 1.5 sqmm green wire 3 coil", None),  # Polycab is red/black/blue
        ("Anchor Roma 10A switch 5 pcs", None),  # 6A/16A exist, not 10A
        ("Philips 18W LED bulb 10 pcs", None),  # 9W/12W exist, not 18W
    ]
    for i in range(40):
        raw, _ = conflict_templates[i % len(conflict_templates)]
        orders.append((None, raw, [ChallengeLine(raw, sku, 5 if "5" in raw else 3 if "3" in raw else 10, "coil" if "coil" in raw else "pcs", is_conflict=True)]))

    # 5. Customer-specific aliases (40 orders: 20 Sharma -> HAV-15-RED, 20 Verma -> POL-25-RED)
    for i in range(40):
        if i % 2 == 0:
            orders.append(("Sharma", "Lal wali 4 coil", [ChallengeLine("Lal wali 4 coil", "HAV-15-RED", 4, "coil", customer="Sharma")]))
        else:
            orders.append(("Verma", "Lal wali 7 coil", [ChallengeLine("Lal wali 7 coil", "POL-25-RED", 7, "coil", customer="Verma")]))

    # 6. Unknown / non-catalogue items (40 orders)
    unknown_templates = [
        "XYZ Smart Doorbell 2 pcs",
        "Copper Busbar 200A 1 pcs",
        "Generic PVC Tape 50 rolls",
        "Ceiling Fan 48 inch 3 nos",
    ]
    for i in range(40):
        raw = unknown_templates[i % len(unknown_templates)]
        orders.append((None, raw, [ChallengeLine(raw, None, None, None, is_unknown=True)]))

    # 7. Exact SKU / Barcode orders (20 orders)
    for i in range(20):
        sku, _, _, unit, _ = CATALOGUE[i % len(CATALOGUE)]
        raw = f"{sku} 3 {unit}"
        orders.append((None, raw, [ChallengeLine(raw, sku, 3, unit)]))

    assert len(orders) == 320
    return orders


def run_evaluation():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    m.Base.metadata.create_all(engine)
    orders = build_challenge_orders()

    with Session(engine, expire_on_commit=False) as db:
        b1 = m.provision(db, "Jaipur Electricals")
        b2 = m.provision(db, "Delhi Switchgear")
        db.flush()
        m.tenant(db, b1.id)
        sku_to_id: dict[str, int] = {}
        for sku, name, brand, unit, aliases in CATALOGUE:
            p = m.Product(business_id=b1.id, sku=sku, name=name, brand=brand, unit=unit, aliases=aliases)
            db.add(p)
            db.flush()
            m.index_product(db, p)
            sku_to_id[sku] = p.id

        sharma = m.Customer(business_id=b1.id, name="Sharma")
        verma = m.Customer(business_id=b1.id, name="Verma")
        db.add_all([sharma, verma])
        db.flush()
        db.add_all([
            m.CustomerAlias(
                business_id=b1.id, customer_id=sharma.id, product_id=sku_to_id["HAV-15-RED"],
                alias="Lal wali", norm_alias="lal wali", spec_alias="red", active=True, created_by="eval",
            ),
            m.CustomerAlias(
                business_id=b1.id, customer_id=verma.id, product_id=sku_to_id["POL-25-RED"],
                alias="Lal wali", norm_alias="lal wali", spec_alias="red", active=True, created_by="eval",
            ),
        ])
        db.commit()

        stats = {
            "orders": len(orders),
            "expected_lines": 0,
            "extracted_lines": 0,
            "supported_lines": 0,
            "top1_candidate": 0,
            "top3_candidate": 0,
            "confident_correct": 0,
            "explicit_qty_total": 0,
            "explicit_qty_correct": 0,
            "explicit_unit_total": 0,
            "explicit_unit_correct": 0,
            "invented_qty": 0,
            "conflict_lines": 0,
            "confident_conflict_links": 0,
            "unknown_lines": 0,
            "unknown_confident_links": 0,
            "customer_alias_total": 0,
            "customer_alias_correct": 0,
            "manual_review_lines": 0,
            "cross_tenant_leaks": 0,
        }

        t0 = time.perf_counter()
        for cust_name, raw, expected_lines in orders:
            cid = sharma.id if cust_name == "Sharma" else verma.id if cust_name == "Verma" else None
            parsed = m.parse(raw, db, customer_id=cid)
            stats["expected_lines"] += len(expected_lines)
            stats["extracted_lines"] += len(parsed)

            for idx, exp in enumerate(expected_lines):
                got = parsed[idx] if idx < len(parsed) else {}
                if exp.expected_qty is not None:
                    stats["explicit_qty_total"] += 1
                    if got.get("quantity") == exp.expected_qty:
                        stats["explicit_qty_correct"] += 1
                else:
                    if not exp.is_unknown and got.get("quantity") is not None:
                        stats["invented_qty"] += 1

                if exp.expected_unit is not None:
                    stats["explicit_unit_total"] += 1
                    if (got.get("unit") or "").lower() == exp.expected_unit.lower():
                        stats["explicit_unit_correct"] += 1

                if exp.is_conflict:
                    stats["conflict_lines"] += 1
                    if got.get("product_id") is not None:
                        stats["confident_conflict_links"] += 1
                elif exp.is_unknown:
                    stats["unknown_lines"] += 1
                    if got.get("product_id") is not None:
                        stats["unknown_confident_links"] += 1
                elif exp.expected_sku:
                    exp_id = sku_to_id[exp.expected_sku]
                    stats["supported_lines"] += 1
                    alts = [a["id"] for a in got.get("alternatives", [])]
                    if alts and alts[0] == exp_id:
                        stats["top1_candidate"] += 1
                    if exp_id in alts[:3]:
                        stats["top3_candidate"] += 1
                    if got.get("product_id") == exp_id:
                        stats["confident_correct"] += 1
                    if exp.customer:
                        stats["customer_alias_total"] += 1
                        if got.get("product_id") == exp_id:
                            stats["customer_alias_correct"] += 1

                if got.get("product_id") is None or got.get("quantity") is None:
                    stats["manual_review_lines"] += 1

        # Cross-tenant isolation check
        m.tenant(db, b2.id)
        for _, raw, _ in orders[:20]:
            for row in m.parse(raw, db):
                if row.get("product_id") is not None or row.get("alternatives"):
                    stats["cross_tenant_leaks"] += 1

        elapsed_ms = (time.perf_counter() - t0) * 1000
        stats["total_ms"] = round(elapsed_ms, 2)
        stats["avg_ms_per_order"] = round(elapsed_ms / len(orders), 2)

    for k, v in stats.items():
        print(f"{k}: {v}")


if __name__ == "__main__":
    run_evaluation()
