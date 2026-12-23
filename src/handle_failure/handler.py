"""Record a failed incident workflow and notify its operators."""

import json
import logging
import os
import re
from datetime import datetime, timezone

import boto3


logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

REPORT_ID_PATTERN = re.compile(r"[A-Za-z0-9_-]{1,80}")
ERROR_CODE_PATTERN = re.compile(r"[A-Za-z0-9_.:-]{1,128}")
EXECUTION_ARN_PATTERN = re.compile(
    r"arn:aws:states:us-east-1:[0-9]{12}:execution:[A-Za-z0-9_:.=-]+"
)


def lambda_handler(event: dict, context: object) -> dict:
    """Accept the report ID, execution ARN and error object from Step Functions."""
    if not isinstance(event, dict):
        raise ValueError("event must be a JSON object")

    report_id = event.get("reportId")
    if not isinstance(report_id, str) or not REPORT_ID_PATTERN.fullmatch(report_id):
        raise ValueError("reportId is missing or invalid")

    execution_arn = event.get("executionArn")
    if not isinstance(execution_arn, str) or not EXECUTION_ARN_PATTERN.fullmatch(execution_arn):
        raise ValueError("executionArn must identify an execution in us-east-1")

    error = event.get("error")
    error_code = error.get("Error") if isinstance(error, dict) else None
    if not isinstance(error_code, str) or not ERROR_CODE_PATTERN.fullmatch(error_code):
        raise ValueError("error.Error must contain a valid error code")

    table_name = os.environ.get("REPORTS_TABLE", "").strip()
    if not table_name:
        raise RuntimeError("REPORTS_TABLE is not configured")
    topic_arn = os.environ.get("FAILURE_TOPIC_ARN", "").strip()
    if not topic_arn:
        raise RuntimeError("FAILURE_TOPIC_ARN is not configured")

    updated_at = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    table = boto3.resource("dynamodb").Table(table_name)
    table.update_item(
        Key={"PK": f"REPORT#{report_id}", "SK": "METADATA"},
        ConditionExpression="attribute_exists(PK) AND attribute_exists(SK)",
        UpdateExpression=(
            "SET #status = :failed, updatedAt = :updated, "
            "failureCode = :error, failedExecutionArn = :execution"
        ),
        ExpressionAttributeNames={"#status": "status"},
        ExpressionAttributeValues={
            ":failed": "FAILED",
            ":updated": updated_at,
            ":error": error_code,
            ":execution": execution_arn,
        },
    )
    logger.info("Recorded workflow failure reportId=%s executionArn=%s", report_id, execution_arn)

    alert = {
        "reportId": report_id,
        "status": "FAILED",
        "failureCode": error_code,
        "executionArn": execution_arn,
    }
    response = boto3.client("sns").publish(
        TopicArn=topic_arn,
        Subject="SmartCity workflow failed",
        Message=json.dumps(alert),
    )
    message_id = response["MessageId"]
    logger.info("Published workflow alert reportId=%s messageId=%s", report_id, message_id)
    return {**alert, "updatedAt": updated_at, "notificationMessageId": message_id}
