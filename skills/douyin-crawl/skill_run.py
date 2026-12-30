#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
douyin-crawl 监控包装器（非交互，供 本地工作区 skill / 自动化调用）

用法:
  # 1) 解析单个抖音分享链接（免 cookie，无水印直链 + 标题 + 作者，不下载文件）
  python skill_run.py parse "8.76 lcA:/ 复制打开抖音  https://v.douyin.com/xxxx/"

  # 2) 拉取某抖音号的作品列表（免 cookie 仅 ~41 条；传 DOUYIN_COOKIE 可翻页拿全部）
  python skill_run.py user "<sec_uid 或主页链接>" [--count 20] [--pages 3]

环境变量:
  DOUYIN_COOKIE  登录态 cookie（可选）。填了可翻页拿全部作品 + 部分互动数据。
                 cookie 获取: 浏览器登录 douyin.com → F12 → Network → 任意接口 → 复制 Cookie 头。

输出: 纯 JSON（单行 / JSON 数组），便于下游落盘与推送。
"""
import argparse
import json
import os
import sys

# 让脚本能 import 同目录的 parser / user / sign
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from parser import parse_douyin  # noqa: E402
from user import resolve_sec_uid, fetch_user_video_page  # noqa: E402


def _run_parse(text: str) -> int:
    result = parse_douyin(text)
    out = {
        "aweme_id": result.aweme_id,
        "title": result.title,
        "author": result.author,
        "type": result.type,
        "source_url": result.source_url,
    }
    if result.type == "album":
        out["image_urls"] = result.image_urls
    else:
        out["video_url"] = result.video_url
    print(json.dumps(out, ensure_ascii=False))
    return 0


def _run_user(text: str, count: int, pages: int) -> int:
    cookie = os.environ.get("DOUYIN_COOKIE") or None
    sec_uid = resolve_sec_uid(text, cookie=cookie)
    collected = []
    cursor = 0
    for _ in range(max(1, pages)):
        page = fetch_user_video_page(sec_uid, cursor=cursor, count=count, cookie=cookie)
        for it in page.items:
            collected.append({
                "aweme_id": it.aweme_id,
                "desc": it.desc,
                "create_time": it.create_time,
                "play_url": it.play_url,
                "video_id": it.video_id,
                "duration": it.duration,
            })
        if not page.has_more:
            break
        cursor = page.max_cursor
    print(json.dumps({
        "sec_uid": sec_uid,
        "count": len(collected),
        "has_more": page.has_more,
        "works": collected,
    }, ensure_ascii=False))
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="douyin-crawl 监控包装器")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_parse = sub.add_parser("parse", help="解析单个分享链接（免 cookie）")
    p_parse.add_argument("text", help="抖音分享文本或链接")

    p_user = sub.add_parser("user", help="拉取抖音号作品列表")
    p_user.add_argument("text", help="sec_uid 或用户主页链接")
    p_user.add_argument("--count", type=int, default=20, help="每页条数(默认20)")
    p_user.add_argument("--pages", type=int, default=3, help="最多翻页数(默认3,免cookie实际仅第一页~41条)")

    args = ap.parse_args()
    if args.cmd == "parse":
        return _run_parse(args.text)
    if args.cmd == "user":
        return _run_user(args.text, args.count, args.pages)
    return 1


if __name__ == "__main__":
    sys.exit(main())
