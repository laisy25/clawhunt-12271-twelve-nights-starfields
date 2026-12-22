"""交付包文件清单（evidence/MANIFEST.sha256）的生成与校验。

用法（包根）：
    python tests/manifest.py            # 重写 evidence/MANIFEST.sha256
    python tests/manifest.py --check    # 校验清单与当前磁盘一致（不写盘）

清单覆盖包内除 .git / 缓存 / tmp / 本清单自身以外的全部文件；
每行 `<sha256>  <相对路径>`（UTF-8 / LF，路径用 / 分隔）。
"""
from __future__ import annotations

import hashlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / "evidence" / "MANIFEST.sha256"
IGNORE_PARTS = {".git", "__pycache__", ".pytest_cache", "node_modules", ".venv", "tmp", "pip-build-tracker", "pip-install"}


def iter_files():
    for path in sorted(ROOT.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(ROOT)
        if any(part in IGNORE_PARTS or part.startswith("pip-") for part in rel.parts):
            continue
        posix = rel.as_posix()
        if posix == "evidence/MANIFEST.sha256":
            continue
        yield posix, path


def render():
    lines = []
    for rel, path in iter_files():
        lines.append(f"{hashlib.sha256(path.read_bytes()).hexdigest()}  {rel}")
    return "\n".join(lines) + "\n", len(lines)


def main() -> int:
    text, count = render()
    if "--check" in sys.argv:
        if not TARGET.is_file():
            print("[fail] 缺少 evidence/MANIFEST.sha256")
            return 1
        disk = TARGET.read_text(encoding="utf-8")
        if disk == text:
            print(f"[ok] MANIFEST.sha256 与磁盘一致（{count} 个文件）")
            return 0
        old = set(disk.strip().split("\n"))
        new = set(text.strip().split("\n"))
        print("[fail] MANIFEST.sha256 与磁盘不一致：")
        for line in sorted(old - new)[:8]:
            print("  - 仅清单有: " + line.split("  ", 1)[-1])
        for line in sorted(new - old)[:8]:
            print("  + 仅磁盘有: " + line.split("  ", 1)[-1])
        print("  修法：python tests/manifest.py")
        return 1
    TARGET.parent.mkdir(parents=True, exist_ok=True)
    TARGET.write_bytes(text.encode("utf-8"))
    print(f"[ok] 已写入 evidence/MANIFEST.sha256（{count} 个文件）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
