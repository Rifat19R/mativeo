from pathlib import Path
r=Path(__file__).resolve().parents[1];s=r/'source'
b=(s/'base-v5.html').read_text()
# Minimal projection patch: pan applies to the legacy crystal canvas and its hit coordinates.
old='return {x:W/2+X*scale,y:H/2-Y*scale,z:D}'
assert b.count(old)==1
b=b.replace(old,'let R=window.cfRoll||0;return {x:W/2+(X*Math.cos(R)-Y*Math.sin(R))*scale+(window.cfPan?.x||0),y:H/2-(X*Math.sin(R)+Y*Math.cos(R))*scale+(window.cfPan?.y||0),z:D}')
b=b.replace('</style></head>', '\n'.join((s/f).read_text() for f in ['interface.css','orbit.css','pathways.css','workbench.css','explorer.css','mativeo.css','landing.css','calm.css','research.css','domains.css','simulation.css','dynamics.css','system.css'])+'\n</style></head>',1)
b=b.replace('</script></body></html>', '\n'.join((s/f).read_text() for f in ['discovery.js','orbit.js','pathways.js','workbench-model.js','workbench.js','element-data.js','explorer-model.js','calculation.js','explorer.js','mativeo.js','developer-data.js','landing.js','calm.js','research-model.js','research.js','chemistry-model.js','domains.js','simulation.js','dynamics.js','system.js','analytics.js'])+'\n</script></body></html>',1)
b=b.replace('CRYSTAL <span>FORGE</span>','MATI<span>VEO</span>').replace('CRYSTAL FORGE','MATIVEO').replace('Crystal Forge','MATIVEO')
(r/'index.html').write_text(b)
