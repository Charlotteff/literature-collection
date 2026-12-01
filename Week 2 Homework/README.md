# Week 2 · 三源文献搜集

从 arXiv、Google Scholar 和 Web of Science 搜集题录，反复调整检索式，再核对入选文献的原文证据。研究主题为「一级市场股权投资政府引导基金」。

[返回仓库首页](../README.md)

## 实测结果

| 来源 | 实际查询 | 返回条数 |
| --- | --- | ---: |
| Google Scholar | 中文原主题 | 20 |
| Web of Science | 中文原主题 | 0 |
| Web of Science | 英文同义词扩展 | 25 |
| arXiv | 中文原主题 | 0 |
| arXiv | 用课件示例 `large language model` 做连通性验证 | 5 |

数字是保存下来的首批检索结果。中文原词与英文扩展是不同查询。两源主题检索共保留 **45 条原始题录**，最终将 **4 篇 API 检索结果和 3 篇公开补充文献**纳入综合摘要。

### 成果展示

邱旋和唐为的研究指出，经济政策不确定性上升时，引导基金更倾向于早投、领投，获投企业取得后续市场化跟投的概率上升。Li 和 Ma 则发现，引导基金参股与较低的交易退出成功率相关，同时城市层面呈现正向结果。这两项研究衡量的是不同环节，综合摘要据此分别讨论募资与跟投、企业表现和退出结果。[跟投研究](https://qks.sufe.edu.cn/J/j00001/Article/Html/A0uDNKHJ9h-4qzA-4E7k-ZP94-eIkhbtxwnjof) · [退出研究](https://onlinelibrary.wiley.com/doi/abs/10.1111/acfi.70135)

- [综合摘要和选文依据](docs/literature-synthesis.md) · 核对 7 篇论文、来源链接与筛选过程。
- [7 篇证据笔记 JSONL](docs/selected-papers.jsonl) · 每行一篇，带文献 ID、原文链接和证据笔记。Week 3 直接读取这份文件。
- [联调记录](docs/journal.md) · 查看真实 API 查询、中文零命中与 arXiv 正向验证。

## 安装

从仓库根目录进入 Week 2。本项目在 Miniconda `temp`、Python 3.10.20 上实测。

```bash
cd "Week 2 Homework"
conda activate temp
python -m pip install -r requirements.txt
```

没有 `temp` 时可先在本目录运行 `conda env create -f environment.yml`。课程的 Python 3.13 方案也可用 `python3.13 -m venv .venv` 创建环境，激活后安装同一份依赖。

## 运行和评估

**无需 Key 的快速检查**。测试使用模拟响应，随后用公开 arXiv API 实查，核对终端输出和导出文件。

```bash
python -m pytest -q
python search_all.py --query "large language model" --sources arxiv --limit 5
```

本地测试记录为 **25 项通过**。arXiv 运行成功时会在 `outputs/search_<UTC时间>/` 生成 CSV 和 `comparison.json`，其中记录来源状态、返回条数和摘要覆盖。

**复现研究主题**。将 `.env.example` 复制为本地 `.env`，填入 SerpApi 的 `Serp_API_KEY` 和 Clarivate 的 `WOS_API_KEY`。模板已填接口地址。

```bash
python search_all.py --query "一级市场股权投资政府引导基金" --sources arxiv,scholar,wos --limit 25

python my_wos_search.py --query "一级市场股权投资政府引导基金" \
  --wos-query 'TS=("government guidance fund*" OR "government guiding fund*" OR "government-guided fund*" OR "venture capital guidance fund*") AND TS=(China OR Chinese)'
```

统一入口为每轮建独立文件夹。单源脚本默认写入 `outputs/my_arxiv.csv`、`outputs/my_scholar.csv` 或 `outputs/my_wos.csv`。CSV 保留 `query`、`source`、`retrieved_at` 和实际发给接口的 `api_query`。缺 Key 的来源标记为 `skipped`，成功但零命中记作 `ok` 和 0 条。真实密钥及原始 API 导出保存在本地。实测参考以顶部的记录和综合摘要为准。[API 配置与作业要求](docs/requirements.md)

## 实现内容

- `search_all.py` 统一调用三个独立客户端，支持选来源、限制条数和传入 WoS 高级检索式。
- arXiv 解析预印本和摘要。Scholar 通过 SerpApi 获取题录和搜索片段。WoS 提取期刊题录、DOI 和可用的被引信息，翻页前等待至少 1.1 秒。[arXiv API](https://info.arxiv.org/help/api/user-manual.html) · [SerpApi Scholar](https://serpapi.com/google-scholar-api) · [WoS Starter API](https://developer.clarivate.com/apis/wos-starter)
- 从仓库根目录打开 Codex，可输入 `$my-paper-search` 加上检索要求，调用[文献检索技能](../.agents/skills/my-paper-search/SKILL.md)。
