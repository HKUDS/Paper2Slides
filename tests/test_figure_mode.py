"""Figure mode changes prompt instructions and reference selection, never source bytes."""

import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from paper2slides.generator import ContentPlan, FigureRef, GenerationConfig, GenerationInput, Section
from paper2slides.generator.image_generator import ImageGenerator, ProcessedStyle
from paper2slides.prompts import SLIDE_LAYOUTS_ACADEMIC
from paper2slides.summary import FigureInfo, OriginalElements, PaperContent


@patch.dict(os.environ, {}, clear=True)
class FigureModeTests(unittest.TestCase):
    def setUp(self):
        self.generator = ImageGenerator(provider="google", api_key="test")

    def prompts(self, style="academic", custom=None):
        return [
            self.generator._build_slide_prompt(
                style, custom, "Panel A", SLIDE_LAYOUTS_ACADEMIC["content"], "Slide 1", "Context"
            ),
            self.generator._build_poster_prompt("Poster", style, custom, "Panel A"),
        ]

    def test_default_and_unknown_modes_retain_standard_prompts(self):
        defaults = self.prompts()
        for prompt in defaults:
            self.assertIn("REDRAW them", prompt)
        for mode in ("redraw", "other"):
            os.environ["FIGURE_MODE"] = mode
            self.assertEqual(self.prompts(), defaults)

    def test_preserve_excludes_conflicting_layout_and_chart_instructions(self):
        os.environ["FIGURE_MODE"] = " Preserve "
        custom = ProcessedStyle("minimal", "navy", "", "", True)
        for style in ("academic", "custom"):
            for prompt in self.prompts(style, custom):
                self.assertIn("Panel A", prompt)
                self.assertIn("Do not redraw", prompt)
                self.assertIn("scale bar", prompt)
                self.assertNotIn("REDRAW", prompt)
                self.assertNotIn("BLEND", prompt)
                self.assertNotIn("polish them", prompt)
                if style == "custom":
                    self.assertIn("navy", prompt)

    @patch.object(ImageGenerator, "_call_model", return_value=(b"render", "image/png"))
    def test_preserve_checks_later_sections_before_rendering(self, render):
        os.environ["FIGURE_MODE"] = "preserve"
        sections = [Section(str(i), "Title", "content", "Body") for i in range(1, 4)]
        sections[-1].figures = [FigureRef("Panel A")]
        with tempfile.TemporaryDirectory() as tmp:
            inputs = GenerationInput(GenerationConfig(), PaperContent(), OriginalElements(base_path=tmp))
            Path(tmp, "empty.png").touch()
            Path(tmp, "folder.png").mkdir()
            for kind in ("slides", "poster"):
                for path in ("missing.png", "folder.png", "empty.png", None):
                    with self.subTest(kind=kind, path=path):
                        index = {"Panel A": FigureInfo("Panel A", "", path)} if path else {}
                        plan = ContentPlan(output_type=kind, sections=sections, figures_index=index)
                        with self.assertRaisesRegex(ValueError, "section 3.*Panel A"):
                            self.generator.generate(plan, inputs)
                        render.assert_not_called()

    @patch.object(ImageGenerator, "_call_model", return_value=(b"render", "image/png"))
    def test_only_referenced_figures_are_required_in_preserve_mode(self, render):
        section = Section("s1", "Title", "content", "Body", figures=[FigureRef("A")])
        index = {"A": FigureInfo("A", "", "a.png"), "B": FigureInfo("B", "", "missing.png")}
        plan = ContentPlan(output_type="slides", sections=[section], figures_index=index)
        with tempfile.TemporaryDirectory() as tmp:
            inputs = GenerationInput(GenerationConfig(), PaperContent(), OriginalElements(base_path=tmp))
            Path(tmp, "a.png").write_bytes(b"original")
            os.environ["FIGURE_MODE"] = "preserve"
            self.generator.generate(plan, inputs)
            self.assertEqual([img["figure_id"] for img in render.call_args.args[1]], ["A"])

            os.environ["FIGURE_MODE"] = "redraw"
            section.figures = [FigureRef("B")]
            self.generator.generate(plan, inputs)
            self.assertEqual(render.call_args.args[1], [])

    def test_only_original_references_go_to_preserve_renderer(self):
        panels = [{"figure_id": "A", "base64": "original", "mime_type": "image/png"}]
        sections = [Section(str(i), "Title", "content", "Body") for i in range(3)]
        sections[-1].figures = [FigureRef("A")]
        plan = ContentPlan(output_type="slides", sections=sections)
        for mode in ("preserve", "redraw"):
            os.environ["FIGURE_MODE"] = mode
            with patch.object(
                self.generator, "_call_model", return_value=(b"render", "image/png")
            ) as render:
                self.generator._generate_slides(plan, "academic", None, "Deck", panels, 2)
            references = render.call_args_list[-1].args[1]
            if mode == "preserve":
                self.assertEqual(references, panels)
            else:
                self.assertEqual(references[0]["figure_id"], "Reference Slide")
                self.assertEqual(references[1:], panels)
