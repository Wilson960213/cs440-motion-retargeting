import { shoeFit } from './shoe_fit.mjs';
import { prepareSkin } from './clearance.mjs';
import { duration, sample } from './playback.mjs';
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { VRMLoaderPlugin, VRMUtils } from 'three-vrm';

// ------------------------------------------------------------------ state
const state = {
  catalog: null,
  avatarId: null,
  avatarToken: 0,
  clipName: null,
  loaded: {},          // avatarId -> { vrm, boneNames, bones, hips }
  animData: {},        // avatarId -> parsed json (with Float32Array buffers attached)
  vrmPromises: {},
  animPromises: {},
  clip: null,          // active clip payload (with _rot / _hips Float32Array)
  time: 0,
  playing: true,
  speed: 1,
  loop: true,
  scrubbing: false,
  proportions: { legs: 1, arms: 1, torso: 1, head: 1 },
  preset: 'standard',
};

const PROP_PRESETS = {
  standard: { legs: 1, arms: 1, torso: 1, head: 1 },
  chibi: { legs: 0.5, arms: 0.6, torso: 0.55, head: 1.9 },
  longleg: { legs: 1.5, arms: 1.28, torso: 0.85, head: 0.72 },
};
const PROP_SPEC = [
  ['J_Bip_C_Hips', 'hips', 'hips'],
  ['J_Bip_C_Spine', 'spine', 'hips'],
  ['J_Bip_C_Chest', 'chest', 'spine'],
  ['J_Bip_C_UpperChest', 'upperChest', 'chest'],
  ['J_Bip_C_Neck', 'neck', 'upperChest'],
  ['J_Bip_C_Head', 'head', 'neck'],
];
for (const side of ['L', 'R']) {
  PROP_SPEC.push(
    [`J_Bip_${side}_Shoulder`, 'shoulder', 'upperChest'],
    [`J_Bip_${side}_UpperArm`, 'upperArm', 'shoulder'],
    [`J_Bip_${side}_LowerArm`, 'lowerArm', 'upperArm'],
    [`J_Bip_${side}_Hand`, 'hand', 'lowerArm'],
    [`J_Bip_${side}_UpperLeg`, 'upperLeg', 'hips'],
    [`J_Bip_${side}_LowerLeg`, 'lowerLeg', 'upperLeg'],
    [`J_Bip_${side}_Foot`, 'foot', 'lowerLeg'],
    [`J_Bip_${side}_ToeBase`, 'toe', 'foot'],
  );
}

const $ = (id) => document.getElementById(id);
const canvas = $('view');

// ------------------------------------------------------------------ three
const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true });
renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
renderer.setSize(window.innerWidth, window.innerHeight, false);
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.toneMapping = THREE.NoToneMapping;

const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(30, window.innerWidth / window.innerHeight, 0.05, 80);
camera.position.set(0.62, 1.34, 4.15);

const controls = new OrbitControls(camera, canvas);
controls.target.set(0, 0.94, 0);
controls.enableDamping = true;
controls.dampingFactor = 0.08;
controls.enablePan = false;
controls.minDistance = 1.6;
controls.maxDistance = 7.0;
controls.minPolarAngle = 0.18;
controls.maxPolarAngle = Math.PI / 2 - 0.015;
controls.update();

// lights: soft studio; three-vrm MToon reads scene lights
const hemi = new THREE.HemisphereLight(0xffffff, 0xdfe6f3, 0.55);
scene.add(hemi);
const key = new THREE.DirectionalLight(0xffffff, 1.1);
key.position.set(1.6, 2.8, 2.6);
scene.add(key);
const fill = new THREE.DirectionalLight(0xdbe7ff, 0.25);
fill.position.set(-2.4, 1.4, 1.8);
scene.add(fill);
const rim = new THREE.DirectionalLight(0xffffff, 0.35);
rim.position.set(-1.2, 2.4, -2.6);
scene.add(rim);

// bright studio stage: radial gradient floor + soft contact blob shadow
function makeRadialTexture(stops, size = 512) {
  const c = document.createElement('canvas');
  c.width = c.height = size;
  const g = c.getContext('2d');
  const grad = g.createRadialGradient(size / 2, size / 2, 0, size / 2, size / 2, size / 2);
  for (const [off, col] of stops) grad.addColorStop(off, col);
  g.fillStyle = grad;
  g.fillRect(0, 0, size, size);
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

const floorTex = makeRadialTexture([
  [0.0, 'rgba(255,255,255,0.96)'],
  [0.32, 'rgba(244,247,252,0.86)'],
  [0.62, 'rgba(230,236,246,0.55)'],
  [1.0, 'rgba(220,228,242,0)'],
]);
const floor = new THREE.Mesh(
  new THREE.PlaneGeometry(18, 18),
  new THREE.MeshBasicMaterial({ map: floorTex, transparent: true, depthWrite: false })
);
floor.rotation.x = -Math.PI / 2;
floor.position.y = 0;
floor.renderOrder = 0;
scene.add(floor);

const shadowTex = makeRadialTexture([
  [0.0, 'rgba(24,34,58,0.58)'],
  [0.45, 'rgba(24,34,58,0.33)'],
  [0.8, 'rgba(24,34,58,0.07)'],
  [1.0, 'rgba(24,34,58,0)'],
], 256);
const blob = new THREE.Mesh(
  new THREE.PlaneGeometry(1.75, 1.15),
  new THREE.MeshBasicMaterial({ map: shadowTex, transparent: true, depthWrite: false })
);
blob.rotation.x = -Math.PI / 2;
blob.position.set(0, 0.012, 0);
blob.renderOrder = 1;
scene.add(blob);

// ------------------------------------------------------------------ loading helpers
const loader = new GLTFLoader();
loader.register((parser) => new VRMLoaderPlugin(parser));

const loadingEl = $('loading');
const loadText = $('loadText');
const loadFill = $('loadFill');
function showLoading(text) {
  loadText.textContent = text || '正在加载…';
  loadFill.style.width = '0%';
  loadingEl.classList.remove('hide');
}
function hideLoading() {
  loadingEl.classList.add('hide');
}
function setLoadProgress(frac) {
  loadFill.style.width = Math.round(Math.max(0, Math.min(1, frac)) * 100) + '%';
}

function ensureAnim(id) {
  if (state.animData[id]) return Promise.resolve(state.animData[id]);
  if (!state.animPromises[id]) {
    state.animPromises[id] = fetch(`./data/anim_${id}.json`)
      .then((r) => {
        if (!r.ok) throw new Error('anim data HTTP ' + r.status);
        return r.json();
      })
      .then((j) => {
        for (const k in j.clips) {
          const c = j.clips[k];
          c._rot = b64f32(c.rot);
          c._hips = b64f32(c.hips);
                    const residual=shoeFit[id]?.[k];
          if (residual) {
            if (residual.length!==c.frames) throw new Error('Shoe correction length');
            residual.forEach((dz,i)=>{ c._hips[i*3+1]+=dz; });
          }
          delete c.rot;
          delete c.hips;
        }
        state.animData[id] = j;
        return j;
      });
  }
  return state.animPromises[id];
}

function ensureVrm(id) {
  if (state.loaded[id]) return Promise.resolve(state.loaded[id]);
  if (!state.vrmPromises[id]) {
    const av = state.catalog.avatars.find((a) => a.id === id);
    state.vrmPromises[id] = new Promise((resolve, reject) => {
      loader.load(
        './' + av.vrm,
        (gltf) => {
          const vrm = gltf.userData.vrm;
          if (!vrm) { reject(new Error('not a VRM file')); return; }
          VRMUtils.rotateVRM0(vrm); // VRM 0.x faces -Z -> rotate to +Z
          // raw humanoid bones are driven manually; stop vrm.update() from resetting them to rest
          if (vrm.humanoid) vrm.humanoid.autoUpdateHumanBones = false;
          vrm.scene.traverse((o) => { o.frustumCulled = false; });
          vrm.scene.visible = false;
          scene.add(vrm.scene);
          const rec = { vrm, bones: {}, hips: null, raw: state.animData[id], restScale: {}, restSceneY: vrm.scene.position.y };
          resolve(rec);
        },
        (ev) => {
          if (ev && ev.total) setLoadProgress(ev.loaded / ev.total);
          else if (ev && ev.loaded) setLoadProgress(Math.min(0.95, ev.loaded / 15000000));
        },
        (err) => reject(err)
      );
    });
  }
  return state.vrmPromises[id];
}

function b64f32(b64) {
  const bin = atob(b64);
  const u8 = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) u8[i] = bin.charCodeAt(i);
  return new Float32Array(u8.buffer);
}

// bind the bones referenced by the animation payload onto the loaded VRM
function bindSkeleton(rec, anim) {
  if (rec.bound) return;
  const missing = [];
  for (const name of anim.bones) {
    const node = rec.vrm.scene.getObjectByName(name);
    if (!node) missing.push(name);
    rec.bones[name] = node || null;
    if (node) rec.restScale[name] = node.scale.clone();
  }
  rec.missing = missing;
  if (missing.length) console.warn('bones missing in VRM:', missing.join(', '));
  rec.hips = rec.bones['J_Bip_C_Hips'];
  rec.boneNames = anim.bones.slice();
  rec.minimumY = prepareSkin(rec.vrm.scene, THREE);
  rec.bound = true;
}

// ------------------------------------------------------------------ pose application
const _qa = new THREE.Quaternion();
const _qb = new THREE.Quaternion();

function applyPose(rec, clip, tSec) {
  if (!rec || !clip) return;
  const nb = rec.boneNames.length;
  const [i0, i1, frac] = sample(clip, tSec, state.loop);
  const rot = clip._rot;
  const hips = clip._hips;

  for (let bi = 0; bi < nb; bi++) {
    const node = rec.bones[rec.boneNames[bi]];
    if (!node) continue;
    const o0 = (i0 * nb + bi) * 4;
    const o1 = (i1 * nb + bi) * 4;
    _qa.set(rot[o0], rot[o0 + 1], rot[o0 + 2], rot[o0 + 3]);
    _qb.set(rot[o1], rot[o1 + 1], rot[o1 + 2], rot[o1 + 3]);
    _qa.slerp(_qb, frac);
    node.quaternion.copy(_qa);
  }
  if (rec.hips && hips) {
    const h0 = i0 * 3;
    const h1 = i1 * 3;
    rec.hips.position.set(
      hips[h0] + (hips[h1] - hips[h0]) * frac,
      hips[h0 + 1] + (hips[h1 + 1] - hips[h0 + 1]) * frac,
      hips[h0 + 2] + (hips[h1 + 2] - hips[h0 + 2]) * frac
    );
  }
}

// ------------------------------------------------------------------ live proportions
function applyProportions(rec) {
  if (!rec || !rec.bones) return;
  const p = state.proportions;
  const T = {
    hips: 1,
    spine: p.torso, chest: p.torso, upperChest: p.torso, neck: p.torso, head: p.head,
    shoulder: p.arms, upperArm: p.arms, lowerArm: p.arms, hand: 1,
    upperLeg: p.legs, lowerLeg: p.legs, foot: 1, toe: 1,
  };
  const scene = rec.vrm.scene;
  scene.position.y = rec.restSceneY ?? 0;
  for (const [name] of PROP_SPEC) {
    if (rec.bones[name]) rec.bones[name].scale.copy(rec.restScale[name]);
  }
  // The reference may be airborne or inverted. Use skinned surfaces excluding loose hair.
  const source = rec.minimumY();
  // Some imported clips dip below zero even at the original proportions.
  if (Object.values(p).every(v=>v===1)) {
    if (Number.isFinite(source) && source < 0) {
      scene.position.y -= source;
      scene.updateMatrixWorld(true);
    }
    return;
  }
  for (const [name,key,parentKey] of PROP_SPEC) {
    if (rec.bones[name]) rec.bones[name].scale.multiplyScalar(T[key] / T[parentKey]);
  }
  const target = rec.minimumY();
  if (Number.isFinite(source) && Number.isFinite(target)) {
    scene.position.y += Math.max(0,source)-target;
    scene.updateMatrixWorld(true);
  }
}

function setProportions(next, preset) {
  state.proportions = { ...state.proportions, ...next };
  state.preset = preset || null;
  syncPropUI();
  applyProportions(state.loaded[state.avatarId]);
  if (state.clip) updateClipHud();
}

function syncPropUI() {
  const map = { legs: ['propLegs', 'valLegs'], arms: ['propArms', 'valArms'],
                torso: ['propTorso', 'valTorso'], head: ['propHead', 'valHead'] };
  for (const k in map) {
    const [id, vid] = map[k];
    const input = $(id);
    const val = $(vid);
    if (input) input.value = String(state.proportions[k]);
    if (val) val.textContent = state.proportions[k].toFixed(2);
  }
  const box = $('propPresets');
  if (box) for (const b of box.querySelectorAll('button')) b.classList.toggle('on', b.dataset.p === state.preset);
}

// ------------------------------------------------------------------ UI
function buildUI() {
  const cat = state.catalog;

  // avatars
  const avBox = $('avatars');
  avBox.innerHTML = '';
  for (const av of cat.avatars) {
    const b = document.createElement('button');
    b.className = 'av';
    b.dataset.id = av.id;
    b.innerHTML = `<span class="badge">${av.letter}</span>
      <span><span class="nm">${av.name}</span><br><span class="cn">${av.cn}</span></span>`;
    b.addEventListener('click', () => selectAvatar(av.id));
    avBox.appendChild(b);
  }

  // clips
  const clipBox = $('clips');
  clipBox.innerHTML = '';
  const featured = cat.clips.filter((c) => c.featured);
  const extra = cat.clips.filter((c) => !c.featured);
  const addGroup = (title, arr) => {
    if (!arr.length) return;
    const h = document.createElement('div');
    h.className = 'sub-h';
    h.textContent = title;
    clipBox.appendChild(h);
    for (const c of arr) {
      const b = document.createElement('button');
      b.className = 'clip';
      b.dataset.clip = c.clip;
      b.innerHTML = `<span class="en">${c.en}</span><span class="cn">${c.cn}</span>`;
      b.addEventListener('click', () => selectClip(c.clip));
      clipBox.appendChild(b);
    }
  };
  addGroup('展示动作 · SHOWCASE', featured);
  addGroup('更多动作 · MORE', extra);

  // proportions
  const propMap = { legs: ['propLegs', 'valLegs'], arms: ['propArms', 'valArms'],
                     torso: ['propTorso', 'valTorso'], head: ['propHead', 'valHead'] };
  for (const k in propMap) {
    const input = $(propMap[k][0]);
    if (input) input.addEventListener('input', () => {
      setProportions({ [k]: parseFloat(input.value) }, null);
    });
  }
  $('boneLab').addEventListener('toggle', () => {
    if (!$('boneLab').open) setProportions({...PROP_PRESETS.standard},'standard');
  });
  const presets = $('propPresets');
  if (presets) for (const b of presets.querySelectorAll('button')) {
    b.addEventListener('click', () => {
      const preset = PROP_PRESETS[b.dataset.p];
      if (preset) setProportions({ ...preset }, b.dataset.p);
    });
  }
  syncPropUI();

  // speed
  for (const b of $('speeds').querySelectorAll('button')) {
    b.addEventListener('click', () => {
      state.speed = parseFloat(b.dataset.s);
      for (const x of $('speeds').querySelectorAll('button')) x.classList.toggle('on', x === b);
    });
  }
  $('btnLoop').addEventListener('click', () => {
    state.loop = !state.loop;
    state.time = Math.min(state.time, clipDuration());
    updateClipHud();
    $('btnLoop').classList.toggle('on', state.loop);
  });
  $('btnPlay').addEventListener('click', togglePlay);
  $('btnPrev').addEventListener('click', () => stepClip(-1));
  $('btnNext').addEventListener('click', () => stepClip(1));

  const scrub = $('scrub');
  scrub.addEventListener('input', () => {
    if (!state.clip) return;
    state.time = (scrub.value / 1000) * clipDuration();
    updatePlayLabel();
  });
  scrub.addEventListener('pointerdown', () => { state.scrubbing = true; });
  window.addEventListener('pointercancel', () => { state.scrubbing = false; });
  window.addEventListener('pointerup', () => { state.scrubbing = false; });

  document.addEventListener('keydown', (e) => {
    if (e.target && /input|textarea/i.test(e.target.tagName)) return;
    if (e.code === 'Space') { e.preventDefault(); togglePlay(); }
    else if (e.code === 'ArrowRight') stepClip(1);
    else if (e.code === 'ArrowLeft') stepClip(-1);
  });
}

function clipDuration() {
  return state.clip ? duration(state.clip, state.loop) : 0;
}

function togglePlay() {
  if (!state.clip) return;
  if (!state.playing && state.time >= clipDuration() - 0.02) state.time = 0;
  state.playing = !state.playing;
  updatePlayLabel();
}
function updatePlayLabel() {
  $('btnPlay').textContent = state.playing ? '❚❚' : '▶';
}

function stepClip(dir) {
  const list = state.catalog.clips;
  let i = list.findIndex((c) => c.clip === state.clipName);
  if (i < 0) i = 0;
  i = (i + dir + list.length) % list.length;
  selectClip(list[i].clip);
}

function updateClipHud() {
  if (!state.clip) return;
  const cat = state.catalog;
  const idx = cat.clips.findIndex((c) => c.clip === state.clipName);
  const av = cat.avatars.find((a) => a.id === state.avatarId);
  $('clipIdx').textContent = String(idx + 1).padStart(2, '0');
  $('clipTotal').textContent = String(cat.clips.length).padStart(2, '0');
  $('titleEn').textContent = state.clip.en;
  $('titleCn').textContent = state.clip.cn;
  $('titleMeta').textContent =
    `clip ${state.clipName} · Avatar ${av ? av.letter : ''} ${av ? av.name : ''} · ${state.clip.frames} frames · source clearance ${state.loop ? "· 0.4s loop blend" : ""}` +
    (state.preset === 'standard' ? ' · 原始角色' : ' · 实验性骨骼缩放');
  $('tDur').textContent = clipDuration().toFixed(2);
}

async function selectAvatar(id) {
  if (!state.catalog) return;
  const token = ++state.avatarToken;
  const av = state.catalog.avatars.find((a) => a.id === id);
  if (!state.loaded[id]) showLoading(`正在加载 ${av.name} · ${av.cn}…`);
  try {
    const [anim, rec] = await Promise.all([ensureAnim(id), ensureVrm(id)]);
    if (token !== state.avatarToken) return;
    rec.raw = anim;
    bindSkeleton(rec, anim);
    if (rec.hips && rec.restHipsY === undefined) rec.restHipsY = rec.hips.position.y;
    if (state.avatarId !== id) {
      state.proportions={...PROP_PRESETS.standard};
      state.preset='standard';
      $('boneLab').open=false;
      syncPropUI();
    }
    state.avatarId = id;
    state.loaded[id] = rec;
    for (const k in state.loaded) state.loaded[k].vrm.scene.visible = (k === id);
    for (const b of $('avatars').querySelectorAll('.av')) b.classList.toggle('on', b.dataset.id === id);
    if (state.clipName) {
      const c = anim.clips[state.clipName];
      if (c) {
        state.clip = c;
        updateClipHud();
        applyPose(rec, c, state.time);
      }
    }
    hideLoading();
  } catch (err) {
    console.error(err);
    loadText.textContent = '加载失败：' + (err && err.message ? err.message : err);
  }
}

async function selectClip(name) {
  const av = state.catalog.avatars.find((a) => a.id === state.avatarId);
  if (!av) return;
  let anim;
  try {
    anim = await ensureAnim(state.avatarId);
    const rec = await ensureVrm(state.avatarId);
    bindSkeleton(rec, anim);
  } catch (err) {
    console.error(err);
    return;
  }
  const c = anim.clips[name];
  if (!c) { console.warn('clip not found', name); return; }
  state.clipName = name;
  state.clip = c;
  state.time = 0;
  state.playing = true;
  for (const b of $('clips').querySelectorAll('.clip')) b.classList.toggle('on', b.dataset.clip === name);
  updateClipHud();
  updatePlayLabel();
  applyPose(state.loaded[state.avatarId], c, 0);
}

// ------------------------------------------------------------------ loop
let last = performance.now();
function tick(now) {
  requestAnimationFrame(tick);
  const dt = Math.min(0.05, Math.max(0, (now - last) / 1000));
  last = now;

  const rec = state.loaded[state.avatarId];
  const dur = clipDuration();
  if (rec && state.clip) {
    if (state.playing && !state.scrubbing && dur > 0) {
      state.time += dt * state.speed;
      if (state.time >= dur) {
        if (state.loop) state.time %= dur;
        else { state.time = dur; state.playing = false; updatePlayLabel(); }
      }
    }
    applyPose(rec, state.clip, Math.min(state.time, dur));
    applyProportions(rec);
    if (rec.vrm && rec.vrm.update) rec.vrm.update(dt);
    $('tCur').textContent = state.time.toFixed(2);
    if (!state.scrubbing) $('scrub').value = String(dur > 0 ? Math.round((state.time / dur) * 1000) : 0);
    $('progFill').style.width = (dur > 0 ? (state.time / dur) * 100 : 0) + '%';
    // subtle breathing of the contact shadow while airborne motions play
    const hipsY = rec.hips ? rec.hips.position.y : 0;
    const lift = Math.max(0, hipsY - (rec.restHipsY || hipsY));
    blob.material.opacity = 1 / (1 + lift * 0.9);
    blob.scale.setScalar(1 + lift * 0.25);
  }
  controls.update();
  renderer.render(scene, camera);
}

window.addEventListener('resize', () => {
  camera.aspect = window.innerWidth / window.innerHeight;
  camera.updateProjectionMatrix();
  renderer.setSize(window.innerWidth, window.innerHeight, false);
});

// ------------------------------------------------------------------ boot
async function init() {
  try {
    const cat = await fetch('./data/catalog.json').then((r) => r.json());
    state.catalog = cat;
    buildUI();
    await selectAvatar(cat.avatars[0].id);
    await selectClip(cat.clips[0].clip);
    updatePlayLabel();
    // Preserve the bind-pose height captured by selectAvatar for every avatar.
    requestAnimationFrame(tick);
  } catch (err) {
    console.error(err);
    loadText.textContent = '初始化失败：' + (err && err.message ? err.message : err);
  }
}

window.__app = { state, selectAvatar, selectClip, applyPose, applyProportions, setProportions, scene, camera, controls };
init();
