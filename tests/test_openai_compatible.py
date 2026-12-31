"""Offline checks for the shape setting on the OpenAI-compatible image path."""

import os
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from paper2slides.generator import ContentPlan, GenerationConfig, GenerationInput, Section
from paper2slides.generator.image_generator import ImageGenerator
from paper2slides.summary import OriginalElements, PaperContent

IMAGE = "data:image/png;base64,iVBORw0KGgo="


def answer():
    message = SimpleNamespace(images=[{"image_url": {"url": IMAGE}}])
    return SimpleNamespace(choices=[SimpleNamespace(message=message)])


@patch.dict(os.environ, {}, clear=True)
class OpenAICompatibleTests(unittest.TestCase):
    def call(self, kind="slides"):
        generator = ImageGenerator(provider="openrouter", api_key="test-key", base_url="https://example.test/v1")
        with patch.object(generator.client.chat.completions, "create", return_value=answer()) as create:
            inputs = GenerationInput(GenerationConfig(), PaperContent(), OriginalElements())
            plan = ContentPlan(output_type=kind, sections=[Section("s1", "Title", "content", "Body")])
            [image] = generator.generate(plan, inputs)
        self.assertEqual(image.mime_type, "image/png")
        create.assert_called_once()
        request = create.call_args.kwargs
        return request["extra_body"], request["messages"][0]["content"][0]["text"]

    def test_request_is_unchanged_without_aspect_ratio(self):
        for ratio in ("", "  "):
            os.environ["IMAGE_GEN_ASPECT_RATIO"] = ratio
            body, prompt = self.call()
            self.assertEqual(body, {"modalities": ["image", "text"]})
            self.assertTrue(prompt.startswith("Wide landscape slide layout (16:9 aspect ratio)."))

    def test_aspect_ratio_goes_in_image_config(self):
        os.environ["IMAGE_GEN_ASPECT_RATIO"] = " 16:9 "
        self.assertEqual(
            self.call()[0], {"modalities": ["image", "text"], "image_config": {"aspect_ratio": "16:9"}}
        )

    def test_aspect_ratio_matches_slide_and_poster_prompts(self):
        for mode in ("redraw", "preserve"):
            os.environ["FIGURE_MODE"] = mode
            for kind, ratio in (("slides", "9:16"), ("poster", "1:1")):
                with self.subTest(mode=mode, kind=kind):
                    os.environ["IMAGE_GEN_ASPECT_RATIO"] = ratio
                    body, prompt = self.call(kind)
                    self.assertEqual(body["image_config"]["aspect_ratio"], ratio)
                    self.assertIn(f"({ratio} aspect ratio)", prompt)
                    self.assertNotIn("16:9", prompt)
                    self.assertNotIn("Wide landscape", prompt)
                    if kind == "poster":
                        self.assertIn("Just ONE poster", prompt)


if __name__ == "__main__":
    unittest.main()
