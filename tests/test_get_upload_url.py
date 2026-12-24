import json
import sys
import unittest
from types import ModuleType
from unittest.mock import Mock, patch


boto3 = ModuleType("boto3")
boto3.client = Mock()
botocore = ModuleType("botocore")
config = ModuleType("botocore.config")
config.Config = Mock()
with patch.dict(sys.modules, {
    "boto3": boto3,
    "botocore": botocore,
    "botocore.config": config,
}):
    from src.get_upload_url import handler


class UploadUrlTests(unittest.TestCase):
    def setUp(self):
        self.sign = self.enterContext(patch.object(handler.s3, "generate_presigned_url"))
        self.sign.return_value = "https://example.com/signed"
        self.enterContext(patch.object(handler, "BUCKET_NAME", "uploads-test"))
        self.enterContext(patch.dict(handler.os.environ, clear=True))

    def invoke(self, content_type="image/jpeg"):
        return handler.lambda_handler(
            {"queryStringParameters": {"content_type": content_type}}, None
        )

    def test_signs_jpeg_put_with_short_expiration(self):
        response = self.invoke()
        self.assertEqual(response["statusCode"], 200)
        self.assertEqual(response["headers"]["Cache-Control"], "no-store")
        key = json.loads(response["body"])["s3_key"]
        self.assertRegex(key, r"^uploads/report-[0-9a-f]{32}\.jpg$")
        self.sign.assert_called_once_with(
            ClientMethod="put_object",
            Params={"Bucket": "uploads-test", "Key": key, "ContentType": "image/jpeg"},
            ExpiresIn=300,
            HttpMethod="PUT",
        )

    def test_unsupported_type_is_rejected_without_signing(self):
        self.assertEqual(self.invoke("image/png")["statusCode"], 400)
        self.sign.assert_not_called()

    def test_invalid_or_excessive_ttl_is_rejected_without_signing(self):
        for ttl in ("0", "301", "invalid"):
            with self.subTest(ttl=ttl):
                with patch.dict(handler.os.environ, {"PRESIGNED_URL_EXPIRES_IN": ttl}):
                    self.assertEqual(self.invoke()["statusCode"], 500)
        self.sign.assert_not_called()

    def test_can_issue_a_short_lived_url_for_expiration_testing(self):
        with patch.dict(handler.os.environ, {"PRESIGNED_URL_EXPIRES_IN": "15"}):
            self.assertEqual(self.invoke()["statusCode"], 200)
        self.assertEqual(self.sign.call_args.kwargs["ExpiresIn"], 15)
