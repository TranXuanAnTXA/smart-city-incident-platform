import json
import sys
import unittest
from types import ModuleType
from unittest.mock import Mock, patch


class ClientError(Exception):
    pass


class BotoCoreError(Exception):
    pass


boto3 = ModuleType("boto3")
boto3.client = Mock()
boto3.resource = Mock()
botocore = ModuleType("botocore")
botocore.exceptions = ModuleType("botocore.exceptions")
botocore.exceptions.ClientError = ClientError
botocore.exceptions.BotoCoreError = BotoCoreError
with patch.dict(sys.modules, {
    "boto3": boto3,
    "botocore": botocore,
    "botocore.exceptions": botocore.exceptions,
}):
    from src.validate_init import handler


class ValidateInitTests(unittest.TestCase):
    def setUp(self):
        self.arn = "arn:aws:states:us-east-1:123456789012:stateMachine:reports"
        self.execution_arn = "arn:aws:states:us-east-1:123456789012:execution:reports:test"
        self.payload = {
            "description": "Flooded road",
            "type": "flood",
            "lat": 10.5,
            "lng": 106.5,
            "imageKey": "uploads/test.jpg",
            "email": "test@example.com",
        }
        self.aws = Mock()
        self.table = self.aws.dynamodb.Table.return_value
        self.start = self.aws.client.return_value.start_execution
        self.start.return_value = {"executionArn": self.execution_arn}
        self.enterContext(patch.object(handler, "dynamodb", self.aws.dynamodb))
        self.enterContext(patch.object(handler.boto3, "client", self.aws.client))
        self.enterContext(patch.object(handler, "_sfn_client", None))
        self.enterContext(patch.object(handler, "REPORTS_TABLE", "Reports"))
        self.enterContext(patch.dict(handler.os.environ, {"STATE_MACHINE_ARN": self.arn}))

    def invoke(self):
        return handler.lambda_handler({"body": json.dumps(self.payload)}, None)

    def test_starts_workflow_after_writing_received(self):
        with self.assertLogs(handler.logger, level="INFO") as logs:
            response = self.invoke()
        self.assertEqual(response["statusCode"], 202)
        body = json.loads(response["body"])
        report_id = body["reportId"]
        self.assertEqual(body.get("executionArn"), self.execution_arn)
        self.assertIn(self.execution_arn, "\n".join(logs.output))
        self.assertNotIn(self.payload["email"], "\n".join(logs.output))
        self.table.put_item.assert_called_once()
        item = self.table.put_item.call_args.kwargs["Item"]
        self.assertEqual((item["reportId"], item["status"]), (report_id, "RECEIVED"))
        self.aws.client.assert_called_once_with("stepfunctions")
        self.start.assert_called_once()
        self.assertEqual(self.start.call_args.kwargs["stateMachineArn"], self.arn)
        self.assertEqual(self.start.call_args.kwargs["name"], f"report-{report_id}")
        self.assertEqual(json.loads(self.start.call_args.kwargs["input"]), {
            "reportId": report_id,
            "imageKey": self.payload["imageKey"],
        })
        self.assertLess(
            [call[0] for call in self.aws.mock_calls].index("dynamodb.Table().put_item"),
            [call[0] for call in self.aws.mock_calls].index("client().start_execution"),
        )

    def test_invalid_request_does_not_write_or_start(self):
        del self.payload["imageKey"]
        with self.assertLogs(handler.logger, level="WARNING"):
            self.assertEqual(self.invoke()["statusCode"], 400)
        self.table.put_item.assert_not_called()
        self.start.assert_not_called()

    def test_rejects_body_over_utf8_byte_limit_before_writing(self):
        payload = dict(self.payload, extra="ả" * 3000)
        with self.assertLogs(handler.logger, level="WARNING") as logs:
            response = handler.lambda_handler(
                {"body": json.dumps(payload, ensure_ascii=False)}, None
            )
        self.assertEqual(response["statusCode"], 413)
        self.assertNotIn(payload["email"], "\n".join(logs.output))
        self.table.put_item.assert_not_called()
        self.start.assert_not_called()

    def test_rejects_invalid_coordinates_and_does_not_log_field_values(self):
        self.payload.update(lat=91, lng=-181)
        with self.assertLogs(handler.logger, level="WARNING") as logs:
            response = self.invoke()
        self.assertEqual(response["statusCode"], 400)
        self.assertEqual(set(json.loads(response["body"])["errors"]), {"lat", "lng"})
        self.assertNotIn(self.payload["email"], "\n".join(logs.output))
        self.table.put_item.assert_not_called()
        self.start.assert_not_called()

    def test_reuses_step_functions_client_across_invocations(self):
        self.assertEqual(self.invoke()["statusCode"], 202)
        self.assertEqual(self.invoke()["statusCode"], 202)
        self.aws.client.assert_called_once_with("stepfunctions")
        self.assertEqual(self.start.call_count, 2)

    def test_accepts_description_at_limit_after_trimming(self):
        self.payload["description"] = " " + "ả" * 500 + " "
        self.assertEqual(self.invoke()["statusCode"], 202)
        item = self.table.put_item.call_args.kwargs["Item"]
        self.assertEqual(item["description"], "ả" * 500)

    def test_rejects_description_over_limit_before_writing(self):
        self.payload["description"] = "ả" * 501
        response = self.invoke()
        self.assertEqual(response["statusCode"], 400)
        self.assertIn("description", json.loads(response["body"])["errors"])
        self.table.put_item.assert_not_called()
        self.start.assert_not_called()

    def test_options_accepts_http_api_and_rest_api_events(self):
        for event in (
            {"requestContext": {"http": {"method": "OPTIONS"}}},
            {"httpMethod": "OPTIONS"},
        ):
            with self.subTest(event=event):
                response = handler.lambda_handler(event, None)
                self.assertEqual(response["statusCode"], 204)
                self.assertEqual(response["body"], "")
                self.assertIn("OPTIONS", response["headers"]["Access-Control-Allow-Methods"])
        self.table.put_item.assert_not_called()
        self.start.assert_not_called()

    def test_missing_state_machine_arn_does_not_write_or_start(self):
        with patch.dict(handler.os.environ, {"STATE_MACHINE_ARN": ""}):
            with self.assertLogs(handler.logger, level="ERROR"):
                self.assertEqual(self.invoke()["statusCode"], 500)
        self.table.put_item.assert_not_called()
        self.start.assert_not_called()

    def test_failed_write_does_not_start_workflow(self):
        self.table.put_item.side_effect = ClientError()
        with self.assertLogs(handler.logger, level="ERROR"):
            self.assertEqual(self.invoke()["statusCode"], 500)
        self.start.assert_not_called()

    def test_failed_start_returns_error_with_saved_report_id(self):
        self.start.side_effect = BotoCoreError()
        with self.assertLogs(handler.logger, level="ERROR"):
            response = self.invoke()
        self.assertEqual(response["statusCode"], 500)
        item = self.table.put_item.call_args.kwargs["Item"]
        self.assertEqual(json.loads(response["body"])["reportId"], item["reportId"])
