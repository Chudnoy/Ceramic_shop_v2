from database.connection import get_db_connection
from database.order_items import get_order_items_by_order_id
from database.orders import (
    get_order_row_by_id,
    update_order_status,
)
from database.shop_items import (
    decrease_stock_quantity,
    get_reserved_quantity_for_shop_item,
    get_shop_item_by_id,
)


class ShopOrderError(Exception):
    pass


class ShopStockError(ShopOrderError):
    pass


def complete_shop_order(order_id):
    conn = get_db_connection()

    try:
        conn.execute("BEGIN IMMEDIATE")

        order = get_order_row_by_id(conn, order_id)

        if order is None:
            raise ShopOrderError("Заказ не найден")

        if order["status"] != "confirmed":
            raise ShopOrderError("Недопустимый статус заказа")

        order_items = get_order_items_by_order_id(conn, order_id)

        if not order_items:
            raise ShopOrderError("Позиции в заказе отсутствуют")

        quantities = {}

        for order_item in order_items:
            shop_id = order_item["shop_item_id"]
            quantity = order_item["quantity"]

            if shop_id is None:
                raise ShopOrderError("Отсутствует магазинная позиция")

            if type(quantity) is not int or quantity <= 0:
                raise ShopOrderError(
                    "Количество должно быть положительным целым числом"
                )

            quantities[shop_id] = quantities.get(shop_id, 0) + quantity

        for shop_id, quantity in quantities.items():
            shop_item = get_shop_item_by_id(conn, shop_id)

            if shop_item is None:
                raise ShopOrderError("Товар не найден")

            if shop_item["stock_quantity"] < quantity:
                raise ShopStockError(
                    "Товара на складе не хватает для выполнения этого заказа"
                )

            reserved_quantity = get_reserved_quantity_for_shop_item(conn, shop_id)

            if shop_item["stock_quantity"] < reserved_quantity:
                raise ShopStockError(
                    "Товара на складе не хватает для выполнения всех активных заказов с этим товаром"
                )

        for shop_id, quantity in quantities.items():
            if not decrease_stock_quantity(conn, shop_id, quantity):
                raise RuntimeError("Не удалось уменьшить остаток товара")

        if not update_order_status(
            conn,
            order_id,
            "completed",
            expected_status="confirmed",
        ):
            raise RuntimeError("Не удалось обновить статус заказа")

        for shop_id in quantities:
            shop_item = get_shop_item_by_id(conn, shop_id)

            if shop_item is None:
                raise RuntimeError("Товар не найден после списания")

            stock_quantity = shop_item["stock_quantity"]
            current_reserved = get_reserved_quantity_for_shop_item(conn, shop_id)

            if stock_quantity < current_reserved:
                raise RuntimeError(
                    "Нарушен складской инвариант после выполнения заказа"
                )

        conn.commit()
        return True, ""

    except ShopOrderError as error:
        conn.rollback()
        return False, str(error)
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
