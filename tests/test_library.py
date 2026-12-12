"""All inputs are fabricated in a temporary directory. No user library or service needed."""

from copy import deepcopy
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import fitz

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills/research-library"
sys.path.insert(0, str(SKILL / "scripts"))
import accept
import retrieve
import support
import vault
import zotero
sys.path.insert(0, str(ROOT / "examples/library-recheck"))
import recheck


def asset(f):
    return {"path": str(f), "sha256": accept.digest(f)}


def synthetic(d):
    book = json.loads((SKILL / "assets/candidate.json").read_text())
    r = book["papers"][0]
    doc = fitz.open()
    for text in (
        "Synthetic example of delayed observations\nA. Reader\nOnly past events are usable.",
        "Table 1. Test window.\nEvent -0.45\nControl 0.25",
    ):
        doc.new_page().insert_text((42, 80), text)
    f = d / "input.pdf"
    doc.save(f)
    doc.close()
    with fitz.open(f) as src, fitz.open() as study:
        pg = study.new_page()
        pg.insert_text((36, 72), "方法 代码 中文译文 实验", fontname="china-s")
        study.insert_pdf(src)
        study.save(d / "study.pdf")
    m = d / "test.json"
    m.write_text(json.dumps({"pass": True, "control": [4.5, 3.0]}))
    r.update(
        access="complete",
        score=[2, 2, 2],
        identifier="doi:10.99999/synthetic",
        authors=["A. Reader"],
        source=asset(f),
        pages=2,
        reading=asset(d / "study.pdf"),
        reading_pages=3,
        data=asset(m),
        test_source="可枚举合成事件",
        observed="手构两个观测值用于流程验证。",
        use="检查时钟的先后次序。",
        next="延迟翻倍时旧信号会变化吗？",
        anchors=[
            dict(
                kind="method",
                page=1,
                label="Method",
                quote="Only past events are usable.",
                claim="只使用历史信号。",
            ),
            dict(kind="result", page=2, label="Table 1", quote="Event -0.45", claim="合成事件组得分为负。"),
        ],
        comparison=dict(
            arm="Event",
            value="-0.45",
            baseline="Control",
            reference="0.25",
            scope="synthetic split",
            unit="score",
            metric="testing",
            reference_quote="Control 0.25",
        ),
        measures=[dict(name="time", value=3.0, unit="s", pointer="/control/1")],
    )
    # A fabricated receipt only for testing the mechanics, never a research result.
    r["review"] = dict(
        producer="synthetic writer",
        reviewer="fixture verifier",
        decision="pass",
        critical=False,
        evidence="Test fixture, pages 1 and 2.",
        scores=[2] * 5,
        fingerprint=accept.review_fingerprint(r),
    )
    return book


class Library(unittest.TestCase):
    def setUp(self):
        space = TemporaryDirectory()
        self.addCleanup(space.cleanup)
        self.folder = Path(space.name)
        self.root = self.folder / "local"
        self.book = synthetic(self.folder)
        self.r = self.book["papers"][0]

    def add(self):
        return vault.ingest(self.root, self.book, True)

    def reject(self, book, match):
        with self.assertRaisesRegex(ValueError, match):
            accept.verify(book)

    def test_candidate_not_evidence_or_read(self):
        b = json.loads((SKILL / "assets/candidate.json").read_text())
        self.assertEqual(accept.verify(b)["retained"], 0)
        self.assertEqual(retrieve.Search(b).batch(["EX01"])[0]["hits"], [])
        vault.ingest(self.root, b, True)
        with self.assertRaises(ValueError):
            vault.event(self.root, "EX01", "read", "read", confirmed=True)
        with self.assertRaisesRegex(ValueError, "revision"):
            self.add()
        vault.ingest(self.root, self.book, True, ["EX01"])
        self.assertEqual(vault.audit(self.root)["retained"], 1)

    def test_pdf_and_signed_comparison(self):
        self.assertEqual(accept.verify(self.book)["anchors"], 2)
        for index, key, value, err in [
            (0, "page", 2, "absent"),
            (1, "quote", "Event 0.45", "absent"),
            (0, "page", 3, "out of bounds"),
            (0, "kind", "result", "method"),
        ]:
            b = deepcopy(self.book)
            b["papers"][0]["anchors"][index][key] = value
            self.reject(b, err)
        for k, v in [("value", "0.45"), ("value", "-0.4"), ("reference", "-0.25")]:
            b = deepcopy(self.book)
            b["papers"][0]["comparison"][k] = v
            self.reject(b, "number absent")
        self.r["authors"] = ["Wrong Person"]
        self.reject(self.book, "author")

    def test_evidence_and_receipts(self):
        for name, value, err in [
            ("decision", "reject", "unresolved"),
            ("critical", True, "unresolved"),
            ("scores", [2, 2, 2, 1, 2], "threshold"),
            ("scores", [2, 2, 1, 2, 1], "threshold"),
            ("producer", "fixture verifier", "self review"),
            ("fingerprint", "xxx", "stale"),
        ]:
            b = deepcopy(self.book)
            b["papers"][0]["review"][name] = value
            self.reject(b, err)
        self.r["next"] = "changed since review"
        self.reject(self.book, "stale")
        self.assertEqual(accept.verify(self.book, reviewed=False)["reviewed"], 0)

    def test_measurement_tamper_fails_before_admission(self):
        self.r["measures"][0]["value"] = 3.1
        self.reject(self.book, "measurement")
        self.r["measures"][0]["value"] = 3
        f = Path(self.r["data"]["path"])
        f.write_text('{"pass":false,"control":[4.5,3.0]}')
        self.reject(self.book, "digest")
        self.r["data"] = asset(f)
        self.reject(self.book, "failed run")
        self.assertFalse(self.root.exists())

    def test_identity_conflict_and_invalid_hubs(self):
        b = deepcopy(self.book)
        other = deepcopy(b["papers"][0])
        other["id"] = "EX02"
        other["review"]["fingerprint"] = accept.review_fingerprint(other)
        b["papers"].append(other)
        self.reject(b, "duplicate identity")
        self.assertEqual(
            accept.identity(dict(url="https://arxiv.org/abs/2000.12044v1")),
            accept.identity(dict(url="arXiv:2000.12044v2")),
        )
        self.assertEqual(
            accept.identity(dict(url="https://doi.org/10.0/X")), accept.identity(dict(url="doi:10.0/x"))
        )
        self.book["chains"] = [
            dict(
                id="../escape",
                path=["EX01", "EX02"],
                name="hub",
                question="a",
                synthesis="b",
                limits="c",
                action="d",
            )
        ]
        self.reject(self.book, "hub ID")

    def test_idempotence_read_reuse_and_edit_protection(self):
        self.assertEqual(vault.ingest(self.root, self.book)["mode"], "dry-run")
        self.assertFalse(self.root.exists())
        self.assertEqual(self.add()["cards"], 3)
        self.assertEqual(self.add()["changed"], 0)
        journal = self.root / "50 我的笔记/EX01.md"
        journal.write_text("personal memo")
        with self.assertRaises(ValueError):
            vault.event(self.root, "EX01", "read", "manual")
        for i in range(2):
            self.assertEqual(
                vault.event(self.root, "EX01", "read", "manual", confirmed=True)["personally_read"], 1
            )
        with self.assertRaises(ValueError):
            vault.event(self.root, "EX01", "reuse", "no proof")
        f = self.folder / "output.txt"
        f.write_text("A project artifact")
        for i in range(2):
            self.assertEqual(
                vault.event(self.root, "EX01", "reuse", "clock", project="X", proof=f)["reuse_events"], 1
            )
        self.assertEqual(journal.read_text(), "personal memo")
        page = self.root / "10 论文/EX01.md"
        page.write_text("my edits")
        with self.assertRaisesRegex(ValueError, "preserve edits"):
            self.add()
        self.assertEqual(page.read_text(), "my edits")

    def test_snapshot_restored_in_new_vault(self):
        self.add()
        archive = self.folder / "vault.zip"
        dup = self.folder / "restore"
        receipt = vault.snapshot(self.root, archive)
        with self.assertRaises(ValueError):
            vault.restore(archive, dup, "ab")
        info = vault.restore(archive, dup, receipt["sha256"])
        self.assertEqual(info["status"], "passed")
        self.assertEqual(info["retained"], 1)
        self.assertEqual(info["catalog_sha256"], vault.audit(self.root)["catalog_sha256"])
        with self.assertRaises(ValueError):
            vault.restore(archive, dup, receipt["sha256"])

    def test_staged_rollback_protects_partial_failure(self):
        self.add()
        saved = (self.root / "00 首页.md").read_bytes()
        real = vault.os.replace

        def fail_once(src, dest):
            if "/new/" in str(src) and str(dest).endswith("/.research/events.json"):
                raise OSError("simulated promotion failure")
            return real(src, dest)

        with patch.object(vault.os, "replace", side_effect=fail_once):
            with self.assertRaisesRegex(OSError, "simulated"):
                vault.event(self.root, "EX01", "read", "manual", confirmed=True)
        self.assertEqual((self.root / "00 首页.md").read_bytes(), saved)
        self.assertEqual(vault.audit(self.root)["personally_read"], 0)

    def test_unsafe_paths_and_collisions(self):
        self.root.mkdir()
        personal = self.root / "welcome.md"
        personal.write_text("do not replace")
        with self.assertRaisesRegex(ValueError, "empty or managed"):
            self.add()
        self.assertEqual(personal.read_text(), "do not replace")
        with self.assertRaises(ValueError):
            vault.join(self.root, "../file")
        (self.root / "link").symlink_to(self.folder)
        with self.assertRaises(ValueError):
            vault.join(self.root, "link/file")
        self.r["score"] = [2, 2, 0]
        self.reject(self.book, "insufficient value")

    def test_support_requires_current_hits_independent_judge_and_exact_citation(self):
        self.add()
        b, _, _ = vault.checked(self.root)
        hits = retrieve.Search(b).batch(["EX01", "EX01 在 2098 年实盘表现怎样？"])
        batch = support.packet(self.root, hits)
        self.assertEqual(batch["Q01"]["passages"][0]["alias"], self.r["alias"])
        review = {
            "batch_sha256": retrieve.array_sha(batch),
            "producer": "mock creator",
            "reviewer": "synthetic independent checker",
            "decisions": {
                "Q01": {"verdict": "supported", "answer": "模拟值为负。", "cite": ["EX01:result"]},
                "Q02": {"verdict": "insufficient", "answer": "没有实盘证据。", "cite": []},
            },
        }
        verified = support.decide(batch, review)
        self.assertEqual(verified[0]["citations"][0]["refs"][0]["page"], 2)
        self.assertFalse(verified[1]["citations"])
        for field, bad in (("reviewer", "mock creator"), ("batch_sha256", "bad")):
            with self.assertRaises(ValueError):
                support.decide(batch, review | {field: bad})
        for refs in ([], ["EX02:check"], ["EX01:method", "EX01:method"]):
            wrong = deepcopy(review)
            wrong["decisions"]["Q01"]["cite"] = refs
            with self.assertRaises(ValueError):
                support.decide(batch, wrong)
        hits[0]["hits"][0]["text"] = "altered summary"
        with self.assertRaisesRegex(ValueError, "stale hit"):
            support.packet(self.root, hits)

    def test_linked_review_retrieves_only_sibling_cards(self):
        self.add()
        engine = retrieve.Search(vault.checked(self.root)[0])
        rows = engine.batch(["EX01"])
        raw = deepcopy(rows)
        raw[0]["hits"] = raw[0]["hits"][:1]
        self.assertEqual(recheck.follow(engine, raw)[0]["hits"], rows[0]["hits"])
        self.assertEqual(len(raw[0]["hits"]), 1)
        self.assertEqual(recheck.follow(engine, engine.batch([""]))[0]["hits"], [])
        raw[0]["hits"] *= 4
        with self.assertRaisesRegex(ValueError, "three-hit"):
            recheck.follow(engine, raw)

    def test_linked_review_rejects_stale_packet_and_self_review(self):
        self.add()
        args = [str(self.root), "EX01"]
        out = recheck.run(args)
        self.assertEqual({p["key"] for p in out["questions"]["Q01"]["passages"]},
                         {"EX01:result", "EX01:check", "EX01:method"})
        review = self.folder / "review.json"
        review_args = [*args, "--review", str(review)]
        decision = dict(producer="a", reviewer="b", batch_sha256=out["batch_sha256"],
                        decisions={"Q01": dict(verdict="supported", cite=["EX01:result"], answer="Example")})
        review.write_text(json.dumps(decision))
        self.assertEqual(recheck.run(review_args)[0]["citations"][0]["key"], "EX01:result")
        with self.assertRaisesRegex(ValueError, "wrong review batch"):
            recheck.run([str(self.root), "Changed question", "--review", str(review)])
        decision["reviewer"] = "a"
        review.write_text(json.dumps(decision))
        with self.assertRaisesRegex(ValueError, "self review"):
            recheck.run(review_args)

    def test_attribution_and_private_zotero_export(self):
        self.add()
        b, _, _ = vault.checked(self.root)
        hits = retrieve.Search(b).batch(["EX01", "EX01 在 2098 年实盘表现怎样？"])
        self.assertEqual(len(hits[0]["hits"]), 3)
        self.assertEqual(hits[1]["status"], "insufficient")
        retrieve.check_refs(self.root, hits)
        exported = self.folder / "hand-off"
        self.assertEqual(zotero.export(b, self.root, exported)["exported"], ["EX01"])
        self.assertEqual(accept.digest(exported / "EX01/original.pdf"), self.r["source"]["sha256"])
        self.assertIn("obsidian://open?", (exported / "EX01/backlink.txt").read_text())
        with self.assertRaises(ValueError):
            zotero.export(b, self.root, exported)
        (self.root / b["papers"][0]["data"]["path"]).write_text("{}")
        with self.assertRaises(ValueError):
            retrieve.check_refs(self.root, hits)
