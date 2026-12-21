"""
bootstrap.py — API açılışında Qdrant koleksiyonunu otomatik doldurur.

Neden gerekli: Qdrant burada Render'da kendi container'ımızda, kalıcı disksiz
çalışıyor (ücretsiz plan disk desteklemiyor). Yani container her yeniden
başladığında (redeploy, crash, Render'ın kendi bakım yeniden başlatması)
koleksiyon sıfırlanmış olabilir. Bu modül, API ayağa kalkarken koleksiyonun
boş olup olmadığını kontrol eder; boşsa chunks.json + embedding modelinden
otomatik olarak yeniden indeksler — elle 'python -m rag.index' çalıştırmaya
gerek kalmaz.

İş parçacığı: FastAPI başlarken /health hemen yanıt vermeli (Render health
check bunu bekliyor), bu yüzden indeksleme engelleyici değil, arka planda
bir thread'de çalışır. İndeksleme bitene kadar /ask isteklerine normal
ConnectionError (503) döner — bu zaten var olan hata yönetimiyle uyumlu.
"""

import json
import logging
import threading

log = logging.getLogger(__name__)

_thread_lock = threading.Lock()
_started = False
_index_lock = threading.Lock()


def ensure_indexed_sync() -> int:
    """
    Qdrant koleksiyonunun dolu olduğundan emin olur; boşsa/kayıpsa çağıran
    thread'i bloklayarak senkron şekilde yeniden indeksler ve son nokta
    sayısını döndürür.

    Hem uygulama açılışındaki arka plan thread'i (_run), hem de retrieve.py
    bir sorgu sırasında koleksiyonun kaybolduğunu (demarches-qdrant kalıcı
    disksiz çalıştığı için Render'ın ücretsiz planında ~15 dk hareketsizlik
    sonrası spin-down olup sıfırlanabiliyor) fark ettiğinde çağırır. Eşzamanlı
    çağrılarda ikinci bir gereksiz yeniden indekslemeyi önlemek için kilitli.
    """
    from rag.embed import embed_passages
    from rag.index import (
        _CHUNKS_FILE,
        COLLECTION,
        build_points,
        ensure_collection,
        get_client,
        upsert_batched,
    )

    with _index_lock:
        client = get_client()
        ensure_collection(client)

        existing = client.count(collection_name=COLLECTION).count
        if existing > 0:
            log.info("Qdrant koleksiyonu zaten dolu (%d nokta) — indeksleme atlandı.", existing)
            return existing

        if not _CHUNKS_FILE.exists():
            log.error("chunks.json bulunamadı, otomatik indeksleme yapılamıyor: %s", _CHUNKS_FILE)
            return 0

        log.info("Qdrant koleksiyonu boş — otomatik indeksleme başlıyor (bu birkaç dakika sürebilir)...")
        chunks = json.loads(_CHUNKS_FILE.read_text(encoding="utf-8"))
        texts = [c["text"] for c in chunks]

        embeddings = embed_passages(texts)
        points = build_points(chunks, embeddings)
        upsert_batched(client, points)

        count = client.count(collection_name=COLLECTION).count
        log.info("Otomatik indeksleme tamamlandı: %d nokta.", count)
        return count


def _run() -> None:
    try:
        ensure_indexed_sync()
    except Exception:
        log.exception("Otomatik indeksleme başarısız oldu.")


def ensure_indexed_in_background() -> None:
    """Uygulama başlarken bir kez çağrılır; işi ayrı bir thread'de başlatır."""
    global _started
    with _thread_lock:
        if _started:
            return
        _started = True
    thread = threading.Thread(target=_run, name="qdrant-bootstrap", daemon=True)
    thread.start()
