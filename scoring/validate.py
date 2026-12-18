#!/usr/bin/env python3
"""Validate a community submission (JSONL). Exit code 1 if any ERROR.

Usage: python validate.py submissions/<handle>.jsonl
Cross-file duplicate check runs against all *.jsonl next to the given file.
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pii import HARD, SOFT, find_pii  # noqa: E402
from score import CTRL, HTML, MOJIBAKE, is_turkish, tokens, tr_lower  # noqa: E402


def load_blocklist():
    p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "blocklist.txt")
    terms = []
    if os.path.exists(p):
        for line in open(p, encoding="utf-8"):
            line = line.strip()
            if line and not line.startswith("#"):
                terms.append(tr_lower(line))
    return terms

CATEGORIES = {"general_qa", "open_qa", "closed_qa", "classification", "summarization",
              "information_extraction", "brainstorming", "creative_writing",
              "reasoning", "rewriting", "language_tasks", "coding", "safety", "dialogue"}
TOPICS = {"daily_life", "health", "education", "technology", "law_government", "history",
          "geography", "culture_arts", "sports", "food", "business_economy", "science",
          "nature", "language_grammar", "other"}
DIFFICULTY = {"easy", "medium", "hard"}
REGISTER = {"formal", "informal"}
STRIPPED_TR = {"cok", "icin", "degil", "guzel", "soyle", "bugun", "turkce", "gorusme", "oneri",
               "sonuc", "yardim", "lutfen", "ogrenci", "calisma", "once", "gunluk", "ilgili"}
MD_BULLET = re.compile(r"(?m)^\s*(?:[-*•]|\d+\.)\s+")
EMOJI = re.compile("[\U0001F300-\U0001FAFF☀-➿]")
ORIGINS = {"human", "ai-generated"}
AGREEMENT = "v0.1"
ID_RE = re.compile(r"^[A-Za-z0-9_.-]+-\d{1,6}$")
AI_HINTS = re.compile(r"(?i)\b(as an ai|language model|yapay zek[aâ] (olarak|dil modeli)|dil modeli olarak|"
                      r"elbette[,!]|tabii ki[,!] i[şs]te|i[şs]te size|umar[ıi]m yard[ıi]mc[ıi] olmu[şs]tur)\b")


def norm(s):
    return re.sub(r"\s+", " ", s.strip().lower())


def main(path):
    errors, warns = [], []
    folder = os.path.dirname(os.path.abspath(path))
    other_instr = {}
    for fn in os.listdir(folder):
        fp = os.path.join(folder, fn)
        if fn.endswith(".jsonl") and os.path.abspath(fp) != os.path.abspath(path):
            for line in open(fp, encoding="utf-8"):
                try:
                    other_instr[norm(json.loads(line).get("instruction", ""))] = fn
                except Exception:
                    pass

    ids, instrs = set(), {}
    near_sets, lines_ins = [], {}
    ai_starts, ai_n = {}, 0
    blocklist = load_blocklist()
    n = 0
    for ln, line in enumerate(open(path, encoding="utf-8"), 1):
        if not line.strip():
            continue
        n += 1
        loc = f"line {ln}"
        try:
            r = json.loads(line)
        except json.JSONDecodeError as e:
            errors.append(f"{loc}: invalid JSON ({e})")
            continue
        if not isinstance(r, dict):
            errors.append(f"{loc}: not an object")
            continue
        for k in ("id", "instruction", "response", "category", "contributor", "origin"):
            if k not in r:
                errors.append(f"{loc}: missing field '{k}'")
        for k in ("id", "instruction", "response", "category", "contributor"):
            if k in r and not isinstance(r[k], str):
                errors.append(f"{loc}: '{k}' must be a string")
        origin = r.get("origin")
        if origin not in ORIGINS:
            errors.append(f"{loc}: origin must be one of {', '.join(sorted(ORIGINS))}")
        elif origin == "human":
            if r.get("original_work") is not True:
                errors.append(f"{loc}: original_work must be true for human records")
            if r.get("agreement") != AGREEMENT:
                errors.append(f"{loc}: agreement must be '{AGREEMENT}' for human records")
        else:   # ai-generated: honest label, no human-authorship claim
            if not isinstance(r.get("generator"), str) or not r["generator"].strip():
                errors.append(f"{loc}: generator (model name) is required for ai-generated records")
            if r.get("original_work") is True:
                errors.append(f"{loc}: ai-generated records must not claim original_work")
        if r.get("category") not in CATEGORIES:
            errors.append(f"{loc}: invalid category")
        for fld, allowed in (("topic", TOPICS), ("difficulty", DIFFICULTY), ("register", REGISTER)):
            if fld in r and r[fld] not in allowed:
                errors.append(f"{loc}: invalid {fld} (allowed: {', '.join(sorted(allowed))})")
        rid = r.get("id")
        if isinstance(rid, str):
            if not ID_RE.match(rid):
                errors.append(f"{loc}: id must look like handle-0001")
            if rid in ids:
                errors.append(f"{loc}: duplicate id {rid}")
            ids.add(rid)
            if isinstance(r.get("contributor"), str) and not rid.startswith(r["contributor"] + "-"):
                errors.append(f"{loc}: id must start with '<contributor>-'")
        ins, resp, inp = (r.get("instruction") or ""), (r.get("response") or ""), (r.get("input") or "")
        if not isinstance(ins, str) or not isinstance(resp, str) or not isinstance(inp, str):
            continue
        if not 10 <= len(ins.strip()) <= 1000:
            errors.append(f"{loc}: instruction length must be 10-1000")
        if not 10 <= len(resp.strip()) <= 4000:
            errors.append(f"{loc}: response length must be 10-4000")
        full = " ".join([ins, inp, resp])
        if MOJIBAKE.search(full):
            errors.append(f"{loc}: broken characters (mojibake)")
        if HTML.search(full):
            errors.append(f"{loc}: HTML remnants")
        if CTRL.search(full):
            errors.append(f"{loc}: control characters")
        pii = find_pii(full)
        hard = sorted(pii & set(HARD))
        if hard:
            errors.append(f"{loc}: personal data found ({', '.join(hard)})")
        soft = sorted(pii & set(SOFT))
        if soft:
            warns.append(f"{loc}: possible personal data ({', '.join(soft)}), review")
        if blocklist:
            low = tr_lower(full)
            hit = next((t for t in blocklist if t in low), None)
            if hit:
                errors.append(f"{loc}: contains a blocklisted term (see scoring/blocklist.txt)")
        if resp.strip() == ins.strip():
            errors.append(f"{loc}: response equals instruction")
        k = norm(ins)
        if k in instrs:
            errors.append(f"{loc}: duplicate instruction (also line {instrs[k]})")
        instrs[k] = ln
        if k in other_instr:
            errors.append(f"{loc}: instruction already submitted in {other_instr[k]}")
        if not is_turkish(ins) or not is_turkish(resp):
            warns.append(f"{loc}: does not look like Turkish, review")
        # missing Turkish characters (typed with an ASCII keyboard)
        ftoks = tokens(full)
        if len(full) >= 40 and not any(c in "çğışöüÇĞİŞÖÜı" for c in full):
            if sum(t in STRIPPED_TR for t in ftoks) >= 2:
                errors.append(f"{loc}: Turkish characters missing (cok/icin/degil...), fix the text")
        # repetitive / low-effort text
        rtoks = tokens(resp)
        if len(rtoks) >= 10 and len(set(rtoks)) / len(rtoks) < 0.35:
            errors.append(f"{loc}: response is repetitive")
        if re.search(r"(\S)\1{7,}", full):
            errors.append(f"{loc}: long repeated characters")
        if len(resp) >= 20 and resp.upper() == resp and any(c.isalpha() for c in resp):
            errors.append(f"{loc}: response is ALL CAPS")
        if inp.strip() and norm(resp) in norm(inp):
            warns.append(f"{loc}: response is copied from input")
        # AI-looking formatting
        if origin == "human" and (resp.count("**") >= 2 or len(MD_BULLET.findall(resp)) >= 4
                                  or len(EMOJI.findall(resp)) >= 2):
            warns.append(f"{loc}: heavy markdown/emoji formatting, looks AI-generated, review")
        if origin == "ai-generated":
            ai_n += 1
            key2 = " ".join(tokens(resp)[:2])
            ai_starts[key2] = ai_starts.get(key2, 0) + 1
        # near-duplicate instruction (token-set Jaccard)
        itoks = frozenset(tokens(ins))
        if len(itoks) >= 4:
            for prev_ln, prev_set in near_sets:
                inter = len(itoks & prev_set)
                if inter / len(itoks | prev_set) >= 0.85 and norm(ins) != norm(lines_ins[prev_ln]):
                    warns.append(f"{loc}: near-duplicate of instruction on line {prev_ln}")
                    break
            near_sets.append((ln, itoks))
            lines_ins[ln] = ins
        if origin == "human" and AI_HINTS.search(full):
            warns.append(f"{loc}: looks like AI-generated phrasing, review")
        if "http://" in full or "https://" in full:
            warns.append(f"{loc}: contains a URL, check it is not copied")

    if ai_n >= 20:
        top, cnt = max(ai_starts.items(), key=lambda kv: kv[1])
        if cnt / ai_n > 0.15:
            warns.append(f"file: {cnt} of {ai_n} AI responses start with '{top}', vary the openings (templated look)")
    print(f"{path}: {n} records, {len(errors)} errors, {len(warns)} warnings")
    for m in errors:
        print("ERROR  ", m)
    for m in warns:
        print("WARNING", m)
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
