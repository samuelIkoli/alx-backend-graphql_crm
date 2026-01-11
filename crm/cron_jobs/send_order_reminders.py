#!/usr/bin/env python3
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List

from gql import Client, gql
from gql.transport.requests import RequestsHTTPTransport


GRAPHQL_ENDPOINT = "http://localhost:8000/graphql"
LOG_FILE = "/tmp/order_reminders_log.txt"


def log_line(message: str) -> None:
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(f"{ts} - {message}\n")


def fetch_orders_last_7_days(client: Client, since_iso: str, until_iso: str) -> List[Dict[str, Any]]:
    """
    Try to query orders filtered by date on the GraphQL side.
    If your schema doesn't support these filter args yet, we fall back
    to fetching all orders and filtering in Python.
    """

    # Attempt 1: filtered query (common pattern in ALX projects / custom schemas)
    filtered_query = gql(
        """
        query OrdersLast7Days($since: String!, $until: String!) {
          orders(since: $since, until: $until) {
            id
            orderDate
            status
            customer {
              email
            }
          }
        }
        """
    )

    try:
        data = client.execute(filtered_query, variable_values={"since": since_iso, "until": until_iso})
        return data.get("orders") or []
    except Exception:
        # Attempt 2: unfiltered query (fallback) then filter locally
        unfiltered_query = gql(
            """
            query AllOrders {
              orders {
                id
                orderDate
                status
                customer {
                  email
                }
              }
            }
            """
        )
        data = client.execute(unfiltered_query)
        orders = data.get("orders") or []

        since_dt = datetime.fromisoformat(since_iso.replace("Z", "+00:00"))
        until_dt = datetime.fromisoformat(until_iso.replace("Z", "+00:00"))

        filtered: List[Dict[str, Any]] = []
        for o in orders:
            od = o.get("orderDate")
            if not od:
                continue
            try:
                od_dt = datetime.fromisoformat(str(od).replace("Z", "+00:00"))
            except Exception:
                continue

            if since_dt <= od_dt <= until_dt:
                filtered.append(o)

        return filtered


def main() -> None:
    transport = RequestsHTTPTransport(
        url=GRAPHQL_ENDPOINT,
        verify=True,
        retries=3,
    )

    # fetch_schema_from_transport=True lets gql introspect schema if enabled server-side
    client = Client(transport=transport, fetch_schema_from_transport=True)

    now = datetime.now(timezone.utc)
    since = now - timedelta(days=7)

    # Use ISO strings to keep GraphQL variables simple
    since_iso = since.isoformat().replace("+00:00", "Z")
    until_iso = now.isoformat().replace("+00:00", "Z")

    orders = fetch_orders_last_7_days(client, since_iso, until_iso)

    # “Pending orders” requirement:
    # We treat an order as pending if status == "PENDING" (common),
    # but if status isn’t present in your schema, we still log what we can.
    for order in orders:
        status = str(order.get("status") or "").upper()
        if status and status != "PENDING":
            continue

        order_id = order.get("id")
        customer_email = None
        cust = order.get("customer") or {}
        if isinstance(cust, dict):
            customer_email = cust.get("email")

        log_line(f"Reminder: order_id={order_id}, customer_email={customer_email}")

    print("Order reminders processed!")


if __name__ == "__main__":
    main()
