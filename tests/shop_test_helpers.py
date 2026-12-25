def create_test_shop_item(
    conn,
    shop_item_id="shop-1",
    work_id=None,
    name="Кружка",
    description="Описание",
    dimensions="10 x 10",
    price=5000,
    inventory_type="unique",
    stock_quantity=1,
    is_published=1,
    is_orderable=1,
    is_retired=0,
):
    if work_id is not None:
        name = None
        description = None
        dimensions = None

    conn.execute(
        """
        INSERT INTO shop_items (
            id,
            work_id,
            name,
            description,
            dimensions,
            price,
            inventory_type,
            stock_quantity,
            is_published,
            is_orderable,
            is_retired
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            shop_item_id,
            work_id,
            name,
            description,
            dimensions,
            price,
            inventory_type,
            stock_quantity,
            is_published,
            is_orderable,
            is_retired,
        ),
    )


def create_test_order(conn, order_id="order-1", status="new"):
    conn.execute(
        """
        INSERT INTO orders
            (id, customer_name, customer_email, total, status)
        VALUES (?, ?, ?, ?, ?)
        """,
        (order_id, "Денис", "denis@example.com", 10000, status),
    )


def create_test_order_item(
    conn,
    order_id="order-1",
    shop_item_id="shop-1",
    product_name="Кружка",
    unit_price=5000,
    quantity=1,
):
    conn.execute(
        """
        INSERT INTO order_items
            (order_id, shop_item_id, product_name, unit_price, quantity)
        VALUES (?, ?, ?, ?, ?)
        """,
        (order_id, shop_item_id, product_name, unit_price, quantity),
    )
