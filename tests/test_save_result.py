import sys
import types
import unittest
from unittest.mock import Mock


if "boto3" not in sys.modules:
    boto3_stub = types.ModuleType("boto3")
    boto3_stub.resource = Mock()
    boto3_stub.client = Mock()
    sys.modules["boto3"] = boto3_stub

from src.save_result import handler


class SaveResultTests(unittest.TestCase):
    def setUp(self):
        handler.REPORTS_TABLE = "Reports"
        handler.SNS_TOPIC_ARN = "arn:aws:sns:us-east-1:891376926827:incident-notifications"
        handler._dynamodb_resource = Mock()
        handler._sns_client = Mock()
        self.table = Mock()
        handler._dynamodb_resource.Table.return_value = self.table
        handler._sns_client.publish.return_value = {"MessageId": "message-001"}

    def test_processed_report_updates_dynamodb_and_publishes_sns(self):
        result = handler.lambda_handler(
            {
                "reportId": "R001",
                "imageKey": "uploads/R001.jpg",
                "moderation": {"status": "PASSED"},
                "classification": {
                    "suggestedType": "flood",
                    "confidence": 94.5,
                    "rekognitionLabels": [{"Name": "Water", "Confidence": 94.5}],
                },
            },
            None,
        )

        self.assertEqual(result["reportId"], "R001")
        self.assertEqual(result["status"], "PROCESSED")
        self.table.update_item.assert_called_once()
        update_kwargs = self.table.update_item.call_args.kwargs
        self.assertEqual(update_kwargs["Key"], {"PK": "REPORT#R001", "SK": "METADATA"})
        self.assertEqual(
            update_kwargs["ExpressionAttributeValues"][":status"], "PROCESSED"
        )
        self.assertEqual(
            update_kwargs["ExpressionAttributeValues"][":confidence"],
            handler.Decimal("94.5"),
        )
        handler._sns_client.publish.assert_called_once()
        self.assertEqual(result["notificationMessageId"], "message-001")

    def test_rejected_report_updates_dynamodb_and_publishes_sns(self):
        result = handler.lambda_handler(
            {
                "reportId": "R002",
                "imageKey": "uploads/R002.jpg",
                "moderation": {
                    "status": "REJECTED",
                    "quarantineKey": "quarantine/R002.jpg",
                    "moderationLabels": [
                        {"Name": "Explicit Nudity", "Confidence": 99.1}
                    ],
                },
            },
            None,
        )

        self.assertEqual(result["status"], "REJECTED")
        update_kwargs = self.table.update_item.call_args.kwargs
        values = update_kwargs["ExpressionAttributeValues"]
        self.assertEqual(values[":status"], "REJECTED")
        self.assertEqual(values[":quarantineKey"], "quarantine/R002.jpg")
        self.assertIn(":rekognitionLabels", values)
        self.assertEqual(
            handler._sns_client.publish.call_args.kwargs["TopicArn"],
            handler.SNS_TOPIC_ARN,
        )

    def test_accepts_lambda_invoke_payload_wrappers(self):
        result = handler.lambda_handler(
            {
                "reportId": "R003",
                "imageKey": "uploads/R003.jpg",
                "moderation": {"Payload": {"status": "PASSED"}},
                "classification": {
                    "Payload": {
                        "suggestedType": "trash",
                        "confidence": 88.2,
                        "rekognitionLabels": [{"Name": "Trash", "Confidence": 88.2}],
                    }
                },
            },
            None,
        )

        self.assertEqual(result["status"], "PROCESSED")
        update_kwargs = self.table.update_item.call_args.kwargs
        values = update_kwargs["ExpressionAttributeValues"]
        self.assertEqual(values[":suggestedType"], "trash")
        self.assertEqual(values[":confidence"], handler.Decimal("88.2"))

    def test_missing_report_id_is_rejected_before_aws_calls(self):
        with self.assertRaises(ValueError):
            handler.lambda_handler({"moderation": {"status": "PASSED"}}, None)

        handler._dynamodb_resource.Table.assert_not_called()
        handler._sns_client.publish.assert_not_called()


if __name__ == "__main__":
    unittest.main()
