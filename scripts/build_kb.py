#!/usr/bin/env python3
"""生成可读产出：docs/index.md（按主题分组的文章清单）+ docs/pitfalls.md（踩坑库）。"""
import json
import os
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
TAG = os.path.join(ROOT, "data", "articles_tagged.jsonl")
PROB = os.path.join(ROOT, "data", "problems.jsonl")
PIT = os.path.join(ROOT, "data", "pitfalls.json")
DOCS = os.path.join(ROOT, "docs")


def load_jsonl(p):
    return [json.loads(l) for l in open(p, encoding="utf-8") if l.strip()]


def fmt_ts(ts):
    import datetime
    try:
        return datetime.datetime.fromtimestamp(int(ts)).strftime("%Y-%m")
    except Exception:
        return "-"


def build_index(arts):
    """分两部分：桌宠题材的按主题分组；桌面开发通用的单独列，不进主题。"""
    pet = [a for a in arts if a.get("relevant")]
    gen = [a for a in arts if not a.get("relevant")]

    by_topic = defaultdict(list)
    for a in pet:
        for t in a["topics"] or ["未分类"]:
            by_topic[t].append(a)

    order = ["窗口与穿透", "渲染与动画", "交互与命中", "LLM与对话",
             "素材与美术", "打包与发布", "产品与运营", "盘点与推荐", "未分类"]
    keys = [k for k in order if k in by_topic] + [k for k in by_topic if k not in order]

    lines = ["# 桌宠文章索引", "",
             f"共 {len(arts)} 篇。其中桌宠题材 {len(pet)} 篇（按主题分组），"
             f"桌面开发通用参考 {len(gen)} 篇（单独列，不当桌宠资料）。", ""]

    for k in keys:
        items = sorted(by_topic[k], key=lambda x: -(x.get("diggs") or 0))
        lines += [f"## {k}（{len(items)} 篇）", ""]
        for a in items:
            stack = " · ".join(a["stacks"]) if a["stacks"] else "-"
            lines.append(f"- [{a['title']}]({a['url']}) — {stack} — {fmt_ts(a['ctime'])} · ♥{a.get('diggs', 0)}")
            if a.get("brief"):
                lines.append(f"  - {a['brief'][:90]}")
        lines.append("")

    lines += ["---", "", "## 桌面开发通用参考（非桌宠题材）", "",
              "这些是 Electron / Tauri / 窗口 / 打包的通用文章，遇到具体技术问题时可查，"
              "但不代表它们在讲桌宠。", ""]
    for a in sorted(gen, key=lambda x: -(x.get("diggs") or 0)):
        stack = " · ".join(a["stacks"]) if a["stacks"] else "-"
        lines.append(f"- [{a['title']}]({a['url']}) — {stack} — ♥{a.get('diggs', 0)}")
    lines.append("")

    open(os.path.join(DOCS, "index.md"), "w", encoding="utf-8").write("\n".join(lines) + "\n")


def build_pitfalls():
    data = json.load(open(PIT, encoding="utf-8"))
    cats = {c["id"]: c["name"] for c in data["categories"]}
    lines = ["# 踩坑库", "",
             f"来自 {data['meta']['source_project']}，{len(data['items'])} 条。", "",
             "每条按「现象 → 根因 → 解法 → 验证」写，验证一栏是当时真的做过的那步。", ""]
    for cid, cname in cats.items():
        items = [i for i in data["items"] if i["category"] == cid]
        if not items:
            continue
        lines += [f"## {cname}", ""]
        for i in items:
            lines += [f"### {i['id']} · {i['title']}", "",
                      f"- **现象**：{i['symptom']}",
                      f"- **根因**：{i['root_cause']}",
                      f"- **解法**：{i['fix']}",
                      f"- **验证**：{i['verify']}",
                      f"- **栈**：{' / '.join(i['stack'])}", ""]
    # 未分类的兜底
    for i in data["items"]:
        if i["category"] not in cats:
            lines += [f"### {i['id']} · {i['title']}", "",
                      f"- **现象**：{i['symptom']}",
                      f"- **解法**：{i['fix']}", ""]
    open(os.path.join(DOCS, "pitfalls.md"), "w", encoding="utf-8").write("\n".join(lines) + "\n")


def build_problems(arts):
    """掘金文章里抽出来的问题片段，按主题分组。"""
    probs = load_jsonl(PROB)
    pet_ids = {a["id"] for a in arts if a.get("relevant")}
    probs = [p for p in probs if p["article_id"] in pet_ids]
    by_topic = defaultdict(list)
    for p in probs:
        for t in p["topics"] or ["未分类"]:
            by_topic[t].append(p)
    order = ["窗口与穿透", "渲染与动画", "交互与命中", "LLM与对话",
             "素材与美术", "打包与发布", "产品与运营"]
    lines = ["# 别人踩过的坑（来自掘金公开文章片段）", "",
             f"共 {len(probs)} 条，按主题分组。**这些是原文片段，不是我的经验**，"
             "自己的踩坑见 `pitfalls.md`。", "",
             "> 用途：查「这个现象别人遇到过吗」。点标题看全文，片段只是摘要。", ""]
    for k in order:
        if k not in by_topic:
            continue
        lines += [f"## {k}（{len(by_topic[k])} 条）", ""]
        for p in by_topic[k]:
            lines.append(f"- {p['snippet']}")
            lines.append(f"  - 出自 [{p['title'][:50]}]({p['url']})")
        lines.append("")
    open(os.path.join(DOCS, "problems.md"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
    return len(probs)


def main():
    os.makedirs(DOCS, exist_ok=True)
    arts = load_jsonl(TAG)
    build_index(arts)
    build_pitfalls()
    n = build_problems(arts)
    print(f"index: {len(arts)} 篇 | pitfalls: ok | problems: {n} 条（仅桌宠题材）")


if __name__ == "__main__":
    main()
