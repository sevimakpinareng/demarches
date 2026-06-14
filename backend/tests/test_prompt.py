"""
test_prompt.py — prompt.py birim testleri

build_prompt'un çıktısını doğrular: yapı, içerik, sadakat kuralları.
Qdrant veya Mistral gerektirmez — her zaman çalışır.
"""

import pytest

from rag.prompt import SYSTEM_PROMPT, build_prompt


class TestBuildPromptYapi:
    def test_iki_deger_donuyor(self, fake_search_results):
        """build_prompt (system, user) demeti döndürmeli."""
        result = build_prompt("test sorusu", fake_search_results)
        assert isinstance(result, tuple)
        assert len(result) == 2

    def test_tipler_string(self, fake_search_results):
        system, user = build_prompt("test sorusu", fake_search_results)
        assert isinstance(system, str) and len(system) > 0
        assert isinstance(user, str) and len(user) > 0

    def test_bos_chunk_listesiyle_calisir(self):
        """Chunk yokken prompt oluşturulabilmeli (uç durum)."""
        system, user = build_prompt("soru", [])
        assert "soru" in user


class TestUserPromptIcerik:
    def test_soru_dahil(self, fake_search_results):
        soru = "Sécurité sociale'a nasıl kaydolunur?"
        _, user = build_prompt(soru, fake_search_results)
        assert soru in user

    def test_chunk_metinleri_dahil(self, fake_search_results):
        _, user = build_prompt("soru", fake_search_results)
        for chunk in fake_search_results:
            assert chunk.text.strip()[:50] in user

    def test_kaynak_urlleri_dahil(self, fake_search_results):
        _, user = build_prompt("soru", fake_search_results)
        unique_urls = {c.source_url for c in fake_search_results}
        for url in unique_urls:
            assert url in user

    def test_chunk_basliклari_dahil(self, fake_search_results):
        _, user = build_prompt("soru", fake_search_results)
        for chunk in fake_search_results:
            assert chunk.title in user

    def test_numaralandirma_var(self, fake_search_results):
        """Chunk'lar [1], [2], [3] şeklinde numaralandırılmalı."""
        _, user = build_prompt("soru", fake_search_results)
        for i in range(1, len(fake_search_results) + 1):
            assert f"[{i}]" in user

    def test_sadakat_uyarisi_var(self, fake_search_results):
        """user_prompt'un sonunda kaynaklara sadakat uyarısı tekrarlanmalı."""
        _, user = build_prompt("soru", fake_search_results)
        # user mesajının sonunda "EKLEME" veya benzeri kısıtlayıcı ifade olmalı
        assert "EKLEME" in user or "kaynaklara" in user.lower()


class TestSystemPromptKurallar:
    def test_sadece_kaynak_kurali(self):
        """System prompt yalnızca verilen kaynaklara dayandırma kuralını içermeli."""
        assert "eğitim verilerinden" in SYSTEM_PROMPT.lower() or \
               "kaynaklardaki" in SYSTEM_PROMPT.lower()

    def test_uydurma_yasagi(self):
        """System prompt açıkça uydurmayı yasaklamalı."""
        assert "UYDURMA" in SYSTEM_PROMPT or "uydurma" in SYSTEM_PROMPT.lower()

    def test_bilgi_yok_fallback(self):
        """System prompt 'bilgim yok' geri dönüş cümlesini içermeli."""
        assert "elimde" in SYSTEM_PROMPT.lower() or "bulunmuyor" in SYSTEM_PROMPT.lower()

    def test_dil_kurali(self):
        """System prompt cevabın soru diliyle aynı olmasını istemeli."""
        assert "dil" in SYSTEM_PROMPT.lower() or "aynı" in SYSTEM_PROMPT.lower()

    def test_kaynak_gosterimi_kurali(self):
        """System prompt kaynağın belirtilmesini istemeli."""
        assert "kaynak" in SYSTEM_PROMPT.lower()
