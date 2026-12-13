"""Exercise the model settings at the requests that use them (issue #37)."""

import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

import httpx
from dotenv import dotenv_values
from openai import APIStatusError

from paper2slides.core.paths import get_rag_checkpoint
from paper2slides.core.stages import run_plan_stage, run_rag_stage, run_summary_stage
from paper2slides.generator import (
    ContentPlan,
    ContentPlanner,
    GenerationConfig,
    GenerationInput,
    StyleType,
)
from paper2slides.generator.image_generator import ImageGenerator, process_custom_style
from paper2slides.summary import GeneralContent, OriginalElements
from paper2slides.utils import get_llm_model, save_json

CHAT_ENV = {
    "RAG_LLM_API_KEY": "chat-key",
    "RAG_LLM_BASE_URL": "https://chat.example/v1",
    "LLM_MODEL": "local-model",
}


def completion(text):
    message = SimpleNamespace(content=text)
    return SimpleNamespace(choices=[SimpleNamespace(message=message)])


def api_error(status, message):
    request = httpx.Request("POST", "https://chat.example/v1/chat/completions")
    response = httpx.Response(status, request=request)
    return APIStatusError(message, response=response, body=None)


@patch.dict(os.environ, {}, clear=True)
class GetLLMModelTests(unittest.TestCase):
    def test_env_model_wins(self):
        os.environ["LLM_MODEL"] = "  deepseek-v4-pro  "
        self.assertEqual(get_llm_model(), "deepseek-v4-pro")

    def test_openai_default_without_base_url(self):
        self.assertEqual(get_llm_model(), "gpt-4o-mini")

    def test_stage_defaults_keep_their_cloud_default(self):
        os.environ["LLM_MODEL"] = "  "
        self.assertEqual(get_llm_model(default="gpt-4o"), "gpt-4o")

    def test_template_blanks_keep_defaults(self):
        template = Path(__file__).resolve().parents[1] / "paper2slides" / ".env.example"
        os.environ.update(dotenv_values(template))
        with patch("paper2slides.generator.content_planner.OpenAI"):
            planner = ContentPlanner(api_key="chat-key")
        self.assertEqual(planner.model, "gpt-4o")
        self.assertEqual(planner.max_tokens, 16000)
        self.assertIsNone(planner.base_url)

    @patch("paper2slides.generator.content_planner.OpenAI")
    def test_content_planner_prefers_explicit_model(self, client):
        os.environ.update(CHAT_ENV)
        planner = ContentPlanner(model="explicit", max_tokens=123)
        self.assertEqual(planner.model, "explicit")
        self.assertEqual(planner.max_tokens, 123)
        client.assert_called_once_with(api_key="chat-key", base_url="https://chat.example/v1")


@patch.dict(os.environ, CHAT_ENV, clear=True)
class StageModelTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)

    @patch("paper2slides.raganything.batch_parser.BatchParser")
    @patch("paper2slides.rag.RAG_PAPER_QUERIES", {"motivation": ["Why?"]})
    @patch("openai.OpenAI")
    async def test_fast_queries_use_configured_model(self, client, parser):
        output = self.base / "rag_output"
        output.mkdir()

        def parse(**kwargs):
            (output / "paper.md").write_text("A paper", encoding="utf-8")
            return SimpleNamespace(successful_files=["paper.pdf"], failed_files=[])

        parser.return_value.process_batch.side_effect = parse
        create = client.return_value.__enter__.return_value.chat.completions.create
        create.return_value = completion("An answer")
        config = {"fast_mode": True, "input_path": str(self.base / "paper.pdf")}
        result = await run_rag_stage(self.base, config)
        self.assertTrue(result["rag_results"]["motivation"][0]["success"])
        self.assertEqual(create.call_args.kwargs["model"], "local-model")

    @patch("paper2slides.generator.content_planner.OpenAI")
    @patch("openai.OpenAI")
    async def test_paper_summary_and_plan_use_configured_model(self, chat, planner):
        data = {"rag_results": {"motivation": [{"answer": "paper evidence " * 12}]}}
        save_json(get_rag_checkpoint(self.base, {}), data)
        summarize = chat.return_value.chat.completions.create
        summarize.return_value = completion("A summary")
        await run_summary_stage(self.base, {})
        self.assertEqual(summarize.call_args.kwargs["model"], "local-model")

        plan = planner.return_value.chat.completions.create
        plan.return_value = completion('{"slides":[{"title":"Test"}]}')
        await run_plan_stage(self.base, self.base / "plan", {})
        self.assertEqual(plan.call_args.kwargs["model"], "local-model")

    @patch("openai.OpenAI")
    @patch("paper2slides.summary.extract_general", return_value=GeneralContent())
    async def test_general_summary_uses_configured_model(self, extract, client):
        data = {"content_type": "general", "rag_results": {}}
        save_json(get_rag_checkpoint(self.base, {}), data)
        await run_summary_stage(self.base, {})
        self.assertEqual(extract.await_args.kwargs["model"], "local-model")


@patch.dict(os.environ, CHAT_ENV, clear=True)
class CustomStyleTests(unittest.TestCase):
    def setUp(self):
        self.client = Mock()
        self.create = self.client.chat.completions.create

    def test_fenced_json_does_not_trigger_another_request(self):
        self.create.return_value = completion('Here it is\n```json\n{"valid":true}\n```')
        self.assertTrue(process_custom_style(self.client, "simple").valid)
        self.create.assert_called_once()
        self.assertEqual(self.create.call_args.kwargs["model"], "local-model")

    def test_unsupported_json_mode_retries_once_without_response_format(self):
        error = api_error(400, "unsupported response_format")
        self.create.side_effect = [error, completion('{"valid":true}')]
        self.assertTrue(process_custom_style(self.client, "simple").valid)
        first, second = self.create.call_args_list
        self.assertIn("response_format", first.kwargs)
        self.assertNotIn("response_format", second.kwargs)

    def test_unrelated_errors_do_not_trigger_another_request(self):
        for status in (400, 401, 429, 500):
            with self.subTest(status=status):
                self.create.reset_mock()
                self.create.side_effect = api_error(status, "request failed")
                self.assertFalse(process_custom_style(self.client, "simple").valid)
                self.create.assert_called_once()

    def test_non_object_response_fails_cleanly(self):
        self.create.return_value = completion('["unexpected"]')
        self.assertFalse(process_custom_style(self.client, "simple").valid)
        self.create.assert_called_once()

    @patch.dict(os.environ, {}, clear=True)
    @patch("paper2slides.generator.image_generator.OpenAI")
    def test_standalone_openrouter_keeps_its_chat_default(self, router):
        router.return_value = self.client
        self.create.return_value = completion('{"valid":true}')
        generator = ImageGenerator(provider="openrouter", api_key="render-key")
        config = GenerationConfig(style=StyleType.CUSTOM, custom_style="simple")
        inputs = GenerationInput(config, GeneralContent(), OriginalElements())
        with patch.object(generator, "_generate_poster"):
            generator.generate(ContentPlan(output_type="poster"), inputs)
        self.assertEqual(self.create.call_args.kwargs["model"], "openai/gpt-4o-mini")

    @patch("openai.OpenAI")
    def test_style_uses_chat_credentials_even_for_google_images(self, chat):
        generator = ImageGenerator(provider="google", api_key="render-key")
        chat.return_value.__enter__.return_value = self.client
        self.create.return_value = completion('{"valid":true}')
        config = GenerationConfig(style=StyleType.CUSTOM, custom_style="simple")
        inputs = GenerationInput(config, GeneralContent(), OriginalElements())
        with patch.object(generator, "_generate_poster"):
            generator.generate(ContentPlan(output_type="poster"), inputs)
        chat.assert_called_once_with(api_key="chat-key", base_url="https://chat.example/v1")
        self.assertEqual(self.create.call_args.kwargs["model"], "local-model")
