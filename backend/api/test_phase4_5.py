"""Phase 4.5 tests: customer-specific aliases, strict versioning, and tenant isolation."""

from api.test_tenants import tenants  # noqa: F401


def test_customer_specific_aliases_and_history(tenants):  # noqa: F811
    c, h, b = tenants
    p1 = c.post(
        "/products",
        headers=h(),
        json={"sku": "HAV-15-RED", "name": "Havells 1.5 sqmm red wire", "brand": "Havells"},
    ).json()
    p2 = c.post(
        "/products",
        headers=h(),
        json={"sku": "POL-25-RED", "name": "Polycab 2.5 sqmm red wire", "brand": "Polycab"},
    ).json()

    # Create two orders to establish Customer A and Customer B
    c.post("/orders", headers=h(), json={"customer": "Sharma Electricals", "raw": "HAV-15-RED 2 coil"})
    c.post("/orders", headers=h(), json={"customer": "Verma Traders", "raw": "POL-25-RED 3 coil"})
    custs = {row["name"]: row["id"] for row in c.get("/customers", headers=h()).json()}
    cid_a = custs["Sharma Electricals"]
    cid_b = custs["Verma Traders"]

    # Negative authorization checks
    body_a = {"customer_id": cid_a, "alias": "Lal wali", "confirmed": True}
    assert c.post(f"/products/{p1}/customer-aliases", headers=h("op"), json=body_a).status_code == 403
    assert c.post(f"/products/{p1}/customer-aliases", headers=h("read"), json=body_a).status_code == 403
    assert c.post(f"/products/{p1}/customer-aliases", headers=b, json=body_a).status_code == 404
    assert c.get(f"/customers/{cid_a}/aliases", headers=b).status_code == 404

    # Spec conflict check (blue alias on red wire)
    assert (
        c.post(
            f"/products/{p1}/customer-aliases",
            headers=h(),
            json={"customer_id": cid_a, "alias": "blue wire", "confirmed": True},
        ).status_code
        == 422
    )

    # Approve "Lal wali" -> p1 for Customer A, and "Lal wali" -> p2 for Customer B
    assert c.post(f"/products/{p1}/customer-aliases", headers=h(), json=body_a).status_code == 200
    assert (
        c.post(
            f"/products/{p2}/customer-aliases",
            headers=h(),
            json={"customer_id": cid_b, "alias": "Lal wali", "confirmed": True},
        ).status_code
        == 200
    )

    # Customer A gets p1, Customer B gets p2, unknown customer or Business B does NOT match
    res_a = c.post("/match", headers=h(), json={"source": "Lal wali", "customer_id": cid_a}).json()
    res_b = c.post("/match", headers=h(), json={"source": "Lal wali", "customer_id": cid_b}).json()
    res_none = c.post("/match", headers=h(), json={"source": "Lal wali"}).json()
    res_other_biz = c.post("/match", headers=b, json={"source": "Lal wali", "customer_id": cid_a}).json()
    assert res_a["product_id"] == p1 and res_a["status"] == "Customer Alias"
    assert res_b["product_id"] == p2 and res_b["status"] == "Customer Alias"
    assert res_none["product_id"] is None
    assert res_other_biz["product_id"] is None

    # Order creation uses customer-specific alias
    oid_a = c.post(
        "/orders",
        headers=h(),
        json={"customer": "Sharma Electricals", "raw": "Lal wali 5 coil"},
    ).json()
    order_a = c.get(f"/orders/{oid_a}", headers=h()).json()
    assert order_a["lines"][0]["product_id"] == p1
    assert order_a["lines"][0]["quantity"] == 5

    # Superseding alias preserves history (active=False on old, active=True on new)
    assert (
        c.post(
            f"/products/{p2}/customer-aliases",
            headers=h(),
            json={"customer_id": cid_a, "alias": "Lal wali", "confirmed": True},
        ).status_code
        == 200
    )
    history = c.get(f"/customers/{cid_a}/aliases", headers=h("read")).json()
    assert len(history) == 2
    assert sum(1 for row in history if row["active"]) == 1
    assert sum(1 for row in history if not row["active"]) == 1


def test_strict_version_and_health(tenants, monkeypatch):  # noqa: F811
    c, h, _ = tenants
    assert c.get("/health").json() == {"ok": True}
    pid = c.post("/products", headers=h(), json={"sku": "V-1", "name": "Test Switch"}).json()
    monkeypatch.setenv("STRICT_VERSION", "1")
    assert (
        c.post(
            f"/products?key={pid}",
            headers=h(),
            json={"sku": "V-1", "name": "Test Switch", "price": 10},
        ).status_code
        == 422
    )
    assert (
        c.post(
            f"/products?key={pid}",
            headers=h(),
            json={"sku": "V-1", "name": "Test Switch", "price": 10, "version": 1},
        ).status_code
        == 200
    )
