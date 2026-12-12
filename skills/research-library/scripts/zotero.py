#!/usr/bin/env python3
"""Local Zotero handoff. Read-only audit or generate a reviewed export, never edit SQLite."""

import argparse
from contextlib import closing
from html import unescape
import json
import os
from pathlib import Path
import re
import shutil
import sqlite3
import tempfile
from urllib.parse import unquote, quote, urlencode

from accept import require, digest, normalize, role, resolve, verify
from vault import checked


def link(vault, pid):
    return "obsidian://open?" + urlencode({"vault": vault.name, "file": "10 论文/" + pid}, quote_via=quote)


def check_record(db, directory, r, vault):
    z = r["zotero"]

    def rows(q, *args):
        return db.execute(q, args).fetchall()

    tops = rows(
        """SELECT i.itemID FROM items i JOIN libraries l USING(libraryID)
        WHERE i.key=? AND l.type='user' AND i.itemID NOT IN (SELECT itemID FROM deletedItems)""",
        z["item"],
    )
    require(len(tops) == 1, "missing live personal item")
    num = tops[0][0]
    memberships = rows(
        """SELECT key FROM collections JOIN collectionItems USING(collectionID) WHERE itemID=?""", num
    )
    require((z["collection"],) in memberships, "collection mismatch")
    vals = dict(
        rows(
            """SELECT fieldName,value FROM itemData JOIN fields USING(fieldID)
                       JOIN itemDataValues USING(valueID) WHERE itemID=?""",
            num,
        )
    )
    require(
        normalize(vals["title"]) == normalize(r["title"]) and str(r["year"]) in vals["date"],
        "metadata mismatch",
    )
    if r.get("doi"):
        require(normalize(vals["DOI"]) == normalize(r["doi"]), "DOI mismatch")
    people = rows(
        """SELECT firstName,lastName FROM creators JOIN itemCreators USING(creatorID)
                     JOIN creatorTypes USING(creatorTypeID) WHERE itemID=? AND creatorType='author'
                     ORDER BY orderIndex""",
        num,
    )
    require(
        [normalize((f or "") + " " + l) for f, l in people] == [normalize(x) for x in r["authors"]],
        "author mismatch",
    )
    attachments = rows(
        """SELECT a.path FROM items i JOIN itemAttachments a USING(itemID)
      WHERE a.parentItemID=? AND i.key=? AND a.contentType='application/pdf'
      AND i.itemID NOT IN (SELECT itemID FROM deletedItems)""",
        num,
        z["pdf"],
    )
    require(len(attachments) == 1 and attachments[0][0].startswith("storage:"), "missing stored PDF")
    name = attachments[0][0].removeprefix("storage:")
    require(Path(name).name == name and name not in ("", ".", ".."), "unsafe attachment path")
    pdf = directory / "storage" / z["pdf"] / name
    require(
        pdf.resolve().is_relative_to(directory.resolve())
        and not pdf.is_symlink()
        and digest(pdf) == r["source"]["sha256"] == z["sha256"],
        "different PDF",
    )
    notes = rows(
        """SELECT note FROM items i JOIN itemNotes n USING(itemID)
      WHERE parentItemID=? AND i.key=? AND i.itemID NOT IN (SELECT itemID FROM deletedItems)""",
        num,
        z["note"],
    )
    require(
        len(notes) == 1 and unquote(link(vault, r["id"])) in unquote(unescape(notes[0][0])),
        "missing backlink in child note",
    )
    return dict(
        id=r["id"],
        item=z["item"],
        collection=z["collection"],
        pdf=z["pdf"],
        note=z["note"],
        original_sha256=digest(pdf),
        bytes=pdf.stat().st_size,
    )


def audit(book, vault, directory):
    f = directory / "zotero.sqlite"
    require(
        f.is_file() and not f.is_symlink(),
        "choose a local data directory or backup containing zotero.sqlite",
    )
    report = []
    missing = []
    with closing(sqlite3.connect(f.resolve().as_uri() + "?mode=ro", uri=True, timeout=2)) as conn:
        conn.execute("PRAGMA query_only=ON")
        conn.execute("BEGIN")
        for r in book["papers"]:
            if role(r) == "candidate":
                continue
            if "zotero" not in r:
                missing.append(r["id"])
                continue
            try:
                report.append(check_record(conn, directory, r, vault))
            except (ValueError, KeyError, OSError) as e:
                raise ValueError(r["id"] + " " + str(e)) from e
    return dict(verified=len(report), unbound=missing, records=report)


def field(text):
    return re.sub(r"[\r\n\t]+", " ", str(text)).strip()


def export(book, vault, target):
    """A private hand-off folder per unbound paper. No network and no direct writes to Zotero."""
    items = [r for r in book["papers"] if role(r) != "candidate" and "zotero" not in r]
    if not items:
        return dict(exported=[], status="already-linked")
    require(
        not target.exists()
        and not target.is_symlink()
        and not target.resolve().is_relative_to(vault.resolve()),
        "export to a new private folder outside the vault",
    )
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent) as temp:
        d = Path(temp) / "export"
        d.mkdir()
        for r in items:
            out = d / r["id"]
            out.mkdir()
            location = target / r["id"] / "original.pdf"
            src = resolve(r["source"], vault)
            shutil.copyfile(src, out / location.name)
            require(digest(out / location.name) == r["source"]["sha256"], "different copy")
            data = {
                "type": "article",
                "id": r["id"],
                "title": r["title"],
                "URL": r["url"],
                "issued": {"date-parts": [[r["year"]]]},
                "author": [{"literal": a} for a in r["authors"]],
                "note": r["version"] + " | " + r["id"] + " | " + r["source"]["sha256"],
            }
            if r.get("doi"):
                data["DOI"] = r["doi"]
            (out / "citation.json").write_text(json.dumps([data], ensure_ascii=False, indent=2) + "\n")
            loc = "、".join("p." + str(a["page"]) + " " + field(a["label"]) for a in r["anchors"])
            (out / "backlink.txt").write_text(
                "\n".join((r["id"] + " " + r["alias"], r["question"], r["use"], loc, link(vault, r["id"])))
                + "\n"
            )
        require(not target.exists(), "export conflict")
        d.rename(target)
    return dict(exported=[r["id"] for r in items], status="prepared-only")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=["audit", "export"])
    p.add_argument("vault", type=Path)
    p.add_argument("directory", type=Path)
    a = p.parse_args()
    v = a.vault.expanduser().absolute()
    b, _, _ = checked(v)
    verify(b, v)
    out = (audit if a.action == "audit" else export)(b, v, a.directory.expanduser().absolute())
    print(json.dumps(out, ensure_ascii=False, indent=2))
    if out.get("unbound"):
        raise SystemExit(2)


if __name__ == "__main__":
    os.umask(0o077)
    main()
