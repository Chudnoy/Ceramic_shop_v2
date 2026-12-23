import pytest

import database.orders as orders


def create_test_product(
    conn, product_id="product-1", name="Башня", price=30000, status="available"
):
    conn.execute(
        """
        INSERT INTO products (id, name, price, status)
        VALUES (?, ?, ?, ?)
        """,
        (product_id, name, price, status),
    )


def create_test_order(
    conn,
    order_id="order-1",
    customer_name="Денис",
    customer_email="denis@gmail.com",
    customer_phone=None,
    customer_address=None,
    total=30000,
    status="new",
):
    conn.execute(
        """
        INSERT INTO orders (id, customer_name, customer_email, customer_phone, customer_address, total, status)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (
            order_id,
            customer_name,
            customer_email,
            customer_phone,
            customer_address,
            total,
            status,
        ),
    )


def create_test_order_item(
    conn,
    order_id="order-1",
    product_id="product-1",
    product_name="Башня",
    unit_price=30000,
    quantity=1,
):
    conn.execute(
        """
        INSERT INTO order_items (order_id, product_id, product_name, unit_price, quantity)
        VALUES (?, ?, ?, ?, ?)
        """,
        (order_id, product_id, product_name, unit_price, quantity),
    )


def test_update_order_status_updates_when_status_matches(empty_db, db_connection):
    conn = db_connection()
    create_test_order(conn)

    result = orders.update_order_status(
        conn=conn,
        order_id="order-1",
        new_status="confirmed",
        expected_status="new",
    )

    conn.commit()
    conn.close()

    check_conn = db_connection()

    order = check_conn.execute(
        "SELECT * FROM orders WHERE id = ?",
        ("order-1",),
    ).fetchone()

    check_conn.close()

    assert result is True
    assert order is not None
    assert order["status"] == "confirmed"


def test_update_order_status_does_not_update_when_status_does_not_match(
    empty_db, db_connection
):
    conn = db_connection()
    create_test_order(conn, status="completed")

    result = orders.update_order_status(
        conn=conn, order_id="order-1", new_status="canceled", expected_status="new"
    )
    conn.commit()
    conn.close()

    check_conn = db_connection()
    order = check_conn.execute(
        "SELECT * FROM orders WHERE id = ?", ("order-1",)
    ).fetchone()
    check_conn.close()

    assert result is False
    assert order is not None
    assert order["status"] == "completed"


def test_has_active_order_for_product_returns_true_for_confirmed_order(
    empty_db, db_connection
):
    conn = db_connection()

    create_test_product(conn=conn, product_id="product-1", status="reserved")

    create_test_order(conn=conn, order_id="order-1", status="confirmed")

    create_test_order_item(conn=conn, order_id="order-1", product_id="product-1")

    conn.commit()

    result = orders.has_active_order_for_product(conn=conn, product_id="product-1")

    conn.close()

    assert result is True


def test_has_active_order_for_product_returns_false_for_canceled_order(
    empty_db, db_connection
):
    conn = db_connection()

    create_test_product(conn=conn, product_id="product-1", status="available")

    create_test_order(conn=conn, order_id="order-1", status="canceled")

    create_test_order_item(conn=conn, order_id="order-1", product_id="product-1")

    conn.commit()

    result = orders.has_active_order_for_product(conn=conn, product_id="product-1")

    conn.close()

    assert result is False


@pytest.mark.parametrize("order_status", ["new", "confirmed"])
def test_has_active_order_for_product_returns_true_for_active_statuses(
    empty_db, db_connection, order_status
):
    conn = db_connection()
    create_test_product(conn=conn)
    create_test_order(conn=conn, status=order_status)
    create_test_order_item(conn=conn)
    conn.commit()
    conn.close()

    check_conn = db_connection()
    result = orders.has_active_order_for_product(
        conn=check_conn, product_id="product-1"
    )
    check_conn.close()

    assert result is True


@pytest.mark.parametrize("order_status", ["completed", "canceled"])
def test_has_active_order_for_product_returns_false_for_inactive_statuses(
    empty_db, db_connection, order_status
):
    conn = db_connection()
    create_test_product(conn=conn)
    create_test_order(conn=conn, status=order_status)
    create_test_order_item(conn=conn)
    conn.commit()
    conn.close()

    check_conn = db_connection()
    result = orders.has_active_order_for_product(
        conn=check_conn, product_id="product-1"
    )
    check_conn.close()

    assert result is False


def test_has_active_order_for_product_ignores_active_order_for_another_product(
    empty_db,
    db_connection,
):
    conn = db_connection()

    create_test_product(conn=conn, product_id="product-1")
    create_test_product(conn=conn, product_id="product-2")

    create_test_order(conn=conn, order_id="order-1", status="new")

    create_test_order_item(conn=conn, order_id="order-1", product_id="product-2")

    conn.commit()
    conn.close()

    check_conn = db_connection()
    result = orders.has_active_order_for_product(
        conn=check_conn, product_id="product-1"
    )
    check_conn.close()

    assert result is False


def test_get_all_orders_combines_search_and_status_filters(
    empty_db,
    db_connection,
):
    conn = db_connection()

    create_test_order(
        conn=conn,
        order_id="order-1",
        customer_name="Полина",
        customer_email="polina@example.com",
        status="confirmed",
    )
    create_test_order(
        conn=conn,
        order_id="order-2",
        customer_name="Полина",
        customer_email="another@example.com",
        status="new",
    )
    create_test_order(
        conn=conn,
        order_id="order-3",
        customer_name="Денис",
        customer_email="denis@example.com",
        status="confirmed",
    )

    conn.commit()
    conn.close()

    result = orders.get_all_orders(
        search_query="Полина",
        status="confirmed",
    )

    assert len(result) == 1
    assert result[0]["id"] == "order-1"
    assert result[0]["customer_name"] == "Полина"
    assert result[0]["status"] == "confirmed"


def test_get_order_row_by_id_returns_requested_order(empty_db, db_connection):
    conn = db_connection()

    create_test_order(
        conn=conn,
        order_id="order-1",
        customer_name="Полина",
        customer_email="polina@example.com",
        status="confirmed",
    )
    create_test_order(
        conn=conn,
        order_id="order-2",
        customer_name="Полина",
        customer_email="another@example.com",
        status="new",
    )

    conn.commit()

    result = orders.get_order_row_by_id(conn, "order-1")

    conn.close()

    assert result["id"] == "order-1"
    assert result["status"] == "confirmed"


def test_get_order_row_by_id_returns_none_for_missing_order(empty_db, db_connection):
    conn = db_connection()

    create_test_order(
        conn=conn,
        order_id="order-1",
        customer_name="Полина",
        customer_email="polina@example.com",
        status="confirmed",
    )

    conn.commit()

    result = orders.get_order_row_by_id(conn, "invalid")

    conn.close()

    assert result is None
