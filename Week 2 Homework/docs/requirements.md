# 作业需求

## 本项目采用的要求

- 检索实验的双源练习使用 `--query`，两份 CSV 分别为 `my_scholar.csv` 和 `my_wos.csv`，包含 `query`、`source`、`retrieved_at`。
- Google Scholar 用 SerpApi 的 `/search.json`，通过请求参数 `api_key` 传入 `Serp_API_KEY`，用 `num=20`、`start` 分页。课堂示例的 `cited_by.pid` 与官方响应有差异，实际使用 `inline_links.cited_by.total`。[SerpApi 字段文档](https://serpapi.com/google-scholar-organic-results)
- WoS 固定 `db=WOS`、`limit=25`、`sortField=RS+D`，通过 `page` 翻页。用 `TS` 和 `AND` 构造检索式，用运行时年份构建 `PY` 区间。解析 `hits`，翻页间隔至少 1.1 秒。[Clarivate OpenAPI](https://developer.clarivate.com/apis/wos-starter/swagger)
- 两个 Key 由用户添加，缺 Key 时输出提示、退出码为 0。导出数据和本地配置由 Git 忽略。
- 本机用 Codex 和现有的 Miniconda `temp`（Python 3.10.20）。README 另列 `venv-setup.md` 中 Python 3.13 和 `.venv` 的课程环境。
- 主题为「一级市场股权投资政府引导基金」。保留原始检索词与实际发送的查询，便于复盘。

## 整周课程材料

`opencode-search-lab(1).md` 的整周清单还包含 arXiv 微实验、三源实测对比和至少 20 篇去重文献。`skill-lab.md` 涉及后续检索 skill、触发实测及文献初筛。`WoS-api-key.md` 是 API 申请与独立示例教程。按用户后续要求，将课程的检索流程封装为 Codex 项目技能，并补齐 arXiv 与三源统一入口。现有主题综合摘要依据此前双源结果和公开补充文献。

## 验证

基础测试使用模拟响应。README 中的种子文献来自公开期刊和大学论文库。三个检索源均已完成本地真实联调。来自期刊原文的证据见[综合摘要](literature-synthesis.md)，整理后的证据笔记与题录见 [Week 3 输入清单](selected-papers.jsonl)。

课件用 Skill Creator 辅助编写和改进个人检索技能。仓库交付物是 [my-paper-search](../../.agents/skills/my-paper-search/SKILL.md) 及本目录检索脚本，可通过 Codex 直接加载。
