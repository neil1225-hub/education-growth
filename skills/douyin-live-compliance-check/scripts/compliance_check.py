#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""douyin-live-compliance-check 核心检测器（仅依赖 Python 标准库）。

功能：
  1. 读取 config.json 中登记的多个词表文件（.json / .csv / .tsv）；
  2. 对输入文本做归一化（全角/半角、大小写、空白、零宽字符）后做多模式匹配；
  3. 返回命中的词条、所属词表文件、原始来源文件、分类、风险点、合规替代说法；
  4. 支持占位符词条（如 "最后XX个名额"）、正则词条、白名单豁免短语、重叠去重。

命令行示例见 references/usage.md，或执行 `python3 compliance_check.py -h`。
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

SKILL_DIR = Path(__file__).resolve().parent.parent
DEFAULT_CONFIG = SKILL_DIR / "config.json"

ZERO_WIDTH = {"\u200b", "\u200c", "\u200d", "\u2060", "\ufeff"}
# 占位符 X/XX 可匹配的内容：阿拉伯数字 + 中文数字
NUM_CLASS = r"(?:[0-9零一二三四五六七八九十百千万两半]+|x+)"
PLACEHOLDER_RE = re.compile(r"x+")  # 作用在已 casefold 的归一化词条上
ASCII_ALNUM_RE = re.compile(r"^[a-z0-9]+$")
ASCII_CHAR_RE = re.compile(r"[a-z0-9]")


# --------------------------------------------------------------------------- #
# 归一化
# --------------------------------------------------------------------------- #
def normalize_text(text: str, *, nfkc: bool = True, casefold: bool = True,
                   ignore_whitespace: bool = True) -> Tuple[str, List[int]]:
    """返回 (归一化文本, 索引映射)。索引映射 idx[i] = 归一化第 i 个字符在原文中的下标。"""
    out: List[str] = []
    idx: List[int] = []
    for i, ch in enumerate(text):
        if ch in ZERO_WIDTH:
            continue
        c = unicodedata.normalize("NFKC", ch) if nfkc else ch
        if casefold:
            c = c.lower()
        for cc in c:
            if ignore_whitespace and cc.isspace():
                continue
            out.append(cc)
            idx.append(i)
    return "".join(out), idx


def normalize_term(term: str, *, nfkc: bool = True, casefold: bool = True) -> str:
    norm, _ = normalize_text(term, nfkc=nfkc, casefold=casefold, ignore_whitespace=True)
    return norm


def has_placeholder(norm_term: str) -> bool:
    return bool(PLACEHOLDER_RE.search(norm_term))


def placeholder_to_regex(norm_term: str) -> str:
    parts: List[str] = []
    last = 0
    for m in PLACEHOLDER_RE.finditer(norm_term):
        parts.append(re.escape(norm_term[last:m.start()]))
        parts.append(NUM_CLASS)
        last = m.end()
    parts.append(re.escape(norm_term[last:]))
    return "".join(parts)


# --------------------------------------------------------------------------- #
# 词表加载
# --------------------------------------------------------------------------- #
@dataclass
class Entry:
    term: str
    wordlist_id: str = ""
    wordlist_file: str = ""
    wordlist_title: str = ""
    source_file: str = ""
    category: str = ""
    risk: str = ""
    alternative: str = ""
    severity: str = ""
    match: str = "substring"   # substring | placeholder | regex | literal
    pattern: str = ""
    source_ref: str = ""
    notes: str = ""

    @property
    def norm_term(self) -> str:
        return normalize_term(self.term)


@dataclass
class Wordlist:
    id: str
    title: str
    source_file: str
    path: str
    version: str = ""
    notes: str = ""
    entries: List[Entry] = field(default_factory=list)
    rules: List[Dict[str, Any]] = field(default_factory=list)
    alternative_bank: List[str] = field(default_factory=list)


CSV_ALIASES = {
    "term": {"term", "word", "违禁词", "违禁词/表述", "违禁表述", "词条", "关键词"},
    "category": {"category", "类别", "分类"},
    "risk": {"risk", "风险点", "风险", "风险说明"},
    "alternative": {"alternative", "合规替代说法", "合规替代", "替代说法", "替代"},
    "severity": {"severity", "严重度", "等级", "级别"},
    "match": {"match", "匹配方式"},
    "notes": {"notes", "备注", "说明"},
}


def _pick(row: Dict[str, Any], key: str) -> str:
    aliases = CSV_ALIASES.get(key, {key})
    for k, v in row.items():
        if k is None:
            continue
        if str(k).strip().lower() in aliases or str(k).strip() in aliases:
            return "" if v is None else str(v).strip()
    return ""


def load_wordlist(path: Path, default_id: Optional[str] = None) -> Wordlist:
    """加载单个词表文件（.json / .csv / .tsv）。"""
    path = Path(path)
    suffix = path.suffix.lower()
    if suffix == ".json":
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, list):  # 允许裸数组：["词A", "词B"]
            data = {"meta": {}, "entries": data}
        meta = data.get("meta", {}) or {}
        wl = Wordlist(
            id=str(meta.get("id") or default_id or path.stem),
            title=str(meta.get("title") or path.stem),
            source_file=str(meta.get("source_file") or path.name),
            path=str(path),
            version=str(meta.get("version") or ""),
            notes=str(meta.get("notes") or ""),
            rules=list(data.get("rules") or []),
            alternative_bank=list(data.get("alternative_bank") or []),
        )
        raw_entries = data.get("entries") or data.get("terms") or []
        for item in raw_entries:
            if isinstance(item, str):
                item = {"term": item}
            term = str(item.get("term") or "").strip()
            if not term:
                continue
            wl.entries.append(Entry(
                term=term,
                wordlist_id=wl.id,
                wordlist_file=path.name,
                wordlist_title=wl.title,
                source_file=wl.source_file,
                category=str(item.get("category") or ""),
                risk=str(item.get("risk") or ""),
                alternative=str(item.get("alternative") or ""),
                severity=str(item.get("severity") or ""),
                match=str(item.get("match") or "substring"),
                pattern=str(item.get("pattern") or ""),
                source_ref=str(item.get("source_ref") or ""),
                notes=str(item.get("notes") or ""),
            ))
        return wl

    if suffix in (".csv", ".tsv"):
        delimiter = "\t" if suffix == ".tsv" else ","
        with path.open("r", encoding="utf-8-sig", newline="") as fh:
            reader = csv.DictReader(fh, delimiter=delimiter)
            rows = list(reader)
        wl = Wordlist(
            id=default_id or path.stem,
            title=path.stem,
            source_file=path.name,
            path=str(path),
        )
        for row in rows:
            term = _pick(row, "term")
            if not term or term.startswith("#"):
                continue
            wl.entries.append(Entry(
                term=term,
                wordlist_id=wl.id,
                wordlist_file=path.name,
                wordlist_title=wl.title,
                source_file=wl.source_file,
                category=_pick(row, "category"),
                risk=_pick(row, "risk"),
                alternative=_pick(row, "alternative"),
                severity=_pick(row, "severity"),
                match=_pick(row, "match") or "substring",
                notes=_pick(row, "notes"),
            ))
        return wl

    raise ValueError(f"不支持的词表格式：{path}（支持 .json / .csv / .tsv）")


# --------------------------------------------------------------------------- #
# 配置
# --------------------------------------------------------------------------- #
DEFAULT_OPTIONS: Dict[str, Any] = {
    "nfkc": True,
    "casefold": True,
    "ignore_whitespace": True,
    "min_term_length": 2,
    "ascii_word_boundary": True,
    "enable_placeholder": True,
    "overlap": "longest",          # longest | all
    "context_chars": 12,
}


def load_config(config_path: Path) -> Tuple[Dict[str, Any], List[Wordlist]]:
    config_path = Path(config_path)
    cfg = json.loads(config_path.read_text(encoding="utf-8"))
    base = config_path.parent
    wordlists: List[Wordlist] = []
    for item in cfg.get("wordlists", []):
        if isinstance(item, str):
            item = {"path": item}
        if item.get("enabled", True) is False:
            continue
        p = Path(item["path"])
        if not p.is_absolute():
            # 相对路径优先相对 config 所在目录解析
            p = (base / p).resolve()
        wl = load_wordlist(p, default_id=item.get("id"))
        if item.get("id"):
            wl.id = item["id"]
            for e in wl.entries:
                e.wordlist_id = wl.id
        wordlists.append(wl)
    return cfg, wordlists


def resolve_severity(entry: Entry, cfg: Dict[str, Any]) -> str:
    if entry.severity:
        return entry.severity.lower()
    sev = cfg.get("severity", {})
    by_cat = sev.get("by_category", {})
    if entry.category in by_cat.get("high", []):
        return "high"
    if entry.category in by_cat.get("low", []):
        return "low"
    if entry.category in by_cat.get("medium", []):
        return "medium"
    by_wl = sev.get("by_wordlist", {})
    if entry.wordlist_id in by_wl:
        return str(by_wl[entry.wordlist_id]).lower()
    return str(sev.get("default", "medium")).lower()


# --------------------------------------------------------------------------- #
# 匹配引擎
# --------------------------------------------------------------------------- #
@dataclass
class RawHit:
    entry: Entry
    start: int  # 归一化文本下标（含）
    end: int    # 归一化文本下标（不含）
    match_type: str


class Engine:
    def __init__(self, cfg: Dict[str, Any], wordlists: Sequence[Wordlist],
                 include_short_terms: bool = False, use_allowlist: bool = True):
        self.cfg = cfg
        self.opts = {**DEFAULT_OPTIONS, **(cfg.get("options") or {})}
        self.wordlists = list(wordlists)
        self.include_short_terms = include_short_terms
        self.use_allowlist = use_allowlist

        self.entries: List[Entry] = []
        self.skipped_short: List[Entry] = []
        self.exempt_phrases: List[str] = []
        self._compiled: Optional[re.Pattern] = None
        self._group_entries: List[Entry] = []
        self._build()

    # -- 构建 -------------------------------------------------------------- #
    def _build(self) -> None:
        min_len = int(self.opts.get("min_term_length", 2))
        if self.include_short_terms:
            min_len = 1
        skip_terms = set(self.cfg.get("ignore_terms", []) or [])
        alts: List[str] = []
        group_entries: List[Entry] = []

        for wl in self.wordlists:
            for e in wl.entries:
                norm = e.norm_term
                if not norm:
                    continue
                if e.term in skip_terms or norm in skip_terms:
                    continue
                if len(norm) < min_len:
                    self.skipped_short.append(e)
                    continue
                try:
                    if e.match == "regex":
                        if not e.pattern:
                            continue
                        pat = e.pattern
                        mtype = "regex"
                    elif e.match == "placeholder" or (
                        e.match == "substring" and self.opts.get("enable_placeholder", True)
                        and has_placeholder(norm)
                    ):
                        pat = placeholder_to_regex(norm)
                        mtype = "placeholder"
                    else:
                        pat = re.escape(norm)
                        mtype = "literal"
                    group_entries.append(e)
                    alts.append(f"(?P<g{len(group_entries) - 1}>{pat})")
                except re.error as exc:  # 非法正则不阻断其它词表
                    print(f"[warn] 跳过非法词条 {e.term!r}: {exc}", file=sys.stderr)
        # 关键：Python re 的 alternation 是「顺序优先」而非最长优先，
        # 必须按词条长度降序排列，才能在同一位置优先命中长词（如「最后3个名额」先于「最后」）。
        order = sorted(range(len(group_entries)),
                       key=lambda i: (-self._match_len(group_entries[i]), i))
        self._group_entries = [group_entries[i] for i in order]
        self.entries = self._group_entries
        # 同形词索引：同一归一化词条出现在多个词表时，命中一处要能报出全部所属词表
        self.same_surface: Dict[str, List[Entry]] = {}
        self.literal_index: Dict[str, List[Entry]] = {}
        for e in self._group_entries:
            key = e.norm_term if e.match != "regex" else "re:" + e.pattern
            self.same_surface.setdefault(key, []).append(e)
            if e.match != "regex" and not has_placeholder(e.norm_term):
                self.literal_index.setdefault(e.norm_term, []).append(e)
        alts = [alts[i] for i in order]
        # 重新编号分组名，保证 g0..gN 连续
        alts = [re.sub(r"^\(\?P<g\d+>", f"(?P<g{i}>", a, count=1) for i, a in enumerate(alts)]
        if alts:
            self._compiled = re.compile("|".join(alts))
        self.exempt_phrases = [
            normalize_term(p) for p in (self.cfg.get("exempt_phrases") or []) if p
        ]

    @staticmethod
    def _match_len(entry: Entry) -> int:
        """用于排序的「有效长度」：占位符词条按 2 个字符估算，长词优先。"""
        norm = entry.norm_term
        if entry.match == "regex":
            return len(entry.pattern)
        return len(norm) + (norm.count("x") * 1 if has_placeholder(norm) else 0)

    # -- 检测 -------------------------------------------------------------- #
    def _exempt_spans(self, norm: str) -> List[Tuple[int, int]]:
        spans: List[Tuple[int, int]] = []
        for p in self.exempt_phrases:
            if not p:
                continue
            start = 0
            while True:
                i = norm.find(p, start)
                if i < 0:
                    break
                spans.append((i, i + len(p)))
                start = i + 1
        return spans

    def _boundary_ok(self, norm: str, s: int, e: int, entry: Entry, mtype: str) -> bool:
        if not self.opts.get("ascii_word_boundary", True):
            return True
        if mtype == "regex":
            return True
        term_norm = entry.norm_term
        if not ASCII_ALNUM_RE.match(term_norm):
            return True
        if s > 0 and ASCII_CHAR_RE.match(norm[s - 1]):
            return False
        if e < len(norm) and ASCII_CHAR_RE.match(norm[e]):
            return False
        return True

    def detect(self, text: str) -> Dict[str, Any]:
        if not isinstance(text, str):
            raise TypeError("text 必须是 str")
        norm, idx = normalize_text(
            text,
            nfkc=bool(self.opts.get("nfkc", True)),
            casefold=bool(self.opts.get("casefold", True)),
            ignore_whitespace=bool(self.opts.get("ignore_whitespace", True)),
        )
        raw: List[RawHit] = []
        if self._compiled is not None and norm:
            for m in self._compiled.finditer(norm):
                gi = m.lastindex
                if gi is None:
                    continue
                entry = self._group_entries[gi - 1]
                s, e = m.start(), m.end()
                if s == e:
                    continue
                mtype = "regex" if entry.match == "regex" else (
                    "placeholder" if (entry.match == "placeholder" or has_placeholder(entry.norm_term))
                    else "literal"
                )
                if not self._boundary_ok(norm, s, e, entry, mtype):
                    continue
                raw.append(RawHit(entry, s, e, mtype))

        # 白名单豁免短语：命中区间完全落在豁免短语内则丢弃
        exempt = self._exempt_spans(norm) if self.use_allowlist else []
        suppressed: List[RawHit] = []
        if exempt:
            kept: List[RawHit] = []
            for h in raw:
                if any(h.start >= es and h.end <= ee for es, ee in exempt):
                    suppressed.append(h)
                else:
                    kept.append(h)
            raw = kept

        # 重叠处理：默认 longest —— 长词优先，被覆盖的短词记入 also_matched
        if self.opts.get("overlap", "longest") == "longest":
            ordered = sorted(raw, key=lambda h: (-(h.end - h.start), h.start))
            accepted: List[RawHit] = []
            for h in ordered:
                if any(not (h.end <= a.start or h.start >= a.end) for a in accepted):
                    continue
                accepted.append(h)
            accepted.sort(key=lambda h: h.start)
        else:
            accepted = sorted(raw, key=lambda h: (h.start, -(h.end - h.start)))

        ctx_n = int(self.opts.get("context_chars", 12))
        hits: List[Dict[str, Any]] = []
        for h in accepted:
            # 归一化下标 -> 原文下标
            o_start = idx[h.start]
            o_end = idx[h.end - 1] + 1
            line = text.count("\n", 0, o_start) + 1
            ctx_l = max(0, o_start - ctx_n)
            ctx_r = min(len(text), o_end + ctx_n)
            context = (
                text[ctx_l:o_start].replace("\n", " ")
                + "【" + text[o_start:o_end] + "】"
                + text[o_end:ctx_r].replace("\n", " ")
            )
            also: List[Dict[str, str]] = []
            seen = {(h.entry.term, h.entry.wordlist_id)}

            def _add_also(e: Entry, same_surface: bool = False) -> None:
                k = (e.term, e.wordlist_id)
                if k in seen:
                    return
                seen.add(k)
                item = {
                    "term": e.term,
                    "wordlist_id": e.wordlist_id,
                    "wordlist_file": e.wordlist_file,
                    "source_file": e.source_file,
                    "category": e.category,
                }
                if same_surface:
                    item["same_surface"] = True
                also.append(item)

            # (1) 同形词：同一词条在其它词表也存在（正则/alternation 只返回首个分支，这里补齐）
            key = h.entry.norm_term if h.entry.match != "regex" else "re:" + h.entry.pattern
            for other in self.same_surface.get(key, []):
                _add_also(other, same_surface=True)
            # (2) 被长词覆盖的短词条：在命中片段内做子串回溯（长度 2..L-1）
            span = norm[h.start:h.end]
            L = len(span)
            for ln in range(2, L):
                for i in range(0, L - ln + 1):
                    sub = span[i:i + ln]
                    for other in self.literal_index.get(sub, []):
                        _add_also(other)
            # (3) 其它已匹配但落在本区间内的命中（一般不会出现，兜底）
            for r in raw:
                if r is h:
                    continue
                if r.start >= h.start and r.end <= h.end:
                    _add_also(r.entry)
            hits.append({
                "term": h.entry.term,
                "matched_text": text[o_start:o_end],
                "start": o_start,
                "end": o_end,
                "line": line,
                "context": context,
                "severity": resolve_severity(h.entry, self.cfg),
                "category": h.entry.category,
                "risk": h.entry.risk,
                "alternative": h.entry.alternative,
                "wordlist_id": h.entry.wordlist_id,
                "wordlist_title": h.entry.wordlist_title,
                "wordlist_file": h.entry.wordlist_file,
                "source_file": h.entry.source_file,
                "match_type": h.match_type,
                "source_ref": h.entry.source_ref,
                "also_matched": also,
            })

        summary = self._summary(text, hits, suppressed)
        return {"summary": summary, "hits": hits}

    def _summary(self, text: str, hits: List[Dict[str, Any]], suppressed: List[RawHit]) -> Dict[str, Any]:
        by_sev = {"high": 0, "medium": 0, "low": 0}
        by_wl: Dict[str, int] = {}
        for h in hits:
            by_sev[h["severity"]] = by_sev.get(h["severity"], 0) + 1
            by_wl[h["wordlist_id"]] = by_wl.get(h["wordlist_id"], 0) + 1
        return {
            "chars": len(text),
            "wordlists": [
                {
                    "id": wl.id,
                    "title": wl.title,
                    "source_file": wl.source_file,
                    "file": wl.path,
                    "entries": len(wl.entries),
                }
                for wl in self.wordlists
            ],
            "terms_indexed": len(self.entries),
            "terms_skipped_short": len(self.skipped_short),
            "rules": sum(len(wl.rules) for wl in self.wordlists),
            "hits": len(hits),
            "unique_terms": len({(h["term"], h["wordlist_id"]) for h in hits}),
            "by_severity": by_sev,
            "by_wordlist": by_wl,
            "suppressed_by_allowlist": len(suppressed),
        }


# --------------------------------------------------------------------------- #
# 渲染
# --------------------------------------------------------------------------- #
SEV_BADGE = {"high": "🔴 高", "medium": "🟠 中", "low": "🟡 低"}


def _md_escape(s: str) -> str:
    return str(s).replace("|", "\\|").replace("\n", " ")


def _also_suffix(h: Dict[str, Any]) -> str:
    also = h.get("also_matched") or []
    if not also:
        return ""
    names = []
    for a in also:
        nm = f"{a['term']}（{a['wordlist_id']}）"
        if nm not in names:
            names.append(nm)
    return "  〔另命中：" + "、".join(names) + "〕"


def render_markdown(result: Dict[str, Any], source_name: str = "输入文本") -> str:
    s = result["summary"]
    hits = result["hits"]
    lines: List[str] = []
    lines.append(f"## 违规词检测结果 · {source_name}")
    lines.append("")
    lines.append(
        f"- 文本长度：{s['chars']} 字符｜加载词表：{len(s['wordlists'])} 个｜索引词条：{s['terms_indexed']} 条"
        f"｜命中：**{s['hits']}** 处（去重词条 {s['unique_terms']} 个）"
    )
    lines.append(
        f"- 严重度分布：高 {s['by_severity'].get('high', 0)} / 中 {s['by_severity'].get('medium', 0)} / 低 {s['by_severity'].get('low', 0)}"
        f"｜白名单豁免：{s['suppressed_by_allowlist']} 处"
    )
    if not hits:
        lines.append("")
        lines.append("✅ 未命中任何违规词。")
        return "\n".join(lines)
    lines.append("")
    lines.append("| # | 行 | 命中词 | 严重度 | 所属词表文件 | 原始来源 | 分类 | 风险点 | 合规替代 | 上下文 |")
    lines.append("|---|---|---|---|---|---|---|---|---|---|")
    for i, h in enumerate(hits, 1):
        lines.append("| {} | {} | {} | {} | {} | {} | {} | {} | {} | {} |".format(
            i, h["line"], _md_escape(h["term"] + _also_suffix(h)), SEV_BADGE.get(h["severity"], h["severity"]),
            _md_escape(h["wordlist_file"]), _md_escape(h["source_file"]),
            _md_escape(h["category"]), _md_escape(h["risk"]),
            _md_escape(h["alternative"]), _md_escape(h["context"]),
        ))
    lines.append("")
    lines.append("> 说明：命中词后括号内为同一位置被覆盖的更短词条（长词优先）。")
    return "\n".join(lines)


def render_table(result: Dict[str, Any]) -> str:
    s = result["summary"]
    out = [f"命中 {s['hits']} 处（高 {s['by_severity'].get('high', 0)} / 中 {s['by_severity'].get('medium', 0)} / 低 {s['by_severity'].get('low', 0)}）"]
    for h in result["hits"]:
        extra = ""
        if h["also_matched"]:
            extra = "  另命中: " + ", ".join(
                f"{a['term']}@{a['wordlist_id']}" for a in h["also_matched"]
            )
        out.append(
            f"L{h['line']:<3} [{h['severity']:<6}] {h['term']}{extra}  <{h['wordlist_file']} ← {h['source_file']} / {h['category']}>  {h['context']}"
        )
    return "\n".join(out)


# --------------------------------------------------------------------------- #
# CLI
# --------------------------------------------------------------------------- #
def collect_inputs(args: argparse.Namespace) -> List[Tuple[str, str]]:
    """返回 [(名称, 文本)]。"""
    items: List[Tuple[str, str]] = []
    if args.text:
        items.append(("命令行文本", args.text))
    if args.stdin:
        items.append(("stdin", sys.stdin.read()))
    for fp in args.file or []:
        p = Path(fp)
        if p.is_dir():
            for child in sorted(p.rglob("*")):
                if child.is_file() and child.suffix.lower() in (".txt", ".md", ".srt"):
                    items.append((str(child), child.read_text(encoding="utf-8", errors="replace")))
        elif p.is_file():
            items.append((str(p), p.read_text(encoding="utf-8", errors="replace")))
        else:
            raise FileNotFoundError(f"输入文件不存在：{fp}")
    return items


def build_arg_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="compliance_check.py",
        description="抖音直播违规词检测：读取多个词表文件，对输入文本返回命中词及所属文件。",
    )
    p.add_argument("--text", help="直接传入待检文本")
    p.add_argument("--file", "-f", action="append", help="待检文件或目录（可重复；目录递归扫描 .txt/.md/.srt）")
    p.add_argument("--stdin", action="store_true", help="从标准输入读取文本")
    p.add_argument("--config", default=str(DEFAULT_CONFIG), help="配置文件路径（默认 skill 内 config.json）")
    p.add_argument("--wordlists", help="临时覆盖词表：逗号分隔的 .json/.csv/.tsv 路径（忽略 config 中的登记）")
    p.add_argument("--format", choices=["json", "md", "table"], default="md", help="输出格式（默认 md）")
    p.add_argument("--output", "-o", help="输出到文件（默认打印到 stdout）")
    p.add_argument("--min-severity", choices=["high", "medium", "low"], help="仅保留不低于该严重度的命中")
    p.add_argument("--wordlist-id", action="append", help="仅使用指定 id 的词表（可重复）")
    p.add_argument("--include-short-terms", action="store_true", help="启用单字词条（如「最」「1」），误报会明显增多")
    p.add_argument("--no-allowlist", action="store_true", help="关闭白名单豁免短语")
    p.add_argument("--list", action="store_true", help="列出已加载的词表及词条数后退出")
    p.add_argument("--quiet", action="store_true", help="仅输出 JSON/表格，不打印额外提示")
    return p


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = build_arg_parser().parse_args(argv)
    cfg, wordlists = load_config(Path(args.config))

    if args.wordlists:
        base = Path(args.config).resolve().parent
        wordlists = []
        for w in args.wordlists.split(","):
            w = w.strip()
            if not w:
                continue
            p = Path(w)
            if not p.is_absolute():
                cand = (base / p)
                p = cand if cand.exists() else p.resolve()
            wordlists.append(load_wordlist(p))
    if args.wordlist_id:
        want = set(args.wordlist_id)
        wordlists = [w for w in wordlists if w.id in want]

    if args.list:
        rows = []
        for w in wordlists:
            rows.append({"id": w.id, "title": w.title, "source_file": w.source_file,
                         "file": w.path, "entries": len(w.entries)})
        print(json.dumps(rows, ensure_ascii=False, indent=2))
        return 0

    items = collect_inputs(args)
    if not items:
        print("错误：未提供输入（使用 --text / --file / --stdin 之一）。", file=sys.stderr)
        return 2

    engine = Engine(cfg, wordlists, include_short_terms=args.include_short_terms,
                    use_allowlist=not args.no_allowlist)
    sev_rank = {"high": 3, "medium": 2, "low": 1}
    outputs: List[Dict[str, Any]] = []
    for name, text in items:
        res = engine.detect(text)
        if args.min_severity:
            floor = sev_rank[args.min_severity]
            res["hits"] = [h for h in res["hits"] if sev_rank.get(h["severity"], 0) >= floor]
            res["summary"]["hits"] = len(res["hits"])
        res["source"] = name
        outputs.append(res)

    if args.format == "json":
        payload: Any = outputs[0] if len(outputs) == 1 else outputs
        text_out = json.dumps(payload, ensure_ascii=False, indent=2)
    elif args.format == "md":
        text_out = "\n\n".join(render_markdown(r, r["source"]) for r in outputs)
    else:
        text_out = "\n\n".join(f"### {r['source']}\n" + render_table(r) for r in outputs)

    if args.output:
        Path(args.output).write_text(text_out, encoding="utf-8")
        if not args.quiet:
            total = sum(r["summary"]["hits"] for r in outputs)
            print(f"已写入 {args.output}（{len(outputs)} 份文本，共 {total} 处命中）", file=sys.stderr)
    else:
        print(text_out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
