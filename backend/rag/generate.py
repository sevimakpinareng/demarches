"""
generate.py — Cohere API istemcisi

Modül olarak kullanım (rag_pipeline.py tarafından import edilir):
    from rag.generate import generate

Config (.env'den):
    COHERE_API_KEY   (zorunlu — ücretsiz, kredi kartı gerekmez:
                       https://dashboard.cohere.com/api-keys)
    COHERE_MODEL     (varsayılan: command-a-plus-05-2026)
    COHERE_TIMEOUT   (saniye, varsayılan: 30)

NOT: Bu modül sırasıyla Mistral ve Google Gemini kullandı. Mistral'in API
kullanımı kart/ödeme yöntemi gerektiriyor; Gemini'nin yeni "AQ." formatındaki
anahtarları Google'ın kendi tarafında bilinen, çözülmemiş bir bug nedeniyle
401 ACCESS_TOKEN_TYPE_UNSUPPORTED hatası veriyor. Cohere'in ücretsiz deneme
anahtarı (kart gerekmez, ayda 1000 istek) güvenilir çalıştığı için ona
geçildi.
"""

import logging
import os
from pathlib import Path

from dotenv import load_dotenv
import cohere
from cohere.errors import BadRequestError, TooManyRequestsError

load_dotenv(Path(__file__).parent.parent.parent / ".env")

log = logging.getLogger(__name__)

# --- Config ----------------------------------------------------------------

MODEL   = os.getenv("COHERE_MODEL", "command-a-plus-05-2026")
TIMEOUT = int(os.getenv("COHERE_TIMEOUT", "30"))

# ---------------------------------------------------------------------------


def _get_client() -> cohere.ClientV2:
    api_key = os.getenv("COHERE_API_KEY", "")
    if not api_key or api_key == "your_api_key_here":
        raise EnvironmentError(
            "COHERE_API_KEY .env dosyasında tanımlı değil veya hâlâ placeholder. "
            "Ücretsiz bir anahtar alın (kredi kartı gerekmez): "
            "https://dashboard.cohere.com/api-keys"
        )
    return cohere.ClientV2(api_key=api_key, timeout=TIMEOUT)


def _build_messages(prompt: str, system_prompt: str | None) -> list[dict]:
    messages = []
    if system_prompt:
        messages.append({"role": "system", "content": system_prompt})
    messages.append({"role": "user", "content": prompt})
    return messages


def _handle_error(exc: Exception, context: str) -> RuntimeError:
    status = getattr(exc, "status_code", None)
    if isinstance(exc, TooManyRequestsError) or status == 429:
        return RuntimeError("Cohere API rate limit aşıldı (429). Kısa süre bekle.")
    if status == 401 or status == 403:
        return RuntimeError(f"Cohere API anahtarı geçersiz ({status}).")
    if isinstance(exc, BadRequestError):
        return RuntimeError(f"Cohere API geçersiz istek (400): {exc}")
    if status is not None:
        return RuntimeError(f"Cohere API hatası ({status}): {exc}")
    return RuntimeError(f"Cohere {context} başarısız: {exc}")


def generate(prompt: str, system_prompt: str | None = None) -> str:
    """
    Cohere'e bir prompt gönderir ve yanıt metnini döndürür.

    Args:
        prompt:        Kullanıcı mesajı (kaynaklar + soru).
        system_prompt: Opsiyonel sistem mesajı (davranış kuralları).

    Returns:
        Modelin ürettiği yanıt string'i.

    Raises:
        EnvironmentError: API anahtarı eksik veya placeholder.
        RuntimeError:     Cohere API hatası veya timeout.
    """
    client = _get_client()
    messages = _build_messages(prompt, system_prompt)

    try:
        response = client.chat(model=MODEL, messages=messages)
        # command-a-plus gibi "thinking" modelleri content listesine önce bir
        # ThinkingAssistantMessageResponseContentItem (type="thinking", .text
        # yok, .thinking var) ekleyebiliyor — asıl cevap type="text" olan
        # item'da. İlk elemanı körlemesine almak yerine text olanı seçiyoruz.
        text_parts = [
            item.text
            for item in response.message.content
            if getattr(item, "type", None) == "text" and getattr(item, "text", None)
        ]
        if not text_parts:
            raise RuntimeError("Cohere yanıtında metin içeriği bulunamadı (sadece 'thinking' döndü).")
        return "".join(text_parts)

    except Exception as exc:
        raise _handle_error(exc, "isteği") from exc


def generate_stream(prompt: str, system_prompt: str | None = None):
    """
    Cohere streaming API: token token yield eden generator.
    Mevcut generate() dokunulmadan korunur; bu fonksiyon paralel bir yol.

    Yields:
        str — her gelende bir metin parçası (delta content)

    Raises:
        EnvironmentError: API anahtarı eksik.
        RuntimeError:     401 / 429 / timeout / ağ hatası.
    """
    client = _get_client()
    messages = _build_messages(prompt, system_prompt)

    try:
        for event in client.chat_stream(model=MODEL, messages=messages):
            if event and event.type == "content-delta":
                delta = event.delta.message.content.text
                if delta:
                    yield delta

    except Exception as exc:
        raise _handle_error(exc, "streaming isteği") from exc
