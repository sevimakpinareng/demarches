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


def generate(prompt: str, system_prompt: str | None = None) -> str:
    """
    Mistral'a bir prompt gönderir ve yanıt metnini döndürür.

    Args:
        prompt:        Kullanıcı mesajı (kaynaklar + soru).
        system_prompt: Opsiyonel sistem mesajı (davranış kuralları).
                       Mistral'da kural zorlama için 'user' rolünden etkilidir.

    Returns:
        Modelin ürettiği yanıt string'i.

    Raises:
        EnvironmentError: API anahtarı eksik veya placeholder.
        RuntimeError:     Mistral API hatası veya timeout.
    """
    client = _get_client()

    messages = []
    if system_prompt:
        messages.append({"role": "system", "content": system_prompt})
    messages.append({"role": "user", "content": prompt})

    try:
        response = client.chat.complete(
            model=MODEL,
            messages=messages,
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


def generate_stream(prompt: str, system_prompt: str | None = None):
    """
    Mistral streaming API: token token yield eden generator.
    Mevcut generate() dokunulmadan korunur; bu fonksiyon paralel bir yol.

    Yields:
        str — her gelende bir metin parçası (delta content)

    Raises:
        EnvironmentError: API anahtarı eksik.
        RuntimeError:     401 / 429 / timeout / ağ hatası.
    """
    client = _get_client()

    messages = []
    if system_prompt:
        messages.append({"role": "system", "content": system_prompt})
    messages.append({"role": "user", "content": prompt})

    try:
        with client.chat.stream(model=MODEL, messages=messages) as stream:
            for event in stream:
                delta = event.data.choices[0].delta.content
                if delta:
                    yield delta

    except SDKError as exc:
        status = getattr(exc, "status_code", None)
        if status == 401:
            raise RuntimeError("Mistral API anahtarı geçersiz (401 Unauthorized).") from exc
        if status == 429:
            raise RuntimeError("Mistral API rate limit aşıldı (429). Kısa süre bekle.") from exc
        raise RuntimeError(f"Mistral streaming hatası ({status}): {exc}") from exc

    except Exception as exc:
        raise RuntimeError(f"Mistral streaming isteği başarısız: {exc}") from exc
