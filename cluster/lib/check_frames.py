#!/usr/bin/env python3
"""Missing / broken / suspicious frames, and how long the rest will take.
  python3 cluster/lib/check_frames.py [--res 1080] [--only 05] [--delete-bad]
Exit code 0 = every frame is there."""
import argparse,os,sys,statistics as st,glob,csv
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));import tk
A=argparse.ArgumentParser();A.add_argument('--res',default=os.environ.get('RES','540'));A.add_argument('--only');A.add_argument('--half',action='store_true');A.add_argument('--delete-bad',action='store_true');a=A.parse_args()
def rng(L):
    r=[];
    for f in L:
        if r and f==r[-1][1]+1:r[-1][1]=f
        else:r.append([f,f])
    return ' '.join(f'{x}-{y}' if x!=y else str(x) for x,y in r)
J=tk.pick(tk.takes(),a.only);tot=done=0;left=0.;unk=0;every=[]
for j in J:
    t,n=j['take'],j['frames'];d=os.path.join(tk.OUT,a.res,t);n0=n;tot+=(n+1)//2 if a.half else n;miss=[];bad=[];sz={}
    for f in range(1,n+1,2 if a.half else 1):
        p=tk.find(a.res,t,f)
        if p:sz[f]=os.path.getsize(p)
        else:
            miss.append(f)
            for e in('png','jpg'):
                q=tk.frame(a.res,t,f,e)
                if os.path.exists(q):bad.append(f);a.delete_bad and os.remove(q)
    done+=len(sz);susp=[]
    F=sorted(sz)
    for k,f in enumerate(F):      # a frame far smaller than both neighbours is usually black or a lost texture
        if 0<k<len(F)-1:
            m=min(sz[F[k-1]],sz[F[k+1]])
            if sz[f]<m*.6:susp.append(f)
    fz=[f for f in F[1:] if sz.get(f-1)==sz[f] and open(tk.find(a.res,t,f),'rb').read()==open(tk.find(a.res,t,f-1),'rb').read()]
    v=[r['sec'] for r in tk.stats(t) if r['res']==a.res and not r['first']]
    if v:every+=v;left+=st.mean(v)*len(miss)
    else:unk+=len(miss)
    if miss or susp or fz:
        print(f'{t}: {len(sz)}/{len(sz)+len(miss)}'+(f'  missing {rng(miss)}' if miss else '')+(f'  BROKEN {rng(bad)}' if bad else '')+(f'  look at {rng(susp)} (much smaller than neighbours)' if susp else '')+(f'  identical to the one before: {rng(fz)}' if fz else ''))
    x=[f for f in os.listdir(d) if not f.startswith('.') and f.endswith(('png','jpg')) and int(f.rsplit('_',1)[1][:4])>n] if os.path.isdir(d) else []
    if x:print(f'{t}: {len(x)} old frames past the end (take got shorter), ignored')
if every:left+=st.mean(every)*unk
print(f'{done}/{tot} frames at {a.res}p'+(f'; average {st.mean(every):.1f}s per frame, about {left/3600:.1f} machine-hours of one process left' if every else ''))
if done<tot:print('render the rest: run the same command again, it only does what is missing / 再跑一遍同样的命令，只补缺的')
sys.exit(0 if done==tot else 1)
