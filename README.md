# 文献搜集 · Literature Collection

同一仓库按课程周次组织。Week 2 的检索结果和文献笔记为后续周次提供输入。

| 周次 | 内容 |
| --- | --- |
| [Week 2 Homework](Week%202%20Homework/README.md) | 三源文献检索、结果导出与政府引导基金文献综合 |
| Week 3 | RAG 作业。可从 Week 2 的文献清单和证据笔记开始 |
| Week 4 | 后续课程作业 |

从仓库根目录进入 Week 2：

```bash
cd "Week 2 Homework"
conda activate temp
python -m pip install -r requirements.txt
python -m pytest -q
```

[主题综合摘要](Week%202%20Homework/docs/literature-synthesis.md) · [Week 3 文献输入](Week%202%20Homework/docs/selected-papers.jsonl)

用 Codex 在本仓库打开项目后，可用 [`$my-paper-search`](.agents/skills/my-paper-search/SKILL.md) 调用检索技能。
