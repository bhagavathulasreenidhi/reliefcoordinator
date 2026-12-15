"""Business logic: requests, priority, reservation, dispatch, delivery."""
import numpy as np
import pandas as pd
from db import get_connection, query

URGENCY_WEIGHT = {"Critical": 100, "High": 70, "Medium": 40, "Low": 10}


# ---------- requests ----------
def add_request(location_id, urgency, items):
    """items = [(item_id, qty), ...]. Creates the request as 'Pending'."""
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute(
            "INSERT INTO requests (location_id, urgency) VALUES (%s, %s)",
            (location_id, urgency),
        )
        request_id = cur.lastrowid
        cur.executemany(
            "INSERT INTO request_items (request_id, item_id, qty_requested) "
            "VALUES (%s, %s, %s)",
            [(request_id, i, q) for i, q in items],
        )
        conn.commit()
        return request_id
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()
        conn.close()


def set_status(request_id, new_status, allowed_from):
    """Change status only if the request is currently in one of allowed_from."""
    conn = get_connection()
    cur = conn.cursor()
    marks = ", ".join(["%s"] * len(allowed_from))
    cur.execute(
        f"UPDATE requests SET status = %s WHERE request_id = %s "
        f"AND status IN ({marks})",
        [new_status, request_id, *allowed_from],
    )
    changed = cur.rowcount
    conn.commit()
    cur.close()
    conn.close()
    return changed == 1


def approve_request(request_id):
    return set_status(request_id, "Approved", ["Pending"])


def reject_request(request_id):
    return set_status(request_id, "Rejected", ["Pending"])


# ---------- priority ----------
def priority_table(statuses=("Pending", "Approved")):
    """Requests ranked by a priority score (Pandas + NumPy).
    score = urgency weight + population factor (max 30) + waiting factor (max 20)"""
    marks = ", ".join(["%s"] * len(statuses))
    rows = query(
        f"""SELECT r.request_id, al.name AS location, al.population_affected,
                   r.urgency, r.status, r.created_at,
                   (SELECT SUM(qty_requested) FROM request_items
                     WHERE request_id = r.request_id) AS total_qty
            FROM requests r
            JOIN affected_locations al ON al.location_id = r.location_id
            WHERE r.status IN ({marks})""",
        list(statuses),
    )
    df = pd.DataFrame(rows)
    if df.empty:
        return df
    df["total_qty"] = df["total_qty"].astype(int)
    hours = (pd.Timestamp.now() - pd.to_datetime(df["created_at"])).dt.total_seconds() / 3600
    df["score"] = (
        df["urgency"].map(URGENCY_WEIGHT)
        + np.clip(df["population_affected"] / 100, 0, 30)
        + np.clip(hours * 0.5, 0, 20)
    ).round(1)
    return df.sort_values("score", ascending=False).reset_index(drop=True)


# ---------- reservation ----------
def reserve_stock(request_id):
    """Reserve stock for an Approved request, taking from the centres that
    hold the most of each item. Partial reservation is allowed; whatever
    cannot be covered is returned as a shortage {item_id: qty_short}."""
    conn = get_connection()
    cur = conn.cursor(dictionary=True)
    try:
        conn.start_transaction()
        cur.execute("SELECT status FROM requests WHERE request_id = %s FOR UPDATE",
                    (request_id,))
        row = cur.fetchone()
        if not row or row["status"] != "Approved":
            raise ValueError("Only Approved requests can be reserved.")

        cur.execute("SELECT item_id, qty_requested FROM request_items "
                    "WHERE request_id = %s", (request_id,))
        needs = cur.fetchall()

        shortages, total_reserved = {}, 0
        for need in needs:
            remaining = need["qty_requested"]
            cur.execute(
                "SELECT centre_id, available FROM available_stock "
                "WHERE item_id = %s AND available > 0 ORDER BY available DESC",
                (need["item_id"],),
            )
            for stock in cur.fetchall():
                if remaining == 0:
                    break
                take = min(remaining, int(stock["available"]))
                cur.execute(
                    "INSERT INTO reservations (request_id, item_id, centre_id, qty_reserved) "
                    "VALUES (%s, %s, %s, %s)",
                    (request_id, need["item_id"], stock["centre_id"], take),
                )
                remaining -= take
                total_reserved += take
            if remaining > 0:
                shortages[need["item_id"]] = remaining

        if total_reserved == 0:          # nothing in stock: leave request Approved
            conn.rollback()
            return {"reserved": 0, "shortages": shortages}

        cur.execute("UPDATE requests SET status = 'Reserved' WHERE request_id = %s",
                    (request_id,))
        conn.commit()
        return {"reserved": total_reserved, "shortages": shortages}
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()
        conn.close()


# ---------- dispatch & delivery ----------
def dispatch_request(request_id):
    """Create one dispatch record per centre that supplies the request."""
    conn = get_connection()
    cur = conn.cursor(dictionary=True)
    try:
        conn.start_transaction()
        cur.execute("SELECT status FROM requests WHERE request_id = %s FOR UPDATE",
                    (request_id,))
        row = cur.fetchone()
        if not row or row["status"] != "Reserved":
            raise ValueError("Only Reserved requests can be dispatched.")
        cur.execute("SELECT DISTINCT centre_id FROM reservations WHERE request_id = %s",
                    (request_id,))
        centres = [r["centre_id"] for r in cur.fetchall()]
        for centre_id in centres:
            cur.execute(
                "INSERT INTO dispatches (request_id, centre_id, dispatched_at) "
                "VALUES (%s, %s, NOW())", (request_id, centre_id))
        cur.execute("UPDATE requests SET status = 'Dispatched' WHERE request_id = %s",
                    (request_id,))
        conn.commit()
        return len(centres)
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()
        conn.close()


def confirm_delivery(dispatch_id):
    """Mark one dispatch delivered; when all dispatches of the request are
    delivered, the request itself becomes Delivered."""
    conn = get_connection()
    cur = conn.cursor(dictionary=True)
    try:
        conn.start_transaction()
        cur.execute(
            "UPDATE dispatches SET status = 'Delivered', delivered_at = NOW() "
            "WHERE dispatch_id = %s AND status = 'In Transit'", (dispatch_id,))
        if cur.rowcount != 1:
            raise ValueError("Dispatch not found or already delivered.")
        cur.execute("SELECT request_id FROM dispatches WHERE dispatch_id = %s",
                    (dispatch_id,))
        request_id = cur.fetchone()["request_id"]
        cur.execute("SELECT COUNT(*) AS n FROM dispatches "
                    "WHERE request_id = %s AND status = 'In Transit'", (request_id,))
        if cur.fetchone()["n"] == 0:
            cur.execute("UPDATE requests SET status = 'Delivered' WHERE request_id = %s",
                        (request_id,))
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()
        conn.close()


# ---------- reports ----------
def fulfilment_report():
    """Requested vs reserved quantity per location and item (Pending and
    Rejected requests are excluded). Shortage and % are calculated in Pandas."""
    rows = query(
        """SELECT al.name AS location, i.name AS item,
                  SUM(ri.qty_requested) AS requested,
                  SUM(COALESCE(rs.qty_reserved, 0)) AS fulfilled
           FROM request_items ri
           JOIN requests r ON r.request_id = ri.request_id
           JOIN affected_locations al ON al.location_id = r.location_id
           JOIN items i ON i.item_id = ri.item_id
           LEFT JOIN (SELECT request_id, item_id, SUM(qty_reserved) AS qty_reserved
                      FROM reservations GROUP BY request_id, item_id) rs
                  ON rs.request_id = ri.request_id AND rs.item_id = ri.item_id
           WHERE r.status NOT IN ('Pending', 'Rejected')
           GROUP BY al.name, i.name"""
    )
    df = pd.DataFrame(rows)
    if df.empty:
        return df
    df[["requested", "fulfilled"]] = df[["requested", "fulfilled"]].astype(int)
    df["shortage"] = df["requested"] - df["fulfilled"]
    df["fulfilment_%"] = (df["fulfilled"] / df["requested"] * 100).round(1)
    return df
