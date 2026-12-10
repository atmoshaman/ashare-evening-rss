#!/usr/bin/env python3
"""Build feed.xml (RSS 2.0) and static pages from posts/YYYY-MM-DD.md."""
import html
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path
from email.utils import format_datetime

ROOT = Path(__file__).resolve().parent
POSTS = ROOT / "posts"
BASE = "https://atmoshaman.github.io/ashare-evening-rss/"
CST = timezone(timedelta(hours=8))

TITLE = "A股盘后简报"
DESC = "每天傍晚的A股盘后简报：重要公告、龙虎榜、板块趋势与活跃资金方向。不构成投资建议。"

def rfc822(dt):
    return format_datetime(dt)

def post_time(date_str, text):
    m = re.search(r"数据截至(?:约)?\s*(?:\d{4}-\d{2}-\d{2}\s*)?(\d{1,2}):(\d{2})", text)
    if not m:
        m = re.search(r"数据截至(?:约)?\s*\d{1,2}月\d{1,2}日\s*(\d{1,2}):(\d{2})", text)
    hh, mm = (int(m.group(1)), int(m.group(2))) if m else (18, 0)
    d = datetime.strptime(date_str, "%Y-%m-%d")
    return datetime(d.year, d.month, d.day, hh, mm, tzinfo=CST)

def inline(s):
    return html.escape(s, quote=False)

def to_html(text):
    lines = text.strip().splitlines()
    out = []
    in_list = False
    para = []

    def flush_para():
        nonlocal para
        if para:
            out.append("<p>" + "<br>\n".join(inline(x) for x in para) + "</p>")
            para = []

    def close_list():
        nonlocal in_list
        if in_list:
            out.append("</ul>")
            in_list = False

    section = re.compile(r"^[一二三四五六七八九十]+、")
    for ln in lines:
        s = ln.rstrip()
        if not s.strip():
            flush_para()
            close_list()
            continue
        if s.lstrip().startswith("- "):
            flush_para()
            if not in_list:
                out.append("<ul>")
                in_list = True
            out.append("<li>" + inline(s.lstrip()[2:]) + "</li>")
            continue
        close_list()
        if section.match(s.strip()) and len(s.strip()) < 40:
            flush_para()
            out.append("<h2>" + inline(s.strip()) + "</h2>")
            continue
        para.append(s)
    flush_para()
    close_list()
    return "\n".join(out)

def page(title, body_html):
    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title>
<link rel="alternate" type="application/rss+xml" title="{TITLE}" href="{BASE}feed.xml">
<style>
body {{ font-family: -apple-system, "PingFang SC", "Noto Sans SC", "Microsoft YaHei", sans-serif;
  max-width: 760px; margin: 2rem auto; padding: 0 1rem; line-height: 1.7; color: #222; }}
h1 {{ font-size: 1.4rem; }}
h2 {{ font-size: 1.15rem; margin-top: 1.6rem; }}
a {{ color: #0b57d0; }}
.meta {{ color: #666; font-size: .9rem; }}
</style>
</head>
<body>
{body_html}
</body>
</html>
"""

def main():
    posts = []
    for p in sorted(POSTS.glob("????-??-??.md")):
        text = p.read_text(encoding="utf-8").strip() + "\n"
        date = p.stem
        first = text.splitlines()[0].strip()
        title = first.strip("【】")
        posts.append((date, title, text, post_time(date, text)))
    posts.sort(key=lambda x: x[3], reverse=True)

    items = []
    index_rows = []
    for date, title, text, dt in posts:
        body = to_html(text)
        url = f"{BASE}{date}.html"
        (ROOT / f"{date}.html").write_text(page(title, f"<p class='meta'><a href='{BASE}'>{TITLE}</a> · <a href='{BASE}feed.xml'>RSS</a></p>\n" + body), encoding="utf-8")
        desc = ""
        for ln in text.splitlines():
            if ln.startswith("结论先说"):
                desc = ln
                break
        items.append(f"""    <item>
      <title>{html.escape(title)}</title>
      <link>{url}</link>
      <guid isPermaLink="false">ashare-evening-{date}</guid>
      <pubDate>{rfc822(dt)}</pubDate>
      <description>{html.escape(desc or title)}</description>
      <content:encoded><![CDATA[
{body}
]]></content:encoded>
    </item>""")
        index_rows.append(f"<li><a href='{date}.html'>{html.escape(title)}</a></li>")

    now = datetime.now(CST)
    feed = f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom" xmlns:content="http://purl.org/rss/1.0/modules/content/">
  <channel>
    <title>{TITLE}</title>
    <link>{BASE}</link>
    <description>{html.escape(DESC)}</description>
    <language>zh-cn</language>
    <lastBuildDate>{rfc822(now)}</lastBuildDate>
    <atom:link href="{BASE}feed.xml" rel="self" type="application/rss+xml"/>
{chr(10).join(items)}
  </channel>
</rss>
"""
    (ROOT / "feed.xml").write_text(feed, encoding="utf-8")
    index_body = f"""<h1>{TITLE}</h1>
<p>订阅地址：<a href="{BASE}feed.xml">{BASE}feed.xml</a></p>
<p>{html.escape(DESC)}</p>
<ul>
{chr(10).join(index_rows)}
</ul>
"""
    (ROOT / "index.html").write_text(page(TITLE, index_body), encoding="utf-8")
    print(f"built {len(posts)} items")

if __name__ == "__main__":
    main()
