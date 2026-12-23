# AI benchmark (Phase 4)

Everything here uses **synthetic** English and French messages and a synthetic knowledge base. No patient data and no external AI service was used. Tool: `backend/tools/ai_benchmark` (`python -m tools.ai_benchmark.run`). Raw results: `backend/data/benchmarks/*.json`.

## 1. How to read the numbers

Two datasets exist on purpose.

- **Development set** (796 items: intent 392, sentiment 124, safety 156, FAQ 124). The keyword rules were tuned on it, so its scores are **optimistic and must not be quoted as expected accuracy**. The independent review also found that its 48 emergency items are 16 sentences repeated with noise, so "100% emergency recall" measures memorisation.
- **Held-out set** (intent 62, sentiment 18, safety 28 items), written separately and never used for tuning. This is the only fair estimate, and it is small: 8 emergency items cannot prove that a clinical bar is met.

| Measure | Before tuning | After tuning (development set) | Held-out set (fair) |
|---|---|---|---|
| Intent, rules | 70.4% | 87.5% | **25.8%** |
| Sentiment, rules | 70.2% | 92.7% | **44.4%** |
| Safety screen accuracy | not measured | not quoted | **71.4%** (after Phase 4 fixes; 46.4% before) |
| Emergency recall | 43.8% | 100% (memorised) | 100% on 8 items (50% before the review fixes). **Not evidence of safety** |
| FAQ retrieval top-1 / top-3 | 83.7% / 91.3% | same | n/a |
| FAQ answered at the current threshold | 37.5% (61.5% not answered, 0% of unanswerable questions wrongly answered) | | |

Conclusions: the keyword rules are a **safety net, not an intelligence layer**. They must never be the only protection: a patient describing an emergency in words the list lacks will not be flagged. Staff must watch the inbox, the patient-facing text must tell patients to call the emergency number for urgent eye problems, and the lists need clinical approval and a much larger clinician-written test set (at least 100 emergency and 100 ordinary messages) before any claim is made.

## 2. Language-model results (local, CPU only, this 8-core 16 GB laptop)

Method: grounded answers (the model sees the retrieved sources and must reply `NO_ANSWER` when they do not contain the answer), intent and sentiment classification, cold start, memory, concurrency. A reply that refuses in its own words counts as a refusal; the strict `NO_ANSWER` format is reported separately.

| | gemma4:12b (Q4, 7.5 GB) | qwen2.5:1.5b (1.2 GB) |
|---|---|---|
| Cold start | about 131 s (earlier measurement) | 3.3 s |
| Warm call | 13 to 38 s | mean 2.2 s, max 7.7 s |
| Answerable, correct and grounded | **not measured in Phase 4**: three runs were started and none finished (HTTP 500 under memory pressure, then the local model service stopped). Earlier manual timing only | 83.3% (12 items) |
| Unanswerable, correctly refused | | 90.0% (10 items); followed the exact format 80% |
| Intent (24 items) | | 79.2% |
| Sentiment (24 items) | | 66.7% |
| Concurrency, 4 simultaneous calls | | 7.5 s wall time |

The samples are tiny (10 to 24 items per measure): they show orders of magnitude and failure types, not accuracy. Failures seen with the small model: a French opening-hours answer taken from the wrong source, and an out-of-scope question ("rent a room") answered with the opening hours, which in a real reply would be a wrong statement.

## 3. Recommended architecture

1. **Do not use one big model for everything.** Route by task (already supported by the per-task AI routing): classification and sentiment on a small fast model or rules, grounded answers on a medium model with retrieval, summaries and drafts for staff on a larger model.
2. **Answer common questions without a model.** A direct FAQ match with high similarity returns the approved wording immediately (about 1 ms). Cache by normalised question and language.
3. **Always ground and always allow "I don't know".** Hand the conversation to staff when retrieval is weak. The check on the model's reply (`validate_response`) is narrow and was widened in Phase 4 but is not a clinical filter.
4. **Fail safe.** Time-outs, a circuit breaker and a fallback message (already implemented) matter more than model size: on this CPU a 12B model takes 13 to 38 s per answer, which is too slow for chat.
5. **Hospital authorisation first** before any text leaves the premises. Names are masked before external calls; the redaction masks patterns (phones, e-mails, identifiers), it is **not** de-identification.

## 4. Hardware options (estimates, not measured here except the laptop)

| Setup | Fits | Expected experience |
|---|---|---|
| CPU only, 16 GB (this laptop) | 1 to 3B models (about 2 s per answer) | acceptable for classification and short grounded answers; 12B unusable for live chat |
| One 16 to 24 GB GPU server | 7 to 14B models | answers in a few seconds; recommended for a pilot with real traffic |
| Authorised cloud AI | any | best quality; needs the hospital's data-transfer approval, masking and a contract |

## 5. Known weaknesses and next steps

- Held-out intent accuracy of the rules is only 25.8%: use a model or an embedding classifier for intent, keep rules for the deterministic cases (emergency screen, opt-out words).
- French handling is weak (stemming, synonyms, accents typed without accents). FAQ retrieval answers only 37.5% of questions at the current threshold; lowering it needs the larger test set first.
- Sentiment rules were corrected for prefix matches ("message", "later", "lentilles"), politeness no longer counts as praise, and positive phrases are read; they are still a rough aid, not a measurement.
- Next: a clinician-written held-out safety set, a measured comparison of two or three candidate models on the hospital's own approved FAQ, and a speech-to-text benchmark when the provider is chosen.
