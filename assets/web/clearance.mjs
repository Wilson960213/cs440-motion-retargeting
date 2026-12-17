// Retain the authored ground clearance when proportions change. All lengths are metres.
// For attached SkinnedMesh, world Y = Y(sum_i(w_i * jointWorld_i * inverseBind_i * bind * p)).
// Cache vertex data and compute only one matrix row per joint and pose.
export function prepareSkin(scene, THREE) {
  const groups = [];
  const seen = new Map(), attrIDs = new Map();
  const uid = (attr) => {
    if (!attrIDs.has(attr)) attrIDs.set(attr, attrIDs.size);
    return attrIDs.get(attr);
  };
  const v = new THREE.Vector3();
  scene.traverse(obj => {
    if (!obj.isSkinnedMesh || !obj.skeleton) return;
    // Hair is a secondary layer. Long strands on avatar B must never lift the feet.
    if (/hair/i.test([obj.name, obj.parent?.name, obj.material?.name].join(' '))) return;
    const { position, skinIndex, skinWeight } = obj.geometry.attributes;
    if (!position || !skinIndex || !skinWeight) return;
    const { bones, boneInverses } = obj.skeleton;
    // glTF materials can share buffers. Keep the union of their referenced indices.
    const key = [position, skinIndex, skinWeight].map(uid).join('/') + ':' + obj.skeleton.uuid;
    if (!seen.has(key)) seen.set(key, {obj, position, skinIndex, skinWeight, bones, boneInverses, ids:new Set()});
    const { ids } = seen.get(key);
    const index = obj.geometry.index;
    // AvatarSample_A has fully transparent trouser geometry below the shorts.
    const masked = /F00_008_01_Bottoms/.test(obj.material?.name ?? '');
    for (let i=0; i<(index ? index.count : position.count); ++i) {
      const id=index ? index.getX(i) : i;
      if (!masked || position.getY(id)>=.60) ids.add(id);
    }
  });
  for (const {obj, position, skinIndex, skinWeight, bones, boneInverses, ids} of seen.values()) {
    const points = new Float32Array(3*ids.size), weights = new Float32Array(4*ids.size);
    const joints = new Uint32Array(4*ids.size);
    let i=0;
    for (const id of ids) {
      v.fromBufferAttribute(position,id).applyMatrix4(obj.bindMatrix).toArray(points,3*i);
      for (let k=0;k<4;k++) {
        weights[4*i+k] = skinWeight.getComponent(id,k);
        joints[4*i+k] = 4*skinIndex.getComponent(id,k);
      }
      i++;
    }
    groups.push({bones,boneInverses,points,weights,joints,row:new Float64Array(4*bones.length)});
  }
  const temp = new THREE.Matrix4();
  return function minimumY() {
    scene.updateMatrixWorld(true);
    let low=Infinity;
    for (const {bones,boneInverses,points,weights,joints,row} of groups) {
      for (let i=0;i<bones.length;i++) {
        const m=temp.multiplyMatrices(bones[i].matrixWorld,boneInverses[i]).elements;
        row[i*4]=m[1];row[i*4+1]=m[5];row[i*4+2]=m[9];row[i*4+3]=m[13];
      }
      for (let i=0,j=0;i<points.length;i+=3,j+=4) {
        const x=points[i],y=points[i+1],z=points[i+2];
        let h=0;
        for(let k=j;k<j+4;k++) if(weights[k]) {
          const n=joints[k];
          h+=weights[k]*(x*row[n]+y*row[n+1]+z*row[n+2]+row[n+3]);
        }
        low=Math.min(low,h);
      }
    }
    return low;
  };
}
