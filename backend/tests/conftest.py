"""
conftest.py — pytest yapılandırması ve paylaşılan fixture'lar.

Marker'lar:
    integration — Qdrant'ın çalışmasını gerektirir (Docker ayakta olmalı).
                  Çalıştırmak için: pytest -m integration
                  Atlamak için:     pytest -m "not integration"
"""

import pytest


def pytest_configure(config):
    config.addinivalue_line(
        "markers",
        "integration: Qdrant'ın çalışmasını gerektirir (Docker ayakta olmalı).",
    )


# --- Paylaşılan sahte veri ------------------------------------------------

FAKE_CHUNKS = [
    {
        "chunk_id":   "test-topic_0",
        "topic_id":   "test-topic",
        "name":       "Test Konusu",
        "title":      "Test Başlığı | Service Public",
        "category":   "test",
        "source_url": "https://example.com/test",
        "heading":    "Test heading",
        "text":       "Bu bir test metnidir. " * 10,
        "char_count": 220,
        "approx_tokens": 50,
        "chunk_index": 0,
        "total_chunks": 1,
    },
    {
        "chunk_id":   "test-topic_1",
        "topic_id":   "test-topic",
        "name":       "Test Konusu",
        "title":      "Test Başlığı | Service Public",
        "category":   "test",
        "source_url": "https://example.com/test",
        "heading":    "İkinci başlık",
        "text":       "İkinci test metni. " * 10,
        "char_count": 190,
        "approx_tokens": 45,
        "chunk_index": 1,
        "total_chunks": 2,
    },
]


@pytest.fixture
def fake_chunks():
    return FAKE_CHUNKS


@pytest.fixture
def fake_vector():
    """768 boyutlu normalize edilmiş sahte vektör."""
    import numpy as np
    v = np.random.rand(768).astype("float32")
    v /= np.linalg.norm(v)
    return v.tolist()
