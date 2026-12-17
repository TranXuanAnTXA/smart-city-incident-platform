import unittest
import logging
import sys
import types
from unittest.mock import Mock


if "boto3" not in sys.modules:
    boto3_stub = types.ModuleType("boto3")
    boto3_stub.client = Mock()
    boto3_stub.resource = Mock()
    sys.modules["boto3"] = boto3_stub

from src.moderate_image import handler


class ModerateImageTests(unittest.TestCase):
    def setUp(self):
        handler.logger.setLevel(logging.CRITICAL)
        handler.REPORTS_TABLE = "Reports"
        handler.IMAGES_BUCKET = "smartcity-incident-images-test"
        handler.AWS_REGION = "us-east-1"

        handler._s3_client = Mock()
        handler._rekognition_client = Mock()
        handler._dynamodb_resource = Mock()
        self.table = Mock()
        handler._dynamodb_resource.Table.return_value = self.table

        self.event = {
            "reportId": "R001",
            "imageKey": "uploads/R001.jpg",
        }

    def test_clean_image_returns_passed_without_quarantine_actions(self):
        handler._rekognition_client.detect_moderation_labels.return_value = {
            "ModerationLabels": []
        }

        result = handler.lambda_handler(self.event, None)

        self.assertEqual(result["status"], "PASSED")
        self.assertEqual(result["moderationLabels"], [])
        handler._s3_client.copy_object.assert_not_called()
        handler._s3_client.delete_object.assert_not_called()
        self.table.update_item.assert_not_called()

    def test_flagged_image_is_copied_updated_then_deleted(self):
        handler._rekognition_client.detect_moderation_labels.return_value = {
            "ModerationLabels": [
                {"Name": "Explicit Nudity", "Confidence": 98.7}
            ]
        }
        operation_order = []
        handler._s3_client.copy_object.side_effect = lambda **kwargs: operation_order.append(
            "copy"
        )
        self.table.update_item.side_effect = lambda **kwargs: operation_order.append(
            "update"
        )
        handler._s3_client.delete_object.side_effect = lambda **kwargs: operation_order.append(
            "delete"
        )

        result = handler.lambda_handler(self.event, None)

        self.assertEqual(result["status"], "REJECTED")
        self.assertEqual(result["quarantineKey"], "quarantine/R001.jpg")
        self.assertEqual(operation_order, ["copy", "update", "delete"])
        handler._s3_client.copy_object.assert_called_once_with(
            Bucket="smartcity-incident-images-test",
            Key="quarantine/R001.jpg",
            CopySource={
                "Bucket": "smartcity-incident-images-test",
                "Key": "uploads/R001.jpg",
            },
        )
        update_kwargs = self.table.update_item.call_args.kwargs
        self.assertEqual(update_kwargs["Key"], {"PK": "REPORT#R001", "SK": "METADATA"})
        self.assertIn(":rejected", update_kwargs["ExpressionAttributeValues"])
        self.assertEqual(
            update_kwargs["ExpressionAttributeValues"][":rejected"], "REJECTED"
        )
        handler._s3_client.delete_object.assert_called_once_with(
            Bucket="smartcity-incident-images-test",
            Key="uploads/R001.jpg",
        )

    def test_copy_failure_does_not_update_or_delete(self):
        handler._rekognition_client.detect_moderation_labels.return_value = {
            "ModerationLabels": [{"Name": "Violence", "Confidence": 91.0}]
        }
        handler._s3_client.copy_object.side_effect = RuntimeError("copy failed")

        with self.assertRaises(RuntimeError):
            handler.lambda_handler(self.event, None)

        self.table.update_item.assert_not_called()
        handler._s3_client.delete_object.assert_not_called()

    def test_update_failure_does_not_delete_original(self):
        handler._rekognition_client.detect_moderation_labels.return_value = {
            "ModerationLabels": [{"Name": "Drugs", "Confidence": 88.0}]
        }
        self.table.update_item.side_effect = RuntimeError("update failed")

        with self.assertRaises(RuntimeError):
            handler.lambda_handler(self.event, None)

        handler._s3_client.copy_object.assert_called_once()
        handler._s3_client.delete_object.assert_not_called()

    def test_delete_failure_is_not_reported_as_success(self):
        handler._rekognition_client.detect_moderation_labels.return_value = {
            "ModerationLabels": [{"Name": "Violence", "Confidence": 88.0}]
        }
        handler._s3_client.delete_object.side_effect = RuntimeError("delete failed")

        with self.assertRaises(RuntimeError):
            handler.lambda_handler(self.event, None)


if __name__ == "__main__":
    unittest.main()
