// Nailong preview. Distances are metres. Sample the mixer before calling solve().
// Recompose from the authored TRS each time, including when seeking a paused frame.
export function prepareRig(THREE,mesh) {
 const bones=mesh.skeleton.bones;
 const names=bones.map(b=>b.name.replace(/^mixamorig:?/,''));
 const joints=Object.fromEntries(names.map((n,i)=>[n,bones[i]]));
 const {position,skinIndex,skinWeight}=mesh.geometry.attributes;
 const vec=()=>new THREE.Vector3();
 const axis=vec(),lateral=vec(),tmp=vec(),delta=vec(),anchor=vec();
 const rotation=new THREE.Matrix4(),world=new THREE.Matrix4(),inverse=new THREE.Matrix4();
 const sides=['Left','Right'].map((side,i)=>({
   sign:i===0?1:-1, upper:joints[side+'Arm'], elbow:joints[side+'ForeArm'],
   hand:joints[side+'Hand'], thigh:joints[side+'UpLeg'], ankle:joints[side+'Foot'],
   leg:[],tip:[],arm:[]
 }));
 const body=[],head=[];
 const roles=bones.map((b,i)=>{
  b.matrixAutoUpdate=false;
  return {b,name:names[i],parent:names[bones.indexOf(b.parent)]||''};
 });
 // The mesh has one material. Partition the skin by its strongest joint.
 for(let i=0;i<position.count;i++){
  let weight=-1,joint;
  for(let k=0;k<4;k++){
   const w=skinWeight.getComponent(i,k);
   if(w>weight){weight=w;joint=skinIndex.getComponent(i,k)}
  }
  const n=names[joint],side=sides[n.startsWith('Left')?0:1];
  if(/ForeArm|Hand/.test(n))side.arm.push(i);
  else if(/Leg|Foot|Toe/.test(n)){
   side.leg.push(i);
   if(!/UpLeg/.test(n)&&Math.abs(position.getX(i))>.068)side.tip.push(i);
  }
  else if(/Neck|Head/.test(n))head.push(i);
  else if(!/Arm/.test(n))body.push(i);
 }
 // The auto-rig assigned parts of the central belly and tail to both thighs.
 // Smooth just that seam toward the pelvis in this preview, leaving the GLBs intact.
 const smooth=THREE.MathUtils.smoothstep;
 for(const side of sides)for(const i of side.leg){
  const x=Math.abs(position.getX(i)),y=position.getY(i),z=position.getZ(i);
  const seam=(1-smooth(x,.052,.16))*smooth(y,.06,.097);
  const tail=(1-smooth(z,-.27,-.115))*smooth(y,.02,.14);
  const w=Math.max(seam,tail);
  if(!w)continue;
  const influences=new Map();
  for(let k=0;k<4;k++){
   const j=skinIndex.getComponent(i,k);
   influences.set(j,(influences.get(j)||0)+skinWeight.getComponent(i,k)*(1-w));
  }
  const pelvis=names.indexOf('Hips');
  influences.set(pelvis,(influences.get(pelvis)||0)+w);
  const top=[...influences].sort((a,b)=>b[1]-a[1]).slice(0,4);
  const sum=top.reduce((acc,row)=>acc+row[1],0);
  for(let k=0;k<4;k++){
   skinIndex.setComponent(i,k,top[k]?.[0]??0);
   skinWeight.setComponent(i,k,(top[k]?.[1]??0)/sum);
  }
 }
 skinIndex.needsUpdate=true;skinWeight.needsUpdate=true;
 // Bounds enclose the current skin, including the scaled head. Each plane pair
 // represents the support interval along one of the directions below.
 const axes=[];
 for(let x=0;x<=1;x++)for(let y=-1;y<=1;y++)for(let z=-1;z<=1;z++){
  if(x||y>0||(!y&&z>0))axes.push(new THREE.Vector3(x,y,z).normalize());
 }
 const point=vec(),center=vec();
 function skin(i){
  return mesh.applyBoneTransform(i,point.fromBufferAttribute(position,i)).applyMatrix4(mesh.matrixWorld);
 }
 function hull(ids){
  const lo=new Float64Array(axes.length),hi=new Float64Array(axes.length);
  function measure(){
   lo.fill(Infinity);hi.fill(-Infinity);
   for(const id of ids){
    const p=skin(id);
    for(let k=0;k<axes.length;k++){
     const d=axes[k].dot(p);
     if(d<lo[k])lo[k]=d;if(d>hi[k])hi[k]=d;
    }
   }
  }
  function inside(p){
   let depth=Infinity;
   for(let k=0;k<axes.length;k++){
    const d=axes[k].dot(p);
    depth=Math.min(depth,hi[k]-d,d-lo[k]);
    if(depth<-.01)break;
   }
   return depth;
  }
  return {measure,inside};
 }
 const volumes=[hull(body),hull(head),...sides.map(s=>hull(s.leg))];
 function turn(joint,degrees){
  // Apply a world rotation about the joint, preserving the original chain lengths.
  anchor.setFromMatrixPosition(joint.matrixWorld);
  rotation.makeRotationAxis(axis,degrees*Math.PI/180);
  world.multiplyMatrices(rotation,joint.matrixWorld).setPosition(anchor);
  inverse.copy(joint.parent.matrixWorld).invert();
  joint.matrix.multiplyMatrices(inverse,world);
  joint.updateMatrixWorld(true);
 }
 function legs(s){
  let angle=0;
  for(let pass=0;pass<6;pass++){
   let low=Infinity;
   for(const id of s.tip)low=Math.min(low,s.sign*delta.subVectors(skin(id),center).dot(lateral));
   if(low>=.058)break;
   delta.setFromMatrixPosition(s.ankle.matrixWorld).sub(tmp.setFromMatrixPosition(s.thigh.matrixWorld));
   axis.crossVectors(delta,lateral).multiplyScalar(s.sign).normalize();
   const step=Math.min(24-angle,Math.max(.3,Math.min(12,(.061-low)*165)));
   if(step<=0||axis.lengthSq()<.99)break;
   turn(s.thigh,step);angle+=step;
  }
  // At a steep hip bend a further rotation can turn the rear of the
  // thigh back through the pelvis. Shift the pivot a bounded distance instead.
  let deficit=0;
  for(const id of s.leg){
   if(Math.abs(position.getX(id))<.092 || position.getY(id)>.14)continue;
   deficit=Math.max(deficit,.05-s.sign*delta.subVectors(skin(id),center).dot(lateral));
  }
  if(deficit>0){
   const shift=Math.min(.056,deficit*1.15);
   anchor.setFromMatrixPosition(s.thigh.matrixWorld).addScaledVector(lateral,s.sign*shift);
   s.thigh.matrix.setPosition(anchor.applyMatrix4(inverse.copy(s.thigh.parent.matrixWorld).invert()));
   s.thigh.updateMatrixWorld(true);
  }
  return angle;
 }
 const shoulder=vec(),elbow=vec(),contact=vec(),fore=vec();
 function arms(s){
  let upperAngle=0,elbowAngle=0;
  shoulder.setFromMatrixPosition(s.upper.matrixWorld);
  // Weight the contact patch instead of following a single vertex that can
  // change abruptly at a triangle edge. A bent elbow can also open away from the trunk.
  for(let pass=0;pass<18;pass++){
   let depth=-Infinity,total=0;
   contact.set(0,0,0);
   if(pass)volumes[0].measure();
   for(const id of s.arm){
    const p=skin(id);
    let d=-Infinity;
    for(const hull of volumes)d=Math.max(d,hull.inside(p));
    if(d>-.008){
     const weight=(d+.008)**2;
     contact.addScaledVector(p,weight);total+=weight;
     depth=Math.max(depth,d);
    }
   }
   if(depth<=-.007)break;
   contact.multiplyScalar(1/total);
   elbow.setFromMatrixPosition(s.elbow.matrixWorld);
   const step=Math.min(12,(.010+depth)*200);
   const fraction=THREE.MathUtils.smoothstep(elbow.distanceTo(contact),.045,.21)
     * THREE.MathUtils.smoothstep(upperAngle,18,45);
   const twist=Math.min(54-elbowAngle,step*.86*fraction);
   const swing=Math.min(78-upperAngle,step*(1-.29*fraction));
   if(twist>0){
    fore.setFromMatrixPosition(s.hand.matrixWorld).sub(elbow);
    // Unfold a sharply bent elbow along the upper arm. Turning the
    // forearm straight outwards can otherwise fold it back onto the shoulder.
    axis.crossVectors(fore,delta.subVectors(elbow,shoulder)).normalize();
    turn(s.elbow,twist);elbowAngle+=twist;
   }
   if(swing>0){
    delta.copy(contact).lerp(elbow,.25).sub(shoulder);
    axis.crossVectors(delta,lateral).multiplyScalar(s.sign).normalize();
    turn(s.upper,swing);upperAngle+=swing;
   }
   if(twist+swing<.001)break;
  }
  return Math.max(upperAngle,elbowAngle);
 }
 function length(n,ratio){
  return /Leg$/.test(n)?ratio.legs:/Arm$/.test(n)?ratio.arms:1;
 }
 return function solve(ratio,guard=true){
  for(const {b,name,parent} of roles){
   b.updateMatrix();
   const a=length(name,ratio),p=length(parent,ratio);
   // Y runs along each limb. Scale the segment including its distal pivot,
   // then remove inherited stretch from the child's rotated basis, not its offset.
   const m=b.matrix.elements;
   if(a!==1){m[4]*=a;m[5]*=a;m[6]*=a}
   if(p!==1){m[1]/=p;m[5]/=p;m[9]/=p}
   if(name==='Head')b.matrix.scale(tmp.setScalar(ratio.head));
  }
  mesh.parent.updateMatrixWorld(true);
  if(!guard)return [0,0,0,0];
  const l=tmp.setFromMatrixPosition(sides[0].thigh.matrixWorld);
  const r=delta.setFromMatrixPosition(sides[1].thigh.matrixWorld);
  center.copy(l).lerp(r,.5);lateral.subVectors(l,r).normalize();
  const corrections=sides.map(legs);
  for(const hull of volumes)hull.measure();
  return corrections.concat(sides.map(arms));
 };
}
