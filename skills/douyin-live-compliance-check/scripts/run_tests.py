#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""基础验证用例执行器（纯标准库 unittest）。

运行：
  python3 scripts/run_tests.py            # 等价于 python3 -m unittest discover -s tests
  python3 scripts/run_tests.py -v
"""
from __future__ import annotations

import json
import subprocess
import sys
import unittest
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
SCRIPTS = SKILL_DIR / "scripts"
sys.path.insert(0, str(SCRIPTS))

import compliance_check as cc  # noqa: E402

CONFIG = SKILL_DIR / "config.json"
SAMPLE = SKILL_DIR / "examples" / "sample_live_script.txt"


def make_engine(include_short=False, no_allowlist=False, cfg_patch=None, wordlists=None):
    cfg, wls = cc.load_config(CONFIG)
    if cfg_patch:
        cfg = {**cfg, **cfg_patch}
    if wordlists is not None:
        wls = wordlists
    return cc.Engine(cfg, wls, include_short_terms=include_short, use_allowlist=not no_allowlist)


class TestWordlists(unittest.TestCase):
    def test_two_wordlists_loaded(self):
        cfg, wls = cc.load_config(CONFIG)
        self.assertEqual([w.id for w in wls],
                         ["k12_banned_words", "live_redline_2026_06"])
        self.assertEqual(len(wls[0].entries), 1086)
        self.assertEqual(len(wls[1].entries), 116)

    def test_source_files_recorded(self):
        _, wls = cc.load_config(CONFIG)
        self.assertEqual(wls[0].source_file, "抖音k12相关违禁词大全.xlsx")
        self.assertEqual(wls[1].source_file, "抖音直播红线词-2026.6月.docx")

    def test_rules_kept_out_of_matching(self):
        _, wls = cc.load_config(CONFIG)
        self.assertGreaterEqual(len(wls[1].rules), 8)
        all_terms = {e.term for w in wls for e in w.entries}
        # 描述性长句不应进词条
        self.assertNotIn("虚假原价：外面卖 199，今天 9.9（无 7 天真实成交价依据）", all_terms)

    def test_duplicate_terms_merged_in_xlsx(self):
        data = json.loads((SKILL_DIR / "wordlists" / "k12_banned_words.json").read_text(encoding="utf-8"))
        terms = [e["term"] for e in data["entries"]]
        self.assertEqual(len(terms), len(set(terms)))
        bao = next(e for e in data["entries"] if e["term"] == "包拿证")
        self.assertIn("成人教育类", bao.get("also_in_categories", []))


class TestDetection(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine = make_engine()

    def terms(self, text):
        return [h["term"] for h in self.engine.detect(text)["hits"]]

    def test_basic_hit_with_file_attribution(self):
        res = self.engine.detect("这门课保证提分")
        hit = next(h for h in res["hits"] if h["term"] == "保证提分")
        self.assertEqual(hit["wordlist_id"], "k12_banned_words")
        self.assertEqual(hit["wordlist_file"], "k12_banned_words.json")
        self.assertEqual(hit["source_file"], "抖音k12相关违禁词大全.xlsx")
        self.assertEqual(hit["category"], "效果承诺")
        self.assertEqual(hit["severity"], "high")


    def test_hit_from_redline_docx(self):
        res = self.engine.detect("这是全网第一的课程")
        hit = next(h for h in res["hits"] if h["term"] == "全网第一")
        self.assertEqual(hit["wordlist_id"], "k12_banned_words")
        # 同形词「全网第一」同时存在于红线词 docx，记入 also_matched
        also_ids = {a["wordlist_id"] for a in hit["also_matched"]}
        self.assertIn("live_redline_2026_06", also_ids)
        # 仅看红线词词表时，命中直接归属红线词文件
        eng = make_engine(wordlists=[w for w in cc.load_config(CONFIG)[1] if w.id == "live_redline_2026_06"])
        res2 = eng.detect("这是全网第一的课程")
        hit2 = next(h for h in res2["hits"] if h["term"] == "全网第一")
        self.assertEqual(hit2["wordlist_id"], "live_redline_2026_06")
        self.assertEqual(hit2["source_file"], "抖音直播红线词-2026.6月.docx")

    def test_longest_match_wins(self):
        t = self.terms("最后 3 个名额，仅限今天")
        self.assertIn("最后XX个名额", t)
        self.assertNotIn("最后", t)  # 被长词覆盖
        self.assertIn("仅限今天", t)

    def test_overlap_recorded_in_also_matched(self):
        res = self.engine.detect("最后 3 个名额")
        hit = next(h for h in res["hits"] if h["term"] == "最后XX个名额")
        self.assertIn("最后", [a["term"] for a in hit["also_matched"]])

    def test_same_term_multi_wordlist(self):
        res = self.engine.detect("保过")
        hit = res["hits"][0]
        self.assertEqual(hit["term"], "保过")
        ids = {hit["wordlist_id"]} | {a["wordlist_id"] for a in hit["also_matched"]}
        self.assertEqual(ids, {"k12_banned_words", "live_redline_2026_06"})

    def test_normalization_fullwidth_case_space_zero_width(self):
        # 全角 ＲＡＺ / 大小写 phonics / 中间插空格与零宽字符
        self.assertIn("RAZ", self.terms("ＲＡＺ绘本"))
        self.assertIn("Phonics", self.terms("p h o n i c s 课程"))
        self.assertIn("保过", self.terms("保\u200b过"))
        self.assertIn("加微信", self.terms("加 微 信"))

    def test_ascii_word_boundary(self):
        # "graze" 内含 raz 不应误报
        self.assertNotIn("RAZ", self.terms("graze"))
        # 前后接中文仍应命中
        self.assertIn("RAZ", self.terms("我们读RAZ绘本"))

    def test_placeholder_variants(self):
        for s in ["最后3个名额", "最后 30 个名额", "最后十个名额", "最后XX个名额"]:
            self.assertIn("最后XX个名额", self.terms(s), s)

    def test_short_terms_skipped_by_default(self):
        res = self.engine.detect("第1名")
        self.assertEqual(res["summary"]["terms_skipped_short"], 1)
        eng2 = make_engine(include_short=True)
        self.assertIn("1", [h["term"] for h in eng2.detect("第1名")["hits"]])

    def test_allowlist_suppresses_hit_inside_whitelisted_phrase(self):
        # 白名单说法「原版阅读素材」「英文分级阅读电子读物」内部含词条「原版阅读」「分级阅读」
        eng = make_engine()
        res = eng.detect("这是原版阅读素材")
        self.assertNotIn("原版阅读", [h["term"] for h in res["hits"]])
        self.assertEqual(res["summary"]["suppressed_by_allowlist"], 1)
        # 但「原版阅读」单独出现（不在白名单短语内）仍命中
        self.assertIn("原版阅读", [h["term"] for h in eng.detect("我们做原版阅读")["hits"]])
        # 关闭白名单后恢复命中
        eng2 = make_engine(no_allowlist=True)
        res2 = eng2.detect("这是原版阅读素材")
        self.assertIn("原版阅读", [h["term"] for h in res2["hits"]])
        self.assertEqual(res2["summary"]["suppressed_by_allowlist"], 0)

    def test_allowlist_does_not_hide_partial_or_longer_hit(self):
        # 白名单只豁免「完全落在短语内」的命中；句中的「提分」不在白名单
        eng = make_engine()
        self.assertIn("提分", [h["term"] for h in eng.detect("学这个就能提分")["hits"]])

    def test_empty_and_clean_text(self):
        self.assertEqual(self.engine.detect("")["hits"], [])
        res = self.engine.detect("今天天气不错，我们读绘本吧")
        self.assertEqual(res["hits"], [])
        self.assertEqual(res["summary"]["hits"], 0)

    def test_positions_and_context(self):
        text = "第一行没问题\n第二行保证提分"
        res = self.engine.detect(text)
        hit = next(h for h in res["hits"] if h["term"] == "保证提分")
        self.assertEqual(hit["line"], 2)
        self.assertEqual(text[hit["start"]:hit["end"]], "保证提分")
        self.assertIn("【保证提分】", hit["context"])

    def test_deterministic_order(self):
        text = "最好、第一、加微信、最后3个名额"
        a = [(h["start"], h["term"]) for h in self.engine.detect(text)["hits"]]
        b = [(h["start"], h["term"]) for h in self.engine.detect(text)["hits"]]
        self.assertEqual(a, b)
        self.assertEqual(a, sorted(a))


class TestCustomWordlists(unittest.TestCase):
    """验证「读取多个词表文件」能力：临时生成 json / csv / tsv 三种格式。"""

    def test_json_csv_tsv_all_loaded(self):
        import tempfile
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            (td / "a.json").write_text(json.dumps({
                "meta": {"id": "demo_json", "title": "示例JSON词表", "source_file": "demo.json"},
                "entries": [
                    {"term": "示例违规词A", "category": "示例分类", "risk": "示例风险", "alternative": "示例替代"},
                    {"term": "示例违规词B", "match": "regex", "pattern": r"示例[0-9]+词"},
                ],
            }, ensure_ascii=False), encoding="utf-8")
            (td / "b.csv").write_text(
                "类别,违禁词/表述,风险点,合规替代说法\n示例CSV分类,示例违规词C,示例CSV风险,示例CSV替代\n",
                encoding="utf-8")
            (td / "c.tsv").write_text(
                "term\tcategory\trisk\talternative\n示例违规词D\t示例TSV分类\t示例TSV风险\t示例TSV替代\n",
                encoding="utf-8")
            wls = [cc.load_wordlist(td / "a.json"), cc.load_wordlist(td / "b.csv"), cc.load_wordlist(td / "c.tsv")]
            cfg = json.loads(CONFIG.read_text(encoding="utf-8"))
            eng = cc.Engine(cfg, wls)
            res = eng.detect("这里有示例违规词A、示例违规词B、示例123词、示例违规词C和示例违规词D")
            got = {(h["term"], h["wordlist_id"]) for h in res["hits"]}
            matched = {h["matched_text"] for h in res["hits"]}
            self.assertIn(("示例违规词A", "demo_json"), got)
            self.assertIn("示例123词", matched)  # regex 词条按模式命中
            self.assertIn(("示例违规词B", "demo_json"), got)
            self.assertIn(("示例违规词C", "b"), got)
            self.assertIn(("示例违规词D", "c"), got)


class TestCli(unittest.TestCase):
    def _run(self, *args):
        return subprocess.run(
            [sys.executable, str(SCRIPTS / "compliance_check.py"), *args],
            capture_output=True, text=True, check=False,
        )

    def test_cli_text_json(self):
        p = self._run("--text", "保证提分，最后3个名额", "--format", "json")
        self.assertEqual(p.returncode, 0, p.stderr)
        data = json.loads(p.stdout)
        terms = [h["term"] for h in data["hits"]]
        self.assertEqual(terms, ["保证提分", "最后XX个名额"])
        self.assertEqual(data["hits"][0]["source_file"], "抖音k12相关违禁词大全.xlsx")

    def test_cli_file_input(self):
        p = self._run("--file", str(SAMPLE), "--format", "json")
        self.assertEqual(p.returncode, 0, p.stderr)
        data = json.loads(p.stdout)
        self.assertEqual(data["source"], str(SAMPLE))
        self.assertGreater(len(data["hits"]), 5)

    def test_cli_min_severity(self):
        p = self._run("--text", "保证提分，绝对", "--min-severity", "high", "--format", "json")
        data = json.loads(p.stdout)
        self.assertTrue(all(h["severity"] == "high" for h in data["hits"]))

    def test_cli_wordlist_id_filter(self):
        p = self._run("--text", "保证提分", "--wordlist-id", "live_redline_2026_06", "--format", "json")
        data = json.loads(p.stdout)
        self.assertTrue(all(h["wordlist_id"] == "live_redline_2026_06" for h in data["hits"]))
        self.assertEqual([w["id"] for w in data["summary"]["wordlists"]], ["live_redline_2026_06"])

    def test_cli_custom_wordlists(self):
        p = self._run("--text", "保证提分", "--wordlists",
                      "wordlists/live_redline_2026_06.json", "--format", "json")
        data = json.loads(p.stdout)
        self.assertEqual([w["id"] for w in data["summary"]["wordlists"]], ["live_redline_2026_06"])

    def test_cli_list(self):
        p = self._run("--list")
        rows = json.loads(p.stdout)
        self.assertEqual(sum(r["entries"] for r in rows), 1202)

    def test_cli_markdown_output(self):
        p = self._run("--text", "保证提分")
        self.assertIn("违规词检测结果", p.stdout)
        self.assertIn("k12_banned_words.json", p.stdout)
        self.assertIn("抖音k12相关违禁词大全.xlsx", p.stdout)

    def test_cli_no_input(self):
        p = self._run()
        self.assertEqual(p.returncode, 2)


if __name__ == "__main__":
    unittest.main(verbosity=2)
