# muestra_uniones.py NOMBRE [V] — archivo de unos 20 s con solo las uniones de los cortes, una detrás de otra
# (0,4 s antes y después de cada unión, con un respiro negro entre una y otra), para escucharlas y aprobar el ajuste.
import json, subprocess, sys
N = sys.argv[1]; V = sys.argv[2] if len(sys.argv) > 2 else 'V'
C = json.load(open('cortes.json', encoding='utf-8')); T = 0; jun = []
for s, e in C['segs'][:-1]: T += e - s; jun.append(T)
paso = max(1, round(len(jun) / 24)); jun = jun[::paso][:24]   # unas 24 uniones repartidas ≈ 20 s
f = []
for k, t in enumerate(jun):
    a, b = max(0, t - .4), t + .4
    f.append(f'[0:v]trim={a:.3f}:{b:.3f},setpts=PTS-STARTPTS,tpad=stop_duration=0.25:color=black[v{k}];'
             f'[0:a]atrim={a:.3f}:{b:.3f},asetpts=PTS-STARTPTS,apad=pad_dur=0.25[a{k}]')
f.append(''.join(f'[v{k}][a{k}]' for k in range(len(jun))) + f'concat=n={len(jun)}:v=1:a=1[v][a]')
open('_muestra.txt', 'w').write(';\n'.join(f))
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', f'{N}_{V}_efx.mp4', '-/filter_complex', '_muestra.txt', '-map', '[v]', '-map', '[a]',
                '-c:v', 'libx264', '-crf', '22', '-preset', 'fast', '-c:a', 'aac', '-b:a', '160k', f'muestra_uniones_{N}.mp4'], check=True)
print(f'muestra: {len(jun)} uniones · muestra_uniones_{N}.mp4')
