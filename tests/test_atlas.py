"""Offline request and retry checks for the opt-in Atlas provider."""

import base64
import os
import unittest
from unittest.mock import Mock, patch

import requests

from paper2slides.generator import atlas
from paper2slides.generator.image_generator import ImageGenerator

PNG = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII="
)
OUTPUT = "https://cdn.example/result.png?signature=private"


def prediction(**data):
    return Mock(status_code=200, json=lambda: {"data": data})


@patch.dict(os.environ, {"IMAGE_GEN_BASE_URL": "", "IMAGE_GEN_MODEL": ""}, clear=True)
class AtlasTests(unittest.TestCase):
    def setUp(self):
        self.generator = ImageGenerator(provider="atlas", api_key="test-key")
        self.post = self._patch("requests.post")
        self.get = self._patch("requests.get")
        self._patch("time.sleep")
        self.post.return_value = prediction(id="job-1")
        self.complete = prediction(status="completed", outputs=[OUTPUT])

    def _patch(self, name):
        change = patch(name)
        self.addCleanup(change.stop)
        return change.start()

    def test_transient_failures_never_resubmit_or_forward_the_key(self):
        self.get.side_effect = [
            Mock(status_code=503),
            requests.Timeout(),
            prediction(status="processing"),
            self.complete,
            Mock(status_code=200, content=PNG),
        ]
        self.assertEqual(self.generator._call_model("A slide", []), (PNG, "image/png"))
        self.post.assert_called_once()
        self.assertEqual(self.post.call_args.args[0], atlas.DEFAULT_BASE_URL + "/generateImage")
        payload = self.post.call_args.kwargs["json"]
        self.assertEqual(payload["model"], "bytedance/seedream-v4")
        self.assertNotIn("images", payload)
        for call in self.get.call_args_list[:-1]:
            self.assertTrue(call.args[0].endswith("/prediction/job-1"))
            self.assertEqual(call.kwargs["headers"]["Authorization"], "Bearer test-key")
        download = self.get.call_args
        self.assertEqual(download.args[0], OUTPUT)
        self.assertNotIn("Authorization", download.kwargs["headers"])

    def test_reference_images_use_edit_task_and_ordered_array(self):
        self.get.side_effect = [self.complete, Mock(status_code=200, content=PNG)]
        references = [{"mime_type": "image/png", "base64": code} for code in ["AA==", "AQ=="]]
        os.environ["IMAGE_GEN_SIZE"] = "1920x1080"
        self.generator._call_model("Illustrate", references)
        payload = self.post.call_args.kwargs["json"]
        self.assertEqual(payload["model"], "bytedance/seedream-v4/edit")
        self.assertEqual(payload["size"], "1920*1080")
        self.assertEqual(
            payload["images"], ["data:image/png;base64,AA==", "data:image/png;base64,AQ=="]
        )

    def test_preserve_model_variants_and_runtime_aspect_ratio(self):
        self.assertEqual(
            atlas._edit_model("vendor/model/sequential"), "vendor/model/edit-sequential"
        )
        self.assertEqual(atlas._edit_model("vendor/model/edit-fast"), "vendor/model/edit-fast")
        self.assertEqual(
            atlas._edit_model("vendor/model/text-to-image-fast"), "vendor/model/edit-fast"
        )
        os.environ["IMAGE_GEN_ASPECT_RATIO"] = "3:2"
        payload = atlas._payload(
            "google/nano-banana-pro/text-to-image",
            "a",
            [{"mime_type": "image/png", "base64": "AA=="}],
        )
        self.assertEqual(payload["model"], "google/nano-banana-pro/edit")
        self.assertEqual(payload["aspect_ratio"], "3:2")
        self.assertNotIn("size", payload)

    def test_bad_auth_never_polls_or_repeats_post(self):
        self.post.return_value = Mock(status_code=401, text="private")
        with self.assertRaisesRegex(RuntimeError, "HTTP 401"):
            self.generator._call_model("a", [])
        self.post.assert_called_once()
        self.get.assert_not_called()

    def test_missing_key_never_submits(self):
        with self.assertRaisesRegex(ValueError, "IMAGE_GEN_API_KEY"):
            ImageGenerator(provider="atlas")._call_model("a", [])
        self.post.assert_not_called()

    def test_nonrecoverable_errors_stop_polling(self):
        for result in [
            prediction(status="failed"),
            prediction(status="completed", outputs=[]),
            Mock(status_code=403),
        ]:
            self.get.reset_mock()
            self.post.reset_mock()
            self.get.return_value = result
            with self.assertRaises(RuntimeError):
                self.generator._call_model("a", [])
            self.post.assert_called_once()
            self.get.assert_called_once()

    def test_repeated_service_failure_is_bounded(self):
        self.get.return_value = Mock(status_code=503)
        with self.assertRaisesRegex(RuntimeError, "polling failed"):
            self.generator._call_model("a", [])
        self.post.assert_called_once()
        self.assertEqual(self.get.call_count, 3)

    @patch("paper2slides.generator.atlas.time.monotonic", side_effect=[0, 1, 2, 601])
    def test_deadline_does_not_resubmit(self, clock):
        self.get.return_value = prediction(status="queued")
        with self.assertRaises(TimeoutError):
            self.generator._call_model("a", [])
        self.post.assert_called_once()
        self.get.assert_called_once()

    def test_invalid_image_response_is_rejected(self):
        self.get.side_effect = [self.complete, Mock(status_code=200, content=b"not an image")]
        with self.assertRaisesRegex(RuntimeError, "invalid image"):
            self.generator._call_model("a", [])
        self.post.assert_called_once()

    def test_download_errors_do_not_expose_signed_urls(self):
        self.get.side_effect = [self.complete, requests.ConnectionError(OUTPUT)]
        with self.assertRaises(RuntimeError) as error:
            self.generator._call_model("a", [])
        self.assertNotIn("private", str(error.exception))
        self.post.assert_called_once()

    def test_existing_providers_do_not_call_atlas(self):
        with patch("paper2slides.generator.image_generator.OpenAI"):
            for provider in ("google", "openrouter"):
                generator = ImageGenerator(provider=provider, api_key="test-key")
                with patch.object(generator, "_call_model_" + provider) as dispatch:
                    generator._call_model("a", [])
                    dispatch.assert_called_once_with("a", [])
        self.post.assert_not_called()
