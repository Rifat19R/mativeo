/* MATIVEO design system — final presentation layer.
   Rearranges existing controls (never recreates them), so every handler, id and
   backend contract defined by earlier layers keeps working. */
(()=>{
 const $q=(s,r=document)=>r.querySelector(s),$a=(s,r=document)=>[...r.querySelectorAll(s)];
 const el=(tag,attrs={},html='')=>{const n=document.createElement(tag);for(const [k,v] of Object.entries(attrs))n.setAttribute(k,v);if(html)n.innerHTML=html;return n};

 /* ---------- Provenance vocabulary ---------- */
 const KIND={edu:'Educational model',database:'Database reference',computed:'Computed result',unverified:'Unverified',plan:'Plan · not executed'};
 function badge(kind,text){const b=el('span',{class:'sx-prov','data-kind':kind});b.textContent=text||KIND[kind];b.title=KIND[kind];return b}
 window.mvProvenanceBadge=badge;

 /* ---------- Header: brand · workspace · compute · utilities ---------- */
 const actions=$q('header .headerActions');
 if(actions&&!actions.dataset.sx){
  actions.dataset.sx='1';
  const domain=$q('.mv-domain-control',actions);
  const sims=$a('header .mv-sim-header');
  const compute=el('div',{class:'sx-compute',role:'group','aria-label':'Run local calculations'});
  sims.forEach(b=>compute.append(b));
  const sim=sims.find(b=>b.id!=='dynHeader');if(sim){sim.id||(sim.id='msHeader');sim.title='Run a single local calculation (requires python server.py)'}
  const md=$q('#dynHeader');if(md){md.title='Run or inspect molecular dynamics (requires python server.py for new runs)'}
  const theme=$q('.mv-theme-toggle',actions);
  // Utilities that are not part of the core scientific flow move into one menu.
  const more=el('details',{class:'sx-more'});
  const summary=el('summary',{'aria-label':'More options',title:'More'},'<span aria-hidden="true">⋯</span>');
  const menu=el('div',{class:'sx-menu',role:'menu'});
  menu.append(el('div',{class:'sx-menu-label'},'MATIVEO'));
  for(const id of ['mvAbout','sound','settingsBtn']){const b=$q('#'+id);if(b){b.setAttribute('role','menuitem');menu.append(b)}}
  more.append(summary,menu);
  menu.addEventListener('click',e=>{if(e.target.closest('button'))more.open=false});
  document.addEventListener('click',e=>{if(more.open&&!more.contains(e.target))more.open=false});
  document.addEventListener('keydown',e=>{if(e.key==='Escape'&&more.open){more.open=false;summary.focus()}});
  const sep=()=>el('span',{class:'sx-sep','aria-hidden':'true'});
  // Order: workspace | compute | theme, more | (legacy game-mode buttons stay where they were)
  actions.prepend(domain||'',sep(),compute,sep());
  if(theme)actions.append(theme);
  actions.append(more);
 }
 // Workspace select: shorter option labels keep the header calm; values are unchanged.
 const ws=$q('#mvDomainSelect');
 if(ws){const short={choose:'All workspaces',materials:'Materials Science',chemistry:'Chemistry'};for(const o of ws.options)if(short[o.value]){o.title=o.textContent;o.textContent=short[o.value]}ws.setAttribute('aria-label','Scientific workspace')}

 /* ---------- Landing: two workspaces, explained with real illustrations ---------- */
 const crystalArt=(()=>{
  // Isometric FCC-like slab with a highlighted unit cell and a (111) plane.
  const P=(x,y,z)=>[400+(x-y)*30,160+(x+y)*15-z*36];let atoms=[],bonds=[];
  for(let z=0;z<3;z++)for(let x=-3;x<=3;x++)for(let y=-3;y<=3;y++)if(Math.abs(x-y)<=5){if((x+y+z)%2)continue;atoms.push([x,y,z])}
  atoms.sort((a,b)=>(a[0]+a[1])-(b[0]+b[1])||a[2]-b[2]);
  const cell=[[0,0,0],[2,0,0],[2,2,0],[0,2,0],[0,0,2],[2,0,2],[2,2,2],[0,2,2]].map(p=>P(...p.map((v,i)=>i===2?v*.5:v)));
  const edges=[[0,1],[1,2],[2,3],[3,0],[4,5],[5,6],[6,7],[7,4],[0,4],[1,5],[2,6],[3,7]];
  const plane=[[2,0,0],[0,2,0],[0,0,2]].map(p=>P(p[0],p[1],p[2]*.5));
  return `<svg class="sx-art" viewBox="0 0 640 280" role="img" aria-label="Illustration: crystal slab with a highlighted unit cell and (111) plane"><defs><radialGradient id="sxA" cx="35%" cy="30%"><stop stop-color="#e9fbf7"/><stop offset=".45" stop-color="#7fcfc1"/><stop offset="1" stop-color="#245f60"/></radialGradient><radialGradient id="sxB" cx="35%" cy="30%"><stop stop-color="#fff2dc"/><stop offset=".5" stop-color="#eab471"/><stop offset="1" stop-color="#8a5020"/></radialGradient><pattern id="sxG" width="24" height="24" patternUnits="userSpaceOnUse"><path d="M24 0H0V24" fill="none" stroke="#ffffff" stroke-opacity=".04"/></pattern></defs><rect width="640" height="280" fill="url(#sxG)"/>${atoms.map(([x,y,z])=>{const [px,py]=P(x,y,z*.5);const r=9+z*1.4;return `<circle cx="${px.toFixed(1)}" cy="${py.toFixed(1)}" r="${r}" fill="url(#sxA)" opacity="${.45+z*.27}"/>`}).join('')}<polygon points="${plane.map(p=>p.join(',')).join(' ')}" fill="#edbb80" fill-opacity=".28" stroke="#edbb80" stroke-width="1.5"/>${edges.map(([a,b])=>`<line x1="${cell[a][0]}" y1="${cell[a][1]}" x2="${cell[b][0]}" y2="${cell[b][1]}" stroke="#d9f2ee" stroke-opacity=".75" stroke-width="1.3" stroke-dasharray="${a<4&&b<4?'':'4 4'}"/>`).join('')}<circle cx="${P(0,0,3.4)[0]}" cy="${P(0,0,3.4)[1]}" r="10" fill="url(#sxB)"/><path d="M${P(0,0,3.4)[0]} ${P(0,0,3.4)[1]+12}V${P(0,0,2.1)[1]-10}" stroke="#edbb80" stroke-dasharray="3 4"/><g font-family="ui-sans-serif,system-ui" font-size="12" fill="#b9cfd6"><text x="24" y="34" fill="#e6f3f1" font-weight="600">Unit cell · (111) plane · adsorbate</text><text x="24" y="54">Periodic structures, surfaces and stability</text></g></svg>`})();
 const moleculeArt=`<svg class="sx-art" viewBox="0 0 640 280" role="img" aria-label="Illustration: a water molecule with measured bond length and angle beside a reaction energy profile"><defs><radialGradient id="sxO" cx="35%" cy="30%"><stop stop-color="#ffe6e1"/><stop offset=".5" stop-color="#e5786c"/><stop offset="1" stop-color="#7a2c27"/></radialGradient><radialGradient id="sxH" cx="35%" cy="30%"><stop stop-color="#ffffff"/><stop offset=".6" stop-color="#cfd9df"/><stop offset="1" stop-color="#6d7d87"/></radialGradient><pattern id="sxG2" width="24" height="24" patternUnits="userSpaceOnUse"><path d="M24 0H0V24" fill="none" stroke="#ffffff" stroke-opacity=".04"/></pattern></defs><rect width="640" height="280" fill="url(#sxG2)"/><g><line x1="170" y1="168" x2="104" y2="212" stroke="#9fb3bd" stroke-width="7" stroke-linecap="round"/><line x1="170" y1="168" x2="236" y2="212" stroke="#9fb3bd" stroke-width="7" stroke-linecap="round"/><path d="M142 187 A34 34 0 0 0 198 187" fill="none" stroke="#8dd4c7" stroke-width="2"/><text x="170" y="236" text-anchor="middle" font-family="ui-sans-serif,system-ui" font-size="13" fill="#8dd4c7">104.5°</text><line x1="170" y1="168" x2="236" y2="212" stroke="#efb876" stroke-width="2" stroke-dasharray="4 4" transform="translate(9,-13)"/><text x="226" y="176" font-family="ui-sans-serif,system-ui" font-size="13" fill="#efb876">0.957 Å</text><circle cx="104" cy="212" r="15" fill="url(#sxH)"/><circle cx="236" cy="212" r="15" fill="url(#sxH)"/><circle cx="170" cy="168" r="25" fill="url(#sxO)"/></g><g transform="translate(330,70)"><path d="M0 0V160H270" fill="none" stroke="#5e7884" stroke-width="1.2"/><path d="M8 120C50 120 60 120 90 72S130 20 150 20 190 70 205 104 230 140 262 140" fill="none" stroke="#8dd4c7" stroke-width="2.6"/><circle cx="150" cy="20" r="5" fill="#efb876"/><path d="M60 120H150V24" fill="none" stroke="#efb876" stroke-dasharray="3 4"/><text x="158" y="60" font-family="ui-sans-serif,system-ui" font-size="12" fill="#efb876">Eₐ</text><text x="0" y="182" font-family="ui-sans-serif,system-ui" font-size="11" fill="#90a6b0">reaction coordinate →</text><text x="8" y="112" font-family="ui-sans-serif,system-ui" font-size="11" fill="#90a6b0">reactant</text><text x="214" y="132" font-family="ui-sans-serif,system-ui" font-size="11" fill="#90a6b0">product</text></g><g font-family="ui-sans-serif,system-ui" font-size="12" fill="#b9cfd6"><text x="24" y="34" fill="#e6f3f1" font-weight="600">Geometry · energy profile · calculation plan</text><text x="24" y="54">Molecules, reactions and molecular dynamics</text></g></svg>`;
 const landing=$q('#mvDomainLanding');
 if(landing&&!landing.dataset.sx){
  landing.dataset.sx='1';
  const hero=$q('.md-hero',landing);
  hero.innerHTML='<span class="md-kicker">MATIVEO · Interactive computational science</span><h1>See the atomic scale.<br>Then compute it.</h1><p>Two independent workspaces for learning, visual exploration and local calculation. Switch between them at any time.</p>';
  const inside={materials:['Structure & surface builders','118-element explorer','Phase stability','DFT results','Workflow architect','MACE · CHGNet MD'],chemistry:['3D molecular lab','Measure & edit geometry','Reaction energy','RDKit · PySCF jobs','Workflow plans','MLIP dynamics']};
  for(const b of $a('.md-choice',landing)){
   const key=b.dataset.domain,title=$q('strong',b),desc=$q('span',b),cta=$q('b',b);
   const wrap=el('span',{class:'sx-art-wrap'},key==='materials'?crystalArt:moleculeArt);
   const body=el('span',{class:'sx-choice-body'});
   desc.classList.add('sx-desc');
   const list=el('ul',{class:'sx-inside','aria-label':'Included tools'});inside[key].forEach(t=>list.append(el('li',{},t)));
   cta.textContent=key==='materials'?'Open Materials Science →':'Open Chemistry →';
   body.append(title,desc,list,cta);b.prepend(wrap);b.append(body);
  }
  const note=$q('.md-note',landing);
  const legend=el('section',{class:'sx-legend','aria-labelledby':'sxLegendTitle'});
  legend.innerHTML=`<div><h2 id="sxLegendTitle">Every number says where it came from</h2><p>Each tool and result carries one of these labels, so a teaching model is never mistaken for a calculation.</p></div><dl></dl>`;
  const dl=$q('dl',legend);
  [['edu','Analytical or ideal teaching models. Illustrate principles; not predictions.'],['database','Values from element tables, archived calculations or Materials Project / COD search.'],['computed','Produced by a local engine run on your computer, with method and files attached.'],['unverified','Edited geometry, imported files or ML-potential output that no reference has checked.']].forEach(([k,t])=>{const d=el('div');const dt=el('dt');dt.append(badge(k));d.append(dt,el('dd',{},t));dl.append(d)});
  note.before(legend);
 }

 /* ---------- Chemistry hero: compute shortcuts sit together under the title ---------- */
 const chemHero=$q('#mvChemistry .md-hero');
 if(chemHero){const acts=$a(':scope>button',chemHero);if(acts.length){const row=el('div',{class:'sx-hero-actions'});acts.forEach(b=>row.append(b));chemHero.append(row)}}

 /* ---------- Provenance: workbench tools ---------- */
 const toolProv={structure:['edu','Ideal crystal model'],slab:['edu','Ideal surface model'],gallery:['edu','Ideal prototypes'],elements:['database','Reference element data · live search via gateway'],electronic:['edu','Analytical model'],thermo:['edu','Synthetic teaching data'],phase:['edu','Synthetic teaching data'],data:['database','Archived reference calculation'],plots:['database','Reference data or your CSV'],workflow:['plan','Plan · not executed']};
 function tagTool(tab){const c=$q('#wbContent');if(!c)return;$a('.sx-prov-row[data-sx-tool]',c).forEach(n=>n.remove());const h=$q('h2',c);const p=toolProv[tab];if(!h||!p)return;const row=el('div',{class:'sx-prov-row','data-sx-tool':tab});row.append(badge(p[0],p[1]));h.after(row)}
 if(typeof wbSwitch==='function'){const prev=wbSwitch;wbSwitch=function(tab,pref){const r=prev(tab,pref);try{tagTool(tab)}catch{}return r}}

 /* ---------- Provenance: chemistry panels ---------- */
 const chem=$q('#mvChemistry');
 if(chem){
  const fixed={reaction:['edu','Prescribed energy profile · not computed'],plan:['plan','Plan · not executed']};
  for(const [k,[kind,text]] of Object.entries(fixed)){const h=$q(`[data-chem-panel=${k}]>h2`,chem);if(h){const row=el('div',{class:'sx-prov-row'});row.append(badge(kind,text));h.after(row)}}
  const mh=$q('[data-chem-panel=molecule]>h2',chem);const molRow=el('div',{class:'sx-prov-row',id:'sxMolProv'});mh?.after(molRow);
  const classify=()=>{let st='';try{st=window.mvMoleculeGet?.().provenance?.state||''}catch{}const preset=$q('#mcPreset')?.value;
   let kind,text;if(/comput|optimi[sz]ed/i.test(st)){kind='computed';text='Computed geometry · independent qualification pending'}else if(preset&&preset!=='import'){kind='edu';text='Illustrative preset geometry'}else if(/import/i.test(st)){kind='unverified';text='Imported coordinates · unvalidated'}else{kind='unverified';text='Edited geometry · unvalidated'}
   if(molRow.dataset.kind===kind&&molRow.textContent===text)return;molRow.dataset.kind=kind;molRow.replaceChildren(badge(kind,text))};
  classify();const watch=new MutationObserver(classify);for(const id of ['mcFacts','mcStatus'])if($q('#'+id))watch.observe($q('#'+id),{childList:true,characterData:true,subtree:true});$q('#mcPreset')?.addEventListener('change',classify);
 }

 /* ---------- Provenance: execution results ---------- */
 function resultBadge(statusId,hostId,kindFor){const s=$q('#'+statusId),h=$q('#'+hostId);if(!s||!h)return;const update=()=>{const t=s.textContent||'';const got=kindFor(t);const old=h.parentElement.querySelector(':scope>.sx-prov-row[data-sx-result]');if(!got){old?.remove();return}const [kind,text]=got;if(old&&old.dataset.kind===kind&&old.textContent===text)return;old?.remove();const row=el('div',{class:'sx-prov-row','data-sx-result':'1'});row.dataset.kind=kind;row.append(badge(kind,text));h.before(row)};new MutationObserver(update).observe(s,{childList:true,characterData:true,subtree:true});update()}
 resultBadge('msStatus','msResult',t=>/completed/i.test(t)?['computed','Computed locally · see method and files']:null);
 resultBadge('dynStatus','dynResult',t=>{if(/import/i.test(t)&&!/error|invalid/i.test(t))return ['unverified','Imported trajectory · not validated'];if(!/completed|finished|stopped/i.test(t))return null;const e=$q('#dynEngine')?.value||'';return /mace|chgnet/i.test(e)?['unverified','MLIP prediction · not reference-validated']:['computed','Computed locally · classical model']});

 /* ---------- Lessons and studio are teaching models ---------- */
 for(const id of ['v6Dialog','cfStudio','instDialog','academyDialog','cfPathDialog']){const d=$q('#'+id);const head=d&&$q('.acad-header,.cf-studio-head,.cf-path-head',d);if(head&&!$q('.sx-prov',head)){const b=badge('edu');head.firstElementChild?.after(b)}}

 /* ---------- Footer: one footer, references folded under the developer card ---------- */
 const refs=$q('body>footer'),dev=$q('#mvDeveloper');
 if(refs&&dev){refs.classList.add('sx-refs');dev.append(refs)}
 const bottom=$q('.mv-dev-bottom span');if(bottom)bottom.textContent='MATIVEO · From atoms to discovery';

 /* ---------- Titles ---------- */
 const root=document.documentElement;const setTitle=()=>{const d=root.dataset.mvDomain;document.title='MATIVEO · '+(d==='materials'?'Computational Materials Science':d==='chemistry'?'Computational Chemistry':'Interactive computational science')};
 new MutationObserver(setTitle).observe(root,{attributes:true,attributeFilter:['data-mv-domain']});setTitle();
})();
