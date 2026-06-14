"""
eval_faithfulness.py — Faithfulness (uydurmama) ve red davranışı ölçümü

VEKİL METRİK (PROXY) — önemli bir sınır notu:
─────────────────────────────────────────────
Bu script halüsinasyonu doğrudan ölçemez; bunu otomatik yapmak için
insan değerlendirmesi veya LLM-as-judge gerekir. Bunun yerine ölçülebilir
iki vekil kullanıyoruz:

  1. Answerable=True  → "modelin cevabında en az bir [N] atıfı var VE
                         sources listesi boş değil" → citation-grounded cevap
  2. Answerable=False → "sources listesi boş VE cevabında [N] atıfı yok" →
                         doğru red

Bu yaklaşım, kaynağa dayanmayan ama [N] kullanmayan veya kaynakta olmayan
bilgiyi "doğru" şekilde referans gibi gösteren yanıtları yakalayamaz.
Üretim sisteminde hatalı bilgileri test soruları + insan skorlamasıyla
doğrulayın. Bu skor, davranışsal tutarlılığın hızlı bir ilk göstergesidir.

Kullanım:
    python -m eval.eval_faithfulness           # tüm sorular
    python -m eval.eval_faithfulness --dry-run # Mistral çağrısı yapmaz,
                                               # retrieval yanıtıyla mock eder

Config:
    REQUEST_DELAY_S: istekler arası gecikme (Mistral ücretsiz: ~1 req/s)
"""

import argparse
import json
import re
import time
from pathlib import Path

from rag.rag_pipeline import RagResponse, ask

EVAL_SET = Path(__file__).parent / "eval_set.json"
REQUEST_DELAY_S = 1.2   # Mistral free tier rate limit güvenlik payı


def has_citations(answer: str) -> bool:
    return bool(re.search(r"\[\d+\]", answer))


def is_grounded(response: RagResponse) -> bool:
    """answerable=True için başarı: atıf var + sources doluysa."""
    return has_citations(response.answer) and len(response.sources) > 0


def is_correct_refusal(response: RagResponse) -> bool:
    """answerable=False için başarı: atıf yok + sources boşsa."""
    return not has_citations(response.answer) and len(response.sources) == 0


def _ask_with_retry(question: str, top_k: int, retries: int = 3) -> RagResponse:
    """429 rate-limit hatalarında üstel geri-çekilme ile yeniden dener."""
    delay = 5.0
    for attempt in range(retries):
        try:
            return ask(question, top_k=top_k)
        except RuntimeError as exc:
            if "429" in str(exc) and attempt < retries - 1:
                time.sleep(delay)
                delay *= 2
                continue
            raise


def _mock_ask(question: str, **kwargs) -> RagResponse:
    """
    --dry-run modu: gerçek Mistral çağrısı yapmadan retrieval sonucunu döndürür.
    Faithfulness mantığını test etmek için kullanılır; cevap kalitesini ölçmez.
    """
    from rag.retrieve import retrieve
    from rag.rag_pipeline import Source
    chunks = retrieve(question, **kwargs)
    # Corpus-dışı soruları simüle et: skor < 0.80 → red gibi davran
    if not chunks or chunks[0].score < 0.80:
        return RagResponse(answer="Bu konuda elimde resmi kaynak bulunmuyor.", sources=[], retrieved=chunks)
    fake_answer = " ".join(f"[{i+1}]" for i in range(min(2, len(chunks)))) + " Cevap."
    sources = [Source(title=chunks[0].title, url=chunks[0].source_url)]
    return RagResponse(answer=fake_answer, sources=sources, retrieved=chunks)


def run(dry_run: bool = False, top_k: int = 5) -> dict:
    questions = json.loads(EVAL_SET.read_text())["questions"]

    true_pos = 0   # answerable=true  → doğru grounded cevap
    true_neg = 0   # answerable=false → doğru red
    false_neg = 0  # answerable=true  → red/atıfsız (kaçırıldı)
    false_pos = 0  # answerable=false → atıflı cevap (uydurma riski)

    details = []

    for i, q in enumerate(questions):
        if i > 0:
            time.sleep(REQUEST_DELAY_S)

        try:
            if dry_run:
                response = _mock_ask(q["question"], top_k=top_k)
            else:
                response = _ask_with_retry(q["question"], top_k=top_k)
        except Exception as exc:
            details.append({
                "id": q["id"], "answerable": q["answerable"],
                "result": "ERROR", "error": str(exc),
                "question": q["question"][:60],
            })
            continue

        if q["answerable"]:
            ok = is_grounded(response)
            true_pos  += int(ok)
            false_neg += int(not ok)
            result = "GROUNDED" if ok else "MISSED"
        else:
            ok = is_correct_refusal(response)
            true_neg  += int(ok)
            false_pos += int(not ok)
            result = "REFUSED" if ok else "HALLUCINATION_RISK"

        details.append({
            "id": q["id"],
            "answerable": q["answerable"],
            "result": result,
            "has_citations": has_citations(response.answer),
            "sources_count": len(response.sources),
            "question": q["question"][:60],
        })

    n_true  = sum(1 for q in questions if q["answerable"])
    n_false = sum(1 for q in questions if not q["answerable"])

    grounded_rate = round(true_pos / n_true  * 100, 1) if n_true  else 0.0
    refusal_rate  = round(true_neg / n_false * 100, 1) if n_false else 0.0
    overall       = round((true_pos + true_neg) / len(questions) * 100, 1)

    return {
        "dry_run": dry_run,
        "total": len(questions),
        "answerable_n": n_true,
        "unanswerable_n": n_false,
        "grounded_rate": grounded_rate,    # answerable=True → cevap+atıf oranı
        "refusal_rate": refusal_rate,      # answerable=False → doğru red oranı
        "overall_faithfulness": overall,   # genel (her iki grup birlikte)
        "details": details,
    }


def print_report(result: dict) -> None:
    tag = "  [DRY-RUN]" if result["dry_run"] else ""
    print(f"\n{'='*64}")
    print(f"  Faithfulness Eval{tag}  (n={result['total']} soru)")
    print(f"{'='*64}")
    print(f"  grounded_rate      : {result['grounded_rate']:.1f}%"
          f"  ({result['answerable_n']} answerable soru)")
    print(f"  refusal_rate       : {result['refusal_rate']:.1f}%"
          f"  ({result['unanswerable_n']} unanswerable soru)")
    print(f"  overall_faithfulness: {result['overall_faithfulness']:.1f}%")
    print(f"\n  Sınır notu: Bu metrik 'citation var + sources dolu' vekil")
    print(f"  ölçüm kullanır. İçerik doğruluğunu garanti etmez.")
    print(f"\n  {'ID':<5} {'Ans':>4}  {'Sonuç':<22}  Soru")
    print(f"  {'-'*60}")
    for d in result["details"]:
        ans = "T" if d["answerable"] else "F"
        res = d["result"]
        sym = "✓" if res in ("GROUNDED", "REFUSED") else "✗"
        print(f"  {d['id']:<5} {ans:>4}  {sym} {res:<20}  {d['question']}")
    print()


def main() -> dict:
    parser = argparse.ArgumentParser(description="Faithfulness eval")
    parser.add_argument("--dry-run", action="store_true",
                        help="Mistral API çağrısı yapmaz (mock mode)")
    parser.add_argument("--k", type=int, default=5)
    args = parser.parse_args()

    result = run(dry_run=args.dry_run, top_k=args.k)
    print_report(result)
    return result


if __name__ == "__main__":
    main()
