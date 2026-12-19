import { strict as assert } from 'node:assert';
import { readFileSync } from 'node:fs';
import { sample, duration } from '../assets/web/playback.mjs';
for (const letter of ['A','B','C']) {
  const data = JSON.parse(readFileSync(new URL('../assets/web/data/anim_AvatarSample_'+letter+'.json', import.meta.url)));
  assert.equal(Object.keys(data.clips).length, 15);
  for (const clip of Object.values(data.clips)) {
    const n = clip.frames - 1;
    const end = duration(clip,false);
    assert.deepEqual(sample(clip,end-.001,false),[n,n,0]);
    assert.deepEqual(sample(clip,end,false),[n,n,0]);
    assert.deepEqual(sample(clip,end,true),[n,0,0]);
    assert.ok(Math.abs(sample(clip,duration(clip,true),true)[2]-1)<1e-8);
    for (let i=0;i<=n;i++) {
      const [a,b,u] = sample(clip,i/clip.fps,true);
      assert.ok(Math.abs(a*(1-u)+b*u-i)<1e-6);
    }
  }
}
console.log('PASS 45 clip timelines, authored samples, final hold and loop endpoints');
