"""
check_relevance.py — Elle alaka kontrolü

Örnek idari soruları retrieve.py'den geçirir ve sonuçları
okunaklı biçimde yazdırır. Amaç: dönen parçaların gerçekten
alakalı olup olmadığını gözle doğrulamak.

Kullanım:
    python -m eval.check_relevance              # tüm sorular, top 3
    python -m eval.check_relevance --top-k 5   # top 5 sonuç
"""

import argparse
import sys
from pathlib import Path

# backend/ kök dizinini path'e ekle (modül olarak da çalışsın)
sys.path.insert(0, str(Path(__file__).parent.parent))

from rag.retrieve import retrieve, SearchResult

# ---------------------------------------------------------------------------

QUERIES = [
    {
        "soru": "Öğrenci olarak Fransa'da sağlık sigortasına nasıl kaydolurum?",
        "beklenen_konu": "sécurité sociale / CVEC",
    },
    {
        "soru": "CAF'tan konut yardımı (APL) almak için nasıl başvururum?",
        "beklenen_konu": "CAF – APL",
    },
    {
        "soru": "Fransa'da banka hesabı açmak için hangi belgeler gerekiyor?",
        "beklenen_konu": "banka hesabı",
    },
    {
        "soru": "Titre de séjour başvurusu için gerekli belgeler nelerdir?",
        "beklenen_konu": "titre de séjour",
    },
    {
        "soru": "CVEC ödeme zorunluluğu nedir ve nasıl ödenir?",
        "beklenen_konu": "CVEC",
    },
    {
        "soru": "Kiracı olarak depozito iadesini nasıl talep edebilirim?",
        "beklenen_konu": "logement / CAF",
    },
    {
        "soru": "Fransa'da sağlık sigortasına nasıl kaydolurum? Hangi belgeleri götürmeliyim?",
        "beklenen_konu": "sécurité sociale",
    },
    {
        "soru": "Carte Vitale nasıl alınır ve kaybedilirse ne yapılır?",
        "beklenen_konu": "carte vitale",
    },
]

PREVIEW_LEN = 220   # metin önizlemesi için karakter sayısı
SEP = "─" * 72


def _score_bar(score: float, width: int = 20) -> str:
    """Skoru görsel bir çubukla göster."""
    filled = round(score * width)
    return "█" * filled + "░" * (width - filled)


def print_query_results(
    query_info: dict,
    results: list[SearchResult],
    top_k: int,
) -> None:
    soru     = query_info["soru"]
    beklenen = query_info["beklenen_konu"]

    print(f"\n{SEP}")
    print(f"  SORU    : {soru}")
    print(f"  BEKLENEN: {beklenen}")
    print(SEP)

    if not results:
        print("  [sonuç yok]")
        return

    for i, r in enumerate(results[:top_k], 1):
        preview = r.text[:PREVIEW_LEN].replace("\n", " ").strip()
        if len(r.text) > PREVIEW_LEN:
            preview += "…"

        bar = _score_bar(r.score)
        print(f"\n  [{i}] {bar}  skor={r.score:.4f}")
        print(f"      kategori : {r.category}")
        print(f"      konu     : {r.name}")
        print(f"      başlık   : {r.title}")
        print(f"      kaynak   : {r.source_url}")
        print(f"      metin    : {preview}")

    print()


def main() -> None:
    parser = argparse.ArgumentParser(description="RAG alaka kontrolü")
    parser.add_argument(
        "--top-k", type=int, default=3,
        help="Her soru için kaç sonuç gösterilsin (varsayılan: 3)",
    )
    args = parser.parse_args()

    print(f"\n{'='*72}")
    print(f"  Démarches RAG — Elle Alaka Kontrolü  (top_k={args.top_k})")
    print(f"{'='*72}")
    print(f"  {len(QUERIES)} soru işlenecek. Qdrant ve Docker çalışıyor olmalı.")

    for query_info in QUERIES:
        try:
            results = retrieve(query_info["soru"], top_k=args.top_k)
            print_query_results(query_info, results, args.top_k)
        except Exception as exc:
            print(f"\n  HATA ({query_info['soru'][:40]}…): {exc}")

    print(f"\n{'='*72}")
    print("  Kontrol tamamlandı.")
    print(f"{'='*72}\n")


if __name__ == "__main__":
    main()
