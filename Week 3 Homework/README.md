# Week 3 · 本地 RAG 和综述

将教师的 5 段课堂样例和 [Week 2 的 7 篇证据笔记](../Week%202%20Homework/docs/selected-papers.jsonl) 分别建入本地 ChromaDB。同一个问题同时显示语义 Top 3 和字面匹配结果。再用已核对的文献完成一份有人审阅的综述初稿。

[返回仓库首页](../README.md)

## 实测结果

### RAG 检索

课堂默认问题是「数字技术加剧了什么样的不平等？」。两种模型使用相同语料、问题和 Top 3 上限。

| 模型 | 语义第 1 名 | 「数字鸿沟的深层结构」的排名 | 字面匹配 |
| --- | --- | ---: | ---: |
| MiniLM（384 维） | 算法控制与劳动异化 | 2 | 0 段 |
| BGE 中文（512 维） | 数字鸿沟的深层结构 | 1 | 0 段 |

改用短词「文化资本」时，两套模型的字面匹配均返回 2 段。用 Week 2 语料问「政府先出资，什么情况下更容易带来市场资金跟投？」时，BGE 把相关跟投研究排在第 1 位，字面匹配是 0。

![BGE 对课堂默认问题及短词的真实终端输出](docs/evidence/demo-bge.png)

[MiniLM 基线记录](docs/evidence/demo-minilm.png) · [Week 2 文献检索展示](docs/evidence/week2-bge.png) · [完整对照与三道观察题](docs/observations.md)

### 综述初稿

[课堂分享版综述初稿](review/draft.md) 使用确认过的 7 篇论文，按**募资、投资治理、投后与退出**组织。选文、大纲及保留课堂分享版初稿的决定均由用户确认，并有留痕。

[证据矩阵](review/evidence-matrix.md) · [已确认的大纲](review/outline.md) · [进度与引用审查](review/PROGRESS.md) · [三次人工确认](review/memory/decisions.md)

## 安装

从仓库根目录进入 Week 3。本机用 Miniconda `temp`、Python 3.10.20 实测。

```bash
cd "Week 3 Homework"
conda activate temp
python -m pip install -r requirements.txt
python download_models.py
```

没有 `temp` 时可先运行 `conda create -n temp python=3.10 pip`。

两套模型默认下载到 `~/Downloads/Models/week-3-rag/`，下载脚本校验大小和 SHA-256。已有且通过校验的文件会跳过。需要换位置时，在下载和运行命令中传入同一个 `--model-dir`。准备好模型后，检索可离线运行，不需要 API Key。[ModelScope MiniLM](https://modelscope.cn/models/sentence-transformers/all-MiniLM-L6-v2) · [ModelScope BGE 中文](https://modelscope.cn/models/BAAI/bge-small-zh-v1.5)

## 运行和评估

```bash
# 课堂基线。首次回车用默认问题，再输入「文化资本」。
python rag_demo.py

# 用同一个问题复现 BGE 对照。
python rag_demo.py --corpus demo --model bge --query "数字技术加剧了什么样的不平等？"

# 用 Week 2 的文献笔记复现主题检索。
python rag_demo.py --corpus week2 --model bge --query "政府先出资，什么情况下更容易带来市场资金跟投？"
```

交互模式可连续查询，后续空输入退出。再次启动时，输入回车复用现有索引，输入 `r` 重新编码当前语料和模型组合。核对终端是否显示 Top 3、余弦距离、来源和字面匹配。与 [观察记录](docs/observations.md) 对照排名和条数。

## 实现内容

- `rag_demo.py` 改编自教师脚本。它为语料和模型组合分开建索引，显式编码问题再查询，字面检索使用 ChromaDB 的 `$contains`。本地向量库自动生成在 `rag_chroma_db/`，本次验收的终端记录保存在本地 `outputs/`。[ChromaDB 字面过滤](https://docs.trychroma.com/docs/querying-collections/full-text-search)
- 在仓库根目录打开 Codex，输入 `$review-gen` 可使用[综述技能](../.agents/skills/review-gen/SKILL.md)复现工作流。技能把检索、筛选、提取、组织、生成与审查串起来，并在人为确认点停下。本次综述使用 Week 2 的本地证据笔记。
