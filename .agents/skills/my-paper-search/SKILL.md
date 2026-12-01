---
name: my-paper-search
description: 检索学术论文、查文献、按研究主题做多源检索或比较 arXiv、Google Scholar 与 Web of Science 的覆盖。复用课程 Week 2 脚本，保存可追溯题录，按用户给出的标准辅助去重、筛选、综合和准备 RAG 文献输入。
---

# 文献检索

在仓库根目录运行 Week 2 的统一入口。使用项目已配置的 Python 环境。本机的课程环境是 Miniconda `temp`，安装说明见 [Week 2 README](../../../Week%202%20Homework/README.md)。

## 查询与执行

1. 保留用户的原始主题。按要求选择数据源、每源条数和关键词。三源覆盖对比使用同一主题及等量上限。使用英文同义词或字段式补查时，另开一轮并标明实际查询和语言。
2. 优先调用已有入口：

   ```bash
   python "Week 2 Homework/search_all.py" --query "研究主题" --sources arxiv,scholar,wos --limit 20
   ```

   课程也可用 `--sources arxiv` 单独试跑。选择 WoS 时，`--wos-query` 接受完整检索式。选择 arXiv 时，`--arxiv-query` 接受 `all:`、`ti:` 或 `abs:` 等字段式。用户明确要检索或运行时再发 API 请求；从现有结果做综合时直接读取本地文件。
3. 每轮在 `Week 2 Homework/outputs/search_<UTC时间>/` 生成来源 CSV 和 `comparison.json`。检查各源是成功、跳过还是失败。零命中与未能请求分别记录。只用成功来源做定量比较。缺 Key 时保持跳过状态，密钥留在本地 `.env` 或环境变量中。

## 比较、筛选和综合

- 用 `query`、`source`、`retrieved_at`、`api_query` 保留检索来路。比较本次保留条数、实际提供被引数和摘要的条数，并在需要时举出独有文献。Scholar 的网页片段单列为 snippet。
- 去重优先匹配标准化 DOI，其次匹配去掉版本号的 arXiv ID，最后用规范化后的标题人工核对。保留原始 CSV、来源和引用口径。
- 用户给出纳入标准时，按标准标注拟纳入、拟排除或待定，并记录理由。综合前在出版社或大学原始页面核对摘要或正文。结论关联到论文及链接，注明证据口径与不足。需要可检索输入时，沿用 [文献 JSONL](../../../Week%202%20Homework/docs/selected-papers.jsonl) 的结构。
