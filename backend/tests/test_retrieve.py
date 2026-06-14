"""
test_retrieve.py — retrieve.py birim ve entegrasyon testleri

Birim testleri  : Qdrant ve model mock'lanır, her zaman çalışır.
Entegrasyon testi: Gerçek Qdrant ve embed modeli gerektirir.
"""

from unittest.mock import MagicMock, patch

import pytest

from rag.retrieve import SearchResult, retrieve


# --- Sahte Qdrant yanıtı --------------------------------------------------

def _make_fake_hit(chunk_id: str, score: float, text: str = "test metin"):
    hit = MagicMock()
    hit.score = score
    hit.payload = {
        "chunk_id":   chunk_id,
        "text":       text,
        "source_url": "https://example.com",
        "title":      "Test Başlık",
        "name":       "Test Konu",
        "category":   "logement",
        "heading":    "Test Alt Başlık",
    }
    return hit


# --- Birim testleri -------------------------------------------------------

class TestRetrieve:
    @patch("rag.retrieve.get_client")
    @patch("rag.retrieve.embed_query")
    def test_searchresult_donuyor(self, mock_embed, mock_get_client, fake_vector):
        """retrieve() SearchResult listesi döndürmeli."""
        mock_embed.return_value = fake_vector

        client = MagicMock()
        client.query_points.return_value.points = [
            _make_fake_hit("chunk_0", 0.92),
            _make_fake_hit("chunk_1", 0.85),
        ]
        mock_get_client.return_value = client

        results = retrieve("test sorgu", top_k=2)

        assert len(results) == 2
        assert all(isinstance(r, SearchResult) for r in results)

    @patch("rag.retrieve.get_client")
    @patch("rag.retrieve.embed_query")
    def test_alanlar_dogru_doluyor(self, mock_embed, mock_get_client, fake_vector):
        """SearchResult alanları payload'dan doğru okunmalı."""
        mock_embed.return_value = fake_vector

        client = MagicMock()
        client.query_points.return_value.points = [
            _make_fake_hit("caf-apl_0", 0.91, "APL başvurusu için...")
        ]
        mock_get_client.return_value = client

        results = retrieve("APL başvurusu", top_k=1)
        r = results[0]

        assert r.chunk_id   == "caf-apl_0"
        assert r.score      == pytest.approx(0.91)
        assert r.text       == "APL başvurusu için..."
        assert r.source_url == "https://example.com"
        assert r.category   == "logement"

    @patch("rag.retrieve.get_client")
    @patch("rag.retrieve.embed_query")
    def test_top_k_siniri(self, mock_embed, mock_get_client, fake_vector):
        """Qdrant'a top_k parametresi doğru iletilmeli."""
        mock_embed.return_value = fake_vector
        client = MagicMock()
        client.query_points.return_value.points = []
        mock_get_client.return_value = client

        retrieve("soru", top_k=7)

        call_kwargs = client.query_points.call_args.kwargs
        assert call_kwargs["limit"] == 7

    @patch("rag.retrieve.get_client")
    @patch("rag.retrieve.embed_query")
    def test_embed_query_cagrildi(self, mock_embed, mock_get_client, fake_vector):
        """retrieve(), embed_query'yi ham sorguyla çağırmalı.
        'query: ' önekini eklemek embed_query'nin sorumluluğu (test_embed.py'de kapsanır)."""
        mock_embed.return_value = fake_vector
        client = MagicMock()
        client.query_points.return_value.points = []
        mock_get_client.return_value = client

        retrieve("sécurité sociale nedir?")

        mock_embed.assert_called_once_with("sécurité sociale nedir?")

    @patch("rag.retrieve.get_client")
    @patch("rag.retrieve.embed_query")
    def test_bos_sonuc(self, mock_embed, mock_get_client, fake_vector):
        """Qdrant boş döndürdüğünde boş liste gelmelI."""
        mock_embed.return_value = fake_vector
        client = MagicMock()
        client.query_points.return_value.points = []
        mock_get_client.return_value = client

        results = retrieve("hiçbir şeyle eşleşmeyen soru")
        assert results == []


# --- Entegrasyon testi ---------------------------------------------------

@pytest.mark.integration
def test_gercek_retrieval():
    """
    Gerçek Qdrant ve embed modeli ile retrieve.
    Docker + rag.index çalışmış olmalı (demarches koleksiyonu dolu).
    """
    results = retrieve("CAF konut yardımı nasıl alınır?", top_k=3)

    assert len(results) > 0
    assert all(isinstance(r, SearchResult) for r in results)

    # Skorlar [0, 1] aralığında olmalı (cosine, normalize edilmiş)
    for r in results:
        assert 0.0 <= r.score <= 1.0
        assert len(r.text) > 0
        assert r.source_url.startswith("http")
