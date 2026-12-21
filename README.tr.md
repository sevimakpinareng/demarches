# Démarches — Fransa'daki idari işlemler için kaynağa-sadık RAG asistanı

🇬🇧 [English](README.md) | 🇹🇷 Türkçe

[![CI](https://github.com/sevimakpinareng/demarches/actions/workflows/ci.yml/badge.svg)](https://github.com/sevimakpinareng/demarches/actions/workflows/ci.yml) [![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

Fransa'ya gelen kişilerin sécurité sociale, carte Vitale, CAF ve titre de séjour
gibi bürokratik süreçlerde doğru ve kaynağa dayalı bilgiye hızla ulaşmasını sağlar.
Arayüz sadece bir chat widget'ı değil, tam bir editoryal ürün sayfası — tek bir fikir
etrafında kurulu: **resmi kaynaktan cevap ver, veremiyorsan dürüstçe söyle.**

🔗 **Canlı demo:** [demarches-frontend.onrender.com](https://demarches-frontend.onrender.com)

![Démarches demo — soru sorma, kaynaklı akan cevap ve dürüst red durumu](assets/demo.gif)

---

## Tasarım

"Resmi ama sıcak" bir editoryal kimlik: kağıt tonunda bir zemin, Fransız bayrağından ilham
alan ama kurumsal hissettirmeyen lacivert bir aksan, başlıklar için Public Sans gövde metninin
yanında Fraunces serif display font, ve yalnızca tek bir anda — red durumunda — kullanılan
ölçülü bir kırmızı vurgu. Tam light/dark tema desteği (sistem tercihine duyarlı + manuel
toggle), Framer Motion ile scroll-tetiklemeli animasyonlar, ve çıplak bir metin kutusu yerine
hero/nasıl-çalışır/chat/footer yapısı.

| | |
|---|---|
| ![Hero bölümü](assets/screenshot-hero.jpg) | ![Dark mode](assets/screenshot-dark.jpg) |
| Hero — editoryal başlık, FR/EN ve tema toggle'ları | Navbar'dan açılan dark mode |

![Kapsam dışı bir soruya dürüst red](assets/screenshot-refusal.jpg)

*Bu projenin asıl meselesi tam olarak bu: resmi bir kaynak soruyu kapsamıyorsa, arayüz
inandırıcı görünen bir cevap uydurmak yerine bunu açıkça söylüyor.*

Sadece güzel değil, erişilebilir de: akan/cevap bölgeleri `aria-live="polite"` taşıyor,
"analiz ediliyor" durumu `role="status"` içeriyor, her animasyon `prefers-reduced-motion`'a
uyuyor, ve renk çiftleri WCAG AA kontrastına göre kontrol edildi.

---

## Neden bu proje?

Fransa'da idari işlemler; dağınık, çelişkili ve çoğu zaman Fransızca bilgisi
gerektiren bir labirent. Mevcut yapay zekâ araçları bu boşluğu doldurmaya
çalışırken sık sık uydurur. Bu asistanın farkı: **bilmediğinde dürüstçe
"elimde resmi kaynak yok" demesi**. Her cevap yalnızca service-public.fr ve
ameli.fr gibi resmi kurumların belgelerine dayanır; corpus'ta olmayan bir soruya
kaynak göstermez.

---

## Özellikler

- **Resmi kaynaklara dayalı cevaplar** — corpus service-public.fr, ameli.fr ve
  ilgili kurumların belgelerinden oluşuyor
- **Inline kaynak gösterimi** — model cevabında `[N]` ile atıf yaptığı
  kaynakları ayrı bir liste olarak döndürüyor; atıf yapmadığı kaynakları
  göstermiyor
- **Uydurmuyor, reddediyor** — corpus dışı sorularda model kaynaksız cevap
  vermek yerine açıkça "resmi kaynak yok" diyor (`refusal_rate: 100%`)
- **Çok dilli retrieval** — Cohere'in `embed-v5.0-pro` modeli sayesinde Fransızca
  ve Türkçe sorular aynı corpus'tan doğru chunk'ları buluyor
- **FR / EN arayüz** — başlık, buton ve notlar için dil geçişi; cevap dili
  sorunun diline göre backend'de belirleniyor
- **Otomatik değerlendirme** — retrieval ve faithfulness eval altyapısı mevcut
- **Editoryal, erişilebilir arayüz** — çıplak bir widget değil, hero + nasıl-çalışır + chat +
  footer bölümlerinden oluşan bir sayfa; light/dark tema, Fraunces/Public Sans tipografi
  sistemi, WCAG AA kontrast kontrolü, `prefers-reduced-motion`'a duyarlı animasyonlar

---

## Değerlendirme Sonuçları

Gerçek bir çalıştırmadan elde edilen sonuçlar (2026-06-15, orijinal Mistral tabanlı pipeline ile; retrieval/faithfulness mekanizması daha sonra Cohere'e geçişte değişmedi, aşağıya bakın):

| Metrik | Değer | Açıklama |
|--------|------:|----------|
| hit\_rate@5 | **100.0%** | 17 soruda doğru chunk top-5'te |
| top1\_accuracy | **94.1%** | En yakın chunk doğru kaynak |
| grounded\_rate | **76.5%** | Cevaplarda `[N]` atıfı + dolu sources |
| refusal\_rate | **100.0%** | 3 corpus-dışı sorunun tamamı reddedildi |
| overall\_faithfulness | **80.0%** | Grounded + refused toplam oranı |

> **Not:** `grounded_rate` bir **vekil metriktir** — modelin cevabında `[N]`
> atıf formatını kullanıp kullanmadığını ölçer, içerik doğruluğunu garantilemez.
> Gerçek anlamda halüsinasyon tespiti için insan değerlendirmesi veya
> LLM-as-judge gerekir. Bu skor, davranışsal tutarlılığın hızlı bir göstergesidir.

---

## Mimari

Kullanıcı sorusu Next.js arayüzünden → FastAPI (`/ask/stream`) → Qdrant vektör araması (top-k=5) → Cohere LLM üretimi adımlarından geçer; model yalnızca getirilen resmi kaynaklara atıf yaparak cevap oluşturur.

```
Kullanıcı sorusu
      │
      ▼
  Embedding          Cohere embed-v5.0-pro (1024 boyut)
      │
      ▼
Qdrant retrieval     cosine benzerliği, top-k=5 chunk
      │
      ▼
Kaynağa-sadık prompt sistem + kullanıcı mesajı; kaynak yoksa red talimatı
      │
      ▼
  Cohere API         command-a-plus-05-2026
      │
      ▼
/ask yanıtı          { answer, sources, retrieved }
      │
      ▼
Next.js frontend     cevap balonu + kaynak kartları (veya red notu)
```

> **Not:** Bu proje başlangıçta embedding ve üretim için Mistral kullanıyordu,
> ardından kısa süreliğine Google Gemini denendi (yeni oluşturulan API
> anahtarlarını etkileyen platform kaynaklı bir hata nedeniyle vazgeçildi), şu an
> ise ikisi için de Cohere'in ücretsiz katmanındaki API'sini kullanıyor (kredi
> kartı gerekmiyor). Tüm hikaye için [DEPLOYMENT.md](DEPLOYMENT.md) dosyasına
> bakın.

**Sadakat mekanizması:** Prompt, modeli yalnızca getirilen chunk'lara
dayanmaya ve `[N]` formatıyla inline atıf yapmaya zorlar. Atıf yapılmayan
kaynaklar response'a eklenmez. Corpus dışı sorularda model atıf yapmaz →
`sources: []` → frontend amber uyarı gösterir.

---

## Teknoloji Yığını

| Katman | Teknoloji |
|--------|-----------|
| Backend | Python · FastAPI · Uvicorn |
| Vektör DB | Qdrant (Render üzerinde kendi barındırdığımız, Docker) |
| LLM | Cohere API (`command-a-plus-05-2026`) |
| Embedding | Cohere API (`embed-v5.0-pro`, 1024 boyut) |
| Frontend | Next.js 16 · TypeScript · Tailwind CSS v4 · Framer Motion (statik export) |
| Altyapı | Docker (backend + Qdrant), Render Static Site (frontend) |
| Test | pytest |

---

## Proje Yapısı

```
Démarches/
├── backend/
│   ├── api/          FastAPI endpoint'leri (/ask, /health)
│   ├── ingestion/    Belge çekme (fetch), bölümleme (chunk), corpus JSON
│   ├── rag/          embed · retrieve · generate · prompt · pipeline
│   ├── eval/         Retrieval ve faithfulness değerlendirme scriptleri
│   └── tests/        pytest test dosyaları
├── frontend/         Next.js 16 sohbet arayüzü
└── docker-compose.yml
```

---

## Kurulum

Uygulamanın çalışması için **Qdrant + backend + frontend** üçünün aynı anda
ayakta olması gerekir.

### 1. Ortam Değişkenleri

```bash
cp .env.example .env
# COHERE_API_KEY değerini ekle (ücretsiz, kart gerekmez: https://dashboard.cohere.com/api-keys)
```

### 2. Python Ortamı

```bash
cd backend
python3.11 -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 3. Docker Servisleri (Qdrant + PostgreSQL)

```bash
docker compose up -d
```

### 4. Vektör İndeksi

İlk kurulumda embedding'ler Qdrant'a yüklenmesi gerekir:

```bash
# backend/ dizininde, venv aktifken:
python -m rag.index
# → "Tamamlandı. Qdrant'taki toplam nokta sayısı: 152"
```

### 5. Backend

```bash
# backend/ dizininde:
uvicorn api.main:app --port 8001
```

Doğrulama: `curl http://localhost:8001/health` → `{"status":"ok"}`

### 6. Frontend

```bash
cd frontend
cp .env.example .env.local   # NEXT_PUBLIC_API_URL=http://localhost:8001
npm install
npm run dev
# → http://localhost:3000
```

---

## Lisans

MIT © 2026 Sevim Akpınar
