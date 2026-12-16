"""Validate a citizen incident and create its initial DynamoDB record."""

import json
import logging
import os
import re
import uuid
from datetime import datetime, timezone
from decimal import Decimal
from typing import Any, Dict, Optional

import boto3
from botocore.exceptions import ClientError


logger = logging.getLogger()
logger.setLevel(logging.INFO)

dynamodb = boto3.resource("dynamodb")

REPORTS_TABLE = os.environ.get("REPORTS_TABLE")
ALLOWED_TYPES = {"pothole", "trash", "flood"}
EMAIL_PATTERN = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")


def _response(status_code: int, body: Dict[str, Any]) -> Dict[str, Any]:
    """Return an API Gateway proxy response."""
    return {
        "statusCode": status_code,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": os.environ.get(
                "CORS_ALLOW_ORIGIN", "http://localhost:5173"
            ),
            "Access-Control-Allow-Headers": "Content-Type",
            "Access-Control-Allow-Methods": "POST,OPTIONS",
        },
        "body": json.dumps(body, ensure_ascii=False),
    }


def _parse_body(event: Dict[str, Any]) -> Dict[str, Any]:
    """Parse an API Gateway JSON body, accepting a decoded object for local tests."""
    body = event.get("body")

    if isinstance(body, dict):
        return body

    if not isinstance(body, str) or not body.strip():
        raise ValueError("body must be a non-empty JSON object")

    try:
        parsed = json.loads(body)
    except json.JSONDecodeError as exc:
        raise ValueError("body must contain valid JSON") from exc

    if not isinstance(parsed, dict):
        raise ValueError("body must be a JSON object")

    return parsed


def _is_number(value: Any) -> bool:
    """Return whether value is a real number, excluding booleans."""
    return isinstance(value, (int, float, Decimal)) and not isinstance(value, bool)


def _validate_payload(payload: Dict[str, Any]) -> Dict[str, str]:
    """Return field-level validation errors."""
    errors: Dict[str, str] = {}

    required_fields = ("description", "type", "lat", "lng", "imageKey", "email")
    for field in required_fields:
        if field not in payload or payload[field] is None:
            errors[field] = "field is required"

    description = payload.get("description")
    if description is not None and (
        not isinstance(description, str) or not description.strip()
    ):
        errors["description"] = "must be a non-empty string"

    incident_type = payload.get("type")
    if incident_type is not None:
        if not isinstance(incident_type, str) or incident_type not in ALLOWED_TYPES:
            errors["type"] = "must be one of: pothole, trash, flood"

    lat = payload.get("lat")
    if lat is not None and (not _is_number(lat) or not -90 <= lat <= 90):
        errors["lat"] = "must be a number between -90 and 90"

    lng = payload.get("lng")
    if lng is not None and (not _is_number(lng) or not -180 <= lng <= 180):
        errors["lng"] = "must be a number between -180 and 180"

    image_key = payload.get("imageKey")
    if image_key is not None and (
        not isinstance(image_key, str)
        or not image_key.strip()
        or not image_key.startswith("uploads/")
        or ".." in image_key
    ):
        errors["imageKey"] = "must be a valid key under uploads/"

    email = payload.get("email")
    if email is not None and (
        not isinstance(email, str) or not EMAIL_PATTERN.fullmatch(email.strip())
    ):
        errors["email"] = "must be a valid email address"

    return errors


def _redacted_payload(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Avoid writing a citizen's full email address to CloudWatch logs."""
    logged = dict(payload)
    if isinstance(logged.get("email"), str):
        logged["email"] = "[REDACTED]"
    return logged


def lambda_handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """Validate, persist, and acknowledge a new incident report."""
    if event.get("requestContext", {}).get("http", {}).get("method") == "OPTIONS":
        return _response(204, {})

    if not REPORTS_TABLE:
        logger.error("REPORTS_TABLE environment variable is not configured")
        return _response(500, {"message": "REPORTS_TABLE is not configured"})

    try:
        payload = _parse_body(event)
    except ValueError as exc:
        logger.warning("Invalid request body: %s", exc)
        return _response(400, {"message": str(exc)})

    logger.info("Input: %s", json.dumps(_redacted_payload(payload), ensure_ascii=False))

    validation_errors = _validate_payload(payload)
    if validation_errors:
        logger.warning("Validation failed: %s", validation_errors)
        return _response(
            400,
            {
                "message": "Invalid report data",
                "errors": validation_errors,
            },
        )

    report_id = str(uuid.uuid4())
    created_at = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    item = {
        "PK": f"REPORT#{report_id}",
        "SK": "METADATA",
        "reportId": report_id,
        "description": payload["description"].strip(),
        "type": payload["type"],
        "lat": Decimal(str(payload["lat"])),
        "lng": Decimal(str(payload["lng"])),
        "imageKey": payload["imageKey"].strip(),
        "email": payload["email"].strip(),
        "status": "RECEIVED",
        "createdAt": created_at,
    }

    logger.info("Generated report ID: %s", report_id)

    try:
        table = dynamodb.Table(REPORTS_TABLE)
        table.put_item(Item=item)
    except ClientError:
        logger.exception("DynamoDB write failed for report ID: %s", report_id)
        return _response(500, {"message": "Could not save report"})

    logger.info("DynamoDB write succeeded for report ID: %s", report_id)
    return _response(
        202,
        {
            "message": "Report accepted",
            "reportId": report_id,
            "status": "RECEIVED",
            "createdAt": created_at,
            "imageKey": item["imageKey"],
        },
    )
