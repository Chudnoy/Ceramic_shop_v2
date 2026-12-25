import pytest

from database.orders import get_order_row_by_id
from database.shop_items import (
    get_reserved_quantity_for_shop_item,
    get_shop_item_by_id,
)
from services.shop_order_service import complete_shop_order
from tests.shop_test_helpers import (
    create_test_order,
    create_test_order_item,
    create_test_shop_item,
)


def test_complete_shop_order_updates_stock_and_releases_reservation(
    empty_db, db_connection
):
    conn = db_connection()

    create_test_shop_item(conn, inventory_type="stock", stock_quantity=10)
    create_test_order(conn, order_id="order-1", status="confirmed")
    create_test_order(conn, order_id="order-2", status="confirmed")
    create_test_order_item(conn, order_id="order-1", shop_item_id="shop-1", quantity=2)
    create_test_order_item(conn, order_id="order-2", shop_item_id="shop-1", quantity=3)

    conn.commit()
    conn.close()

    is_completed, error_message = complete_shop_order("order-1")

    assert is_completed is True
    assert error_message == ""

    conn = db_connection()

    try:
        first_order_row = get_order_row_by_id(conn, "order-1")
        second_order_row = get_order_row_by_id(conn, "order-2")
        stock_quantity = get_shop_item_by_id(conn, "shop-1")["stock_quantity"]
        reserved_quantity = get_reserved_quantity_for_shop_item(
            conn, shop_item_id="shop-1"
        )
    finally:
        conn.close()

    assert first_order_row["status"] == "completed"
    assert second_order_row["status"] == "confirmed"
    assert stock_quantity == 8
    assert reserved_quantity == 3
    assert stock_quantity - reserved_quantity == 5


def test_complete_shop_order_handles_duplicate_shop_items(empty_db, db_connection):
    conn = db_connection()

    try:
        create_test_shop_item(conn, inventory_type="stock", stock_quantity=5)
        create_test_order(conn, order_id="order-1", status="confirmed")
        create_test_order_item(
            conn, order_id="order-1", shop_item_id="shop-1", quantity=2
        )
        create_test_order_item(
            conn, order_id="order-1", shop_item_id="shop-1", quantity=3
        )

        conn.commit()
    finally:
        conn.close()

    is_completed, error_message = complete_shop_order("order-1")

    assert is_completed is True
    assert error_message == ""

    conn = db_connection()

    try:
        order_row = get_order_row_by_id(conn, "order-1")
        stock_quantity = get_shop_item_by_id(conn, "shop-1")["stock_quantity"]
        reserved_quantity = get_reserved_quantity_for_shop_item(conn, "shop-1")
    finally:
        conn.close()

    assert order_row["status"] == "completed"
    assert stock_quantity == 0
    assert reserved_quantity == 0


def test_complete_shop_order_handles_multiple_shop_items(empty_db, db_connection):
    conn = db_connection()

    try:
        create_test_shop_item(
            conn, shop_item_id="shop-1", inventory_type="stock", stock_quantity=10
        )
        create_test_shop_item(
            conn, shop_item_id="shop-2", inventory_type="unique", stock_quantity=1
        )
        create_test_shop_item(
            conn, shop_item_id="shop-3", inventory_type="stock", stock_quantity=7
        )
        create_test_order(conn, order_id="order-1", status="confirmed")
        create_test_order_item(
            conn, order_id="order-1", shop_item_id="shop-1", quantity=3
        )
        create_test_order_item(
            conn, order_id="order-1", shop_item_id="shop-2", quantity=1
        )

        conn.commit()
    finally:
        conn.close()

    is_completed, error_message = complete_shop_order("order-1")

    assert is_completed is True
    assert error_message == ""

    conn = db_connection()

    try:
        order_row = get_order_row_by_id(conn, "order-1")

        first_item_stock_quantity = get_shop_item_by_id(conn, "shop-1")[
            "stock_quantity"
        ]
        second_item_stock_quantity = get_shop_item_by_id(conn, "shop-2")[
            "stock_quantity"
        ]
        third_item_stock_quantity = get_shop_item_by_id(conn, "shop-3")[
            "stock_quantity"
        ]

        first_item_reserved_quantity = get_reserved_quantity_for_shop_item(
            conn, "shop-1"
        )
        second_item_reserved_quantity = get_reserved_quantity_for_shop_item(
            conn, "shop-2"
        )
        third_item_reserved_quantity = get_reserved_quantity_for_shop_item(
            conn, "shop-3"
        )
    finally:
        conn.close()

    assert order_row["status"] == "completed"
    assert first_item_stock_quantity == 7
    assert second_item_stock_quantity == 0
    assert third_item_stock_quantity == 7
    assert first_item_reserved_quantity == 0
    assert second_item_reserved_quantity == 0
    assert third_item_reserved_quantity == 0


@pytest.mark.parametrize(
  "status, expected_reserved",
  [
    ("new", 2),
    ("completed", 0),
    ("canceled", 0)
  ],
)
def test_complete_shop_order_rejects_invalid_status(empty_db, db_connection, status, expected_reserved):
  conn = db_connection()

  try:
    create_test_shop_item(conn, inventory_type="stock", shop_item_id="shop-1", stock_quantity=5)
    create_test_order(conn, order_id="order-1", status=status)
    create_test_order_item(conn, order_id="order-1", shop_item_id="shop-1", quantity=2)

    conn.commit()
  finally:
    conn.close()

  is_completed, error_message = complete_shop_order("order-1")

  assert is_completed is False
  assert error_message == "Недопустимый статус заказа"

  conn = db_connection()

  try:
    order_row = get_order_row_by_id(conn, "order-1")
    stock_quantity = get_shop_item_by_id(conn, "shop-1")["stock_quantity"]
    reserved_quantity = get_reserved_quantity_for_shop_item(conn, "shop-1")
  finally:
    conn.close()

  assert order_row["status"] == status
  assert stock_quantity == 5
  assert reserved_quantity == expected_reserved


def test_complete_shop_order_rejects_missing_order(empty_db):
  is_completed, error_message = complete_shop_order("invalid")

  assert is_completed is False
  assert error_message == "Заказ не найден"


def test_complete_shop_order_rejects_empty_order(empty_db, db_connection):
  conn = db_connection()

  try:
    create_test_order(conn, order_id="order-1", status="confirmed")

    conn.commit()
  finally:
    conn.close()

  is_completed, error_message = complete_shop_order("order-1")

  conn = db_connection()

  try:
    order_row = get_order_row_by_id(conn, "order-1")
  finally:
    conn.close()

  assert is_completed is False
  assert error_message == "Позиции в заказе отсутствуют"
  assert order_row["status"] == "confirmed"