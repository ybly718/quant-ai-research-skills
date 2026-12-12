#!/usr/bin/env python3
"""Join hit lists to their reviewed scope. Gate response drafts on independent decisions."""

from pathlib import Path
import argparse
import json
import os
import sys

from accept import digest, require, verify, words
from retrieve import cards, check_refs, array_sha
from vault import checked, encode


def packet(root, results):
    """Expand immutable source metadata. Hide scores and ranking, never show test labels."""
    book, _, _ = checked(root)
    verify(book, root)
    known = {c["id"]: c for c in cards(book)}
    papers = {r["id"]: r for r in book["papers"]}
    require(isinstance(results, list) and results, "expected at least one query")
    out = {}
    for i, row in enumerate(results, 1):
        words(row, "question")
        passages = []
        require(
            row["status"] == ("evidence" if row["hits"] else "insufficient"), "inconsistent search outcome"
        )
        for hit in sorted(row["hits"], key=lambda x: x["id"]):
            ref = known[hit["id"]]
            require(all(hit.get(k) == v for k, v in ref.items() if k != "content"), "modified or stale hit")
            r = papers[ref["paper"]]
            context = dict(
                alias=r["alias"],
                paper=r["title"],
                identifier=r["identifier"],
                version=r["version"],
                inputs=r["inputs"],
                context=r["context"],
            )
            # The matching source's study design is context for interpreting a method.
            if ref["kind"] != "check":
                context.update(
                    scope=r["comparison"]["scope"],
                    boundary=r["risk"],
                    scope_page=next(a["page"] for a in r["anchors"] if a["kind"] == "result"),
                )
            passages.append(dict(key=ref["id"], text=ref["text"], refs=ref["refs"], **context))
        out[f"Q{i:02d}"] = dict(question=row["question"], passages=passages)
    check_refs(root, results)
    return out


def decide(batch, responses):
    """Validate referential integrity. Only a real reviewer can assess entailment."""
    require(responses.get("batch_sha256") == array_sha(batch), "wrong review batch")
    words(responses, "reviewer producer")
    require(
        responses["reviewer"].strip().casefold() != responses["producer"].strip().casefold(), "self review"
    )
    votes = responses["decisions"]
    require(set(batch) == set(votes), "incomplete decision set")
    out = []
    for label, entry in batch.items():
        available = {x["key"]: x for x in entry["passages"]}
        v = votes[label]
        words(v, "answer verdict")
        keys = v["cite"]
        require(
            isinstance(keys, list) and len(set(keys)) == len(keys) and set(keys) <= set(available),
            "missing, unknown or duplicate citation " + label,
        )
        ok = v["verdict"] == "supported"
        require(
            v["verdict"] in ("supported", "insufficient") and bool(keys) == ok,
            "answer without a citation or cited abstention " + label,
        )
        out.append(
            dict(
                id=label,
                question=entry["question"],
                status=v["verdict"],
                text=v["answer"],
                citations=[
                    dict(key=k, paper=available[k]["paper"], refs=available[k]["refs"]) for k in keys
                ],
            )
        )
    return out


def run():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("vault", type=Path)
    p.add_argument("hits", type=Path)
    p.add_argument("--review", type=Path, help="Decisions returned after independent review")
    args = p.parse_args()
    batch = packet(args.vault.resolve(), json.loads(args.hits.read_text()))
    if not args.review:
        return dict(batch_sha256=array_sha(batch), questions=batch)
    return decide(batch, json.loads(args.review.read_text()))


if __name__ == "__main__":
    os.umask(0o077)
    try:
        sys.stdout.buffer.write(encode(run()))
    except (KeyError, ValueError, TypeError, OSError, RuntimeError) as e:
        sys.exit(str(e))
