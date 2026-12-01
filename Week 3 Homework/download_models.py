"""从 ModelScope 下载本实验需要的本地模型文件，验证大小和 SHA-256。"""

import argparse
import hashlib
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.error import URLError
from urllib.parse import quote, urlencode
from urllib.request import urlopen

DEFAULT_MODEL_DIR = Path.home() / "Downloads" / "Models" / "week-3-rag"
MODEL_REPOS = {
    "minilm": "sentence-transformers/all-MiniLM-L6-v2",
    "bge": "BAAI/bge-small-zh-v1.5",
}
MODEL_HOST = "https://www.modelscope.cn"
MODEL_FILES = (
    "model.safetensors", "config.json", "modules.json", "1_Pooling/config.json",
    "config_sentence_transformers.json", "sentence_bert_config.json",
    "tokenizer.json", "tokenizer_config.json", "special_tokens_map.json", "vocab.txt",
)
BLOCK_SIZE = 1024 * 1024


def model_path(model_dir, alias):
    return model_dir / MODEL_REPOS[alias].rsplit("/", 1)[1]


def sha256_file(path):
    checksum = hashlib.sha256()
    with path.open("rb") as file:
        for block in iter(lambda: file.read(BLOCK_SIZE), b""):
            checksum.update(block)
    return checksum.hexdigest()


def model_files(repo):
    query = urlencode({"Revision": "master", "Recursive": "true"})
    with urlopen(f"{MODEL_HOST}/api/v1/models/{repo}/repo/files?{query}", timeout=30) as response:
        result = json.load(response)
    if result.get("Code") != 200:
        raise ValueError(f"无法读取 {repo} 的文件清单。")
    return {entry["Path"]: entry for entry in result["Data"]["Files"] if entry["Type"] == "blob"}


def download_file(repo, filename, target, expected):
    size, checksum = expected["Size"], expected["Sha256"].lower()
    if target.is_file() and target.stat().st_size == size and sha256_file(target) == checksum:
        return
    target.parent.mkdir(parents=True, exist_ok=True)
    url = f"{MODEL_HOST}/models/{repo}/resolve/master/{quote(filename)}"
    pending = None
    try:
        with urlopen(url, timeout=45) as response:
            with NamedTemporaryFile(dir=target.parent, delete=False) as file:
                pending = Path(file.name)
                for block in iter(lambda: response.read(BLOCK_SIZE), b""):
                    file.write(block)
        if pending.stat().st_size != size or sha256_file(pending) != checksum:
            raise ValueError(f"{repo}/{filename} 的大小或校验和不符。")
        pending.replace(target)
    finally:
        if pending is not None:
            pending.unlink(missing_ok=True)


def download_model(model_dir, alias):
    repo = MODEL_REPOS[alias]
    target = model_path(model_dir, alias)
    available = model_files(repo)
    for filename in MODEL_FILES:
        print(f"{alias}: 核对 {filename}", flush=True)
        download_file(repo, filename, target / filename, available[filename])
    print(f"{alias}: 已验证 {target}", flush=True)


def main():
    parser = argparse.ArgumentParser(description="从 ModelScope 准备 Week 3 的本地嵌入模型。")
    parser.add_argument("--model-dir", type=Path, default=DEFAULT_MODEL_DIR, help="两个模型子目录的父目录")
    parser.add_argument("--model", choices=(*MODEL_REPOS, "all"), default="all")
    args = parser.parse_args()
    aliases = MODEL_REPOS if args.model == "all" else (args.model,)
    try:
        with ThreadPoolExecutor(max_workers=len(aliases)) as workers:
            list(workers.map(lambda alias: download_model(args.model_dir.expanduser(), alias), aliases))
    except (OSError, URLError, ValueError, KeyError) as error:
        parser.exit(1, f"模型下载失败：{error}\n")


if __name__ == "__main__":
    main()
