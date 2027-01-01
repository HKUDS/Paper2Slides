"""Verify SDK requests through an in-memory HTTP transport."""

import json
import os
import unittest
from unittest.mock import patch

import httpx

from paper2slides.generator.content_planner import ContentPlanner
from paper2slides.rag.config import APIConfig
from paper2slides.utils.llm_model import create_llm_client, get_llm_model

ENV = {
    "RAG_LLM_API_KEY": "unrelated-chat",
    "RAG_LLM_BASE_URL": "https://chat.example/v1",
    "OPENAI_API_KEY": "unrelated-sdk",
    "OPENAI_BASE_URL": "https://sdk.example/v1",
    "XINDU_API_KEY": "dedicated",
}


@patch.dict(os.environ, ENV, clear=True)
class XinduTests(unittest.TestCase):
    def test_exporting_a_key_does_not_select_the_provider(self):
        settings = APIConfig()
        self.assertEqual(settings.llm_api_key, "unrelated-chat")
        self.assertEqual(settings.llm_base_url, "https://chat.example/v1")
        self.assertEqual(settings.llm_model, "gpt-4o-mini")

    def test_a_missing_dedicated_key_stops_all_chat_paths(self):
        os.environ.update(RAG_LLM_PROVIDER="xindu", XINDU_API_KEY=" ")
        with patch("httpx.Client.send") as send:
            for factory in (create_llm_client, APIConfig, ContentPlanner):
                with (
                    self.subTest(factory=factory.__name__),
                    self.assertRaisesRegex(ValueError, "XINDU_API_KEY"),
                ):
                    factory()
        send.assert_not_called()

    def test_library_overrides_do_not_move_the_gateway_key(self):
        os.environ["RAG_LLM_PROVIDER"] = "xindu"
        with self.assertRaisesRegex(ValueError, "explicit API key"):
            ContentPlanner(base_url="https://other.example/v1")
        with self.assertRaisesRegex(ValueError, "explicit API key"):
            APIConfig(llm_base_url="https://other.example/v1")

    def test_selected_chat_uses_the_dedicated_endpoint_and_bearer(self):
        os.environ["RAG_LLM_PROVIDER"] = "xindu"
        config = APIConfig()
        self.assertEqual(config.llm_model, "gpt-6.3-astra")
        self.assertEqual(config.llm_base_url, "https://xindu.xyz/v1")
        self.assertEqual(config.llm_api_key, "dedicated")
        os.environ["LLM_MODEL"] = "claude-opus-5-6"
        planner = ContentPlanner()
        self.addCleanup(planner.client.close)
        self.assertEqual((planner.api_key, planner.base_url), ("dedicated", config.llm_base_url))
        self.assertEqual(planner.model, "claude-opus-5-6")

        def reply(request, **kwargs):
            self.assertEqual(str(request.url), "https://xindu.xyz/v1/chat/completions")
            self.assertEqual(request.headers["authorization"], "Bearer dedicated")
            self.assertEqual(json.loads(request.content)["model"], "gemini-4-argon")
            return httpx.Response(
                200,
                request=request,
                json={"choices": [{"message": {"role": "assistant", "content": "ok"}}]},
            )

        os.environ["LLM_MODEL"] = "gemini-4-argon"
        with create_llm_client() as chat, patch("httpx.Client.send", side_effect=reply) as send:
            result = chat.chat.completions.create(
                model=get_llm_model(), messages=[{"role": "user", "content": "one line"}]
            )
        self.assertEqual(result.choices[0].message.content, "ok")
        send.assert_called_once()
