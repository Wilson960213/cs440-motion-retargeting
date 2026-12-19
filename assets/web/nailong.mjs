import * as THREE from 'three';
import {OrbitControls} from 'controls';
import {GLTFLoader} from 'gltf';
import {prepareRig} from 'rig-fit';
import {prepareSkin} from 'skin';

const $ = id => document.getElementById(id);
const clips = [
  ['salsa2','Salsa','萨尔萨'], ['walk','Walk','行走'], ['run','Run','跑步'],
  ['wave','Wave','挥手'], ['macarena','Macarena','玛卡莲娜'], ['robot','Robot','机械舞'],
  ['arms','Arms','摆臂'], ['agree','Nod','点头'], ['headShake','Shake','摇头'], ['idle','Idle','待机']
];
const fps = 24;
const files = ['./models/nailong.glb','./models/nailong_showreel.glb'];
let zh=false, playing=true, loop=true, grounding=true, index=0, t=0, last=0;
let solve,avoid=true,original=false;
const neutral={legs:1,arms:1,head:1};
let action, duration, skeleton, mesh, minimum, root, model, renderer;
const scene=new THREE.Scene(), camera=new THREE.PerspectiveCamera(30,1,.04,70);
const byName=new Map(), ratios={legs:1,arms:1,head:1};
const hips=new THREE.Vector3();
const pad=n=>String(n).padStart(2,'0');
const bone=name=>mesh.skeleton.bones.find(b=>b.name.endsWith(name));
let orbit, shadow, rig,dirty=true;

function setupScene(){
 renderer=new THREE.WebGLRenderer({canvas:$('canvas'),antialias:true,alpha:true,powerPreference:'high-performance'});
 renderer.setPixelRatio(Math.min(1.65,window.devicePixelRatio));
 renderer.shadowMap.enabled=true;
 renderer.shadowMap.type=THREE.PCFSoftShadowMap;
 orbit=new OrbitControls(camera,$('canvas'));
 orbit.addEventListener('change',()=>{dirty=true});
 orbit.enableDamping=true; orbit.enablePan=false; orbit.minDistance=1.95; orbit.maxDistance=7;
 orbit.minPolarAngle=.25; orbit.maxPolarAngle=Math.PI*.492;
 resetView();
 const resize=()=>{
  const {clientWidth:w,clientHeight:h}=$('viewport');
  camera.aspect=w/h;
  camera.fov=Math.max(30,2*Math.atan(.254/Math.max(.38,camera.aspect))*180/Math.PI);
  camera.updateProjectionMatrix();renderer.setSize(w,h,false);dirty=true;
 };
 new ResizeObserver(resize).observe($('viewport'));resize();
 scene.add(new THREE.HemisphereLight(0xfffaff,0xffd2a2,1.4));
 function lamp(x,y,z,color,power){
  const l=new THREE.DirectionalLight(color,power);
  l.position.set(x,y,z);scene.add(l);return l;
 }
 const key=lamp(-3.5,6,4.2,0xfff5e7,2.15);
 key.castShadow=true;key.shadow.mapSize.set(1024,1024);
 Object.assign(key.shadow.camera,{top:2.3,bottom:-1.6,left:-2,right:2,near:.3,far:16});
 key.shadow.camera.updateProjectionMatrix();key.shadow.bias=-.00035;key.shadow.normalBias=.012;
 lamp(3.5,3,-4.8,0xfff5d7,3.7);lamp(4,2,2,0xdeeaff,.68);
 const plane=new THREE.PlaneGeometry(22,22);plane.rotateX(-Math.PI/2);
 const receiver=new THREE.Mesh(plane,new THREE.ShadowMaterial({color:0x344669,opacity:.19}));
 receiver.receiveShadow=true;scene.add(receiver);
 const grid=new THREE.Mesh(plane,new THREE.ShaderMaterial({
  transparent:true,depthWrite:false,vertexShader:`varying vec3 p; void main(){p=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}`,
  fragmentShader:`varying vec3 p;
  void main(){
    vec2 uv=p.xz*4.; vec2 q=abs(fract(uv-.5)-.5)/max(fwidth(uv),vec2(.00001));
    float d=length(p.xz); float f=1.-smoothstep(1.,3.5,d);
    float a=(1.-smoothstep(.1,1.0,min(q.x,q.y)))*.115*f;
    float ring=(1.-smoothstep(.002,.006,abs(d-.88)))*.25;
    gl_FragColor=vec4(.29,.42,.54,a+ring);
  }`
 }));
 grid.position.y=-.001;scene.add(grid);
 const canvas=document.createElement('canvas');canvas.width=canvas.height=128;
 const g=canvas.getContext('2d'),grad=g.createRadialGradient(64,64,0,64,64,64);
 grad.addColorStop(0,'rgba(44,38,39,.54)');grad.addColorStop(.48,'rgba(50,41,56,.19)');grad.addColorStop(1,'rgba(50,41,56,0)');
 g.fillStyle=grad;g.fillRect(0,0,128,128);
 const mat=new THREE.MeshBasicMaterial({map:new THREE.CanvasTexture(canvas),transparent:true,depthWrite:false});
 shadow=new THREE.Mesh(new THREE.PlaneGeometry(1.32,.98),mat);shadow.rotation.x=-Math.PI/2;shadow.position.y=.002;scene.add(shadow);
}
function resetView(){
 camera.position.set(1.28,1.49,4.18);orbit.target.set(0,.87,0);orbit.update();
}
function paint(){
 // Use the bind coordinates of the supplied, untextured mesh. The face follows the skin.
 const mat=new THREE.MeshStandardMaterial({color:0xffb525,roughness:.52,metalness:0,side:THREE.DoubleSide});
 mat.onBeforeCompile=s=>{
  s.vertexShader='varying vec3 bindP;\n'+s.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\nbindP=position;');
  s.fragmentShader='varying vec3 bindP;\n'+s.fragmentShader.replace('#include <color_fragment>',`
    #include <color_fragment>
    vec3 p=bindP;
    float x=abs(p.x);
    if(p.z>.2){
     float cheek=1.-smoothstep(.25,1.,length((vec2(x,p.y)-vec2(.209,1.102))/vec2(.065,.036)));
     float lip=abs(p.y-1.052-.92*x*x);
     float smile=(1.-smoothstep(.002,.005,lip))*(1.-smoothstep(.059,.069,x));
     diffuseColor.rgb=mix(diffuseColor.rgb,vec3(1.,.175,.067),cheek*.56);
     diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.041,.016,.008),smile);
    }
  `);
 };
 mesh.material=mat;mesh.frustumCulled=false;mesh.castShadow=true;mesh.receiveShadow=true;
}
// Both team GLBs share a single material and recessed eye sockets.
// Set the eyes in bind space, then follow the exact head transform used by the skin.
function eyes(){
 const head=bone('Head'),base=new THREE.Group();
 base.matrix.copy(mesh.skeleton.boneInverses[skeleton.indexOf(head)]).multiply(mesh.bindMatrix);
 base.matrixAutoUpdate=false;head.add(base);
 const ball=new THREE.SphereGeometry(1,32,20);
 const dark=new THREE.MeshStandardMaterial({color:0x281724,roughness:.33});
 const light=new THREE.MeshBasicMaterial({color:0xfffdf2});
 for(const sign of [-1,1]){
  const socket=new THREE.Group();base.add(socket);
  socket.position.set(.147*sign,1.206,.351);
  socket.quaternion.setFromUnitVectors(new THREE.Vector3(0,0,1),new THREE.Vector3(sign*.43,.245,.87).normalize());
  const globe=new THREE.Mesh(ball,dark);globe.scale.set(.079,.072,.053);socket.add(globe);
  for(const [x,y,z,r] of [[-.021,.024,.047,.013],[.009,.011,.052,.005]]){
   const glint=new THREE.Mesh(ball,light);glint.scale.setScalar(r);glint.position.set(x,y,z);socket.add(glint);
  }
 }
}
function select(n){
 index=(n+clips.length)%clips.length;
 const clip=byName.get(clips[index][0]);
 root.stopAllAction();action=root.clipAction(clip);action.setLoop(THREE.LoopOnce,1);action.clampWhenFinished=true;action.reset().play();
 duration=clip.duration; t=0; playing=true;last=0;
 $('seek').max=duration;$('end').textContent=duration.toFixed(2)+' s';
 document.querySelectorAll('#library button').forEach((b,i)=>b.setAttribute('aria-pressed',i===index));
 captions();button();pose();
}
function pose(){
 dirty=true;
 action.paused=false;action.enabled=true;root.setTime(Math.min(t,duration));
 model.position.set(0,0,0);
 const angles=solve(original?neutral:ratios,avoid);
 $('angle').textContent=avoid ? Math.max(...angles).toFixed(1)+'°' : '—';
 $('original').setAttribute('aria-pressed',original);
 $('edited').setAttribute('aria-pressed',!original);
 bone('Hips').getWorldPosition(hips);
 // Keep long lateral translations within the orbit view without changing the pose.
 model.position.x=-hips.x*.85;
 const low=minimum();
 model.position.y=grounding?-low:0;
 const shown=low+model.position.y;
 shadow.position.x=model.position.x+hips.x;shadow.position.z=hips.z;
 shadow.material.opacity=Math.max(.2,1-4*Math.max(0,shown));
 $('raw').textContent=mm(low);$('shown').textContent=mm(shown);
 $('seek').value=t;fill($('seek'));$('now').textContent=t.toFixed(2)+' s';
 $('frame').textContent=(zh?'帧 ':'Frame ')+(Math.round(t*fps)+1)+' / '+(Math.round(duration*fps)+1);
}
function mm(x){return (Math.abs(x)<.00005?'0.0':(x*1000).toFixed(1))+' mm'}
function fill(r){r.style.setProperty('--fill',(100*(+r.value-r.min)/(r.max-r.min))+'%')}
function animate(ts){
 if(document.hidden){last=0;requestAnimationFrame(animate);return}
 const dt=last ? Math.min(.14,(ts-last)/1000) : 0;last=ts;
 if(playing){
  t+=dt*Number($('rate').value);
  if(t>=duration){
   if(loop){t%=duration;action.reset().play()}else{t=duration;playing=false;button()}
  }
  pose();
 }
 orbit.update();
 if(dirty){renderer.render(scene,camera);dirty=false}
 requestAnimationFrame(animate);
}
function captions(){
 $('title').textContent=clips[index][zh?2:1];
 $('sample').textContent=pad(index+1)+' / 10   ·   24 FPS';
 document.querySelectorAll('#library b').forEach((b,i)=>b.textContent=clips[i][zh?2:1]);
}
function button(){
 $('play').innerHTML='<svg viewBox="0 0 24 24"><path d="'+(playing?'M6 4h4v16H6zM14 4h4v16h-4z':'M6 3l15 9L6 21z')+'"/></svg>';
 $('play').setAttribute('aria-label',playing?'Pause':'Play');
}
function pause(){playing=false;button()}
function step(n){pause();t=THREE.MathUtils.clamp((Math.round(t*fps)+n)/fps,0,duration);pose()}
function controls(){
 clips.forEach((c,i)=>{
  const b=document.createElement('button');b.dataset.clip=c[0];b.innerHTML='<span>'+pad(i+1)+'</span><b></b>';
  b.onclick=()=>select(i);$('library').appendChild(b);
 });
 for (const [key,name,cn,min,max] of [['legs','Legs','腿长',.65,1.65],['arms','Arms','臂长',.70,1.45],['head','Head','头部',.8,1.2]]){
  const label=document.createElement('label');
  label.innerHTML='<span data-zh="'+cn+'">'+name+'</span><input type="range" min="'+min+'" max="'+max+'" step=".01" value="1" id="'+key+'"><output>1.00×</output>';
  $('ratios').appendChild(label);const el=$(key);fill(el);
  el.oninput=()=>{pause();ratios[key]=Number(el.value);compare(false)};
 }
 function compare(before){
  pause();original=before;
  for(const k of Object.keys(ratios)){
   const el=$(k);el.value=(before?neutral:ratios)[k];fill(el);
   el.nextElementSibling.textContent=(+el.value).toFixed(2)+'×';
  }
  pose();
 }
 $('original').onclick=()=>compare(true);
 $('edited').onclick=()=>compare(false);
 $('reset').onclick=()=>{Object.assign(ratios,neutral);compare(false)};
 $('avoid').onclick=()=>{avoid=!avoid;$('avoid').setAttribute('aria-checked',avoid);pose()};
 $('prev').onclick=()=>step(-1);$('next').onclick=()=>step(1);
 $('play').onclick=()=>{if(t>=duration){action.reset().play();t=0}playing=!playing;button()};
 $('loop').onclick=()=>{loop=!loop;$('loop').setAttribute('aria-pressed',loop)};
 $('seek').oninput=()=>{pause();t=Number($('seek').value);pose()};
 $('ground').onclick=()=>{grounding=!grounding;$('ground').setAttribute('aria-checked',grounding);pose()};
 $('rig').onclick=()=>{dirty=true;rig.visible=!rig.visible;$('rig').setAttribute('aria-pressed',rig.visible)};
 $('resetView').onclick=resetView;
 $('expand').onclick=()=>{if(document.fullscreenElement)document.exitFullscreen();else document.documentElement.requestFullscreen?.().catch(()=>{})};
 const labels=[...document.querySelectorAll('[data-zh]')];labels.forEach(el=>el.dataset.en=el.textContent);
 $('language').onclick=()=>{
   zh=!zh;document.documentElement.lang=zh?'zh-CN':'en';$('language').textContent=zh?'EN':'中文';
   labels.forEach(el=>el.textContent=el.dataset[zh?'zh':'en']);captions();pose();
 };
 document.addEventListener('keydown',e=>{
  if(e.altKey||e.metaKey||e.ctrlKey||e.target.matches('select'))return;
  const k=e.key.toLowerCase();
  if(e.target.matches('input')&&k.startsWith('arrow'))return;
  const id={' ':'play','arrowleft':'prev','arrowright':'next',r:'resetView',b:'rig',f:'expand',g:'ground',c:'avoid'}[k];
  if(id){e.preventDefault();$(id).click()}
 });
}
async function main(){
 setupScene();
 const gltf=new GLTFLoader(),sets=await Promise.all(files.map(f=>gltf.loadAsync(f)));
 model=sets[0].scene;scene.add(model);
 model.traverse(o=>{if(o.isSkinnedMesh)mesh=o});
 paint();
 skeleton=mesh.skeleton.bones;eyes();
 solve=prepareRig(THREE,mesh);
 for(const set of sets)for(const clip of set.animations)byName.set(clip.name,clip);
 if(!clips.every(([name])=>byName.has(name)))throw new Error('Motion bank incomplete');
 minimum=prepareSkin(model,THREE); root=new THREE.AnimationMixer(model);
 rig=new THREE.SkeletonHelper(bone('Hips'));rig.visible=false;rig.renderOrder=10;rig.material.depthTest=false;rig.material.depthWrite=false;
 rig.material.vertexColors=false;rig.material.color.setHex(0x253cb4);scene.add(rig);
 controls();select(0);$('loading').hidden=true;requestAnimationFrame(animate);
}
main().catch(e=>{console.error(e);$('loading').textContent='Unable to load 3D. Open the downloaded HTML in Chrome or Edge with WebGL 2 enabled. '+String(e.message).slice(0,100)});
