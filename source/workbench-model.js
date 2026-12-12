/* Crystal Forge 8: ideal geometry and explicitly analytical models. Original implementation. */
const WB=(()=>{
 const add=(a,b)=>a.map((x,i)=>x+b[i]),sub=(a,b)=>a.map((x,i)=>x-b[i]),mul=(a,s)=>a.map(x=>x*s),dot=(a,b)=>a.reduce((v,x,i)=>v+x*b[i],0),cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]],norm=a=>Math.hypot(...a),unit=a=>mul(a,1/norm(a)),det=B=>dot(B[0],cross(B[1],B[2])),cart=(f,B)=>B.reduce((p,b,i)=>add(p,mul(b,f[i])),[0,0,0]),frac=(p,B)=>[dot(p,cross(B[1],B[2])),dot(p,cross(B[2],B[0])),dot(p,cross(B[0],B[1]))].map(x=>x/det(B)),wrap=x=>{let y=x-Math.floor(x);return y<1e-9||y>1-1e-9?0:y},fmt=x=>Math.abs(x)<1e-9?'0.0000':x.toFixed(4);
 const colors={Po:'#b9b2e8',Fe:'#e99d70',Cu:'#69c6cc',Mg:'#b3c979',C:'#9baebd',Na:'#b9a5e4',Cl:'#80ce86',Si:'#e5c186'};
 const presets={SC:{name:'Simple cubic · Po',a:3.35,s:'Po'},BCC:{name:'Body-centered cubic · Fe',a:2.87,s:'Fe'},FCC:{name:'Face-centered cubic · Cu',a:3.61,s:'Cu'},HCP:{name:'Hexagonal close-packed · Mg',a:3.21,c:5.21,s:'Mg'},Diamond:{name:'Diamond cubic · C',a:3.57,s:'C'},NaCl:{name:'Rock salt · NaCl',a:5.64,s:'Na'}};
 const fcc=[[0,0,0],[0,.5,.5],[.5,0,.5],[.5,.5,0]],fccP=[[0,.5,.5],[.5,0,.5],[.5,.5,0]],bccP=[[-.5,.5,.5],[.5,-.5,.5],[.5,.5,-.5]];
 function crystal(type='FCC',a=presets[type].a,c=presets[type].c||a,primitive=false){
  if(!presets[type]||!Number.isFinite(a)||a<=0||!Number.isFinite(c)||c<=0)throw Error('Invalid lattice parameter');
  let B=[[a,0,0],[0,a,0],[0,0,a]],f=[[0,0,0]],sym=presets[type].s,sites=[];
  if(type==='HCP'){B=[[a,0,0],[-a/2,a*Math.sqrt(3)/2,0],[0,0,c]];f=[[0,0,0],[2/3,1/3,.5]];}
  if(type==='BCC'){if(primitive)B=bccP.map(p=>mul(p,a));else f.push([.5,.5,.5]);}
  if(['FCC','Diamond','NaCl'].includes(type)){if(primitive)B=fccP.map(p=>mul(p,a));else f=fcc.map(p=>[...p]);}
  sites=f.map(p=>({s:sym,f:p}));
  if(type==='Diamond'||type==='NaCl'){let shift=type==='Diamond'?[.25,.25,.25]:primitive?[.5,.5,.5]:[.5,0,0];sites.push(...f.map(p=>({s:type==='Diamond'?'C':'Cl',f:add(p,shift).map(wrap)})));}
  return {type,B,sites,primitive,volume:Math.abs(det(B)),name:presets[type].name};
 }
 function supercell(m,nx=1,ny=nx,nz=nx){let ns=[nx,ny,nz];if(ns.some(x=>!Number.isInteger(x)||x<1||x>128)||m.sites.length*nx*ny*nz>4096)throw Error('Use positive integer repeats (1–128 per axis, at most 4096 unique atoms).');let B=m.B.map((b,i)=>mul(b,ns[i])),sites=[];for(let i=0;i<nx;i++)for(let j=0;j<ny;j++)for(let k=0;k<nz;k++)for(let s of m.sites)sites.push({s:s.s,f:s.f.map((x,l)=>(x+[i,j,k][l])/ns[l])});return {...m,B,sites,volume:Math.abs(det(B))};}
 // For ideal cubic monatomic Bravais lattices, construct an exact integer
 // kernel for the surface basis, including signed and high-index planes.
 function slab(type='FCC',a=3.61,hkl=[1,1,1],layers=5,gap=12,repeats=2){
  if(!['SC','BCC','FCC'].includes(type)||!validHKL(hkl)||!Number.isInteger(layers)||layers<2||layers>12||!Number.isFinite(gap)||gap<1||!Number.isInteger(repeats)||repeats<1||repeats>4)throw Error('Unsupported slab settings');
  let m=crystal(type,a,a,true),n=unit(hkl),g=m.B.map(p=>Math.round(2*dot(p,hkl)/a)),C=[[1,0,0],[0,1,0],[0,0,1]];
  // Unimodular integer column operations: reduce the layer-index row to [gcd,0,0].
  for(let j=1;j<3;j++){while(g[j]!==0){let q=Math.trunc(g[0]/g[j]),t=g[0]-q*g[j],v=sub(C[0],mul(C[j],q));g[0]=g[j];g[j]=t;C[0]=C[j];C[j]=v;}}
  if(g[0]<0){g[0]=-g[0];C[0]=mul(C[0],-1);}
  let w=cart(C[0],m.B),u=cart(C[1],m.B),v=cart(C[2],m.B);
  // Gauss-reduce the in-plane basis without changing its lattice.
  for(let i=0;i<100;i++){if(norm(v)<norm(u)-1e-10){[u,v]=[v,u];}let q=Math.round(dot(u,v)/dot(u,u));if(!q)break;v=sub(v,mul(u,q));}
  if(dot(cross(u,v),n)<0)v=mul(v,-1);
  let area=norm(cross(u,v)),d=a*g[0]/(2*norm(hkl));
  if(Math.abs(area*d-m.volume)>1e-7*m.volume||Math.abs(dot(w,n)-d)>1e-7*a)throw Error('Surface lattice did not recover primitive volume');
  let thickness=(layers-1)*d,L=thickness+gap,B=[mul(u,repeats),mul(v,repeats),mul(n,L)],sites=[];
  for(let l=0;l<layers;l++){let lateral=sub(mul(w,l),mul(n,l*d));let xy=frac(lateral,[u,v,n]);for(let i=0;i<repeats;i++)for(let j=0;j<repeats;j++)sites.push({s:presets[type].s,f:[(i+wrap(xy[0]))/repeats,(j+wrap(xy[1]))/repeats,(gap/2+l*d)/L],layer:l+1});}
  // Rotate the completed cell into a surface frame: a3 is exactly along z.
  let ex=unit(u),ey=cross(n,ex),frame=p=>[dot(p,ex),dot(p,ey),dot(p,n)];B=B.map(frame);
  return {type,B,sites,volume:Math.abs(det(B)),name:`${presets[type].s} (${hkl.join(' ')}) slab`,hkl,normal:[0,0,1],bulkNormal:n,spacing:d,dhkl:a/norm(hkl),area:area*repeats**2,primitiveArea:area,thickness,gap,layers,repeats};
 }
 function neighbors(m){ // shortest periodic distance for each unique basis atom, finite ideal presets
  return m.sites.map((site,i)=>{let min=Infinity,count=0;for(let j=0;j<m.sites.length;j++)for(let x=-1;x<=1;x++)for(let y=-1;y<=1;y++)for(let z=-1;z<=1;z++){if(i===j&&!x&&!y&&!z)continue;let d=norm(cart(sub(add(m.sites[j].f,[x,y,z]),site.f),m.B));if(d<1e-8)continue;if(d<min-1e-6){min=d;count=1}else if(Math.abs(d-min)<1e-6)count++;}return {d:min,cn:count}});
 }
 const validHKL=h=>Array.isArray(h)&&h.length===3&&h.every(x=>Number.isInteger(x)&&Math.abs(x)<=64)&&h.some(Boolean);
 // Clip a representative integer-offset plane against a fractional box. A negative index
 // may put the m=1 plane outside the cell; choose another member of the same family.
 function planeCut(h,ns=[1,1,1]){if(!validHKL(h))return {points:[],offset:null};let corners=Array.from({length:8},(_,i)=>[i&1,(i>>1)&1,(i>>2)&1].map((x,j)=>x*ns[j])),vals=corners.map(p=>dot(p,h)),lo=Math.min(...vals),hi=Math.max(...vals),mid=(lo+hi)/2,offsets=[1,Math.floor(mid),Math.ceil(mid),lo,hi];if(ns.some(x=>x!==1))offsets=[Math.floor(mid),Math.ceil(mid),1,lo,hi];for(let offset of [...new Set(offsets)]){if(offset<lo||offset>hi)continue;let pts=[];for(let i=0;i<8;i++)for(let j=i+1;j<8;j++){if(![1,2,4].includes(i^j))continue;let a=corners[i],b=corners[j],x=vals[i]-offset,y=vals[j]-offset;let hits=[];if(!x)hits.push(a);if(!y)hits.push(b);if(x*y<0)hits.push(add(a,mul(sub(b,a),x/(x-y))));for(let p of hits)if(!pts.some(q=>norm(sub(q,p))<1e-8))pts.push(p);}if(pts.length<3)continue;let c=mul(pts.reduce(add,[0,0,0]),1/pts.length),u=unit(sub(pts[0],c)),v=unit(cross(h,u));pts.sort((a,b)=>Math.atan2(dot(sub(a,c),v),dot(sub(a,c),u))-Math.atan2(dot(sub(b,c),v),dot(sub(b,c),u)));return {points:pts,offset};}return {points:[],offset:null};}
 function planePolygon(B,hkl){return planeCut(hkl).points.map(p=>cart(p,B));}
 function poscar(m){let symbols=[...new Set(m.sites.map(s=>s.s))];return ['MATIVEO ideal geometric model','1.0',...m.B.map(b=>b.map(x=>x.toFixed(10)).join(' ')),symbols.join(' '),symbols.map(s=>m.sites.filter(q=>q.s===s).length).join(' '),'Direct',...symbols.flatMap(s=>m.sites.filter(q=>q.s===s).map(q=>q.f.map(x=>x.toFixed(10)).join(' ')))].join('\n')+'\n';}
 function qeGeometry(m){return `! Geometry cards only; add CONTROL, SYSTEM (ibrav=0, nat=${m.sites.length}, ntyp=${new Set(m.sites.map(q=>q.s)).size}), ELECTRONS, ATOMIC_SPECIES and K_POINTS.\n! Choose and converge pseudopotentials, cutoffs, k mesh, spin and smearing separately.\nCELL_PARAMETERS angstrom\n${m.B.map(b=>b.map(x=>x.toFixed(10)).join(' ')).join('\n')}\nATOMIC_POSITIONS crystal\n${m.sites.map(q=>q.s+' '+q.f.map(x=>x.toFixed(10)).join(' ')).join('\n')}\n`;}
 const csv=m=>'id,element,f1,f2,f3,x_A,y_A,z_A,layer\n'+m.sites.map((s,i)=>[i+1,s.s,...s.f.map(x=>x.toFixed(10)),...cart(s.f,m.B).map(x=>x.toFixed(10)),s.layer||''].join(',')).join('\n')+'\n';
 function qeOutput(t){let num='([-+]?\\d*\\.?\\d+(?:[EeDd][-+]?\\d+)?)',val=s=>Number(s.replace(/[dD]/g,'e')),matches=re=>Array.from(t.matchAll(re),m=>val(m[1]));let E=matches(new RegExp('!\\s+total energy\\s*=\\s*'+num+'\\s+Ry','gi')),F=matches(new RegExp('Total force\\s*=\\s*'+num,'gi')),acc=matches(new RegExp('estimated scf accuracy\\s*[<=>]+\\s*'+num+'\\s+Ry','gi'));if(!E.length&&!F.length&&!acc.length)throw Error('No recognized pw.x energy, force or SCF accuracy records');if([...E,...F,...acc].some(x=>!Number.isFinite(x)))throw Error('Nonfinite numerical record');return {E,F,acc,finished:/JOB DONE\./i.test(t),convergenceFailure:/convergence NOT achieved|Error in routine/i.test(t),runs:(t.match(/Program PWSCF/gi)||[]).length};}
 function numericCSV(t){let rows=t.trim().split(/\r?\n/).filter(x=>x.trim()&&!x.trim().startsWith('#'));if(rows.length<3||rows.length>20001)throw Error('Expected header and 2–20,000 numeric rows');let header=rows.shift().split(',').map(s=>s.trim());if(header.length<2||header.length>8||header.some(s=>!s||s.length>70))throw Error('Expected 2–8 named CSV columns');let data=rows.map((s,i)=>{let v=s.split(',').map(x=>x.trim());if(v.length!==header.length||v.some(x=>x===''||!Number.isFinite(Number(x))))throw Error(`Invalid numeric row ${i+2}`);return v.map(Number)});return {header,data};}
 // 1D nearest-neighbor tight binding and monatomic harmonic chain, not DFT.
 const band=(ka,t,gap)=>[-gap/2-2*t*(1-Math.cos(ka)),gap/2+2*t*(1-Math.cos(ka))];
 const phonon=(ka,k,m)=>2*Math.sqrt(k/(m*1.66053906660e-27))*Math.abs(Math.sin(ka/2))/(2*Math.PI*1e12);
 function hull(points){let p=[...points].sort((a,b)=>a[0]-b[0]),out=[];for(let q of p){while(out.length>=2){let a=out.at(-2),b=out.at(-1);if((b[0]-a[0])*(q[1]-a[1])-(b[1]-a[1])*(q[0]-a[0])>1e-10)break;out.pop()}out.push(q)}return out;}
 function aboveHull(p,H){for(let i=1;i<H.length;i++)if(p[0]>=H[i-1][0]-1e-9&&p[0]<=H[i][0]+1e-9){let a=H[i-1],b=H[i];return Math.max(0,p[1]-a[1]-(b[1]-a[1])*(p[0]-a[0])/(b[0]-a[0]));}return NaN;}
 return {add,sub,mul,dot,cross,norm,unit,det,cart,frac,wrap,fmt,colors,presets,crystal,supercell,slab,neighbors,validHKL,planeCut,planePolygon,poscar,qeGeometry,csv,qeOutput,numericCSV,band,phonon,hull,aboveHull};
})();
if(typeof module!=='undefined')module.exports=WB;
