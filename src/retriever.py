"""
ChromaDB からコンテキストを取得し、Ollama で回答を生成する。
"""
import requests
import json
import chromadb
from config import OLLAMA_BASE_URL, OLLAMA_MODEL, RETRIEVAL_TOP_K, CONVERSATION_HISTORY_MAX

SYSTEM_PROMPT = """あなたはソフトウェアエンジニアのオンボーディングを支援するAIエージェントです。
与えられたリポジトリのコードとドキュメントをもとに、新しいメンバーが「このシステムがどう動くか」を
正確に理解できるよう、わかりやすく・具体的に回答してください。

回答のルール:
- コードの該当ファイル名・行の内容を引用して説明する
- 「わかりません」ではなく、文脈から推測できることは推測して伝える
- 専門用語は補足する
- 日本語で回答する（コードはそのまま）
"""


def retrieve_context(collection: chromadb.Collection, query: str) -> list[dict]:
    """クエリに関連するチャンクを取得"""
    results = collection.query(
        query_texts=[query],
        n_results=RETRIEVAL_TOP_K,
    )
    chunks = []
    for doc, meta in zip(results["documents"][0], results["metadatas"][0]):
        chunks.append({"text": doc, "source": meta["source"]})
    return chunks


def build_context_text(chunks: list[dict]) -> str:
    parts = []
    for c in chunks:
        parts.append(f"### {c['source']}\n{c['text']}")
    return "\n\n".join(parts)


def generate_answer(query: str, chunks: list[dict], history: list[dict] | None = None) -> str:
    """Ollama でストリーミング回答を生成し、表示しながら返す。

    Args:
        query:   今回の質問
        chunks:  RAGで取得したコード断片
        history: 過去の会話 [{question, answer}, ...] 直近N件
    """
    context = build_context_text(chunks)
    # 最初のユーザーメッセージにリポジトリ抜粋を含める
    first_user_msg = f"""以下はリポジトリのコードとドキュメントの抜粋です。

{context}

---
質問: {query}
"""

    messages = [{"role": "system", "content": SYSTEM_PROMPT}]

    # 会話履歴を挿入（直近 CONVERSATION_HISTORY_MAX 件）
    if history:
        max_turns = CONVERSATION_HISTORY_MAX
        recent = history[-max_turns:] if max_turns and max_turns > 0 else history
        for turn in recent:
            messages.append({"role": "user", "content": turn["question"]})
            messages.append({"role": "assistant", "content": turn["answer"]})

    messages.append({"role": "user", "content": first_user_msg})

    payload = {
        "model": OLLAMA_MODEL,
        "messages": messages,
        "stream": True,
    }

    answer = []
    with requests.post(
        f"{OLLAMA_BASE_URL}/api/chat",
        json=payload,
        stream=True,
        timeout=120,
    ) as resp:
        resp.raise_for_status()
        for line in resp.iter_lines():
            if not line:
                continue
            data = json.loads(line)
            token = data.get("message", {}).get("content", "")
            print(token, end="", flush=True)
            answer.append(token)
            if data.get("done"):
                break

    print()  # 改行
    return "".join(answer)
