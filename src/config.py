"""設定ファイル"""
import os
from pathlib import Path

# Ollama設定（local_ragと同じ）
OLLAMA_BASE_URL = "http://localhost:11434"
OLLAMA_MODEL = "qwen2.5:7b"
OLLAMA_EMBED_MODEL = "nomic-embed-text"

# プロジェクトルート（src/ の1つ上）
PROJECT_ROOT = Path(__file__).resolve().parent.parent

# ChromaDB 保存先
CHROMA_DIR = PROJECT_ROOT / ".chroma_db"

# インデックス対象の拡張子
TARGET_EXTENSIONS = {
    ".py", ".ts", ".tsx", ".js", ".jsx",
    ".md", ".txt", ".yaml", ".yml", ".json",
    ".toml", ".sh", ".env.example",
}

# 除外ファイル名（ロックファイル等の生成物）
EXCLUDE_FILES = {
    "package-lock.json",
    "yarn.lock",
    "pnpm-lock.yaml",
    "Podfile.lock",
    "Package.resolved",
    "Cargo.lock",
    "poetry.lock",
    "uv.lock",
}

# 除外パターン
EXCLUDE_DIRS = {
    # VCS / 一般
    ".git", ".github",
    # Python
    "__pycache__", ".venv", "venv",
    ".mypy_cache", ".pytest_cache", ".ruff_cache", ".cache",
    # Node / Web
    "node_modules", ".next", "dist", "build", "out", "coverage",
    "e2e", "__snapshots__", ".turbo",
    # iOS / Xcode
    "Pods", "DerivedData", "xcuserdata",
    "Assets.xcassets", "Preview Content",
    "EnglishLearnApp.xcodeproj",
    # Flutter / Dart
    ".dart_tool",
    # Android / Gradle
    ".gradle",
    # AWS CDK / IaC
    "cdk.out", ".terraform",
    # エディタ
    ".idea", ".vscode",
    # このリポジトリ固有(生成物・ログ・バックアップ)
    "logs", "_caht_log", "bk",
}

# チャンクサイズ
CHUNK_SIZE = 800
CHUNK_OVERLAP = 100

# RAG取得件数
RETRIEVAL_TOP_K = 6

# 会話履歴の保持件数（0 = 記憶なし、None = 全件保持）
CONVERSATION_HISTORY_MAX = 5

# デフォルトのリポジトリパス
DEFAULT_REPO_PATH = Path.home() / "work" / "ai-agent"
