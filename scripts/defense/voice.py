"""Synthesize the rehearsal locally. Weights and per-cue waveforms stay outside Git."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import numpy as np
import soundfile as sf
from kokoro_onnx import Kokoro

root = Path(__file__).resolve().parents[2]
parser = argparse.ArgumentParser()
parser.add_argument('models', type=Path)
parser.add_argument('work', type=Path)
parser.add_argument('--ffmpeg', default='ffmpeg')
args = parser.parse_args()
talk = json.loads((root / 'docs/talk.json').read_text(encoding='utf8'))
folder = args.work / 'audio'
folder.mkdir(parents=True, exist_ok=True)
tts = Kokoro(str(args.models/'kokoro-v1.0.onnx'), str(args.models/'voices-v1.0.bin'))
sr = 24000
out = np.zeros(550*sr,dtype=np.float32)
offset = 0
srt = []


def stamp(t):
    ms = int(round(t*1000))
    return f'00:{ms//60000:02d}:{ms//1000%60:02d},{ms%1000:03d}'


for i, (title, length, hint, cues) in enumerate(talk, 1):
    voice = 'am_michael' if i <= 5 else 'af_heart'
    assert cues[0][0] == 0 and (i != 6 or offset == 215)
    for j, (start, words) in enumerate(cues):
        end = cues[j+1][0] if j+1 < len(cues) else length
        spoken = words.replace('Mixamo','Mix ah mow').replace('Xbot','Ex bot')
        path = folder/(hashlib.sha256((voice+spoken).encode()).hexdigest()[:16]+'.wav')
        if not path.exists():
            audio, rate = tts.create(spoken, voice=voice, speed=1.0)
            assert rate == sr
            sf.write(path, audio, rate)
        raw = sf.info(path).duration
        target = (end-start)-min(1.35,(end-start)*.09)
        speed = max(.83, raw/target)
        for _ in range(4):
            data = subprocess.check_output([args.ffmpeg,'-loglevel','error','-i',path,'-af',
                    f'atempo={speed:.6f}','-f','f32le','-ac','1','-ar',str(sr),'-'])
            clip = np.frombuffer(data, dtype='<f4')
            if len(clip) < (end-start-.25)*sr:
                break
            speed *= 1.04
        assert len(clip) < (end-start-.25)*sr and max(abs(clip))>.01
        first = int((offset+start+.12)*sr)
        out[first:first+len(clip)] = clip
        print(i,j,voice,round(speed,2),round(len(clip)/sr,2),end-start,flush=True)
        srt.append(f'{len(srt)+1}\n{stamp(first/sr)} --> {stamp((first+len(clip))/sr)}\n{words}\n')
    offset += length
assert offset == 550
(args.work/'talk.srt').write_text('\n'.join(srt), encoding='utf8')
(root/'results/defense/rehearsal.srt').write_bytes((args.work/'talk.srt').read_bytes())
sf.write(args.work/'talk.wav',out,sr)
subprocess.run([args.ffmpeg,'-loglevel','error','-y','-i',args.work/'talk.wav','-af',
                'loudnorm=I=-17:TP=-1.5:LRA=8','-ar','44100','-ac','1','-b:a','80k',
                root/'results/defense/rehearsal.mp3'],check=True)
