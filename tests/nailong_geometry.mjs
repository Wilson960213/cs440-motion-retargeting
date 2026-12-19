// Offline geometry regression. Run with Node 24 from the repository root.
import {readFileSync} from 'node:fs';
import {registerHooks} from 'node:module';
import assert from 'node:assert/strict';
const url=new URL('../assets/web/vendor/three.module.min.js',import.meta.url).href;
registerHooks({resolve(name,ctx,next){
  return name==='three'? {shortCircuit:true,url}:next(name,ctx);
}});
const THREE=await import(url);
const {GLTFLoader}=await import('../assets/web/vendor/loaders/GLTFLoader.js');
const gltf=new GLTFLoader();
const read=name=>gltf.parseAsync(Uint8Array.from(readFileSync('demo/assets/models/nailong/'+name+'.glb')).buffer,'');
const [base,more]=await Promise.all(['nailong','nailong_showreel'].map(read));
const model=base.scene;
let mesh;
model.traverse(o=>{if(o.isSkinnedMesh)mesh=o});
const bones=mesh.skeleton.bones, names=bones.map(b=>b.name.replace(/^mixamorig:?/,''));
const joints=Object.fromEntries(bones.map((b,i)=>[names[i],b]));
const mixer=new THREE.AnimationMixer(model);
const clips=[...base.animations,...more.animations];
const {position,skinIndex,skinWeight}=mesh.geometry.attributes;
const ids=mesh.geometry.index.array;
const kind=Array.from({length:position.count},(_,i)=>{
 let max=-1,k;
 for(let j=0;j<4;j++)if(skinWeight.getComponent(i,j)>max){
  max=skinWeight.getComponent(i,j);k=skinIndex.getComponent(i,j)
 }
 const name=names[k];
 if(/ForeArm|Hand/.test(name))return name.startsWith('Left')?1:2;
 if(/Leg|Foot|Toe/.test(name))return name.startsWith('Left')?3:4;
 if(/Arm/.test(name))return 5;
 return 0;
});
// Collect whole triangles only. Ignore shared borders with differently labelled skin.
const regions=Array.from({length:5},()=>[]);
for(let i=0;i<ids.length;i+=3){
 const [a,b,c]=[ids[i],ids[i+1],ids[i+2]],k=kind[a];
 if(k<5 && k===kind[b]&&k===kind[c])regions[k].push([a,b,c]);
}
const coords=Array.from(kind,()=>new THREE.Vector3());
const boxes=regions.map(g=>g.map(()=>new THREE.Box3()));
const bounds=regions.map(()=>new THREE.Box3());
function update(){
 model.updateMatrixWorld(true);
 for(let i=0;i<position.count;i++)mesh.applyBoneTransform(i,coords[i].fromBufferAttribute(position,i));
 for(let k=0;k<regions.length;k++){
  bounds[k].makeEmpty();
  for(let j=0;j<regions[k].length;j++){
   const [a,b,c]=regions[k][j];
   const box=boxes[k][j];box.makeEmpty().expandByPoint(coords[a]).expandByPoint(coords[b]).expandByPoint(coords[c]);
   bounds[k].union(box);
  }
 }
}
const ray=new THREE.Ray(),spot=new THREE.Vector3();
function crosses(a,b,p,q,r){
 ray.origin.copy(a);ray.direction.subVectors(b,a);
 return !!ray.intersectTriangle(p,q,r,false,spot)&&spot.distanceToSquared(a)<a.distanceToSquared(b)-1e-12&&spot.distanceToSquared(a)>1e-12;
}
function hit(g,h){
 if(!bounds[g].intersectsBox(bounds[h]))return false;
 for(let j=0;j<regions[g].length;j++){
  const box=boxes[g][j];if(!box.intersectsBox(bounds[h]))continue;
  const [a,b,c]=regions[g][j].map(i=>coords[i]);
  for(let k=0;k<regions[h].length;k++){
   if(!box.intersectsBox(boxes[h][k]))continue;
   const [p,q,r]=regions[h][k].map(i=>coords[i]);
   if(crosses(a,b,p,q,r)||crosses(b,c,p,q,r)||crosses(c,a,p,q,r)||
      crosses(p,q,a,b,c)||crosses(q,r,a,b,c)||crosses(r,p,a,b,c))return true;
  }
 }
 return false;
}
function lengths(){
 const dist=(a,b)=>joints['Left'+a].getWorldPosition(new THREE.Vector3()).distanceTo(joints['Left'+b].getWorldPosition(new THREE.Vector3()));
 return [dist('UpLeg','Leg')+dist('Leg','Foot'),dist('Arm','ForeArm')+dist('ForeArm','Hand')];
}
const {prepareRig}=await import('../assets/web/nailong_rig.mjs');
const solve=prepareRig(THREE,mesh);
function pose(t,ratio,guard){
 mixer.setTime(t);
 return solve(ratio,guard);
}
const original={legs:1,arms:1,head:1};
// A smaller stride checks more frames. Use 1 to include every authored sample.
const stride=Number(process.argv[2]||17);
assert.ok(Number.isInteger(stride)&&stride>0);
const guard=process.env.RAW!=='1';
console.log('triangles',regions.map(g=>g.length));
for(const ratio of [original,{legs:1.35,arms:1.3,head:1.2},{legs:1.65,arms:1.45,head:1.2},{legs:.65,arms:.7,head:.8}]){
 const counts=[0,0,0,0];let worst=0,n=0,peakAngle=0;
 for(const clip of clips){
  mixer.stopAllAction();
  const action=mixer.clipAction(clip).setLoop(THREE.LoopOnce,1);
  action.clampWhenFinished=true;action.reset().play();
  for(let i=0;i<=Math.round(clip.duration*24);i+=stride){
   pose(i/24,original,false);const ref=lengths();
   const turns=pose(i/24,ratio,guard);peakAngle=Math.max(peakAngle,...turns);const [a,b]=lengths();
   worst=Math.max(worst,Math.abs(a/ref[0]-ratio.legs),Math.abs(b/ref[1]-ratio.arms));
   update();n++;
   const flags=[hit(1,0)||hit(2,0),hit(3,4),hit(1,2),hit(1,3)||hit(2,4)||hit(1,4)||hit(2,3)];
   for(const [j,h] of flags.entries()){
    counts[j]+=Number(h);
    if(h&&counts[j]<=5)console.log(clip.name,i,j);
   }
  }
 }
 console.log(ratio,{frames:n,hits:counts,peakAngle,worstLengthError:worst});
 if(stride===1)assert.equal(n,2017);
 if(guard&&[1,17].includes(stride))assert.deepEqual(counts,[0,0,0,0],'selected triangle crossings');
 assert.ok(worst<1e-4,'slider must match actual shoulder-to-wrist and hip-to-ankle chain lengths');
}
