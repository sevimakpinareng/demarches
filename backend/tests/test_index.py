"""
test_index.py — index.py birim ve entegrasyon testleri

Birim testleri  : Qdrant gerektirmez, her zaman çalışır.
Entegrasyon testi: Docker ayakta olmalı, -m integration ile çalışır.
"""

import uuid
from unittest.mock import MagicMock, call, patch

import numpy as np
import pytest

from rag.index import (
    COLLECTION,
    VECTOR_DIM,
    build_points,
    chunk_uuid,
    ensure_collection,
    upsert_batched,
)


# --- chunk_uuid -----------------------------------------------------------

class TestChunkUuid:
    def test_deterministik(self):
        """Aynı chunk_id her zaman aynı UUID üretmeli."""
        assert chunk_uuid("caf-apl_0") == chunk_uuid("caf-apl_0")

    def test_farkli_id_farkli_uuid(self):
        """Farklı chunk_id'ler farklı UUID üretmeli."""
        assert chunk_uuid("caf-apl_0") != chunk_uuid("caf-apl_1")

    def test_gecerli_uuid_formati(self):
        """Çıktı geçerli bir UUID string'i olmalı."""
        result = chunk_uuid("herhangi-bir-chunk_42")
        uuid.UUID(result)  # Geçersizse ValueError fırlatır


# --- VECTOR_DIM sabiti ---------------------------------------------------

def test_vector_dim_sabit():
    """multilingual-e5-base için boyut 768 olmalı."""
    assert VECTOR_DIM == 768


# --- build_points ---------------------------------------------------------

class TestBuildPoints:
    def test_nokta_sayisi(self, fake_chunks):
        embeddings = np.random.rand(len(fake_chunks), 768).astype("float32")
        points = build_points(fake_chunks, embeddings)
        assert len(points) == len(fake_chunks)

    def test_payload_alanlari(self, fake_chunks):
        """Her nokta gerekli payload alanlarını içermeli."""
        embeddings = np.random.rand(len(fake_chunks), 768).astype("float32")
        points = build_points(fake_chunks, embeddings)

        required_keys = {"chunk_id", "text", "source_url", "title", "name", "category", "heading"}
        for point in points:
            assert required_keys.issubset(point.payload.keys())

    def test_vektor_boyutu(self, fake_chunks):
        """Her noktanın vektörü 768 elemanlı olmalı."""
        embeddings = np.random.rand(len(fake_chunks), 768).astype("float32")
        points = build_points(fake_chunks, embeddings)
        for point in points:
            assert len(point.vector) == 768

    def test_id_deterministik(self, fake_chunks):
        """Aynı chunk_id → aynı nokta ID'si (idempotent upsert garantisi)."""
        embeddings = np.random.rand(len(fake_chunks), 768).astype("float32")
        points_a = build_points(fake_chunks, embeddings)
        points_b = build_points(fake_chunks, embeddings)
        assert [p.id for p in points_a] == [p.id for p in points_b]

    def test_payload_deger_eslesmesi(self, fake_chunks):
        """Payload değerleri chunk verisinden doğru kopyalanmalı."""
        embeddings = np.random.rand(len(fake_chunks), 768).astype("float32")
        points = build_points(fake_chunks, embeddings)

        first_chunk  = fake_chunks[0]
        first_point  = points[0]
        assert first_point.payload["chunk_id"]   == first_chunk["chunk_id"]
        assert first_point.payload["text"]        == first_chunk["text"]
        assert first_point.payload["source_url"]  == first_chunk["source_url"]
        assert first_point.payload["category"]    == first_chunk["category"]


# --- ensure_collection (mock) --------------------------------------------

class TestEnsureCollection:
    def test_koleksiyon_yoksa_olusturur(self):
        client = MagicMock()
        client.get_collections.return_value.collections = []

        ensure_collection(client)

        client.create_collection.assert_called_once()
        call_kwargs = client.create_collection.call_args.kwargs
        assert call_kwargs["collection_name"] == COLLECTION

    def test_koleksiyon_varsa_dokunmaz(self):
        client = MagicMock()
        existing = MagicMock()
        existing.name = COLLECTION
        client.get_collections.return_value.collections = [existing]

        ensure_collection(client)

        client.create_collection.assert_not_called()


# --- upsert_batched (mock) -----------------------------------------------

def test_upsert_batched_cagrildi(fake_chunks):
    """upsert_batched tüm noktaları client.upsert ile göndermeli."""
    client = MagicMock()
    embeddings = np.random.rand(len(fake_chunks), 768).astype("float32")
    points = build_points(fake_chunks, embeddings)

    upsert_batched(client, points)

    assert client.upsert.called
    # Gönderilen toplam nokta sayısı
    total_sent = sum(len(c.kwargs["points"]) for c in client.upsert.call_args_list)
    assert total_sent == len(points)


# --- Entegrasyon testi ---------------------------------------------------

@pytest.mark.integration
def test_qdrant_upsert_ve_say():
    """
    Gerçek Qdrant'a test verisi yükler ve nokta sayısını doğrular.
    Docker ayakta olmalı.
    """
    from rag.index import get_client

    client = get_client()
    test_col = "demarches_test_index"

    # Temiz başlat
    existing = {c.name for c in client.get_collections().collections}
    if test_col in existing:
        client.delete_collection(test_col)

    from qdrant_client.models import Distance, PointStruct, VectorParams
    client.create_collection(
        collection_name=test_col,
        vectors_config=VectorParams(size=768, distance=Distance.COSINE),
    )

    fake_points = [
        PointStruct(
            id=chunk_uuid(f"integ_chunk_{i}"),
            vector=np.random.rand(768).astype("float32").tolist(),
            payload={"chunk_id": f"integ_chunk_{i}", "text": f"metin {i}",
                     "source_url": "", "title": "", "name": "", "category": "", "heading": ""},
        )
        for i in range(10)
    ]

    client.upsert(collection_name=test_col, points=fake_points)

    count = client.count(collection_name=test_col).count
    assert count == 10

    # Tekrar upsert → kopyalanmamalı
    client.upsert(collection_name=test_col, points=fake_points)
    count_after = client.count(collection_name=test_col).count
    assert count_after == 10

    client.delete_collection(test_col)
