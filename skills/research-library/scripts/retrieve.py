"""Local card retrieval. Every hit carries a paper location or an observed JSON pointer."""

from pathlib import Path
import json, re, math, os, hashlib
from collections import Counter
from accept import normalize, require, digest, role

FAMILIES = {"method": "机制", "result": "论文结果", "check": "本地核查"}
REVISION = "86741b4e3f5cb7765a600d3a3d55a0f6a6cb443d"
MODEL = "sentence-transformers--paraphrase-multilingual-MiniLM-L12-v2"


def card_id(pid, kind):
    return pid + "-" + FAMILIES[kind]


def comparison(r):
    c = r["comparison"]
    unit = "%" if c["unit"] == "%" else ""
    return (
        f"{c['scope']}，{c['metric']}（{c['unit']}）。"
        f"{c['arm']} {c['value']}{unit} 对 {c['baseline']} {c['reference']}{unit}。"
    )


def cards(book):
    for r in book["papers"]:
        if role(r) == "candidate":
            continue
        for family in FAMILIES:
            ref = [a for a in r["anchors"] if a["kind"] == family]
            if family == "check":
                summary = (
                    r["test_source"]
                    + "。"
                    + r["observed"]
                    + " "
                    + " / ".join(
                        m["name"] + " " + format(m["value"], ".8g") + " " + m["unit"] for m in r["measures"]
                    )
                )
                citations = [
                    dict(
                        file=r["data"]["path"],
                        sha256=r["data"]["sha256"],
                        pointer=m["pointer"],
                        name=m["name"],
                        value=m["value"],
                        unit=m["unit"],
                    )
                    for m in r["measures"]
                ]
            else:
                summary = " ".join(x["claim"] for x in ref)
                if family == "result":
                    summary += " " + comparison(r)
                citations = [
                    dict(
                        file=r["source"]["path"],
                        sha256=r["source"]["sha256"],
                        page=x["page"],
                        label=x["label"],
                        quote=x["quote"],
                        claim=x["claim"],
                    )
                    for x in ref
                ]
                if family == "result":
                    citations[0]["reference_quote"] = r["comparison"]["reference_quote"]
            label = r["alias"] + " " + FAMILIES[family]
            lextra = " ".join(x["label"] for x in ref)
            if family == "method":
                lextra += " " + " ".join(r[k] for k in ("method", "question", "use", "context"))
            if family == "check":
                lextra += " " + r["use"]
            yield dict(
                id=r["id"] + ":" + family,
                kind=family,
                paper=r["id"],
                title=r["title"],
                alias=r["alias"],
                version=r["version"],
                context=r["context"],
                inputs=r["inputs"],
                text=summary,
                content=label + " " + summary + " " + lextra,
                refs=citations,
                card="20 卡片/" + card_id(r["id"], family) + ".md",
            )


def terms(text):
    # Related expressions improve browsing only. Numeric scopes and proof
    # validation still use unexpanded evidence.
    topics = {
        "position_groups": (
            "赢家",
            "输家",
            "多头组",
            "空头组",
            "正负做多",
            "中位数分组",
            "多空分组",
            "winners",
            "losers",
        ),
        "sign_inversion": ("乘了负一", "乘以负一", "取相反数", "反号", "负相关", "翻转符号"),
        "new_feature_gain": ("特征增量", "特征的增量", "条件增量", "新特征", "featureboost", "新增特征"),
        "cross_section": ("截面", "横截面", "cross-sectional"),
        "stock_order": ("置换", "换序", "顺序", "重排", "打乱", "permutation"),
        "train_holdout": ("留出", "样本外", "out-of-sample"),
        "drawdown": ("最大回撤", "回撤幅度", "max drawdown", "mdd"),
        "close_price": ("收盘价", "收市价", "收盘价格", "close price"),
        "correlation": ("相关性", "相关系数", "correlation"),
        "book_depth": ("限价订单簿", "盘口", "订单簿", "order book"),
        "stock_pool": ("股票池", "股票范围", "股票集合", "选股范围"),
    }
    norm = normalize(text)
    parts = re.findall(r"[a-z]+[0-9]*|[\d]+(?:\.\d+)?|[\u3400-\u9fff]+", norm)
    out = re.findall(r"(?:表|图|式|算法)\s*\d+", norm.replace(" ", ""))
    out.extend(group for group, phrases in topics.items() if any(x in norm for x in phrases))
    for part in parts:
        if "\u3400" <= part[0] <= "\u9fff":
            out.extend(part[i : i + 2] for i in range(len(part) - 1))
        elif len(part) > 1:
            out.append(part)
    return out


def array_sha(x):
    return hashlib.sha256(json.dumps(x, ensure_ascii=False, sort_keys=True).encode()).hexdigest()


def embed(texts, model_path=None):
    # Never make a network request or run code shipped inside a model repository.
    os.environ.update(HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1", USE_TF="0", USE_FLAX="0", USE_TORCH="1")
    from sentence_transformers import SentenceTransformer
    import torch

    torch.set_num_threads(min(4, torch.get_num_threads()))
    path = (
        Path(model_path)
        if model_path
        else Path.home() / ".cache/huggingface/hub" / ("models--" + MODEL) / "snapshots" / REVISION
    )
    require(
        path.is_dir() and (path / "model.safetensors").is_file(), "no installed safe local embedding model"
    )
    base = SentenceTransformer(
        str(path),
        local_files_only=True,
        device="cpu",
        trust_remote_code=False,
        model_kwargs={"use_safetensors": True},
    )
    return base.encode(texts, normalize_embeddings=True, show_progress_bar=False, batch_size=16).tolist()


def cosine(a, b):
    return sum(x * y for x, y in zip(a, b, strict=True))


def cues(q):
    if re.search(
        "哪种相关|测试日|预测目标|数据如何|样本怎么|样本期|怎么定义|如何定义|怎样划分|数据切分", q
    ):
        return "method"
    if re.search(
        r"核查|构造|合成|实测|测试例|小测试|模拟结果|例子|代码|示例|算例|教学|玩具|演示|自测|我们做的|跑出来|试算|单测|本地|反例|前向|重排|置换|消融检查|那笔|这笔|那次|这个例|小样本|两档|跑的",
        q,
    ):
        return "check"
    if re.search(
        r"对比|结果|表现|相比|基线|表格|原表|表\s*\d|高于|排名|低于|比较|提高|误差|符号|总收益|年化|有.{0,2}帮助|回撤|\b(?:ic|sr|auc|mse|f1|irr|rmse|rankic|sharpe)\b",
        q,
    ):
        return "result"
    return "method"


# A retrieval match can still describe a different dataset, instrument or trading
# assumption. Match explicit constraints against evidence, never against prompts.
SCOPES = (
    ("沪深300", "中证300", "csi300"),
    ("中证500", "csi500"),
    ("纳斯达克", "nasdaq"),
    ("纽交所", "nyse"),
    ("沪深800", "中证800", "csi800"),
    ("港股", "香港股票", "hkex"),
    ("a股", "沪深", "中证", "csi300", "csi500", "csi800"),
    ("加密资产", "加密货币", "crypto", "usdt"),
    ("可转债", "可转换债券"),
    ("期权", "option"),
    ("国债", "treasury"),
    ("外汇", "forex"),
    ("期货", "futures"),
    ("隐含波动率", "隐波"),
    ("强赎", "强制赎回"),
    ("偏度", "skewness"),
    ("实盘", "实盘交易", "真实账户"),
    ("滑点", "slippage"),
    ("容量", "capacity"),
    ("微博", "weibo"),
    ("社交媒体", "社交平台", "socialmedia"),
    ("路透", "reuters"),
    ("彭博", "bloomberg"),
    ("成交额占比", "参与率"),
    ("订单延迟", "撮合延迟", "交易延迟"),
    ("毫秒", "ms延迟"),
    ("延迟分布", "延迟曲线"),
    ("成本曲线", "冲击曲线"),
    ("美元", "usd金额"),
    ("人民币", "人民币元"),
    ("gpu显存", "显存占用", "显存消耗"),
    ("每秒token", "tokens/s"),
    ("推理延迟", "推理时延"),
    ("训练能耗", "能耗"),
    ("碳排放", "碳足迹"),
    ("置信区间", "置信带", "自助法区间"),
    ("信息比率", "informationratio"),
    ("p值", "p-value"),
    ("按市场阶段", "牛市", "熊市", "牛熊", "震荡市", "下跌市"),
    ("分位数组", "按分位分组", "分位分组"),
    ("命中次数", "触碰次数", "超限次数", "超限周数", "触碰风险", "违约次数"),
    ("财报电话", "电话会", "业绩说明会", "earningscall"),
    ("盈利意外", "盈余惊喜", "盈余公告"),
    ("投资者问答", "管理层发言", "董事会"),
    ("季度财报", "季报", "半年报", "年报"),
    ("基差", "换月", "展期"),
    ("逆向选择", "adverseselection"),
    ("做市商", "做市策略"),
)


def constraints(text):
    s = normalize(text).replace(" ", "")
    groups = {g[0] for g in SCOPES if any(term in s for term in g)}
    amounts = set(re.findall(r"(?<![\d.])\d+(?:\.\d+)?(?:%|毫秒|万美元|万元|个基点|bps?\b)", s))
    return groups | amounts


class Search:
    def __init__(self, book):
        self.book = book
        self.parts = list(cards(book))
        self.tokens = [Counter(terms(c["content"] + " " + c["title"])) for c in self.parts]
        self.df = Counter(k for ts in self.tokens for k in ts)
        self.mean = sum(map(lambda ts: sum(ts.values()), self.tokens)) / max(1, len(self.tokens))
        self.hubs = book.get("chains", [])
        self.lookup = {r["id"]: r for r in book["papers"] if role(r) != "candidate"}
        self.scopes = {
            pid: constraints(
                " ".join(
                    [r["title"], r["context"], r["inputs"]]
                    + [p["text"] for p in self.parts if p["paper"] == pid]
                )
            )
            for pid, r in self.lookup.items()
        }
        self.candidates = {
            normalize(s)
            for r in book["papers"]
            if role(r) == "candidate"
            for s in (r["id"], r["alias"], r["title"])
        }
        self.hubtext = [
            " ".join(h[k] for k in ("name", "question", "synthesis", "limits")) for h in self.hubs
        ]

    def direct(self, q, k):
        """Respect explicit navigation before using a relevance model."""
        key = q.strip(" ?？。")
        for h in self.hubs:
            if key in [normalize(h[x]).strip(" ?？。") for x in ("id", "name", "question")]:
                methods = {c["paper"]: c for c in self.parts if c["kind"] == "method"}
                cards = [methods[p] for p in h["path"][:k]]
                return cards, [dict(h, score=1.0)]
        for pid, r in self.lookup.items():
            if key in {
                normalize(r.get(x, "")) for x in ("id", "alias", "title", "identifier", "former_title")
            }:
                return [c for c in self.parts if c["paper"] == pid][:k], []
        return [], []

    def vectors(self, questions, cache=None, model_path=None):
        texts = [c["content"] for c in self.parts] + self.hubtext
        fingerprint = array_sha([str(model_path or REVISION), texts])
        if cache and cache.is_file() and not cache.is_symlink():
            obj = json.loads(cache.read_text())
            if obj.get("fingerprint") == fingerprint and len(obj["vectors"]) == len(texts):
                return obj["vectors"], embed(questions, model_path)
        seq = embed(texts + questions, model_path)
        if cache and not cache.is_symlink():
            cache.parent.mkdir(parents=True, exist_ok=True)
            cache.write_text(json.dumps(dict(fingerprint=fingerprint, vectors=seq[: len(texts)])))
        return seq[: len(texts)], seq[len(texts) :]

    def batch(self, questions, dense=False, cache=None, k=3, model_path=None):
        require(1 <= k <= 50, "k must be 1..50")
        if not self.parts:
            return [dict(question=q, status="insufficient", hits=[], hubs=[]) for q in questions]
        vecs, queries = (
            self.vectors(questions, cache, model_path) if dense else ([], [[] for _ in questions])
        )
        return [self.rank(q, v, vecs, k) for q, v in zip(questions, queries, strict=True)]

    def rank(self, question, vector, docs, k):
        q = normalize(question)
        if not q or any(
            re.search(r"(?<![a-z0-9])" + re.escape(key) + r"(?![a-z0-9])", q) for key in self.candidates
        ):
            return dict(question=question, status="insufficient", hits=[], hubs=[])
        direct, hubs = self.direct(q, k)
        if direct:
            return dict(
                question=question,
                status="evidence",
                hits=[{a: b for a, b in c.items() if a != "content"} | {"score": 1.0} for c in direct],
                hubs=hubs,
                answer_validated=False,
            )
        family = cues(q)
        requested = constraints(q)
        unknown = requested.difference(*self.scopes.values())
        if unknown:
            return dict(question=question, status="insufficient", hits=[], hubs=[], missing=sorted(unknown))
        n = len(self.parts)
        qt = set(terms(q))
        exact = set()
        rest = q
        for pid, r in self.lookup.items():
            for s in (pid, r["alias"], r["title"], r.get("former_title", ""), r.get("identifier", "")):
                if not s:
                    continue
                key = normalize(s)
                if key in q and (
                    len(key) > 3 or re.search(r"(?<![a-z0-9])" + re.escape(key) + r"(?![a-z0-9])", q)
                ):
                    exact.add(pid)
                    rest = rest.replace(key, "")
        rest_tokens = set(terms(rest)) - {
            "如何",
            "什么",
            "哪些",
            "能否",
            "多少",
            "是否",
            "怎么",
            "可以",
            "问题",
            "模型",
            "分析",
            "论文",
            "结果",
            "直接",
            "数据",
            "研究",
            "原文",
            "方法",
            "完全",
            "具体",
            "分别",
            "请问",
            "有没有",
            "一样",
            "一个",
            "这个",
            "影响",
            "其他",
            "情况",
        }

        def lex(ts):
            l = sum(ts.values()) / max(1, self.mean)
            return sum(
                math.log(1 + (n - self.df[t] + 0.5) / (self.df[t] + 0.5))
                * ts[t]
                * 2.2
                / (ts[t] + 1.2 * (0.25 + 0.75 * l))
                for t in qt.intersection(ts)
            )

        raw = [lex(ts) for ts in self.tokens]
        peak = max(raw, default=0)
        dense = [cosine(vector, d) for d in docs] if vector else [0.0] * (n + len(self.hubs))
        hubs = []
        for j, hub in enumerate(self.hubs):
            overlap = len(set(terms(self.hubtext[j])) & qt)
            score = (overlap / max(len(qt), 1)) * 0.68 + max(0, dense[n + j]) * 0.32
            if overlap >= 2 or dense[n + j] >= 0.52:
                hubs.append(dict(id=hub["id"], name=hub["name"], score=round(score, 5), path=hub["path"]))
        hubs.sort(key=lambda x: -x["score"])
        # A bare name is a lookup. Extra requested facts require independent support.
        multi = (
            bool(re.search("分别|各自|几篇|哪些|比较|对比|同时|两篇|联系|区别|不同|又为什么|对照", q))
            or len(exact) > 1
        )
        year_pattern = r"(?<!\d)(?:19|20)\d{2}(?!\d)"
        years = set(re.findall(year_pattern, q))

        def time_support(c):
            return set(
                re.findall(year_pattern, normalize(c["text"] + " " + c["context"] + " " + c["version"]))
            )

        def mentioned(c):
            return {c["paper"]} | {
                pid for pid in exact if normalize(self.lookup[pid]["alias"]) in normalize(c["text"])
            }

        ranked = []
        for i, c in enumerate(self.parts):
            if requested and not multi and not requested <= self.scopes[c["paper"]]:
                continue
            if exact and c["paper"] not in exact and not multi:
                continue
            overlap = rest_tokens.intersection(self.tokens[i])
            if years and not multi and not years <= time_support(c):
                continue
            specific = any(
                re.fullmatch(r"(?:[a-z_]{2,}[0-9]*|(?:表|图|式|算法)\d+)", token) for token in overlap
            )
            required = (
                2 if len(rest_tokens) >= 6 and not (specific or (multi and c["paper"] in exact)) else 1
            )
            if rest_tokens and len(overlap) < required and (dense[i] < 0.58 or (exact and not overlap)):
                continue
            if not exact and len(overlap) == 0 and dense[i] < 0.60:
                continue
            if not exact and raw[i] < 1.2 and dense[i] < 0.55:
                continue
            weight = 0.54 if vector else 0.9
            base = weight * raw[i] / max(peak, 2) + 0.46 * max(0, dense[i])
            if family == c["kind"]:
                base += 0.23
            if years and time_support(c) & years:
                base += 0.14
            if len(mentioned(c)) > 1:
                base += 0.17
            if hubs and c["paper"] in hubs[0]["path"]:
                base += min(0.07, hubs[0]["score"] * 0.13)
            if c["paper"] in exact:
                base += 0.17
            ranked.append((base, c))
        ranked.sort(key=lambda z: (-z[0], z[1]["id"]))
        hits = []
        if ranked and (ranked[0][0] >= 0.44 or (exact and not rest_tokens)):
            selected = []
            for score, c in ranked:
                if score < max(0.31, ranked[0][0] * 0.38) and not (multi and c["paper"] in exact):
                    continue
                selected.append({a: b for a, b in c.items() if a != "content"} | {"score": round(score, 5)})
            if multi:
                first = {}
                for h in selected:
                    first.setdefault(h["paper"], h)
                hits = list(first.values())
                hits.extend(h for h in selected if h not in hits)
            else:
                hits = selected
            hits = hits[:k]
            if (
                not exact <= set().union(*(mentioned(h) for h in hits))
                or not years <= set().union(*(time_support(h) for h in hits))
                or not requested <= set().union(*(self.scopes[h["paper"]] for h in hits))
            ):
                hits = []
        if not hits:
            hubs = []
        return dict(
            question=question,
            status="evidence" if hits else "insufficient",
            hits=hits,
            hubs=hubs[:2],
            answer_validated=False,
        )


def check_refs(root, results):
    checked = set()
    for case in results:
        for hit in case["hits"]:
            for ref in hit["refs"]:
                f = root / ref["file"]
                if str(f) not in checked:
                    require(
                        f.resolve().is_relative_to(root.resolve())
                        and not f.is_symlink()
                        and digest(f) == ref["sha256"],
                        "source changed",
                    )
                    checked.add(str(f))
