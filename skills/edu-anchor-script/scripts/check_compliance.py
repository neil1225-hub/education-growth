#!/usr/bin/env python3
"""教育话术合规自检：用词库对待检文本做子串匹配，输出命中项。

用法：
    python3 check_compliance.py <待检文本文件> [--csv <词库csv>]

- 词库默认取 skill 内 references/data/douyin-k12-weijinci.csv（B 列为违禁词/表述）
- 只做子串匹配，命中结果需人工复核否定语境与序数词（见 references/compliance.md 第十一节）
- 退出码：0 = 无命中；1 = 有命中（便于流程拦截）；2 = 参数/文件错误
"""
import csv
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEFAULT_CSV = HERE.parent / "references" / "data" / "douyin-k12-weijinci.csv"

# 极短或极易误报的词，单独列出供人工判断，不计入「需替换」
REVIEW_HINTS = {"最", "第一", "一定", "全部", "完全", "绝对", "必须", "校内", "100%"}


def load_words(csv_path: Path):
    words = []
    with open(csv_path, encoding="utf-8", newline="") as f:
        for row in csv.reader(f):
            if len(row) < 2 or row[0] == "类别":
                continue
            words.append((row[1].strip(), row[0].strip(), row[3].strip() if len(row) > 3 else ""))
    return [w for w in words if w[0]]


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 2
    text_path = Path(argv[1])
    csv_path = DEFAULT_CSV
    if "--csv" in argv:
        csv_path = Path(argv[argv.index("--csv") + 1])
    if not text_path.exists():
        print(f"文件不存在: {text_path}")
        return 2
    text = text_path.read_text(encoding="utf-8")

    hits = []
    for word, cat, alt in load_words(csv_path):
        # 单字符词（如词库中的「1」）子串误报率过高，跳过
        if len(word) < 2:
            continue
        if word in text:
            hits.append((cat, word, alt, word in REVIEW_HINTS))

    if not hits:
        print("合规自检：词库零命中")
        return 0

    must_fix = [h for h in hits if not h[3]]
    review = [h for h in hits if h[3]]
    print(f"合规自检：命中 {len(hits)} 项（需替换 {len(must_fix)}，需人工复核 {len(review)}）\n")
    if must_fix:
        print("【需替换】")
        for cat, word, alt, _ in must_fix:
            print(f"  [{cat}] {word}  →  {alt or '（无替代，删除）'}")
    if review:
        print("\n【需人工复核（可能是否定语境/序数词）】")
        for cat, word, alt, _ in review:
            idx = text.find(word)
            ctx = text[max(0, idx - 12): idx + len(word) + 12].replace("\n", " ")
            print(f"  [{cat}] {word}  语境: …{ctx}…")
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
