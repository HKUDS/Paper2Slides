"""MinerU recovery must stay within the current file and parsing attempt."""

import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

from paper2slides.core.stages.rag_stage import _parse_fast_documents, _replace_images_with_base64
from paper2slides.raganything.parser import MineruExecutionError, MineruParser
from paper2slides.summary import extract_tables_and_figures


class ParserRecoveryTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.paper = self.root / "paper.pdf"
        self.paper.touch()
        self.output = self.root / "out"
        self.output.mkdir()

    def test_do_not_mix_markdown_and_images_from_different_layouts(self):
        doc = self.output / "paper"
        (doc / "auto").mkdir(parents=True)
        (doc / "auto/paper.md").write_text("Current document")
        (doc / "vlm").mkdir()
        (doc / "vlm/paper_content_list.json").write_text('[{"type":"image","img_path":"old.png"}]')
        blocks, markdown = MineruParser._read_output_files(self.output, "paper")
        self.assertEqual(markdown, "Current document")
        self.assertEqual(blocks[0]["text"], markdown)

    def test_prefer_native_blocks_when_v2_also_exists(self):
        (self.output / "paper_content_list_v2.json").write_text('[[{"type":"paragraph"}]]')
        (self.output / "paper_content_list.json").write_text('[{"type":"text","text":"A result"}]')
        blocks, markdown = MineruParser._read_output_files(self.output, "paper")
        self.assertEqual(blocks[0]["text"], markdown)
        self.assertEqual(markdown, "A result")

    @patch.object(MineruParser, "_mineru_cli_style", "legacy")
    def test_retry_once_for_missing_output_even_with_stale_markdown(self):
        (self.output / "other.md").write_text("Other paper")
        (self.output / "paper.md").write_text("Old version")

        def execute(command):
            if "-b" not in command:
                return 1, ["first attempt failed"]
            self.assertEqual(command[-2:], ["-b", "pipeline"])
            bundle = self.output / "paper/auto"
            bundle.mkdir(parents=True)
            blocks = [{"type": "text", "text": "New version"}]
            (bundle / "paper_content_list.json").write_text(json.dumps(blocks))
            return 0, ["nonfatal error"]

        with patch.object(MineruParser, "_execute_mineru", side_effect=execute) as run:
            result = MineruParser().parse_pdf(self.paper, self.output)
        self.assertEqual(run.call_count, 2)
        self.assertEqual(result[0]["text"], "New version")
        self.assertEqual((self.output / "paper/auto/paper.md").read_text().strip(), "New version")

    @patch.object(MineruParser, "_mineru_cli_style", "legacy")
    def test_respect_explicit_backend_on_failure(self):
        with patch.object(MineruParser, "_execute_mineru", return_value=(1, ["bad page"])) as run:
            with self.assertRaisesRegex(MineruExecutionError, "bad page"):
                MineruParser().parse_pdf(self.paper, self.output, backend="pipeline")
        run.assert_called_once()

    def test_parse_cli_respects_page_limits(self):
        cmd = MineruParser._build_parse_cmd(self.paper, self.output, start_page=1, end_page=4)
        self.assertEqual(cmd[cmd.index("--pages") + 1], "2-5")

    @patch.object(MineruParser, "_mineru_cli_style", "parse")
    def test_markdown_only_cli_returns_indexable_content(self):
        def execute(cmd):
            self.assertIn("all", cmd)
            Path(cmd[cmd.index("-o") + 1]).write_text("All pages")
            return 0, []

        with patch.object(MineruParser, "_execute_mineru", side_effect=execute):
            blocks = MineruParser().parse_pdf(self.paper, self.output)
        self.assertEqual(blocks[0]["text"], "All pages")

    def test_fast_mode_does_not_query_stale_outputs_on_failure(self):
        (self.output / "paper.md").write_text("Old paper")
        parser = Mock()
        parser.process_batch.return_value = SimpleNamespace(
            successful_files=[], failed_files=["paper.pdf"], errors={"paper.pdf": "bad page"}
        )
        with self.assertRaisesRegex(ValueError, "No markdown files generated.*bad page"):
            _parse_fast_documents(parser, self.paper, self.output)

    def test_fast_mode_keeps_text_and_skips_failed_pdf_in_mixed_batch(self):
        text = self.root / "paper.txt"
        text.write_text("Original text")
        good = self.root / "second.pdf"
        parser = Mock()
        parser.filter_supported_files.return_value = list(map(str, [text, self.paper, good]))

        def parse(**kwargs):
            self.assertNotIn(str(text), kwargs["file_paths"])
            (self.output / "paper.md").write_text("Partial output")
            (self.output / "second.md").write_text("Good output")
            return SimpleNamespace(
                successful_files=[str(good)],
                failed_files=[str(self.paper)],
                errors={str(self.paper): "bad page"},
            )

        parser.process_batch.side_effect = parse
        result = _parse_fast_documents(parser, self.root, self.output)
        self.assertCountEqual(result, [str(text), str(self.output / "second.md")])

    def test_source_markdown_uses_its_local_images_only(self):
        source = self.root / "paper.md"
        source.write_text("![local](figure.png)")
        (self.root / "figure.png").write_bytes(b"png")
        parser = Mock()
        self.assertEqual(_parse_fast_documents(parser, source, self.output), [str(source)])
        parser.process_batch.assert_not_called()
        _, count = _replace_images_with_base64(source.read_text(), str(self.root))
        self.assertEqual(count, 1)
        _, count = _replace_images_with_base64("![outside](../figure.png)", str(self.output))
        self.assertEqual(count, 0)
        source.write_text("![outside](images/../../outside.png)")
        self.assertEqual(extract_tables_and_figures(str(source)).figures, [])
