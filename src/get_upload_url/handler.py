"""Generate a presigned S3 PUT URL for incident image uploads."""

import json
import os
import re
import uuid
from typing import Any, Dict, Optional

import boto3
from botocore.config import Config


s3 = boto3.client("s3", config=Config(signature_version="s3v4"))

BUCKET_NAME = os.environ.get("UPLOAD_BUCKET_NAME") or os.environ.get("BUCKET_NAME")
MAX_URL_TTL_SECONDS = 300
CORS_ALLOW_ORIGIN = os.environ.get("CORS_ALLOW_ORIGIN", "http://localhost:5173")

# The object key is intentionally .jpg, so only JPEG uploads are accepted.
ALLOWED_CONTENT_TYPES = {"image/jpeg"}


def _response(status_code: int, body: Dict[str, Any]) -> Dict[str, Any]:
    """Return an API Gateway proxy response."""
    return {
        "statusCode": status_code,
        "headers": {
            "Content-Type": "application/json",
            "Cache-Control": "no-store",
            "Access-Control-Allow-Origin": CORS_ALLOW_ORIGIN,
            "Access-Control-Allow-Headers": "Content-Type",
            "Access-Control-Allow-Methods": "GET,OPTIONS",
        },
        "body": "" if status_code == 204 else json.dumps(body),
    }


def _query_parameter(event: Dict[str, Any], name: str) -> Optional[str]:
    """Read a query parameter from REST or HTTP API Gateway events."""
    query_parameters = event.get("queryStringParameters") or {}
    value = query_parameters.get(name)
    return value.strip() if isinstance(value, str) else None


def _safe_report_id(report_id: str) -> str:
    """Keep an optional report id safe to use as part of an S3 object key."""
    cleaned = re.sub(r"[^A-Za-z0-9_-]", "-", report_id).strip("-")
    return cleaned[:100]


def lambda_handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """Return a presigned PUT URL; the image bytes never pass through API Gateway."""
    method = event.get("requestContext", {}).get("http", {}).get("method") or event.get("httpMethod")
    if method == "OPTIONS":
        return _response(204, {})

    if not BUCKET_NAME:
        return _response(500, {"message": "UPLOAD_BUCKET_NAME is not configured"})

    content_type = _query_parameter(event, "content_type")
    if content_type not in ALLOWED_CONTENT_TYPES:
        return _response(
            400,
            {
                "message": "Unsupported content_type. Only image/jpeg is allowed.",
                "allowed_content_types": sorted(ALLOWED_CONTENT_TYPES),
            },
        )

    report_id = _query_parameter(event, "report_id")
    name_prefix = _safe_report_id(report_id) if report_id else "report"
    if not name_prefix:
        name_prefix = "report"
    s3_key = f"uploads/{name_prefix}-{uuid.uuid4().hex}.jpg"

    try:
        expires_in = int(os.environ.get("PRESIGNED_URL_EXPIRES_IN", str(MAX_URL_TTL_SECONDS)))
    except ValueError:
        return _response(500, {"message": "Invalid upload URL expiration configuration"})
    if not 1 <= expires_in <= MAX_URL_TTL_SECONDS:
        return _response(500, {"message": "Invalid upload URL expiration configuration"})

    try:
        upload_url = s3.generate_presigned_url(
            ClientMethod="put_object",
            Params={
                "Bucket": BUCKET_NAME,
                "Key": s3_key,
                "ContentType": content_type,
            },
            ExpiresIn=expires_in,
            HttpMethod="PUT",
        )
    except Exception:
        # Do not expose AWS credentials or internal error details to the client.
        return _response(500, {"message": "Could not generate upload URL"})

    return _response(200, {"upload_url": upload_url, "s3_key": s3_key})
