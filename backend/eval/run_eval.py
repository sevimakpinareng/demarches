"""
run_eval.py — Retrieval + faithfulness evallerini tek komutla çalıştırır

Retrieval eval Qdrant gerektirir.
Faithfulness eval (gerçek mod) Mistral API anahtarı gerektirir.

Kullanım:
    python -m eval.run_eval           # gerçek Mistral çağrıları
    python -m eval.run_eval --dry-run # mock mod — Mistral çağrısı yapmaz
    python -m eval.run_eval --k 3     # farklı top-k değeri

Çıktı:
    - Her iki eval için detay rapor + özet tablo terminale yazdırılır
    - eval/results.md dosyasına Markdown tablo yazılır (README'ye yapıştırmaya hazır)
"""

import argparse
import datetime
from pathlib import Path

from eval.eval_faithfulness import print_report as print_faithfulness_report
from eval.eval_faithfulness import run as run_faithfulness
from eval.eval_retrieval import print_report as print_retrieval_report
from eval.eval_retrieval import run as run_retrieval

RESULTS_MD = Path(__file__).parent / "results.md"


def _print_summary(retrieval: dict, faithfulness: dict) -> None:
    k = retrieval["k"]
    dry = "  [dry-run]" if faithfulness["dry_run"] else ""
    print(f"\n{'='*64}")
    print(f"  ÖZET TABLO{dry}")
    print(f"{'='*64}")
    print(f"  {'Metrik':<32} {'Değer':>8}")
    print(f"  {'-'*42}")
    print(f"  {'hit_rate@' + str(k):<32} {retrieval['hit_rate_at_k']:>7.1f}%")
    print(f"  {'top1_accuracy':<32} {retrieval['top1_accuracy']:>7.1f}%")
    print(f"  {'grounded_rate':<32} {faithfulness['grounded_rate']:>7.1f}%")
    print(f"  {'refusal_rate':<32} {faithfulness['refusal_rate']:>7.1f}%")
    print(f"  {'overall_faithfulness':<32} {faithfulness['overall_faithfulness']:>7.1f}%")
    print()


def _write_results_md(retrieval: dict, faithfulness: dict) -> None:
    k = retrieval["k"]
    ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    dry_tag = " _(dry-run)_" if faithfulness["dry_run"] else ""

    lines = [
        f"# Eval Sonuçları{dry_tag}",
        "",
        f"_Son güncelleme: {ts}_",
        "",
        "## Özet",
        "",
        "| Metrik | Değer |",
        "|--------|------:|",
        f"| hit_rate@{k} | {retrieval['hit_rate_at_k']:.1f}% |",
        f"| top1_accuracy | {retrieval['top1_accuracy']:.1f}% |",
        f"| grounded_rate | {faithfulness['grounded_rate']:.1f}% |",
        f"| refusal_rate | {faithfulness['refusal_rate']:.1f}% |",
        f"| overall_faithfulness | {faithfulness['overall_faithfulness']:.1f}% |",
        "",
        f"**Retrieval** — {retrieval['total_questions']} soru, k={k}  ",
        f"**Faithfulness** — {faithfulness['total']} soru "
        f"({faithfulness['answerable_n']} answerable, "
        f"{faithfulness['unanswerable_n']} unanswerable)",
        "",
        "> **Not:** `grounded_rate`, modelin cevabında `[N]` atıf formatını kullanıp",
        "> kullanmadığını ölçen bir **vekil metriktir**. Gerçek içerik doğruluğunu",
        "> garanti etmez; insan değerlendirmesi veya LLM-as-judge gerektirir.",
        "",
        f"## Retrieval Detay (k={k})",
        "",
        f"| ID | Hit@{k} | Top-1 | Beklenen Topic | Soru |",
        "|-----|:------:|:-----:|----------------|------|",
    ]

    for d in retrieval["details"]:
        hit = "✓" if d["hit"] else "✗"
        top = "✓" if d["top1_hit"] else "✗"
        lines.append(
            f"| {d['id']} | {hit} | {top} | {d['expected']} | {d['question'][:50]} |"
        )

    lines += [
        "",
        "## Faithfulness Detay",
        "",
        "| ID | Ans | Sonuç | Soru |",
        "|----|:---:|-------|------|",
    ]

    for d in faithfulness["details"]:
        ans = "T" if d["answerable"] else "F"
        lines.append(f"| {d['id']} | {ans} | {d['result']} | {d['question'][:55]} |")

    RESULTS_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"  → {RESULTS_MD} güncellendi.\n")


def main() -> None:
    parser = argparse.ArgumentParser(description="Retrieval + Faithfulness eval koşturucu")
    parser.add_argument("--dry-run", action="store_true",
                        help="Mistral API çağrısı yapmaz (faithfulness mock modu)")
    parser.add_argument("--k", type=int, default=5, help="top-k değeri (varsayılan: 5)")
    args = parser.parse_args()

    print("\n[1/2] Retrieval eval çalışıyor...")
    retrieval = run_retrieval(k=args.k)
    print_retrieval_report(retrieval)

    print("[2/2] Faithfulness eval çalışıyor...")
    if args.dry_run:
        print("      (dry-run — Mistral çağrısı yapılmıyor)\n")
    faithfulness = run_faithfulness(dry_run=args.dry_run, top_k=args.k)
    print_faithfulness_report(faithfulness)

    _print_summary(retrieval, faithfulness)
    _write_results_md(retrieval, faithfulness)


if __name__ == "__main__":
    main()
