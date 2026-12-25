from io import BytesIO

import pytest
from fastapi.testclient import TestClient
from openpyxl import load_workbook
from sqlalchemy import create_engine
from sqlalchemy.pool import StaticPool

from api import main as m


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(
        m,
        "engine",
        create_engine(
            "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
        ),
    )
    with TestClient(m.app) as c:
        yield c


def test_flow(client):
    c = client
    item = {"name": "=danger", "sku": "W1", "unit": "pcs", "aliases": ["laal taar"]}
    assert c.post("/products", json=item).json() == 1
    assert c.post("/products", json=item).status_code == 409
    assert (
        c.post(
            "/orders",
            json={"raw": "Bhai laal taar 4 pcs bhej dena", "customer": "=1+2"},
        ).json()
        == 1
    )
    line = c.get("/state").json()["orders"][0]["lines"][0]
    assert line["product_id"] == 1 and line["quantity"] == 4
    url = "/orders/1"
    assert c.post(url + "/excel").status_code == 409
    data = {
        "status": "Approved",
        "revision": 0,
        "lines": [
            {"product_id": None, "source": "laal taar", "quantity": 4, "unit": "pcs"}
        ],
    }
    assert c.put(url, json=data).status_code == 422
    data["lines"][0]["product_id"] = 1
    assert c.put(url, json=data).is_success
    assert c.put(url, json=data).status_code == 409
    assert c.delete("/products/1").is_success
    sheet = load_workbook(BytesIO(c.post(url + "/excel").content)).active
    assert (
        sheet
        and sheet["D2"].value == "=danger"
        and sheet["D2"].data_type == sheet["B2"].data_type == "s"
    )
    assert len(c.get("/state").json()["orders"][0]["exports"]) == 1


def test_missing(client):
    c = client
    assert c.post("/orders", json={"raw": "  "}).status_code == 422
    c.post("/orders", json={"raw": "32A double pole MCB"})
    line = c.get("/state").json()["orders"][0]["lines"][0]
    assert line["quantity"] == line["unit"] == line["product_id"] == None
    assert (
        c.post(
            "/orders", json={"raw": "abc"}, headers={"origin": "https://example.com"}
        ).status_code
        == 403
    )


def test_matching():
    a = m.Product(id=1, sku="sku1", name="Wire", aliases=["taar"])
    b = m.Product(id=2, sku="Wire", name="Other", aliases=["taar"])
    assert m.match("wire", [a, b])[0] == b
    assert m.match("taar", [a, b]) == (None, "Ambiguous")
    assert m.parse("Wirre 5 pcs", [a])[0]["product_id"] is None


def test_review_revision_and_rejection(client):
    client.post("/orders", json={"raw": "Bhai wire 4 coil, aur MCB bhej dena."})
    lines = client.get("/state").json()["orders"][0]["lines"]
    assert len(lines) == 2 and lines[1]["unit"] is None
    payload = {
        "lines": [
            {"source": "wire", "product_id": None, "quantity": 2, "unit": "coil"}
        ],
        "revision": 0,
        "status": "Pending",
    }
    assert client.put("/orders/1", json=payload).is_success
    assert client.put("/orders/1", json=payload).status_code == 409
    payload.update(status="Rejected", revision=1)
    assert client.put("/orders/1", json=payload).is_success
    assert client.post("/orders/1/excel").status_code == 409


def test_changed_product(client):
    item = {"sku": "SW", "name": "Switch", "price": 2.50}
    client.post("/products", json=item)
    client.post("/orders", json={"raw": "SW 3 pcs"})
    old = client.get("/state").json()["products"][0]
    assert client.post("/products?key=1", json=item | {"price": 4}).is_success
    line = {
        "source": "SW",
        "product_id": 1,
        "quantity": 3,
        "unit": "pcs",
        "expected": old,
    }
    assert (
        client.put(
            "/orders/1", json={"lines": [line], "status": "Approved", "revision": 0}
        ).status_code
        == 409
    )
