// 7.1: topic access is open; concept and transfer evidence gates remain.
// No scoring equations or target definitions are changed.
const cfPathReady=i=>done.has(2*i)&&done.has(2*i+1);
unlocked=i=>Number.isInteger(i)&&i>=0&&i<M.length;
const cfPathDialog=document.createElement('dialog');
cfPathDialog.id='cfPathDialog';
cfPathDialog.setAttribute('aria-labelledby','cfPathTitle');
cfPathDialog.innerHTML='<div class="acad-header"><strong>ORBIT / RESEARCH PATHWAY</strong><button id="cfPathClose">Close</button></div><div id="cfPathBody" class="cf-path-body"></div>';
document.body.append(cfPathDialog);
let cfPathFilter='all';
const cfPathSection=$('masterySection');
cfPathSection.querySelector('.eyebrow').textContent='RESEARCH / MISSION CONTROL';
cfPathSection.querySelector('p').textContent='Choose any topic. Learn the concept, complete two experiments, then unlock the independent transfer trial. No need to finish unrelated topics first.';
const cfPathTools=document.createElement('div');cfPathTools.className='cf-path-tools';
cfPathTools.innerHTML='<div id="cfPathStats" class="cf-path-stats" aria-live="polite"></div><div class="cf-path-filters" role="group" aria-label="Filter research topics"><button data-path-filter="all" aria-pressed="true">All 19</button><button data-path-filter="crystal" aria-pressed="false">Crystal · 12</button><button data-path-filter="surface" aria-pressed="false">Surface · 7</button></div>';
$('skillGrid').before(cfPathTools);
const cfPathCoreCount=i=>Number(done.has(2*i))+Number(done.has(2*i+1));
function cfPathStatus(i){const e=evidence(i);return e.master?'Mastered':cfPathReady(i)?(e.b?'Transfer verified':'Transfer ready'):cfPathCoreCount(i)>0?'In progress':academyPassed(i)?'Concept passed':'Ready to learn'}
function cfPathRender(){
 const grid=$('skillGrid');grid.replaceChildren();
 const concepts=M.filter((_,i)=>academyPassed(i)).length,ready=M.filter((_,i)=>cfPathReady(i)).length,mastered=M.filter((_,i)=>evidence(i).master).length;
 $('cfPathStats').innerHTML=`<div><strong>${concepts}/19</strong><span>Concepts passed</span></div><div><strong>${done.size}/38</strong><span>Core experiments</span></div><div><strong>${ready}/19</strong><span>Transfer access</span></div><div><strong>${mastered}/19</strong><span>Mastered</span></div>`;
 cfPathTools.querySelectorAll('[data-path-filter]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.pathFilter===cfPathFilter)));
 M.forEach(([name,description],i)=>{
  if(cfPathFilter==='crystal'&&i>=12||cfPathFilter==='surface'&&i<12)return;
  const b=document.createElement('button'),n=cfPathCoreCount(i),e=evidence(i);b.className='skill cf-path-card';b.dataset.path=String(i);
  b.innerHTML=`<span class="cf-path-meta"><span>${i<12?'CRYSTAL':'SURFACE'} / ${String(i+1).padStart(2,'0')}</span><span class="cf-path-status ${e.master?'mastered':cfPathReady(i)?'ready':''}">${cfPathStatus(i)}</span></span><strong>${name}</strong><span class="cf-path-desc">${description}</span><span class="cf-path-bottom"><span class="cf-path-steps" aria-hidden="true"><i class="${academyPassed(i)?'complete':''}"></i><i class="${done.has(2*i)?'complete':''}"></i><i class="${done.has(2*i+1)?'complete':''}"></i><i class="${e.b?'complete':''}"></i></span><span>${n}/2 labs · Open →</span></span>`;
  b.setAttribute('aria-label',`${name}: ${cfPathStatus(i)}, ${n} of 2 experiments complete. Open pathway`);b.onclick=()=>cfPathOpen(i);grid.append(b);
 });
}
cfPathTools.querySelectorAll('[data-path-filter]').forEach(b=>b.onclick=()=>{cfPathFilter=b.dataset.pathFilter;cfPathRender()});
function cfPathOpen(i){
 if(!unlocked(i))return;
 const e=evidence(i),concept=academyPassed(i),ready=cfPathReady(i),[name,description]=M[i];
 const first=done.has(2*i)&&!done.has(2*i+1)?1:0;
 $('cfPathBody').innerHTML=`<div class="cf-label">${i<12?'Crystal science':'Surface chemistry'} / Mission ${String(i+1).padStart(2,'0')}</div><h2 id="cfPathTitle">${name}</h2><p>${description}</p><div class="cf-path-detail-status">${cfPathStatus(i)} · ${cfPathCoreCount(i)}/2 core experiments completed</div><div class="cf-path-actions"><section><span class="cf-path-step">01 / LEARN</span><h3>${ACADEMY[i][0]}</h3><p>${concept?'Concept test passed. Review or retake any time.':'Complete the three concept questions before entering the graded lab.'}</p><button id="cfPathLearn" class="primary">${concept?'Review lesson':'Start lesson & concept test'} →</button></section>${[0,1].map(j=>`<section><span class="cf-path-step">0${j+2} / EXPERIMENT ${j===0?'A':'B'}</span><h3>${tasks[i][j].t}</h3><p>${done.has(i*2+j)?'Completed · replay for practice or independent evidence.':concept?'Ready to run.':'Concept test required first; this button opens it.'}</p><button data-path-core="${j}">${done.has(i*2+j)?'Replay':concept?'Start experiment':'Learn & start'} →</button></section>`).join('')}<section class="cf-path-transfer"><span class="cf-path-step">04 / TRANSFER</span><h3>Independent transfer trial</h3><p>${ready?(concept?'Both core experiments complete. Apply your knowledge independently.':'Core experiments complete; concept test required before trial.'):'Finish both core experiments to unlock the transfer trial. '+(2-cfPathCoreCount(i))+' remaining.'}</p><button id="cfPathTrial" ${ready?'':'disabled'}>${ready?'Start transfer trial →':'Locked · complete both experiments'}</button></section></div><p class="cf-path-note">Mastery requires a first-scan, no-hint success in at least one core experiment and a separate transfer trial. Opening a lesson or exploring a model does not award mastery.</p>`;
 const leave=fn=>{cfPathDialog.close();fn()};
 $('cfPathLearn').onclick=()=>leave(()=>academyStart(i,first,false));
 $('cfPathBody').querySelectorAll('[data-path-core]').forEach(b=>b.onclick=()=>leave(()=>open(i,+b.dataset.pathCore)));
 $('cfPathTrial').onclick=()=>{if(cfPathReady(i))leave(()=>openTrial(i))};
 if(!cfPathDialog.open)cfPathDialog.showModal();
}
$('cfPathClose').onclick=()=>cfPathDialog.close();
// Keep the same scoring records and legacy header counters, replace the inaccessible skill grid.
const cfPathOldCareer=updateCareer;updateCareer=function(){cfPathOldCareer();cfPathRender()};
// Enforce the transfer prerequisite at the action boundary, not just in the UI.
const cfPathOldTrial=openTrial;openTrial=function(i){if(!unlocked(i))return;if(!cfPathReady(i)){cfPathOpen(i);return}cfPathOldTrial(i)};
// Refresh displayed evidence on lesson exit, including failed or passed concept tests.
academyDialog.addEventListener('close',()=>{if(activeView==='menu'){cfPathRender();instHub()}});
const cfPathOldHub=instHub;instHub=function(){cfPathOldHub();hub.querySelector('.v6hero .v6k').textContent='CRYSTAL FORGE · 07.1 · ORBIT';const p=$('v6Institute')?.querySelector('.v6section p');if(p)p.textContent='27 scientific topics across six divisions. Open any topic, learn the concept and run its experiments. Transfer trials require both core experiments.';const research=$('v6LabMenu');if(research){const jump=document.createElement('button');jump.id='cfPathJump';jump.textContent='Browse all 19 research pathways ↓';jump.onclick=()=>cfPathSection.scrollIntoView({behavior:settings.reduced?'auto':'smooth',block:'start'});research.append(jump)}};
cfPathRender();instHub();document.title='Crystal Forge 7.1 | Orbit';hub.querySelector('.v6hero .v6k').textContent='CRYSTAL FORGE · 07.1 · ORBIT';
