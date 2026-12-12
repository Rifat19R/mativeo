/* Anonymous, cookie-free usage counts for the public demo only (GoatCounter: no cookies, no IP storage).
   Counts page views and which engine a calculation used; never structures, inputs or results.
   Inactive everywhere except *.hf.space (local and offline use send nothing). */
(function(){
  var CODE='rifat19r';
  if(!/\.hf\.space$/.test(location.hostname))return;
  window.goatcounter={path:function(p){return 'mativeo'+p}};
  var s=document.createElement('script');s.async=true;s.src='https://gc.zgo.at/count.js';
  s.setAttribute('data-goatcounter','https://'+CODE+'.goatcounter.com/count');document.head.appendChild(s);
  var f=window.fetch;if(!f)return;
  window.fetch=function(url,opts){
    try{
      if(opts&&opts.method==='POST'&&/\/api\/simulation\/jobs$/.test(String(url))&&window.goatcounter.count){
        var e=JSON.parse(opts.body||'{}').engine||'unknown';
        window.goatcounter.count({path:'mativeo/run/'+String(e).replace(/[^a-z0-9-]/gi,''),title:'Calculation submitted: '+e,event:true});
      }
    }catch(_){}
    return f.apply(this,arguments);
  };
})();
