"""Build org-chart.html from roles.csv. Run: python3 build_org_chart.py"""

import csv
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent

TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Sinaloa Cartel roles, 2016–2024</title>
<style>
:root{color-scheme:light dark;--page:#f9f9f9;--surface:#fff;--ink:#191919;--ink2:#5f5f5f;--line:#dedede;
--commands:#257de0;--pays:#f47230;--contracts:#00b894;--allied:#f2a600;--focus:#257de0}
@media (prefers-color-scheme:dark){:root{--page:#0b0b0b;--surface:#191919;--ink:#efefef;--ink2:#a5a5a5;--line:#383838;
--commands:#338ced;--pays:#e76624;--contracts:#00a888;--allied:#d28e05;--focus:#338ced}}
*{box-sizing:border-box}
body{margin:0;background:var(--page);color:var(--ink);font:15px/1.5 system-ui,sans-serif}
header,main{max-width:1500px;margin:0 auto;padding:0 20px}
header{padding-top:24px}h1{font-size:26px;margin:0 0 4px;text-wrap:balance}
header p{margin:0 0 10px;max-width:78ch;color:var(--ink2)}
.bar{display:flex;flex-wrap:wrap;gap:8px 20px;align-items:center;margin:14px 0}
.bar fieldset{border:0;padding:0;margin:0;display:flex;flex-wrap:wrap;gap:4px 14px;align-items:center}
.bar legend{float:left;margin-right:10px;color:var(--ink2)}
label{display:inline-flex;gap:6px;align-items:center;cursor:pointer;min-height:28px}
select,button.plain{font:inherit;color:inherit;background:var(--surface);border:1px solid var(--line);border-radius:6px;padding:4px 10px;min-height:32px}
.key svg{width:30px;height:10px;display:block}
.layout{display:grid;grid-template-columns:minmax(0,1fr) 320px;gap:20px;align-items:start;padding-bottom:40px}
.scroll{overflow-x:auto;background:var(--surface);border:1px solid var(--line);border-radius:10px}
#chart{display:grid;grid-template-columns:repeat(auto-fit,minmax(255px,1fr));gap:16px;align-items:start}
.faction{background:var(--surface);border:1px solid var(--line);border-radius:10px;padding:14px;min-width:0}
.faction h2{font-size:16px;margin:0}.faction>p{margin:0 0 12px;font-size:13px;color:var(--ink2)}
.tree,.tree ul{list-style:none;margin:0;padding:0}.tree ul{margin-left:13px}
.tree li{position:relative;padding-top:7px}
.tree ul>li{padding-left:17px}
.tree ul>li::before{content:"";position:absolute;left:0;top:0;width:15px;height:23px;border:0 var(--st) var(--c);border-width:0 0 2.5px 2.5px;border-bottom-left-radius:7px}
.tree ul>li:not(:last-child)::after{content:"";position:absolute;left:0;top:16px;bottom:0;border-left:1px solid var(--line)}
.node{font:inherit;font-size:13.5px;line-height:1.3;text-align:left;color:var(--ink);background:var(--surface);border:1px solid var(--ink2);border-radius:7px;padding:6px 9px;min-height:32px;cursor:pointer;max-width:100%}
.node.old{border-style:dashed}
.node:hover,.node.sel{border-color:var(--focus);box-shadow:0 0 0 2px var(--focus)}
.node:focus-visible,select:focus-visible,button:focus-visible,input:focus-visible,a:focus-visible,.scroll:focus-visible{outline:3px solid var(--focus);outline-offset:2px}
.cross{display:flex;gap:7px;align-items:baseline;font-size:12.5px;color:var(--ink2);margin:4px 0 0 4px}
.cross i{flex:none;width:18px;border-top:2.5px var(--st) var(--c);transform:translateY(-4px)}
.note{font-size:12px;color:var(--ink2);margin-left:6px}
aside{background:var(--surface);border:1px solid var(--line);border-radius:10px;padding:16px;position:sticky;top:12px;max-height:calc(100vh - 24px);overflow:auto}
aside h2{font-size:18px;margin:0}aside .sub{color:var(--ink2);margin:0 0 10px}aside h3{font-size:14px;margin:14px 0 4px}
aside ul{margin:0;padding-left:18px}aside li{margin-bottom:6px}
a{color:var(--focus)}
table{border-collapse:collapse;width:100%;font-size:13.5px}th,td{text-align:left;padding:6px 10px;border-bottom:1px solid var(--line);vertical-align:top}
[hidden]{display:none!important}
@media (max-width:980px){.layout{grid-template-columns:minmax(0,1fr)}aside{position:static;max-height:none}}
@media (prefers-reduced-motion:reduce){*{transition:none!important}}
</style>
</head>
<body>
<header>
<h1>Who answered to whom in the Sinaloa Cartel</h1>
<p>Roles and links found in public sources, mainly for January 2016 to July 2024. There is no single box at the top because sources disagree on who led. Each role sits under the one it was linked to. Select a role for sources.</p>
<div class="bar">
<fieldset id="rels"><legend>Link</legend></fieldset>
<label>Period <select id="period"><option value="all">All evidence</option><option value="in">2016–2024 only</option></select></label>
<label>Confidence <select id="conf"><option value="1">All</option><option value="2">Medium and high</option><option value="3">High only</option></select></label>
<button class="plain" id="view" aria-pressed="false">Show as table</button>
</div>
<div class="bar key" aria-label="Line styles">
<span>Confidence in the link:</span>
<label><svg aria-hidden="true"><line x1="0" y1="5" x2="30" y2="5" stroke="currentColor" stroke-width="2"/></svg>high</label>
<label><svg aria-hidden="true"><line x1="0" y1="5" x2="30" y2="5" stroke="currentColor" stroke-width="2" stroke-dasharray="8 4"/></svg>medium</label>
<label><svg aria-hidden="true"><line x1="0" y1="5" x2="30" y2="5" stroke="currentColor" stroke-width="2" stroke-dasharray="2 4"/></svg>low</label>
<span>Dashed box: evidence only from before 2016</span>
</div>
</header>
<main>
<div class="layout" id="chartview">
<div id="chart"></div>
<aside id="panel" aria-live="polite"></aside>
</div>
<div class="scroll" id="tableview" tabindex="0" aria-label="Table of links" hidden></div>
</main>
<script>
const ROWS=__DATA__;
const FACTIONS=[["Zambada","Zambada's faction","The thinnest evidence of the three"],["Chapitos","The Chapitos","Led by Guzmán's sons"],["shared","Outside groups","Contractors and allies, not staff"],["Guzmán/federation","Before 2016","Guzmán's organization and the older federation"]];
const RELS={commands:"Commands",pays:"Pays",contracts:"Contracts",allied:"Allied"};
const RANK={low:1,medium:2,high:3},STYLE={high:"solid",medium:"dashed",low:"dotted"};
const UP={commands:"Commanded by",pays:"Paid by",contracts:"Contracted by",allied:"Allied with"},DOWN={commands:"Commands",pays:"Pays",contracts:"Contracts",allied:"Allied with"};
const $=s=>document.querySelector(s),el=(t,c,x)=>{const e=document.createElement(t);if(c)e.className=c;if(x!=null)e.textContent=x;return e};
const isOld=r=>r.period.startsWith("pre-window");
const target=r=>{if(r.reports_to==="none")return null;const [a,b]=r.reports_to.split("@");return a+"@"+(b||r.faction)};
ROWS.forEach(r=>{r.key=r.role_id+"@"+r.faction;r.to=target(r)});
const TITLE=Object.fromEntries(ROWS.map(r=>[r.key,r.title])),FNAME=Object.fromEntries(FACTIONS.map(f=>[f[0],f[1]]));
let sel=null;const on=new Set(Object.keys(RELS));
Object.entries(RELS).forEach(([k,v])=>{const l=el("label"),i=el("input");i.type="checkbox";i.checked=true;
 i.onchange=()=>{i.checked?on.add(k):on.delete(k);draw()};
 const s=document.createElementNS("http://www.w3.org/2000/svg","svg");s.setAttribute("width",22);s.setAttribute("height",10);s.innerHTML=`<line x1="0" y1="5" x2="22" y2="5" stroke="var(--${k})" stroke-width="3"/>`;
 l.append(i,s,v);$("#rels").append(l)});
const visible=()=>ROWS.filter(r=>($("#period").value==="all"||!isOld(r))&&RANK[r.confidence]>=+$("#conf").value);
const fac=k=>k.split("@")[1];
function button(key){const old=ROWS.filter(x=>x.key===key).every(isOld),b=el("button","node"+(old?" old":""),TITLE[key]);
 b.dataset.key=key;b.onclick=()=>{sel=sel===key?null:key;mark();panel()};return b}
function draw(){
 const rows=visible().filter(r=>on.has(r.relationship_type)),chart=$("#chart");chart.replaceChildren();
 const best=new Map();rows.forEach(r=>{const k=r.key+">"+r.to+r.relationship_type,p=best.get(k);if(!p||RANK[r.confidence]>RANK[p.confidence])best.set(k,r)});
 const links=[...best.values()],keys=new Set();links.forEach(r=>{keys.add(r.key);if(r.to)keys.add(r.to)});
 FACTIONS.forEach(([f,name,sub])=>{const mine=[...keys].filter(k=>fac(k)===f);if(!mine.length)return;
  const box=el("section","faction");box.append(el("h2","",name),el("p","",sub));const top=el("ul","tree");
  const inner=links.filter(r=>r.to&&r.faction===f&&fac(r.to)===f);
  const item=(key,link)=>{const li=el("li");if(link){li.style.setProperty("--c",`var(--${link.relationship_type})`);li.style.setProperty("--st",STYLE[link.confidence]);li.title=`${UP[link.relationship_type]} ${TITLE[link.to].toLowerCase()}, ${link.confidence} confidence`}
   li.append(button(key));
   if(!link&&!key.startsWith("principal-leader")&&f!=="shared")li.append(el("span","note","link up hidden by filters"));
   links.filter(r=>r.to&&((r.key===key&&fac(r.to)!==f)||(r.relationship_type==="allied"&&r.to===key&&r.faction!==f&&r.role_id==="principal-leader"))).forEach(r=>{const o=r.key===key?r.to:r.key,d=el("div","cross"),i=el("i");i.style.setProperty("--c",`var(--${r.relationship_type})`);i.style.setProperty("--st",STYLE[r.confidence]);d.append(i,el("span","",`${UP[r.relationship_type]} ${TITLE[o].toLowerCase()}, ${FNAME[fac(o)]}`));li.append(d)});
   const kids=inner.filter(r=>r.to===key);if(kids.length){const u=el("ul");kids.forEach(r=>u.append(item(r.key,r)));li.append(u)}return li};
  mine.filter(k=>!inner.some(r=>r.key===k)).sort((a,b)=>b.startsWith("principal")-a.startsWith("principal")).forEach(k=>top.append(item(k,null)));
  box.append(top);chart.append(box)});
 if(!links.length)chart.append(el("p","","No links match these filters."));
 if(sel&&!keys.has(sel))sel=null;table(rows);mark();panel()}
function mark(){document.querySelectorAll(".node").forEach(n=>{const s=n.dataset.key===sel;n.classList.toggle("sel",s);n.setAttribute("aria-pressed",s)})}
function panel(){const p=$("#panel");p.replaceChildren();
 if(!sel){p.append(el("h2","","Reading the chart"));const u=el("ul");["A role sits under the one it was linked to. A role with two links appears twice. Each line shows the best-supported evidence for that link, from any period you have selected.","Line color shows the kind of link. Line style shows how well it is supported.","“Contracts” and “Pays” are not chains of command.","Most detail about Zambada's faction is thin, so an empty space means nothing was found, not that the role didn't exist."].forEach(t=>u.append(el("li","",t)));p.append(u);return}
 const mine=ROWS.filter(r=>r.key===sel),r=mine[0];p.append(el("h2","",r.title),el("p","sub",r.spanish_term+" · "+FNAME[r.faction]));
 const list=(h,rs,f)=>{if(!rs.length)return;p.append(el("h3","",h));const u=el("ul");rs.forEach(x=>{const li=el("li","",f(x));li.append(el("br"),el("small","",`${x.period} · ${x.confidence} confidence · ${x.source_ids.replaceAll(";",", ")}`));u.append(li)});p.append(u)};
 const name=(k,r)=>TITLE[k]+(k.split("@")[1]!==r.faction?` (${FNAME[k.split("@")[1]]})`:"");
 list("Linked up to",mine.filter(x=>x.to),x=>`${UP[x.relationship_type]}: ${name(x.to,x)}`);
 list("Linked from",ROWS.filter(x=>x.to===sel),x=>`${DOWN[x.relationship_type]}: ${TITLE[x.key]}${x.faction!==r.faction?` (${FNAME[x.faction]})`:""}`);
 const a=el("a","","Open the role file");a.href=`roles/${r.role_id}.md`;const q=el("p");q.append(a);p.append(q)}
function table(rows){const t=el("table"),h=el("tr");["Role","Faction","Linked to","Link","Period","Confidence","Sources"].forEach(x=>{const c=el("th","",x);c.scope="col";h.append(c)});t.append(h);
 rows.forEach(r=>{const tr=el("tr");[r.title,FNAME[r.faction],r.to?`${TITLE[r.to]} (${FNAME[r.to.split("@")[1]]})`:"None",RELS[r.relationship_type],r.period,r.confidence,r.source_ids.replaceAll(";",", ")].forEach(x=>tr.append(el("td","",x)));t.append(tr)});$("#tableview").replaceChildren(t)}
$("#period").onchange=$("#conf").onchange=draw;
$("#view").onclick=e=>{const t=$("#tableview").hidden;$("#tableview").hidden=!t;$("#chartview").hidden=t;e.target.textContent=t?"Show as chart":"Show as table";e.target.setAttribute("aria-pressed",t);};
draw();
</script>
</body>
</html>
"""


def main() -> None:
    with (HERE / "roles.csv").open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    if not rows:
        raise SystemExit("roles.csv has no rows")
    data = json.dumps(rows, ensure_ascii=False).replace("</", "<\\/")
    (HERE / "org-chart.html").write_text(TEMPLATE.replace("__DATA__", data), encoding="utf-8")
    print(f"org-chart.html built from {len(rows)} links")


if __name__ == "__main__":
    main()
