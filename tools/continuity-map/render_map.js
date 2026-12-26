#!/usr/bin/env node
// Draw the continuity map of one side of the board: an ibom page to PNG, highlighted pads in red.
//   render_map.js ibom.html F|B out.png        (needs Google Chrome; CHROME=<binary> for another one)
const fs = require('fs'), os = require('os'), path = require('path'), cp = require('child_process');
const [, , src, layer, out] = process.argv;
if (!out || !/^[FB]$/.test(layer)) { console.error('render_map.js ibom.html F|B out.png'); process.exit(1); }
const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'ibom-map-')), tmp = path.join(dir, 'page');
process.on('exit', () => fs.rmSync(dir, { recursive: true, force: true, maxRetries: 5 }));
let h=fs.readFileSync(src,'utf8').replaceAll('"#FF00FF"','"#FF0A3C"');
const js=`<script>window.addEventListener("load",()=>{const L="${layer}";settings.renderPads=true;
let x0=1e9,y0=1e9,x1=-1e9,y1=-1e9;const a=(x,y)=>{x0=Math.min(x0,x);x1=Math.max(x1,x);y0=Math.min(y0,y);y1=Math.max(y1,y)};
const e=pcbdata.edges_bbox;a(e.minx,e.miny);a(e.maxx,e.maxy);
for(const d of pcbdata.drawings.silkscreen[L])if(d.type=="segment"||d.type=="rect"){a(...d.start);a(...d.end)}
for(const f of pcbdata.footprints)for(const p of f.pads)if(p.layers.includes(L)){const r=Math.max(...p.size)/2;a(p.pos[0]-r,p.pos[1]-r);a(p.pos[0]+r,p.pos[1]+r)}
x0-=2;y0-=2;x1+=2;y1+=2;const s=2400/Math.max(x1-x0,y1-y0);
const c=document.createElement("canvas");c.width=Math.round((x1-x0)*s);c.height=Math.round((y1-y0)*s);const g=c.getContext("2d");
g.fillStyle="#fff";g.fillRect(0,0,c.width,c.height);if(L=="B"){g.translate(c.width,0);g.scale(-1,1)}g.scale(s,s);g.translate(-x0,-y0);
drawBgLayer("silkscreen",c,L,s,"#000","#000","#000");
for(const f of pcbdata.footprints)drawFootprint(g,L,s,f,{pad:"#000",padHole:"#fff",outline:"#000"},false,false);
for(const d of pcbdata.edges)drawDrawing(g,s,d,"#000");
document.body.innerHTML="<pre id=zz>"+c.toDataURL("image/png")+"</pre>"})</script>`;
const i=h.lastIndexOf('</body>');fs.writeFileSync(tmp+'.html',h.slice(0,i)+js+h.slice(i));
const o=cp.execFileSync(process.env.CHROME || 'google-chrome',['--headless=new','--disable-gpu','--user-data-dir='+tmp+'.chr','--virtual-time-budget=15000','--dump-dom','file://'+tmp+'.html'],{maxBuffer:1<<28,stdio:['ignore','pipe','ignore']}).toString();
const m=o.slice(o.lastIndexOf("<pre id")).match(/data:image\/png;base64,([A-Za-z0-9+\/=]+)/);if(!m)throw Error('no png');fs.writeFileSync(out,Buffer.from(m[1],'base64'));
