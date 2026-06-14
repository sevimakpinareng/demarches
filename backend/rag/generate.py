"""
generate.py — Mistral API istemcisi

Modül olarak kullanım (rag_pipeline.py tarafından import edilir):
    from rag.generate import generate

Config (.env'den):
    MISTRAL_API_KEY   (zorunlu)
    MISTRAL_MODEL     (varsayılan: mistral-small-latest)
    MISTRAL_TIMEOUT   (saniye, varsayılan: 30)
"""

import logging
import os
from pathlib import Path

from dotenv import load_dotenv
from mistralai import Mistral
from mistralai.models import SDKError

load_dotenv(Path(__file__).parent.parent.parent / ".env")

log = logging.getLogger(__name__)

# --- Config ----------------------------------------------------------------

MODEL   = os.getenv("MISTRAL_MODEL", "mistral-small-latest")
TIMEOUT = int(os.getenv("MISTRAL_TIMEOUT", "30"))

# ---------------------------------------------------------------------------


def _get_client() -> Mistral:
    api_key = os.getenv("MISTRAL_API_KEY", "")
    if not api_key or api_key == "your_api_key_here":
        raise EnvironmentError(
            "MISTRAL_API_KEY .env dosyasında tanımlı değil veya hâlâ placeholder. "
            "Gerçek anahtarınızı ekleyin: https://console.mistral.ai"
        )
    return Mistral(api_key=api_key, timeout_ms=TIMEOUT * 1000)


def generate(prompt: str) -> str:
    """
    Mistral'a bir prompt gönderir ve yanıt metnini döndürür.

    Args:
        prompt: Sistem + kullanıcı mesajlarını içeren tam prompt metni.

    Returns:
        Modelin ürettiği yanıt string'i.

    Raises:
        EnvironmentError: API anahtarı eksik veya placeholder.
        RuntimeError:     Mistral API hatası veya timeout.
    """
    client = _get_client()

    try:
        response = client.chat.complete(
            model=MODEL,
            messages=[{"role": "user", "content": prompt}],
        )
        return response.choices[0].message.content

    except SDKError as exc:
        status = getattr(exc, "status_code", None)
        if status == 401:
            raise RuntimeError("Mistral API anahtarı geçersiz (401 Unauthorized).") from exc
        if status == 429:
            raise RuntimeError("Mistral API rate limit aşıldı (429). Kısa süre bekle.") from exc
        raise RuntimeError(f"Mistral API hatası ({status}): {exc}") from exc

    except Exception as exc:
        # Timeout ve diğer ağ hataları
        raise RuntimeError(f"Mistral isteği başarısız: {exc}") from exc
