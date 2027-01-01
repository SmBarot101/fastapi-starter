"""The items endpoints, tested the way a client uses them."""

from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app

ITEMS = "/api/v1/items"


def create_item(client: TestClient, **fields: Any) -> dict[str, Any]:
    """Create an item through the API. Pass only the fields that matter."""
    response = client.post(ITEMS, json={"name": "Lamp", "price": "9.99"} | fields)
    assert response.status_code == 201
    item: dict[str, Any] = response.json()
    return item


# Create


def test_create_returns_the_item_and_its_location(client: TestClient) -> None:
    response = client.post(
        ITEMS,
        json={
            "name": "  Desk lamp ",
            "description": "Warm light",
            "price": "19.5",
            "in_stock": False,
        },
    )

    assert response.status_code == 201
    item = response.json()
    assert response.headers["Location"] == f"{ITEMS}/{item['id']}"
    assert client.get(response.headers["Location"]).json() == item
    assert item["name"] == "Desk lamp"
    assert item["description"] == "Warm light"
    assert item["price"] == "19.50"
    assert item["in_stock"] is False
    assert item["created_at"] == item["updated_at"]
    assert datetime.fromisoformat(item["created_at"]).tzinfo == UTC


def test_create_fills_in_defaults(client: TestClient) -> None:
    item = create_item(client)

    assert item["description"] is None
    assert item["in_stock"] is True


@pytest.mark.parametrize(
    ("fields", "bad_field"),
    [
        ({"name": "   "}, "body.name"),
        ({"name": "x" * 101}, "body.name"),
        ({"name": None}, "body.name"),
        ({"description": "x" * 501}, "body.description"),
        ({"price": "0"}, "body.price"),
        ({"price": "-1"}, "body.price"),
        ({"price": "9.999"}, "body.price"),
        ({"price": "1e30"}, "body.price"),
        ({"price": "NaN"}, "body.price"),
        ({"color": "red"}, "body.color"),
    ],
)
def test_create_rejects_bad_fields(
    client: TestClient, fields: dict[str, Any], bad_field: str
) -> None:
    response = client.post(ITEMS, json={"name": "Lamp", "price": "9.99"} | fields)

    assert response.status_code == 422
    error = response.json()["error"]
    assert error["code"] == "validation_error"
    assert [detail["field"] for detail in error["details"]] == [bad_field]


def test_create_accepts_the_longest_values(client: TestClient) -> None:
    item = create_item(
        client, name="x" * 100, description="y" * 500, price="9999999999.99"
    )

    assert item["price"] == "9999999999.99"


def test_create_rejects_a_duplicate_name_ignoring_case(client: TestClient) -> None:
    create_item(client, name="Lamp")

    response = client.post(ITEMS, json={"name": " LAMP ", "price": "5"})

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "item_name_taken"
    assert client.get(ITEMS).json()["total"] == 1


# List


def test_list_is_empty_at_first(client: TestClient) -> None:
    response = client.get(ITEMS)

    assert response.status_code == 200
    assert response.json() == {"items": [], "total": 0, "limit": 20, "offset": 0}


def test_list_returns_pages_in_order_of_creation(client: TestClient) -> None:
    for number in range(5):
        create_item(client, name=f"Item {number}")

    page = client.get(ITEMS, params={"limit": 2, "offset": 2}).json()
    last_page = client.get(ITEMS, params={"limit": 2, "offset": 4}).json()
    past_the_end = client.get(ITEMS, params={"offset": 50}).json()

    assert [item["name"] for item in page["items"]] == ["Item 2", "Item 3"]
    assert (page["total"], page["limit"], page["offset"]) == (5, 2, 2)
    assert [item["name"] for item in last_page["items"]] == ["Item 4"]
    assert (past_the_end["items"], past_the_end["total"]) == ([], 5)


def test_list_returns_20_items_by_default(client: TestClient) -> None:
    for number in range(21):
        create_item(client, name=f"Item {number}")

    page = client.get(ITEMS).json()

    assert (len(page["items"]), page["total"]) == (20, 21)


@pytest.mark.parametrize("limit", [1, 100])
def test_list_accepts_the_smallest_and_largest_limit(
    client: TestClient, limit: int
) -> None:
    assert client.get(ITEMS, params={"limit": limit}).json()["limit"] == limit


@pytest.mark.parametrize("params", [{"limit": 0}, {"limit": 101}, {"offset": -1}])
def test_list_rejects_numbers_out_of_range(
    client: TestClient, params: dict[str, int]
) -> None:
    response = client.get(ITEMS, params=params)

    assert response.status_code == 422
    [detail] = response.json()["error"]["details"]
    assert detail["field"] == f"query.{next(iter(params))}"


def test_search_matches_part_of_the_name_ignoring_case(client: TestClient) -> None:
    for name in ["Desk lamp", "Chair", "LAMP shade"]:
        create_item(client, name=name)

    page = client.get(ITEMS, params={"search": "lamp", "limit": 1}).json()

    assert [item["name"] for item in page["items"]] == ["Desk lamp"]
    assert page["total"] == 2


# Update


def test_patch_changes_only_the_fields_sent(client: TestClient) -> None:
    item = create_item(client, description="Warm light")

    response = client.patch(f"{ITEMS}/{item['id']}", json={"price": "5"})

    assert response.status_code == 200
    updated = response.json()
    assert datetime.fromisoformat(updated["updated_at"]) > datetime.fromisoformat(
        item["updated_at"]
    )
    assert updated == item | {"price": "5.00", "updated_at": updated["updated_at"]}
    assert client.get(f"{ITEMS}/{item['id']}").json() == updated


def test_patch_with_null_clears_the_description(client: TestClient) -> None:
    item = create_item(client, description="Warm light")

    response = client.patch(f"{ITEMS}/{item['id']}", json={"description": None})

    assert response.status_code == 200
    assert response.json()["description"] is None


@pytest.mark.parametrize("field", ["name", "price", "in_stock"])
def test_patch_rejects_null_for_other_fields(client: TestClient, field: str) -> None:
    item = create_item(client)

    response = client.patch(f"{ITEMS}/{item['id']}", json={field: None})

    assert response.status_code == 422
    [detail] = response.json()["error"]["details"]
    assert detail["field"] == f"body.{field}"
    assert client.get(f"{ITEMS}/{item['id']}").json() == item


@pytest.mark.parametrize("field", ["id", "created_at", "color"])
def test_patch_rejects_unknown_and_read_only_fields(
    client: TestClient, field: str
) -> None:
    item = create_item(client)

    response = client.patch(f"{ITEMS}/{item['id']}", json={field: "x"})

    assert response.status_code == 422


def test_empty_patch_changes_nothing(client: TestClient) -> None:
    item = create_item(client)

    response = client.patch(f"{ITEMS}/{item['id']}", json={})

    assert response.status_code == 200
    assert response.json() == item


def test_patch_rejects_the_name_of_another_item(client: TestClient) -> None:
    create_item(client, name="Lamp")
    chair = create_item(client, name="Chair")

    response = client.patch(f"{ITEMS}/{chair['id']}", json={"name": "lamp"})

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "item_name_taken"
    assert client.get(f"{ITEMS}/{chair['id']}").json() == chair


def test_patch_may_change_the_case_of_its_own_name(client: TestClient) -> None:
    item = create_item(client, name="Lamp")

    response = client.patch(f"{ITEMS}/{item['id']}", json={"name": "LAMP"})

    assert response.status_code == 200
    assert response.json()["name"] == "LAMP"


# Delete


def test_delete_removes_the_item_and_frees_its_name(client: TestClient) -> None:
    item = create_item(client, name="Lamp")

    response = client.delete(f"{ITEMS}/{item['id']}")

    assert response.status_code == 204
    assert response.content == b""
    assert client.get(f"{ITEMS}/{item['id']}").status_code == 404
    create_item(client, name="Lamp")


# Errors shared by all endpoints that take an ID


@pytest.mark.parametrize("method", ["GET", "PATCH", "DELETE"])
def test_unknown_id_returns_404(client: TestClient, method: str) -> None:
    body = {"price": "5"} if method == "PATCH" else None

    response = client.request(method, f"{ITEMS}/{uuid4()}", json=body)

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "item_not_found"


@pytest.mark.parametrize("method", ["GET", "PATCH", "DELETE"])
def test_malformed_id_returns_422(client: TestClient, method: str) -> None:
    body = {"price": "5"} if method == "PATCH" else None

    response = client.request(method, f"{ITEMS}/not-a-uuid", json=body)

    assert response.status_code == 422


def test_every_app_has_its_own_items(client: TestClient, settings: Settings) -> None:
    create_item(client)

    with TestClient(create_app(settings)) as other_client:
        assert other_client.get(ITEMS).json()["total"] == 0
