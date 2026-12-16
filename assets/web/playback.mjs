// Preserve authored frames. Looping adds a preview-only transition after the clip.
export const LOOP_SECONDS = 0.4;

export function duration(clip, loop) {
  return clip.frames / clip.fps + (loop ? LOOP_SECONDS : 0);
}

export function sample(clip, seconds, loop) {
  const last = clip.frames - 1;
  const t = Math.max(0, seconds);
  const end = clip.frames / clip.fps;
  if (loop && t >= end) {
    const u = Math.min(1, (t - end) / LOOP_SECONDS);
    return [last, 0, u * u * (3 - 2 * u)];
  }
  const f = Math.min(last, t * clip.fps);
  const i = Math.floor(f);
  return [i, Math.min(i + 1, last), f - i];
}
