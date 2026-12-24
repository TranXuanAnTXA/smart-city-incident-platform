"""Validate a citizen incident, persist it, and start the processing workflow."""

import json
import logging
import os
import re
import uuid
from datetime import datetime, timezone
from decimal import Decimal
from typing import Any, Dict

import boto3
from botocore.exceptions import BotoCoreError, ClientError


logger = logging.getLogger()
logger.setLevel(logging.INFO)

dynamodb = boto3.resource("dynamodb")
_sfn_client = None
_cloudwatch_client = None

REPORTS_TABLE = os.environ.get("REPORTS_TABLE")
METRIC_NAMESPACE = os.environ.get("METRIC_NAMESPACE", "SmartCity/Reports")
PROJECT_TAG = os.environ.get("PROJECT_TAG", "SmartCity-GovCitizen")
MAX_DESCRIPTION_LENGTH = 500
MAX_BODY_BYTES = 8 * 1024
ALLOWED_TYPES = {"pothole", "trash", "flood"}
EMAIL_PATTERN = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")


def _step_functions() -> Any:
    """Reuse the client across invocations in the same Lambda environment."""
    global _sfn_client
    if _sfn_client is None:
        _sfn_client = boto3.client("stepfunctions")
    return _sfn_client


def _cloudwatch() -> Any:
    """Reuse the CloudWatch client used for operational report metrics."""
    global _cloudwatch_client
    if _cloudwatch_client is None:
        _cloudwatch_client = boto3.client("cloudwatch")
    return _cloudwatch_client


def _publish_status_metric(status: str) -> None:
    """Publish a non-critical status counter without exposing report data."""
    try:
        _cloudwatch().put_metric_data(
            Namespace=METRIC_NAMESPACE,
            MetricData=[
                {
                    "MetricName": "ReportStatus",
                    "Dimensions": [
                        {"Name": "Status", "Value": status},
                        {"Name": "Project", "Value": PROJECT_TAG},
                    ],
                    "Unit": "Count",
                    "Value": 1,
                }
            ],
        )
    except Exception:
        # Monitoring must not turn an accepted report into a failed API request.
        logger.exception("Could not publish report status metric status=%s", status)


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
        "body": "" if status_code == 204 else json.dumps(body, ensure_ascii=False),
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
    if description is not None:
        if not isinstance(description, str) or not description.strip():
            errors["description"] = "must be a non-empty string"
        elif len(description.strip()) > MAX_DESCRIPTION_LENGTH:
            errors["description"] = f"must be at most {MAX_DESCRIPTION_LENGTH} characters"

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


def lambda_handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """Validate, persist, and acknowledge a new incident report."""
    method = event.get("requestContext", {}).get("http", {}).get("method") or event.get("httpMethod")
    if method == "OPTIONS":
        return _response(204, {})

    if not REPORTS_TABLE:
        logger.error("REPORTS_TABLE environment variable is not configured")
        return _response(500, {"message": "REPORTS_TABLE is not configured"})

    raw_body = event.get("body")
    if isinstance(raw_body, str) and len(raw_body.encode("utf-8")) > MAX_BODY_BYTES:
        logger.warning("Report request body exceeded the size limit")
        return _response(413, {"message": "Request body exceeds 8192 bytes"})
    if event.get("isBase64Encoded"):
        logger.warning("Report request body must be JSON text")
        return _response(400, {"message": "Request body must be JSON text"})

    try:
        payload = _parse_body(event)
    except ValueError:
        logger.warning("Invalid report request body")
        return _response(400, {"message": "Body must contain a valid JSON object"})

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

    state_machine_arn = os.environ.get("STATE_MACHINE_ARN", "").strip()
    if not state_machine_arn:
        logger.error("STATE_MACHINE_ARN environment variable is not configured")
        return _response(500, {"message": "Could not start report processing"})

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
    except (ClientError, BotoCoreError):
        logger.error("DynamoDB write failed for reportId=%s", report_id)
        return _response(500, {"message": "Could not save report"})

    logger.info("DynamoDB write succeeded for report ID: %s", report_id)
    logger.info(
        json.dumps(
            {"event": "report_status", "reportId": report_id, "status": "RECEIVED"}
        )
    )
    _publish_status_metric("RECEIVED")

    try:
        execution = _step_functions().start_execution(
            stateMachineArn=state_machine_arn,
            name=f"report-{report_id}",
            input=json.dumps({"reportId": report_id, "imageKey": item["imageKey"]}),
        )
    except (ClientError, BotoCoreError) as exc:
        # Keep the record for investigation. A transport error can occur after AWS accepts the call.
        logger.error("StartExecution failed for reportId=%s errorType=%s", report_id, type(exc).__name__)
        return _response(
            500,
            {"message": "Could not confirm report processing", "reportId": report_id},
        )

    execution_arn = execution["executionArn"]
    logger.info("Workflow started reportId=%s executionArn=%s", report_id, execution_arn)
    return _response(
        202,
        {
            "message": "Report accepted",
            "reportId": report_id,
            "status": "RECEIVED",
            "createdAt": created_at,
            "imageKey": item["imageKey"],
            "executionArn": execution_arn,
        },
    )
