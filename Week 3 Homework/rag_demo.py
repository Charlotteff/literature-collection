"""Week 3 本地检索实验，改编自老师提供的 rag_demo.py。"""

import argparse
import hashlib
import json
import sys
from pathlib import Path

from download_models import DEFAULT_MODEL_DIR, MODEL_FILES, MODEL_REPOS, model_path, sha256_file

PROJECT_DIR = Path(__file__).resolve().parent
DB_DIR = PROJECT_DIR / "rag_chroma_db"
WEEK2_CORPUS = PROJECT_DIR.parent / "Week 2 Homework" / "docs" / "selected-papers.jsonl"
TOP_K = 3
DEFAULT_QUERIES = {
    "demo": "数字技术加剧了什么样的不平等？",
    "week2": "政府先出资，什么情况下更容易带来市场资金跟投？",
}

# 老师提供的五段课堂示例，默认用它们复现实验。
DEMO_DOCUMENTS = [
    ("布迪厄", "文化资本与社会再生产", 1986,
     "布迪厄将文化资本分为三种形态：身体化的文化资本（如教养、品味）、客体化的文化资本（如艺术品、书籍）、"
     "制度化的文化资本（如学历证书）。文化资本通过家庭教育传递，是阶层再生产的重要机制。"),
    ("van Dijk", "数字鸿沟的深层结构", 2020,
     "数字鸿沟不仅指接入差距，更包括使用技能、信息素养和内容创造能力的差异。老年人、低收入群体和农村居民"
     "在数字技能方面显著落后，这加剧了既有的社会不平等。"),
    ("Granovetter", "弱关系的力量", 1973,
     "社会资本理论认为，个人的社会网络中蕴含的资源可以转化为经济收益和职业机会。弱关系（acquaintances）"
     "比强关系（亲密朋友）更能提供非重复性信息，因此在求职中更有价值。"),
    ("陈龙", "算法控制与劳动异化", 2023,
     "平台经济通过算法管理重新定义了劳动关系。外卖骑手虽然名义上是独立承包人，但平台通过派单算法、评分系统"
     "和时间监控实施着比传统雇主更精细的控制。"),
    ("Ignatow", "数字时代的文化资本", 2017,
     "数字素养已成为新型文化资本。掌握数字工具的能力不仅影响就业前景，还塑造了个人在公共领域的表达能力"
     "和参与能力，形成新的社会区隔。"),
]


def load_documents(corpus):
    if corpus == "demo":
        return [
            {
                "id": f"demo-{i}", "text": text,
                "metadata": {"author": author, "title": title, "year": year},
            }
            for i, (author, title, year, text) in enumerate(DEMO_DOCUMENTS, 1)
        ]
    with WEEK2_CORPUS.open(encoding="utf-8") as file:
        papers = [json.loads(line) for line in file if line.strip()]
    documents = [
        {
            "id": paper["id"],
            "text": paper["text"],
            "metadata": {
                "author": "、".join(paper["authors"]),
                "title": paper["title"],
                "year": paper["year"],
                "source_url": paper["source_url"],
            },
        }
        for paper in papers
    ]
    if not documents or len({doc["id"] for doc in documents}) != len(documents):
        raise ValueError("Week 2 语料须包含至少一条记录，且每条记录的 id 应唯一。")
    if any(not doc["text"].strip() for doc in documents):
        raise ValueError("Week 2 语料包含空证据笔记。")
    return documents


def collection_name(corpus, alias, directory, documents):
    # 换语料或模型文件时自动使用新集合，避免用旧向量检索。
    content = json.dumps(documents, sort_keys=True, ensure_ascii=False)
    model_hashes = [sha256_file(directory / name) for name in MODEL_FILES]
    digest = hashlib.sha256((content + "".join(model_hashes)).encode()).hexdigest()
    return f"literature-{corpus}-{alias}-{digest[:16]}"


def prepare_collection(client, embedder, name, documents, interactive, rebuild):
    collection = client.get_or_create_collection(
        name=name, embedding_function=None, configuration={"hnsw": {"space": "cosine"}}
    )
    existing = collection.count()
    if interactive and existing == len(documents) and not rebuild:
        answer = input(f"索引已有 {existing} 段。回车复用，输入 r 重新编码本集合：").strip().lower()
        rebuild = answer == "r"
    if rebuild or existing != len(documents):
        texts = [doc["text"] for doc in documents]
        vectors = embedder.encode(texts, normalize_embeddings=True, show_progress_bar=False)
        collection.upsert(
            ids=[doc["id"] for doc in documents],
            documents=texts,
            metadatas=[doc["metadata"] for doc in documents],
            embeddings=vectors.tolist(),
        )
        print(f"已建立索引，存入 {collection.count()} 段。")
    else:
        print(f"复用已有索引，共 {existing} 段。")
    return collection


def show_results(header, result, show_distance=False):
    documents = result["documents"][0]
    print(f"\n{header} · 返回 {len(documents)} 段")
    for rank, (text, metadata) in enumerate(zip(documents, result["metadatas"][0]), 1):
        distance = f" · 余弦距离 {result['distances'][0][rank - 1]:.4f}" if show_distance else ""
        print(f"  {rank}. 《{metadata['title']}》 · {metadata['author']}（{metadata['year']}）{distance}")
        if metadata.get("source_url"):
            print(f"     来源 {metadata['source_url']}")
        print(f"     {text[:105]}{'…' if len(text) > 105 else ''}")


def search(collection, embedder, query):
    print(f"\n问题 · {query}")
    vector = embedder.encode(query, normalize_embeddings=True, show_progress_bar=False).tolist()
    options = {"query_embeddings": [vector], "n_results": min(TOP_K, collection.count())}
    semantic = collection.query(**options, include=["documents", "metadatas", "distances"])
    exact = collection.query(**options, where_document={"$contains": query}, include=["documents", "metadatas"])
    show_results("语义检索（距离越小排名越靠前）", semantic, show_distance=True)
    show_results("字面包含", exact)
    print()


def interactive_search(collection, embedder, default):
    first = True
    while True:
        hint = "回车使用默认问题" if first else "回车退出"
        query = input(f"检索问题（{hint}）：").strip()
        if not query and not first:
            return
        search(collection, embedder, query or default)
        first = False


def main(argv=None):
    parser = argparse.ArgumentParser(description="Week 3 本地 RAG 检索与字面对照。")
    parser.add_argument("--corpus", choices=DEFAULT_QUERIES, default="demo", help="课堂示例或 Week 2 文献笔记")
    parser.add_argument("--model", choices=MODEL_REPOS, default="minilm", help="课堂基线或中文模型")
    parser.add_argument("--model-dir", type=Path, default=DEFAULT_MODEL_DIR, help="本地模型的父目录")
    parser.add_argument("--db-dir", type=Path, default=DB_DIR, help="持久向量库目录")
    parser.add_argument("--query", action="append", help="直接运行指定问题，可重复传入。省略时进入交互模式")
    parser.add_argument("--rebuild", action="store_true", help="重新编码当前语料与模型组合")
    args = parser.parse_args(argv)
    if args.query and not all(query.strip() for query in args.query):
        parser.error("--query 须传入非空的问题。")

    try:
        import chromadb
        from chromadb.config import Settings
        from sentence_transformers import SentenceTransformer
    except ImportError as error:
        parser.exit(1, f"请先安装本周 requirements.txt：{error}\n")

    try:
        documents = load_documents(args.corpus)
        directory = model_path(args.model_dir.expanduser(), args.model)
        if not all((directory / file).is_file() for file in MODEL_FILES):
            raise ValueError(f"模型文件不完整，请先运行 download_models.py。查找位置 {directory}")
        name = collection_name(args.corpus, args.model, directory, documents)
        embedder = SentenceTransformer(str(directory), local_files_only=True, device="cpu")
        dimension = embedder.get_embedding_dimension()
        print(f"语料 {args.corpus} · 模型 {args.model} · 向量 {dimension} 维")
        client = chromadb.PersistentClient(path=str(args.db_dir.expanduser()),
                                           settings=Settings(anonymized_telemetry=False))
        collection = prepare_collection(client, embedder, name, documents, not args.query, args.rebuild)
        if args.query:
            for query in args.query:
                search(collection, embedder, query.strip())
        else:
            interactive_search(collection, embedder, DEFAULT_QUERIES[args.corpus])
    except (EOFError, KeyboardInterrupt):
        print("\n已退出。")
    except (OSError, ValueError, KeyError) as error:
        parser.exit(1, f"实验未运行完成：{error}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
