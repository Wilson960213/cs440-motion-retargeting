"""Encode short, synchronized loops from actual Blender frames, plus the 7 s opening."""
from pathlib import Path
import argparse
import subprocess
import csv

ROOT = Path(__file__).resolve().parents[2]
STUDY = ROOT / 'results/defense'
parser = argparse.ArgumentParser()
parser.add_argument('work', type=Path)
parser.add_argument('--ffmpeg', default='ffmpeg')
opt = parser.parse_args()
art = opt.work / 'art'
render = opt.work / 'render'
art.mkdir(exist_ok=True, parents=True)


def run(*args):
    subprocess.run([opt.ffmpeg, '-nostdin', '-loglevel', 'error', '-y', *args], check=True)


def movie(page, keys, first, count, width, fps, ext='jpg'):
    inputs, graph = [], []
    for i, key in enumerate(keys):
        inputs += ['-framerate', str(fps), '-start_number', str(first), '-i', render / (key+'_%03d.'+ext)]
        graph.append(f'[{i}:v]trim=end_frame={count},scale={width}:-2:flags=lanczos,setsar=1,format=rgb24[p{i}]')
    join = ''.join(f'[p{i}]' for i in range(len(keys)))
    if len(keys) > 1:
        join += f'hstack=inputs={len(keys)}:shortest=1,'
    graph += [join+'split[a][b]', '[a]palettegen=stats_mode=full:reserve_transparent=0[pal]',
              '[b][pal]paletteuse=dither=bayer:bayer_scale=3']
    run(*inputs, '-filter_complex', ';'.join(graph), '-loop', '1', art/f'{page}.gif')


for avatar in 'ABC':
    with (render/f'shoe_{avatar}.csv').open(encoding='utf8') as file:
        rows = list(csv.DictReader(file))
    assert [int(r['frame']) for r in rows] == list(range(30, 151))
    assert all(int(r['triangle_pairs']) == 0 for r in rows if 74 <= int(r['frame']) <= 103
               or avatar == 'B' and 37 <= int(r['frame']) <= 55)
movie(1, ['cover'], 37, 19, 704, 9, 'png')
movie(2, 'ABC', 74, 30, 324, 10, 'png')
movie(3, ['raw', 'down'], 1, 17, 420, 8)
movie(4, ['fixed'], 4, 8, 680, 4)
movie(6, ['fixed', 'rolling'], 4, 8, 650, 4)
movie(9, ['plant', 'lift'], 1, 17, 400, 8)
movie(10, ['input','free'], 1, 25, 308, 10)
movie(11, ['gap', 'floor'], 88, 14, 584, 6, 'png')
# Use only the source skeleton in the archived video. Source frame 30 is index zero.
# Output frames 0..89 show source + A, 90..209 show three original rigs at equal time.
archive = ROOT / 'results/portfolio/archive/portfolio_demo.mp4'
inputs = ['-i', archive]
for key in 'ABC':
    inputs.extend(['-framerate','30','-start_number','74','-i',render / (key+'_%03d.png')])
graph = ['[0:v]trim=start_frame=44:end_frame=74,crop=920:896:20:168,scale=920:896,setsar=1,format=yuv420p,pad=960:1080:20:152:color=0x091621[src]',
         '[1:v]trim=end_frame=30,scale=792:1080,format=yuv420p,setsar=1,split[a][a2]',
         '[a]pad=960:1080:84:0:color=0x091621[avatar]',
         '[src][avatar]hstack,settb=1/30,setpts=3*N,fps=30,tpad=stop_mode=clone:stop_duration=1,trim=end_frame=90[duo]',
         '[a2]crop=640:1080[a3]']
for i in (2,3):
    graph.append(f'[{i}:v]trim=end_frame=30,scale=792:1080,format=yuv420p,setsar=1,crop=640:1080[c{i}]')
graph += ['[a3][c2][c3]hstack=inputs=3,settb=1/30,setpts=4*N,fps=30,tpad=stop_mode=clone:stop_duration=1,trim=end_frame=120[group]',
          '[duo][group]concat=n=2:v=1:a=0,setsar=1']
run(*inputs, '-filter_complex', ';'.join(graph), '-an', '-c:v', 'libx264', '-crf', '16',
    '-r', '30', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', STUDY/'transfer.mp4')
