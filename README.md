# onboarding-agent

リポジトリを読み込んで、ターミナルで「このシステムどう動く？」に答えるオンボーディングエージェント。

## 構成

```
onboarding-agent/
├── src/
│   ├── main.py      # エントリーポイント
│   ├── indexer.py   # リポジトリ → ChromaDB インデックス化
│   ├── retriever.py # RAG検索 + Ollama 生成
│   └── config.py    # 設定（モデル名・パスなど）
├── requirements.txt
├── results/         # セッションの会話記録（自動生成）
└── .chroma_db/      # ベクトルDB（自動生成）
```

## 前提

- Ollama が起動していること
- `qwen2.5:7b` と `nomic-embed-text` が pull 済みであること

```bash
brew services start ollama
ollama pull qwen2.5:7b
ollama pull nomic-embed-text
```

## セットアップ

```bash
cd ~/work/onboarding-agent
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

## 使い方

### ① インデックス作成（初回・リポジトリ更新時）

```bash
python src/main.py --index ~/work/ai-agent
```

対象ファイル（`.py` `.ts` `.md` `.yaml` など）を読み込み `.chroma_db/` にベクトル保存する。数分かかる場合あり。

### ② チャット開始

```bash
python src/main.py
```

### ③ インデックス + チャットを一気に

```bash
python src/main.py --index ~/work/ai-agent --chat
```

## チャット中のコマンド

| コマンド | 説明 |
|---------|------|
| `/exit` or `/quit` | 終了（会話を自動保存） |
| `/sources` | 直前の回答で参照したファイル一覧を表示 |
| `/help` | ヘルプ表示 |

## セッションの自動保存

`/exit` または Ctrl+C で終了すると、その回のやりとりが **`results/`** に自動保存される。

```
results/
└── 2026-06-07_14-55.md   # YYYY-MM-DD_HH-MM.md 形式
```

保存内容はQ&A形式のMarkdownで、各回答に参照ファイルも記録される。

```markdown
## Q1. このシステムのエントリーポイントはどこですか？

（回答本文）

**参照ファイル:** `apps/web/src/app/page.tsx`, `apps/python/main.py`
```

## 会話履歴の記憶

同一セッション内では **直近5件**のやりとりを記憶した上で回答する。「さっきの質問と比べると？」のような文脈を踏まえた質問が使える。件数は `config.py` の `CONVERSATION_HISTORY_MAX` で変更可能。

## 設定変更（config.py）

| 変数 | デフォルト | 説明 |
|-----|-----------|------|
| `OLLAMA_MODEL` | `qwen2.5:7b` | 回答生成に使うモデル |
| `OLLAMA_EMBED_MODEL` | `nomic-embed-text` | 埋め込みに使うモデル |
| `DEFAULT_REPO_PATH` | `~/work/ai-agent` | デフォルトのリポジトリパス |
| `RETRIEVAL_TOP_K` | `6` | RAGで取得するチャンク数 |
| `CONVERSATION_HISTORY_MAX` | `5` | 記憶する会話履歴の件数（0=記憶なし、None=全件） |

## 別リポジトリへの切り替え

`--index` に別のパスを渡すだけで切り替えられる。

```bash
python src/main.py --index ~/work/other-repo --chat
```
