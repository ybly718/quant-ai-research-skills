#!/usr/bin/env python3
"""Build, inspect, query and back up a private local research vault."""

import argparse
import json
import os
from pathlib import Path
import sys
from accept import digest, require, review_fingerprint
from retrieve import Search, check_refs
import vault


def run(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="action", required=True)
    for name in (
        "ingest",
        "stats",
        "audit",
        "search",
        "read",
        "reuse",
        "snapshot",
        "restore",
        "fingerprints",
    ):
        x = sub.add_parser(name)
        if name == "fingerprints":
            x.add_argument("packet", type=Path)
            continue
        x.add_argument("vault", type=Path, help="Vault directory")
        if name == "ingest":
            x.add_argument("packet", type=Path)
            x.add_argument("--apply", action="store_true", help="Commit after full preflight")
            x.add_argument(
                "--revise",
                action="append",
                default=[],
                help="Explicitly replace this ID with reviewed metadata",
            )
        elif name == "search":
            x.add_argument("question", nargs="+")
            x.add_argument(
                "--hybrid", action="store_true", help="Use the optional offline multilingual encoder"
            )
            x.add_argument("-k", type=int, default=3)
        elif name in ("read", "reuse"):
            x.add_argument("id")
            x.add_argument("--purpose", required=True)
            if name == "read":
                x.add_argument(
                    "--confirmed", action="store_true", help="Only after explicit personal confirmation"
                )
            else:
                x.add_argument("--project", required=True)
                x.add_argument("--proof", required=True, type=Path)
        elif name in ("snapshot", "restore"):
            x.add_argument("archive", type=Path)
            if name == "restore":
                x.add_argument("--sha256", required=True)
    a = p.parse_args(argv)
    if a.action in ("ingest", "fingerprints"):
        packet = json.loads(a.packet.read_text(encoding="utf-8"))
        if a.action == "fingerprints":
            return {r["id"]: review_fingerprint(r) for r in packet["papers"] if r["access"] != "candidate"}
        return vault.ingest(a.vault, packet, a.apply, a.revise)
    root = a.vault.expanduser().absolute()
    if a.action == "audit":
        return vault.audit(root)
    if a.action in ("search", "stats"):
        book, events, manifest = vault.checked(root, fast=True)
        if a.action == "stats":
            return vault.stats(book, events)
        result = Search(book).batch(
            a.question, a.hybrid, vault.join(root, ".research/cache/embeddings.json"), a.k
        )
        check_refs(root, result)
        for x in result:
            for hit in x["hits"]:
                require(
                    digest(vault.join(root, hit["card"])) == manifest[hit["card"]],
                    "card edited after review",
                )
        return result
    if a.action == "read":
        return vault.event(root, a.id, "read", a.purpose, confirmed=a.confirmed)
    if a.action == "reuse":
        return vault.event(root, a.id, "reuse", a.purpose, project=a.project, proof=a.proof)
    if a.action == "snapshot":
        return vault.snapshot(root, a.archive)
    if a.action == "restore":
        return vault.restore(a.archive, root, a.sha256)


if __name__ == "__main__":
    os.umask(0o077)
    try:
        print(json.dumps(run(), ensure_ascii=False, indent=2, allow_nan=False))
    except (OSError, KeyError, ValueError, TypeError, ImportError, RuntimeError) as e:
        sys.exit(str(e))
