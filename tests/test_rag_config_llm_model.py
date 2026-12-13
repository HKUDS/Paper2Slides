"""APIConfig resolves llm_model through get_llm_model (issue #37)."""

import os
import unittest
from unittest.mock import patch

from paper2slides.rag.config import APIConfig


@patch.dict(os.environ, {}, clear=True)
class APIConfigLLMModelTests(unittest.TestCase):
    def test_blank_embedding_settings_keep_defaults(self):
        os.environ.update(EMBEDDING_MODEL="", EMBEDDING_DIM="  ")
        config = APIConfig(llm_api_key="k")
        self.assertEqual(
            (config.embedding_model, config.embedding_dim), ("text-embedding-3-large", 3072)
        )

    def test_local_chat_and_embedding_settings(self):
        os.environ.update(
            RAG_LLM_BASE_URL="http://localhost:11434/v1",
            RAG_LLM_API_KEY="ollama",
            LLM_MODEL="qwen3-vl:8b",
            EMBEDDING_MODEL="nomic-embed-text",
            EMBEDDING_DIM="768",
        )
        config = APIConfig()
        self.assertEqual(config.llm_model, "qwen3-vl:8b")
        self.assertEqual(config.llm_base_url, "http://localhost:11434/v1")
        self.assertEqual((config.embedding_model, config.embedding_dim), ("nomic-embed-text", 768))

    def test_llm_model_env_wins(self):
        os.environ["LLM_MODEL"] = "deepseek-v4-pro"
        self.assertEqual(APIConfig(llm_api_key="k").llm_model, "deepseek-v4-pro")

    def test_custom_base_url_without_llm_model_falls_back_with_warning(self):
        os.environ["RAG_LLM_BASE_URL"] = "https://custom.example/v1?key=secret"
        with self.assertLogs("paper2slides.utils.llm_model", level="WARNING") as logs:
            config = APIConfig(llm_api_key="k")
        self.assertIn("LLM_MODEL", logs.output[0])
        self.assertNotIn("secret", logs.output[0])
        self.assertEqual(config.llm_model, "gpt-4o-mini")

    @patch("paper2slides.utils.llm_model.logger.warning")
    def test_deepseek_base_url_with_llm_model_is_silent(self, warn):
        os.environ["RAG_LLM_BASE_URL"] = "https://api.deepseek.com/v1"
        os.environ["LLM_MODEL"] = "deepseek-v4-pro"
        config = APIConfig(llm_api_key="k")
        warn.assert_not_called()
        self.assertEqual(config.llm_model, "deepseek-v4-pro")

    @patch("paper2slides.utils.llm_model.logger.warning")
    def test_openai_default_without_base_url_is_silent(self, warn):
        for base_url in ("", "https://api.openai.com/v1"):
            os.environ["RAG_LLM_BASE_URL"] = base_url
            config = APIConfig(llm_api_key="k")
            self.assertEqual(config.llm_model, "gpt-4o-mini")
            self.assertEqual(config.llm_base_url, base_url or None)
        warn.assert_not_called()
