"""Offline checks for the shape setting on the OpenAI-compatible image path."""

import os
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from paper2slides.generator.image_generator import ImageGenerator

IMAGE = "data:image/png;base64,iVBORw0KGgo="


def answer():
    message = SimpleNamespace(images=[{"image_url": {"url": IMAGE}}])
    return SimpleNamespace(choices=[SimpleNamespace(message=message)])


@patch.dict(os.environ, {}, clear=True)
class OpenAICompatibleTests(unittest.TestCase):
    def call(self):
        generator = ImageGenerator(provider="openrouter", api_key="test-key", base_url="https://example.test/v1")
        with patch.object(generator.client.chat.completions, "create", return_value=answer()) as create:
            data, mime = generator._call_model("A slide", [])
        self.assertEqual(mime, "image/png")
        create.assert_called_once()
        return create.call_args.kwargs["extra_body"]

    def test_request_is_unchanged_without_aspect_ratio(self):
        self.assertEqual(self.call(), {"modalities": ["image", "text"]})

    def test_aspect_ratio_goes_in_image_config(self):
        os.environ["IMAGE_GEN_ASPECT_RATIO"] = " 16:9 "
        self.assertEqual(
            self.call(), {"modalities": ["image", "text"], "image_config": {"aspect_ratio": "16:9"}}
        )


if __name__ == "__main__":
    unittest.main()
