from database.connection import get_db_connection
from database.order_items import get_order_items_by_order_id
from database.orders import (
    get_order_row_by_id,
    update_order_status,
)
from database.shop_items import decrease_stock_quantity, get_shop_item_by_id


def complete_shop_order(order_id):
    conn = get_db_connection()

    try:
        order = get_order_row_by_id(conn, order_id)

        if order is None:
            raise ValueError("Заказ не найден")

        if order["status"] != "confirmed":
            raise ValueError("Недопустимый статус заказа")

        order_items = get_order_items_by_order_id(conn, order_id)

        for order_item in order_items:
            shop_item = get_shop_item_by_id(conn, order_item["shop_item_id"])

            if shop_item is None:
                raise ValueError("Товар не найден")

            if shop_item["stock_quantity"] < order_item["quantity"]:
                raise ValueError("Недостаточно товара на складе")

            if not decrease_stock_quantity(
                conn,
                shop_item["id"],
                order_item["quantity"],
            ):
                raise ValueError("Не удалось уменьшить остаток товара")

        if not update_order_status(
            conn,
            order_id,
            "completed",
            expected_status="confirmed",
        ):
            raise ValueError("Не удалось обновить статус заказа")

        conn.commit()

    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
