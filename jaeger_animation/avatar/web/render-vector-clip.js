// Data-only vector performances. Packs own geometry and timing, the engine owns
// this bounded Canvas vocabulary. No dynamic imports, scripts, images or videos.
const CALLS = new Set('arc beginPath bezierCurveTo clip closePath ellipse fill fillRect fillText lineTo moveTo quadraticCurveTo rect restore rotate roundRect save scale setTransform stroke translate'.split(' '));
const PROPS = new Set('fillStyle font globalAlpha globalCompositeOperation lineCap lineJoin lineWidth shadowBlur shadowColor strokeStyle textAlign textBaseline'.split(' '));
const GRADIENTS = new Set(['createConicGradient','createRadialGradient']);

export function validateVectorClip(data) {
  if(data?.schema!=='vector-clip/v1' || !Array.isArray(data.viewbox) || data.viewbox.length!==2 || !data.viewbox.every(n=>Number.isFinite(n)&&n>0&&n<=8192))throw Error('Invalid vector clip dimensions');
  if(!Array.isArray(data.commands)||data.commands.length>100000||!Array.isArray(data.drawings)||data.drawings.length>10000)throw Error('Invalid vector drawing tables');
  if(data.ink_colors!==undefined&&(!Array.isArray(data.ink_colors)||data.ink_colors.length>16||data.ink_colors.some(c=>typeof c!=='string'||!/^#(?:[0-9a-f]{3}|[0-9a-f]{6})$/i.test(c))))throw Error('Invalid vector ink colors');
  for(const c of data.commands){
    if(!Array.isArray(c)||!(CALLS.has(c[0])||c[0]==='set'&&PROPS.has(c[1])))throw Error('Unsupported vector operation');
    const walk=v=>{if(typeof v==='number'&&!Number.isFinite(v))throw Error('Non-finite vector coordinate');if(Array.isArray(v))v.forEach(walk);};c.forEach(walk);
    if(c[0]==='set'&&typeof c[2]==='object'&&(!GRADIENTS.has(c[2]?.gradient)||!Array.isArray(c[2].args)||!Array.isArray(c[2].stops)))throw Error('Invalid vector gradient');
  }
  for(const d of data.drawings){let depth=0;if(!Array.isArray(d)||d.length>20000)throw Error('Invalid vector drawing');
    for(const id of d){if(!Number.isInteger(id)||!data.commands[id])throw Error('Missing vector command');const op=data.commands[id][0];if(op==='save')depth++;if(op==='restore'&&--depth<0)throw Error('Unbalanced vector state');}
    if(depth)throw Error('Unbalanced vector state');
  }
  if(!data.clips||!data.clips[data.default_clip]||Object.keys(data.clips).length>200)throw Error('Missing vector clip');
  for(const c of Object.values(data.clips))if(!(c.duration_s>0&&c.duration_s<=600&&c.fps>0&&c.fps<=120)||!Array.isArray(c.frames)||c.frames.length!==Math.ceil(c.duration_s*c.fps)||c.frames.some(n=>!Number.isInteger(n)||!data.drawings[n]))throw Error('Invalid vector timeline');
  return data;
}

export function drawVectorClip(ctx,data,name,time_s,width=ctx.canvas.width,height=ctx.canvas.height,options={}){
  const clip=data.clips[name]??data.clips[data.default_clip];
  const frame=Math.max(0,Math.min(clip.frames.length-1,Math.floor(Math.max(0,time_s)*clip.fps+1e-3)));
  const [vw,vh]=data.viewbox,s=Math.min(width/vw,height/vh),x=(width-vw*s)/2,y=(height-vh*s)/2;
  ctx.save();ctx.setTransform(1,0,0,1,0,0);ctx.globalAlpha=1;ctx.globalCompositeOperation='source-over';ctx.shadowBlur=0;
  ctx.fillStyle='#000';ctx.fillRect(0,0,width,height);
  ctx.beginPath();ctx.rect(x,y,vw*s,vh*s);ctx.clip();ctx.setTransform(s,0,0,s,x,y);
  try{for(const id of data.drawings[clip.frames[frame]]){
    const [op,...args]=data.commands[id];
    if(op==='set'){
      let [key,value]=args;
      if(options.ink&&['fillStyle','strokeStyle','shadowColor'].includes(key)&&data.ink_colors?.includes(value))value=options.ink;
      if(value&&typeof value==='object'){
        const grad=ctx[value.gradient](...value.args);for(const [at,color] of value.stops)grad.addColorStop(at,color);value=grad;
      }
      ctx[key]=key==='shadowBlur'?value*s:value;
    }else if(op==='setTransform'){
      const [a,b,c,d,e,f]=args;ctx.setTransform(a*s,b*s,c*s,d*s,e*s+x,f*s+y);
    }else ctx[op](...args);
  }}finally{ctx.restore();}
}

export class VectorClip {
  constructor(canvas,rep){
    this.c=canvas;this.ctx=canvas.getContext('2d');this.poses=[];this.time_s=0;this.active=null;
    this.loaded=fetch(rep.asset).then(r=>{if(!r.ok)throw Error('Cannot load vector asset');return r.json();}).then(data=>{this.data=validateVectorClip(data);this.poses=Object.keys(data.clips);});
  }
  pose(name){if(this.data?.clips[name]){this.active=name;this.time_s=0;}}
  stop(){this.active=null;this.time_s=0;}
  suspend(){this.stop();}
  draw(rig,w,h,dt=0){
    if(!this.data)return;
    const name=this.active??this.data.default_clip;
    drawVectorClip(this.ctx,this.data,name,this.active?this.time_s:0,w,h);
    if(this.active){this.time_s+=Math.max(0,dt);if(this.time_s>=this.data.clips[name].duration_s)this.stop();}
  }
}
