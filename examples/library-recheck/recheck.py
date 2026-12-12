#!/usr/bin/env python3
"""Prepare a bounded, same-paper evidence review from a private vault."""
import argparse
import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "skills/research-library/scripts"))
from accept import require
from retrieve import Search, array_sha, check_refs
from support import decide, packet
from vault import audit, checked, encode


def follow(engine, first):
    """Expand only retrieved papers and keep each of their three cards once."""
    groups, expanded = {}, []
    for row in first:
        ids = sorted({hit["paper"] for hit in row["hits"]})
        require(len(row["hits"]) <= 3, "input exceeds the three-hit limit")
        cards = []
        for pid in ids:
            if pid not in groups:
                groups[pid] = engine.batch([pid], k=3)[0]["hits"]
            group = groups[pid]
            require(
                len(group) == 3
                and {r["paper"] for r in group} == {pid}
                and {r["kind"] for r in group} == {"result", "method", "check"},
                "incomplete article " + pid,
            )
            cards.extend(group)
        require({r["id"] for r in row["hits"]} <= {r["id"] for r in cards}, "not a known hit")
        expanded.append(
            dict(question=row["question"], hits=cards, status="evidence" if cards else "insufficient")
        )
    return expanded


def run(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("vault", type=Path)
    p.add_argument("questions", nargs="+")
    p.add_argument("--hybrid", action="store_true")
    p.add_argument("--review", type=Path, help="Independent decisions for this exact question batch")
    args = p.parse_args(argv)
    root = args.vault.resolve()
    audit(root)
    engine = Search(checked(root)[0])
    raw = engine.batch(args.questions, dense=args.hybrid, k=3)
    check_refs(root, raw)
    batch = packet(root, follow(engine, raw))
    if args.review:
        return decide(batch, json.loads(args.review.read_text(encoding="utf-8")))
    return dict(batch_sha256=array_sha(batch), questions=batch)


if __name__ == "__main__":
    os.umask(0o077)
    try:
        sys.stdout.buffer.write(encode(run()))
    except (KeyError, ValueError, TypeError, OSError, RuntimeError) as exc:
        sys.exit(str(exc))
