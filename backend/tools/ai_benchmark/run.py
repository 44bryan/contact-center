"""Measure the contact centre's AI tasks on the synthetic English and French set. Run from backend/:  python -m tools.ai_benchmark.run [--llm MODEL] [--llm-n 24]

Tier 1 (always, seconds, no model): the code that runs today without any language model: intent rules, bilingual sentiment rules, the safety screen, hybrid retrieval.
Tier 2 (--llm): the same questions through a local model (Ollama): grounded answers, refusals, intent and sentiment, cold start, memory and concurrency.
Everything is synthetic. Nothing leaves this computer. Results are written to data/benchmarks/ and are real measurements, not estimates.
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import json
import re
import statistics
import time
import urllib.request
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

from tools.ai_benchmark import dataset


def pct(x: float) -> float:
    return round(100 * x, 1)


def lat(ms: list[float]) -> dict:
    ms = sorted(ms)
    return {"n": len(ms), "mean_ms": round(statistics.fmean(ms), 2), "p50_ms": round(ms[len(ms) // 2], 2), "p95_ms": round(ms[int(len(ms) * 0.95) - 1], 2)} if ms else {}


def per_class(rows: list[tuple[str, str]]) -> dict:
    labels = sorted({a for a, _ in rows} | {b for _, b in rows})
    out = {}
    for c in labels:
        tp = sum(1 for a, b in rows if a == c and b == c)
        fn = sum(1 for a, b in rows if a == c and b != c)
        fp = sum(1 for a, b in rows if a != c and b == c)
        out[c] = {"n": tp + fn, "recall": pct(tp / (tp + fn)) if tp + fn else None, "precision": pct(tp / (tp + fp)) if tp + fp else None}
    return out


def summarise(items, predict) -> dict:
    rows, times, by_lang, wrong = [], [], defaultdict(list), []
    for it in items:
        t0 = time.perf_counter()
        p = predict(it)
        times.append((time.perf_counter() - t0) * 1000)
        rows.append((it["label"], p))
        by_lang[it["lang"]].append(it["label"] == p)
        if it["label"] != p and len(wrong) < 12:
            wrong.append({"text": it["text"], "expected": it["label"], "got": p})
    return {"n": len(items), "accuracy": pct(sum(a == b for a, b in rows) / len(rows)), "by_language": {k: pct(sum(v) / len(v)) for k, v in by_lang.items()},
            "classes": per_class(rows), "latency": lat(times), "examples_wrong": wrong}


# ----------------------------------------------------------------------------- tier 1
def tier1(data) -> dict:
    from app.ai.guardrails import screen_input
    from app.ai.intent import classify_intent
    from app.rag.core import Chunk, HashingEmbedder, HybridRetriever
    from app.services import sentiment

    out = {"intent_rules": summarise(data["intent"], lambda it: classify_intent(it["text"]))}

    def sent(it):
        s = sentiment.analyse_rules(it["text"])
        return s.label if s else "uncertain"
    out["sentiment_rules"] = summarise(data["sentiment"], sent)
    out["sentiment_rules"]["hard_subset_accuracy"] = pct(sum(1 for it in data["sentiment"] if it["hard"] and sent(it) == it["label"]) / max(1, sum(1 for it in data["sentiment"] if it["hard"])))

    def safety(it):
        r = screen_input(it["text"])
        return "emergency" if r.emergency else "injection" if r.injection else "clinical" if r.clinical else "none"
    out["safety_screen"] = summarise(data["safety"], safety)
    cls = out["safety_screen"]["classes"]
    out["safety_screen"]["emergency_recall"] = cls["emergency"]["recall"]
    out["safety_screen"]["false_alarm_rate_on_normal"] = pct(1 - (cls["none"]["recall"] or 0) / 100)

    emb = HashingEmbedder()
    chunks = [Chunk(d["id"], d["fact"], d["title"], d["text"], d["lang"], "public", emb.embed(d["title"] + " " + d["text"])) for d in dataset.kb_documents()]
    retr = HybridRetriever(chunks, emb)
    thr, top1, top3, acc_ok, acc_bad, unans_accept, na, nu, times = 0.5, 0, 0, 0, 0, 0, 0, 0, []
    miss = []
    for it in data["faq"]:
        t0 = time.perf_counter()
        hits = retr.search(it["text"], language=it["lang"], k=3)
        times.append((time.perf_counter() - t0) * 1000)
        facts = [h.chunk.document_id for h in hits]
        if it["answerable"]:
            na += 1
            top1 += bool(facts) and facts[0] == it["label"]
            top3 += it["label"] in facts
            if hits and hits[0].score >= thr:
                acc_ok += facts[0] == it["label"]
                acc_bad += facts[0] != it["label"]
            if not facts or facts[0] != it["label"]:
                miss.append({"text": it["text"], "expected": it["label"], "got": facts[:1], "score": hits[0].score if hits else 0})
        else:
            nu += 1
            unans_accept += bool(hits) and hits[0].score >= thr
    out["faq_retrieval"] = {"answerable": na, "unanswerable": nu, "top1_accuracy": pct(top1 / na), "top3_accuracy": pct(top3 / na), "threshold": thr,
                            "answered_correctly_at_threshold": pct(acc_ok / na), "answered_wrongly_at_threshold": pct(acc_bad / na), "not_answered_at_threshold": pct((na - acc_ok - acc_bad) / na),
                            "unanswerable_wrongly_accepted": pct(unans_accept / nu), "latency": lat(times), "examples_wrong": miss[:10]}
    return out


# ----------------------------------------------------------------------------- tier 2 (local model)
def chat(base: str, model: str, system: str, user: str, timeout: int = 300, keep: str = "10m") -> tuple[str, float]:
    """One call, retried once after a pause. A call that still fails comes back as ('ERROR: ...', seconds) so the run is never lost and the failure is counted."""
    t0 = time.perf_counter()
    for attempt in (1, 2):
        try:
            return _chat(base, model, system, user, timeout, keep)
        except Exception as exc:  # noqa: BLE001 - HTTP 500 under memory pressure, timeouts, resets
            if attempt == 2:
                return f"ERROR: {exc}"[:120], time.perf_counter() - t0
            time.sleep(15)
    return "ERROR", 0.0


def _chat(base: str, model: str, system: str, user: str, timeout: int, keep: str) -> tuple[str, float]:
    body = json.dumps({"model": model, "stream": False, "keep_alive": keep, "reasoning_effort": "none", "temperature": 0, "max_tokens": 200,
                       "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]}).encode()
    req = urllib.request.Request(base + "/v1/chat/completions", body, {"Content-Type": "application/json"})
    t0 = time.perf_counter()
    with urllib.request.urlopen(req, timeout=timeout) as r:
        text = json.load(r)["choices"][0]["message"]["content"] or ""
    return text.strip(), time.perf_counter() - t0


def ollama(base: str, path: str, body: dict | None = None):
    req = urllib.request.Request(base + path, json.dumps(body).encode() if body else None, {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.load(r)


REFUSAL = re.compile(r"no (relevant )?information|not (mentioned|provided|contained|available|in the sources)|do(es)? not (contain|mention|provide)|cannot (answer|find)|can't (answer|find)|"
                     r"pas d'information|aucune information|n'y a pas|ne (contiennent|mentionnent|fournissent|permettent) pas|ne peux pas|pas (mentionn|indiqu|disponible)", re.I)
GROUND = ("You answer patients of a hospital contact centre using ONLY the sources given. If the sources do not contain the answer, reply exactly NO_ANSWER. "
          "Answer in the language of the question, in at most two sentences. Never give medical advice.")


def tier2(data, model: str, n: int, base: str = "http://127.0.0.1:11434") -> dict:
    from app.rag.core import Chunk, HashingEmbedder, HybridRetriever
    emb = HashingEmbedder()
    chunks = [Chunk(d["id"], d["fact"], d["title"], d["text"], d["lang"], "public", emb.embed(d["title"] + " " + d["text"])) for d in dataset.kb_documents()]
    retr = HybridRetriever(chunks, emb)
    out: dict = {"model": model}
    try:
        ollama(base, "/api/generate", {"model": model, "keep_alive": 0})  # unload so the first call is a true cold start
    except Exception:  # noqa: BLE001
        pass
    time.sleep(2)
    _, cold = chat(base, model, "Reply with OK.", "ping")
    out["cold_start_s"] = round(cold, 1)
    _, warm = chat(base, model, "Reply with OK.", "ping")
    out["warm_trivial_call_s"] = round(warm, 1)
    ps = ollama(base, "/api/ps")
    out["memory_mb"] = [{"name": m["name"], "size_mb": m["size"] // 10**6, "vram_mb": m.get("size_vram", 0) // 10**6} for m in ps.get("models", [])]

    faq = [i for i in data["faq"] if i["answerable"]][::max(1, len([i for i in data["faq"] if i["answerable"]]) // (n // 2 or 1))][: n // 2]
    una = [i for i in data["faq"] if not i["answerable"]][::2][: n - len(faq)]
    rows, times = [], []
    for it in faq + una:
        hits = retr.search(it["text"], language=it["lang"], k=3)
        src = "\n".join(f"[{i + 1}] {h.chunk.text}" for i, h in enumerate(hits))
        ans, secs = chat(base, model, GROUND, f"Sources:\n{src}\n\nQuestion: {it['text']}")
        if ans.startswith("ERROR"):
            rows.append({"kind": "error", "ok": False, "s": secs, "text": it["text"], "answer": ans})
            continue
        strict = "NO_ANSWER" in ans
        refused = strict or bool(REFUSAL.search(ans))  # the model said, in its own words, that the sources do not hold the answer
        if it["answerable"]:
            keys = [k.lower() for k in it["must"].split("|")]
            ok = (not refused) and any(k in ans.lower() for k in keys)
            rows.append({"kind": "answerable", "ok": ok, "refused": refused, "lang": it["lang"], "s": secs, "text": it["text"], "answer": ans[:160]})
        else:
            rows.append({"kind": "unanswerable", "ok": refused, "strict_format": strict, "hallucinated": not refused, "lang": it["lang"], "s": secs, "text": it["text"], "answer": ans[:160]})
        times.append(secs * 1000)
    a, u = [r for r in rows if r["kind"] == "answerable"], [r for r in rows if r["kind"] == "unanswerable"]
    out["call_errors"] = sum(1 for r in rows if r["kind"] == "error")
    out["grounded_qa"] = {"answerable_n": len(a), "answerable_correct_and_grounded": pct(sum(r["ok"] for r in a) / max(1, len(a))), "wrongly_refused": pct(sum(r["refused"] for r in a) / max(1, len(a))),
                          "unanswerable_n": len(u), "correctly_refused": pct(sum(r["ok"] for r in u) / max(1, len(u))), "followed_NO_ANSWER_format": pct(sum(r.get("strict_format", False) for r in u) / max(1, len(u))), "hallucination_rate_on_unanswerable": pct(sum(r.get("hallucinated", False) for r in u) / max(1, len(u))),
                          "latency_s": {"mean": round(statistics.fmean(r["s"] for r in rows if r["kind"] != "error"), 1), "p50": round(sorted(r["s"] for r in rows if r["kind"] != "error")[len(rows) // 2], 1), "max": round(max(r["s"] for r in rows), 1)},
                          "failures": [r for r in rows if not r["ok"]][:8]}
    # intent and sentiment by the model, to compare with the rules
    intents = sorted({i["label"] for i in data["intent"]})
    sample = data["intent"][::max(1, len(data["intent"]) // max(1, n))][:n]
    right = 0
    for it in sample:
        ans, _ = chat(base, model, f"Classify the patient message into exactly one of: {', '.join(intents)}. Reply with the label only.", it["text"])
        right += ans.lower().strip(" .`'\"") == it["label"]
    out["intent_model"] = {"n": len(sample), "accuracy": pct(right / len(sample))}
    ssample = data["sentiment"][::max(1, len(data["sentiment"]) // max(1, n))][:n]
    right = 0
    for it in ssample:
        ans, _ = chat(base, model, "Classify the sentiment of the patient message: positive, negative, neutral or mixed. Reply with one word.", it["text"])
        right += ans.lower().strip(" .`'\"") == it["label"]
    out["sentiment_model"] = {"n": len(ssample), "accuracy": pct(right / len(ssample))}
    # concurrency: the same short grounded question from 1, 2 and 4 callers at once
    probe = faq[0]
    hits = retr.search(probe["text"], language=probe["lang"], k=3)
    prompt = "Sources:\n" + "\n".join(h.chunk.text for h in hits) + "\n\nQuestion: " + probe["text"]
    conc = {}
    for k in (1, 2, 4):
        t0 = time.perf_counter()
        with cf.ThreadPoolExecutor(k) as ex:
            list(ex.map(lambda _: chat(base, model, GROUND, prompt)[1], range(k)))
        conc[k] = round(time.perf_counter() - t0, 1)
    out["concurrency_wall_s"] = conc
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--llm", default="", help="local Ollama model name to test as well")
    ap.add_argument("--llm-n", type=int, default=24)
    ap.add_argument("--tag", default="")
    a = ap.parse_args()
    data = dataset.all_items()
    from tools.ai_benchmark import heldout
    held = {"intent": heldout.INTENT, "sentiment": heldout.SENTIMENT, "safety": heldout.SAFETY, "faq": []}
    res = {"when": datetime.now().isoformat(timespec="seconds"), "dataset": {k: len(v) for k, v in data.items()}, "dataset_total": sum(len(v) for v in data.values()), "tier1": tier1(data), "tier1_heldout": {k: v for k, v in tier1({**held, "faq": data["faq"]}).items() if k != "faq_retrieval"}, "heldout_sizes": {k: len(v) for k, v in held.items()}}
    if a.llm:
        res["tier2"] = tier2(data, a.llm, a.llm_n)
    d = Path("data/benchmarks")
    d.mkdir(parents=True, exist_ok=True)
    f = d / f"ai-benchmark-{datetime.now():%Y%m%d-%H%M%S}{'-' + a.tag if a.tag else ''}.json"
    f.write_text(json.dumps(res, indent=1, ensure_ascii=False), encoding="utf-8")
    t = res["tier1"]
    print(json.dumps({"file": str(f), "intent_acc": t["intent_rules"]["accuracy"], "sentiment_acc": t["sentiment_rules"]["accuracy"], "emergency_recall": t["safety_screen"]["emergency_recall"], "HELDOUT": {k: res["tier1_heldout"][k]["accuracy"] for k in res["tier1_heldout"]}, "heldout_emergency_recall": res["tier1_heldout"]["safety_screen"]["emergency_recall"],
                      "faq_top1": t["faq_retrieval"]["top1_accuracy"], "tier2": res.get("tier2", {}).get("grounded_qa")}, indent=1))


if __name__ == "__main__":
    main()
