"""render script"""
import os,numpy as np
from PIL import Image,ImageDraw,ImageFilter
from scipy.spatial import cKDTree
W,H=1024,2048;r=np.random.default_rng(5);A=np.stack([r.uniform(0,W,5200),r.uniform(0,H,5200)],1);st=9.;kill=15.
P=[(0.,float(y)) for y in range(H,-1,-9)];par=[-1]+list(range(len(P)-1));mid=len(P)
for it in range(420):
    if not len(A):break
    T=cKDTree(P);d,n=T.query(A);k=d>kill;A,d,n=A[k],d[k],n[k];m=d<(260 if it<60 else 170);acc={}
    for a,j in zip(A[m],n[m]):v=a-np.array(P[j]);acc.setdefault(j,[]).append(v/np.linalg.norm(v))
    add=0
    for j,vs in acc.items():
        v=np.sum(vs,0)+np.array([.25,-.45])*len(vs)*.5;l=np.linalg.norm(v)
        if l<1e-3:continue
        q=np.array(P[j])+v/l*st
        if T.query(q)[0]<st*.55:continue
        P.append((float(q[0]),float(q[1])));par.append(int(j));add+=1
    if not add:break
w=np.zeros(len(P))
ch=np.zeros(len(P),int)
for j in range(len(P)-1,mid-1,-1):
    w[j]+=1 if ch[j]==0 else 0
    if par[j]>=mid:w[par[j]]+=w[j];ch[par[j]]+=1
im=Image.new('L',(W*2,H*2),0);d=ImageDraw.Draw(im)
for j in sorted(range(mid,len(P)),key=lambda j:w[j]):
    k=w[j]**.5;q=min(26,1.6+2.0*k);d.line((P[par[j]][0]*2,P[par[j]][1]*2,P[j][0]*2,P[j][1]*2),fill=int(min(255,70+38*k)),width=int(round(q)));d.ellipse([c*2+s*q/2 for s in(-1,1) for c in P[j]],fill=int(min(255,70+38*k)))
v=np.asarray(im.filter(ImageFilter.GaussianBlur(3)).resize((W,H),Image.LANCZOS),float);v=np.maximum(v,np.asarray(im.filter(ImageFilter.GaussianBlur(18)).resize((W,H)),float)*.6)
Image.fromarray(np.clip(v,0,255).astype('uint8')).save(os.path.join(os.path.dirname(os.path.abspath(__file__)),'leafvein.png'));print(it,len(P),len(A))
