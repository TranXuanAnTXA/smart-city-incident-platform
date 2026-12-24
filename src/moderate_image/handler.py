"""Moderate an incident image and quarantine it when Rekognition flags it."""

from __future__ import annotations

import json
import logging
import os
from datetime import datetime, timezone
from decimal import Decimal
from typing import Any, Dict, List, Tuple

import boto3


logger = logging.getLogger()
logger.setLevel(logging.INFO)

REPORTS_TABLE = os.environ.get("REPORTS_TABLE")
IMAGES_BUCKET = os.environ.get("IMAGES_BUCKET")
AWS_REGION = os.environ.get("AWS_REGION") or os.environ.get("AWS_DEFAULT_REGION")
MODERATION_MIN_CONFIDENCE = float(
    os.environ.get("MODERATION_MIN_CONFIDENCE", "50")
)

# Clients are created lazily so local unit tests do not need AWS credentials.
_s3_client = None
_rekognition_client = None
_dynamodb_resource = None


def _s3() -> Any:
    global _s3_client
    if _s3_client is None:
        kwargs = {"region_name": AWS_REGION} if AWS_REGION else {}
        _s3_client = boto3.client("s3", **kwargs)
    return _s3_client


def _rekognition() -> Any:
    global _rekognition_client
    if _rekognition_client is None:
        kwargs = {"region_name": AWS_REGION} if AWS_REGION else {}
        _rekognition_client = boto3.client("rekognition", **kwargs)
    return _rekognition_client


def _dynamodb() -> Any:
    global _dynamodb_resource
    if _dynamodb_resource is None:
        kwargs = {"region_name": AWS_REGION} if AWS_REGION else {}
        _dynamodb_resource = boto3.resource("dynamodb", **kwargs)
    return _dynamodb_resource


def _configuration() -> Tuple[str, str]:
    """Return required configuration or fail before processing an image."""
    if not REPORTS_TABLE:
        raise RuntimeError("REPORTS_TABLE is not configured")
    if not IMAGES_BUCKET:
        raise RuntimeError("IMAGES_BUCKET is not configured")
    return REPORTS_TABLE, IMAGES_BUCKET


def _payload_from_event(event: Dict[str, Any]) -> Dict[str, Any]:
    """Read direct Step Functions input or an API Gateway-style JSON body."""
    if not isinstance(event, dict):
        raise ValueError("event must be a JSON object")

    payload: Any = event
    body = event.get("body")
    if isinstance(body, dict):
        payload = body
    elif isinstance(body, str):
        try:
            payload = json.loads(body)
        except json.JSONDecodeError as exc:
            raise ValueError("body must contain valid JSON") from exc

    if not isinstance(payload, dict):
        raise ValueError("event body must be a JSON object")

    if isinstance(payload.get("report"), dict):
        payload = {**payload, **payload["report"]}
    if isinstance(payload.get("detail"), dict):
        payload = {**payload, **payload["detail"]}
    return payload


def _input_values(event: Dict[str, Any]) -> Tuple[str, str]:
    """Extract and validate report ID and the original uploads/ object key."""
    payload = _payload_from_event(event)
    report_id = payload.get("reportId") or payload.get("report_id")
    image_key = (
        payload.get("imageKey")
        or payload.get("image_key")
        or payload.get("s3_key")
    )

    if not isinstance(report_id, str) or not report_id.strip():
        raise ValueError("reportId is required")
    if not isinstance(image_key, str) or not image_key.strip():
        raise ValueError("imageKey is required")

    report_id = report_id.strip()
    image_key = image_key.strip()
    path_parts = image_key.split("/")
    if (
        path_parts[0] != "uploads"
        or len(path_parts) < 2
        or any(part in {"", ".", ".."} for part in path_parts[1:])
    ):
        raise ValueError("imageKey must reference an object under uploads/")

    return report_id, image_key


def _execution_arn(event: Dict[str, Any]) -> str | None:
    value = event.get("executionArn") if isinstance(event, dict) else None
    return value.strip() if isinstance(value, str) and value.strip() else None


def _quarantine_key(image_key: str) -> str:
    """Preserve the object name while moving it from uploads/ to quarantine/."""
    return f"quarantine/{image_key[len('uploads/') :]}"


def _normalise_labels(labels: List[Dict[str, Any]]) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    """Return DynamoDB-safe labels and JSON-safe labels."""
    storage_labels: List[Dict[str, Any]] = []
    response_labels: List[Dict[str, Any]] = []
    for label in labels:
        name = label.get("Name")
        if not isinstance(name, str) or not name:
            continue

        storage_label: Dict[str, Any] = {"Name": name}
        response_label: Dict[str, Any] = {"Name": name}
        confidence = label.get("Confidence")
        if confidence is not None:
            storage_label["Confidence"] = Decimal(str(confidence))
            response_label["Confidence"] = float(confidence)

        storage_labels.append(storage_label)
        response_labels.append(response_label)
    return storage_labels, response_labels


def _mark_rejected(
    report_id: str,
    quarantine_key: str,
    original_key: str,
    moderation_labels: List[Dict[str, Any]],
    table_name: str,
) -> None:
    """Persist rejection metadata before the original S3 object is deleted."""
    table = _dynamodb().Table(table_name)
    rejected_at = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    table.update_item(
        Key={"PK": f"REPORT#{report_id}", "SK": "METADATA"},
        ConditionExpression="attribute_exists(PK) AND attribute_exists(SK)",
        UpdateExpression=(
            "SET #status = :rejected, quarantineKey = :quarantine, "
            "originalImageKey = :original, moderationLabels = :labels, "
            "rejectedAt = :rejected_at"
        ),
        ExpressionAttributeNames={"#status": "status"},
        ExpressionAttributeValues={
            ":rejected": "REJECTED",
            ":quarantine": quarantine_key,
            ":original": original_key,
            ":labels": moderation_labels,
            ":rejected_at": rejected_at,
        },
    )


def lambda_handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """Moderate an image; operational failures raise so Step Functions can catch them."""
    table_name, bucket = _configuration()
    report_id, image_key = _input_values(event)
    execution_arn = _execution_arn(event)

    logger.info(
        "Starting moderation: reportId=%s executionArn=%s",
        report_id,
        execution_arn or "unknown",
    )
    moderation_response = _rekognition().detect_moderation_labels(
        Image={"S3Object": {"Bucket": bucket, "Name": image_key}},
        MinConfidence=MODERATION_MIN_CONFIDENCE,
    )
    raw_labels = moderation_response.get("ModerationLabels") or []
    storage_labels, response_labels = _normalise_labels(raw_labels)

    if not response_labels:
        logger.info("Image passed moderation: reportId=%s", report_id)
        return {
            "reportId": report_id,
            "status": "PASSED",
            "imageKey": image_key,
            "moderationLabels": [],
            "executionArn": execution_arn,
        }

    quarantine_key = _quarantine_key(image_key)
    logger.warning(
        "Moderation labels detected: reportId=%s labelCount=%s",
        report_id,
        len(response_labels),
    )

    try:
        _s3().copy_object(
            Bucket=bucket,
            Key=quarantine_key,
            CopySource={"Bucket": bucket, "Key": image_key},
        )
    except Exception:
        logger.error("Could not copy image to quarantine: reportId=%s", report_id)
        raise RuntimeError("Could not quarantine image") from None

    try:
        _mark_rejected(
            report_id,
            quarantine_key,
            image_key,
            storage_labels,
            table_name,
        )
    except Exception:
        logger.error("Could not update rejected report: reportId=%s", report_id)
        raise RuntimeError("Could not update rejected report") from None

    try:
        _s3().delete_object(Bucket=bucket, Key=image_key)
    except Exception as exc:
        logger.error("Could not delete original image: reportId=%s", report_id)
        raise RuntimeError("Could not delete original image") from exc

    logger.info(
        "Image quarantined: reportId=%s",
        report_id,
    )
    return {
        "reportId": report_id,
        "status": "REJECTED",
        "imageKey": image_key,
        "quarantineKey": quarantine_key,
        "moderationLabels": response_labels,
        "executionArn": execution_arn,
    }
