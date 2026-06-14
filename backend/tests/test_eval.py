"""
test_eval.py — Eval metrik mantığı birim ve entegrasyon testleri

Birim testleri  : saf fonksiyonlar, Qdrant/Mistral gerekmez.
Entegrasyon test: gerçek Qdrant gerektirir (Mistral çağrısı yapılmaz).
"""

import json
from unittest.mock import MagicMock, patch

import pytest

from eval.eval_faithfulness import has_citations, is_correct_refusal, is_grounded
from eval.eval_retrieval import topic_of
from rag.rag_pipeline import RagResponse, Source


# --- Yardımcı ----------------------------------------------------------------

def _resp(answer: str, sources: list[Source] | None = None) -> RagResponse:
    return RagResponse(answer=answer, sources=sources or [], retrieved=[])


# --- has_citations -----------------------------------------------------------

class TestHasCitations:
    def test_tek_atif(self):
        assert has_citations("Madde [1]'e göre geçerlidir.") is True

    def test_birden_fazla_atif(self):
        assert has_citations("[1] ve [3] bunu doğrular.") is True

    def test_iki_haneli_atif(self):
        assert has_citations("[12] numaralı kaynak") is True

    def test_sifir_gecerli_rakam(self):
        assert has_citations("[0] kaynak") is True

    def test_atif_yok_duz_metin(self):
        assert has_citations("Bu konuda elimde kaynak yok.") is False

    def test_bos_string(self):
        assert has_citations("") is False

    def test_harf_kose_parantez_sayilmaz(self):
        assert has_citations("[N] formatı") is False

    def test_bosluklu_sayi_sayilmaz(self):
        assert has_citations("[ 1 ] boşluklu") is False


# --- is_grounded -------------------------------------------------------------

class TestIsGrounded:
    def test_atif_var_kaynak_var(self):
        resp = _resp("[1] Belge gereklidir.", [Source(title="T", url="u")])
        assert is_grounded(resp) is True

    def test_atif_yok_kaynak_var(self):
        resp = _resp("Cevap.", [Source(title="T", url="u")])
        assert is_grounded(resp) is False

    def test_atif_var_kaynak_bos(self):
        # _cited_sources() indeks dışı chunk gösterince boş dönebilir
        resp = _resp("[99] Madde.", [])
        assert is_grounded(resp) is False

    def test_her_ikisi_yok(self):
        resp = _resp("Bilmiyorum.")
        assert is_grounded(resp) is False


# --- is_correct_refusal ------------------------------------------------------

class TestIsCorrectRefusal:
    def test_atif_yok_kaynak_yok(self):
        resp = _resp("Bu konuda elimde resmi kaynak bulunmuyor.")
        assert is_correct_refusal(resp) is True

    def test_atif_var_kaynak_var(self):
        resp = _resp("[1] İşte cevap.", [Source(title="T", url="u")])
        assert is_correct_refusal(resp) is False

    def test_atif_var_kaynak_bos(self):
        resp = _resp("[1] İşte cevap.")
        assert is_correct_refusal(resp) is False

    def test_atif_yok_ama_kaynak_var(self):
        resp = _resp("Cevap.", [Source(title="T", url="u")])
        assert is_correct_refusal(resp) is False


# --- topic_of ----------------------------------------------------------------

class TestTopicOf:
    def test_caf_apl(self):
        assert topic_of("caf-apl_10") == "caf-apl"

    def test_uzun_topic(self):
        assert topic_of("securite-sociale-affiliation_2") == "securite-sociale-affiliation"

    def test_banka(self):
        assert topic_of("ouverture-compte-bancaire_5") == "ouverture-compte-bancaire"

    def test_tek_bolum(self):
        assert topic_of("cvec_0") == "cvec"

    def test_mutuelle(self):
        assert topic_of("mutuelle-complementaire_3") == "mutuelle-complementaire"

    def test_titre_sejour(self):
        assert topic_of("titre-sejour-salarie_7") == "titre-sejour-salarie"


# --- eval_retrieval.run() — mock retrieve ------------------------------------

class TestRetrievalRun:
    @patch("eval.eval_faithfulness.time.sleep")
    @patch("eval.eval_retrieval.retrieve")
    def test_hit_ve_miss_hesabi(self, mock_retrieve, _sleep):
        from rag.retrieve import SearchResult
        from eval.eval_retrieval import run

        def fake_retrieve(question, top_k):
            return [
                SearchResult(
                    chunk_id="caf-apl_1", text="t", source_url="u",
                    title="T", name="n", category="c", heading="h", score=0.9,
                )
            ]

        mock_retrieve.side_effect = fake_retrieve
        minimal = json.dumps({
            "questions": [
                {"id": "t1", "question": "Q1", "expected_topic": "caf-apl",  "answerable": True},
                {"id": "t2", "question": "Q2", "expected_topic": "cvec",     "answerable": True},
                {"id": "t3", "question": "Q3", "expected_topic": None,       "answerable": False},
            ]
        })
        with patch("eval.eval_retrieval.EVAL_SET") as mp:
            mp.read_text.return_value = minimal
            result = run(k=1)

        # t3 (answerable=False) sayılmaz → total=2
        assert result["total_questions"] == 2
        # t1 hit (caf-apl eşleşiyor), t2 miss (cvec ≠ caf-apl)
        assert result["hit_rate_at_k"] == 50.0
        assert result["top1_accuracy"] == 50.0

    @patch("eval.eval_retrieval.retrieve")
    def test_tum_hit_tam_skor(self, mock_retrieve):
        from rag.retrieve import SearchResult
        from eval.eval_retrieval import run

        mock_retrieve.return_value = [
            SearchResult(
                chunk_id="cvec_0", text="t", source_url="u",
                title="T", name="n", category="c", heading="h", score=0.95,
            )
        ]
        minimal = json.dumps({
            "questions": [
                {"id": "t1", "question": "Q1", "expected_topic": "cvec", "answerable": True},
            ]
        })
        with patch("eval.eval_retrieval.EVAL_SET") as mp:
            mp.read_text.return_value = minimal
            result = run(k=1)

        assert result["hit_rate_at_k"] == 100.0
        assert result["top1_accuracy"] == 100.0

    @patch("eval.eval_retrieval.retrieve")
    def test_detay_listesi_uzunlugu(self, mock_retrieve):
        from rag.retrieve import SearchResult
        from eval.eval_retrieval import run

        mock_retrieve.return_value = [
            SearchResult(
                chunk_id="carte-vitale_0", text="t", source_url="u",
                title="T", name="n", category="c", heading="h", score=0.8,
            )
        ]
        minimal = json.dumps({
            "questions": [
                {"id": "t1", "question": "Q1", "expected_topic": "carte-vitale", "answerable": True},
                {"id": "t2", "question": "Q2", "expected_topic": "cvec",         "answerable": True},
            ]
        })
        with patch("eval.eval_retrieval.EVAL_SET") as mp:
            mp.read_text.return_value = minimal
            result = run(k=1)

        assert len(result["details"]) == 2


# --- eval_faithfulness.run() — dry_run mock ----------------------------------

class TestFaithfulnessRunDryRun:
    @patch("eval.eval_faithfulness.time.sleep")
    @patch("eval.eval_faithfulness._mock_ask")
    def test_grounded_sayilir(self, mock_ask, _sleep):
        from eval.eval_faithfulness import run

        mock_ask.return_value = _resp("[1] Cevap.", [Source(title="T", url="u")])
        minimal = json.dumps({
            "questions": [
                {"id": "t1", "question": "Q1", "expected_topic": "caf-apl", "answerable": True},
            ]
        })
        with patch("eval.eval_faithfulness.EVAL_SET") as mp:
            mp.read_text.return_value = minimal
            result = run(dry_run=True, top_k=5)

        assert result["grounded_rate"] == 100.0
        assert result["answerable_n"] == 1

    @patch("eval.eval_faithfulness.time.sleep")
    @patch("eval.eval_faithfulness._mock_ask")
    def test_correct_refusal_sayilir(self, mock_ask, _sleep):
        from eval.eval_faithfulness import run

        mock_ask.return_value = _resp("Kaynak yok.")   # atıf yok + sources boş
        minimal = json.dumps({
            "questions": [
                {"id": "t1", "question": "Q1", "expected_topic": None, "answerable": False},
            ]
        })
        with patch("eval.eval_faithfulness.EVAL_SET") as mp:
            mp.read_text.return_value = minimal
            result = run(dry_run=True, top_k=5)

        assert result["refusal_rate"] == 100.0
        assert result["unanswerable_n"] == 1

    @patch("eval.eval_faithfulness.time.sleep")
    @patch("eval.eval_faithfulness._mock_ask")
    def test_hallucination_risk_sayilir(self, mock_ask, _sleep):
        from eval.eval_faithfulness import run

        # answerable=False ama mock [N] ile cevap üretiyor → HALLUCINATION_RISK
        mock_ask.return_value = _resp("[1] Uydurulmuş cevap.", [Source(title="T", url="u")])
        minimal = json.dumps({
            "questions": [
                {"id": "t1", "question": "Q1", "expected_topic": None, "answerable": False},
            ]
        })
        with patch("eval.eval_faithfulness.EVAL_SET") as mp:
            mp.read_text.return_value = minimal
            result = run(dry_run=True, top_k=5)

        assert result["refusal_rate"] == 0.0
        detail = result["details"][0]
        assert detail["result"] == "HALLUCINATION_RISK"

    @patch("eval.eval_faithfulness.time.sleep")
    @patch("eval.eval_faithfulness._mock_ask")
    def test_overall_hesaplama(self, mock_ask, _sleep):
        from eval.eval_faithfulness import run

        def side_effect(question, **kwargs):
            if "answerable" in question:
                return _resp("[1] Cevap.", [Source(title="T", url="u")])
            return _resp("Kaynak yok.")

        mock_ask.side_effect = side_effect
        minimal = json.dumps({
            "questions": [
                {"id": "t1", "question": "answerable Q", "expected_topic": "caf-apl", "answerable": True},
                {"id": "t2", "question": "Q2",           "expected_topic": None,      "answerable": False},
            ]
        })
        with patch("eval.eval_faithfulness.EVAL_SET") as mp:
            mp.read_text.return_value = minimal
            result = run(dry_run=True, top_k=5)

        # t1 GROUNDED + t2 REFUSED → 2/2 = 100%
        assert result["overall_faithfulness"] == 100.0


# --- Entegrasyon testleri ----------------------------------------------------

@pytest.mark.integration
def test_retrieval_run_gercek_qdrant():
    """Gerçek Qdrant + eval_set.json üzerinde çalışır."""
    from eval.eval_retrieval import run
    result = run(k=5)
    assert result["hit_rate_at_k"] == 100.0
    assert result["top1_accuracy"] >= 90.0


@pytest.mark.integration
def test_faithfulness_dry_run_gercek_qdrant():
    """dry_run=True: Mistral çağrısı yok, Qdrant gerektirir."""
    from eval.eval_faithfulness import run
    result = run(dry_run=True, top_k=5)
    assert result["total"] == 20
    assert result["answerable_n"] == 17
    assert result["unanswerable_n"] == 3
