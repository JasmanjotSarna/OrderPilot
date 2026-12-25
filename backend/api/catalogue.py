"""Owner-only, bounded imports with preview-bound commits."""

import base64
import csv
import hashlib
import io
import json
import re
from collections import Counter
from decimal import Decimal, InvalidOperation
from typing import Literal

from fastapi import HTTPException, Response
from openpyxl import Workbook, load_workbook
from pydantic import Field
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError

from api import main as m

HEADERS = {
    "sku": "SKU|Item Code|Part Number|Part No|Product Code",
    "name": "Product Name|Item Name|Name of Item|Stock Item|Name",
    "brand": "Brand|Make",
    "category": "Category|Group",
    "subcategory": "Subcategory|Sub Group",
    "description": "Description",
    "unit": "Unit|UOM|Unit of measurement",
    "price": "Selling Price|Rate|Sale Rate|Sale Price",
    "purchase": "Purchase Price|Purchase Rate",
    "gst": "GST %|GST Rate",
    "hsn": "HSN/SAC|HSN Code|HSN",
    "barcode": "Barcode",
    "stock": "Stock Quantity|Stock Qty",
    "minimum": "Minimum Order Quantity|MOQ",
    "aliases": "Aliases|Product Aliases",
    "specs": "Specifications|Product Specifications",
    "pack": "Pack Size",
    "active": "Active|Active Status",
}
UNITS = {
    "pc",
    "pcs",
    "piece",
    "pieces",
    "nos",
    "no",
    "pair",
    "pairs",
    "sets",
    "set",
    "coil",
    "coils",
    "roll",
    "rolls",
    "m",
    "mtr",
    "mtrs",
    "metre",
    "metres",
    "meter",
    "meters",
    "box",
    "boxes",
    "packet",
    "packets",
    "pack",
    "packs",
    "dabba",
    "dabbe",
    "peti",
    "carton",
    "cartons",
    "bundle",
    "bundles",
    "dozen",
    "kg",
    "kgs",
    "ft",
    "feet",
    "unit",
    "units",
    "bag",
    "bags",
    "lot",
    "reel",
    "reels",
    "length",
    "lengths",
    "each",
    "ea",
}
CORE = {"sku", "name", "brand", "price", "unit", "aliases", "barcode"}


class Source(m.Input):
    content: str = Field(max_length=7000000)
    sheet: str | None = None
    mapping: dict[str, int] | None = None
    mode: Literal["add", "update", "upsert", "skip", "review"] = "add"
    resolve: dict[str, Literal["skip", "update", "add"]] = Field(default_factory=dict)
    confirm: str | None = None


def bad(message):
    raise HTTPException(422, message)


def read(source):
    raw = base64.b64decode(source.content, validate=True)
    if len(raw) > m.adapters.LIMIT:
        bad("Maximum 5 MiB")
    rows = []
    used = 0

    def append(row):
        nonlocal used
        used += sum(map(len, row))
        if len(rows) > 5000 or len(row) > 64 or used > 4000000:
            bad(
                "Split this file into smaller sheets (5,000 rows and 64 columns maximum)"
            )
        rows.append(row)

    if raw.startswith(b"PK"):
        m.adapters.validate_document(m.adapters.XLSX, raw)
        book = load_workbook(io.BytesIO(raw), read_only=True, keep_links=False)
        try:
            names = book.sheetnames
            sheet = book[source.sheet or names[0]]
            sheet.reset_dimensions()
            for row in sheet.iter_rows():
                cells = []
                for cell in row:
                    v = cell.value
                    if getattr(cell, "data_type", "") in ("f", "e"):
                        bad("Remove formulas and cell errors")
                    fmt = getattr(cell, "number_format", "") or ""
                    if isinstance(v, int) and re.fullmatch("0{2,60}", fmt):
                        v = str(v).zfill(len(fmt))
                    if isinstance(v, (int, float)) and "%" in fmt:
                        v = str(Decimal(str(v)) * 100) + "%"
                    cells.append("" if v is None else str(v).strip())
                append(cells)
        finally:
            book.close()
    else:
        names = ["CSV"]
        if raw.startswith((b"MZ", b"%PDF", b"\xd0\xcf")):
            bad("Expected CSV or XLSX")
        try:
            text = raw.decode(
                "utf-16" if raw.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8-sig"
            )
        except UnicodeDecodeError:
            text = raw.decode("cp1252")
        if "\x00" in text:
            bad("Unsupported binary content")
        sep = max([",", ";", "\t"], key=text.splitlines()[0].count)
        for row in csv.reader(io.StringIO(text), delimiter=sep, strict=True):
            append([x.strip() for x in row])
    if len(rows) < 2 or not rows[0]:
        bad("Include a header and at least one product")
    return names, rows


def validate(v):
    if not v.get("sku") or not v.get("name"):
        raise ValueError("Supply SKU and product name")
    for k, value in v.items():
        if (
            len(value) > 200
            or re.search(r"[\x00-\x1f]", value)
            or value.startswith(("=", "+", "-", "@"))
        ):
            raise ValueError(
                f"{k}: remove unsafe characters or shorten to 200 characters"
            )
        if k in ("price", "purchase", "minimum", "stock", "gst"):
            raw = value.removeprefix("₹").strip()
            if k == "gst":
                raw = raw.removesuffix("%")
            if not re.fullmatch(
                r"(?:[0-9]+|[0-9]{1,3}(?:,[0-9]{2})*,[0-9]{3}|[0-9]{1,3}(?:,[0-9]{3})+)(?:\.[0-9]+)?",
                raw,
            ):
                raise ValueError(f"{k}: use a non-negative number")
            n = Decimal(raw.replace(",", ""))
            if n >= 10**10 or (k == "gst" and n > 100) or (k == "minimum" and n == 0):
                raise ValueError(f"{k}: check range")
            if k in ("price", "purchase") and n != n.quantize(Decimal(".01")):
                raise ValueError(f"{k}: maximum two decimal places")
            v[k] = str(n)
        elif k == "unit" and value.lower() not in UNITS:
            raise ValueError("Use a recognized unit such as pcs, coil, roll or metre")
        elif k == "aliases":
            v[k] = list(
                dict.fromkeys(a.strip() for a in re.split("[|;]", value) if a.strip())
            )
        elif k == "active":
            if value.lower() not in (
                "1",
                "yes",
                "true",
                "active",
                "0",
                "no",
                "false",
                "inactive",
            ):
                raise ValueError("Active must be Yes or No")
            v[k] = value.lower() in ("1", "yes", "true", "active")


def workbook(rows, name):
    book = Workbook()
    sheet = book.active
    assert sheet
    for i, values in enumerate(rows, 1):
        sheet.append(values)
        for cell in sheet[i]:
            if isinstance(cell.value, str):
                cell.data_type = "s"
    sheet.freeze_panes = "A2"
    for cell in sheet[1]:
        sheet.column_dimensions[cell.column_letter].width = 32
        if cell.column in (1, 11, 12):
            sheet.column_dimensions[cell.column_letter].number_format = "@"
    out = io.BytesIO()
    book.save(out)
    return Response(
        out.getvalue(),
        media_type=m.adapters.XLSX,
        headers={"Content-Disposition": f"attachment; filename={name}.xlsx"},
    )


def template(db: m.DB):
    m.require(db, "owner")
    return workbook([[x.split("|")[0] for x in HEADERS.values()]], "Catalogue")


def history(db: m.DB):
    m.require(db, "owner")
    stmt = m.scoped(db, m.ImportLog).order_by(m.ImportLog.created.desc()).limit(25)
    return [
        dict(id=x.id, created=x.created, **x.report["summary"])
        for x in db.scalars(stmt)
    ]


def errors(key: str, db: m.DB):
    m.require(db, "owner")
    return workbook(
        [
            ["Original row", "SKU", "Correction"],
            *m.record(db, m.ImportLog, key).report["issues"],
        ],
        "Corrections",
    )


def existing(db, skus, codes):
    products = {}
    owners = {}
    for col, keys in [
        (func.lower(m.Product.sku), list(skus)),
        (m.Product.barcode, list(codes)),
    ]:
        for i in range(0, len(keys), 300):
            for p in db.scalars(
                m.scoped(db, m.Product).where(col.in_(keys[i : i + 300]))
            ):
                products[p.sku.lower()] = p
                if p.barcode:
                    owners[p.barcode] = p.sku.lower()
    return products, owners


def commit(db, actions, key, summary, issues):
    for i in range(0, len(actions), 250):
        products = []
        for p, v in actions[i : i + 250]:
            if p is None:
                p = m.Product(
                    business_id=db.info["bid"], sku=v["sku"], aliases=[], details={}
                )
                db.add(p)
            else:
                p.version += 1
            for k, value in v.items():
                if k == "sku":
                    continue
                if k in CORE:
                    setattr(p, k, Decimal(value) if k == "price" else value)
                else:
                    p.details = p.details | {k: value}
            products.append(p)
        db.flush()
        m.reindex_batch(db, products)
    db.add(
        m.ImportLog(
            id=key,
            business_id=db.info["bid"],
            report={"summary": summary, "issues": issues},
        )
    )
    m.audit(db, "catalogue.import", key)
    db.commit()
    return summary | {"id": key}


def process(source: Source, db: m.DB):
    m.require(db, "owner")
    try:
        names, rows = read(source)
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            422,
            "Unreadable file. Use plain CSV or values-only XLSX without macros, formulas or external links.",
        ) from exc
    headers = rows[0]
    options = {
        k: [
            i
            for i, h in enumerate(headers)
            if m.norm(h) in {m.norm(v) for v in variants.split("|")}
        ]
        for k, variants in HEADERS.items()
    }
    mapping = (
        {k: idx[0] for k, idx in options.items() if len(idx) == 1}
        if source.mapping is None
        else source.mapping
    )
    if len(set(mapping.values())) != len(mapping) or any(
        k not in HEADERS or not 0 <= idx < len(headers) for k, idx in mapping.items()
    ):
        bad("Map each column only once")
    base = {
        "sheets": names,
        "headers": headers,
        "mapping": mapping,
        "fields": {k: v.split("|")[0] for k, v in HEADERS.items()},
    }
    if not {"sku", "name"} <= set(mapping):
        if source.confirm:
            bad("Map SKU and product name")
        return base | {"rows": []}
    fingerprint = hashlib.sha256(
        json.dumps(
            [
                db.info["bid"],
                source.content,
                source.sheet or names[0],
                mapping,
                source.mode,
                source.resolve,
            ],
            sort_keys=True,
        ).encode()
    ).hexdigest()
    if source.confirm:
        previous = db.scalar(
            m.scoped(db, m.ImportLog).where(m.ImportLog.id == fingerprint)
        )
        if previous:
            return previous.report["summary"] | {"id": fingerprint, "replayed": True}
    records = [
        (n, {k: row[i] for k, i in mapping.items() if i < len(row) and row[i]})
        for n, row in enumerate(rows[1:], 2)
        if any(row)
    ]
    if not records:
        bad("No non-empty product rows")
    skus = Counter(v.get("sku", "").lower() for _, v in records)
    codes = Counter(v["barcode"] for _, v in records if "barcode" in v)
    known, owners = existing(db, skus, codes)
    alias_terms = set()
    occupied: dict[str, set[str]] = {}
    for _, row in records:
        owner = row.get("sku", "").lower()
        aliases = [
            x.strip() for x in re.split("[|;]", row.get("aliases", "")) if x.strip()
        ]
        if len(aliases) > 100:
            bad("Limit aliases to 100 per product")
        for value in aliases + [row.get(k, "") for k in ("sku", "name", "barcode")]:
            if not value or len(value) > 200:
                continue
            for token in (m.norm(value), "@" + m.electrical.normalize(value)):
                occupied.setdefault(token, set()).add(owner)
                if value in aliases:
                    alias_terms.add(token)
    keys = sorted(alias_terms)
    for i in range(0, len(keys), 300):
        stmt = (
            m.scoped(db, m.Term)
            .join(
                m.Product,
                (m.Product.business_id == m.Term.business_id)
                & (m.Product.id == m.Term.product_id),
            )
            .where(m.Term.term.in_(keys[i : i + 300]))
            .with_only_columns(m.Term.term, m.Product.sku)
        )
        for token, owner_sku in db.execute(stmt):
            occupied[token].add(owner_sku.lower())
    report = []
    actions = []
    issues = []
    selected = set()
    for n, values in records:
        sku = values.get("sku", "")
        key = sku.lower()
        p = known.get(key)
        action = "update" if p else "add"
        note = ""
        diffs = {}
        choice = source.resolve.get(str(n))
        try:
            validate(values)
            combined = " ".join(
                str(values.get(k, "")) for k in ("name", "specs", "brand")
            )
            if any("/" in v for v in m.electrical.attributes(combined).values()):
                raise ValueError(
                    "Conflicting product specifications. Correct the product or specification."
                )
            for alias in values.get("aliases", []):
                if any(
                    occupied[t] - {key}
                    for t in (m.norm(alias), "@" + m.electrical.normalize(alias))
                ):
                    raise ValueError(
                        "Alias belongs to another product. Resolve the conflict first"
                    )
                candidate = m.Product(
                    name=values["name"],
                    sku=sku,
                    brand=values.get("brand", p.brand if p else None),
                    details=(p.details if p else {})
                    | {
                        k: values[k]
                        for k in ("specs", "category", "pack")
                        if k in values
                    },
                )
                if m.electrical.conflicts(alias, candidate):
                    raise ValueError("Alias conflicts with product ratings")
            code = values.get("barcode")
            if code and (codes[code] > 1 or owners.get(code, key) != key):
                raise ValueError("Duplicate barcode. Assign a unique code")
            if p:
                for k, value in values.items():
                    old = getattr(p, k) if k in CORE else p.details.get(k)
                    if (
                        k == "price"
                        and old is not None
                        and Decimal(str(old)) == Decimal(value)
                    ):
                        continue
                    if k != "sku" and old != value:
                        diffs[k] = [old, value]
            if choice == "skip":
                action = "skip"
            elif skus[key] > 1 and (choice != action or key in selected):
                note = "Duplicate SKU in file. Select one row or skip"
                action = (
                    "skip" if source.mode == "skip" or key in selected else "review"
                )
            elif p and source.mode in ("add", "skip"):
                action = "skip"
                note = "SKU exists. Use update or review to change"
            elif not p and source.mode == "update":
                action = "skip"
                note = "Unknown SKU. Use add mode"
            elif p and not diffs:
                action = "skip"
            elif (
                p
                and (
                    source.mode == "review"
                    or any(
                        k in diffs
                        for k in ("name", "specs", "brand", "pack", "unit", "aliases")
                    )
                )
                and choice != "update"
            ):
                action = "review"
                note = "Review changed identification, unit or specifications before replacing"
            if action in ("add", "update"):
                selected.add(key)
                actions.append((p, values))
        except (ValueError, InvalidOperation) as exc:
            action = "error"
            note = str(exc)
        if note:
            issues.append([n, re.sub(r"[\x00-\x1f]", "", sku[:200]), note])
        report.append(
            {
                "row": n,
                "sku": sku[:200],
                "name": values.get("name", "")[:200],
                "action": action,
                "note": note,
                "changes": diffs,
                "version": p.version if p else None,
                "values": values if action != "error" else {},
            }
        )
    counts = Counter(row["action"] for row in report)
    summary = {k: counts[k] for k in ("add", "update", "skip", "review", "error")}
    digest = hashlib.sha256(
        (fingerprint + json.dumps(report, sort_keys=True, default=str)).encode()
    ).hexdigest()
    if not source.confirm:
        return base | {"rows": report, "summary": summary, "digest": digest}
    if source.confirm != digest:
        raise HTTPException(409, "Catalogue or mapping changed. Preview again")
    if counts["review"]:
        bad("Resolve duplicates or conflicts before confirming")
    try:
        return commit(db, actions, fingerprint, summary, issues)
    except IntegrityError:
        raise HTTPException(409, "Conflict. Nothing imported. Preview again") from None


def register(app):
    app.post("/imports")(process)
    app.get("/imports")(history)
    app.get("/imports/template")(template)
    app.get("/imports/{key}/errors")(errors)
