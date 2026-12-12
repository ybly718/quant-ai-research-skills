"""Local, incremental storage for reviewed evidence. No connection to any cloud."""

from contextlib import contextmanager
import copy
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import tempfile
from zipfile import ZipFile, ZIP_DEFLATED, ZIP_STORED

from accept import digest, require, resolve, verify, verify_record, role, identity
from render import build, paper

REG = ".research/managed.json"
INDEX = ".research/catalog.json"
HISTORY = ".research/events.json"
ASSETS = {
    "source": "原文.pdf",
    "reading": "精读.pdf",
    "data": "核查数据.json",
    "test_input": "核查输入.json",
    "provenance": "来源记录.json",
    "recipe": "核查代码.txt",
}


def encode(data):
    return (json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode("utf-8")


def sha(data):
    return hashlib.sha256(data).hexdigest()


def join(root, name):
    p = Path(name)
    require(
        p.parts
        and not p.is_absolute()
        and ".." not in p.parts
        and str(p) == name
        and "\\" not in name
        and "\x00" not in name,
        "unsafe path " + name,
    )
    require(not root.is_symlink(), "vault must not be a symlink")
    loc = root
    for seg in p.parts:
        loc = loc / seg
        require(not loc.is_symlink(), "symlink in protected path " + str(loc))
    return loc


def read(root, path):
    return json.loads(join(root, path).read_text(encoding="utf-8"))


def checked(root, fast=False):
    manifest = read(root, REG)
    require(
        manifest["schema"] == 1 and {INDEX, HISTORY} <= set(manifest["hashes"]),
        "invalid generated manifest",
    )
    names = [INDEX, HISTORY] if fast else manifest["hashes"]
    for name in names:
        f = join(root, name)
        require(
            f.is_file() and digest(f) == manifest["hashes"][name],
            "managed file missing or changed, preserve edits before update: " + name,
        )
    book = read(root, INDEX)
    events = read(root, HISTORY)
    return book, events, manifest["hashes"]


def event_summary(events, book):
    ids = {r["id"] for r in book["papers"] if role(r) != "candidate"}
    reads = set()
    reuse = set()
    for e in events:
        require(e["id"] in ids and e["purpose"].strip(), "event lacks an admitted source or purpose")
        datetime.fromisoformat(e["date"])
        if e["kind"] == "read":
            require(e["confirmed"] is True and e["id"] not in reads, "unconfirmed or duplicate read")
            reads.add(e["id"])
        else:
            require(
                e["kind"] == "reuse"
                and e["project"].strip()
                and re.fullmatch("[a-f0-9]{64}", e["proof_sha256"]),
                "reuse lacks project or proof",
            )
            key = (e["id"], e["proof_sha256"])
            require(key not in reuse, "duplicate reuse")
            reuse.add(key)
    return dict(
        personally_read=len(reads), reuse_events=len(reuse), papers_reused=len({x[0] for x in reuse})
    )


def stats(book, events):
    counts = {k: sum(role(r) == k for r in book["papers"]) for k in ("candidate", "core", "evidence")}
    active = counts["core"] + counts["evidence"]
    return dict(
        papers=len(book["papers"]),
        tiers=counts,
        retained=active,
        eligible_for_core=sum(
            role(r) != "core" and sum(r["score"]) >= 5 and min(r["score"]) > 0 for r in book["papers"]
        ),
        cards=3 * active,
        hubs=len(book.get("chains", [])),
        **event_summary(events, book),
    )


def links(root, files):
    checked_links = 0
    for name in files:
        if not name.endswith(".md"):
            continue
        text = join(root, name).read_text()
        for target in re.findall(r"\[\[([^\]\n]+)\]\]", text):
            target = target.replace(r"\|", "|").split("|")[0].split("#")[0]
            f = target if target.endswith((".pdf", ".base", ".json", ".txt", ".md")) else target + ".md"
            require(join(root, f).is_file(), "broken link from " + name + " to " + f)
            if name.startswith(("10 论文/", "20 卡片/")) and f.startswith(("10 论文/", "20 卡片/")):

                def pid(s):
                    return Path(s).stem.rsplit("-", 1)[0] if s.startswith("20 卡片/") else Path(s).stem

                require(pid(f) == pid(name), "direct cross-article link " + name)
            checked_links += 1
    return checked_links


def audit(root):
    book, events, manifest = checked(root)
    result = verify(book, root)
    pages = build(book, events)
    for name, s in pages.items():
        require(sha(s.encode()) == manifest.get(name), "view is stale " + name)
    return (
        result
        | stats(book, events)
        | dict(
            files=len(manifest),
            links=links(root, manifest),
            catalog_sha256=manifest[INDEX],
            status="passed",
        )
    )


@contextmanager
def locked(root):
    directory = join(root, ".research")
    directory.mkdir(parents=True, exist_ok=True)
    token = join(root, ".research/write.lock")
    with token.open("x") as f:
        f.write(str(os.getpid()))
    try:
        yield
    finally:
        token.unlink()


def commit(root, book, events, old, inputs, extra=None):
    """All bytes staged before promotion. Previous managed bytes retained until success."""
    event_summary(events, book)
    docs = {k: v.encode("utf-8") for k, v in build(book, events).items()}
    docs[INDEX] = encode(book)
    docs[HISTORY] = encode(events)
    hashes = {name: sha(buf) for name, buf in docs.items()}
    for r in book["papers"]:
        for a in ASSETS:
            if a in r:
                hashes[r[a]["path"]] = r[a]["sha256"]
    require(set(old) <= set(hashes), "this import would remove existing managed files")
    docs[REG] = encode(dict(schema=1, hashes=hashes))
    new = {name: data for name, data in (extra or {}).items()}
    for r in book["papers"]:
        path = "50 我的笔记/" + r["id"] + ".md"
        if not join(root, path).exists():
            new[path] = (
                "# "
                + r["alias"]
                + " · 阅读记录\n\n"
                + paper(r)
                + "\n\n## 我的判断\n\n## 仍需查证\n\n## 复用去向\n"
            ).encode()
    if not join(root, ".obsidian").exists():
        new[".obsidian/app.json"] = encode({"showUnsupportedFiles": True, "alwaysUpdateLinks": False})
    if not join(root, "02 验收记录.md").exists():
        new["02 验收记录.md"] = (
            "# 验收与实测\n\n[[00 首页]]　·　[[90 规范/独立验收标准]]\n\n"
            "按批次登记材料版本、首轮分数、修订原因、复评结果及检索盲测。\n"
        ).encode()
    with tempfile.TemporaryDirectory(prefix="staging-", dir=join(root, ".research")) as work:
        temp = Path(work)
        changed = []
        for name, expected in (
            list(hashes.items()) + [(f, sha(d)) for f, d in new.items()] + [(REG, sha(docs[REG]))]
        ):
            target = join(root, name)
            if target.exists():
                current = digest(target)
                if current == expected:
                    continue
                require(
                    (name in old and old[name] == current)
                    or (name == REG and read(root, REG)["hashes"] == old),
                    "refusing to replace unrelated file or personal edit " + name,
                )
            else:
                require(name not in old, "file removed during import " + name)
            stage = join(temp, "new/" + name)
            stage.parent.mkdir(parents=True, exist_ok=True)
            if name in docs:
                stage.write_bytes(docs[name])
            elif name in new:
                stage.write_bytes(new[name])
            else:
                shutil.copyfile(inputs[name], stage)
            require(digest(stage) == expected, "staged bytes changed " + name)
            changed.append((name, expected, current if target.exists() else None))
        promoted = []
        try:
            for name, expected, before in changed:
                target = join(root, name)
                target.parent.mkdir(parents=True, exist_ok=True)
                oldfile = join(temp, "prior/" + name)
                if before:
                    require(digest(target) == before, "edit during import " + name)
                    oldfile.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(target, oldfile)
                else:
                    require(not target.exists(), "new file conflict " + name)
                os.replace(temp / "new" / name, target)
                promoted.append((target, oldfile, expected))
            _, _, manifest = checked(root)
            count = links(root, manifest)
        except BaseException:
            for target, oldfile, expected in reversed(promoted):
                if target.is_file() and digest(target) == expected:
                    if oldfile.exists():
                        os.replace(oldfile, target)
                    else:
                        target.unlink()
            raise
    return stats(book, events) | dict(changed=len(changed), links=count, files=len(hashes), mode="applied")


def ingest(root, packet, apply=False, revise=()):
    """Merge a partial or full reviewed batch. Omitted papers remain untouched."""
    root = Path(root).absolute()
    require(
        isinstance(packet.get("papers"), list) and packet["papers"] and packet["schema"] == 1,
        "empty or unknown packet",
    )
    if not join(root, REG).exists() and root.exists():
        allowed = {".DS_Store", ".research"}
        require(all(p.name in allowed for p in root.iterdir()), "choose an empty or managed vault")

    @contextmanager
    def mode():
        if apply:
            with locked(root):
                yield
        else:
            yield

    with mode():
        if join(root, REG).exists():
            book, events, old = checked(root)
            verify(book, root)
        else:
            book, events, old = dict(schema=1, papers=[], edges=[], chains=[]), [], {}
        incoming = copy.deepcopy(packet)
        previous = encode(book)
        added = {r["id"]: r for r in book["papers"]}
        inputs = {}
        ids = set()
        revisions = []
        resources = {}
        for r in incoming["papers"]:
            verify_record(r)
            pid = r["id"]
            require(pid not in ids, "duplicate batch ID")
            ids.add(pid)
            for name, label in ASSETS.items():
                if name in r:
                    src = resolve(r[name], None)
                    dest = "40 附件/" + pid + "/" + label
                    inputs[dest] = src
                    r[name] = {"path": dest, "sha256": r[name]["sha256"]}
            for k in ("guide", "audit", "related"):
                r.pop(k, None)
            if pid in added and added[pid] != r:
                prior = added[pid]
                require(pid in revise, "revision requires --revise " + pid)
                require(
                    identity(r) == identity(prior)
                    or (r["url"] == prior["url"] and r["title"] == prior["title"]),
                    "paper ID reassignment",
                )
                require(
                    role(prior) == "candidate"
                    or (role(r) != "candidate" and prior["source"]["sha256"] == r["source"]["sha256"]),
                    "source replacement or demotion",
                )
                require(role(prior) != "core" or role(r) == "core", "core demotion")
                require(
                    "zotero" not in prior or prior["zotero"] == r.get("zotero"),
                    "Zotero binding replacement",
                )
                revisions.append(pid)
                for k in ASSETS:
                    if k in prior and r.get(k) != prior[k]:
                        resources[prior[k]["path"]] = resolve(prior[k], root)
            added[pid] = r
        book["papers"] = list(added.values())
        if "collection" in packet:
            c = packet["collection"]
            require(re.fullmatch("[A-Z0-9]{8}", c) and book.get("collection", c) == c, "collection change")
            book["collection"] = c
        for name, key in [("edges", lambda x: frozenset([x["a"], x["b"]])), ("chains", lambda x: x["id"])]:
            data = {key(v): v for v in book.get(name, [])}
            seen = set()
            for item in incoming.get(name, []):
                label = key(item)
                require(label not in seen, "duplicate " + name)
                seen.add(label)
                if label in data and item != data[label]:
                    require(
                        (label if name == "chains" else "+".join(sorted(label))) in revise,
                        "explicit revision required for " + name,
                    )
                    revisions.append(str(label))
                data[label] = item
            book[name] = list(data.values())
        absolute = copy.deepcopy(book)
        for r in absolute["papers"]:
            for name in ASSETS:
                if name in r:
                    path = r[name]["path"]
                    r[name]["path"] = str(inputs.get(path, join(root, path)))
        result = verify(absolute)
        if not apply:
            return result | dict(mode="dry-run", revisions=revisions)
        extra = {}
        if revisions:
            prefix = ".research/revisions/" + sha(previous)
            extra[prefix + "/catalog.json"] = previous
            for name, path in resources.items():
                extra[prefix + "/" + name] = path.read_bytes()
        return commit(root, book, events, old, inputs, extra)


def event(root, pid, kind, purpose, confirmed=False, project="", proof=None):
    with locked(root):
        book, events, old = checked(root)
        require(
            pid in {r["id"] for r in book["papers"] if role(r) != "candidate"}, "unknown or unreviewed ID"
        )
        e = dict(
            id=pid,
            kind=kind,
            purpose=purpose.strip(),
            date=datetime.now(timezone.utc).isoformat(timespec="seconds"),
        )
        require(e["purpose"] and "\n" not in purpose, "purpose required")
        if kind == "reuse":
            require(
                project.strip()
                and "\n" not in project
                and proof
                and proof.is_file()
                and not proof.is_symlink()
                and proof.stat().st_size > 0,
                "project and actual artifact required",
            )
            e.update(project=project.strip(), proof_sha256=digest(proof), proof_name=proof.name)
            require(e["proof_sha256"] not in old.values(), "generated library file as reuse proof")
        else:
            require(kind == "read" and confirmed, "explicit personal confirmation required")
            e["confirmed"] = True
        if any(
            x["id"] == pid
            and x["kind"] == kind
            and (kind == "read" or x["proof_sha256"] == e["proof_sha256"])
            for x in events
        ):
            return stats(book, events) | dict(mode="unchanged", changed=0)
        return commit(root, book, events + [e], old, {})


def snapshot(root, out):
    require(
        not out.exists() and not out.is_symlink() and not out.resolve().is_relative_to(root.resolve()),
        "new archive outside the vault required",
    )
    out.parent.mkdir(parents=True, exist_ok=True)
    with locked(root):
        audit(root)
        index = {}
        with ZipFile(out, "x", compression=ZIP_DEFLATED, compresslevel=6) as z:
            for f in sorted(root.rglob("*")):
                require(not f.is_symlink(), "symlink in snapshot")
                if not f.is_file():
                    continue
                path = f.relative_to(root).as_posix()
                if (
                    f.name in (".DS_Store", "Thumbs.db")
                    or path.startswith((".obsidian/", ".trash/", ".research/cache/"))
                    or path == ".research/write.lock"
                ):
                    continue
                require(path != "CHECKSUMS.json", "reserved archive path")
                index[path] = digest(f)
                z.write(f, path, compress_type=ZIP_STORED if f.suffix == ".pdf" else ZIP_DEFLATED)
            z.writestr("CHECKSUMS.json", encode(index))
        with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
            restore(out, Path(tmp) / "proof", digest(out))
    return dict(
        archive=str(out), files=len(index), sha256=digest(out), bytes=out.stat().st_size, restore="passed"
    )


def restore(archive, root, expected):
    require(
        not root.exists() and not root.is_symlink() and digest(archive) == expected,
        "archive digest or destination conflict",
    )
    root.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=root.parent) as temp:
        stage = Path(temp) / "restore"
        stage.mkdir()
        with ZipFile(archive) as z:
            index = json.loads(z.read("CHECKSUMS.json"))
            require(
                set(z.namelist()) == set(index) | {"CHECKSUMS.json"}
                and len(z.namelist()) == len(index) + 1,
                "unexpected archive members",
            )
            for name, checksum in index.items():
                require(not name.startswith((".obsidian/", ".trash/")), "no archived plugins or UI state")
                f = join(stage, name)
                f.parent.mkdir(parents=True, exist_ok=True)
                with f.open("xb") as out, z.open(name) as source:
                    shutil.copyfileobj(source, out)
                require(digest(f) == checksum, "restored file mismatch")
        result = audit(stage)
        conf = stage / ".obsidian"
        conf.mkdir()
        (conf / "app.json").write_bytes(encode(dict(showUnsupportedFiles=True, alwaysUpdateLinks=False)))
        require(not root.exists(), "destination conflict")
        stage.rename(root)
    return result
