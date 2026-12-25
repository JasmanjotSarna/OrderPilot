import base64
import io

from openpyxl import Workbook, load_workbook

from api.test_tenants import tenants  # noqa: F401


def encoded(data):
    return {"content": base64.b64encode(data).decode()}


def test_import(tenants):  # noqa: F811
    c, h, b = tenants
    source = encoded(
        b"Item Code,Stock Item,MRP,Company,Rate,Purchase Rate,UOM,HSN/SAC\n001-A,Blue wire,300,X,240.50,200,coil,001\nBAD,MCB,,,abc,,,\n"
    )
    assert c.post("/imports", headers=h("op"), json=source).status_code == 403
    result = c.post("/imports", headers=h(), json=source).json()
    assert "brand" not in result["mapping"] and result["mapping"]["price"] == 4
    assert result["summary"]["error"] == 1
    payload = source | {"confirm": result["digest"]}
    assert c.post("/imports", headers=b, json=payload).status_code == 409
    saved = c.post("/imports", headers=h(), json=payload).json()
    assert (
        saved["add"] == 1
        and c.post("/imports", headers=h(), json=payload).json()["replayed"]
    )
    url = "/imports/" + saved["id"] + "/errors"
    assert c.get(url, headers=b).status_code == 404
    assert (
        load_workbook(io.BytesIO(c.get(url, headers=h()).content)).active["A2"].value
        == 3
    )
    item = c.get("/products", headers=h("read")).json()["items"][0]
    assert (
        "purchase" not in item["details"]
        and item["sku"] == "001-A"
        and item["price"] == 240.5
    )
    assert not c.get("/products", headers=b).json()["items"]
    assert c.get("/imports", headers=b).json() == []


def test_sheets(tenants):  # noqa: F811
    c, h, _ = tenants
    book = Workbook()
    sheet = book.create_sheet("Import")
    sheet.append(["SKU", "Product Name"])
    sheet.append(["007", "MCB"])
    sheet.append(["007", "Switch"])
    book.active.append(["title"])
    book.active.append(["value"])
    buf = io.BytesIO()
    book.save(buf)
    data = encoded(buf.getvalue())
    assert len(c.post("/imports", headers=h(), json=data).json()["sheets"]) == 2
    data.update(sheet="Import")
    result = c.post("/imports", headers=h(), json=data).json()
    assert result["summary"]["review"] == 2
    data.update(resolve={"2": "add", "3": "skip"})
    result = c.post("/imports", headers=h(), json=data).json()
    assert (
        c.post(
            "/imports", headers=h(), json=data | {"confirm": result["digest"]}
        ).json()["add"]
        == 1
    )


def test_queries(tenants):  # noqa: F811
    c, h, b = tenants
    oid = c.post(
        "/orders", headers=h(), json={"customer": "Exclusive", "raw": "Unknown 2 pcs"}
    ).json()
    assert c.get("/orders?q=Exclusive", headers=b).json()["items"] == []
    assert c.get(f"/orders/{oid}", headers=b).status_code == 404
    assert c.get("/dashboard", headers=b).json()["total"] == 0
    assert c.get("/dashboard", headers=h()).json()["unmatched"] == 1
    assert c.get("/orders?size=101", headers=h()).status_code == 422
    assert c.get("/orders?status=Pending", headers=h()).json()["items"][0]["items"] == 1


def test_alias_guard(tenants):  # noqa: F811
    c, h, b = tenants
    p = c.post(
        "/products", headers=h(), json={"sku": "SW", "name": "Red switch 6A"}
    ).json()
    path = f"/products/{p}/aliases"
    body = {"alias": "shop favourite", "version": 1, "confirmed": True}
    assert c.post(path, json=body, headers=b).status_code == 404
    assert c.post(path, json=body, headers=h("op")).status_code == 403
    for alias in ("switch 16A", "blue switch"):
        assert (
            c.post(path, json=body | {"alias": alias}, headers=h()).status_code == 422
        )
    assert c.post(path, json=body, headers=h()).status_code == 200
    assert c.post(path, json=body, headers=h()).status_code == 409
    for headers, expected in [(h(), p), (b, None), (h(), p)]:
        result = c.post(
            "/match", json={"source": "shop favourite"}, headers=headers
        ).json()
        assert result["product_id"] == expected
        if not expected:
            assert not result["alternatives"]
    oid = c.post("/orders", headers=h(), json={"raw": "switch 16A 3 pcs"}).json()
    data = {
        "revision": 0,
        "status": "Approved",
        "lines": [
            {"source": "switch 16A", "product_id": p, "quantity": 3, "unit": "pcs"}
        ],
    }
    assert c.put(f"/orders/{oid}", headers=h(), json=data).status_code == 422


def test_conflicting_specs():
    from api import main as m

    for a, b in [
        ("Wire 1.5 mm²", "Wire 2.5 sqmm"),
        ("Wire 1.5 mm", "Wire 1.5 sqmm"),
        ("Bulb 9W", "Bulb 12W"),
        ("MCB SP", "MCB DP"),
        ("Cable 2 core", "Cable 3 core"),
    ]:
        product = m.Product(id=1, name=b, sku="X", aliases=[a])
        assert m.electrical.conflicts(a, product)
        assert m.electrical.explain(a, [product])["product_id"] is None


def test_races(tenants):  # noqa: F811
    from concurrent.futures import ThreadPoolExecutor

    from api import main as m

    c, h, _ = tenants
    product = {"sku": "ABC", "name": "Socket"}
    key = c.post("/products", headers=h(), json=product).json()

    def update(i):
        return c.post(
            f"/products?key={key}",
            headers=h(),
            json=product | {"version": 1, "price": i},
        ).status_code

    def submit(_):
        return c.post(
            "/orders",
            headers=h() | {"Idempotency-Key": "duplicate-1234"},
            json={"raw": "ABC 2 pcs"},
        ).json()

    with ThreadPoolExecutor(
        max_workers=2 if m.engine.dialect.name == "postgresql" else 1
    ) as pool:
        assert sorted(pool.map(update, [1, 2])) == [200, 409]
        assert len(set(pool.map(submit, [1, 2]))) == 1
    assert c.get("/dashboard", headers=h()).json()["total"] == 1


def test_preview_sheet_identity(tenants):  # noqa: F811
    c, h, _ = tenants
    doc = encoded(b"SKU,Name,Aliases\nA,Socket,house part\n")
    preview = c.post("/imports", headers=h(), json=doc).json()
    commit = doc | {
        "sheet": "CSV",
        "mapping": preview["mapping"],
        "confirm": preview["digest"],
    }
    assert c.post("/imports", headers=h(), json=commit).json()["add"] == 1
    collision = encoded(b"SKU,Name,Aliases\nB,Plug,house part\n")
    assert (
        c.post("/imports", headers=h(), json=collision).json()["summary"]["error"] == 1
    )
    invalid = encoded(
        b"SKU,Name,Unit,GST %\na,=test,pcs,20\nb,Socket,foo,3\nc,Wire,coil,110\n"
    )
    assert c.post("/imports", headers=h(), json=invalid).json()["summary"]["error"] == 3
    for raw in [b"MZbinary", b"PKmalformed", b"header"]:
        assert c.post("/imports", headers=h(), json=encoded(raw)).status_code == 422
    assert c.get("/imports/template", headers=h("read")).status_code == 403
    assert c.get("/dashboard", headers=h()).headers["cache-control"] == "no-store"


def test_draft_evidence(tenants):  # noqa: F811
    c, h, _ = tenants
    key = c.post("/products", headers=h(), json={"sku": "A", "name": "Socket"}).json()
    oid = c.post("/orders", headers=h(), json={"raw": "Bhai A 2 pcs"}).json()
    path = f"/orders/{oid}"
    line = {"product_id": key, "source": "A", "quantity": 4, "unit": "pcs"}
    assert c.put(
        path, headers=h(), json={"lines": [line], "revision": 0, "status": "Pending"}
    ).is_success
    row = c.get(path, headers=h()).json()["lines"][0]
    assert row["original"] == "Bhai A 2 pcs" and row["status"] == "Exact Match"
