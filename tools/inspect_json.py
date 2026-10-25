#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""JSON 结构盘点器 —— 给 AI 和人类看的「数据 X 光片」。

为什么需要它:
    Pets.json 约 4MB, BinData 有 676 个文件。把这些原文塞进对话会烧光上下文、
    并且诱导模型"脑补字段名"。本脚本只输出结构摘要(路径/类型/非空率/样例),
    让 AI 在几十行内看清一个文件, 而不是读几万行。

已适配的真实结构(2026-10 实测):
    1) 顶层 JSON:  纯数组, 或 {id: record} 映射
    2) BinData:    {"RocoDataRows": {id: record}, "LocalizationStrings": {...}}
                   —— 文件有外包装, 不解包会读不到数据。本脚本自动解包并提示。

用法:
    python tools/inspect_json.py data/raw/public/data/types.json
    python tools/inspect_json.py data/raw/public/data/BinData/PET_EGG_CONF.json --samples 3
    python tools/inspect_json.py data/raw/public/data --md > docs/data-inventory-auto.md
"""

import argparse
import json
import os
import sys

MAX_STR = 60
MAX_LIST_SAMPLE = 3
MAX_FIELDS = 120


def human_size(path):
    try:
        n = os.path.getsize(path)
    except OSError:
        return "?"
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024 or unit == "GB":
            return ("%d B" % n) if unit == "B" else ("%.1f %s" % (n, unit))
        n /= 1024.0


def unwrap(data):
    """剥离 BinData 的 RocoDataRows / LocalizationStrings 外包装。"""
    notes = []
    while isinstance(data, dict) and isinstance(data.get("RocoDataRows"), dict):
        loc = data.get("LocalizationStrings") or {}
        rows = data["RocoDataRows"]
        notes.append(
            "BinData 外包装已剥离：RocoDataRows=%d 条，LocalizationStrings=%d 条"
            % (len(rows), len(loc) if isinstance(loc, dict) else 0)
        )
        data = rows
        if isinstance(data, dict) and isinstance(next(iter(data.values()), None), dict):
            break
    return data, notes


def detect_shape(data):
    """返回 (shape, records)。"""
    if isinstance(data, list):
        return "array", data
    if isinstance(data, dict):
        vals = list(data.values())
        head = vals[:200]
        if head and all(isinstance(v, dict) for v in head):
            return "id_map", vals
        for key in ("data", "list", "rows", "items", "result"):
            if isinstance(data.get(key), list) and data[key]:
                return "wrapped_array(%s)" % key, data[key]
        return "object", [data]
    return "scalar", [data]


def short(v):
    if isinstance(v, str):
        s = v.replace("\n", "\\n")
        return s if len(s) <= MAX_STR else s[:MAX_STR] + "…"
    if isinstance(v, list):
        head = ", ".join(short(x) for x in v[:MAX_LIST_SAMPLE])
        more = "" if len(v) <= MAX_LIST_SAMPLE else ", …(%d)" % len(v)
        return "[%s%s]" % (head, more)
    if isinstance(v, dict):
        return "{…%d keys}" % len(v)
    return str(v)


def walk(obj, prefix, leaves, depth_limit, depth=0):
    if depth > depth_limit:
        leaves.setdefault(prefix or "$", []).append("<max-depth>")
        return
    if isinstance(obj, dict):
        for k, v in obj.items():
            walk(v, "%s.%s" % (prefix, k) if prefix else str(k), leaves, depth_limit, depth + 1)
    elif isinstance(obj, list):
        if obj:
            walk(obj[0], prefix + "[]", leaves, depth_limit, depth + 1)
        else:
            leaves.setdefault(prefix + "[]", []).append("<empty>")
    else:
        leaves.setdefault(prefix or "$", []).append(obj)


def type_name(v):
    if v is None:
        return "null"
    if isinstance(v, bool):
        return "bool"
    if isinstance(v, int):
        return "int"
    if isinstance(v, float):
        return "float"
    if isinstance(v, str):
        return "str"
    if isinstance(v, list):
        return "list"
    if isinstance(v, dict):
        return "dict"
    return type(v).__name__


def inspect_file(path, samples, depth_limit):
    with open(path, "r", encoding="utf-8") as f:
        raw = json.load(f)

    data, notes = unwrap(raw)
    shape, records = detect_shape(data)

    sample_records = [r for r in records[:300] if isinstance(r, dict)]
    if not sample_records:
        sample_records = [{"$value": r} for r in records[:5]]
    total = max(1, len(sample_records))

    seen = {}
    for rec in sample_records:
        leaves = {}
        walk(rec, "", leaves, depth_limit)
        for p, vals in leaves.items():
            st = seen.setdefault(p, {"present": 0, "nonnull": 0, "types": {}, "samples": []})
            st["present"] += 1
            real = [v for v in vals if v is not None]
            if real:
                st["nonnull"] += 1
                st["samples"].append(real[0])
            key = "/".join(sorted(set(type_name(v) for v in vals)))
            st["types"][key] = st["types"].get(key, 0) + 1

    print("## %s" % os.path.basename(path))
    print("")
    print("- 文件大小: %s" % human_size(path))
    print("- 顶层类型: %s" % type(raw).__name__)
    print("- 形态判定: %s" % shape)
    print("- 条目数: %d" % (1 if shape == "object" else len(records)))
    if shape == "id_map":
        print("- 行主键样例: %s" % ", ".join(str(k) for k in list(data.keys())[:3]))
    print("- 字段数(去重路径): %d" % len(seen))
    for n in notes:
        print("- 注意: %s" % n)
    print("")

    if not seen:
        print("(无可展开字段)")
        return

    print("| 字段路径 | 类型 | 非空率 | 样例 |")
    print("|---|---|---|---|")
    for i, p in enumerate(sorted(seen)):
        if i >= MAX_FIELDS:
            print("| … | | | 其余 %d 个字段已省略, 用 --depth 或单文件查看 |" % (len(seen) - MAX_FIELDS))
            break
        st = seen[p]
        t = max(st["types"].items(), key=lambda kv: kv[1])[0]
        rate = 100.0 * st["nonnull"] / total
        uniq = []
        for s in st["samples"]:
            sv = short(s)
            if sv not in uniq:
                uniq.append(sv)
            if len(uniq) >= samples:
                break
        print("| `%s` | %s | %.0f%% | %s |" % (p, t, rate, " ； ".join(uniq)))
    print("")


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

    ap = argparse.ArgumentParser(description="输出 JSON 的结构摘要, 不打印原文")
    ap.add_argument("paths", nargs="+", help="json 文件或目录")
    ap.add_argument("--samples", type=int, default=2, help="每字段样例数(默认2)")
    ap.add_argument("--depth", type=int, default=6, help="展开深度(默认6)")
    ap.add_argument("--md", action="store_true", help="兼容开关, 输出本身即 markdown")
    args = ap.parse_args()

    targets = []
    for p in args.paths:
        if os.path.isdir(p):
            for root, _dirs, files in os.walk(p):
                for fn in sorted(files):
                    if fn.lower().endswith(".json"):
                        targets.append(os.path.join(root, fn))
        else:
            targets.append(p)

    if not targets:
        print("没有找到 json 文件", file=sys.stderr)
        return 1

    for i, t in enumerate(targets):
        if i:
            print("\n---\n")
        try:
            inspect_file(t, args.samples, args.depth)
        except Exception as e:
            print("## %s\n\n- 解析失败: %s\n" % (os.path.basename(t), e))
    return 0


if __name__ == "__main__":
    sys.exit(main())
