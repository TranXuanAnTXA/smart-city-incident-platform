import csv
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest.mock import Mock


if "boto3" not in sys.modules:
    boto3_stub = types.ModuleType("boto3")
    boto3_stub.client = Mock()
    boto3_stub.resource = Mock()
    sys.modules["boto3"] = boto3_stub

from src.classify_incident import handler


class ClassifyIncidentTests(unittest.TestCase):
    def setUp(self):
        handler.IMAGES_BUCKET = "smartcity-incident-images-test"
        handler.AWS_REGION = "us-east-1"
        handler.LABEL_MIN_CONFIDENCE = 50.0
        handler.MAX_LABELS = 10
        handler._rekognition_client = Mock()

        self.mapping_file = tempfile.NamedTemporaryFile(
            mode="w", suffix=".csv", newline="", delete=False
        )
        writer = csv.DictWriter(
            self.mapping_file,
            fieldnames=["rekognition_label", "incident_type", "priority", "note"],
        )
        writer.writeheader()
        writer.writerows(
            [
                {
                    "rekognition_label": "Road",
                    "incident_type": "road_hazard",
                    "priority": "medium",
                    "note": "Confirmed for this test",
                },
                {
                    "rekognition_label": "Flood",
                    "incident_type": "flood",
                    "priority": "high",
                    "note": "",
                },
                {
                    "rekognition_label": "Trash",
                    "incident_type": "trash",
                    "priority": "medium",
                    "note": "",
                },
            ]
        )
        self.mapping_file.close()
        handler.LABEL_MAPPING_PATH = Path(self.mapping_file.name)

    def tearDown(self):
        Path(self.mapping_file.name).unlink(missing_ok=True)

    def test_returns_highest_confidence_mapped_type_and_all_labels(self):
        handler._rekognition_client.detect_labels.return_value = {
            "Labels": [
                {"Name": "Road", "Confidence": 91.25},
                {"Name": "Tar", "Confidence": 88.0},
            ]
        }

        result = handler.lambda_handler(
            {"reportId": "R001", "imageKey": "uploads/pothole-01.jpg"}, None
        )

        self.assertEqual(result["suggestedType"], "road_hazard")
        self.assertEqual(result["confidence"], 91.25)
        self.assertEqual(
            result["rekognitionLabels"],
            [
                {"Name": "Road", "Confidence": 91.25},
                {"Name": "Tar", "Confidence": 88.0},
            ],
        )
        handler._rekognition_client.detect_labels.assert_called_once_with(
            Image={
                "S3Object": {
                    "Bucket": "smartcity-incident-images-test",
                    "Name": "uploads/pothole-01.jpg",
                }
            },
            MaxLabels=10,
            MinConfidence=50.0,
        )

    def test_returns_unknown_when_no_label_has_a_mapping(self):
        handler._rekognition_client.detect_labels.return_value = {
            "Labels": [{"Name": "Path", "Confidence": 96.5}]
        }

        result = handler.lambda_handler(
            {"reportId": "R002", "imageKey": "uploads/control-01.jpg"}, None
        )

        self.assertEqual(result["suggestedType"], "unknown")
        self.assertIsNone(result["confidence"])
        self.assertEqual(
            result["rekognitionLabels"],
            [{"Name": "Path", "Confidence": 96.5}],
        )


if __name__ == "__main__":
    unittest.main()
