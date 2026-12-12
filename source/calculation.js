/* Pure composition calculation. Reference masses are supplied by the caller. */
function mvComposition(formula,elements){
 const text=String(formula).trim().replace(/[₀₁₂₃₄₅₆₇₈₉]/g,c=>String('₀₁₂₃₄₅₆₇₈₉'.indexOf(c)));
 if(!text||text.length>160)throw Error('Enter a formula of 1–160 characters.');
 const bySymbol=new Map(elements.map(e=>[e.s,e]));let pos=0;
 function count(){const m=/^\d+/.exec(text.slice(pos));if(!m)return 1;pos+=m[0].length;const n=Number(m[0]);if(!Number.isSafeInteger(n)||n<1||n>10000)throw Error('Subscripts must be integers from 1 to 10000.');return n}
 function add(out,s,n){const value=(out.get(s)||0)+n;if(!Number.isSafeInteger(value)||value>1e7)throw Error('Formula is too large.');out.set(s,value)}
 function group(depth=0){if(depth>12)throw Error('Too many nested groups.');let out=new Map();while(pos<text.length&&text[pos]!==')'){if(text[pos]==='('){pos++;let inner=group(depth+1);if(text[pos]!==')')throw Error('Missing closing parenthesis.');pos++;let n=count();for(const [s,k] of inner)add(out,s,k*n)}else{let m=/^[A-Z][a-z]?/.exec(text.slice(pos));if(!m)throw Error('Invalid formula. Use element symbols, integer subscripts and parentheses.');pos+=m[0].length;if(!bySymbol.has(m[0]))throw Error('Unknown element: '+m[0]);add(out,m[0],count())}}if(!out.size)throw Error('Empty formula or group.');return out}
 const counts=group();if(pos!==text.length)throw Error('Unexpected closing parenthesis.');const atoms=[...counts.values()].reduce((a,b)=>a+b,0);const mass=[...counts].reduce((a,[s,n])=>a+bySymbol.get(s).mass*n,0);if(!Number.isFinite(mass)||mass<=0)throw Error('Reference mass unavailable.');return {formula:text,atoms,mass,rows:[...counts].map(([symbol,n])=>({symbol,n,atomPercent:100*n/atoms,massPercent:100*n*bySymbol.get(symbol).mass/mass}))};
}
if(typeof module!=='undefined'&&module.exports)module.exports=mvComposition;
