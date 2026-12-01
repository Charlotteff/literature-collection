# Week 2 Homework · 文献搜集

《数据分析与可视化》课程的文献检索实验。用 Codex 开发和测试，使用 Python 命令行检索 arXiv、Google Scholar（SerpApi）和 Web of Science Core Collection（Starter API）。

[返回课程周次目录](../README.md)

- [主题综合摘要](docs/literature-synthesis.md)
- [Week 3 文献输入（JSONL）](docs/selected-papers.jsonl)

## 安装与迁移

以下命令从 `Week 2 Homework` 目录运行。本机使用 Miniconda 的 `temp`，在 Python 3.10.20 下测试。

```bash
conda activate temp
python -m pip install -r requirements.txt
```

从 GitHub 克隆仓库或下载 ZIP 后，先在仓库根目录运行 `cd "Week 2 Homework"`，再运行安装命令。没有 `temp` 的电脑可以用 `conda env create -f environment.yml` 创建。课程环境指引使用 Python 3.13 和项目内的 `.venv`，按课程环境重建可运行：

```bash
python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

## Codex 文献检索技能

课程的 Skill Creator 是创建和改进技能的工具。项目的最终技能是仓库根目录下的 [`my-paper-search`](../.agents/skills/my-paper-search/SKILL.md)，由 Codex 在项目内发现。可显式输入 `$my-paper-search` 加上检索要求，也可直接说「帮我用三源查一下这个主题的文献」。

技能复用本目录的脚本。也可从本目录直接运行：

```bash
python search_all.py --query "一级市场股权投资政府引导基金" --sources arxiv,scholar,wos --limit 20
python my_arxiv_search.py --query "large language model" --max-results 5
```

统一入口为每轮建立 `outputs/search_<UTC时间>/`，保留各来源 CSV 与 `comparison.json`。统计区分成功（含零命中）、跳过和失败，已有单源结果文件仍可用于复核。arXiv 公开 API 无需 Key，返回 Atom XML，可提取预印本摘要。用于主题比较时，明确标注英文扩展或字段检索式。[arXiv 官方手册](https://info.arxiv.org/help/api/user-manual.html)

## API 配置

本地已有 `.env`。从 GitHub 获取项目后，用 `cp -n .env.example .env` 建立配置，再用 `chmod 600 .env` 设置权限。

| 数据源 | 预填的地址 | 填入 `.env` 的字段 |
| --- | --- | --- |
| Google Scholar | `https://serpapi.com/search.json` | `Serp_API_KEY` |
| Web of Science | `https://api.clarivate.com/apis/wos-starter/v1/documents` | `WOS_API_KEY` |

同名系统环境变量优先于 Week 2 目录的 `.env`。两个脚本按自身路径读取配置及写入结果，从其他目录启动时使用脚本绝对路径。缺 Key 时脚本提示并正常退出。真实请求失败时返回非零退出码。上传前查看 `git status --short` 和 `git diff --cached --name-only`，确认提交使用公开模板 `.env.example`。

[SerpApi 文档](https://serpapi.com/google-scholar-api) · [SerpApi Key](https://serpapi.com/manage-api-key) · [Clarivate 开发文档](https://developer.clarivate.com/apis/wos-starter) · [Clarivate OpenAPI](https://developer.clarivate.com/apis/wos-starter/swagger)

## 检索主题

先在两个源使用同一主题，可比较原词覆盖。

```bash
python my_scholar_search.py --query "一级市场股权投资政府引导基金"
python my_wos_search.py --query "一级市场股权投资政府引导基金"
```

补查时，Scholar 可拆为文献常用的中文词组。WoS 可用英文同义词扩大检索，同时保留原始中文主题以便追溯。

```bash
python my_scholar_search.py --query '"政府引导基金" "创业投资"'
python my_wos_search.py --query "一级市场股权投资政府引导基金" --wos-query 'TS=("government guidance fund*" OR "government guiding fund*" OR "government-guided fund*" OR "venture capital guidance fund*") AND TS=(China OR Chinese)'
```

可从财政资金对社会资本的引导、母子基金合作和股权投资退出三个问题入手。下表是公开检索的初始文献。双源实测结果、纳入标准及正式综合摘要见[文献综合](docs/literature-synthesis.md)。

| 起始文献 | 与主题的关系 |
| --- | --- |
| 杨佳慧、曾燕、连玉君（2026），《政府引导基金与风险投资机构的合作投资策略》，《管理科学学报》 | 母基金出资、子基金持股和创投机构激励。[期刊原文](https://jmsc.tju.edu.cn/jmscen/article/pdf/20260909) |
| 陈芸芸（2024），《中国政府引导基金对创投机构引导作用研究》，清华大学硕士论文 | 结合实证和案例讨论创投机构的引导效应。[清华大学论文库](https://newetds.lib.tsinghua.edu.cn/qh/paper/summary?dbCode=ETDQH&sysId=290993) |
| Wei、Ang、Jia（2023），*The Promise and Pitfalls of Government Guidance Funds in China*，*The China Quarterly* | 政府与民间资本的合作机制、募资目标和实际到位情况。[期刊页面](https://doi.org/10.1017/S0305741023000280) |
| *Governmental venture capital and investor sentiment: Evidence from Chinese government guidance funds*（2025），*Journal of International Financial Markets, Institutions and Money* | 引导基金投资与 IPO 时的投资者情绪。[期刊页面](https://doi.org/10.1016/j.intfin.2025.102120) |
| Li、Ma（2026），*VC Exit Wounds, Local Economy Booms: Government-Guided Funds in China*，*Accounting & Finance* | 对照基金退出结果与地区经济效应。2025 年在线首发。[期刊页面](https://doi.org/10.1111/acfi.70135) |

## 参数、结果与限额

- 默认请求一页，可用 `--pages N` 设为 1–10 页，遇末页停止。加 `--from-year` 指定起始年。
- Scholar 用 `engine=google_scholar`、`q`、`num=20`、`start` 分页，通过 `api_key` 参数认证。输出标题、作者、由出版信息推得的年份、出版信息、链接、可识别的 DOI、被引数及网页片段。额度按 SerpApi 账号计划执行。
- WoS 使用 `X-ApiKey` 请求头，固定 `db=WOS`、`limit=25` 和 `sortField=RS+D`，通过 `page` 翻页。默认将裸词构造成 `TS=("词")` 子句，用 `AND` 连接。起始年转换为 `PY=起始年份-运行年份`。输出标题、年份、期刊、DOI、作者、记录链接及 WOS 被引数。翻页前等待至少 1.1 秒。Clarivate 免费试用为每秒 1 次、每天 50 次，且不返回被引次数。[官方额度](https://developer.clarivate.com/apis/wos-starter)
- 默认输出带 BOM 的 UTF-8 CSV，文件为 `outputs/my_scholar.csv` 和 `outputs/my_wos.csv`。加 `--format json` 可输出同名 JSON。成功的同源同格式查询会替换旧文件，比较不同检索式时先留存前一次结果。
- `query`、`source`、`retrieved_at`、`api_query` 记录原始主题、来源、UTC 时间和实际查询。缺失值在 CSV 留空，在 JSON 为 `null`，真实被引 0 次会保留。Git 忽略导出文件，分享文献时遵守相应来源许可。

401/403 时检查 Key、订阅和访问权限。429 时核对额度与请求间隔。WoS 遇到较短的 `Retry-After` 最多自动重试一次。400 时检查查询的引号和括号。超时或 5xx 时检查网络、VPN、代理和服务状态。

## 项目结构与验证

Week 2 目录包含三个检索脚本、统一入口 `search_all.py`、共享导出模块 `search_io.py`、安装清单、`.env.example` 和 `AGENTS.md`。需求、计划和日志位于 `docs/`，模拟测试位于 `tests/`。从 Week 2 目录运行 `python -m pytest -q`。也可在仓库根目录运行：

```bash
python "Week 2 Homework/search_all.py" --help
python "Week 2 Homework/my_scholar_search.py" --help
python "Week 2 Homework/my_wos_search.py" --help
python -m pytest "Week 2 Homework" -q
```

Week 3 可读取 `Week 2 Homework/docs/selected-papers.jsonl`，其中的中文证据笔记带有原文链接。API 导出仍保存在本地 `Week 2 Homework/outputs/`。
