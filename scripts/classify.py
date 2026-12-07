#!/usr/bin/env python3
"""给采集到的文章打标签，并抽取「问题/卡点」片段。

输入 : data/articles.jsonl
输出 : data/articles_tagged.jsonl, data/problems.jsonl, docs/stats.md
"""
import json
import os
import re
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
IN = os.path.join(ROOT, "data", "articles.jsonl")
OUT_TAG = os.path.join(ROOT, "data", "articles_tagged.jsonl")
OUT_PROB = os.path.join(ROOT, "data", "problems.jsonl")
OUT_STATS = os.path.join(ROOT, "docs", "stats.md")

# 技术栈：注意大小写，正文里大小写不统一
STACK_RULES = {
    "Electron": ["electron", "electronjs"],
    "Tauri": ["tauri", "rust 写", "rust写"],
    "Live2D": ["live2d", "cubism", "pixi-live2d", "live 2d"],
    "3D/Three.js": ["three.js", "threejs", "vrm", "@pixiv/three-vrm", "3d 桌宠", "3d桌宠"],
    "像素/Sprite": ["像素", "sprite", "精灵图", "逐帧"],
    "Python": ["python", "pyqt", "pyside", "tkinter"],
    "Unity": ["unity"],
}

# 主题：strong 命中 1 个即算，weak 需命中 >=2 个不同词
TOPIC_RULES = {
    "窗口与穿透": (["穿透", "置顶", "透明窗", "无边框", "setignoremouseevents", "点击穿透"], ["窗口"]),
    "渲染与动画": (["渲染", "贴图", "fps", "webgl", "canvas", "动画帧", "逐帧", "帧动画"], ["动画", "帧", "性能", "卡顿"]),
    "交互与命中": (["命中", "命中盒", "触摸", "拖拽", "拖动", "手势", "点击反应"], ["点击", "交互"]),
    "LLM与对话": (["大模型", "llm", "gpt", "deepseek", "提示词", "prompt", "agent", "tts", "语音"], ["对话"]),
    "素材与美术": (["立绘", "原画", "建模", "画师", "ai 绘图", "素材", "帧动画"], ["美术"]),
    "打包与发布": (["打包", "安装包", "exe", "pyinstaller", "签名", "构建"], ["发布"]),
    "盘点与推荐": (["盘点了", "hello github", "开源项目合集", "合集", "排行", "年度"], ["推荐", "star"]),
    "产品与运营": (["运营", "付费", "商业化", "用户增长", "变现"], ["用户", "需求", "产品"]),
}

# 相关性：标题+摘要里必须出现这些词之一，否则不算桌宠题材
RELEVANT_WORDS = ["桌宠", "桌面宠物", "桌面精灵", "看板娘", "live2d", "live 2d",
                  "虚拟主播", "vtuber", "数字人", "虚拟形象", "桌面挂件", "桌搭"]

PROBLEM_HINTS = ["踩坑", "踩的坑", "卡点", "报错", "坑", "解决", "不生效",
                 "失败", "不行", "没反应", "翻车", "error", "bug", "问题"]
DROP_HINTS = ["广告", "关注我", "点赞", "公众号", "扫码", "进群"]


def norm(s):
    return (s or "").lower()


def tag_article(a):
    text = norm(a.get("title", "") + " " + a.get("brief", "") + " " + a.get("body", ""))
    head = norm(a.get("title", "") + " " + a.get("brief", ""))

    relevant = any(w in head for w in RELEVANT_WORDS)

    stacks = [k for k, words in STACK_RULES.items() if any(w in text for w in words)]
    topics = []
    for k, (strong, weak) in TOPIC_RULES.items():
        if any(w in text for w in strong):
            topics.append(k)
        elif sum(1 for w in weak if w in text) >= 2:
            topics.append(k)
    return stacks, topics, relevant


def split_paras(body):
    parts = re.split(r"\n+", body or "")
    out = []
    for p in parts:
        p = p.strip(" -·\t")
        if 15 <= len(p) <= 400:
            out.append(p)
    return out


def extract_problems(a, limit=6):
    found = []
    for p in split_paras(a.get("body", "")):
        low = norm(p)
        if any(d in low for d in DROP_HINTS):
            continue
        if not any(h in low for h in PROBLEM_HINTS):
            continue
        # 只要带具体技术词的，避免"这个问题很严重"这种空话
        if not any(w in low for ws in STACK_RULES.values() for w in ws) and \
           not any(k in p for k in ["穿透", "窗口", "气泡", "帧", "模型", "打包", "接口"]):
            continue
        found.append(p[:140] + ("…" if len(p) > 140 else ""))
        if len(found) >= limit:
            break
    return found


def main():
    rows = [json.loads(l) for l in open(IN, encoding="utf-8") if l.strip()]
    tag_rows, prob_rows = [], []

    for a in rows:
        stacks, topics, relevant = tag_article(a)
        a["stacks"] = stacks
        a["topics"] = topics
        a["relevant"] = relevant
        tag_rows.append(a)
        for i, p in enumerate(extract_problems(a)):
            prob_rows.append({
                "article_id": a["id"],
                "title": a["title"],
                "url": a["url"],
                "stacks": stacks,
                "topics": topics,
                "snippet": p,
            })

    with open(OUT_TAG, "w", encoding="utf-8") as f:
        for r in tag_rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    with open(OUT_PROB, "w", encoding="utf-8") as f:
        for r in prob_rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    stack_c = Counter(s for a in tag_rows for s in a["stacks"])
    topic_c = Counter(t for a in tag_rows for t in a["topics"])
    ok = sum(1 for a in tag_rows if a.get("body_status") == "ok")
    unknown = sum(1 for a in tag_rows if not a["stacks"] and not a["topics"])
    rel = sum(1 for a in tag_rows if a.get("relevant"))

    lines = ["# 采集统计", "",
             f"- 文章总数：{len(tag_rows)}",
             f"- 正文抓取成功：{ok}",
             f"- 桌宠题材相关：{rel}",
             f"- 桌面开发通用（非桌宠题材）：{len(tag_rows) - rel}",
             f"- 未命中任何标签：{unknown}",
             f"- 抽取到的问题片段：{len(prob_rows)}", "",
             "## 技术栈分布", "", "| 技术栈 | 篇数 |", "|---|---|"]
    for k, v in stack_c.most_common():
        lines.append(f"| {k} | {v} |")
    lines += ["", "## 主题分布", "", "| 主题 | 篇数 |", "|---|---|"]
    for k, v in topic_c.most_common():
        lines.append(f"| {k} | {v} |")
    open(OUT_STATS, "w", encoding="utf-8").write("\n".join(lines) + "\n")

    print(f"articles {len(tag_rows)} | problems {len(prob_rows)} | untagged {unknown}")
    print("stacks:", dict(stack_c))
    print("topics:", dict(topic_c))


if __name__ == "__main__":
    main()
