#!/usr/bin/env python3
"""生成一个自包含的静态查询页：site/index.html（数据内嵌，双击能开，也能挂 GitHub Pages）。"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SITE = os.path.join(ROOT, "site")


def load_jsonl(p):
    return [json.loads(l) for l in open(p, encoding="utf-8") if l.strip()]


def slim_pitfalls():
    data = json.load(open(os.path.join(ROOT, "data", "pitfalls.json"), encoding="utf-8"))
    cats = {c["id"]: c["name"] for c in data["categories"]}
    out = []
    for i in data["items"]:
        out.append({
            "id": i["id"], "title": i["title"],
            "cat": cats.get(i["category"], i["category"]),
            "symptom": i["symptom"], "cause": i["root_cause"],
            "fix": i["fix"], "verify": i["verify"],
            "stack": i["stack"], "tags": i.get("tags", []),
        })
    return out


def slim_articles():
    arts = load_jsonl(os.path.join(ROOT, "data", "articles_tagged.jsonl"))
    out = []
    for a in arts:
        out.append({
            "id": a["id"], "title": a["title"], "url": a["url"],
            "brief": a.get("brief", ""), "stacks": a["stacks"],
            "topics": a["topics"], "diggs": a.get("diggs", 0),
            "ctime": a.get("ctime"), "rel": bool(a.get("relevant")),
        })
    return out


def slim_problems():
    """只保留桌宠题材文章里的片段，避免把通用 Electron 教程的问题混进来。"""
    arts = load_jsonl(os.path.join(ROOT, "data", "articles_tagged.jsonl"))
    pet_ids = {a["id"] for a in arts if a.get("relevant")}
    probs = load_jsonl(os.path.join(ROOT, "data", "problems.jsonl"))
    return [{"snippet": p["snippet"], "title": p["title"], "url": p["url"],
             "topics": p["topics"], "stacks": p["stacks"]}
            for p in probs if p["article_id"] in pet_ids]


HTML = r"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>桌宠问题库</title>
<style>
:root{--bg:#0f1420;--card:#182031;--line:#243044;--fg:#e8edf7;--dim:#8fa0bd;--acc:#4da3ff;--warn:#ffb454}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--fg);font:15px/1.65 -apple-system,BlinkMacSystemFont,"PingFang SC","Microsoft YaHei",sans-serif}
.wrap{max-width:860px;margin:0 auto;padding:18px 14px 60px}
h1{font-size:20px;margin:0 0 4px}
.sub{color:var(--dim);font-size:13px;margin-bottom:16px}
input{width:100%;padding:12px 14px;border-radius:10px;border:1px solid var(--line);background:var(--card);color:var(--fg);font-size:16px;outline:none}
input:focus{border-color:var(--acc)}
.tabs{display:flex;gap:8px;margin:14px 0 6px;flex-wrap:wrap}
.tab{padding:7px 14px;border-radius:99px;border:1px solid var(--line);background:transparent;color:var(--dim);cursor:pointer;font-size:14px}
.tab.on{background:var(--acc);border-color:var(--acc);color:#04101f;font-weight:600}
.chips{display:flex;gap:6px;flex-wrap:wrap;margin:10px 0 16px}
.chip{padding:4px 10px;border-radius:99px;border:1px solid var(--line);color:var(--dim);font-size:12px;cursor:pointer;background:transparent}
.chip.on{background:#1e3a5f;border-color:var(--acc);color:var(--acc)}
.card{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:14px 16px;margin-bottom:12px}
.card h3{margin:0 0 8px;font-size:16px;line-height:1.45}
.card h3 a{color:var(--fg);text-decoration:none}
.card h3 a:hover{color:var(--acc)}
.row{margin:5px 0;font-size:14px}
.k{color:var(--acc);font-weight:600;margin-right:4px}
.k.cause{color:var(--warn)}
.k.verify{color:#68d391}
.meta{color:var(--dim);font-size:12px;margin-top:8px}
.mark{background:#3d2f00;color:#ffd97a;border-radius:3px;padding:0 2px}
.empty{color:var(--dim);text-align:center;padding:40px 0}
.count{color:var(--dim);font-size:13px;margin-bottom:10px}
.foot{color:var(--dim);font-size:12px;margin-top:30px;border-top:1px solid var(--line);padding-top:14px}
</style>
</head>
<body>
<div class="wrap">
  <h1>桌宠问题库</h1>
  <div class="sub">自己的踩坑 + 掘金公开文章索引。输入关键词，比如「穿透」「帧」「打包」。</div>
  <input id="q" placeholder="搜问题、现象、技术栈…" autocomplete="off">
  <div class="tabs" id="tabs">
    <button class="tab on" data-t="pit">我的踩坑 · <span id="c-pit"></span></button>
    <button class="tab" data-t="prob">别人踩的坑 · <span id="c-prob"></span></button>
    <button class="tab" data-t="art">文章索引 · <span id="c-art"></span></button>
  </div>
  <div class="chips" id="chips"></div>
  <div class="count" id="count"></div>
  <div id="list"></div>
  <div class="foot">
    数据来源：本机项目调试记录 + 掘金公开文章（仅存标题、链接、摘要）。
    文章正文不转载，点标题回原文。<br>
    采集脚本与原始数据见仓库 <code>pet-kb</code>。
  </div>
</div>
<script id="data" type="application/json">__DATA__</script>
<script>
const D = JSON.parse(document.getElementById('data').textContent);
const PITS = D.pitfalls, PROBS = D.problems, ARTS = D.articles;
let tab = 'pit', chip = '';

document.getElementById('c-pit').textContent = PITS.length;
document.getElementById('c-prob').textContent = PROBS.length;
document.getElementById('c-art').textContent = ARTS.length;

const qs = new URLSearchParams(location.search);
if (qs.get('q')) document.getElementById('q').value = qs.get('q');
if (qs.get('t')) tab = qs.get('t');

function esc(s){return String(s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]))}
function hl(text, words){
  let out = esc(text);
  words.forEach(w=>{
    if(!w) return;
    const re = new RegExp('('+w.replace(/[.*+?^${}()|[\]\\]/g,'\\$&')+')','gi');
    out = out.replace(re,'<span class="mark">$1</span>');
  });
  return out;
}
function words(){return document.getElementById('q').value.trim().toLowerCase().split(/\s+/).filter(Boolean)}

function match(text, ws){const t=text.toLowerCase();return ws.every(w=>t.includes(w))}

function renderChips(){
  let pool = new Set();
  if(tab==='pit') PITS.forEach(p=>p.stack.forEach(s=>pool.add(s)));
  if(tab==='prob') PROBS.forEach(p=>p.stacks.forEach(s=>pool.add(s)));
  if(tab==='art') ARTS.forEach(a=>a.stacks.forEach(s=>pool.add(s)));
  let topics = new Set();
  if(tab==='art') ARTS.forEach(a=>a.topics.forEach(t=>topics.add(t)));
  if(tab==='prob') PROBS.forEach(p=>p.topics.forEach(t=>topics.add(t)));
  const all = [...pool, ...topics];
  document.getElementById('chips').innerHTML = all.map(c=>
    `<button class="chip${chip===c?' on':''}" data-c="${esc(c)}">${esc(c)}</button>`).join('');
  document.querySelectorAll('.chip').forEach(el=>el.onclick=()=>{
    chip = (chip===el.dataset.c)?'':el.dataset.c; renderChips(); render();
  });
}

function render(){
  const ws = words();
  const box = document.getElementById('list');
  let rows = [];

  if(tab==='pit'){
    rows = PITS.filter(p=>{
      const blob = [p.title,p.symptom,p.cause,p.fix,p.verify,p.cat,...p.stack,...p.tags].join(' ');
      return match(blob, ws) && (!chip || p.stack.includes(chip));
    }).map(p=>{
      const hit = !ws.length || match(p.title+' '+p.symptom, ws);
      return `<div class="card">
        <h3>${hl(p.title, ws)} <span class="meta" style="display:inline">${esc(p.id)} · ${esc(p.cat)}</span></h3>
        <div class="row"><span class="k">现象</span>${hl(p.symptom, ws)}</div>
        <div class="row"><span class="k cause">根因</span>${hl(p.cause, ws)}</div>
        <div class="row"><span class="k">解法</span>${hl(p.fix, ws)}</div>
        <div class="row"><span class="k verify">验证</span>${hl(p.verify, ws)}</div>
        <div class="meta">${esc(p.stack.join(' · '))}</div>
      </div>`;
    });
  }

  if(tab==='prob'){
    rows = PROBS.filter(p=>{
      const blob = [p.snippet,p.title,...p.topics,...p.stacks].join(' ');
      return match(blob, ws) && (!chip || p.stacks.includes(chip) || p.topics.includes(chip));
    }).map(p=>`<div class="card">
        <div class="row">${hl(p.snippet, ws)}</div>
        <div class="meta">出自 <a href="${esc(p.url)}" target="_blank" rel="noopener" style="color:var(--acc)">${esc(p.title)}</a></div>
      </div>`);
  }

  if(tab==='art'){
    rows = ARTS.filter(a=>{
      const blob = [a.title,a.brief,...a.stacks,...a.topics].join(' ');
      return match(blob, ws) && (!chip || a.stacks.includes(chip) || a.topics.includes(chip));
    }).sort((x,y)=>(y.diggs||0)-(x.diggs||0)).map(a=>{
      const d = a.ctime? new Date(a.ctime*1000).toISOString().slice(0,7):'';
      return `<div class="card">
        <h3><a href="${esc(a.url)}" target="_blank" rel="noopener">${hl(a.title, ws)}</a></h3>
        <div class="row">${hl(a.brief, ws)}</div>
        <div class="meta">${esc(a.stacks.join(' · '))} — ${esc(a.topics.join(' · '))} — ${d} · ♥${a.diggs||0}${a.rel?'':' · 通用参考'}</div>
      </div>`;
    });
  }

  document.getElementById('count').textContent = `共 ${rows.length} 条`;
  box.innerHTML = rows.length? rows.join('') : '<div class="empty">没搜到。换个词试试，或者去掉筛选。</div>';

  document.querySelectorAll('.tab').forEach(el=>el.classList.toggle('on', el.dataset.t===tab));
  const u = new URL(location); u.searchParams.set('q', document.getElementById('q').value);
  u.searchParams.set('t', tab); history.replaceState(null,'',u);
}

document.getElementById('q').oninput = render;
document.querySelectorAll('.tab').forEach(el=>el.onclick=()=>{tab=el.dataset.t;chip='';renderChips();render();});
renderChips(); render();
</script>
</body>
</html>
"""


def main():
    os.makedirs(SITE, exist_ok=True)
    data = {"pitfalls": slim_pitfalls(), "problems": slim_problems(), "articles": slim_articles()}
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    payload = payload.replace("</", "<\\/")
    html = HTML.replace("__DATA__", payload)
    out = os.path.join(SITE, "index.html")
    open(out, "w", encoding="utf-8").write(html)
    print(f"写 {out}  {len(html)/1024:.0f} KB")
    print(f"踩坑 {len(data['pitfalls'])} | 片段 {len(data['problems'])} | 文章 {len(data['articles'])}")


if __name__ == "__main__":
    main()
