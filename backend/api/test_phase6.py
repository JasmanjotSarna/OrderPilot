"""Phase 6 tests: TallyPrime export profiles, Tally Excel, and Sales Order XML."""

from io import BytesIO
from xml.etree import ElementTree

from openpyxl import load_workbook

from api.test_tenants import tenants  # noqa: F401


def test_tally_export_profiles_and_xml(tenants):  # noqa: F811
    c, h, b = tenants
    pid = c.post(
        "/products",
        headers=h(),
        json={"sku": "HAV-15-RED", "name": "Havells 1.5 sqmm Red Wire", "unit": "coil", "price": 1250.0},
    ).json()
    oid = c.post(
        "/orders",
        headers=h(),
        json={"customer": "Sharma Electricals", "raw": "HAV-15-RED 4 coil"},
    ).json()

    # Unapproved order cannot be exported
    assert c.post(f"/orders/{oid}/tally-excel", headers=h()).status_code == 409
    assert c.post(f"/orders/{oid}/tally-xml", headers=h()).status_code == 409

    # Approve order
    assert (
        c.put(
            f"/orders/{oid}",
            headers=h(),
            json={
                "status": "Approved",
                "revision": 0,
                "lines": [
                    {"source": "HAV-15-RED", "product_id": pid, "quantity": 4, "unit": "coil"}
                ],
            },
        ).status_code
        == 200
    )

    # Profile negative authorization & tenant isolation
    profile_payload = {
        "name": "TallyPrime Jaipur",
        "voucher_type": "Sales Order",
        "default_ledger": "Cash Sales",
        "gst_enabled": True,
        "unit_map": {"coil": "COIL"},
        "ledger_map": {"Sharma Electricals": "Sharma Electricals - Jaipur"},
    }
    assert c.post("/export-profiles", headers=h("op"), json=profile_payload).status_code == 403
    assert c.post("/export-profiles", headers=h("read"), json=profile_payload).status_code == 403
    prof_id = c.post("/export-profiles", headers=h(), json=profile_payload).json()["id"]
    assert c.post("/export-profiles", headers=h(), json=profile_payload).status_code == 409

    # Tenant B cannot see profile or export Tenant A's order
    assert c.get("/export-profiles", headers=b).json() == []
    assert c.post(f"/orders/{oid}/tally-excel?profile_id={prof_id}", headers=b).status_code == 404
    assert c.post(f"/orders/{oid}/tally-xml?profile_id={prof_id}", headers=b).status_code == 404

    # Export Tally Excel
    r_xlsx = c.post(f"/orders/{oid}/tally-excel?profile_id={prof_id}", headers=h())
    assert r_xlsx.status_code == 200
    wb = load_workbook(BytesIO(r_xlsx.content))
    ws = wb.active
    assert ws is not None
    assert ws["D2"].value == "Sharma Electricals - Jaipur"
    assert ws["G2"].value == 4
    assert ws["H2"].value == "COIL"
    assert ws["J2"].value == 5000.0

    # Export Tally XML & validate well-formed XML
    r_xml = c.post(f"/orders/{oid}/tally-xml?profile_id={prof_id}", headers=h())
    assert r_xml.status_code == 200
    root = ElementTree.fromstring(r_xml.content)
    assert root.tag == "ENVELOPE"
    party = root.find(".//PARTYLEDGERNAME")
    assert party is not None and party.text == "Sharma Electricals - Jaipur"
    actual_qty = root.find(".//ACTUALQTY")
    assert actual_qty is not None and actual_qty.text == "4.0 COIL"
