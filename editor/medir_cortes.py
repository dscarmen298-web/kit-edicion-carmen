# medir_cortes.py VIDEO_CORTADO cortes.json — silencio real en cada corte, con la misma medida usada en las 9 referencias (objetivo: nunca más de 60 ms)
import sys,subprocess,numpy as np,json
v,cj=sys.argv[1],sys.argv[2]; sr=16000
a=np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',v,'-ac','1','-ar',str(sr),'-f','s16le','-'],capture_output=True).stdout,np.int16)/32768
c=json.load(open(cj,encoding='utf-8')); t=0; cuts=[]
for s,e in c['segs'][:-1]: t+=e-s; cuts.append(t)
hop=sr//200; e=np.array([np.sqrt(np.mean(a[i:i+hop]**2)+1e-12) for i in range(0,len(a)-hop,hop)]); db=20*np.log10(e)
L=np.percentile(db,97); on=db>L-32; gaps=[]
for c0 in cuts:
    k=int(c0*200); l=k
    while l>0 and not on[l-1] and k-l<100: l-=1
    r=k
    while r<len(on) and not on[r] and r-k<100: r+=1
    gaps.append((r-l)*5)
g=np.array(gaps); print(f"{len(cuts)} cortes · silencio en corte mediana {np.median(g):.0f}ms p75 {np.percentile(g,75):.0f} p90 {np.percentile(g,90):.0f} max {g.max()} · >60ms: {np.sum(g>60)}")
