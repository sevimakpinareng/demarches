"""
conftest.py — pytest yapılandırması ve paylaşılan fixture'lar.

Marker'lar:
    integration — Docker (Qdrant) veya gerçek Mistral API gerektiren testler.
                  Çalıştırmak için: pytest -m integration
                  Atlamak için:     pytest -m "not integration"
"""

import pytest


def pytest_configure(config):
    config.addinivalue_line(
        "markers",
        "integration: Docker/Mistral API gerektirir (Docker ayakta olmalı).",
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


@pytest.fixture
def fake_search_results():
    """Gerçek retrieve() çağrısı yapmadan kullanılabilecek SearchResult listesi."""
    from rag.retrieve import SearchResult
    return [
        SearchResult(
            chunk_id="securite-sociale-affiliation_0",
            text="Affiliation à la Sécurité sociale pour un étudiant. " * 5,
            source_url="https://www.ameli.fr/assure/test",
            title="Affiliation à la Sécurité sociale | Ameli.fr",
            name="Affiliation à la Sécurité sociale",
            category="sante",
            heading="Affiliation à la Sécurité sociale",
            score=0.87,
        ),
        SearchResult(
            chunk_id="securite-sociale-affiliation_1",
            text="Pour être couvert, inscrivez-vous sur etudiant-etranger.ameli.fr. " * 3,
            source_url="https://www.ameli.fr/assure/test",
            title="Affiliation à la Sécurité sociale | Ameli.fr",
            name="Affiliation à la Sécurité sociale",
            category="sante",
            heading="Étudiant étranger hors UE",
            score=0.82,
        ),
        SearchResult(
            chunk_id="cvec_0",
            text="La CVEC est une contribution obligatoire pour les étudiants. " * 3,
            source_url="https://cvec.etudiant.gouv.fr",
            title="CVEC | Contribution Vie Étudiante",
            name="CVEC",
            category="etudes",
            heading="La CVEC c'est quoi",
            score=0.71,
        ),
    ]
