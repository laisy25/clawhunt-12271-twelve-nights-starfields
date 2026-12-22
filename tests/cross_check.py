"""跨题包逐文件 SHA-256 比对：找出逐字节相同的文件（去重核对用）。

用法（包根）：
    python tests/cross_check.py --out evidence/cross-check.txt ../clawhunt-*
    python tests/cross_check.py --out evidence/cross-check.txt /abs/path/clawhunt-12278 ...

口径：
  - 逐文件 SHA-256；跳过 .git / __pycache__ / .pytest_cache / node_modules / .venv / tmp / pip-*；
  - 仅当「相对路径 + 哈希」同时相同才计入相同文件（同名不同内容不算）；
  - 本包不参与与自身的比对；evidence/cross-check.txt 与 evidence/MANIFEST.sha256 不计入（避免清单/比对表互相引用）。
"""
from __future__ import annotations

import argparse
import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKIP_DIRS = {".git", "__pycache__", ".pytest_cache", "node_modules", ".venv", "tmp"}
SKIP_REL = {"evidence/cross-check.txt", "evidence/MANIFEST.sha256"}


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def collect(root: Path) -> dict:
    out = {}
    for p in sorted(root.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(root)
        if any(part in SKIP_DIRS or part.startswith("pip-") for part in rel.parts):
            continue
        posix = rel.as_posix()
        if posix in SKIP_REL:
            continue
        out[posix] = sha256(p.read_bytes())
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="")
    ap.add_argument("others", nargs="*")
    args = ap.parse_args()
    mine = collect(ROOT)
    lines = [
        "# 跨题包逐文件 SHA-256 比对（去重核对；本表由 tests/cross_check.py 生成）",
        f"本包：{ROOT.name}，纳入比对 {len(mine)} 个文件（跳过 .git / 缓存 / tmp / pip-*，以及本表自身）",
        "判定：相对路径与 SHA-256 同时相同才计入；>0 需人工复核；语义近似由验收方判断。",
        "",
        "比对对象与结果：",
    ]
    total_same = 0
    total_other = 0
    for other in args.others:
        path = Path(other) if Path(other).is_absolute() else (ROOT / other).resolve()
        if not path.is_dir():
            lines.append(f"- {other}：目录不存在，跳过")
            continue
        theirs = collect(path)
        same = sorted(f for f, h in mine.items() if theirs.get(f) == h)
        total_same += len(same)
        total_other += 1
        label = path.name
        lines.append(f"- {label}（{len(theirs)} 个文件）：逐字节相同 {len(same)} 个")
        for f in same:
            lines.append(f"    · {f}")
    lines += ["", f"结论：比对 {total_other} 个题包；逐字节相同文件合计 {total_same} 个。"]
    if total_same == 0:
        lines.append("题面、虚构数据、参考成品、测试、证据与文档均为独立内容；人工语义近似判断见 SOURCES.md §3。")
    text = "\n".join(lines) + "\n"
    if args.out:
        out = Path(args.out) if Path(args.out).is_absolute() else (ROOT / args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(text.encode("utf-8"))
    print(text)
    return 0 if total_same == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
