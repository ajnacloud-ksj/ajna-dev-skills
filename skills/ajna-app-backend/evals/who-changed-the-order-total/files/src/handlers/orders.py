"""Orders: CRUD for app_orders, and the nightly job that marks old open orders stale.

  list_orders   GET  /v1/orders
  create_order  POST /v1/orders
  update_order  PUT  /v1/orders/{order_id}
  mark_stale    nightly job "nightly-stale-orders" (02:30 UTC), as the job user
"""
import json
import os
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional

from ajna_cloud import make_crud_handlers, require
from ajna_cloud.app import scheduled
from ajna_cloud.filters import eq, lt
from ajna_cloud.logger import logger

from src.config.service_users import JOB_USER
from src.config.tables import TABLE_PREFIX, ORDERS, ORDER_TABLE

STALE_JOB = "nightly-stale-orders"
STALE_CRON = "30 2 * * *"
STALE_AFTER_DAYS = 30

_SCHEMA_PATH = os.path.join(os.path.dirname(__file__), "..", "schemas", f"{ORDERS}.json")
with open(_SCHEMA_PATH) as _f:
    _ORDER_SCHEMA = {**json.load(_f), "write_capability": "app.orders.write"}

_crud = make_crud_handlers(table_prefix=TABLE_PREFIX, schemas={ORDERS: _ORDER_SCHEMA})

list_orders = require("scope.read")(_crud.list(ORDERS))
create_order = require("app.orders.write")(_crud.create(ORDERS))
update_order = require("app.orders.write")(_crud.update(ORDERS, id_param="order_id"))


def stale_cutoff(now: datetime) -> str:
    return (now.astimezone(timezone.utc) - timedelta(days=STALE_AFTER_DAYS)).isoformat()


def mark_stale(db: Any, now: Optional[datetime] = None) -> Dict[str, Any]:
    """One update call: open orders created before the cutoff become stale."""
    cutoff = stale_cutoff(now or datetime.now(timezone.utc))
    res = db.update(ORDER_TABLE, filters=[eq("status", "open"), lt("created_at", cutoff)],
                    updates={"status": "stale"})
    if not res.get("success"):
        raise RuntimeError(f"stale orders update failed ({res.get('error')})")
    data = res.get("data") or {}
    changed = int(data.get("records_updated") or data.get("rows_updated") or 0)
    logger.info(f"stale orders: {changed} order(s) created before {cutoff} marked stale")
    return {"cutoff": cutoff, "updated": changed}


@scheduled(STALE_CRON, name=STALE_JOB, service_user=JOB_USER)
def stale_worker(event: Dict[str, Any], context: Dict[str, Any]) -> Dict[str, Any]:
    return mark_stale(context["db"])
