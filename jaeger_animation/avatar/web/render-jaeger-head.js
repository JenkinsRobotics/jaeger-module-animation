// Live Jaeger mascot, reconstructed from the preserved JaegerAI head references.
// One face painter drives the vector head, geometric 3D head and screen output.
import * as THREE from 'three';

export const accentColor = (value, fallback='#ffffff') => /^#[0-9a-f]{6}$/i.test(value ?? '') ? value.toLowerCase() : fallback;
const clamp = (n, a=0, b=1) => Math.max(a, Math.min(b, Number.isFinite(n) ? n : 0));
function path(target, commands, map=(x,y)=>[x,y]) {
  const methods={M:'moveTo',L:'lineTo',C:'bezierCurveTo',Q:'quadraticCurveTo',Z:'closePath'};
  for(const [kind,...v] of commands){const points=[];for(let i=0;i<v.length;i+=2)points.push(...map(v[i],v[i+1]));target[methods[kind]](...points);}
  return target;
}
// Every contour has a start point and four cubic segments. Because their
// topology agrees, expressions and phonemes deform continuously in HD.
export const blendContour=(a,b,t)=>a.map((v,i)=>v+(b[i]-v)*clamp(t));
function contour(g,points,map=(x,y)=>[x,y]){
  g.beginPath();g.moveTo(...map(points[0],points[1]));
  for(let i=2;i<points.length;i+=6){const p=[];for(let j=0;j<6;j+=2)p.push(...map(points[i+j],points[i+j+1]));g.bezierCurveTo(...p);}
  g.closePath();g.fill();g.stroke();
}
function colour(value){return [1,3,5].map(i=>parseInt(value.slice(i,i+2),16));}
function tint(base,accent,mix){const a=colour(base),b=colour(accent);return `rgb(${a.map((v,i)=>Math.round(v+(b[i]-v)*mix)).join(',')})`;}

export function eyeContour(pose,eyes,index){
  const open=clamp((index?pose.lidR:pose.lidL)??1,0,1.4);
  let points=eyes.poses.neutral;
  const weights={happy:clamp((pose.smile-.22)/.58+(pose.arc||0)),
    angry:clamp(-(pose.tilt||0)),sad:clamp(pose.tilt)*clamp(-pose.smile*2),
    sleepy:clamp((.72-open)/.4)*(1-clamp(pose.blink)),surprised:clamp((open-1.12)/.23),
    evil:clamp(-(pose.tilt||0))*clamp(pose.smile*2),love:clamp(pose.heart)};
  for(const [name,w] of Object.entries(weights))points=blendContour(points,eyes.poses[name],w);
  // A blink compresses the whole shape, including its inner curve. It never
  // turns a crescent into an accidental pointed almond.
  const blink=1-clamp(open/.6);
  points=blendContour(points,eyes.poses.sleepy,blink);
  const scaleY=Math.max(.3,Math.min(1.12,open));
  return points.map((v,i)=>i%2?v*scaleY:v);
}

export function mouthContour(pose,mouth){
  const poses=mouth.poses, smile=clamp(pose.smile,-1,1), jaw=clamp(pose.jaw), round=clamp(pose.round);
  let rest=blendContour(poses.rest,poses.happy,clamp((smile-.1)/.7));
  rest=blendContour(rest,poses.sad,clamp(-smile*1.5));
  rest=blendContour(rest,poses.angry,clamp(-(pose.tilt||0))*clamp(-smile*2));
  rest=blendContour(rest,poses.evil,clamp(-(pose.tilt||0))*clamp(smile*2));
  // Surprise also deforms the resting mouth; speech then owns its aperture.
  rest=blendContour(rest,poses.oh,round*clamp(jaw*3));
  let weights=Object.fromEntries(['aa','ee','ih','oh','ou'].map(k=>[k,clamp(pose['lip'+k.toUpperCase()])]));
  let total=Object.values(weights).reduce((a,b)=>a+b,0);
  if(total<.01){weights={aa:(1-round)*(1-clamp(pose.wide)),ee:(1-round)*clamp(pose.wide),oh:round};total=1;}
  const target=poses.closed.map((_,i)=>Object.entries(weights).reduce((v,[k,w])=>v+poses[k][i]*w,0)/total);
  let talking=blendContour(poses.closed,target,Math.sqrt(clamp(jaw*1.2)));
  talking=blendContour(talking,poses.f,clamp(pose.tuck));
  let points=blendContour(rest,talking,clamp(pose.speech??pose.speaking));
  points=blendContour(points,poses.closed,clamp(pose.shut));
  return points;
}

// Character artwork and shape mappings come from the selected pack.
export function drawJaegerFace(g, pose={}, width=512, height=512, rig, accent=rig.palette.accent) {
  const {units,palette,eyes,mouth,effects}=rig;
  g.save();g.scale(width/units,height/units);g.fillStyle=palette.screen;g.fillRect(0,0,units,units);
  const gx=clamp(pose.gazeX,-1,1)*eyes.gaze[0],gy=-clamp(pose.gazeY,-1,1)*eyes.gaze[1];
  g.fillStyle=tint(palette.face,accent,effects.accent_mix);
  g.strokeStyle=palette.face;g.lineWidth=effects.edge_width;g.lineJoin='round';
  g.shadowColor=`rgba(${colour(accent).join(',')},${effects.glow_opacity})`;
  g.shadowBlur=effects.glow_radius*width/units*(.9+.1*clamp(pose.energy));
  for(const [i,x] of eyes.centres.entries()){
    const brow=clamp((i?pose.browR:pose.browL),-1,1);
    g.save();g.translate(x+gx,eyes.y+gy-brow*5);
    contour(g,eyeContour(pose,eyes,i),(x,y)=>[i?-x:x,y]);g.restore();
  }
  g.save();g.translate(mouth.centre[0]+gx*.35+clamp(pose.mouthX,-1,1)*10,mouth.centre[1]+gy*.3);
  contour(g,mouthContour(pose,mouth));
  if(clamp(pose.tuck)>.01){g.globalAlpha=clamp(pose.tuck);g.shadowBlur=0;g.strokeStyle=palette.screen;g.lineWidth=1.5;g.beginPath();g.moveTo(-22,0);g.lineTo(22,0);g.stroke();}
  g.restore();g.restore();
}

export class JaegerHead {
  constructor(canvas,rep){
    this.c=canvas;this.mode=rep.preset;this.accent=rep.defaults?.accent;this.poses=['nod','shake','tilt','wink','bounce'];
    this.face=document.createElement('canvas');this.face.width=this.face.height=512;this.faceContext=this.face.getContext('2d');
    this.loaded=fetch(rep.asset).then(r=>{if(!r.ok)throw new Error('Cannot load pack rig: '+rep.asset);return r.json();}).then(rig=>{
      if(rig.schema!=='vector-face-rig/v1')throw new Error('Unsupported face rig');
      this.rig=rig;this.accent=accentColor(this.accent,rig.palette.accent);if(this.disposed)return;
      if(this.mode==='3d')this.make3D();else this.ctx=canvas.getContext('2d');
    });
  }
  setAccent(value){this.accent=accentColor(value,this.rig?.palette.accent);this.accentMaterial?.color.set(this.accent);}
  make3D(){
    const {shell:SHELL,horn:HORN,screen:SCREEN,crest:CREST,ear:EAR}=this.rig.paths,faceBounds=this.rig.faceBounds;
    this.gl=true;
    this.renderer=new THREE.WebGLRenderer({canvas:this.c,alpha:true,antialias:true,preserveDrawingBuffer:true});
    this.renderer.setPixelRatio(Math.min(globalThis.devicePixelRatio||1,2));this.renderer.outputColorSpace=THREE.SRGBColorSpace;
    this.scene=new THREE.Scene();this.camera=new THREE.PerspectiveCamera(34,1,.1,30);this.camera.position.set(0,0,5.2);
    this.scene.add(new THREE.HemisphereLight(0xffffff,0x73839d,2));
    const key=new THREE.DirectionalLight(0xffffff,3);key.position.set(-3,4,5);this.scene.add(key);
    const rim=new THREE.DirectionalLight(0xa6c9ff,2);rim.position.set(3,2,-3);this.scene.add(rim);
    this.head=new THREE.Group();this.scene.add(this.head);
    const white=new THREE.MeshPhysicalMaterial({color:this.rig.palette.shell,roughness:.34,clearcoat:.6});
    this.accentMaterial=new THREE.MeshPhysicalMaterial({color:this.accent,roughness:.28,clearcoat:.7});
    const shape=(commands,mirror=false)=>path(new THREE.Shape(),commands,(x,y)=>[((mirror?256-x:x)-128)/100,(134-y)/100]);
    const solid=(commands,material,z=0,depth=.32,mirror=false)=>{
      const geometry=new THREE.ExtrudeGeometry(shape(commands,mirror),{depth,steps:1,bevelEnabled:true,bevelThickness:.025,bevelSize:.025,bevelSegments:4,curveSegments:24});
      const mesh=new THREE.Mesh(geometry,material);mesh.position.z=z;this.head.add(mesh);return mesh;
    };
    solid(SHELL,white,-.20,.48);
    for(const mirrored of [false,true]){solid(HORN,white,-.16,.25,mirrored);solid(EAR,this.accentMaterial,-.10,.30,mirrored);}
    solid(CREST,this.accentMaterial,.29,.025);
    solid(SCREEN,new THREE.MeshPhysicalMaterial({color:this.rig.palette.screen,roughness:.18,clearcoat:1}),.29,.035);
    this.texture=new THREE.CanvasTexture(this.face);this.texture.colorSpace=THREE.SRGBColorSpace;
    const geo=new THREE.ShapeGeometry(shape(SCREEN),32),positions=geo.attributes.position;
    const uv=[];for(let i=0;i<positions.count;i++){const x=positions.getX(i)*100+128,y=134-positions.getY(i)*100;uv.push((x-faceBounds.x)/faceBounds.w,1-(y-faceBounds.y)/faceBounds.h);}
    geo.setAttribute('uv',new THREE.Float32BufferAttribute(uv,2));
    const screen=new THREE.Mesh(geo,new THREE.MeshBasicMaterial({map:this.texture,toneMapped:false,side:THREE.DoubleSide}));screen.position.z=.355;this.head.add(screen);
  }
  draw(rig,w,h){
    if(!this.rig||this.disposed)return;
    const {shell:SHELL,horn:HORN,screen:SCREEN,crest:CREST,ear:EAR}=this.rig.paths,faceBounds=this.rig.faceBounds;
    // Match the display, up to 2K: the vector face stays sharp in HD and
    // the same painter supplies 3D texture and face-only output.
    const resolution=Math.max(512,Math.min(2048,Math.ceil(Math.max(w,h)/256)*256));
    if(this.face.width!==resolution){this.texture?.dispose();this.face.width=this.face.height=resolution;}
    const o=rig.out;drawJaegerFace(this.faceContext,o,resolution,resolution,this.rig,this.accent);
    if(this.gl){
      if(this.w!==w||this.h!==h){this.renderer.setSize(w,h,false);this.camera.aspect=w/h;this.camera.position.z=5.2*Math.max(1,h/w);this.camera.updateProjectionMatrix();this.w=w;this.h=h;}
      this.texture.needsUpdate=true;this.head.rotation.set((o.pitch||0)*.35,(o.yaw||0)*.5,(o.roll||0)*.3);this.head.position.y=(o.lift||0)*.08;
      this.renderer.render(this.scene,this.camera);return;
    }
    const g=this.ctx;g.clearRect(0,0,w,h);
    if(this.mode==='led'){g.drawImage(this.face,0,0,w,h);return;}
    g.save();const scale=Math.min(w,h)/278;g.translate(w/2,h/2+(o.lift||0)*-6*scale);g.rotate((o.roll||0)*.18);g.scale(scale,scale);g.translate(-128,-132);
    g.lineWidth=3.2;g.lineJoin='round';g.strokeStyle=this.rig.palette.outline;
    const fill=(commands,color,mirror=false)=>{g.beginPath();path(g,commands,(x,y)=>[mirror?256-x:x,y]);g.fillStyle=color;g.fill();g.stroke();};
    for(const mirror of [false,true])fill(HORN,this.rig.palette.shell,mirror);
    for(const mirror of [false,true])fill(EAR,this.accent,mirror);
    fill(SHELL,this.rig.palette.shell);fill(CREST,this.accent);
    g.save();g.beginPath();path(g,SCREEN);g.clip();g.drawImage(this.face,faceBounds.x,faceBounds.y,faceBounds.w,faceBounds.h);g.restore();g.restore();
  }
  dispose(){this.disposed=true;this.head?.traverse(node=>{node.geometry?.dispose();if(node.material)node.material.dispose();});this.texture?.dispose();this.renderer?.dispose();}
}
