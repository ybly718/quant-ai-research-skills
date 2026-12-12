"""Portable Obsidian notes. Pure rendering, no evaluation or app access."""

import json
from collections import defaultdict
from pathlib import Path
from urllib.parse import quote
from itertools import combinations
from accept import role
from retrieve import FAMILIES, card_id

TIERS = {"candidate": "候选", "core": "核心精读", "evidence": "专项证据"}
MANUAL = "90 规范/独立验收标准"
GUIDE = "90 规范/使用说明"
ORIGINS = "90 规范/设计依据"


def header(**fields):
    return (
        "---\n"
        + "\n".join(
            f"{key}: " + json.dumps(v, ensure_ascii=False, allow_nan=False) for key, v in fields.items()
        )
        + "\n---\n\n"
    )


def esc(s):
    return str(s).replace("\n", " ").replace("|", "／").replace("[[", "［［").replace("]]", "］］").strip()


def wiki(target, title):
    return "[[" + target + "|" + esc(title) + "]]"


def paper(r):
    return wiki("10 论文/" + r["id"], r["alias"])


def hub(h):
    return wiki("30 方法/" + h["id"], h["name"])


def card(r, group, title=None):
    return wiki("20 卡片/" + card_id(r["id"], group), title or FAMILIES[group])


def measure(x):
    return str(x["value"]) + " " + x["unit"]


def source_link(r, page):
    label = "PDF 第 " + str(page) + " 页"
    s = wiki(r["source"]["path"] + "#page=" + str(page), label)
    if "zotero" in r:
        s += (
            " · [Zotero 定位](zotero://open-pdf/library/items/"
            + r["zotero"]["pdf"]
            + "?page="
            + str(page)
            + ")"
        )
    return s


def table(head, rows):
    return (
        "| "
        + " | ".join(head)
        + " |\n| "
        + " | ".join("---" for _ in head)
        + " |\n"
        + "\n".join("| " + " | ".join(str(x).replace("|", r"\|") for x in row) + " |" for row in rows)
    )


def fields(r, events):
    a, b, c = r["score"]
    return dict(
        id=r["id"],
        简称=r["alias"],
        题名=r["title"],
        年份=r["year"],
        专题=r["topic"],
        方法=r["method"],
        层级=TIERS[role(r)],
        相关性=a,
        信息增量=b,
        可验证性=c,
        选读分=a + b + c,
        复核分=sum(r["review"]["scores"]) if "review" in r else None,
        本人已读=any(e["kind"] == "read" for e in events),
        复用次数=sum(e["kind"] == "reuse" for e in events),
        Zotero=r.get("zotero", {}).get("item", ""),
        aliases=[r["alias"], r["title"]],
    )


def note(r, hubs, events):
    attrs = fields(r, events)
    pid = r["id"]
    keep = role(r) != "candidate"
    links = ["[[00 首页]]", wiki("50 我的笔记/" + pid, "写个人笔记")]
    if keep and r.get("zotero"):
        links.append("[Zotero 条目](zotero://select/library/items/" + r["zotero"]["item"] + ")")
    if keep:
        links.append(wiki(r["source"]["path"], "原文 PDF"))
        if "reading" in r:
            links.append(wiki(r["reading"]["path"], "完整精读 · " + str(r["reading_pages"]) + " 页"))
    meta = [f"**{attrs['层级']}**　{r['year']}　{r['version']}", r["title"]]
    if keep:
        meta.append("、".join(r["authors"]))
    meta.append(
        "[来源](" + quote(r["url"], safe=":/?=&+%#@-._~") + ")" + ("　" + r["identifier"] if keep else "")
    )
    front = header(**attrs) + "# " + r["alias"] + "\n\n" + " · ".join(links) + "\n\n" + "\n\n".join(meta)
    badge = " + ".join(str(x) for x in r["score"])
    rule = f"选读分 **{sum(r['score'])}/6**（{badge}）。" + r["reason"]
    para = [front, "## 为什么读", r["question"], rule]
    if keep:
        para.extend(["## 三张证据卡", " · ".join(card(r, f) for f in FAMILIES)])
        for a in r["anchors"]:
            text = ("**方法**　" if a["kind"] == "method" else "**作者结果**　") + a["claim"]
            para.append(text + "　" + source_link(r, a["page"]))
        para += ["**本地核查**　" + r["observed"], "**建议用途**　" + r["use"]]
    else:
        para += ["> [!note] 待核实\n> 这里只记录筛选依据。检索和研究引用会跳过候选条目。"]
    para += [
        "## 适用范围",
        table(
            ["检查项", "核对口径"],
            [
                (key, esc(r[k]))
                for key, k in [
                    ("时点与任务", "context"),
                    ("输入和条件", "inputs"),
                    ("比较对象", "baseline"),
                    ("限制", "risk"),
                ]
            ],
        ),
    ]
    if hubs:
        para += ["## 从研究问题继续", " · ".join(hub(h) for h in hubs)]
    para += ["## 下一步", r["next"] if keep else r["check"]]
    if keep:
        v = r["review"]
        para += [
            "## 验收记录",
            f"内容复核 **{sum(v['scores'])}/10**　"
            + " · ".join(map(str, v["scores"]))
            + "　"
            + wiki(MANUAL, "复核口径"),
            v["evidence"],
            f"原文 SHA-256　`{r['source']['sha256']}`",
        ]
        if r.get("provenance"):
            para += [wiki(r["provenance"]["path"], "来源与执行记录")]
        if r.get("commit"):
            para += ["实现版本　`" + r["commit"] + "`"]
    if events:
        para += ["## 本人阅读与复用记录"]
        for e in events:
            row = (
                e["date"]
                + "　"
                + ("本人确认已读" if e["kind"] == "read" else "实际复用")
                + "　"
                + esc(e["purpose"])
            )
            if e["kind"] == "reuse":
                row += "　" + esc(e["project"]) + "　`" + e["proof_sha256"] + "`"
            para.append(row)
    return "\n\n".join(para) + "\n"


def evidence_card(r, group, hubs):
    label = FAMILIES[group]
    out = [
        header(来源编号=r["id"], 类型=label, 专题=r["topic"], 年份=r["year"])
        + "# "
        + r["alias"]
        + " · "
        + label,
        paper(r) + "　/　" + " · ".join(card(r, f) for f in FAMILIES if f != group),
    ]
    if group == "check":
        out += [
            "## 检查对象",
            r["test_source"],
            "## 观察",
            r["observed"],
            table(
                ["量", "实测值及单位", "JSON Pointer"],
                [(esc(x["name"]), esc(measure(x)), "`" + esc(x["pointer"]) + "`") for x in r["measures"]],
            ),
            wiki(r["data"]["path"], "原始数值")
            + (" · " + wiki(r["test_input"]["path"], "输入或实验约定") if r.get("test_input") else ""),
            "数据 SHA-256　`" + r["data"]["sha256"] + "`",
            "## 下一次可证伪检查",
            r["next"],
        ]
        if r.get("recipe"):
            out += [wiki(r["recipe"]["path"], "核查代码原件（只读文本）")]
        if r.get("commit"):
            out += ["实现版本　`" + r["commit"] + "`"]
    else:
        out += [
            "## " + ("研究问题" if group == "method" else "比较范围"),
            r["question"] if group == "method" else r["comparison"]["scope"],
        ]
        for a in r["anchors"]:
            if a["kind"] != group:
                continue
            out += [
                a["claim"],
                "> " + a["quote"].replace("\n", "\n> "),
                a["label"] + "　" + source_link(r, a["page"]),
            ]
        if group == "result":
            c = r["comparison"]
            out += [
                table(
                    ["同表对象", esc(c["metric"]) + "（" + esc(c["unit"]) + "）"],
                    [(esc(c[x]), esc(c[y])) for x, y in [("arm", "value"), ("baseline", "reference")]],
                ),
                "**对照原文**",
                "> " + c["reference_quote"].replace("\n", "\n> "),
                "**解释边界**　" + r["risk"],
            ]
        else:
            out += [
                "## 何时可用",
                r["context"],
                r["inputs"],
                "**迁移建议**　" + r["use"],
                "**失效条件**　" + r["risk"],
            ]
    if hubs:
        out += ["## 关联问题", " · ".join(hub(h) for h in hubs)]
    return "\n\n".join(out) + "\n"


def hub_note(h, lookup, edges):
    out = [
        header(编号=h["id"], 类型="方法枢纽", 来源数=len(h["path"])) + "# " + h["name"],
        "[[00 首页]]",
        h["question"],
        "## 综合判断",
        h["synthesis"],
        "## 按证据核对",
    ]
    for j, pid in enumerate(h["path"], 1):
        r = lookup[pid]
        out += [
            f"### {j}　" + paper(r),
            card(r, "method") + "　" + next(a["claim"] for a in r["anchors"] if a["kind"] == "method"),
            card(r, "result") + "　" + next(a["claim"] for a in r["anchors"] if a["kind"] == "result"),
            card(r, "check") + "　" + r["observed"],
        ]
    out += ["## 为什么放在一起", "以下关系是研究者的综合判断。每篇文章的原始主张见对应卡片。"]
    for a, b in combinations(h["path"], 2):
        edge = edges.get(frozenset((a, b)))
        if edge:
            out += [
                f"- **{edge['relation']}**　"
                + paper(lookup[edge["a"]])
                + " 与 "
                + paper(lookup[edge["b"]])
                + "　"
                + edge["reason"]
            ]
    out += ["## 适用边界", h["limits"], "## 最小对照实验", h["action"]]
    return "\n\n".join(out) + "\n"


def base():
    # Native Bases YAML. No Dataview plugin is needed.
    s = """filters:
  and:
    - file.inFolder("10 论文")
views:
"""
    for label, term in [
        ("保留论文", '层级 != "候选"'),
        ("精读排队", '层级 == "专项证据" && 选读分 >= 5'),
        ("候选待查", '层级 == "候选"'),
        ("未读", "本人已读 == false"),
        ("已复用", "复用次数 > 0"),
        ("全部条目", ""),
    ]:
        s += "  - type: table\n    name: " + label + "\n"
        if term:
            s += "    filters:\n      and:\n        - " + term + "\n"
        s += "    order:\n" + "".join(
            "      - " + k + "\n"
            for k in (
                "file.name",
                "简称",
                "层级",
                "专题",
                "年份",
                "选读分",
                "复核分",
                "本人已读",
                "复用次数",
            )
        )
        s += "    sort:\n      - property: 选读分\n        direction: DESC\n"
    return s


def build(book, events):
    recs = book["papers"]
    lookup = {r["id"]: r for r in recs}
    chains = book.get("chains", [])
    for_event = defaultdict(list)
    for e in events:
        for_event[e["id"]].append(e)
    pages = {}
    by_paper = defaultdict(list)
    by_role = defaultdict(list)
    edges = {frozenset((e["a"], e["b"])): e for e in book["edges"]}
    for h in chains:
        pages["30 方法/" + h["id"] + ".md"] = hub_note(h, lookup, edges)
        for pid in h["path"]:
            by_paper[pid].append(h)
    for pid, r in lookup.items():
        pages["10 论文/" + pid + ".md"] = note(r, by_paper[pid], for_event[pid])
        by_role[role(r)].append(r)
        if role(r) != "candidate":
            for family in FAMILIES:
                pages["20 卡片/" + card_id(pid, family) + ".md"] = evidence_card(r, family, by_paper[pid])
    core, evidence, candidates = (by_role[k] for k in ("core", "evidence", "candidate"))
    reads = len({e["id"] for e in events if e["kind"] == "read"})
    reuse = sum(e["kind"] == "reuse" for e in events)
    pages["论文总表.base"] = base()
    home = [
        "# 量化与 AI 论文知识库",
        f"**{len(recs)}** 条目录　/　**{len(core)}** 篇核心精读　/　**{len(evidence)}** 篇专项证据　/　**{len(candidates)}** 篇候选",
        f"本人确认已读 **{reads}** 篇　·　有产物的复用 **{reuse}** 次　·　可检索证据卡 **{3*(len(core)+len(evidence))}** 张",
        "[[论文总表.base|筛选与排序]]　·　[[01 全部论文|全部目录]]　·　"
        + wiki(GUIDE, "使用说明")
        + "　·　"
        + wiki(MANUAL, "独立验收标准")
        + "　·　"
        + wiki(ORIGINS, "设计依据")
        + "　·　[[02 验收记录|验收与实测]]",
    ]
    if book.get("collection"):
        home += [
            "[在 Zotero 中查看保留文献](zotero://select/library/collections/" + book["collection"] + ")"
        ]
    if chains:
        home += [
            "## 带着问题找证据",
            table(["研究问题", "可以先做的检查"], [(hub(h), esc(h["action"])) for h in chains]),
        ]
    if core:
        home += [
            "## 已有完整精读",
            table(
                ["论文", "值得复用的部分", "材料"],
                [(paper(r), esc(r["use"]), wiki(r["reading"]["path"], "精读 PDF")) for r in core],
            ),
        ]
    eligible = [r for r in evidence if sum(r["score"]) >= 5]
    if eligible:
        home += ["## 可以继续精读的专项证据", "先按选读分降序，同分按编号。进入精读前再核对当前课题。"]
        for r in sorted(eligible, key=lambda r: (-sum(r["score"]), r["id"]))[:3]:
            home += [paper(r) + f"　**{sum(r['score'])}/6**　" + r["next"]]
    home += [
        "## 记录原则",
        "精读成品只证明材料齐备。本人阅读需要本人确认，复用计数需要项目和真实产物。请将想法写到每条论文页的「写个人笔记」。",
    ]
    pages["00 首页.md"] = "\n\n".join(home) + "\n"
    overview = ["# 全部论文", "[[00 首页]]　·　[[论文总表.base|交互筛选]]"]
    for tier in ("core", "evidence", "candidate"):
        group = by_role[tier]
        if not group:
            continue
        overview += [
            "## " + TIERS[tier] + " · " + str(len(group)),
            table(
                ["论文", "年份", "分值", "研究问题", "保留理由或缺口"],
                [
                    (paper(r), r["year"], str(sum(r["score"])) + "/6", esc(r["question"]), esc(r["reason"]))
                    for r in sorted(group, key=lambda r: (-sum(r["score"]), r["id"]))
                ],
            ),
        ]
    pages["01 全部论文.md"] = "\n\n".join(overview) + "\n"
    for name, fn in ((GUIDE, "usage"), (MANUAL, "acceptance"), (ORIGINS, "upstreams")):
        pages[name + ".md"] = (
            "[[00 首页]]\n\n"
            + (Path(__file__).resolve().parent.parent / "references" / (fn + ".md")).read_text()
        )
    return pages
