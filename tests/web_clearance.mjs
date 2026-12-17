// Run from the root of the reviewed checkout with node. Use original transform code and raw joint transforms only.
import fs from "node:fs";
import {pathToFileURL,fileURLToPath} from "node:url";
import path from 'node:path';
const read=f=>fs.readFileSync(f,"utf8");
const src=read('assets/web/app.js');
const THREE=await import(pathToFileURL(path.resolve('assets/web/vendor/three.module.min.js')).href);
const {sample}=await import(pathToFileURL(path.resolve('assets/web/playback.mjs')).href);
const {shoeFit}=await import(pathToFileURL(path.resolve('assets/web/shoe_fit.mjs')).href);
const {prepareSkin}=await import(pathToFileURL(path.resolve('assets/web/clearance.mjs')).href);
const orig=src.slice(src.indexOf('const PROP_PRESETS'),src.indexOf('const $ ='))+'\n'+src.slice(src.indexOf('function bindSkeleton('),src.indexOf('function setProportions('));
const state={loop:false};
const {bindSkeleton,applyPose,applyProportions,PROP_PRESETS}=new Function('THREE','state','sample','prepareSkin',orig+'\nreturn {bindSkeleton,applyPose,applyProportions,PROP_PRESETS}')(THREE,state,sample,prepareSkin);
let output=['avatar,clip,frame1,preset,scene_y,left_hand_y,right_hand_y,left_foot_y,right_foot_y,head_y,reference_y,contact_min_y,body_min_y,body_below_minus_10mm,vertex_count'];
for(const avatar of ['AvatarSample_A','AvatarSample_B','AvatarSample_C']){
 const anim=JSON.parse(read('assets/web/data/anim_'+avatar+'.json'));
 const vrm=fs.readFileSync('assets/rigs/anime/'+avatar+'.vrm');
 const g=JSON.parse(vrm.subarray(20,20+vrm.readUInt32LE(12)).toString('utf8'));
 const nodes=g.nodes.map(n=>{
   const b=new THREE.Object3D();b.name=n.name;
   if(n.translation)b.position.fromArray(n.translation);
   if(n.rotation)b.quaternion.fromArray(n.rotation);
   if(n.scale)b.scale.fromArray(n.scale);
   if(n.matrix)b.applyMatrix4(new THREE.Matrix4().fromArray(n.matrix));
   return b;
 });
 g.nodes.forEach((n,i)=>(n.children||[]).forEach(c=>nodes[i].add(nodes[c])));
 const scene=new THREE.Group();
 // Offline linear skinning at the browser's joint pose, before spring dynamics and optional morphs.
 const bin=vrm.byteOffset+28+vrm.readUInt32LE(12);
 const arr=i=>{
   const a=g.accessors[i],b=g.bufferViews[a.bufferView],n={VEC3:3,VEC4:4,MAT4:16,SCALAR:1}[a.type];
   const Type={5123:Uint16Array,5126:Float32Array,5125:Uint32Array,5121:Uint8Array}[a.componentType];
   if(!Type||a.normalized||a.sparse||b.byteStride && b.byteStride!==Type.BYTES_PER_ELEMENT*n)throw Error('Unsupported buffer');
   return new Type(vrm.buffer,bin+(b.byteOffset||0)+(a.byteOffset||0),n*a.count);
 };
 const body=g.nodes.find(n=>n.name==='Body'),skin=g.skins[body.skin],prims=g.meshes[body.mesh].primitives;
 const attrs=prims[0].attributes,ids=new Set();
 for(const prim of prims){
    for(const key of ['POSITION','JOINTS_0','WEIGHTS_0'])if(prim.attributes[key]!==attrs[key])throw Error('Multiple buffers');
    const masked=/F00_008_01_Bottoms/.test(g.materials[prim.material].name);
    const xyz=arr(attrs.POSITION);
    for(const ix of arr(prim.indices))if(!masked || xyz[ix*3+1]>=.60)ids.add(ix);
 }
 const pos=arr(attrs.POSITION),joints=arr(attrs.JOINTS_0),wt=arr(attrs.WEIGHTS_0),ib=arr(skin.inverseBindMatrices);
 const inv=skin.joints.map((k,i)=>new THREE.Matrix4().fromArray(ib,16*i));
 const skinY=()=>{
   const world=skin.joints.map((k,i)=>new THREE.Matrix4().multiplyMatrices(nodes[k].matrixWorld,inv[i]).elements);
   let low=Infinity,below=0;
   for(const i of ids){
     let y=0,w=0;
     for(let k=i*4;k<i*4+4;k++)if(wt[k]){
        const m=world[joints[k]];
        y+=wt[k]*(m[1]*pos[i*3]+m[5]*pos[i*3+1]+m[9]*pos[i*3+2]+m[13]);
        w+=wt[k];
     }
     if(Math.abs(w-1)>0.01)throw Error('Unnormalized weights');
     y/=w;low=Math.min(low,y);if(y<-.01)below++;
   }
   return [low,below,ids.size];
 };
 g.scenes[g.scene||0].nodes.forEach(n=>scene.add(nodes[n]));
 scene.rotation.y=Math.PI;
 for (const n of g.nodes.filter(n=>n.skin!==undefined)) {
   const sk=g.skins[n.skin], bind=arr(sk.inverseBindMatrices);
   const skeleton=new THREE.Skeleton(sk.joints.map(k=>nodes[k]),sk.joints.map((_,i)=>new THREE.Matrix4().fromArray(bind,i*16)));
   for (const prim of g.meshes[n.mesh].primitives){
     const geom=new THREE.BufferGeometry();
     for(const [attr,k,count] of [['position','POSITION',3],['skinIndex','JOINTS_0',4],['skinWeight','WEIGHTS_0',4]])
       geom.setAttribute(attr,new THREE.BufferAttribute(arr(prim.attributes[k]),count));
     geom.setIndex(new THREE.BufferAttribute(arr(prim.indices),1));
     const mesh=new THREE.SkinnedMesh(geom);mesh.name=n.name;mesh.material.name=g.materials[prim.material].name;mesh.bind(skeleton,new THREE.Matrix4());scene.add(mesh);
   }
 }
 const rec={vrm:{scene},bones:{},restScale:{},restSceneY:0};
 bindSkeleton(rec,anim);if(rec.missing.length)throw Error('Missing bone');
 for(const [name,c] of Object.entries(anim.clips)){
   for(const k of ['rot','hips'])c['_'+k]=new Float32Array(Uint8Array.from(Buffer.from(c[k],'base64')).buffer);
   const residual=shoeFit[avatar]?.[name];
   if(residual){
      if(residual.length!==c.frames)throw Error('Shoe correction length');
      residual.forEach((dz,i)=>{c._hips[i*3+1]+=dz;});
   }
 }
 rec.restHipsY=rec.hips.position.y;
 if(avatar==='AvatarSample_A'){applyPose(rec,anim.clips.Salute,0);rec.restHipsY=rec.hips.position.y}
 console.log(avatar,'hips',rec.restHipsY);
 const keys=['L_Hand','R_Hand','L_Foot','R_Foot','C_Head'];
 for(const clipName of Object.keys(anim.clips)){
  const prev = new Map();
  const clip=anim.clips[clipName];let min={y:10};
  for(let i=0;i<clip.frames;i++){
   let data={},ref;
   for(const [preset,props] of Object.entries({...PROP_PRESETS,legOnly:{...PROP_PRESETS.standard,legs:.5}})){
    state.proportions=props;applyPose(rec,clip,i/clip.fps);applyProportions(rec);scene.updateMatrixWorld(true);
    const low=rec.minimumY();
    if(!Number.isFinite(low))throw Error('No geometry');
    if(preset==='standard'){
      const corrected=scene.position.y;
      scene.position.y=rec.restSceneY;
      ref=Math.max(0,rec.minimumY());
      scene.position.y=corrected;
      scene.updateMatrixWorld(true);
    }
    if(Math.abs(low-ref)>.0001)throw Error([avatar,clipName,i,preset,low,ref].join(' '));
    const error=low-ref;
    if(prev.has(preset) && Math.abs(prev.get(preset)-error)>.0001)throw Error('Height jump relative to source');
    prev.set(preset,error);
    const body=skinY();
    if (body[0]<-.001 || (clipName==='Salute' && Math.abs(body[0])>.001))throw Error('Body clearance');
    const ys=keys.map(k=>rec.bones['J_Bip_'+k].matrixWorld.elements[13]);
    output.push([avatar,clipName,i+1,preset,scene.position.y,...ys,ref,low,...body].join(','));
    data[preset]=ys;
   }
   if(Math.min(...data.standard.slice(0,2))<min.y)min={y:Math.min(...data.standard.slice(0,2)),frame:i+1,data};
  }
  if(clipName==='Cartwheel')console.log('lowest standard hand',min.frame,...Object.entries(min.data).map(([k,a])=>[k,Math.round(1000*Math.min(a[0],a[1])),Math.round(1000*Math.min(a[2],a[3]))]));
 }
}
if(process.argv[2])fs.writeFileSync(process.argv[2],output.join('\n')+'\n');
console.log('PASS',output.length-1,'skin poses');
