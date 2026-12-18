#!/usr/bin/env python3
"""Quality scorer for Turkish datasets. See RUBRIC.md.

Usage:
  python score.py data.jsonl --text-field text [--label-field label]
                  [--meta meta.json] [--out quality-report.json]

meta.json (manual criteria, all optional):
  {"license": "CC-BY-4.0", "label_agreement": 0.92,
   "benchmark_overlap_checked": true, "benchmark_overlap_rate": 0.0,
   "documentation_score": 5}
"""
import argparse
import json
import math
import os
import re
import statistics
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pii import HARD, find_pii  # noqa: E402

LICENSE_POINTS = {
    "CC0-1.0": 20, "MIT": 20, "Apache-2.0": 20, "CC-BY-4.0": 20, "CC-BY-3.0": 20,
    "CC-BY-SA-4.0": 16, "CC-BY-SA-3.0": 16, "ODC-By-1.0": 20,
    "CC-BY-NC-4.0": 8, "CC-BY-NC-SA-4.0": 8,
}

TR_STOP = set("""ve bir bu da de için ile çok daha ama gibi en olarak kadar sonra ne ben sen
o biz siz onlar var yok mi mı mu mü değil her şey ki ya veya ancak fakat çünkü olan oldu
olur olarak bunu şu bunun ise den dan ten tan ın in un ün nın nin""".split())
TR_CHARS = set("çğışöüÇĞİŞÖÜı")

MOJIBAKE = re.compile(r"Ã[¤¶¼§‡]|Ä[±\x9f°]|Å[\x9fž]|Ã\x87|Ã\x96|Ã\x9c|�|â€")
HTML = re.compile(r"</?[a-zA-Z][^>]{0,80}>|&(?:nbsp|amp|quot|lt|gt);")
EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
PHONE = re.compile(r"(?<!\d)(?:\+?90|0)?\s?\(?5\d{2}\)?[\s-]?\d{3}[\s-]?\d{2}[\s-]?\d{2}(?!\d)")
URL_ONLY = re.compile(r"^\s*https?://\S+\s*$")
CTRL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]")


def tr_lower(s):
    return s.replace("İ", "i").replace("I", "ı").lower()


def tokens(s):
    return re.findall(r"[^\W\d_]+", tr_lower(s))


TR_SUFFIX = re.compile(r".{2,}(?:lar|ler|dan|den|tan|ten|nın|nin|nun|nün|yor|muş|mış|miş|müş|dır|dir|dur|dür|"
                       r"acak|ecek|mak|mek|ları|leri|lık|lik|luk|lük|ında|inde|unda|ünde|ım|im|um|üm|ız|iz)$")


def is_turkish(text):
    toks = tokens(text)
    if not toks:
        return False
    if len(toks) >= 4 and sum(bool(TR_SUFFIX.match(t)) for t in toks) / len(toks) >= 0.25:
        return True
    stop_hits = sum(t in TR_STOP for t in toks)
    has_tr_char = any(c in TR_CHARS for c in text)
    ratio = stop_hits / len(toks)
    if len(toks) < 6:
        return has_tr_char or stop_hits >= 1
    return ratio >= 0.08 or (has_tr_char and ratio >= 0.04)


def grade(score):
    return "A" if score >= 85 else "B" if score >= 70 else "C" if score >= 55 else "D"


def detect_use_cases(keys, n, tokens_total, scores, has_labels, label_counts):
    k = {x.lower() for x in keys}
    fits = {}
    clean = scores["cleanliness"]
    fits["pretraining"] = ("good" if tokens_total >= 1_000_000 and clean >= 15 and not has_labels
                           else "partial" if tokens_total >= 100_000 and clean >= 12 else "no")
    fits["sft"] = ("good" if ({"instruction", "response"} <= k or {"prompt", "completion"} <= k
                              or {"question", "answer"} <= k) and clean >= 14 else "no")
    fits["dpo_rlhf"] = "good" if {"chosen", "rejected"} <= k else "no"
    min_class = min(label_counts.values()) if label_counts else 0
    fits["classification"] = ("good" if has_labels and min_class >= 3 and scores["label_quality"] >= 10
                              else "partial" if has_labels else "no")
    fits["qa"] = ("good" if ({"question", "answer"} <= k or "context" in k and "question" in k)
                  else "partial" if {"instruction", "response"} <= k else "no")
    fits["translation"] = "good" if ({"tr", "en"} <= k or {"turkish", "english"} <= k) else "no"
    fits["asr_tts"] = "good" if ("audio" in k or "audio_path" in k) and ("transcript" in k or "sentence" in k) else "no"
    fits["embedding_retrieval"] = ("good" if {"query", "document"} <= k or {"query", "positive"} <= k
                                   else "partial" if tokens_total >= 500_000 and clean >= 15 else "no")
    fits["evaluation"] = ("good" if scores["license"] >= 16 and scores["dedup"] >= 8 and has_labels
                          else "no")
    return fits


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("data")
    ap.add_argument("--text-field", default="text")
    ap.add_argument("--label-field")
    ap.add_argument("--meta")
    ap.add_argument("--out", default="quality-report.json")
    ap.add_argument("--label", help="name to record in the report instead of the input path")
    a = ap.parse_args()

    meta = json.load(open(a.meta, encoding="utf-8")) if a.meta else {}
    pending = []

    n = empty = short = moji = html = pii = urlonly = ctrl = turkish = 0
    seen = Counter()
    vocab = set()
    tok_total = 0
    lengths = []
    labels = Counter()
    keys = set()

    with open(a.data, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                rec = json.loads(line)
            except json.JSONDecodeError:
                continue
            n += 1
            keys |= set(rec.keys())
            t = rec.get(a.text_field)
            t = t if isinstance(t, str) else ""
            if a.label_field and rec.get(a.label_field) is not None:
                labels[str(rec[a.label_field])] += 1
            s = t.strip()
            if len(s) < 3:
                empty += 1
                continue
            if len(s) < 10:
                short += 1
            moji += bool(MOJIBAKE.search(s))
            html += bool(HTML.search(s))
            pii += bool(find_pii(s) & set(HARD))
            urlonly += bool(URL_ONLY.match(s))
            ctrl += bool(CTRL.search(s))
            turkish += is_turkish(s)
            seen[s] += 1
            tk = tokens(s)
            tok_total += len(tk)
            vocab.update(tk)
            lengths.append(len(s))

    if n == 0:
        sys.exit("no valid records")

    valid = n - empty
    dups = sum(c - 1 for c in seen.values())
    bad_records = empty + short + html + pii + urlonly + ctrl + moji
    bad_rate = min(1.0, bad_records / n)
    moji_rate = moji / n
    tr_rate = turkish / max(1, valid)
    dup_rate = dups / max(1, valid)
    uniq_ratio = len(seen) / max(1, valid)
    cv = (statistics.pstdev(lengths) / statistics.mean(lengths)) if len(lengths) > 1 else 0

    scores = {}
    scores["cleanliness"] = round(20 * (1 - min(1.0, bad_rate * 2)), 2)
    scores["turkish"] = round(15 * tr_rate * (1 - min(1.0, moji_rate * 5)), 2)
    vocab_score = min(1.0, math.log10(max(10, len(vocab))) / 5)
    scores["diversity"] = round(15 * (0.5 * vocab_score + 0.3 * uniq_ratio + 0.2 * min(1.0, cv / 0.5)), 2)

    has_labels = bool(a.label_field and labels)
    if has_labels:
        total = sum(labels.values())
        ent = -sum((c / total) * math.log(c / total) for c in labels.values())
        balance = ent / math.log(len(labels)) if len(labels) > 1 else 0.0
        label_auto = 7 * balance
        if "label_agreement" in meta:
            label_manual = 8 * float(meta["label_agreement"])
        else:
            label_manual = 0
            pending.append("label_agreement")
        scores["label_quality"] = round(label_auto + label_manual, 2)
    else:
        scores["label_quality"] = None

    dedup_auto = 6 * (1 - min(1.0, dup_rate * 5))
    if meta.get("benchmark_overlap_checked"):
        dedup_manual = 4 if float(meta.get("benchmark_overlap_rate", 0)) <= 0.01 else 1
    else:
        dedup_manual = 0
        pending.append("benchmark_overlap_checked")
    scores["dedup"] = round(dedup_auto + dedup_manual, 2)

    lic = meta.get("license")
    basis = meta.get("rights_basis")
    if basis in ("contributor-assignment", "ai-generated", "mixed"):
        # Own data. Human parts need signed assignments; AI parts need the generator's terms checked
        # (and copyright in AI output is uncertain, so it never counts as fully safe by itself).
        need = [("agreement_lawyer_reviewed", bool(meta.get("agreement_lawyer_reviewed")))]
        if basis in ("contributor-assignment", "mixed"):
            need.append(("acceptances_complete", bool(meta.get("acceptances_complete"))))
        if basis in ("ai-generated", "mixed"):
            need.append(("ai_terms_reviewed", bool(meta.get("ai_terms_reviewed"))))
        missing = [k for k, v in need if not v]
        scores["license"] = 20 if not missing else 8
        if missing:
            pending.append("legal checks missing: " + ", ".join(missing) + " (license points capped at 8)")
        if not lic:
            pending.append("license (release license not chosen yet)")
    else:
        scores["license"] = LICENSE_POINTS.get(lic, 0)
        if lic not in LICENSE_POINTS:
            pending.append("license (unknown/unlisted => 0, do NOT publish)")
    scores["documentation"] = min(5, float(meta.get("documentation_score", 0)))
    if "documentation_score" not in meta:
        pending.append("documentation_score")

    maxes = {"license": 20, "cleanliness": 20, "turkish": 15, "diversity": 15,
             "label_quality": 15, "dedup": 10, "documentation": 5}
    active = {k: v for k, v in scores.items() if v is not None}
    max_active = sum(maxes[k] for k in active)
    total_score = round(sum(active.values()) / max_active * 100, 1)

    lq_for_match = dict(scores)
    lq_for_match["label_quality"] = scores["label_quality"] or 0
    report = {
        "file": a.label or os.path.basename(a.data),
        "records": n,
        "tokens": tok_total,
        "unique_tokens": len(vocab),
        "metrics": {
            "empty": empty, "short": short, "mojibake": moji, "html": html, "pii_suspect": pii,
            "url_only": urlonly, "control_chars": ctrl,
            "turkish_rate": round(tr_rate, 4), "duplicate_rate": round(dup_rate, 4),
            "unique_record_ratio": round(uniq_ratio, 4), "length_cv": round(cv, 3),
            "label_distribution": dict(labels),
        },
        "scores": scores,
        "total": total_score,
        "grade": grade(total_score),
        "scaled_to_100": scores["label_quality"] is None,
        "pending_manual": pending,
        "recommended_use": detect_use_cases(keys, n, tok_total, lq_for_match, has_labels, labels),
    }
    json.dump(report, open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print(f"{a.data}: {total_score}/100 grade {report['grade']}  (pending manual: {len(pending)})")


if __name__ == "__main__":
    main()
