"""
eval_retrieval.py — Retrieval kalitesi ölçümü

Metrikler:
    hit_rate@k  : beklenen topic, top-k sonuçların herhangi birinde mi? (%)
    top1_accuracy: beklenen topic, 1. sonuçta mı? (%)

Yalnızca answerable=true sorular değerlendirilir.
Qdrant çalışıyor olmalıdır.

Kullanım:
    python -m eval.eval_retrieval            # varsayılan k=5
    python -m eval.eval_retrieval --k 3
"""

import argparse
import json
from pathlib import Path

from rag.retrieve import retrieve

EVAL_SET = Path(__file__).parent / "eval_set.json"


def topic_of(chunk_id: str) -> str:
    """
    chunk_id formatı: '{topic_id}_{chunk_index}'
    Örn. 'securite-sociale-affiliation_2' → 'securite-sociale-affiliation'
    """
    return "_".join(chunk_id.split("_")[:-1])


def run(k: int = 5) -> dict:
    questions = json.loads(EVAL_SET.read_text())["questions"]
    answerable = [q for q in questions if q["answerable"]]

    total = len(answerable)
    hits = 0
    top1 = 0

    details = []
    for q in answerable:
        results = retrieve(q["question"], top_k=k)
        retrieved_topics = [topic_of(r.chunk_id) for r in results]

        hit = q["expected_topic"] in retrieved_topics
        top1_hit = bool(retrieved_topics) and retrieved_topics[0] == q["expected_topic"]

        hits += int(hit)
        top1 += int(top1_hit)

        details.append({
            "id": q["id"],
            "question": q["question"][:60],
            "expected": q["expected_topic"],
            "top1_got": retrieved_topics[0] if retrieved_topics else None,
            "hit": hit,
            "top1_hit": top1_hit,
        })

    return {
        "k": k,
        "total_questions": total,
        "hit_rate_at_k": round(hits / total * 100, 1),
        "top1_accuracy": round(top1 / total * 100, 1),
        "details": details,
    }


def print_report(result: dict) -> None:
    k = result["k"]
    print(f"\n{'='*64}")
    print(f"  Retrieval Eval  (k={k}, n={result['total_questions']} soru)")
    print(f"{'='*64}")
    print(f"  hit_rate@{k}    : {result['hit_rate_at_k']:.1f}%")
    print(f"  top1_accuracy  : {result['top1_accuracy']:.1f}%")
    print(f"\n  {'ID':<5} {'Hit':>4} {'Top1':>5}  Soru")
    print(f"  {'-'*58}")
    for d in result["details"]:
        hit_sym  = "✓" if d["hit"]      else "✗"
        top_sym  = "✓" if d["top1_hit"] else "✗"
        mismatch = "" if d["top1_hit"] else f"  ← {d['top1_got']}"
        print(f"  {d['id']:<5} {hit_sym:>4} {top_sym:>5}  {d['question']}{mismatch}")
    print()


def main() -> None:
    parser = argparse.ArgumentParser(description="Retrieval eval")
    parser.add_argument("--k", type=int, default=5,
                        help="top-k değeri (varsayılan: 5)")
    args = parser.parse_args()

    result = run(k=args.k)
    print_report(result)
    return result


if __name__ == "__main__":
    main()
