"""Phase 6: Configurable TallyPrime export mapping profiles and Sales Order XML export."""

from __future__ import annotations

import io
import re
from collections.abc import Sequence
from datetime import UTC, datetime
from typing import Annotated
from xml.sax.saxutils import escape

from fastapi import FastAPI, HTTPException, Query, Response
from openpyxl import Workbook
from pydantic import Field, StringConstraints
from sqlalchemy import JSON, String, UniqueConstraint
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Mapped
from sqlalchemy.orm import mapped_column as col

from api import main as m

Label = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]


class ExportProfile(m.Owned, m.Base):
    __tablename__ = "export_profiles"
    id: Mapped[int] = col(primary_key=True)
    name: Mapped[str] = col(String(100))
    voucher_type: Mapped[str] = col(String(60), default="Sales Order", server_default="Sales Order")
    default_ledger: Mapped[str | None] = col(String(200), default=None)
    gst_enabled: Mapped[bool] = col(default=True, server_default="1")
    unit_map: Mapped[dict[str, str]] = col(JSON, default=dict, server_default="{}")
    ledger_map: Mapped[dict[str, str]] = col(JSON, default=dict, server_default="{}")
    column_map: Mapped[dict[str, str]] = col(JSON, default=dict, server_default="{}")
    created: Mapped[str] = col(default=m.now)
    __table_args__ = (
        UniqueConstraint("business_id", "name"),
        {"sqlite_autoincrement": True},
    )


class ProfileInput(m.Input):
    name: Label
    voucher_type: Label = "Sales Order"
    default_ledger: str | None = Field(default=None, max_length=200)
    gst_enabled: bool = True
    unit_map: dict[str, str] = Field(default_factory=dict, max_length=100)
    ledger_map: dict[str, str] = Field(default_factory=dict, max_length=200)
    column_map: dict[str, str] = Field(default_factory=dict, max_length=50)


def _map_unit(unit: str | None, unit_map: dict[str, str]) -> str:
    if not unit:
        return ""
    return unit_map.get(unit.lower(), unit_map.get(unit, unit))


def _map_ledger(customer_name: str | None, profile: ExportProfile | None) -> str:
    if customer_name:
        if profile and customer_name in profile.ledger_map:
            return profile.ledger_map[customer_name]
        return customer_name
    if profile and profile.default_ledger:
        return profile.default_ledger
    return "Cash"


def _tally_date(iso_str: str) -> str:
    try:
        dt = datetime.fromisoformat(iso_str)
        return dt.astimezone(UTC).strftime("%Y%m%d")
    except ValueError:
        return datetime.now(UTC).strftime("%Y%m%d")


def build_tally_excel(
    order: m.Order,
    customer_name: str | None,
    profile: ExportProfile | None = None,
) -> bytes:
    """Build a TallyPrime-oriented voucher Excel workbook from immutable approved snapshots."""
    wb = Workbook()
    ws = wb.active
    assert ws
    ws.title = "TallyPrime Sales Order"
    vch_type = profile.voucher_type if profile else "Sales Order"
    gst_on = profile.gst_enabled if profile else True
    unit_map = profile.unit_map if profile else {}
    col_map = profile.column_map if profile else {}
    party_ledger = _map_ledger(customer_name, profile)
    ref_code = ("DEMO-" if order.demo else "") + f"OP-{order.id:04}"
    vch_date = _tally_date(order.created)

    headers = [
        "Voucher Type",
        "Voucher No",
        "Voucher Date",
        "Party Ledger Name",
        "Stock Item Name",
        "SKU",
        "Quantity",
        "UOM",
        "Rate",
        "Amount",
    ]
    if gst_on:
        headers.extend(["HSN/SAC", "GST %"])
    headers = [col_map.get(h, h) for h in headers]

    def append(values: Sequence[object]) -> None:
        ws.append(
            [
                re.sub(r"[\x00-\x08\x0b-\x0c\x0e-\x1f]", "", v)
                if isinstance(v, str)
                else v
                for v in values
            ]
        )
        for cell in ws[ws.max_row]:
            if isinstance(cell.value, str):
                cell.data_type = "s"

    append(headers)
    for row in order.lines:
        p = row["product"]
        details = p.get("details") or {}
        qty = row["quantity"]
        rate = p.get("price")
        amount = (
            round(float(qty) * float(rate), 2)
            if qty is not None and rate is not None and (not p.get("unit") or not row.get("unit") or p["unit"].lower() == row["unit"].lower())
            else None
        )
        vals: list[object] = [
            vch_type,
            ref_code,
            vch_date,
            party_ledger,
            p["name"],
            p["sku"],
            qty,
            _map_unit(row.get("unit"), unit_map),
            rate,
            amount,
        ]
        if gst_on:
            vals.extend([details.get("hsn") or details.get("hsn_sac") or "", details.get("gst") or ""])
        append(vals)

    ws.freeze_panes = "A2"
    out = io.BytesIO()
    wb.save(out)
    return out.getvalue()


def build_tally_xml(
    order: m.Order,
    customer_name: str | None,
    profile: ExportProfile | None = None,
) -> str:
    """Build TallyPrime-compatible Sales Order XML using approved snapshots only."""
    vch_type = escape(profile.voucher_type if profile else "Sales Order")
    party = escape(_map_ledger(customer_name, profile))
    unit_map = profile.unit_map if profile else {}
    vch_date = _tally_date(order.created)
    ref_code = escape(("DEMO-" if order.demo else "") + f"OP-{order.id:04}")

    entries: list[str] = []
    total_amount = 0.0
    for row in order.lines:
        p = row["product"]
        item_name = escape(str(p["name"]))
        qty = row["quantity"]
        uom = escape(_map_unit(row.get("unit"), unit_map) or "Nos")
        rate = p.get("price")
        rate_str = f"{float(rate):.2f}/{uom}" if rate is not None else ""
        amt = (
            round(float(qty) * float(rate), 2)
            if qty is not None and rate is not None
            else 0.0
        )
        total_amount += amt
        entries.append(
            f"<ALLINVENTORYENTRIES.LIST>"
            f"<STOCKITEMNAME>{item_name}</STOCKITEMNAME>"
            f"<ISDEEMEDPOSITIVE>No</ISDEEMEDPOSITIVE>"
            f"<ACTUALQTY>{qty} {uom}</ACTUALQTY>"
            f"<BILLEDQTY>{qty} {uom}</BILLEDQTY>"
            + (f"<RATE>{escape(rate_str)}</RATE>" if rate_str else "")
            + f"<AMOUNT>{amt:.2f}</AMOUNT>"
            f"</ALLINVENTORYENTRIES.LIST>"
        )

    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        "<ENVELOPE>\n"
        "  <HEADER><TALLYREQUEST>Import Data</TALLYREQUEST></HEADER>\n"
        "  <BODY><IMPORTDATA>\n"
        "    <REQUESTDESC><REPORTNAME>Vouchers</REPORTNAME></REQUESTDESC>\n"
        "    <REQUESTDATA>\n"
        '      <TALLYMESSAGE xmlns:UDF="TallyUDF">\n'
        f'        <VOUCHER VCHTYPE="{vch_type}" ACTION="Create">\n'
        f"          <DATE>{vch_date}</DATE>\n"
        f"          <VOUCHERTYPENAME>{vch_type}</VOUCHERTYPENAME>\n"
        f"          <VOUCHERNUMBER>{ref_code}</VOUCHERNUMBER>\n"
        f"          <PARTYLEDGERNAME>{party}</PARTYLEDGERNAME>\n"
        f"          <REFERENCE>{ref_code}</REFERENCE>\n"
        f"          <ALLLEDGERENTRIES.LIST>\n"
        f"            <LEDGERNAME>{party}</LEDGERNAME>\n"
        f"            <ISDEEMEDPOSITIVE>Yes</ISDEEMEDPOSITIVE>\n"
        f"            <AMOUNT>-{total_amount:.2f}</AMOUNT>\n"
        f"          </ALLLEDGERENTRIES.LIST>\n"
        f"          {''.join(entries)}\n"
        "        </VOUCHER>\n"
        "      </TALLYMESSAGE>\n"
        "    </REQUESTDATA>\n"
        "  </IMPORTDATA></BODY>\n"
        "</ENVELOPE>\n"
    )


def register(app: FastAPI) -> None:
    @app.get("/export-profiles")
    def list_profiles(db: m.DB):
        items = list(
            db.scalars(m.scoped(db, ExportProfile).order_by(ExportProfile.id))
        )
        return [
            {
                "id": p.id,
                "name": p.name,
                "voucher_type": p.voucher_type,
                "default_ledger": p.default_ledger,
                "gst_enabled": p.gst_enabled,
                "unit_map": p.unit_map,
                "ledger_map": p.ledger_map,
                "column_map": p.column_map,
            }
            for p in items
        ]

    @app.post("/export-profiles")
    def save_profile(data: ProfileInput, db: m.DB):
        m.require(db, "owner")
        p = ExportProfile(
            business_id=db.info["bid"],
            name=data.name,
            voucher_type=data.voucher_type,
            default_ledger=data.default_ledger,
            gst_enabled=data.gst_enabled,
            unit_map=data.unit_map,
            ledger_map=data.ledger_map,
            column_map=data.column_map,
        )
        db.add(p)
        try:
            db.flush()
            m.audit(db, "export_profile.create", p.id)
            db.commit()
        except IntegrityError:
            raise HTTPException(409, "Export profile name already exists") from None
        return {"id": p.id, "name": p.name}

    @app.post("/orders/{key}/tally-excel")
    def tally_excel(
        key: int,
        db: m.DB,
        profile_id: Annotated[int | None, Query(ge=1)] = None,
    ):
        o = m.record(db, m.Order, key)
        if o.status != "Approved":
            raise HTTPException(409, "Approval required")
        c = m.record(db, m.Customer, o.customer_id) if o.customer_id else None
        profile = m.record(db, ExportProfile, profile_id) if profile_id else None
        content = build_tally_excel(o, c.name if c else None, profile)
        m.audit(db, "order.export.tally_excel", f"{key}:{profile_id or 'default'}")
        db.add(m.Export(business_id=db.info["bid"], order_id=key))
        db.commit()
        return Response(
            content,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": f"attachment; filename=TALLY-OP-{key}.xlsx"},
        )

    @app.post("/orders/{key}/tally-xml")
    def tally_xml(
        key: int,
        db: m.DB,
        profile_id: Annotated[int | None, Query(ge=1)] = None,
    ):
        o = m.record(db, m.Order, key)
        if o.status != "Approved":
            raise HTTPException(409, "Approval required")
        c = m.record(db, m.Customer, o.customer_id) if o.customer_id else None
        profile = m.record(db, ExportProfile, profile_id) if profile_id else None
        xml_str = build_tally_xml(o, c.name if c else None, profile)
        m.audit(db, "order.export.tally_xml", f"{key}:{profile_id or 'default'}")
        db.add(m.Export(business_id=db.info["bid"], order_id=key))
        db.commit()
        return Response(
            xml_str.encode("utf-8"),
            media_type="application/xml",
            headers={"Content-Disposition": f"attachment; filename=TALLY-OP-{key}.xml"},
        )
