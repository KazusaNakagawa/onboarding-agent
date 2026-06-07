#!/usr/bin/env python3
"""
onboarding-agent: リポジトリを読み込んでオンボーディングを支援するAIエージェント

使い方:
  # インデックス作成（初回 or 更新時）
  python main.py --index ~/work/ai-agent

  # チャット開始（既存インデックスを使う）
  python main.py

  # インデックスとチャットを一気に
  python main.py --index ~/work/ai-agent --chat
"""
import argparse
import sys

try:
    import readline  # noqa: F401  入力行の編集・履歴を有効化
except ModuleNotFoundError:
    # Windows など readline 非対応環境では編集機能なしで継続
    pass
from datetime import datetime
from pathlib import Path

from config import DEFAULT_REPO_PATH, PROJECT_ROOT
from indexer import build_index, load_index
from retriever import retrieve_context, generate_answer


WELCOME = """
╔══════════════════════════════════════════╗
║   🤖  Onboarding Agent                  ║
║   リポジトリについて何でも聞いてください  ║
╚══════════════════════════════════════════╝

コマンド:
  /exit  or  /quit  → 終了
  /sources           → 最後の回答のソースファイルを表示
  /help              → このヘルプを表示
"""

RESULTS_DIR = PROJECT_ROOT / "results"


def save_session(repo_name: str, history: list[dict], started_at: datetime) -> Path:
    """会話履歴を results/YYYY-MM-DD_HH-MM.md に保存する"""
    RESULTS_DIR.mkdir(exist_ok=True)
    filename = started_at.strftime("%Y-%m-%d_%H-%M") + ".md"
    output_path = RESULTS_DIR / filename

    lines = [
        f"# Onboarding Session: {repo_name}",
        f"",
        f"- リポジトリ: `{repo_name}`",
        f"- 開始日時: {started_at.strftime('%Y-%m-%d %H:%M')}",
        f"- 終了日時: {datetime.now().strftime('%Y-%m-%d %H:%M')}",
        f"- 質問数: {len(history)}",
        f"",
        f"---",
        f"",
    ]

    for i, entry in enumerate(history, 1):
        lines.append(f"## Q{i}. {entry['question']}")
        lines.append(f"")
        lines.append(entry["answer"])
        if entry.get("sources"):
            lines.append(f"")
            lines.append(f"**参照ファイル:** " + ", ".join(f"`{s}`" for s in sorted(set(entry["sources"]))))
        lines.append(f"")
        lines.append(f"---")
        lines.append(f"")

    output_path.write_text("\n".join(lines), encoding="utf-8")
    return output_path


def chat_loop(collection, repo_name: str):
    print(WELCOME)
    print(f"📦 リポジトリ: {repo_name}\n")

    started_at = datetime.now()
    history = []
    last_sources = []

    try:
        while True:
            try:
                query = input("❓ 質問: ").strip()
            except (EOFError, KeyboardInterrupt):
                print("\n")
                break

            if not query:
                continue

            if query in ("/exit", "/quit"):
                break

            if query == "/help":
                print(WELCOME)
                continue

            if query == "/sources":
                if last_sources:
                    print("📄 参照ファイル:")
                    for s in sorted(set(last_sources)):
                        print(f"  • {s}")
                else:
                    print("まだ質問がありません。")
                continue

            print("\n🔍 関連コードを検索中...\n")

            try:
                chunks = retrieve_context(collection, query)
                last_sources = [c["source"] for c in chunks]

                if not chunks:
                    print("❌ 関連するコードが見つかりませんでした。\n")
                    continue

                print("💬 回答:\n")
                answer = generate_answer(query, chunks, history=history)
                print()
            except KeyboardInterrupt:
                print("\n⏹  回答を中断しました。\n")
                continue

            history.append({
                "question": query,
                "answer": answer,
                "sources": last_sources,
            })
    finally:
        # 異常終了でも途中までの履歴は必ず保存する
        if history:
            try:
                output_path = save_session(repo_name, history, started_at)
                print("👋 終了します。")
                print("📝 会話を保存しました:")
                print(f"   {output_path.resolve()}")
            except (OSError, UnicodeEncodeError) as e:
                print(f"⚠️  会話保存に失敗しました: {e}")
        else:
            print("👋 終了します。（質問がなかったため保存はありません）")


def main():
    parser = argparse.ArgumentParser(description="Onboarding Agent")
    parser.add_argument(
        "--index",
        metavar="REPO_PATH",
        help="インデックスを作成するリポジトリのパス",
    )
    parser.add_argument(
        "--chat",
        action="store_true",
        help="インデックス後にチャットを開始する",
    )
    args = parser.parse_args()

    if args.index:
        repo_path = Path(args.index).expanduser().resolve()
        if not repo_path.exists():
            print(f"❌ パスが見つかりません: {repo_path}")
            sys.exit(1)
        collection = build_index(repo_path)
        repo_name = repo_path.name
        if args.chat:
            chat_loop(collection, repo_name)
        else:
            print(f"\n✅ インデックス完了。チャットを開始するには:")
            print(f"   python main.py\n")
        return

    repo_path = DEFAULT_REPO_PATH
    repo_name = repo_path.name
    print(f"📦 既存インデックスを読み込み中: {repo_name}")
    try:
        collection = load_index(repo_name)
    except Exception:
        print(f"❌ インデックスが見つかりません。先にインデックスを作成してください:")
        print(f"   python main.py --index ~/work/ai-agent")
        sys.exit(1)

    chat_loop(collection, repo_name)


if __name__ == "__main__":
    main()
