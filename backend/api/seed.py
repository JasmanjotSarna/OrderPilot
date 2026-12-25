import os

os.environ["ORDERPILOT_DEMO"] = "1"
from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from api.main import (
    Customer,
    Order,
    Product,
    engine,
    index_product,
    init,
    parse,
    snapshot,
)


def seed():
    if (
        engine.dialect.name != "sqlite"
        or not engine.url.database
        or not engine.url.database.endswith("demo.db")
    ):
        raise SystemExit("Refusing to seed outside demo.db")
    init()
    with Session(engine) as db:
        if any(db.scalar(select(table.id)) for table in (Product, Order, Customer)):
            raise SystemExit("Demo database already contains data")
        products = []

        def add(brand, name, unit, price, alias):
            products.append(
                Product(
                    business_id=1,
                    sku=f"{brand[:3].upper()}-{len(products) + 101}",
                    name=f"{brand} {name}",
                    unit=unit,
                    price=price,
                    brand=brand,
                    aliases=[alias],
                )
            )

        for brand, unit in [("Havells", "coil"), ("Polycab", "bundle")]:
            for size in [1, 1.5, 2.5, 4, 6]:
                for color in ["red", "black", "blue"]:
                    add(
                        brand,
                        f"{size} sqmm {color} wire",
                        unit,
                        850 * size,
                        f"{brand} {size} {color} taar",
                    )
        for amps in [6, 10, 16, 20, 32]:
            add(
                "Anchor",
                f"{amps}A switch",
                "pcs",
                45 + amps,
                f"Anchor {amps} amp wala switch",
            )
            add(
                "Schneider",
                f"{amps}A double pole MCB",
                "pcs",
                560 + amps,
                f"Schneider {amps} amp DP",
            )
            add(
                "Legrand",
                f"{amps}A single pole MCB",
                "pcs",
                240 + amps,
                f"Legrand {amps} amp SP",
            )
        for watts in [5, 7, 9, 12, 15]:
            add(
                "Philips",
                f"{watts}W LED bulb",
                "pcs",
                60 + watts * 4,
                f"Philips {watts} watt bulb",
            )
        customers = [
            Customer(business_id=1, name=n)
            for n in [
                "Mehra Electricals",
                "Surya Traders",
                "Kiran Lighting",
                "Brightline Supply",
                "Nayan Enterprises",
                "Arora Electric Co.",
                "Metro Switchgear",
                "Prakash Hardware",
                "Asha Power",
                "Lotus Distributors",
            ]
        ]
        db.add_all(products + customers)
        db.flush()
        for product in products:
            index_product(db, product)
        for i, days in enumerate(
            [26, 22, 19, 16, 13, 12, 11, 9, 8, 7, 6, 5, 5, 4, 3, 2, 2, 1, 0, 0]
        ):
            p = products[i * 7 % 50]
            raw = f"Bhai {p.aliases[0]} {i + 1} {p.unit} bhej dena"
            if i in (10, 16, 18, 19):
                raw = [
                    "MCB 10 pcs",
                    "red wire",
                    "Anchor 6A switch 4 dabbe",
                    "Bhai Havells 1.5 sqmm red wire 10 coil, Polycab 2.5 black 5 bundle, Anchor 6A switch 4 dabbe, aur 32A double pole MCB 10 pcs bhej dena.",
                ][(10, 16, 18, 19).index(i)]
            lines = parse(raw, products)
            status = (
                "Pending"
                if i >= 14 or i == 10
                else "Rejected"
                if i == 4
                else "Approved"
            )
            if status == "Approved":
                assert lines[0]["product_id"] == p.id
                lines[0]["product"] = snapshot(p)
            db.add(
                Order(
                    business_id=1,
                    customer_id=customers[i % 10].id,
                    raw=raw,
                    created=(datetime.now(UTC) - timedelta(days=days)).isoformat(),
                    status=status,
                    lines=lines,
                )
            )
        db.commit()


if __name__ == "__main__":
    seed()
