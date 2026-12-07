# 桌宠问题库（pet-kb）

把「桌宠这个题材」上的**公开文章**和「自己踩过的坑」整理成结构化数据，
用来回答两类问题：

- 别人是怎么做这块的？（透明窗穿透、动画帧、Live2D 加载、素材生成……）
- 这个问题别人踩过吗？怎么解的？

## 数据从哪来

| 来源 | 内容 | 存什么 |
|---|---|---|
| 掘金公开文章 | 关键词搜到的桌宠 / Live2D / Electron 相关文章 | 标题、链接、摘要、正文纯文本（截断 4000 字）、热度、时间 |
| 自己的项目 | Whale-Pet 开发过程中真实遇到并解决的问题 | 现象 / 根因 / 解法 / 验证方式 |

**只取公开可访问的内容，不绕过付费墙，不镜像全文做二次分发。**
正文只用于本地打标签和抽片段，产出物里只保留标题、链接、摘要和短片段。

## 目录

```
pet-kb/
├── data/
│   ├── articles.jsonl        采集原始结果（含正文）
│   ├── articles_tagged.jsonl 打过标签的
│   ├── problems.jsonl        从正文抽出来的问题片段
│   └── pitfalls.json         自己的踩坑库（手工整理，最值钱的部分）
├── scripts/
│   ├── collect_juejin.py     采集
│   ├── classify.py           打标签 + 抽问题
│   ├── build_kb.py           生成 docs
│   └── export_site.py        生成查询页
├── docs/
│   ├── index.md              按主题分组的文章索引
│   ├── pitfalls.md           踩坑库可读版
│   ├── problems.md           别人踩的坑
│   ├── stats.md              采集统计
│   └── index.html            查询页（Pages 入口）
└── site/index.html           查询页（同 docs 里那份）
```

## 怎么跑

```bash
cd scripts
python3 collect_juejin.py    # 抓文章，约 3-6 分钟
python3 classify.py          # 打标签、抽问题片段
python3 build_kb.py          # 生成 docs/*.md
```

纯标准库，不需要装任何依赖。

## 标签体系

**技术栈**：Electron / Tauri / Live2D / 3D(Three.js) / 像素-Sprite / Python / Unity / Web

**主题**：窗口与穿透 / 渲染与动画 / 交互与命中 / LLM与对话 / 素材与美术 / 打包与发布 / 产品与运营 / 盘点与推荐

## 已知限制

- 标签靠关键词规则，不是模型分类，会有漏判；`stats.md` 里会显示「未命中任何标签」的篇数。
- 掘金反爬会让部分正文抓取失败，脚本会记录 `body_status`，失败的不影响其他篇。
- 正文截断 4000 字，长文的尾部问题抓不到。
- 「问题片段」是启发式抽取，需要人工过一遍才知道哪条有价值。

## 在线查询页

`docs/index.html` 是自包含的查询页（数据内嵌，57 KB，双击就能开）。
推到 GitHub 后开 Pages（main 分支 /docs 目录），得到公开链接。

## 下一步能做什么

- 把 problems.jsonl 人工筛一遍，合成统一的「问题 → 解法」表（这才是能查的东西）。
- 接一个模型做分类，替掉关键词规则。
- 做成能问答的检索（需要向量库，最后一步再做）。
