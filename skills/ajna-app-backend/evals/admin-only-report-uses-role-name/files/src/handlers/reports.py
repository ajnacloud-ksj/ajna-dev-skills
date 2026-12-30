"""Monthly report: total of closed orders."""
from ajna_cloud.capabilities import roles
from ajna_cloud.filters import eq
from ajna_cloud.http import respond

from src.config.tables import ORDERS


def monthly(event, context):
    if "admin" not in roles(context):
        return respond(403, {"error": "admins only"}, event=event)
    res = context["db"].query(ORDERS, filters=[eq("status", "closed")])
    return respond(200, {"total": sum(r["total_cents"] for r in res.data)}, event=event)
