// Live Jaeger mascot, reconstructed from the preserved JaegerAI head references.
// One face painter drives the vector head, geometric 3D head and screen output.
import * as THREE from 'three';

export const DEFAULT_ACCENT = '#5b8fff';
export const accentColor = value => /^#[0-9a-f]{6}$/i.test(value ?? '') ? value.toLowerCase() : DEFAULT_ACCENT;
const clamp = (n, a=0, b=1) => Math.max(a, Math.min(b, Number.isFinite(n) ? n : a));
// 256-unit drawing, kept as paths so the 3D silhouette is the same design.
const SHELL = [['M',36,120],['C',36,67,70,45,128,45],['C',186,45,220,67,220,120],['L',220,181],['C',220,218,202,233,167,233],['L',89,233],['C',54,233,36,218,36,181],['Z']];
const HORN = [['M',34,122],['C',31,87,41,56,59,31],['L',65,41],['C',53,69,54,92,54,118],['Z']];
const SCREEN = [['M',57,123],['C',57,91,80,79,128,79],['C',176,79,199,91,199,123],['L',199,175],['C',199,207,181,219,151,219],['L',105,219],['C',75,219,57,207,57,175],['Z']];
const CREST = [['M',103,48],['Q',128,38,153,48],['L',143,70],['C',138,84,118,84,113,70],['Z']];
const EAR = [['M',37,105],['C',12,105,12,160,37,160],['Z']];
function path(target, commands, map=(x,y)=>[x,y]) {
  const methods={M:'moveTo',L:'lineTo',C:'bezierCurveTo',Q:'quadraticCurveTo',Z:'closePath'};
  for(const [kind,...v] of commands){const points=[];for(let i=0;i<v.length;i+=2)points.push(...map(v[i],v[i+1]));target[methods[kind]](...points);}
  return target;
}
const faceBounds = {x:57,y:79,w:142,h:140};

export function drawJaegerFace(g, pose={}, width=512, height=512) {
  g.save();g.scale(width/256,height/256);g.fillStyle='#000';g.fillRect(0,0,256,256);
  const gx=clamp(pose.gazeX,-1,1)*13,gy=-clamp(pose.gazeY,-1,1)*10;
  const smile=clamp(pose.smile,-1,1),jaw=clamp(pose.jaw),round=clamp(pose.round);
  g.fillStyle=g.strokeStyle='#f6f7f7';
  for(const [x,lid,brow] of [[67,pose.lidL,pose.browL],[189,pose.lidR,pose.browR]]){
    const open=clamp(lid??1,0,1.4);g.save();g.translate(x+gx,93+gy);g.rotate(clamp(brow,-1,1)*.16*(x<128?-1:1));
    g.beginPath();
    if(open<.16){g.lineWidth=5;g.moveTo(-26,0);g.lineTo(26,0);g.stroke();}
    else if(smile<-.12||open>1.18){g.ellipse(0,0,19,Math.max(3,21*open),0,0,Math.PI*2);g.fill();}
    else {const rise=(21+smile*7)*open;g.moveTo(-31,5);g.bezierCurveTo(-19,-rise,19,-rise,31,5);g.bezierCurveTo(13,-6*open,-13,-6*open,-31,5);g.fill();}
    g.restore();
  }
  g.save();g.translate(128+gx*.5+clamp(pose.mouthX,-1,1)*9,160+gy*.4);
  if(smile<-.15&&jaw<.08){g.lineWidth=5;g.lineCap='round';g.beginPath();g.moveTo(-27,10);g.quadraticCurveTo(0,-10,27,10);g.stroke();}
  else if(round>.45){g.beginPath();g.ellipse(0,12,19+round*9,8+jaw*34,0,0,Math.PI*2);g.fill();}
  else {const w=48+clamp(pose.wide)*8,h=jaw>.03?12+jaw*50:19+Math.max(0,smile)*19;
    g.beginPath();g.moveTo(-w,0);g.lineTo(w,0);g.bezierCurveTo(w,h*1.5,-w,h*1.5,-w,0);g.fill();}
  g.restore();g.restore();
}

export class JaegerHead {
  constructor(canvas,rep){
    this.c=canvas;this.mode=rep.preset;this.accent=accentColor(rep.defaults?.accent);this.poses=['nod','shake','tilt','wink','bounce'];
    this.face=document.createElement('canvas');this.face.width=this.face.height=512;this.faceContext=this.face.getContext('2d');
    if(this.mode==='3d')this.make3D();else this.ctx=canvas.getContext('2d');
  }
  setAccent(value){this.accent=accentColor(value);this.accentMaterial?.color.set(this.accent);}
  make3D(){
    this.gl=true;
    this.renderer=new THREE.WebGLRenderer({canvas:this.c,alpha:true,antialias:true,preserveDrawingBuffer:true});
    this.renderer.setPixelRatio(Math.min(globalThis.devicePixelRatio||1,2));this.renderer.outputColorSpace=THREE.SRGBColorSpace;
    this.scene=new THREE.Scene();this.camera=new THREE.PerspectiveCamera(34,1,.1,30);this.camera.position.set(0,0,5.2);
    this.scene.add(new THREE.HemisphereLight(0xffffff,0x73839d,2));
    const key=new THREE.DirectionalLight(0xffffff,3);key.position.set(-3,4,5);this.scene.add(key);
    const rim=new THREE.DirectionalLight(0xa6c9ff,2);rim.position.set(3,2,-3);this.scene.add(rim);
    this.head=new THREE.Group();this.scene.add(this.head);
    const white=new THREE.MeshPhysicalMaterial({color:0xf5f6f8,roughness:.34,clearcoat:.6});
    this.accentMaterial=new THREE.MeshPhysicalMaterial({color:this.accent,roughness:.28,clearcoat:.7});
    const shape=(commands,mirror=false)=>path(new THREE.Shape(),commands,(x,y)=>[((mirror?256-x:x)-128)/100,(134-y)/100]);
    const solid=(commands,material,z=0,depth=.32,mirror=false)=>{
      const geometry=new THREE.ExtrudeGeometry(shape(commands,mirror),{depth,steps:1,bevelEnabled:true,bevelThickness:.025,bevelSize:.025,bevelSegments:4,curveSegments:24});
      const mesh=new THREE.Mesh(geometry,material);mesh.position.z=z;this.head.add(mesh);return mesh;
    };
    solid(SHELL,white,-.20,.48);
    for(const mirrored of [false,true]){solid(HORN,white,-.16,.25,mirrored);solid(EAR,this.accentMaterial,-.10,.30,mirrored);}
    solid(CREST,this.accentMaterial,.29,.025);
    solid(SCREEN,new THREE.MeshPhysicalMaterial({color:0x020305,roughness:.18,clearcoat:1}),.29,.035);
    this.texture=new THREE.CanvasTexture(this.face);this.texture.colorSpace=THREE.SRGBColorSpace;
    const geo=new THREE.ShapeGeometry(shape(SCREEN),32),positions=geo.attributes.position;
    const uv=[];for(let i=0;i<positions.count;i++){const x=positions.getX(i)*100+128,y=134-positions.getY(i)*100;uv.push((x-faceBounds.x)/faceBounds.w,1-(y-faceBounds.y)/faceBounds.h);}
    geo.setAttribute('uv',new THREE.Float32BufferAttribute(uv,2));
    const screen=new THREE.Mesh(geo,new THREE.MeshBasicMaterial({map:this.texture,toneMapped:false,side:THREE.DoubleSide}));screen.position.z=.355;this.head.add(screen);
  }
  draw(rig,w,h){
    const o=rig.out;drawJaegerFace(this.faceContext,o,512,512);
    if(this.gl){
      if(this.w!==w||this.h!==h){this.renderer.setSize(w,h,false);this.camera.aspect=w/h;this.camera.position.z=5.2*Math.max(1,h/w);this.camera.updateProjectionMatrix();this.w=w;this.h=h;}
      this.texture.needsUpdate=true;this.head.rotation.set((o.pitch||0)*.35,(o.yaw||0)*.5,(o.roll||0)*.3);this.head.position.y=(o.lift||0)*.08;
      this.renderer.render(this.scene,this.camera);return;
    }
    const g=this.ctx;g.clearRect(0,0,w,h);
    if(this.mode==='led'){g.drawImage(this.face,0,0,w,h);return;}
    g.save();const scale=Math.min(w,h)/278;g.translate(w/2,h/2+(o.lift||0)*-6*scale);g.rotate((o.roll||0)*.18);g.scale(scale,scale);g.translate(-128,-132);
    g.lineWidth=3.2;g.lineJoin='round';g.strokeStyle='#10161c';
    const fill=(commands,color,mirror=false)=>{g.beginPath();path(g,commands,(x,y)=>[mirror?256-x:x,y]);g.fillStyle=color;g.fill();g.stroke();};
    for(const mirror of [false,true])fill(HORN,'#f6f7f7',mirror);
    for(const mirror of [false,true])fill(EAR,this.accent,mirror);
    fill(SHELL,'#f6f7f7');fill(CREST,this.accent);
    g.save();g.beginPath();path(g,SCREEN);g.clip();g.drawImage(this.face,faceBounds.x,faceBounds.y,faceBounds.w,faceBounds.h);g.restore();g.restore();
  }
  dispose(){this.head?.traverse(node=>{node.geometry?.dispose();if(node.material)node.material.dispose();});this.texture?.dispose();this.renderer?.dispose();}
}
