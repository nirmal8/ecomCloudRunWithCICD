import os
import logging
import functions_framework
from flask import jsonify,make_response

from utils.order_utils import validate_payload, enrich_payload, simulate_db_save

logger = logging.getLogger("order_service")
logger.setLevel(logging.INFO)
handler = logging.StreamHandler()
handler.setFormatter(
    logging.Formatter('%(asctime)s %(levelname)s %(name)s: %(message)s' )
)
if not logger.handlers:
    logger.addHandler(handler)

@functions_framework.http
def order_event(request):
    logger.info('received %s %s', request.method, request.path)
    if request.method != 'POST':
        logger.warning('Invalid HTTP method: %s',request.method)
        return make_response(
            jsonify({"error": "method is not allowed; use Post"}), 405
        )
    data = request.get_json(silent = True)
    if not data:
        logger.error('no json payload received')
        return make_response(
            jsonify({"error": "invalid or missing json"}), 400
        )
    try:
        validate_payload(data)
    except ValueError as e:
        logger.error("validation failed: %s",e)
        return make_response(
            jsonify({"error": str(e)}), 400
        )
    enriched = enrich_payload(data)

    # 3) “Save” (fake)
    try:
        if not simulate_db_save(enriched):
            raise RuntimeError("DB save returned False")
    except Exception:
        logger.exception("Error saving to DB")
        return make_response(jsonify({"error": "Internal error"}), 500)

    # 4) Build response
    resp = {
        "status":           "processed",
        "order_id":         enriched["order_id"],
        "processing_id":    enriched["processing_id"],
        "processed_at":     enriched["processing_time"],
        "items_count":      len(enriched["items"]),
        "total_amount":     enriched["total_amount"],
        "payment_method":   enriched["payment_method"],
        "shipping_address": enriched["shipping_address"],
        "message":          "Order received and stored."
    }
    logger.info("Order %s processed successfully", enriched["order_id"])
    return make_response(jsonify(resp), 200)