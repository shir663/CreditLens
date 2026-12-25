"use strict";
const $=id=>document.getElementById(id);
const d=JSON.parse($('payload').textContent), m=d.metrics, rows=d.rows;
const sum=(a,k)=>a.reduce((s,r)=>s+(k?r[k]:r),0);
const n=x=>Math.round(x).toLocaleString('en-US');
const usd=(x,dec=0)=>x==null?'—':x.toLocaleString('en-US',{style:'currency',currency:'USD',minimumFractionDigits:dec,maximumFractionDigits:dec});
const pct=(x,dec=1)=>x==null||!Number.isFinite(x)?'—':(100*x).toFixed(dec)+'%';
const ratio=(x,y)=>y?x/y:null;
const uniq=(a,key)=>[...new Set(a.map(r=>r[key]))];
const options=(name,label,values)=>`<label>${label}<select id="${name}">${values.map(x=>`<option>${x}</option>`).join("")}</select></label>`;
const slider=(name,label,lo,hi,val,step)=>`<label>${label}<input id="${name}" type="range" min="${lo}" max="${hi}" value="${val}" step="${step}"><output id="${name}Value"></output></label>`;
const heading=(title,sub)=>`<h2>${title}</h2><p>${sub}</p>`;
const note=text=>`<div class="notice">${text}</div>`;
const chips=a=>`<div class="chips">${a.map(x=>`<span>${x}</span>`).join('')}</div>`;
function cards(data){
  $('cards').innerHTML=data.map(([a,b,c])=>`<div class="box"><span>${a}</span><strong>${b}</strong><small>${c}</small></div>`).join('');
}
function bars(list,fmt=n){
 const largest=Math.max(.00001,...list.map(a=>Math.abs(a[1])));
 return `<div class="bars">`+list.map(([k,v])=>`<div class="bar"><span>${k}</span><div class="track"><i style="width:${100*Math.abs(v)/largest}%;${v<0?'background:#d57b41':''}"></i></div><b>${fmt(v)}</b></div>`).join('')+'</div>';
}
function plot(labels,lines,fmt=n){
 const vals=lines.flatMap(a=>a[1]).filter(Number.isFinite);
 const hi=Math.max(.01,...vals)*1.06,lo=Math.min(0,...vals);
 const x=i=>77+528*i/Math.max(labels.length-1,1),y=v=>197-177*(v-lo)/(hi-lo);
 const colors=['var(--accent)','#df883f','#6286cc'];
 let svg='<svg class="chart" viewBox="0 0 642 239" role="img" aria-label="'+lines.map(a=>a[0]).join(' and ')+'">';
 for(let i=0;i<=4;i++){
   const v=lo+(hi-lo)*i/4;
   svg+=`<path d="M77 ${y(v)}H605" stroke="#e4e9ef"/><text x="68" y="${y(v)+4}" text-anchor="end">${fmt(v)}</text>`;
 }
 for(let i=0;i<labels.length;i++){
   if(i===labels.length-1 || (i%Math.ceil(labels.length/6)===0 && i<labels.length-2))svg+=`<text x="${x(i)}" y="223" text-anchor="middle">${labels[i]}</text>`;
 }
 lines.forEach(([name,series],j)=>{
   const points=series.map((v,i)=>[v,i]).filter(([v])=>Number.isFinite(v));
   if(!points.length)return;
   const line=points.map(([v,i])=>`${x(i)},${y(v)}`).join(" ");
   if(!j)svg+=`<polygon fill="${colors[j]}" opacity=".065" points="${x(points[0][1])},${y(0)} ${line} ${x(points.at(-1)[1])},${y(0)}"/>`;
   svg+=`<polyline points="${line}" fill="none" stroke="${colors[j]}" stroke-width="3" stroke-linejoin="round"/>`;
   for(const [v,i] of points)svg+=`<circle cx="${x(i)}" cy="${y(v)}" r="${points.length>32?2.2:3.8}" fill="${colors[j]}"><title>${name} · ${labels[i]} · ${fmt(v)}</title></circle>`;
 });
 return svg+'</svg>'+chips(lines.map(([title],i)=>`<b style="color:${colors[i]}">●</b> ${title}`));
}
let exported=[];
function table(title,desc,heads,data,limit=100){
 exported=[heads,...data];
 const tr=(a,t)=>'<tr>'+a.map(s=>`<${t}>${s}</${t}>`).join('')+'</tr>';
 $('detail').innerHTML=heading(title,desc+(data.length>limit?` Showing ${limit} of ${n(data.length)}. Export includes the full selection.`:''))+
 `<div class="scroll"><table><thead>${tr(heads,"th")}</thead><tbody>${data.slice(0,limit).map(a=>tr(a,'td')).join("")}</tbody></table></div>`+(data.length?'':'<p>No rows match this selection.</p>');
 $('download').disabled=!data.length;
}
$('download').onclick=()=>{
 const text=exported.map(a=>a.map(v=>'"'+String(v).replace(/"/g,'""')+'"').join(',')).join('\r\n');
 const link=document.createElement('a');
 link.href=URL.createObjectURL(new Blob(["\ufeff"+text],{type:"text/csv"}));
 link.download=document.title.split(" ")[0]+'-view.csv';link.click();setTimeout(()=>URL.revokeObjectURL(link.href),5000);
};
