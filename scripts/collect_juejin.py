#!/usr/bin/env python3
"""采集掘金公开文章：桌宠 / 桌面宠物 / Live2D / Electron 透明窗 相关。

只取公开可访问的文章，只存标题、链接、摘要与正文纯文本（截断），
不镜像全文、不绕过付费墙。输出 data/articles.jsonl。
"""
import json
import re
import time
import html
import urllib.request
import urllib.parse
import os

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")
API = "https://api.juejin.cn/search_api/v1/search"
OUT = os.path.join(os.path.dirname(__file__), "..", "data", "articles.jsonl")

QUERIES = [
    "桌宠", "桌面宠物", "Live2D", "Electron 透明窗口",
    "桌宠 开源", "Electron 桌宠", "虚拟主播 Live2D",
]

HDR = {"User-Agent": UA, "Accept": "application/json, text/html", "Referer": "https://juejin.cn/"}


def fetch(url, timeout=25):
    req = urllib.request.Request(url, headers=HDR)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def search(query, limit=20):
    q = urllib.parse.quote(query)
    url = (f"{API}?query={q}&id_type=0&cursor=0&limit={limit}"
           f"&search_type=0&sort_type=0&version=1")
    try:
        data = json.loads(fetch(url))
    except Exception as e:
        print(f"  [search fail] {query}: {e}")
        return []
    if data.get("err_no") != 0:
        print(f"  [search err] {query}: {data.get('err_msg')}")
        return []
    out = []
    for item in data.get("data") or []:
        m = item.get("result_model") or {}
        ai = m.get("article_info") or {}
        if not ai.get("article_id"):
            continue
        out.append({
            "id": str(ai["article_id"]),
            "title": ai.get("title", "").strip(),
            "brief": (ai.get("brief_content") or "").strip(),
            "url": f"https://juejin.cn/post/{ai['article_id']}",
            "ctime": ai.get("ctime"),
            "views": ai.get("view_count") or 0,
            "diggs": ai.get("digg_count") or 0,
            "collects": ai.get("collect_count") or 0,
            "comments": ai.get("comment_count") or 0,
            "query": query,
        })
    return out


def strip_html(s):
    s = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", s, flags=re.S | re.I)
    s = re.sub(r"<br\s*/?>", "\n", s, flags=re.I)
    s = re.sub(r"</(p|div|li|h[1-6])>", "\n", s, flags=re.I)
    s = re.sub(r"<[^>]+>", " ", s)
    s = html.unescape(s)
    s = re.sub(r"[ \t\u00a0]+", " ", s)
    s = re.sub(r"\n{3,}", "\n\n", s)
    return s.strip()


def get_body(article_id):
    """从文章页提取 web_html_content，转纯文本，截断到 4000 字。"""
    try:
        t = fetch(f"https://juejin.cn/post/{article_id}", timeout=25).decode("utf-8", "ignore")
    except Exception as e:
        return "", f"page-fail: {e}"
    # web_html_content:"...json 转义的 html..."
    m = re.search(r'web_html_content:"((?:[^"\\]|\\.)*)"', t)
    if not m:
        return "", "no web_html_content"
    raw = m.group(1)
    try:
        page_html = json.loads('"' + raw + '"')
    except Exception:
        page_html = raw
    text = strip_html(page_html)
    return text[:4000], "ok"


def main():
    seen = {}
    for q in QUERIES:
        print(f"[search] {q}")
        for a in search(q):
            if a["id"] not in seen:
                seen[a["id"]] = a
        time.sleep(1.5)

    print(f"去重后 {len(seen)} 篇，开始取正文")
    rows = []
    for i, a in enumerate(seen.values(), 1):
        body, status = get_body(a["id"])
        a["body"] = body
        a["body_status"] = status
        a["body_len"] = len(body)
        a.pop("query", None)
        rows.append(a)
        print(f"  {i:>3}/{len(seen)} {status:<22} {a['body_len']:>5}B  {a['title'][:36]}")
        time.sleep(1.2)

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    ok = sum(1 for r in rows if r["body_status"] == "ok")
    print(f"\n写入 {OUT}\n成功 {ok}/{len(rows)}")


if __name__ == "__main__":
    main()
