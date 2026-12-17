"""
generate.py — Google Gemini API istemcisi

Modül olarak kullanım (rag_pipeline.py tarafından import edilir):
    from rag.generate import generate

Config (.env'den):
    GEMINI_API_KEY   (zorunlu — Google AI Studio'dan ücretsiz alınır,
                       kredi kartı gerekmez: https://aistudio.google.com/apikey)
    GEMINI_MODEL     (varsayılan: gemini-3.8-flash)
    GEMINI_TIMEOUT   (saniye, varsayılan: 30)

NOT: Bu modül önceden Mistral API kullanıyordu. Mistral'in API tarafı
(konsoldaki chat arayüzünün aksine) ücretsiz değil — kullanım için ödeme
yöntemi/kart şartı var. Gemini API'nin ücretsiz katmanı (Google AI Studio
anahtarıyla) kart gerektirmeden kullanılabiliyor, bu yüzden geçiş yapıldı.
"""

import logging
import os
from pathlib import Path

from dotenv import load_dotenv
from google import genai
from google.genai import errors, types

load_dotenv(Path(__file__).parent.parent.parent / ".env")

log = logging.getLogger(__name__)

# --- Config ----------------------------------------------------------------

MODEL   = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")
TIMEOUT = int(os.getenv("GEMINI_TIMEOUT", "30"))

# ---------------------------------------------------------------------------


def _get_client() -> genai.Client:
    api_key = os.getenv("GEMINI_API_KEY", "")
    if not api_key or api_key == "your_api_key_here":
        raise EnvironmentError(
            "GEMINI_API_KEY .env dosyasında tanımlı değil veya hâlâ placeholder. "
            "Ücretsiz bir anahtar alın (kredi kartı gerekmez): "
            "https://aistudio.google.com/apikey"
        )
    return genai.Client(
        api_key=api_key,
        http_options=types.HttpOptions(timeout=TIMEOUT * 1000),
    )


def _handle_error(exc: Exception, context: str) -> RuntimeError:
    if isinstance(exc, errors.ClientError):
        if exc.code == 401 or exc.code == 403:
            return RuntimeError(f"Gemini API anahtarı geçersiz ({exc.code}).")
        if exc.code == 429:
            return RuntimeError("Gemini API rate limit aşıldı (429). Kısa süre bekle.")
        return RuntimeError(f"Gemini API hatası ({exc.code}): {exc.message}")
    if isinstance(exc, errors.APIError):
        return RuntimeError(f"Gemini API hatası ({exc.code}): {exc.message}")
    return RuntimeError(f"Gemini {context} başarısız: {exc}")


def generate(prompt: str, system_prompt: str | None = None) -> str:
    """
    Gemini'ye bir prompt gönderir ve yanıt metnini döndürür.

    Args:
        prompt:        Kullanıcı mesajı (kaynaklar + soru).
        system_prompt: Opsiyonel sistem talimatı (davranış kuralları).

    Returns:
        Modelin ürettiği yanıt string'i.

    Raises:
        EnvironmentError: API anahtarı eksik veya placeholder.
        RuntimeError:     Gemini API hatası veya timeout.
    """
    client = _get_client()
    config = types.GenerateContentConfig(system_instruction=system_prompt) if system_prompt else None

    try:
        response = client.models.generate_content(
            model=MODEL,
            contents=prompt,
            config=config,
        )
        return response.text

    except Exception as exc:
        raise _handle_error(exc, "isteği") from exc


def generate_stream(prompt: str, system_prompt: str | None = None):
    """
    Gemini streaming API: token token yield eden generator.
    Mevcut generate() dokunulmadan korunur; bu fonksiyon paralel bir yol.

    Yields:
        str — her gelende bir metin parçası (delta content)

    Raises:
        EnvironmentError: API anahtarı eksik.
        RuntimeError:     401 / 403 / 429 / timeout / ağ hatası.
    """
    client = _get_client()
    config = types.GenerateContentConfig(system_instruction=system_prompt) if system_prompt else None

    try:
        for chunk in client.models.generate_content_stream(
            model=MODEL,
            contents=prompt,
            config=config,
        ):
            if chunk.text:
                yield chunk.text

    except Exception as exc:
        raise _handle_error(exc, "streaming isteği") from exc
