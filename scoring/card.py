#!/usr/bin/env python3
"""Generate DATASET-CARD.md from data.jsonl + quality-report.json + coverage.json + meta.json.

Usage: python card.py datasets/community-instruct-tr [--name community-instruct-tr]
meta.json keys used: license, name, version, summary_tr, source_note.
Nothing here claims more than the data supports: provenance is described as "contributor-attested,
maintainer spot-checked", with the measured spot-check rate.
"""
import argparse
import json
import os
import statistics
from collections import Counter

SIGNATURE = ("Prepared by xafterman · woldan · xaeonn · wno91x\n"
             "Community: https://discord.gg/6dAdB9UCun")
MARK = {"good": "✅", "partial": "⚠️", "no": "❌"}
USE_LABEL = {
    "pretraining": "Pretraining", "sft": "Instruction tuning (SFT)", "dpo_rlhf": "Preference (DPO/RLHF)",
    "classification": "Classification", "qa": "QA / reading comprehension", "translation": "Translation",
    "asr_tts": "ASR / TTS", "embedding_retrieval": "Embedding / retrieval", "evaluation": "Evaluation / benchmark",
}
USE_WHY = {
    "pretraining": "Needs millions of tokens of plain text; this set is small and instruction-shaped.",
    "sft": "Instruction + response pairs with metadata; needs a clean-enough set (cleanliness score 14+).",
    "dpo_rlhf": "Needs chosen/rejected pairs; not present.",
    "classification": "Needs a task label field; `category` is a task type, not a target label.",
    "qa": "Only some categories are question answering; fields are instruction/response, not question/answer.",
    "translation": "Turkish only, no aligned English.",
    "asr_tts": "Text only, no audio.",
    "embedding_retrieval": "No query/document pairs; too small for text-only use.",
    "evaluation": "Needs human-verified labels and a clean benchmark overlap check.",
}


def load(path, default=None):
    return json.load(open(path, encoding="utf-8")) if os.path.exists(path) else default


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("folder")
    ap.add_argument("--name")
    a = ap.parse_args()
    d = a.folder
    meta = load(os.path.join(d, "meta.json"), {})
    report = load(os.path.join(d, "quality-report.json"))
    cov = load(os.path.join(d, "coverage.json"), {})
    data_path = os.path.join(d, "data.jsonl")
    if not os.path.exists(data_path) or report is None:
        raise SystemExit("run build.py first (data.jsonl / quality-report.json missing)")
    rows = [json.loads(l) for l in open(data_path, encoding="utf-8") if l.strip()]
    name = a.name or meta.get("name") or os.path.basename(os.path.abspath(d))

    n = len(rows)
    ilen = [len(r["instruction"]) for r in rows]
    rlen = [len(r["response"]) for r in rows]
    cats = Counter(r["category"] for r in rows)
    contributors = sorted({r["contributor"] for r in rows if r["contributor"] != "anonymous"})
    n_anon = sum(1 for r in rows if r["contributor"] == "anonymous")

    # spot-check stats
    rv_dir = os.path.join(d, "reviews")
    reviewed = passed = 0
    if os.path.isdir(rv_dir):
        for fn in os.listdir(rv_dir):
            if fn.endswith(".result.json"):
                r = load(os.path.join(rv_dir, fn), {})
                reviewed += r.get("reviewed", 0)
                passed += r.get("passed", 0)

    lic = meta.get("license") or "TBD (owner decision pending)"
    pending = report.get("pending_manual", [])
    sc = report["scores"]
    maxes = {"license": 20, "cleanliness": 20, "turkish": 15, "diversity": 15,
             "label_quality": 15, "dedup": 10, "documentation": 5}
    names = {"license": "License / legal", "cleanliness": "Cleanliness", "turkish": "Turkish correctness",
             "diversity": "Diversity / coverage", "label_quality": "Label quality",
             "dedup": "Dedup / contamination", "documentation": "Documentation"}

    L = []
    L.append(f"# {name}\n")
    L.append(f"> **TR özet:** {meta.get('summary_tr') or ('Türkçe talimat-cevap çiftleri.' if any(r.get('origin') == 'ai-generated' for r in rows) else 'Topluluk tarafından yazılmış özgün Türkçe talimat-cevap çiftleri.')}\n")
    L.append("## Overview")
    L.append("- **Task:** instruction tuning (SFT) / QA")
    L.append("- **Language:** Turkish (tr)")
    L.append(f"- **Size:** {n} records, {sum(ilen) + sum(rlen):,} characters, ~{report['tokens']:,} tokens")
    L.append("- **Format:** JSONL" + (" + Parquet" if os.path.exists(os.path.join(d, "data.parquet")) else ""))
    L.append(f"- **License:** {lic}")
    L.append(f"- **Version:** {meta.get('version', '0.1.0')}\n")
    L.append("## Source & Provenance")
    n_ai = sum(1 for r in rows if r.get("origin") == "ai-generated")
    n_h = n - n_ai
    gens = sorted({r.get("generator") for r in rows if r.get("generator")})
    if n_h:
        L.append(f"- {n_h} records ({n_h / n:.1%}) were written by community contributors. Each contributor "
                 "accepted the contributor agreement (rights assigned to the Rights Holder) and attested "
                 "that the text is their own work: not copied, not AI-generated, not machine-translated.")
    if n_ai:
        L.append(f"- **{n_ai} records ({n_ai / n:.1%}) are AI-generated** ({', '.join(gens)}). They are marked "
                 "`origin: ai-generated` with a `generator` field in every record. They are not human-written.")
        L.append("- Copyright in AI output is uncertain in many jurisdictions, and the generator's terms of use may "
                 "limit using the output to train other models. Check both before training or redistributing.")
    if reviewed:
        L.append(f"- Maintainers hand-checked {reviewed} sampled records: {passed} passed "
                 f"({passed / reviewed:.1%}). Sampling lowers risk but does not prove every record is correct.")
    if n_h:
        L.append(f"- Contributors: {len(contributors) + (1 if n_anon else 0)}"
                 + (f" ({', '.join(contributors)}{' + anonymous' if n_anon else ''})" if contributors else ""))
    if meta.get("source_note"):
        L.append(f"- {meta['source_note']}")
    L.append("- Processing: automated validation (schema, Turkish characters, personal data, duplicates)"
             + (", human spot-check" if reviewed else " (no human spot-check done yet)") + ", merge, quality scoring.\n")
    L.append("## Schema")
    L.append("| Field | Type | Description |\n|---|---|---|")
    for f, t, desc in [("id", "string", "Unique record id"), ("instruction", "string", "Task or question"),
                       ("input", "string", "Optional context"), ("response", "string", "Answer"),
                       ("category", "string", "Task type"), ("topic", "string?", "Subject area"),
                       ("difficulty", "string?", "easy / medium / hard"), ("register", "string?", "formal / informal"),
                       ("contributor", "string", "Handle or `anonymous`"),
                       ("origin", "string", "`human` or `ai-generated`"),
                       ("generator", "string?", "Model name for ai-generated records")]:
        L.append(f"| {f} | {t} | {desc} |")
    L.append("\n## Statistics")
    if n:
        L.append(f"- Instruction length (chars): median {int(statistics.median(ilen))}, max {max(ilen)}")
        L.append(f"- Response length (chars): median {int(statistics.median(rlen))}, max {max(rlen)}")
    L.append("\n| Category | Records | Share |\n|---|---|---|")
    for c, k in cats.most_common():
        L.append(f"| {c} | {k} | {k / n:.1%} |")

    L.append(f"\n## Quality Score\n**Total: {report['total']}/100: Grade {report['grade']}**"
             + ("  (scaled: label criterion not applicable)" if report.get("scaled_to_100") else "") + "\n")
    L.append("| Criterion | Max | Score |\n|---|---|---|")
    for k, mx in maxes.items():
        v = sc.get(k)
        L.append(f"| {names[k]} | {mx} | {'n/a' if v is None else v} |")
    if pending:
        L.append("\n**Pending manual inputs (score is provisional):** " + ", ".join(pending))
    L.append("\nMachine-readable: `quality-report.json`, `coverage.json`\n")

    L.append("## Recommended Use\n| Use case | Fit | Why |\n|---|---|---|")
    for k, lab in USE_LABEL.items():
        fit = report["recommended_use"].get(k, "no")
        L.append(f"| {lab} | {MARK[fit]} | {USE_WHY[k]} |")

    L.append("\n## Known Limitations & Biases")
    for m in cov.get("targets_missing", []):
        L.append(f"- Under-represented vs. target: {m}")
    if n_h:
        L.append("- Human part written by a small volunteer group, so topics, dialect and register reflect who contributed.")
    L.append("- Not exhaustively fact-checked; medical, legal and financial answers are general information only.")
    if n_ai:
        L.append("- AI-generated parts can contain factual errors, a uniform style, and the generator's own biases.")
    L.append("- Small by pretraining standards; best used for fine-tuning, evaluation of style, or as seed data.\n")
    L.append("---\n")
    L.append(SIGNATURE + "\n")
    out = os.path.join(d, "DATASET-CARD.md")
    open(out, "w", encoding="utf-8").write("\n".join(L))
    print("wrote", out)


if __name__ == "__main__":
    main()
