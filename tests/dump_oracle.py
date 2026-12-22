#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""重建 evidence/oracle.txt（独立复算输出）。

用法（包根）：
    python tests/dump_oracle.py

只读 input/data/ 原始字段；不启动浏览器、不引用 reference/ 代码。
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
import oracle as O  # noqa: E402


def main() -> int:
    out = ROOT / "evidence" / "oracle.txt"
    out.parent.mkdir(parents=True, exist_ok=True)
    text = O._dump()
    out.write_bytes(text.encode("utf-8"))
    print(f"[ok] 已写入 evidence/oracle.txt（{len(text.splitlines())} 行，{len(text.encode('utf-8'))} bytes）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
