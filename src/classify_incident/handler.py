"""Suggest an incident type from Amazon Rekognition labels and a CSV mapping."""

from __future__ import annotations

import csv
import json
import logging
import os
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import boto3


logger = logging.getLogger()
logger.setLevel(logging.INFO)

IMAGES_BUCKET = os.environ.get("IMAGES_BUCKET")
AWS_REGION = os.environ.get("AWS_REGION") or os.environ.get("AWS_DEFAULT_REGION")
LABEL_MIN_CONFIDENCE = float(os.environ.get("LABEL_MIN_CONFIDENCE", "50"))
MAX_LABELS = int(os.environ.get("MAX_LABELS", "10"))
REPO_MAPPING_PATH = Path(__file__).resolve().parents[2] / "docs" / "label-mapping.csv"
PACKAGE_MAPPING_PATH = Path(__file__).resolve().with_name("label-mapping.csv")
DEFAULT_MAPPING_PATH = (
    PACKAGE_MAPPING_PATH if PACKAGE_MAPPING_PATH.exists() else REPO_MAPPING_PATH
)
LABEL_MAPPING_PATH = Path(
    os.environ.get("LABEL_MAPPING_PATH", DEFAULT_MAPPING_PATH)
)

_rekognition_client = None


def _rekognition() -> Any:
    global _rekognition_client
    if _rekognition_client is None:
        kwargs = {"region_name": AWS_REGION} if AWS_REGION else {}
        _rekognition_client = boto3.client("rekognition", **kwargs)
    return _rekognition_client


def _payload_from_event(event: Dict[str, Any]) -> Dict[str, Any]:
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


def _input_values(event: Dict[str, Any]) -> Tuple[Optional[str], str]:
    payload = _payload_from_event(event)
    report_id = payload.get("reportId") or payload.get("report_id")
    image_key = (
        payload.get("imageKey")
        or payload.get("image_key")
        or payload.get("s3_key")
    )

    if report_id is not None and (
        not isinstance(report_id, str) or not report_id.strip()
    ):
        raise ValueError("reportId must be a non-empty string")
    if not isinstance(image_key, str) or not image_key.strip():
        raise ValueError("imageKey is required")

    image_key = image_key.strip()
    path_parts = image_key.split("/")
    if (
        path_parts[0] != "uploads"
        or len(path_parts) < 2
        or any(part in {"", ".", ".."} for part in path_parts[1:])
    ):
        raise ValueError("imageKey must reference an object under uploads/")

    return (report_id.strip() if isinstance(report_id, str) else None), image_key


def _execution_arn(event: Dict[str, Any]) -> Optional[str]:
    value = event.get("executionArn") if isinstance(event, dict) else None
    return value.strip() if isinstance(value, str) and value.strip() else None


def _load_mapping() -> Dict[str, Dict[str, str]]:
    mapping: Dict[str, Dict[str, str]] = {}
    try:
        with LABEL_MAPPING_PATH.open("r", encoding="utf-8-sig", newline="") as file:
            for row in csv.DictReader(file):
                label = (row.get("rekognition_label") or "").strip().casefold()
                incident_type = (row.get("incident_type") or "").strip()
                if label and incident_type:
                    mapping[label] = {
                        "incident_type": incident_type,
                        "note": (row.get("note") or "").strip(),
                    }
    except FileNotFoundError:
        logger.warning("Label mapping file was not found: %s", LABEL_MAPPING_PATH)
    except OSError:
        logger.exception("Could not read label mapping file: %s", LABEL_MAPPING_PATH)
    return mapping


def _normalise_labels(labels: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    normalised: List[Dict[str, Any]] = []
    for label in labels:
        name = label.get("Name")
        if not isinstance(name, str) or not name.strip():
            continue

        item: Dict[str, Any] = {"Name": name.strip()}
        confidence = label.get("Confidence")
        if confidence is not None:
            item["Confidence"] = float(confidence)
        normalised.append(item)
    return normalised


def _suggest_type(
    labels: List[Dict[str, Any]], mapping: Dict[str, Dict[str, str]]
) -> Tuple[str, Optional[float]]:
    best_match: Optional[Tuple[float, str]] = None
    for label in labels:
        mapped = mapping.get(label["Name"].casefold())
        if not mapped:
            continue

        confidence = label.get("Confidence")
        score = float(confidence) if confidence is not None else 0.0
        if best_match is None or score > best_match[0]:
            best_match = (score, mapped["incident_type"])

    if best_match is None:
        return "unknown", None
    return best_match[1], best_match[0]


def lambda_handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    if not IMAGES_BUCKET:
        raise RuntimeError("IMAGES_BUCKET is not configured")

    report_id, image_key = _input_values(event)
    execution_arn = _execution_arn(event)
    response = _rekognition().detect_labels(
        Image={"S3Object": {"Bucket": IMAGES_BUCKET, "Name": image_key}},
        MaxLabels=MAX_LABELS,
        MinConfidence=LABEL_MIN_CONFIDENCE,
    )
    labels = _normalise_labels(response.get("Labels") or [])
    suggested_type, confidence = _suggest_type(labels, _load_mapping())

    result = {
        "suggestedType": suggested_type,
        "confidence": confidence,
        "rekognitionLabels": labels,
        "imageKey": image_key,
    }
    if report_id is not None:
        result["reportId"] = report_id
    if execution_arn is not None:
        result["executionArn"] = execution_arn

    if suggested_type == "unknown":
        logger.warning(
            "No mapping found: reportId=%s executionArn=%s labelCount=%s",
            report_id,
            execution_arn or "unknown",
            len(labels),
        )
    else:
        logger.info(
            "Incident classified: reportId=%s executionArn=%s suggestedType=%s confidence=%s",
            report_id,
            execution_arn or "unknown",
            suggested_type,
            confidence,
        )

    return result
