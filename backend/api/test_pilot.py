"""Tests for Pilot context-aware assistant: DB-backed answers, Hinglish, and strict tenant isolation."""

from api.test_tenants import tenants  # noqa: F401


def test_pilot_assistant_and_tenant_isolation(tenants):  # noqa: F811
    c, h, b = tenants
    c.post(
        "/products",
        headers=h(),
        json={"sku": "HAV-15", "name": "Havells 1.5 Wire"},
    )
    oid = c.post(
        "/orders",
        headers=h(),
        json={"customer": "Gupta Electricals", "raw": "32A MCB 10"},
    ).json()

    # Pending briefing in Hinglish
    res_pending = c.post("/pilot/ask", headers=h(), json={"query": "Aaj kitne order aaye?"}).json()
    assert res_pending["facts"]["pending"] == 1
    assert res_pending["mode"] == "deterministic"
    assert any(a["type"] == "open_order" and a["order_id"] == oid for a in res_pending["actions"])

    # Customer last order lookup
    res_cust = c.post("/pilot/ask", headers=h(), json={"query": "Gupta ka last order"}).json()
    assert f"OP-{oid:04}" in res_cust["answer"]

    # Missing price/unit check
    res_cat = c.post("/pilot/ask", headers=h(), json={"query": "Products without prices"}).json()
    assert res_cat["facts"]["missing_price"] == 1
    assert res_cat["facts"]["missing_unit"] == 1

    # Order context review assistance
    res_ord = c.post("/pilot/ask", headers=h(), json={"query": "check this order", "order_id": oid}).json()
    assert res_ord["facts"]["unmatched"] == 1
    assert any(a["type"] == "clarify" for a in res_ord["actions"])

    # Multi-turn follow-up on pending_orders
    assert res_pending.get("intent") == "pending_orders"
    res_follow = c.post(
        "/pilot/ask",
        headers=h(),
        json={"query": "Only Gupta's", "last_intent": res_pending["intent"]},
    ).json()
    assert res_follow["facts"]["pending"] == 1
    assert "Gupta Electricals" in res_follow["answer"]

    # Public Pilot knowledge base (no auth required, zero business data leakage)
    pub = c.post("/pilot/public", json={"query": "Can I use my existing Excel catalogue?"})
    assert pub.status_code == 200
    assert "Excel" in pub.json()["answer"]
    assert "Gupta" not in pub.json()["answer"]

    # Tenant isolation: Business B cannot see Business A's counts, customer, or order
    res_b = c.post("/pilot/ask", headers=b, json={"query": "Gupta ka last order"}).json()
    assert f"OP-{oid:04}" not in res_b["answer"]
    assert c.post("/pilot/ask", headers=b, json={"query": "check this order", "order_id": oid}).status_code == 404
