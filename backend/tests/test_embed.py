"""
test_embed.py — embed.py birim testleri

Model yüklenmez; SentenceTransformer mock'lanır. Her zaman çalışır.
"""

from unittest.mock import MagicMock, patch

import numpy as np
import pytest

from rag.embed import PASSAGE_PREFIX, QUERY_PREFIX, embed_passages, embed_query
from rag.index import VECTOR_DIM


# --- Önek sabitleri -------------------------------------------------------

def test_passage_prefix():
    assert PASSAGE_PREFIX == "passage: "


def test_query_prefix():
    assert QUERY_PREFIX == "query: "


# --- embed_query ----------------------------------------------------------

class TestEmbedQuery:
    @patch("rag.embed.get_model")
    def test_donus_tipi_list(self, mock_get_model):
        """embed_query Python list[float] döndürmeli (Qdrant formatı)."""
        model = MagicMock()
        fake_vec = np.random.rand(768).astype("float32")
        model.encode.return_value = fake_vec
        mock_get_model.return_value = model

        result = embed_query("test sorgu")

        assert isinstance(result, list)
        assert all(isinstance(x, float) for x in result)

    @patch("rag.embed.get_model")
    def test_vektor_boyutu(self, mock_get_model):
        """Vektör boyutu VECTOR_DIM (768) olmalı."""
        model = MagicMock()
        model.encode.return_value = np.random.rand(VECTOR_DIM).astype("float32")
        mock_get_model.return_value = model

        result = embed_query("soru")

        assert len(result) == VECTOR_DIM

    @patch("rag.embed.get_model")
    def test_query_prefix_ekleniyor(self, mock_get_model):
        """encode, 'query: <metin>' ile çağrılmalı."""
        model = MagicMock()
        model.encode.return_value = np.zeros(768, dtype="float32")
        mock_get_model.return_value = model

        embed_query("APL başvurusu")

        called_text = model.encode.call_args.args[0]
        assert called_text == "query: APL başvurusu"


# --- embed_passages -------------------------------------------------------

class TestEmbedPassages:
    @patch("rag.embed.get_model")
    def test_donus_shape(self, mock_get_model):
        """embed_passages (N, dim) numpy array döndürmeli."""
        texts = ["metin bir", "metin iki", "metin üç"]
        model = MagicMock()
        model.encode.return_value = np.random.rand(len(texts), 768).astype("float32")
        mock_get_model.return_value = model

        result = embed_passages(texts)

        assert result.shape == (len(texts), 768)

    @patch("rag.embed.get_model")
    def test_passage_prefix_ekleniyor(self, mock_get_model):
        """encode, her metni 'passage: <metin>' önekiyle almalı."""
        model = MagicMock()
        model.encode.return_value = np.zeros((2, 768), dtype="float32")
        mock_get_model.return_value = model

        embed_passages(["metin a", "metin b"])

        called_texts = model.encode.call_args.args[0]
        assert called_texts[0] == "passage: metin a"
        assert called_texts[1] == "passage: metin b"
