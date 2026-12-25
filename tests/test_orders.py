from uuid import uuid4

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)
url = "/api/v1/orders"


def headers(role):
    return {"X-Role": role, "X-Actor": "Test"}


def create(house="12"):
    data = {"customer": "Анна", "restaurant": "Вилка",
            "dish": "Паста", "quantity": 2,
            "street": "Ленина", "house": house}
    r = client.post(url, json=data, headers=headers("client"))
    assert r.status_code == 201
    return url + "/" + r.json()["id"]


def act(order, action, role, **data):
    return client.post(order + "/actions/" + action,
                       json=data, headers=headers(role))


def test_create():
    order = create()
    assert client.get(order).json()["status"] == "draft"
    event = client.get(order + "/history").json()[0]
    assert event["action"] == "create"
    assert event["from_status"] is None


def test_delivery():
    order = create()
    assert act(order, "submit", "client").json()["status"] == "review"
    act(order, "approve", "support")
    r = act(order, "check_food", "restaurant", food_ok=True)
    assert r.json()["status"] == "checking"
    assert act(order, "confirm", "system").status_code == 422
    act(order, "check_zone", "courier", zone_ok=True)
    act(order, "confirm", "system")
    act(order, "finish", "restaurant")
    act(order, "pick_up", "courier")
    r = act(order, "deliver", "courier")
    assert r.json()["status"] == "delivered"
    assert len(client.get(order + "/history").json()) == 9


def test_revise():
    order = create(None)
    act(order, "submit", "client")
    r = client.get(order + "/actions", headers=headers("support"))
    assert "approve" in r.json()
    assert act(order, "approve", "support").status_code == 422
    act(order, "revise", "support", comment="Уточните дом")
    act(order, "submit", "client", house="8")
    r = act(order, "approve", "support")
    assert r.json()["status"] == "checking"


def test_reject():
    order = create()
    act(order, "submit", "client")
    act(order, "approve", "support")
    act(order, "check_zone", "courier", zone_ok=False)
    act(order, "check_food", "restaurant", food_ok=True)
    assert act(order, "confirm", "system").status_code == 422
    r = act(order, "reject", "system")
    assert r.json()["status"] == "rejected"


def test_expire():
    order = create()
    r = act(order, "expire", "system")
    assert r.json()["status"] == "expired"
    assert act(order, "submit", "client").status_code == 409


def test_review_timeout():
    order = create()
    act(order, "submit", "client")
    result = act(order, "expire", "system")
    assert result.json()["status"] == "expired"


def test_errors():
    order = create()
    assert act(order, "submit", "courier").status_code == 403
    assert act(order, "deliver", "courier").status_code == 409
    assert len(client.get(order + "/history").json()) == 1
    assert client.get(url + "/" + str(uuid4())).status_code == 404
    r = client.get(url, params={"limit": 101})
    assert r.status_code == 422
    assert set(r.json()) == {"error", "detail"}


def test_list():
    create()
    params = {"restaurant": "Вилка", "status": ["draft", "review"],
              "limit": 1}
    result = client.get(url, params=params).json()
    assert result["total"] >= 1
    assert len(result["items"]) == 1
    assert result["items"][0]["restaurant"] == "Вилка"


def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok", "db": "ok"}
