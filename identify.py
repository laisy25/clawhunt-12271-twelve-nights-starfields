"""题目指纹：从 brief.md 与 input/data/ 计算三列 SHA-256；可传入其他同结构题包核对精确重复。

用法：
    python identify.py                 # 输出本包 brief / data / key 三列 SHA-256（JSON）
    python identify.py ../另一题包     # 若 brief / data / key 有相同项，打印匹配并退出 1

算法（与 SOURCES.md §3 一致）：
    brief = SHA-256(brief.md)
    data  = SHA-256(input/data/stars.json + meta.json + observations.csv 按序拼接)
    key   = SHA-256(brief 十六进制 + data 十六进制)
三列任一相同即判逐字节重复。
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA_FILES = ["input/data/stars.json", "input/data/meta.json", "input/data/observations.csv"]


def identify(root):
    root = Path(root)
    brief = root / "brief.md"
    files = [root / rel for rel in DATA_FILES]
    if not brief.is_file() or not all(p.is_file() for p in files):
        raise ValueError("需要 brief.md 与 input/data/{stars.json,meta.json,observations.csv}")
    b = hashlib.sha256(brief.read_bytes()).hexdigest()
    d = hashlib.sha256(b"".join(p.read_bytes() for p in files)).hexdigest()
    k = hashlib.sha256((b + d).encode("ascii")).hexdigest()
    return {"brief": b, "data": d, "key": k}


if __name__ == "__main__":
    current = identify(ROOT)
    print(json.dumps(current, indent=2, ensure_ascii=False))
    bad = False
    for other in sys.argv[1:]:
        try:
            found = identify(Path(other))
        except ValueError as e:
            print(other, "结构不匹配，跳过：", e)
            continue
        same = [k for k in current if current[k] == found[k]]
        print(other, "匹配 " + ", ".join(same) if same else "原始文件没有相同指纹")
        if same:
            bad = True
    if bad:
        sys.exit(1)
