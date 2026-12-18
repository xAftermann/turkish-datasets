"""Tests for the dataset tooling. Run: python tdc.py test

Fixtures are synthetic throwaway records created in a temp dir for testing the tools.
They are never written into datasets/.
"""
import csv
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
import warnings

warnings.simplefilter("ignore", ResourceWarning)   # test helpers read small files without `with`

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCORING = os.path.join(ROOT, "scoring")
sys.path.insert(0, SCORING)
import pii  # noqa: E402
import score  # noqa: E402


def make_tc(first9):
    d = [int(c) for c in first9]
    d10 = ((sum(d[0:9:2]) * 7) - sum(d[1:8:2])) % 10
    d11 = (sum(d) + d10) % 10
    return first9 + str(d10) + str(d11)


def rec(i, handle="tester", **kw):
    base = {"id": f"{handle}-{i:04d}",
            "instruction": f"Örnek talimat numarası {i} için kısa bir açıklama yazar mısın?",
            "input": "",
            "response": f"Bu, {i}. kayıt için yazılmış sıradan bir cevaptır ve araçları denemek amacıyla kullanılır.",
            "category": "general_qa", "contributor": handle, "origin": "human", "original_work": True,
            "agreement": "v0.1"}
    base.update(kw)
    return base


def write_jsonl(path, rows):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def run(script, *args):
    return subprocess.run([sys.executable, "-I", os.path.join(SCORING, script), *args],
                          capture_output=True, text=True, encoding="utf-8")


class PiiTests(unittest.TestCase):
    def test_tc_checksum(self):
        good = make_tc("123456789")
        self.assertTrue(pii.valid_tc(good))
        bad = good[:-1] + str((int(good[-1]) + 1) % 10)
        self.assertFalse(pii.valid_tc(bad))
        self.assertIn("tc_id", pii.find_pii(f"Kimlik numaram {good} dir"))
        self.assertNotIn("tc_id", pii.find_pii(f"Sayı {bad} dir"))

    def test_card_luhn(self):
        self.assertIn("card", pii.find_pii("Kart 4111 1111 1111 1111 olsun"))   # published test number
        self.assertNotIn("card", pii.find_pii("Sayı 4111 1111 1111 1112 olsun"))

    def test_email_phone_iban(self):
        self.assertIn("email", pii.find_pii("yaz: a.b@example.com"))
        self.assertIn("phone", pii.find_pii("ara 0532 123 45 67"))
        self.assertIn("iban", pii.find_pii("TR33 0006 1005 1978 6457 8413 26"))

    def test_clean_text(self):
        self.assertEqual(pii.find_pii("Bugün hava çok güzel, 2024 yılında 15 kişi geldi."), set())


class ScoreTests(unittest.TestCase):
    def test_turkish_detection(self):
        self.assertTrue(score.is_turkish("Bu film gerçekten çok güzeldi ve ben çok sevdim."))
        self.assertFalse(score.is_turkish("This is clearly an English sentence about nothing."))

    def test_tr_lower(self):
        self.assertEqual(score.tr_lower("IŞIK İSTANBUL"), "ışık istanbul")


class ValidatorTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def validate(self, rows):
        p = os.path.join(self.tmp, "submissions", "tester.jsonl")
        write_jsonl(p, rows)
        return run("validate.py", p)

    def test_valid_passes(self):
        r = self.validate([rec(1), rec(2)])
        self.assertEqual(r.returncode, 0, r.stdout)

    def test_rejects_cases(self):
        cases = {
            "original_work": rec(1, original_work=False),
            "agreement": rec(1, agreement="v0.0"),
            "category": rec(1, category="nope"),
            "invalid topic": rec(1, topic="bogus"),
            "personal data": rec(1, response="Beni 0532 123 45 67 numarasından arayabilirsin, her zaman açığım."),
            "Turkish characters missing": rec(1, instruction="Bugun hava cok guzel degil mi arkadaslar",
                                              response="Evet bugun icin hava cok guzel ve gunes var dostum"),
            "repetitive": rec(1, response="evet evet evet evet evet evet evet evet evet evet evet evet evet"),
            "ALL CAPS": rec(1, response="BU CEVAP TAMAMEN BÜYÜK HARFLERLE YAZILMIŞ BİR CEVAPTIR"),
            "id must start": rec(1, id="other-0001"),
        }
        for needle, row in cases.items():
            with self.subTest(needle):
                r = self.validate([row])
                self.assertEqual(r.returncode, 1, r.stdout)
                self.assertIn(needle, r.stdout)

    def test_ai_origin_rules(self):
        ai = rec(1, origin="ai-generated", generator="test-model")
        ai.pop("original_work"); ai.pop("agreement")
        r = self.validate([ai])
        self.assertEqual(r.returncode, 0, r.stdout)
        no_gen = dict(ai); no_gen.pop("generator")
        self.assertEqual(self.validate([no_gen]).returncode, 1)
        claim = dict(ai); claim["original_work"] = True
        r = self.validate([claim])
        self.assertEqual(r.returncode, 1)
        self.assertIn("must not claim original_work", r.stdout)
        no_origin = rec(1); no_origin.pop("origin")
        self.assertEqual(self.validate([no_origin]).returncode, 1)

    def test_duplicates(self):
        a = rec(1)
        b = rec(2, instruction=a["instruction"])
        r = self.validate([a, b])
        self.assertEqual(r.returncode, 1)
        self.assertIn("duplicate instruction", r.stdout)

    def test_valid_tc_is_error_invalid_is_not(self):
        good = make_tc("123456789")
        r1 = self.validate([rec(1, response=f"Kimlik numarası {good} olarak kaydedildi, bunu paylaşma.")])
        self.assertEqual(r1.returncode, 1)
        r2 = self.validate([rec(1, response="Ürün kodu 12345678901 olarak kayıtlı, depoda duruyor ve bekliyor.")])
        self.assertEqual(r2.returncode, 0, r2.stdout)


class PrefsTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.ds = os.path.join(self.tmp, "p")
        os.makedirs(os.path.join(self.ds, "submissions"))

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def pair(self, i, **kw):
        r = {"id": "t-%04d" % i, "prompt": f"Deneme sorusu {i}: bunu açıkla.", "chosen": f"Bu {i}. soru için doğru ve düzgün bir cevaptır.",
             "rejected": "Bilmiyorum.", "rejected_reason": "too_vague", "category": "general_qa", "topic": "other",
             "contributor": "t", "origin": "ai-generated", "generator": "m"}
        r.update(kw)
        return r

    def run_check(self, rows):
        write_jsonl(os.path.join(self.ds, "submissions", "t.jsonl"), rows)
        return subprocess.run([sys.executable, "-I", os.path.join(SCORING, "prefs.py"), "check", self.ds],
                              capture_output=True, text=True, encoding="utf-8")

    def test_valid_builds(self):
        r = self.run_check([self.pair(1), self.pair(2)])
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertTrue(os.path.exists(os.path.join(self.ds, "DATASET-CARD.md")))

    def test_errors(self):
        for bad, msg in [(self.pair(1, rejected="Bu 1. soru için doğru ve düzgün bir cevaptır."), "same"),
                         (self.pair(1, rejected_reason="nope"), "rejected_reason"),
                         (self.pair(1, origin="human"), "origin"),
                         (self.pair(1, chosen="Ara 05321234567 numarasını bu cevapta kullanıyorum."), "personal data")]:
            r = self.run_check([bad])
            self.assertEqual(r.returncode, 1, msg)
            self.assertIn(msg, r.stdout)
        r = self.run_check([self.pair(1), self.pair(2, prompt=self.pair(1)["prompt"])])
        self.assertIn("prompt already used", r.stdout)


    def test_pairgen_sample_score(self):
        r = subprocess.run([sys.executable, "-I", os.path.join(SCORING, "pairgen.py"), self.ds, "--scale", "0.03"],
                           capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(r.returncode, 0, r.stderr)
        r = subprocess.run([sys.executable, "-I", os.path.join(SCORING, "prefs.py"), "check", self.ds], capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        r = subprocess.run([sys.executable, "-I", os.path.join(SCORING, "prefs.py"), "sample", self.ds, "20"], capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        sheet = os.path.join(self.ds, "reviews", "set.csv")
        r = subprocess.run([sys.executable, "-I", os.path.join(SCORING, "prefs.py"), "score", sheet], capture_output=True, text=True, encoding="utf-8")
        self.assertNotEqual(r.returncode, 0)  # empty sheet is refused
        import csv
        rows = list(csv.DictReader(open(sheet, encoding="utf-8-sig", newline="")))
        with open(sheet, "w", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            w.writeheader()
            for x in rows:
                x.update(chosen_ok="e", rejected_flawed="e", no_pii="e")
                w.writerow(x)
        r = subprocess.run([sys.executable, "-I", os.path.join(SCORING, "prefs.py"), "score", sheet], capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn('"matches_sample": true', r.stdout)
        r = subprocess.run([sys.executable, "-I", os.path.join(SCORING, "prefs.py"), "balanced", self.ds, "5"], capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertTrue(os.path.exists(os.path.join(self.ds, "balanced.jsonl")))


class WorkflowTests(unittest.TestCase):
    """validate -> acceptance gate -> review gate -> build -> card"""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.root = os.path.join(self.tmp, "root")
        shutil.copytree(SCORING, os.path.join(self.root, "scoring"),
                        ignore=shutil.ignore_patterns("__pycache__"))
        os.makedirs(os.path.join(self.root, "contribution"))
        self.ds = os.path.join(self.root, "datasets", "x")
        self.sub = os.path.join(self.ds, "submissions", "tester.jsonl")
        write_jsonl(self.sub, [rec(i) for i in range(1, 41)])
        self.write_acceptances(["tester,1,2026-12-18,v0.1,no,1"])

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def write_acceptances(self, lines):
        with open(os.path.join(self.root, "contribution", "acceptances.csv"), "w", encoding="utf-8") as f:
            f.write("handle,discord_id,date,agreement_version,anonymous,ticket_id\n")
            f.write("\n".join(lines) + "\n")

    def tool(self, script, *args):
        return subprocess.run([sys.executable, "-I", os.path.join(self.root, "scoring", script), *args],
                              capture_output=True, text=True, encoding="utf-8")

    def fill_review(self, value="y"):
        path = os.path.join(self.ds, "reviews", "tester.csv")
        rows = list(csv.reader(open(path, encoding="utf-8-sig", newline="")))
        head = rows[0]
        idx = [head.index(c) for c in ("original", "correct", "turkish_ok", "no_pii")]
        for r in rows[1:]:
            for i in idx:
                r[i] = value
        with open(path, "w", encoding="utf-8-sig", newline="") as f:
            csv.writer(f).writerows(rows)

    def test_review_required(self):
        r = self.tool("build.py", self.ds)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("no review result", r.stdout)

    def test_unfilled_review_fails(self):
        self.assertEqual(self.tool("review.py", "sample", self.sub).returncode, 0)
        r = self.tool("review.py", "score", os.path.join(self.ds, "reviews", "tester.csv"))
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("not filled", r.stderr + r.stdout)

    def test_full_flow(self):
        self.assertEqual(self.tool("review.py", "sample", self.sub).returncode, 0)
        self.fill_review("y")
        meta = os.path.join(self.ds, "meta.json")
        r = self.tool("review.py", "score", os.path.join(self.ds, "reviews", "tester.csv"), "--meta", meta)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(json.load(open(meta))["label_agreement"], 1.0)
        b = self.tool("build.py", self.ds)
        self.assertEqual(b.returncode, 0, b.stdout + b.stderr)
        rows = [json.loads(l) for l in open(os.path.join(self.ds, "data.jsonl"), encoding="utf-8")]
        self.assertEqual(len(rows), 40)
        self.assertNotIn("original_work", rows[0])
        c = self.tool("card.py", self.ds)
        self.assertEqual(c.returncode, 0, c.stdout + c.stderr)
        card = open(os.path.join(self.ds, "DATASET-CARD.md"), encoding="utf-8").read()
        self.assertIn("discord.gg/6dAdB9UCun", card)
        self.assertIn("40 records", card)
        self.assertNotIn("discord.gg", open(os.path.join(self.ds, "data.jsonl"), encoding="utf-8").read())

    def test_failed_review_blocks(self):
        self.tool("review.py", "sample", self.sub)
        self.fill_review("n")
        r = self.tool("review.py", "score", os.path.join(self.ds, "reviews", "tester.csv"))
        self.assertEqual(r.returncode, 1)
        b = self.tool("build.py", self.ds)
        self.assertIn("spot-check failed", b.stdout)

    def test_edit_after_review_invalidates(self):
        self.tool("review.py", "sample", self.sub)
        self.fill_review("y")
        self.tool("review.py", "score", os.path.join(self.ds, "reviews", "tester.csv"))
        write_jsonl(self.sub, [rec(i) for i in range(1, 42)])          # edited after review
        b = self.tool("build.py", self.ds)
        self.assertIn("changed after review", b.stdout)

    def test_no_acceptance_blocks(self):
        self.write_acceptances(["someoneelse,2,2026-12-18,v0.1,no,2"])
        b = self.tool("build.py", self.ds, "--allow-unreviewed")
        self.assertIn("no acceptance record", b.stdout)

    def test_anonymous_is_masked(self):
        self.write_acceptances(["tester,1,2026-12-18,v0.1,evet,1"])
        b = self.tool("build.py", self.ds, "--allow-unreviewed")
        self.assertEqual(b.returncode, 0, b.stdout + b.stderr)
        rows = [json.loads(l) for l in open(os.path.join(self.ds, "data.jsonl"), encoding="utf-8")]
        self.assertTrue(all(r["contributor"] == "anonymous" for r in rows))

    def test_own_data_license_points(self):
        data = os.path.join(self.tmp, "d.jsonl")
        write_jsonl(data, [{"text": f"Bu bir deneme cümlesidir ve numarası {i} olan kayıt için yazıldı."} for i in range(30)])
        for meta_d, expect in [({"rights_basis": "contributor-assignment", "license": "CC-BY-4.0"}, 8),
                               ({"rights_basis": "contributor-assignment", "license": "CC-BY-4.0",
                                 "acceptances_complete": True, "agreement_lawyer_reviewed": True}, 20),
                               ({"license": "Custom-Proprietary"}, 0)]:
            mp = os.path.join(self.tmp, "m.json")
            json.dump(meta_d, open(mp, "w"))
            out = os.path.join(self.tmp, "r.json")
            self.assertEqual(self.tool("score.py", data, "--meta", mp, "--out", out).returncode, 0)
            self.assertEqual(json.load(open(out, encoding="utf-8"))["scores"]["license"], expect)

    def test_ai_only_file_needs_no_acceptance_but_needs_review(self):
        ai_path = os.path.join(self.ds, "submissions", "aibot.jsonl")
        rows = []
        for i in range(1, 31):
            r = rec(i, handle="aibot", origin="ai-generated", generator="test-model",
                    instruction=f"Başka bir deneme sorusu {i}: bu konuda kısaca bilgi verir misin?",
                    response=f"Bu deneme cevabı {i} numaralı kayıt için yazılmıştır ve yalnızca araç testinde kullanılır.")
            r.pop("original_work"); r.pop("agreement")
            rows.append(r)
        write_jsonl(ai_path, rows)
        b = self.tool("build.py", self.ds)                       # no review yet -> skipped
        self.assertIn("aibot.jsonl: no review result", b.stdout)
        b = self.tool("build.py", self.ds, "--allow-unreviewed")   # acceptance not needed for AI-only file
        self.assertNotIn("aibot.jsonl: no acceptance", b.stdout)
        out = [json.loads(l) for l in open(os.path.join(self.ds, "data.jsonl"), encoding="utf-8")]
        self.assertTrue(any(r["origin"] == "ai-generated" and r["generator"] == "test-model" for r in out))
        c = self.tool("card.py", self.ds)
        card = open(os.path.join(self.ds, "DATASET-CARD.md"), encoding="utf-8").read()
        self.assertIn("are AI-generated", card)
        self.assertIn("not human-written", card)

    def make_ai_dataset(self):
        os.remove(self.sub)
        for n, (a, b) in enumerate([(1, 21), (21, 41)]):
            rows = []
            for i in range(a, b):
                r = rec(i, handle="aibot%d" % n, origin="ai-generated", generator="test-model",
                        instruction=f"Başka bir deneme sorusu {i}: bu konuda kısaca bilgi verir misin?",
                        response=f"Bu deneme cevabı {i} numaralı kayıt için yazılmıştır ve yalnızca araç testinde kullanılır.")
                r.pop("original_work"); r.pop("agreement")
                rows.append(r)
            write_jsonl(os.path.join(self.ds, "submissions", "aibot%d.jsonl" % n), rows)

    def fill_set(self, value="y"):
        path = os.path.join(self.ds, "reviews", "set.csv")
        rows = list(csv.reader(open(path, encoding="utf-8-sig", newline="")))
        head = rows[0]
        self.assertNotIn("original", head)           # a human cannot verify "written by a human" for model output
        idx = [head.index(c) for c in ("correct", "turkish_ok", "no_pii")]
        for r in rows[1:]:
            for i in idx:
                r[i] = value
        with open(path, "w", encoding="utf-8-sig", newline="") as f:
            csv.writer(f).writerows(rows)

    def test_sample_set_covers_all_ai_files(self):
        self.make_ai_dataset()
        r = self.tool("review.py", "sample-set", self.ds, "--n", "10", "--seed", "3")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.fill_set("y")
        r = self.tool("review.py", "score", os.path.join(self.ds, "reviews", "set.csv"))
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        b = self.tool("build.py", self.ds)
        self.assertEqual(b.returncode, 0, b.stdout + b.stderr)
        rows = [json.loads(l) for l in open(os.path.join(self.ds, "data.jsonl"), encoding="utf-8")]
        self.assertEqual(len(rows), 40)

    def test_sample_set_edit_invalidates_and_fail_blocks(self):
        self.make_ai_dataset()
        self.tool("review.py", "sample-set", self.ds, "--n", "10", "--seed", "3")
        self.fill_set("y")
        self.tool("review.py", "score", os.path.join(self.ds, "reviews", "set.csv"))
        write_jsonl(os.path.join(self.ds, "submissions", "aibot0.jsonl"),
                    [json.loads(l) for l in open(os.path.join(self.ds, "submissions", "aibot0.jsonl"), encoding="utf-8")][:-1])
        b = self.tool("build.py", self.ds)
        self.assertIn("aibot0.jsonl: file changed after review", b.stdout)
        self.assertNotIn("aibot1.jsonl: file changed", b.stdout)
        self.tool("review.py", "sample-set", self.ds, "--n", "10", "--seed", "4")
        self.fill_set("n")
        r = self.tool("review.py", "score", os.path.join(self.ds, "reviews", "set.csv"))
        self.assertEqual(r.returncode, 1)
        self.assertIn("spot-check failed", self.tool("build.py", self.ds).stdout)

    def test_ai_license_points(self):
        data = os.path.join(self.tmp, "d.jsonl")
        write_jsonl(data, [{"text": f"Bu bir deneme cümlesidir ve numarası {i} olan kayıt için yazıldı."} for i in range(30)])
        for meta_d, expect in [({"rights_basis": "ai-generated", "license": "CC-BY-4.0",
                                 "agreement_lawyer_reviewed": True}, 8),
                               ({"rights_basis": "ai-generated", "license": "CC-BY-4.0",
                                 "agreement_lawyer_reviewed": True, "ai_terms_reviewed": True}, 20)]:
            mp = os.path.join(self.tmp, "m.json")
            json.dump(meta_d, open(mp, "w"))
            out = os.path.join(self.tmp, "r.json")
            self.assertEqual(self.tool("score.py", data, "--meta", mp, "--out", out).returncode, 0)
            self.assertEqual(json.load(open(out, encoding="utf-8"))["scores"]["license"], expect)

    def test_contamination(self):
        bench = os.path.join(self.tmp, "bench.jsonl")
        write_jsonl(bench, [{"question": "Örnek talimat numarası 7 için kısa bir açıklama yazar mısın"}])
        data = os.path.join(self.tmp, "data.jsonl")
        write_jsonl(data, [rec(7), rec(8, instruction="Tamamen farklı bir konu hakkında bilgi verir misin lütfen bana",
                                       response="Konu hakkında kısa ve açık bir bilgi vermeye çalışırım.")])
        meta = os.path.join(self.tmp, "meta.json")
        r = self.tool("contamination.py", data, bench, "--meta", meta)
        self.assertEqual(r.returncode, 1)
        m = json.load(open(meta))
        self.assertTrue(m["benchmark_overlap_checked"])
        self.assertEqual(m["benchmark_overlap_rate"], 0.5)


if __name__ == "__main__":
    unittest.main()
