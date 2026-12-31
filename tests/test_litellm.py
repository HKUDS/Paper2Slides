"""Offline checks for the opt-in LiteLLM image provider against a local images API."""

import base64
import importlib.util
import json
import os
import sys
import threading
import unittest
from email.parser import BytesParser
from email.policy import HTTP
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest.mock import Mock, patch

from paper2slides.generator.image_generator import ImageGenerator

PNG = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII="
)
MODEL = "openai/gpt-image-1"
REFERENCE = [{"mime_type": "image/png", "base64": base64.b64encode(PNG).decode()}]


class ImagesAPI(BaseHTTPRequestHandler):
    """Records each request and answers with the next queued (status, body)."""

    requests = []
    replies = []

    def do_POST(self):
        body = self.rfile.read(int(self.headers["Content-Length"]))
        type(self).requests.append((self.path, dict(self.headers), body))
        status, reply = type(self).replies.pop(0)
        data = json.dumps(reply).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args):
        pass


def image_reply(**image):
    return 200, {"created": 0, "data": [image]}


def multipart(headers, body):
    """Parse a multipart/form-data body into (name, filename, payload) parts."""
    message = BytesParser(policy=HTTP).parsebytes(
        f"Content-Type: {headers['Content-Type']}\r\n\r\n".encode() + body
    )
    return [
        (part.get_param("name", header="content-disposition"), part.get_filename(), part.get_payload(decode=True))
        for part in message.iter_parts()
    ]


@unittest.skipUnless(importlib.util.find_spec("litellm"), "requires requirements-litellm.txt")
@patch.dict(os.environ, {"LITELLM_LOCAL_MODEL_COST_MAP": "True"}, clear=True)
class LiteLLMImageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), ImagesAPI)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.api_base = f"http://127.0.0.1:{cls.server.server_port}/v1"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def setUp(self):
        ImagesAPI.requests.clear()
        ImagesAPI.replies.clear()
        self.generator = ImageGenerator(
            provider="litellm", api_key="sk-test", base_url=self.api_base, model=MODEL
        )

    def test_prompt_only_generates_through_images_api(self):
        ImagesAPI.replies.append(image_reply(b64_json=base64.b64encode(PNG).decode()))
        os.environ["IMAGE_GEN_SIZE"] = "1536x1024"
        self.assertEqual(self.generator._call_model("A slide", []), (PNG, "image/png"))
        [(path, headers, body)] = ImagesAPI.requests
        self.assertEqual(path, "/v1/images/generations")
        self.assertEqual(headers["Authorization"], "Bearer sk-test")
        sent = json.loads(body)
        self.assertEqual(sent["model"], "gpt-image-1")
        self.assertEqual(sent["prompt"], "A slide")
        self.assertEqual(sent["size"], "1536x1024")

    def test_reference_figures_are_sent_to_edit_api_in_order(self):
        ImagesAPI.replies.append(image_reply(b64_json=base64.b64encode(PNG).decode()))
        references = [
            {"mime_type": "image/png", "base64": base64.b64encode(PNG).decode(), "figure_id": "Figure 1", "caption": "Pipeline"},
            {"mime_type": "image/png", "base64": ""},
            {"mime_type": "image/png", "base64": base64.b64encode(PNG).decode(), "figure_id": "Table 2"},
        ]
        self.assertEqual(self.generator._call_model("Illustrate", references), (PNG, "image/png"))
        [(path, headers, body)] = ImagesAPI.requests
        self.assertEqual(path, "/v1/images/edits")
        parts = multipart(headers, body)
        files = [(name, payload) for name, filename, payload in parts if filename]
        self.assertEqual(files, [("image[]", PNG), ("image[]", PNG)])
        fields = {name: payload.decode() for name, filename, payload in parts if not filename}
        self.assertEqual(fields["model"], "gpt-image-1")
        self.assertEqual(
            fields["prompt"],
            "Illustrate\n\nImage 1 is [Figure 1]: Pipeline\nImage 2 is [Table 2]",
        )

    def test_generation_does_not_multiply_sdk_retries(self):
        import litellm

        # Count actual requests, including retries inside the OpenAI SDK.
        ImagesAPI.replies.extend([(503, {"error": {"message": "busy"}})] * 10)
        with self.assertRaises(litellm.ServiceUnavailableError):
            self.generator._call_model("a", [])
        self.assertGreaterEqual(len(ImagesAPI.requests), 1)
        self.assertLessEqual(len(ImagesAPI.requests), 3)

    def test_failed_edit_is_not_resubmitted(self):
        import litellm

        ImagesAPI.replies.extend([(503, {"error": {"message": "busy"}})] * 3)
        with self.assertRaises(litellm.ServiceUnavailableError):
            self.generator._call_model("a", REFERENCE)
        self.assertEqual([path for path, _, _ in ImagesAPI.requests], ["/v1/images/edits"])

    def test_auth_errors_are_not_retried(self):
        import litellm

        ImagesAPI.replies.append((401, {"error": {"message": "bad key"}}))
        with self.assertRaises(litellm.AuthenticationError):
            self.generator._call_model("a", [])
        self.assertEqual(len(ImagesAPI.requests), 1)

    def test_non_https_result_url_is_never_fetched(self):
        ImagesAPI.replies.append(image_reply(url="http://cdn.example/result.png"))
        with patch("paper2slides.generator.litellm.requests.get") as get:
            with self.assertRaisesRegex(RuntimeError, "invalid image URL"):
                self.generator._call_model("a", [])
        get.assert_not_called()

    def test_https_result_url_is_downloaded_without_the_key(self):
        ImagesAPI.replies.append(image_reply(url="https://cdn.example/result.png"))
        with patch("paper2slides.generator.litellm.requests.get") as get:
            get.return_value.status_code = 200
            get.return_value.content = PNG
            self.assertEqual(self.generator._call_model("a", []), (PNG, "image/png"))
        get.assert_called_once_with("https://cdn.example/result.png", timeout=120, allow_redirects=False)

    def test_invalid_image_bytes_are_rejected(self):
        ImagesAPI.replies.append(image_reply(b64_json=base64.b64encode(b"not an image").decode()))
        with self.assertRaisesRegex(RuntimeError, "invalid image"):
            self.generator._call_model("a", [])


@patch.dict(os.environ, {}, clear=True)
class LiteLLMConfigTests(unittest.TestCase):
    def test_missing_model_fails_before_import(self):
        with patch.dict(sys.modules, {"litellm": None}), self.assertRaisesRegex(ValueError, "IMAGE_GEN_MODEL"):
            ImageGenerator(provider="litellm")._call_model("a", [])

    def test_missing_sdk_explains_how_to_install_it(self):
        generator = ImageGenerator(provider="litellm", model=MODEL)
        with patch.dict(sys.modules, {"litellm": None}), self.assertRaisesRegex(RuntimeError, "requirements-litellm"):
            generator._call_model("a", [])

    def test_timeout_does_not_repeat_a_billable_call(self):
        generator = ImageGenerator(provider="litellm", model=MODEL)
        for refs, method in (([], "image_generation"), (REFERENCE, "image_edit")):
            with self.subTest(method=method):
                sdk = Mock(Timeout=TimeoutError)
                call = getattr(sdk, method)
                call.side_effect = TimeoutError("response lost")
                with patch.dict(sys.modules, {"litellm": sdk}), self.assertRaises(TimeoutError):
                    generator._call_model("a", refs)
                call.assert_called_once()

    def test_settings_come_from_environment_without_openrouter_defaults(self):
        os.environ.update({"IMAGE_GEN_MODEL": MODEL, "IMAGE_GEN_PROVIDER": "litellm"})
        generator = ImageGenerator()
        self.assertEqual((generator.model, generator.base_url, generator.client), (MODEL, None, None))

    def test_existing_providers_do_not_call_litellm(self):
        with patch("paper2slides.generator.image_generator.OpenAI"), patch(
            "paper2slides.generator.litellm.generate_image"
        ) as litellm_call:
            for provider in ("google", "openrouter"):
                generator = ImageGenerator(provider=provider, api_key="test-key")
                with patch.object(generator, "_call_model_" + provider):
                    generator._call_model("a", [])
        litellm_call.assert_not_called()


if __name__ == "__main__":
    unittest.main()
