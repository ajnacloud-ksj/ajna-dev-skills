"""Plants: change the quantity. Writes need app.plants.write."""
from ajna_cloud import require
from ajna_cloud.filters import eq
from ajna_cloud.http import respond, error_response

from src.config.tables import PLANTS


@require("app.plants.write")
def update_plant(event, context):
    plant_id = event["pathParameters"]["plant_id"]
    body = event.get("parsed_body") or {}
    res = context["db"].update(PLANTS, filters=[eq("id", plant_id)],
                               updates={"quantity": int(body["quantity"])})
    if not res.success:
        return error_response(500, "update_failed", event=event)
    return respond(200, {"ok": True}, event=event)
