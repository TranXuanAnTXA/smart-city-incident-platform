"""Persist the final incident result in DynamoDB and notify SNS subscribers."""

from __future__ import annotations

import json
import logging
import os
from datetime import datetime, timezone
from decimal import Decimal
from typing import Any, Dict, Optional

import boto3


logger = logging.getLogger()
logger.setLevel(logging.INFO)

REPORTS_TABLE = os.environ.get("REPORTS_TABLE")
SNS_TOPIC_ARN = os.environ.get("SNS_TOPIC_ARN")
AWS_REGION = os.environ.get("AWS_REGION") or os.environ.get("AWS_DEFAULT_REGION")

_dynamodb_resource = None
_sns_client = None
_cloudwatch_client = None
METRIC_NAMESPACE = os.environ.get("METRIC_NAMESPACE", "SmartCity/Reports")
PROJECT_TAG = os.environ.get("PROJECT_TAG", "SmartCity-GovCitizen")


def _dynamodb() -> Any:
    global _dynamodb_resource
    if _dynamodb_resource is None:
        kwargs = {"region_name": AWS_REGION} if AWS_REGION else {}
        _dynamodb_resource = boto3.resource("dynamodb", **kwargs)
    return _dynamodb_resource


def _sns() -> Any:
    global _sns_client
    if _sns_client is None:
        kwargs = {"region_name": AWS_REGION} if AWS_REGION else {}
        _sns_client = boto3.client("sns", **kwargs)
    return _sns_client


def _cloudwatch() -> Any:
    global _cloudwatch_client
    if _cloudwatch_client is None:
        kwargs = {"region_name": AWS_REGION} if AWS_REGION else {}
        _cloudwatch_client = boto3.client("cloudwatch", **kwargs)
    return _cloudwatch_client


def _publish_status_metric(status: str) -> None:
    """Publish a status counter; monitoring failure must not hide the result."""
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
        logger.exception("Could not publish report status metric status=%s", status)


def _unwrap_event(event: Dict[str, Any]) -> Dict[str, Any]:
    """Accept direct Step Functions input and Lambda service-integration output."""
    if not isinstance(event, dict):
        raise ValueError("event must be a JSON object")

    payload: Any = event.get("Payload", event)
    if isinstance(payload, str):
        try:
            payload = json.loads(payload)
        except json.JSONDecodeError as exc:
            raise ValueError("Payload must contain valid JSON") from exc

    if not isinstance(payload, dict):
        raise ValueError("Payload must be a JSON object")
    if isinstance(payload.get("workflow"), dict):
        payload = {
            **payload["workflow"],
            "executionArn": payload.get("executionArn"),
        }
    return payload


def _as_dynamodb_value(value: Any) -> Any:
    """Convert floats recursively because boto3 DynamoDB rejects Python floats."""
    if isinstance(value, float):
        return Decimal(str(value))
    if isinstance(value, dict):
        return {key: _as_dynamodb_value(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_as_dynamodb_value(item) for item in value]
    return value


def _first_string(payload: Dict[str, Any], *keys: str) -> Optional[str]:
    for key in keys:
        value = payload.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()
    return None


def _unwrap_task_result(value: Any) -> Dict[str, Any]:
    """Flatten the Payload wrapper returned by Step Functions lambda:invoke."""
    if not isinstance(value, dict):
        return {}
    payload = value.get("Payload")
    return payload if isinstance(payload, dict) else value


def _result_fields(payload: Dict[str, Any]) -> Dict[str, Any]:
    report_id = _first_string(payload, "reportId", "report_id")
    image_key = _first_string(payload, "imageKey", "image_key", "s3_key")
    if not report_id:
        raise ValueError("reportId is required")
    if not image_key:
        raise ValueError("imageKey is required")

    moderation = _unwrap_task_result(payload.get("moderation"))
    classification = _unwrap_task_result(payload.get("classification"))

    moderation_status = moderation.get("status")
    requested_status = payload.get("status")
    if moderation_status == "REJECTED" or requested_status == "REJECTED":
        status = "REJECTED"
        labels = moderation.get("moderationLabels") or moderation.get(
            "ModerationLabels", []
        )
        suggested_type = None
        confidence = None
        quarantine_key = _first_string(moderation, "quarantineKey")
    elif moderation_status in {"PASSED", "PROCESSED"} or classification:
        status = "PROCESSED"
        labels = classification.get("rekognitionLabels", [])
        suggested_type = classification.get("suggestedType")
        confidence = classification.get("confidence")
        quarantine_key = None
    else:
        raise ValueError("event does not contain a final moderation result")

    return {
        "reportId": report_id,
        "imageKey": image_key,
        "status": status,
        "rekognitionLabels": labels if isinstance(labels, list) else [],
        "suggestedType": suggested_type,
        "confidence": confidence,
        "agencyId": _first_string(payload, "agencyId", "agency_id"),
        "quarantineKey": quarantine_key,
    }


def _update_report(result: Dict[str, Any], updated_at: str) -> None:
    expression_names = {
        "#status": "status",
        "#updatedAt": "updatedAt",
        "#imageKey": "imageKey",
        "#rekognitionLabels": "rekognitionLabels",
    }
    expression_values: Dict[str, Any] = {
        ":status": result["status"],
        ":updatedAt": updated_at,
        ":imageKey": result["imageKey"],
        ":rekognitionLabels": _as_dynamodb_value(result["rekognitionLabels"]),
    }
    assignments = [
        "#status = :status",
        "#updatedAt = :updatedAt",
        "#imageKey = :imageKey",
        "#rekognitionLabels = :rekognitionLabels",
    ]

    if result["status"] == "PROCESSED":
        if result["suggestedType"] is not None:
            expression_names["#suggestedType"] = "suggestedType"
            expression_values[":suggestedType"] = result["suggestedType"]
            assignments.append("#suggestedType = :suggestedType")
        if result["confidence"] is not None:
            expression_names["#confidence"] = "confidence"
            expression_values[":confidence"] = _as_dynamodb_value(
                result["confidence"]
            )
            assignments.append("#confidence = :confidence")
        if result["agencyId"] is not None:
            expression_names["#agencyId"] = "agencyId"
            expression_values[":agencyId"] = result["agencyId"]
            assignments.append("#agencyId = :agencyId")
    elif result["quarantineKey"] is not None:
        expression_names["#quarantineKey"] = "quarantineKey"
        expression_values[":quarantineKey"] = result["quarantineKey"]
        assignments.append("#quarantineKey = :quarantineKey")

    table = _dynamodb().Table(REPORTS_TABLE)
    table.update_item(
        Key={"PK": f"REPORT#{result['reportId']}", "SK": "METADATA"},
        UpdateExpression="SET " + ", ".join(assignments),
        ExpressionAttributeNames=expression_names,
        ExpressionAttributeValues=expression_values,
        ReturnValues="ALL_NEW",
    )


def _publish_notification(result: Dict[str, Any]) -> Optional[str]:
    message = {
        "reportId": result["reportId"],
        "status": result["status"],
        "imageKey": result["imageKey"],
    }
    if result["suggestedType"] is not None:
        message["suggestedType"] = result["suggestedType"]
    if result["confidence"] is not None:
        message["confidence"] = result["confidence"]
    if result["quarantineKey"] is not None:
        message["quarantineKey"] = result["quarantineKey"]

    response = _sns().publish(
        TopicArn=SNS_TOPIC_ARN,
        Subject=f"Incident {result['reportId']}: {result['status']}",
        Message=json.dumps(message, ensure_ascii=False),
    )
    return response.get("MessageId")


def lambda_handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """Persist a final workflow result and notify the configured SNS topic."""
    if not REPORTS_TABLE:
        raise RuntimeError("REPORTS_TABLE is not configured")
    if not SNS_TOPIC_ARN:
        raise RuntimeError("SNS_TOPIC_ARN is not configured")

    result = _result_fields(_unwrap_event(event))
    payload = _unwrap_event(event)
    execution_arn = _first_string(payload, "executionArn")
    updated_at = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")

    logger.info(
        "Saving report result: reportId=%s status=%s executionArn=%s",
        result["reportId"],
        result["status"],
        execution_arn or "unknown",
    )
    _update_report(result, updated_at)
    message_id = _publish_notification(result)
    logger.info(
        json.dumps(
            {
                "event": "report_status",
                "reportId": result["reportId"],
                "status": result["status"],
                "executionArn": execution_arn,
            }
        )
    )
    _publish_status_metric(result["status"])

    response = {
        "reportId": result["reportId"],
        "status": result["status"],
        "updatedAt": updated_at,
        "notificationMessageId": message_id,
    }
    if result["quarantineKey"] is not None:
        response["quarantineKey"] = result["quarantineKey"]
    if result["suggestedType"] is not None:
        response["suggestedType"] = result["suggestedType"]
    return response
