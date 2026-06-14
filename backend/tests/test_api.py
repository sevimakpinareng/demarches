"""
test_api.py — /ask endpoint birim ve entegrasyon testleri

Birim testleri  : ask() pipeline'ı mock'lanır, Mistral/Qdrant gerekmez.
Entegrasyon testi: Gerçek Mistral API + çalışan Qdrant gerektirir.
"""

from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient

from api.main import app
from rag.rag_pipeline import RagResponse, Source

client = TestClient(app)


# --- Yardımcı: sahte RagResponse ------------------------------------------

def _make_rag_response(
    answer: str = "Test cevabı.",
    sources: list[tuple[str, str]] | None = None,
) -> RagResponse:
    if sources is None:
        sources = [("Test Başlık", "https://example.com/test")]
    return RagResponse(
        answer=answer,
        sources=[Source(title=t, url=u) for t, u in sources],
        retrieved=[],
    )


# --- /health ---------------------------------------------------------------

def test_health():
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


# --- /ask — yapı testleri (mock) ------------------------------------------

class TestAskYapi:
    @patch("api.main.ask")
    def test_200_ve_zorunlu_alanlar(self, mock_ask):
        """Başarılı istek answer + sources + retrieved döndürmeli."""
        mock_ask.return_value = _make_rag_response()

        resp = client.post("/ask", json={"question": "Test sorusu"})

        assert resp.status_code == 200
        body = resp.json()
        assert "answer" in body
        assert "sources" in body
        assert "retrieved" in body

    @patch("api.main.ask")
    def test_sources_sekli(self, mock_ask):
        """Her kaynak title ve url içermeli."""
        mock_ask.return_value = _make_rag_response(
            sources=[("Başlık A", "https://a.com"), ("Başlık B", "https://b.com")]
        )

        resp = client.post("/ask", json={"question": "soru"})
        sources = resp.json()["sources"]

        assert len(sources) == 2
        for src in sources:
            assert "title" in src
            assert "url" in src

    @patch("api.main.ask")
    def test_answer_string(self, mock_ask):
        mock_ask.return_value = _make_rag_response(answer="Gerçek bir cevap.")
        resp = client.post("/ask", json={"question": "soru"})
        assert isinstance(resp.json()["answer"], str)
        assert len(resp.json()["answer"]) > 0

    @patch("api.main.ask")
    def test_top_k_pipeline_a_iletiliyor(self, mock_ask):
        """top_k değeri ask() fonksiyonuna iletilmeli."""
        mock_ask.return_value = _make_rag_response()

        client.post("/ask", json={"question": "soru", "top_k": 3})

        mock_ask.assert_called_once_with("soru", top_k=3)


# --- /ask — validasyon testleri -------------------------------------------

class TestAskValidasyon:
    def test_bos_soru_422(self):
        """Boş string soru 422 Unprocessable Entity döndürmeli."""
        resp = client.post("/ask", json={"question": ""})
        assert resp.status_code == 422

    def test_soru_eksik_422(self):
        """question alanı olmayan istek 422 döndürmeli."""
        resp = client.post("/ask", json={"top_k": 3})
        assert resp.status_code == 422

    def test_top_k_sifir_422(self):
        """top_k=0 geçersiz (ge=1 kısıtı) — 422 döndürmeli."""
        resp = client.post("/ask", json={"question": "soru", "top_k": 0})
        assert resp.status_code == 422

    def test_top_k_cok_buyuk_422(self):
        """top_k=21 geçersiz (le=20 kısıtı) — 422 döndürmeli."""
        resp = client.post("/ask", json={"question": "soru", "top_k": 21})
        assert resp.status_code == 422


# --- /ask — hata yönetimi testleri ----------------------------------------

class TestAskHatalar:
    @patch("api.main.ask", side_effect=EnvironmentError("API anahtarı eksik"))
    def test_environment_error_503(self, _):
        """API anahtarı eksikse 503 Service Unavailable döndürmeli."""
        resp = client.post("/ask", json={"question": "soru"})
        assert resp.status_code == 503
        assert "API anahtarı eksik" in resp.json()["detail"]

    @patch("api.main.ask", side_effect=RuntimeError("Mistral 429"))
    def test_runtime_error_502(self, _):
        """Mistral API hatasında 502 Bad Gateway döndürmeli."""
        resp = client.post("/ask", json={"question": "soru"})
        assert resp.status_code == 502
        assert "Mistral 429" in resp.json()["detail"]


# --- Entegrasyon testi ----------------------------------------------------

@pytest.mark.integration
def test_ask_gercek_api():
    """
    Gerçek Mistral API + Qdrant ile uçtan uca test.
    Docker ayakta, .env'de geçerli MISTRAL_API_KEY olmalı.
    """
    resp = client.post(
        "/ask",
        json={"question": "Yabancı öğrenci olarak sağlık sigortasına nasıl kaydolurum?"},
    )
    assert resp.status_code == 200
    body = resp.json()

    assert isinstance(body["answer"], str) and len(body["answer"]) > 20
    assert len(body["sources"]) > 0
    assert len(body["retrieved"]) > 0

    # Doğru kaynak geldi mi?
    urls = [s["url"] for s in body["sources"]]
    assert any("ameli.fr" in u for u in urls), \
        f"Beklenen kaynak (ameli.fr) bulunamadı. Gelen kaynaklar: {urls}"


@pytest.mark.integration
def test_ask_faithfulness_depozito():
    """
    Corpus dışı soru: sistem uydurmamali.
    Docker ayakta, .env'de geçerli MISTRAL_API_KEY olmalı.
    """
    resp = client.post("/ask", json={"question": "Kira depozitomu nasıl geri alırım?"})
    assert resp.status_code == 200
    answer = resp.json()["answer"].lower()

    hallucination_keywords = [
        "dépôt de garantie", "garantie locative", "bailleur",
        "depozito iade", "ev sahibi", "kira sözleşmesi"
    ]
    for kw in hallucination_keywords:
        assert kw not in answer, \
            f"Olası hallucination: yanıt '{kw}' içeriyor.\nYanıt: {resp.json()['answer']}"
