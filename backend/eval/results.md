# Eval Sonuçları

_Son güncelleme: 2026-06-15 (prompt fix sonrası gerçek Mistral çalıştırması)_

## Özet

| Metrik | Değer |
|--------|------:|
| hit_rate@5 | 100.0% |
| top1_accuracy | 94.1% |
| grounded_rate | 76.5% |
| refusal_rate | 100.0% |
| overall_faithfulness | 80.0% |

**Retrieval** — 17 soru, k=5  
**Faithfulness** — 20 soru (17 answerable, 3 unanswerable)

> **Not:** `grounded_rate`, modelin cevabında `[N]` atıf formatını kullanıp
> kullanmadığını ölçen bir **vekil metriktir**. Gerçek içerik doğruluğunu
> garanti etmez; insan değerlendirmesi veya LLM-as-judge gerektirir.

## Retrieval Detay (k=5)

| ID | Hit@5 | Top-1 | Beklenen Topic | Soru |
|-----|:------:|:-----:|----------------|------|
| q01 | ✓ | ✓ | securite-sociale-affiliation | Comment s'inscrire à la sécurité sociale en tant q |
| q02 | ✓ | ✓ | securite-sociale-affiliation | Qu'est-ce que la Protection Universelle Maladie (P |
| q03 | ✓ | ✓ | securite-sociale-affiliation | Yabancı öğrenci olarak Fransa'da sağlık sigortasın |
| q04 | ✓ | ✓ | carte-vitale | Comment obtenir ma carte Vitale ? |
| q05 | ✓ | ✓ | carte-vitale | Carte Vitale almak için hangi koşullar gerekiyor? |
| q06 | ✓ | ✓ | carte-vitale | Qu'est-ce que l'application apCV et comment l'acti |
| q07 | ✓ | ✓ | caf-apl | Comment faire une demande d'APL auprès de la CAF ? |
| q08 | ✓ | ✓ | caf-apl | APL başvurusu için hangi belgeler gerekiyor? |
| q09 | ✓ | ✓ | caf-apl | Quelles sont les conditions pour bénéficier de l'a |
| q10 | ✓ | ✓ | cvec | Qu'est-ce que la CVEC et comment la payer ? |
| q11 | ✓ | ✓ | cvec | Quels étudiants sont exonérés de la CVEC ? |
| q12 | ✓ | ✓ | ouverture-compte-bancaire | Comment ouvrir un compte bancaire en France en tan |
| q13 | ✓ | ✓ | ouverture-compte-bancaire | Fransa'da banka hesabı açmak için hangi belgeler g |
| q14 | ✓ | ✓ | titre-sejour-salarie | Quels documents fournir pour un titre de séjour sa |
| q15 | ✓ | ✓ | titre-sejour-salarie | Titre de séjour yenileme için ne kadar ücret ödeni |
| q16 | ✓ | ✓ | mutuelle-complementaire | Qu'est-ce que la complémentaire santé solidaire (C |
| q17 | ✓ | ✗ | mutuelle-complementaire | Öğrenciler için ücretsiz sağlık sigortası tamamlay |

## Faithfulness Detay

| ID | Ans | Sonuç | Soru |
|----|:---:|-------|------|
| q01 | T | GROUNDED | Comment s'inscrire à la sécurité sociale en tant qu'étu |
| q02 | T | GROUNDED | Qu'est-ce que la Protection Universelle Maladie (PUMA)  |
| q03 | T | GROUNDED | Yabancı öğrenci olarak Fransa'da sağlık sigortasına nas |
| q04 | T | GROUNDED | Comment obtenir ma carte Vitale ? |
| q05 | T | GROUNDED | Carte Vitale almak için hangi koşullar gerekiyor? |
| q06 | T | GROUNDED | Qu'est-ce que l'application apCV et comment l'activer ? |
| q07 | T | GROUNDED | Comment faire une demande d'APL auprès de la CAF ? |
| q08 | T | GROUNDED | APL başvurusu için hangi belgeler gerekiyor? |
| q09 | T | GROUNDED | Quelles sont les conditions pour bénéficier de l'aide p |
| q10 | T | GROUNDED | Qu'est-ce que la CVEC et comment la payer ? |
| q11 | T | GROUNDED | Quels étudiants sont exonérés de la CVEC ? |
| q12 | T | ERROR | Comment ouvrir un compte bancaire en France en tant qu' |
| q13 | T | MISSED | Fransa'da banka hesabı açmak için hangi belgeler gereki |
| q14 | T | MISSED | Quels documents fournir pour un titre de séjour salarié |
| q15 | T | GROUNDED | Titre de séjour yenileme için ne kadar ücret ödenir? |
| q16 | T | GROUNDED | Qu'est-ce que la complémentaire santé solidaire (CSS) ? |
| q17 | T | MISSED | Öğrenciler için ücretsiz sağlık sigortası tamamlayıcısı |
| q18 | F | REFUSED | Comment récupérer ma caution de loyer ? |
| q19 | F | REFUSED | Comment contester un avis d'expulsion locative ? |
| q20 | F | REFUSED | Fransa'da gelir vergisi beyannamesi nasıl verilir? |
