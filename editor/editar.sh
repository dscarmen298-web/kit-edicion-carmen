#!/bin/sh
# editar.sh VAR : efectos (plan) -> subtítulos -> montaje (con zoom) -> efectos y sonidos encima
v=$1
K=$(cd "$(dirname "$0")" && pwd)   # carpeta del kit
export NOMBRE=${NOMBRE:-IMG_5638}
python -I "$K/efectos.py" plan $v mapa_$v.json || exit 1
python -I "$K/subs.py" $v | tail -1
python -I "$K/efectos.py" plan $v mapa_$v.json > /dev/null
python -I - $v <<'PY'
import json,sys
v=sys.argv[1]; Z=json.load(open(f'zonas_{v}.json'))['zoom']; T=json.load(open('tiempos.json'))
a,b=T['calido']; c,d=T['oscuro']   # color calido y oscuro donde ella lo pide (se recalcula con cada corte)
g=(f"[0:v]colorbalance=rs=.20:gs=.06:bs=-.20:rm=.14:gm=.03:bm=-.14:rh=.08:bh=-.08:enable='between(t,{a},{b})',eq=saturation=1.15:brightness=.02:enable='between(t,{a},{b})',"
   f"eq=brightness=-0.08:contrast=1.06:saturation=0.92:enable='between(t,{c},{d})',split[g1][g2];[g1]ass=detras_{v}.ass:fontsdir=fonts[t];"
   f"[1:v]format=gray,scale=1080:1920[m];[g2][m]alphamerge[p];[t][p]overlay=format=auto,ass=subs_{v}.ass:fontsdir=fonts,format=yuv420p[v]")
if Z:
    zs='+'.join(f'between(t,{a},{b})*{s-1:.3f}' for a,b,s,cx,cy in Z)
    xs='+'.join(f'between(t,{a},{b})*{(s-1)*cx:.1f}' for a,b,s,cx,cy in Z)
    ys='+'.join(f'between(t,{a},{b})*{(s-1)*cy:.1f}' for a,b,s,cx,cy in Z)
    zf=f"scale=w='2*trunc(540*(1+{zs}))':h='2*trunc(960*(1+{zs}))':eval=frame,crop=1080:1920:x='{xs}':y='{ys}'"
    g=g.replace('[0:v]',f'[0:v]{zf},',1).replace('[1:v]format=gray,scale=1080:1920',f'[1:v]format=gray,scale=1080:1920,{zf}',1)
open(f'final_{v}_z.txt','w').write(g)
PY
ffmpeg -v error -y -i limpio.mp4 -i mask_multiclass.mp4 -/filter_complex final_${v}_z.txt -map "[v]" -map 0:a -shortest -c:v libx264 -crf 18 -preset medium -c:a copy ${NOMBRE:-IMG_5638}_$v.mp4 || exit 1
python -I "$K/efectos.py" render $v mapa_$v.json
