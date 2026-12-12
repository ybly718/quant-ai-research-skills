#!/usr/bin/env python3
"""Read-only admission check. It has no dependency on the renderer or search index."""

import argparse
from collections import Counter
import hashlib
import json
import math
from pathlib import Path
import re
import unicodedata
from urllib.parse import urlsplit


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(path):
    with path.open("rb") as fh:
        return hashlib.file_digest(fh, "sha256").hexdigest()


def words(obj, fields):
    for field in fields.split():
        value = obj.get(field)
        require(
            isinstance(value, str)
            and value.strip()
            and value.strip().lower()
            not in {"todo", "tbd", "unknown", "待补", "待查", "占位", "无", "n/a", "-"},
            "missing " + field,
        )


def normalize(s):
    return " ".join(unicodedata.normalize("NFKC", s).replace("−", "-").split()).casefold()


def letters(s):
    return "".join(c for c in normalize(s) if c.isalnum())


def pointer(data, path):
    require(path.startswith("/"), "JSON pointer must start with /")
    for key in path[1:].split("/"):
        key = key.replace("~1", "/").replace("~0", "~")
        if isinstance(data, list):
            require(re.fullmatch("0|[1-9][0-9]*", key), "bad array index")
            data = data[int(key)]
        else:
            require(isinstance(data, dict), "pointer crossed scalar")
            data = data[key]
    return data


def resolve(asset, root):
    p = Path(asset["path"])
    if root is not None:
        require(not p.is_absolute() and ".." not in p.parts, "asset must be vault relative")
        p = root / p
        require(p.resolve().is_relative_to(root.resolve()), "asset escaped vault")
    else:
        require(p.is_absolute(), "provide absolute paths for incoming assets")
    require(not p.is_symlink() and p.is_file() and p.stat().st_size, "missing or unsafe asset " + str(p))
    require(digest(p) == asset["sha256"], "asset digest changed " + p.name)
    return p


def role(r):
    if r["access"] == "candidate":
        return "candidate"
    score = sum(r["score"])
    require(min(r["score"]) >= 1 and score >= 4, "insufficient value for retained paper")
    if r["access"] == "complete":
        require(score >= 5, "insufficient score for core")
        return "core"
    require(r["access"] == "source", "invalid access level")
    return "evidence"


def review_fingerprint(r):
    """Bind the reviewed claims and underlying material, independent of location."""
    fields = "id title alias authors identifier version year context question inputs baseline method risk anchors comparison use next test_source observed measures commit score reason check access origin url doi".split()
    content = {k: r.get(k) for k in fields}
    for k in ("source", "reading", "data", "test_input", "provenance", "recipe"):
        content[k] = r.get(k, {}).get("sha256")
    return hashlib.sha256(
        json.dumps(content, ensure_ascii=False, sort_keys=True, allow_nan=False).encode()
    ).hexdigest()


def check_review(r):
    v = r.get("review", {})
    words(v, "reviewer producer evidence decision")
    require(normalize(v["reviewer"]) != normalize(v["producer"]), "self review")
    require(v.get("critical") is False and v["decision"] == "pass", "review unresolved")
    a = v.get("scores", [])
    require(
        len(a) == 5
        and all(type(x) is int and 1 <= x <= 2 for x in a)
        and sum(a) >= 9
        and a[0] == a[1] == a[3] == 2,
        "content review below threshold",
    )
    require(v.get("fingerprint") == review_fingerprint(r), "review is stale")


def verify_record(r, root=None, pixels=True, reviewed=True):
    words(r, "id title alias version url topic method question risk check reason inputs baseline context")
    require(re.fullmatch("[A-Z][A-Z0-9_-]{1,35}", r["id"]), "invalid stable ID")
    require(
        urlsplit(r["url"]).scheme in ("https", "http") and urlsplit(r["url"]).hostname, "invalid source URL"
    )
    require(type(r["year"]) is int and 1000 <= r["year"] <= 9999, "bad year")
    require(
        len(r["score"]) == 3 and all(type(n) is int and 0 <= n <= 2 for n in r["score"]), "invalid score"
    )
    tier = role(r)
    if tier == "candidate":
        require(
            not any(
                k in r
                for k in (
                    "zotero",
                    "review",
                    "reading",
                    "anchors",
                    "measures",
                    "source",
                    "data",
                    "test_input",
                    "provenance",
                    "recipe",
                )
            ),
            "keep unreviewed material in staging, outside the candidate index",
        )
        return tier
    import fitz

    words(r, "identifier use observed next test_source")
    require(
        isinstance(r.get("authors"), list)
        and r["authors"]
        and all(isinstance(x, str) and x.strip() for x in r["authors"]),
        "missing authors",
    )
    if r.get("commit"):
        require(re.fullmatch("[0-9a-f]{40}", r["commit"]), "bad commit")
    if "zotero" in r:
        z = r["zotero"]
        require(
            all(re.fullmatch("[A-Z0-9]{8}", z[k]) for k in ("item", "pdf", "note", "collection"))
            and z["sha256"] == r["source"]["sha256"],
            "invalid Zotero binding",
        )
    if "test_input" in r:
        resolve(r["test_input"], root)
    if "recipe" in r:
        resolve(r["recipe"], root)
    if "provenance" in r:
        raw_source = json.loads(resolve(r["provenance"], root).read_text(encoding="utf-8"))
        if "recipe" in r and raw_source.get("script_sha256"):
            require(raw_source["script_sha256"] == r["recipe"]["sha256"], "recipe mismatch")
        if "origin" in r:
            doc = r["origin"]
            require(
                doc.get("sha256") == r["source"]["sha256"]
                and doc.get("pages") == r["pages"]
                and any(all(x.get(k) == v for k, v in doc.items()) for x in raw_source["sources"]),
                "source receipt mismatch",
            )
    c = r["comparison"]
    words(c, "scope metric unit arm value baseline reference")
    require(normalize(c["arm"]) != normalize(c["baseline"]), "identical comparison arms")
    require(len({normalize(r[k]) for k in ("use", "observed", "next", "risk")}) == 4, "repeated synthesis")
    with fitz.open(resolve(r["source"], root)) as pdf:
        require(len(pdf) == r["pages"] and len(pdf) > 0, "page count")
        first = letters(pdf[0].get_text())
        require(letters(r["title"]) in first, "title does not match first page")
        require(all(letters(author) in first for author in r["authors"]), "author not on first page")
        require(
            {a["kind"] for a in r["anchors"]} == {"method", "result"}
            and sum(a["kind"] == "result" for a in r["anchors"]) == 1,
            "need method extracts and one primary result",
        )
        seen = set()
        for a in r["anchors"]:
            words(a, "kind label quote claim")
            i = a["page"]
            require(type(i) is int and 1 <= i <= len(pdf), "physical page out of bounds")
            excerpt = normalize(a["quote"])
            require(len(excerpt) >= 9 and excerpt not in seen, "empty or duplicated extract")
            seen.add(excerpt)
            t = normalize(pdf[i - 1].get_text())
            require(excerpt in t, "extract absent from page " + str(i))
            if a["kind"] == "result":
                words(c, "reference_quote")
                require(
                    len(normalize(c["reference_quote"])) >= 3 and normalize(c["reference_quote"]) in t,
                    "comparison extract not found",
                )
            if a["kind"] == "result" and c["unit"] != "定性":
                for field in ("value", "reference"):
                    value = normalize(c[field])
                    require(
                        re.fullmatch(r"[-+]?\d+(\.\d+)?", value) and math.isfinite(float(value)),
                        "invalid value",
                    )
                    require(
                        re.search(
                            r"(?<![\d.+-])" + re.escape(value) + r"(?![\d.])",
                            excerpt if field == "value" else normalize(c["reference_quote"]),
                        ),
                        "result number absent or wrong sign " + field,
                    )
        if tier == "core":
            with fitz.open(resolve(r["reading"], root)) as study:
                require(len(study) == r["reading_pages"] and len(study) > len(pdf), "reading length")
                front = " ".join(study[i].get_text() for i in range(len(study) - len(pdf)))
                require(
                    "译文" in front
                    and ("代码" in front or "数学" in front)
                    and ("方法" in front or "实验" in front),
                    "incomplete study sections",
                )
                if pixels:
                    for i, page in enumerate(pdf):
                        copy = study[len(study) - len(pdf) + i]
                        require(
                            copy.rect == page.rect and copy.get_pixmap().digest == page.get_pixmap().digest,
                            "reading appendix mismatch on page " + str(i + 1),
                        )
    raw = json.loads(resolve(r["data"], root).read_text(encoding="utf-8"))
    require(
        raw.get("success", True) is True
        and raw.get("exit_code", 0) == 0
        and raw.get("pass", True) is True
        and raw.get("status", "passed") not in ("failed", "error"),
        "failed run as proof",
    )
    require(len(r["measures"]) > 0, "no local measurements")
    ptrs = set()
    for m in r["measures"]:
        words(m, "name unit pointer")
        require(m["pointer"] not in ptrs, "duplicate measurement")
        ptrs.add(m["pointer"])
        actual = pointer(raw, m["pointer"])
        require(
            type(actual) in (int, float)
            and math.isfinite(actual)
            and type(m["value"]) in (int, float)
            and actual == m["value"],
            "measurement mismatch at " + m["pointer"],
        )
    if reviewed:
        check_review(r)
    return tier


def identity(r):
    s = normalize(r.get("identifier", r["url"])).rstrip("/")
    s = re.sub(r"^(?:https?://(?:dx\.)?doi.org/|doi:)\s*", "", s)
    s = re.sub(r"^(?:https?://(?:www\.)?arxiv.org/(?:abs|pdf)/|arxiv:)\s*", "", s)
    return re.sub(r"^(\d{4}\.\d{4,5})(?:v\d+)?(?:\.pdf)?$", r"\1", s)


def verify(book, root=None, pixels=True, reviewed=True):
    require(book["schema"] == 1 and book["papers"], "empty or unknown library")
    seen, ids, tiers = set(), set(), Counter()
    evidence, bindings = set(), set()
    for r in book["papers"]:
        pid = r.get("id", "?")
        try:
            tier = verify_record(r, root, pixels, reviewed)
            sig = {("identity", identity(r)), ("title", letters(r["title"]))}
            if tier != "candidate":
                sig.add(("sha256", r["source"]["sha256"]))
                evidence.add(pid)
                if "zotero" in r:
                    keys = {r["zotero"][k] for k in ("item", "pdf", "note")}
                    require(len(keys) == 3 and not keys.intersection(bindings), "duplicate Zotero item key")
                    bindings.update(keys)
            require(pid not in ids and not seen.intersection(sig), "duplicate identity or source")
            seen.update(sig)
            ids.add(pid)
            tiers[tier] += 1
        except (ValueError, TypeError, KeyError, IndexError, OSError, RuntimeError) as exc:
            raise ValueError(pid + " — " + str(exc)) from exc
    for r in book["papers"]:
        require(set(r.get("related", [])) <= ids - {r["id"]}, "unknown or self link " + r["id"])
    pairs = set()
    for edge in book["edges"]:
        words(edge, "a b relation reason")
        pair = frozenset([edge["a"], edge["b"]])
        require(
            len(pair) == 2 and pair <= evidence and pair not in pairs, "duplicate or unsupported relation"
        )
        pairs.add(pair)
    hub_ids = set()
    explained = set()
    for chain in book.get("chains", []):
        words(chain, "name question synthesis limits action")
        require(
            re.fullmatch("[A-Z][A-Z0-9_-]{1,35}", chain["id"]) and chain["id"] not in hub_ids,
            "invalid hub ID",
        )
        hub_ids.add(chain["id"])
        require(
            len(set(chain["path"])) == len(chain["path"]) >= 2 and set(chain["path"]) <= evidence,
            "invalid chain",
        )
        explained.update(pair for pair in pairs if pair <= set(chain["path"]))
        for a, b in zip(chain["path"], chain["path"][1:]):
            require(frozenset((a, b)) in pairs, "missing chain argument " + a + " / " + b)
    require(pairs <= explained, "cross-paper relation without a shared hub")
    return dict(
        papers=len(ids),
        tiers=dict(tiers),
        retained=len(evidence),
        reviewed=len(evidence) if reviewed else 0,
        zotero_bindings=len(bindings) // 3,
        pdf_pages=sum(r.get("pages", 0) for r in book["papers"] if r["id"] in evidence),
        anchors=sum(len(r.get("anchors", [])) for r in book["papers"] if r["id"] in evidence),
        measurements=sum(len(r.get("measures", [])) for r in book["papers"] if r["id"] in evidence),
        edges=len(pairs),
        chains=len(book.get("chains", [])),
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("path", type=Path, help="Reviewed input JSON or existing vault")
    p.add_argument(
        "--preflight", action="store_true", help="Before independent review. Never admits a paper."
    )
    a = p.parse_args()
    root = a.path if a.path.is_dir() else None
    book = json.loads(((root / ".research/catalog.json") if root else a.path).read_text(encoding="utf-8"))
    print(json.dumps(verify(book, root, reviewed=not a.preflight), ensure_ascii=False, indent=2))
