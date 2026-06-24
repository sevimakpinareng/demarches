"""
test_stream.py — ask_stream() ve /ask/stream SSE endpoint testleri

Birim testleri: retrieve + generate_stream mock'lanır, Mistral/Qdrant gerekmez.
"""

import json
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from api.main import app
from rag.rag_pipeline import RagResponse, ask_stream

client = TestClient(app)


# ---------------------------------------------------------------------------
# ask_stream() birim testleri
# ---------------------------------------------------------------------------

class TestAskStream:
    def test_yields_tokens_then_ragresponse(self, fake_search_results):
        """ask_stream: str token'lar önce, son eleman RagResponse olmalı."""
        fake_tokens = ["Bonjour", " je", " vous", " aide", " [1]."]

        with patch("rag.rag_pipeline.retrieve", return_value=fake_search_results), \
             patch("rag.rag_pipeline.generate_stream", return_value=iter(fake_tokens)):

            results = list(ask_stream("test soru"))

        assert isinstance(results[-1], RagResponse)
        tokens = [r for r in results if isinstance(r, str)]
        assert tokens == fake_tokens

    def test_full_answer_is_concatenation_of_tokens(self, fake_search_results):
        """RagResponse.answer tüm token'ların birleşimi olmalı."""
        fake_tokens = ["Cevap", " burada", " [1]."]

        with patch("rag.rag_pipeline.retrieve", return_value=fake_search_results), \
             patch("rag.rag_pipeline.generate_stream", return_value=iter(fake_tokens)):

            results = list(ask_stream("soru"))

        final: RagResponse = results[-1]
        assert final.answer == "Cevap burada [1]."

    def test_cited_sources_computed_after_stream(self, fake_search_results):
        """[1] atfı içeren cevaptan kaynak doğru hesaplanmalı."""
        fake_tokens = ["Yanıt [1] içeriyor."]

        with patch("rag.rag_pipeline.retrieve", return_value=fake_search_results), \
             patch("rag.rag_pipeline.generate_stream", return_value=iter(fake_tokens)):

            results = list(ask_stream("soru"))

        final: RagResponse = results[-1]
        assert len(final.sources) == 1
        assert final.sources[0].url == fake_search_results[0].source_url

    def test_refusal_sources_empty(self, fake_search_results):
        """Atıf içermeyen cevap (red): sources boş olmalı."""
        fake_tokens = ["Bu konuda kaynak bulunamıyor."]

        with patch("rag.rag_pipeline.retrieve", return_value=fake_search_results), \
             patch("rag.rag_pipeline.generate_stream", return_value=iter(fake_tokens)):

            results = list(ask_stream("corpus dışı soru"))

        final: RagResponse = results[-1]
        assert final.sources == []

    def test_retrieved_chunks_passed_through(self, fake_search_results):
        """RagResponse.retrieved ham chunk listesini içermeli."""
        with patch("rag.rag_pipeline.retrieve", return_value=fake_search_results), \
             patch("rag.rag_pipeline.generate_stream", return_value=iter(["token"])):

            results = list(ask_stream("soru"))

        final: RagResponse = results[-1]
        assert final.retrieved == fake_search_results

    def test_empty_token_stream_yields_empty_answer(self, fake_search_results):
        """Token gelmese de son eleman RagResponse (boş answer, boş sources)."""
        with patch("rag.rag_pipeline.retrieve", return_value=fake_search_results), \
             patch("rag.rag_pipeline.generate_stream", return_value=iter([])):

            results = list(ask_stream("soru"))

        assert len(results) == 1
        final: RagResponse = results[0]
        assert final.answer == ""
        assert final.sources == []


# ---------------------------------------------------------------------------
# /ask/stream SSE endpoint testleri
# ---------------------------------------------------------------------------

def _parse_sse(body: str) -> list[dict]:
    """SSE response body'sini event dict listesine çevirir."""
    events = []
    for line in body.splitlines():
        if line.startswith("data: "):
            raw = line[6:].strip()
            if raw:
                events.append(json.loads(raw))
    return events


class TestAskStreamEndpoint:
    @patch("api.main.ask_stream")
    def test_token_and_done_events(self, mock_ask_stream, fake_search_results):
        """SSE: token event'leri ve done event'i sırayla gelmeli."""
        from rag.rag_pipeline import Source

        fake_response = RagResponse(
            answer="Cevap [1].",
            sources=[Source(title="Test", url="https://ameli.fr/test")],
            retrieved=[],
        )
        mock_ask_stream.return_value = iter(["Cevap", " [1].", fake_response])

        resp = client.post("/ask/stream", json={"question": "test"})

        assert resp.status_code == 200
        assert "text/event-stream" in resp.headers["content-type"]

        events = _parse_sse(resp.text)
        types = [e["type"] for e in events]
        assert "token" in types
        assert types[-1] == "done"

    @patch("api.main.ask_stream")
    def test_done_event_has_sources(self, mock_ask_stream):
        """done event sources listesi içermeli."""
        from rag.rag_pipeline import Source

        fake_response = RagResponse(
            answer="Test [1].",
            sources=[Source(title="Ameli", url="https://ameli.fr")],
            retrieved=[],
        )
        mock_ask_stream.return_value = iter(["Test [1].", fake_response])

        resp = client.post("/ask/stream", json={"question": "soru"})
        events = _parse_sse(resp.text)
        done = next(e for e in events if e["type"] == "done")

        assert len(done["sources"]) == 1
        assert done["sources"][0]["url"] == "https://ameli.fr"

    @patch("api.main.ask_stream", side_effect=ConnectionError("Qdrant kapalı"))
    def test_connection_error_yields_error_event(self, _):
        """Qdrant bağlantı hatası: error event döndürmeli."""
        resp = client.post("/ask/stream", json={"question": "test"})
        events = _parse_sse(resp.text)

        assert any(e["type"] == "error" for e in events)
        error_event = next(e for e in events if e["type"] == "error")
        assert "Qdrant" in error_event["detail"]

    @patch("api.main.ask_stream", side_effect=RuntimeError("Mistral 429"))
    def test_runtime_error_yields_error_event(self, _):
        """Mistral API hatası: error event döndürmeli."""
        resp = client.post("/ask/stream", json={"question": "test"})
        events = _parse_sse(resp.text)

        assert any(e["type"] == "error" for e in events)

    def test_empty_question_422(self):
        """/ask/stream: boş soru 422 döndürmeli (AskRequest validasyonu)."""
        resp = client.post("/ask/stream", json={"question": ""})
        assert resp.status_code == 422

    def test_token_content_matches_yielded_strings(self, _=None):
        """Token event content'i generate_stream'den gelen string'le eşleşmeli."""
        from rag.rag_pipeline import Source

        fake_response = RagResponse(answer="merhaba", sources=[], retrieved=[])
        with patch("api.main.ask_stream", return_value=iter(["mer", "haba", fake_response])):
            resp = client.post("/ask/stream", json={"question": "merhaba"})

        events = _parse_sse(resp.text)
        token_contents = [e["content"] for e in events if e["type"] == "token"]
        assert token_contents == ["mer", "haba"]
