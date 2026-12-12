# 数据契约

目录位于 vault 根下的 `.research/catalog.json`，个人事件位于 `.research/events.json`。只通过命令更新。输入包放在库外，UTF-8 JSON，可含一篇或一批。内容复核通过前先使用预检。参照 [可运行的候选样例](../assets/candidate.json)。

## 输入包

- 顶层 `schema` 取整数 1，`papers` 为非空数组。空关联用 `edges: []` 与 `chains: []`。可选 `collection` 为 Zotero 个人库根集合键。
- 每篇包括 `id, title, alias, year, version, url, topic, method, question, inputs, baseline, context, risk, check, score, reason, access`。稳定 ID 由大写字母开头，2 至 36 位，仅使用大写字母、数字、下划线或连字符。year 为整数。score 依次为相关性、信息增量、可验证性，三项 0 至 2 的整数。
- `access` 取 `candidate`、`source` 或 `complete`。候选仅登记筛选卡，将待验材料放在暂存区。保留条目另需作者全名数组 `authors`、`identifier`、`pages`、`source`、`data`、`anchors`、`comparison`、`measures`、`test_source`、`observed`、`use`、`next`、`review`。完整精读另附 `reading` 与 `reading_pages`。
- `source, reading, data, test_input, provenance, recipe` 均用对象 `{"path":"绝对路径","sha256":"64位小写十六进制"}`。入库后路径变为内部相对路径。PDF 原件和合订本分别存储。data 为原始数值 JSON，可附输入或协议 test_input、来源记录 provenance、只读代码 recipe。可选 commit 取完整 40 位。origin 若存在须与 provenance 内 sources 条目匹配。
- `anchors` 至少一个 method 和恰好一个主 result。每条含 `kind, page, label, quote, claim`。物理页从 1 计，quote 取该页连续原文，label 标明印刷页、图、表、式、行列等定位，claim 用自己的话解释。多个关键条件分别给出方法锚点。补充结果放在明确定位的同表语境中。
- `comparison` 包含 `scope, metric, unit, arm, value, baseline, reference, reference_quote`。数值保留原表字符串、正负号和精度，百分号放在 unit。主值要在结果摘录中，对照值要在同页对照摘录中。定性结果用 unit 为「定性」并记录文字比较。
- `measures` 每条含 `name, pointer, value, unit`。pointer 是原始 JSON 的 RFC 6901 路径，value 必须是实际有限数字。不要用布尔值代替测量。失败运行保留在研究记录，成功执行得到的负结果可以入库。
- 可选 `zotero` 包含 `item, pdf, note, collection, sha256`。前四项分别为书目、PDF 附件、子笔记和归属集合的八位键。最后一项是实际附件摘要。禁止用选中的当前条目推断键。

## 复核与增量更新

冻结实际提交的字段与附件后用 `library.py fingerprints "$PACKET"` 输出待复核内容摘要。审阅者核对实际原件、修订版与摘要，再记录 `review`。包括不同的 `producer` 和 `reviewer`、五个整数 `scores`、布尔值 `critical`、复核依据 `evidence`、`decision` 和经该审阅者核对的 `fingerprint`。严格准入只接受 pass。禁止把上轮对旧内容的分数绑定到新摘要。真实审阅原件在库外留档。预检不会生成合格审阅。

关系 `edges` 的每条记录包含 `a, b, relation, reason`。每个方法页 `chains` 包含 `id, name, question, path, synthesis, limits, action`。path 是两篇及以上已准入论文的编号列表。相邻两篇必须有一条解释性关系，所有关系都必须进入共同方法页。新增记录没有可靠跨篇关系时可以单独存在。

`ingest` 预检完整合并结果。只加入通过验收的新增项，保留未出现在批次中的旧记录。相同内容重复提交不改写。修订用 `--revise ID` 显式指明每篇论文或方法页；改边时使用稳定编号升序拼接的 `A+B`。旧目录与有变动的材料存入 `.research/revisions`。禁止用原 ID 更换原始论文或更换 Zotero 绑定。版本升级保留历史并人工核对，先在独立目录演练迁移。
