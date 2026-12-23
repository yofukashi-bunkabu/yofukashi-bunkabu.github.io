"""公開前レビューの関所。レビューの記録が無い変更は、HP に出さない。

HP の動き・データの扱いを決めるファイル（release-review.json の watch）から指紋を作り、
同じ指紋のレビュー記録（reviews）があるかを見る。会の追加・中止（data/ の変更）は対象外なので止まらない。

  python3 tools/release_review.py check   記録があるか調べる。無ければ終了コード 1（公開が止まる）
  python3 tools/release_review.py hash    いまの指紋を出す（レビューのあと reviews に足すときに使う）

レビュー：スキル public-release-review（走らせ方は yofukashi-bunkabu リポジトリの 公開前レビュー/進め方.md）
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RECORD = "release-review.json"


def fingerprint(root: Path, watch: list[str]) -> str:
    files = {p for pattern in watch for p in root.glob(pattern) if p.is_file()}
    h = hashlib.sha256()
    for p in sorted(files, key=lambda p: p.relative_to(root).as_posix()):
        body = p.read_bytes()
        h.update(f"{p.relative_to(root).as_posix()}\0{len(body)}\0".encode())
        h.update(body)
    return h.hexdigest()[:16]


def problem(root: Path) -> str | None:
    """公開してよければ None、だめなら理由を返す。"""
    record = json.loads((root / RECORD).read_text(encoding="utf-8"))
    now = fingerprint(root, record["watch"])
    found = [r for r in record["reviews"] if r.get("hash") == now]
    if not found:
        return f"いまの中身（指紋 {now}）の公開前レビューの記録がありません"
    r = found[-1]
    kind = r.get("kind")
    if kind == "baseline":  # 仕組みを入れた日に、もう公開していた版
        return None
    if kind not in ("full", "diff"):
        return f"レビューの種類が読めません：{kind}"
    if not r.get("report"):
        return "レビュー結果の置き場所（report）が書かれていません"
    if kind == "full" and not r.get("ok"):
        return "レビューは済んでいますが、秋輝さんのOK（ok に日付）がまだです"
    return None


def main() -> int:
    cmd = sys.argv[1] if len(sys.argv) > 1 else "check"
    if cmd == "hash":
        watch = json.loads((ROOT / RECORD).read_text(encoding="utf-8"))["watch"]
        print(fingerprint(ROOT, watch))
        return 0
    if cmd != "check":
        print(__doc__)
        return 2
    why = problem(ROOT)
    if why:
        print(f"::error title=公開前レビュー::{why}。公開を止めました。手順は tools/release_review.py の先頭にあります")
        return 1
    print("公開前レビュー：記録あり")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
