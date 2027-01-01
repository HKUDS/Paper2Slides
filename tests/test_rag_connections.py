"""Exercise the arguments passed to LightRAG without starting an index or a model."""

import os
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from paper2slides.rag.client import RAGClient
from paper2slides.rag.config import APIConfig

CHAT = {"RAG_LLM_API_KEY": "chat", "RAG_LLM_BASE_URL": "https://chat.example/v1"}


def client():
    return RAGClient(config=SimpleNamespace(api=APIConfig()))


def embedding_request(rag):
    send = Mock()
    with patch("paper2slides.rag.client.openai_embed", SimpleNamespace(func=send)):
        rag._create_embedding_func().func(["paper"])
    return send.call_args.kwargs


@patch.dict(os.environ, CHAT, clear=True)
class RAGConnectionTests(unittest.TestCase):
    def test_embedding_target_keeps_its_own_key_and_model(self):
        os.environ.update(
            EMBEDDING_API_KEY="index",
            EMBEDDING_BASE_URL="http://localhost:11434/v1",
            EMBEDDING_MODEL="nomic-embed-text",
        )
        rag = client()
        self.assertEqual(
            embedding_request(rag),
            {
                "model": "nomic-embed-text",
                "api_key": "index",
                "base_url": "http://localhost:11434/v1",
            },
        )
        with patch("paper2slides.rag.client.openai_complete_if_cache", new_callable=Mock) as chat:
            rag._create_llm_func()("summarise")
        self.assertEqual(chat.call_args.kwargs["api_key"], "chat")
        self.assertEqual(chat.call_args.kwargs["base_url"], "https://chat.example/v1")

    def test_existing_shared_connection_still_works(self):
        request = embedding_request(client())
        self.assertEqual(request["api_key"], "chat")
        self.assertEqual(request["base_url"], "https://chat.example/v1")

    def test_an_embedding_address_alone_cannot_borrow_the_chat_key(self):
        os.environ["EMBEDDING_BASE_URL"] = "https://embedding.example/v1"
        with self.assertRaisesRegex(ValueError, "EMBEDDING_API_KEY"):
            client()._create_embedding_func()

    def test_an_embedding_key_alone_cannot_go_to_the_chat_server(self):
        os.environ["EMBEDDING_API_KEY"] = "index"
        with self.assertRaisesRegex(ValueError, "EMBEDDING_BASE_URL"):
            client()._create_embedding_func()

    def test_vision_without_system_prompt_sends_only_the_user_message(self):
        with patch("paper2slides.rag.client.openai_complete_if_cache", new_callable=Mock) as chat:
            client()._create_vision_func()("describe", image_data="ZmlndXJl")
        (message,) = chat.call_args.kwargs["messages"]
        self.assertEqual(message["role"], "user")
        self.assertEqual(message["content"][0], {"type": "text", "text": "describe"})
        self.assertEqual(
            message["content"][1]["image_url"]["url"], "data:image/jpeg;base64,ZmlndXJl"
        )

    def test_vision_preserves_an_explicit_system_prompt(self):
        with patch("paper2slides.rag.client.openai_complete_if_cache", new_callable=Mock) as chat:
            client()._create_vision_func()(
                "describe", system_prompt="be brief", image_data="ZmlndXJl"
            )
        system, user = chat.call_args.kwargs["messages"]
        self.assertEqual(system, {"role": "system", "content": "be brief"})
        self.assertEqual(user["role"], "user")

    def test_embedding_requests_need_their_own_connection(self):
        os.environ.update(RAG_LLM_PROVIDER="xindu", XINDU_API_KEY="dedicated")
        with self.assertRaisesRegex(ValueError, "EMBEDDING_BASE_URL"):
            client()._create_embedding_func()
        os.environ.update(EMBEDDING_API_KEY="index", EMBEDDING_BASE_URL="http://localhost:11434/v1")
        self.assertEqual(embedding_request(client())["api_key"], "index")
