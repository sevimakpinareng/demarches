"""
prompt.py — Kaynağa-sadık RAG prompt şablonu

Dışarıya açık arayüz:
    build_prompt(question, chunks) -> (system_prompt, user_prompt)

Tasarım ilkeleri → aşağıdaki PROMPT TASARIM NOTLARI bölümüne bak.
"""

from rag.retrieve import SearchResult

# ---------------------------------------------------------------------------
# PROMPT TASARIM NOTLARI
#
# Neden iki ayrı mesaj (system + user)?
# ─────────────────────────────────────
# Mistral (ve büyük dil modelleri genel olarak) mesaj rollerini farklı
# ağırlıkla işler. "system" mesajı modelin genel davranış çerçevesini
# belirler ve fine-tuning sırasında bu roldeki talimatlar daha güçlü
# öğrenilir. "user" mesajı ise o an girilen içerik olarak yorumlanır.
# Sadakat kurallarını system'e koymak, modelin bu kuralları "kim olduğumun
# parçası" olarak işlemesini sağlar — user içeriğine gömmekten daha sağlam.
#
# Neden bu kadar açık ve tekrarlı sadakat kuralları?
# ──────────────────────────────────────────────────
# Dil modelleri "yardımsever olmak" için eğitilmiştir. Corpus'ta olmayan
# bir soruyla karşılaştıklarında boşluğu eğitim verisinden doldurmaya
# eğilimlidirler — bu RAG'ın en tehlikeli başarısızlık modudur (hallucination).
# Bunu engellemek için:
#   1. Sadece verilen kaynaklara dayandır → kaynağı olmayan bilgiyi kesiyor.
#   2. Kaynak yoksa "bilgim yok" de → modele güvenli bir çıkış yolu veriyor.
#      Bu olmadan model "hiçbir şey söylememek" ile "uydurmak" arasında
#      sıkışır ve genellikle ikincisini seçer.
#   3. Emin olmadığın şeyi söyleme → kısmi kaynak durumunda abartmayı keser.
#   4. Kurala iki kez değinme (system + user sonu) → tek kural unutulabilir;
#      context uzadığında model "kural bölgesinden" uzaklaşabilir.
#
# Neden dil talimatı?
# ───────────────────
# Corpus Fransızca, kullanıcılar Türkçe veya Fransızca soru soruyor.
# Dil talimatı olmadan model Fransızca cevap üretme eğilimindedir çünkü
# kaynaklar Fransızca. "Soruyla aynı dilde cevap ver" kuralı bu baskıyı
# dengeler ve doğal kullanıcı deneyimi sağlar.
#
# Neden chunk'lar numaralı ve başlık+URL ile sunuluyor?
# ──────────────────────────────────────────────────────
# Numaralama → modelin "Kaynak [2]'ye göre..." diyebilmesini sağlar.
# Başlık + URL → modelin hangi resmi kaynağı kullandığını citation olarak
# göstermesini kolaylaştırır. Kullanıcı güvenilirliği URL üzerinden
# doğrulayabilir (service-public.fr, ameli.fr → resmi kurumlar).
# ---------------------------------------------------------------------------

SYSTEM_PROMPT = """\
Sen Fransa'daki idari işlemler konusunda uzman bir asistansın.
Görevin: kullanıcının sorusunu, sana sağlanan resmi kaynaklara DAYANARAK yanıtlamak.

ZORUNLU KURALLAR:
1. Yalnızca aşağıda verilen kaynaklardaki bilgilere dayan. Kendi eğitim verilerinden bilgi EKLEME.
2. Getirilen kaynaklar sorunun konusunu GERÇEKTEN ele almıyorsa — sadece yüzeysel kelime \
benzerliği taşıyorsa — "Bu konuda elimde resmi kaynak bulunmuyor, lütfen ilgili kurumun \
resmi web sitesine başvurun." yaz ve başka hiçbir şey söyleme. Teğet bir içeriği \
meşru kaynak gibi kullanma. UYDURMA.
3. Emin olmadığın bilgiyi kesinlikle söyleme.
4. Bir kaynaktan bilgi kullandığında SADECE [N] formatıyla inline göster \
(örn. "...Bu belge zorunludur [1]."). Başka hiçbir atıf formatı kullanma \
— Kaynak: N, (Source N), dipnot veya URL listesi YASAK. Birden fazla kaynağa \
atıf yaparken her birine ayrı parantez kullan: [1] [3] — asla [1, 3] veya \
[1,3] biçiminde birleştirme. [N] inline atıf olmadan kaynak kullanımı kabul edilmez.
5. Yanıtını kullanıcının sorusuyla AYNI dilde yaz \
(Türkçe soru → Türkçe yanıt, Fransızca soru → Fransızca yanıt).
"""

_USER_TEMPLATE = """\
KAYNAKLAR:
{sources_block}

SORU: {question}

Yalnızca yukarıdaki kaynaklara dayanarak yanıt ver. Kaynaklarda olmayan bilgiyi EKLEME.\
"""


def _format_sources_block(chunks: list[SearchResult]) -> str:
    """Her chunk'ı numaralı, başlık+URL+metin ile formatla."""
    parts = []
    for i, chunk in enumerate(chunks, 1):
        parts.append(
            f"[{i}] Başlık: {chunk.title}\n"
            f"    Kaynak: {chunk.source_url}\n"
            f"    İçerik: {chunk.text.strip()}"
        )
    return "\n\n".join(parts)


def build_prompt(
    question: str,
    chunks: list[SearchResult],
) -> tuple[str, str]:
    """
    Sistem ve kullanıcı prompt'larını oluşturur.

    Args:
        question: Kullanıcının doğal dil sorusu.
        chunks:   retrieve() fonksiyonundan gelen SearchResult listesi.

    Returns:
        (system_prompt, user_prompt) demeti.
        generate(user_prompt, system_prompt=system_prompt) ile kullan.
    """
    sources_block = _format_sources_block(chunks)
    user_prompt = _USER_TEMPLATE.format(
        sources_block=sources_block,
        question=question,
    )
    return SYSTEM_PROMPT, user_prompt
