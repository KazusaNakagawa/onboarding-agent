"""
リポジトリを読み込み、ChromaDB にベクトルインデックスを作成する。
"""
import hashlib
from pathlib import Path
from typing import List, Dict
import requests
import chromadb
from chromadb.api.types import EmbeddingFunction, Documents, Embeddings
from config import (
    CHROMA_DIR, TARGET_EXTENSIONS, EXCLUDE_DIRS, EXCLUDE_FILES,
    CHUNK_SIZE, CHUNK_OVERLAP, OLLAMA_BASE_URL, OLLAMA_EMBED_MODEL,
)

EMBED_TIMEOUT = 120  # 秒


class OllamaEmbedFn(EmbeddingFunction):
    """requests で直接呼ぶカスタム埋め込み関数（タイムアウト制御あり）"""

    def __call__(self, input: Documents) -> Embeddings:
        embeddings = []
        for text in input:
            resp = requests.post(
                f"{OLLAMA_BASE_URL}/api/embeddings",
                json={"model": OLLAMA_EMBED_MODEL, "prompt": text},
                timeout=EMBED_TIMEOUT,
            )
            resp.raise_for_status()
            embeddings.append(resp.json()["embedding"])
        return embeddings


def _is_excluded(path: Path) -> bool:
    return any(part in EXCLUDE_DIRS for part in path.parts)


def _collect_files(repo_path: Path) -> List[Path]:
    files = []
    for ext in TARGET_EXTENSIONS:
        for f in repo_path.rglob(f"*{ext}"):
            if f.name in EXCLUDE_FILES:
                continue
            if not _is_excluded(f.relative_to(repo_path)):
                files.append(f)
    return sorted(files)


def _chunk_text(text: str, file_path: str) -> List[Dict]:
    chunks = []
    start = 0
    while start < len(text):
        end = start + CHUNK_SIZE
        chunk = text[start:end]
        if chunk.strip():
            chunks.append({
                "text": chunk,
                "source": file_path,
                "start": start,
            })
        start += CHUNK_SIZE - CHUNK_OVERLAP
    return chunks


def _file_hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _load_existing_hashes(collection: chromadb.Collection) -> tuple[Dict[str, str], bool]:
    """既存コレクションから source → file_hash の対応を取得。
    旧スキーマ（file_hash 欠落）を検出したら needs_rebuild=True を返す。"""
    hashes: Dict[str, str] = {}
    try:
        existing = collection.get(include=["metadatas"])
    except Exception:
        return hashes, False

    metas = existing.get("metadatas") or []
    if not metas:
        return hashes, False

    for meta in metas:
        if "file_hash" not in meta:
            return {}, True
        hashes[meta["source"]] = meta["file_hash"]
    return hashes, False


def build_index(repo_path: Path) -> chromadb.Collection:
    """リポジトリをインデックス化して ChromaDB Collection を返す（差分更新対応）"""
    repo_path = repo_path.resolve()
    print(f"📂 対象リポジトリ: {repo_path}")

    files = _collect_files(repo_path)
    print(f"📄 対象ファイル数: {len(files)} 件")

    client = chromadb.PersistentClient(path=str(CHROMA_DIR))
    embed_fn = OllamaEmbedFn()
    col_name = repo_path.name.replace("-", "_").replace(" ", "_")

    collection = client.get_or_create_collection(
        name=col_name,
        embedding_function=embed_fn,
        metadata={"repo": str(repo_path)},
    )

    old_hashes, needs_rebuild = _load_existing_hashes(collection)
    if needs_rebuild:
        print("⚠️  旧スキーマを検出。コレクションを作り直します（初回のみフル再構築）。")
        client.delete_collection(col_name)
        collection = client.create_collection(
            name=col_name,
            embedding_function=embed_fn,
            metadata={"repo": str(repo_path)},
        )
        old_hashes = {}

    BATCH_SIZE = 100
    docs, metadatas, ids = [], [], []
    added_chunks = 0
    new_files = updated_files = unchanged_files = 0
    current_sources = set()

    def flush() -> None:
        nonlocal added_chunks, docs, metadatas, ids
        if not docs:
            return
        collection.add(documents=docs, metadatas=metadatas, ids=ids)
        added_chunks += len(docs)
        print(f"  📥 {added_chunks} チャンク追加済み...", end="\r", flush=True)
        docs, metadatas, ids = [], [], []

    for file in files:
        try:
            text = file.read_text(encoding="utf-8", errors="ignore")
        except Exception:
            continue
        rel = str(file.relative_to(repo_path))
        current_sources.add(rel)
        h = _file_hash(text)

        if old_hashes.get(rel) == h:
            unchanged_files += 1
            continue

        if rel in old_hashes:
            collection.delete(where={"source": rel})
            updated_files += 1
        else:
            new_files += 1

        for chunk in _chunk_text(text, rel):
            docs.append(chunk["text"])
            metadatas.append({
                "source": rel,
                "start": chunk["start"],
                "file_hash": h,
            })
            ids.append(f"{rel}#{chunk['start']}")
            if len(docs) >= BATCH_SIZE:
                flush()

    flush()

    deleted_files = 0
    for old_src in old_hashes.keys() - current_sources:
        collection.delete(where={"source": old_src})
        deleted_files += 1

    if added_chunks:
        print()  # \r の最終行を改行
    print(
        f"✅ インデックス完了: "
        f"新規 {new_files} / 更新 {updated_files} / 変更なし {unchanged_files} / 削除 {deleted_files} ファイル"
        f"（追加チャンク {added_chunks}）"
    )
    return collection


def load_index(repo_name: str) -> chromadb.Collection:
    """既存インデックスを読み込む"""
    client = chromadb.PersistentClient(path=str(CHROMA_DIR))
    embed_fn = OllamaEmbedFn()
    col_name = repo_name.replace("-", "_").replace(" ", "_")
    return client.get_collection(name=col_name, embedding_function=embed_fn)
