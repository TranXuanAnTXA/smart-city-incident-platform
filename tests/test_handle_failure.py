import json
import sys
import unittest
from types import ModuleType
from unittest.mock import Mock, patch


boto3 = ModuleType("boto3")
boto3.resource = Mock()
boto3.client = Mock()
with patch.dict(sys.modules, {"boto3": boto3}):
    from src.handle_failure import handler


class HandleFailureTests(unittest.TestCase):
    def setUp(self):
        self.topic = "arn:aws:sns:us-east-1:123456789012:incident-workflow-alerts"
        self.execution = "arn:aws:states:us-east-1:123456789012:execution:reports:report-R001"
        self.event = {
            "reportId": "R001",
            "executionArn": self.execution,
            "error": {"Error": "ClientError", "Cause": "private@example.com"},
        }
        self.aws = Mock()
        self.update = self.aws.resource.return_value.Table.return_value.update_item
        self.publish = self.aws.client.return_value.publish
        self.publish.return_value = {"MessageId": "alert-001"}
        self.enterContext(patch.object(boto3, "resource", self.aws.resource))
        self.enterContext(patch.object(boto3, "client", self.aws.client))
        self.enterContext(patch.dict("os.environ", {
            "REPORTS_TABLE": "Reports",
            "FAILURE_TOPIC_ARN": self.topic,
        }))

    def test_records_failed_before_publishing_sanitized_alert(self):
        with self.assertLogs(handler.logger, level="INFO") as logs:
            result = handler.lambda_handler(self.event, None)

        self.assertEqual(result["status"], "FAILED")
        self.assertEqual(result["notificationMessageId"], "alert-001")
        self.assertNotIn(self.event["error"]["Cause"], "\n".join(logs.output))
        call_names = [call[0] for call in self.aws.mock_calls]
        self.assertLess(call_names.index("resource().Table().update_item"),
                        call_names.index("client().publish"))
        args = self.update.call_args.kwargs
        self.assertEqual(args["Key"], {"PK": "REPORT#R001", "SK": "METADATA"})
        self.assertEqual(args["ConditionExpression"], "attribute_exists(PK) AND attribute_exists(SK)")
        values = args["ExpressionAttributeValues"]
        self.assertEqual(values[":failed"], "FAILED")
        self.assertEqual(values[":error"], "ClientError")
        self.assertEqual(values[":execution"], self.execution)
        self.assertTrue(values[":updated"].endswith("Z"))
        alert = self.publish.call_args.kwargs
        self.assertEqual(alert["TopicArn"], self.topic)
        self.assertEqual(json.loads(alert["Message"]), {
            "reportId": "R001",
            "status": "FAILED",
            "failureCode": "ClientError",
            "executionArn": self.execution,
        })

    def test_missing_report_id_stops_before_aws_calls(self):
        del self.event["reportId"]
        with self.assertRaisesRegex(ValueError, "reportId"):
            handler.lambda_handler(self.event, None)
        self.aws.resource.assert_not_called()
        self.aws.client.assert_not_called()

    def test_missing_topic_stops_before_writing(self):
        with patch.dict("os.environ", {"FAILURE_TOPIC_ARN": ""}):
            with self.assertRaisesRegex(RuntimeError, "FAILURE_TOPIC_ARN"):
                handler.lambda_handler(self.event, None)
        self.aws.resource.assert_not_called()

    def test_rejects_free_text_as_error_code(self):
        self.event["error"]["Error"] = "private@example.com"
        with self.assertRaisesRegex(ValueError, "error.Error"):
            handler.lambda_handler(self.event, None)
        self.aws.resource.assert_not_called()
        self.aws.client.assert_not_called()

    def test_failed_write_does_not_publish_successful_recording(self):
        self.update.side_effect = RuntimeError("update rejected")
        with self.assertRaisesRegex(RuntimeError, "update rejected"):
            handler.lambda_handler(self.event, None)
        self.publish.assert_not_called()

    def test_publish_failure_is_visible_to_step_functions(self):
        self.publish.side_effect = RuntimeError("publish failed")
        with self.assertRaisesRegex(RuntimeError, "publish failed"):
            handler.lambda_handler(self.event, None)
        self.update.assert_called_once()
