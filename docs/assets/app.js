'use strict';
(() => {
 const el = id => document.getElementById(id);
 const fmt = (v,n=0) => v.toLocaleString('ja-JP',{minimumFractionDigits:n,maximumFractionDigits:n});
 const money = x => fmt(x/10000,1)+'万円';
 const profiles={
   base:'本線は片方向2レーンで確認し、チェーン装着は20台分。強雪時の流入枠を450台/時と仮定します。',
   four_gates:'片方向の確認レーンを2本から4本に増やし、担当者と休憩交代要員の増加を費用に反映します。装着枠は20台分です。',
   forty_spaces:'本線で待機してチェーンを着けられる場所を、片方向20台分から40台分に。場所の増設工事費は含めません。',
   winter_high:'前年12月の代わりに2026年1月の調査結果を本線に適用。小型・大型の順に、八王子側71.9%・94.9%、諏訪側97.1%・100%です。',
   all_ready:'本線に向かう小型・大型の両方が冬用タイヤを装着していると仮定します。装備確認と本線の流入制限は継続します。',
   book80_05:'強雪時の能力450台/時の80%を事前配分。枠を得られなかった希望者の5%が来場し、予約費120万円を追加します。',
   book80_error:'強雪時450台/時と見込んで80%を事前配分し、実際の能力は250台/時と仮定。枠外来場率は5%です。',
   tiny_loss:'延期・断念・迂回に伴う両案の負担を基本の4分の1に下げ、出発するかどうかの判断から再計算したケースです。'
 };
 let z='E';
 const write=(id,s)=>el(id).textContent=s;
 function refresh(){
   const key=el('case').value, q=study[z], r=q[key], min=Number(el('delay').value);
   const A=r.A, B=r.B+min*q.delay_cost_per_min, net=A-B, top=Math.max(A,B);
   const threshold=r.save/q.delay_cost_per_min;
   const equal=Math.abs(net)<500;
   const remaining=r.hours_B+min*q.arrivals/60;
   const cut=100*(r.hours_A-remaining)/r.hours_A;
   write('region',z==='E'?'八王子側　25時間40分':'諏訪側　18時間');
   write('assumption',profiles[key]);
   write('delayVal',min+'分');el('delay').setAttribute('aria-valuetext',min+'分');
   write('winner',equal?'差は約':net>0?'選別通行が':'一律通行止めが');
   write('saving',fmt(Math.abs(net)/10000,1));write('ending',equal?'':'安い');
   write('aCost',money(A));write('bCost',money(B));
   el('aBar').style.width=A/top*100+'%';el('bBar').style.width=B/top*100+'%';
   el('region').parentElement.classList.toggle('reverse',net<0);
   write('timePct',fmt(cut,2)+'%');write('op',money(r.extra_op));write('maxQ',fmt(r.max_q)+'台');
   write('limit',threshold>0?'費用が並ぶのは、追加の待ち時間が1台平均約'+fmt(threshold,1)+'分のときです。':'ICの追加待ちが0分でも、一律通行止めの方が安い試算です。');
   document.querySelectorAll('[data-z]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.z===z)));
 }
 document.querySelectorAll('[data-z]').forEach(b=>b.onclick=()=>{z=b.dataset.z;refresh()});
 el('case').onchange=el('delay').oninput=refresh;
 el('reset').onclick=()=>{z='E';el('case').value='base';el('delay').value='0';refresh()};
 refresh();
 const q=study.E;
 const chart=el('chart');
 const draw=(tag,attr,text)=>{
   const item=document.createElementNS('http://www.w3.org/2000/svg',tag);
   for(const [k,v] of Object.entries(attr))item.setAttribute(k,v);
   if(text!==undefined)item.textContent=text;
   chart.appendChild(item);return item;
 };
 let x,y,cursor,marks;
 function clock(){
   const i=+el('clock').value,m=540+i*5;
   const t=(m<1440?'20日 ':'21日 ')+String(Math.floor(m/60)%24).padStart(2,'0')+':'+String(m%60).padStart(2,'0');
   const txt=t+'　上り'+fmt(q.up[i])+'台　下り'+fmt(q.down[i])+'台';
   write('readout',txt);el('clock').setAttribute('aria-valuetext',txt);
   cursor.setAttribute('x1',x(i));cursor.setAttribute('x2',x(i));
   marks.forEach((point,n)=>{point.setAttribute('cx',x(i));point.setAttribute('cy',y(n===0?q.up[i]:q.down[i]))});
 }
 function plot(){
   chart.replaceChildren();
   const small=chart.getBoundingClientRect().width<580;
   const w=small?390:920,h=small?240:270,l=small?41:55,r=small?18:33;
   chart.setAttribute('viewBox','0 0 '+w+' '+h);
   const ink='#4b6670', grid='#dae5e6',green='#00746b',rust='#b95023';
   x=i=>l+i/308*(w-l-r);y=v=>h-33-v/1000*(h-60);
   function line(x1,y1,x2,y2,s,dash=''){draw('line',{x1,x2,y1,y2,stroke:s,'stroke-dasharray':dash||'none'})}
   function text(x,y,s,anchor='middle',fill=ink){draw('text',{x,y,fill,'text-anchor':anchor,'font-size':small?12:14},s)}
   draw('rect',{x:x(240),width:x(308)-x(240),y:y(1000),height:y(0)-y(1000),fill:'#fdf1e4'});
   for(let v of [0,250,500,750,1000]){line(l,y(v),w-r,y(v),grid);text(l-7,y(v)+4,fmt(v),'end')}
   text(l,15,'台','middle');
   for(let [i,t] of (small?[[0,'9時'],[60,'14時'],[132,'20時'],[180,'0時'],[240,'5時'],[308,'10:40']]:[[0,'20日 9時'],[60,'14時'],[120,'19時'],[180,'21日 0時'],[240,'5時'],[308,'10:40']])){
     text(x(i),h-9,t);line(x(i),y(0),x(i),y(0)+4,ink)
   }
   line(x(240),y(1000),x(240),y(0),'#c06a28','4 4');
   text(x(240)-4,15,'国道20号解除','end',rust);
   for(const [data,color,dash] of [[q.down,rust,'6 4'],[q.up,green,'none']]){
     const points=data.map((v,i)=>x(i).toFixed(2)+','+y(v).toFixed(2)).join(' ');
     draw('polyline',{points,stroke:color,fill:'none','stroke-width':small?2.2:2.8,'stroke-dasharray':dash,'stroke-linejoin':'round'});
   }
   cursor=draw('line',{y1:y(1000)-3,y2:y(0),stroke:ink,'stroke-dasharray':'4 4'});
   marks=[green,rust].map(fill=>draw('circle',{r:5,fill,stroke:'white','stroke-width':2}));
   clock();
 }
 el('clock').oninput=clock;
 plot();let prev=chart.getBoundingClientRect().width;
 window.addEventListener('resize',()=>{const curr=chart.getBoundingClientRect().width;if(curr!==prev){prev=curr;plot()}});
 const table=el('icTable').tBodies[0];
 for(const row of study.ics){
   const tr=table.insertRow();
   for(const [i,v] of [row.name,row.points,fmt(row.peak_flow),row.max_staff,fmt(row.assign),fmt(row.cost/1e4,1)].entries()){
     const t=document.createElement(i?'td':'th');if(!i)t.scope='row';t.textContent=v;tr.appendChild(t);
   }
 }
})();
