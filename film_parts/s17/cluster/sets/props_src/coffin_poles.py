
def tube(name,path,rad,mat,seg=8,strands=0,pitch=.07,step=None,cloth=None):
    P=np.array(path,float); d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]; n=max(2,int(d[-1]/(step or (.006 if strands else .03))/(Q_*1.6 if LOD else 1))); s=np.linspace(0,d[-1],n); P=np.stack([np.interp(s,d,P[:,i]) for i in range(3)],1)
    if strands:
        for _ in range(int(6/Q_)): P[1:-1]=.5*P[1:-1]+.25*(P[2:]+P[:-2])
    t=np.gradient(P,axis=0); t/=np.linalg.norm(t,axis=1)[:,None]; a=np.array([0,1.,0]) if abs(t[:,1]).max()<.9 else np.array([1.,0,0]); u=np.cross(t,a); u/=np.linalg.norm(u,axis=1)[:,None]; w=np.cross(t,u); V=[];F=[];UV=[]
    for q in range(max(strands,1)):
        ph=2*math.pi*(s/pitch+q/max(strands,1)); C=P+(u*np.cos(ph)[:,None]+w*np.sin(ph)[:,None])*(rad*.52 if strands else 0); r=np.full((n,seg),rad*.56 if strands else rad); an=2*np.pi*np.arange(seg)/seg
        if cloth is not None: pp=(s[:,None]/.075+np.arange(seg)[None]/seg+cloth)%1; r=r+.0040*pp+.0010*np.sin(an*3+s[:,None]*31+cloth*9)+.0009*np.sin(an*7-s[:,None]*83)
        elif not strands: r=r+N1(np.stack([np.cos(an)[None]*np.ones((n,1)),s[:,None]*3*np.ones((1,seg)),np.sin(an)[None]*np.ones((n,1))],-1),(1.3,1,1.3))*.0014
        b0=len(V); V+=list((C[:,None]+(u[:,None]*np.cos(an)[None,:,None]+w[:,None]*np.sin(an)[None,:,None])*r[...,None]).reshape(-1,3)); UV+=[(s[i]/2.2+.1,.3+j/seg*2*math.pi*rad/.64) for i in range(n) for j in range(seg)]
        F+=[(b0+i*seg+j,b0+i*seg+(j+1)%seg,b0+(i+1)*seg+(j+1)%seg,b0+(i+1)*seg+j) for i in range(n-1) for j in range(seg)]+[tuple(b0+j for j in range(seg))[::-1],tuple(b0+(n-1)*seg+j for j in range(seg))]
    b=bmesh.new(); uv=np.array(UV); o=mesh(name,np.array(V),F,[0]*len(F),uv,uv,[mat],CP,50); b.from_mesh(o.data); bmesh.ops.recalc_face_normals(b,faces=b.faces[:]); b.to_mesh(o.data); b.free(); return o
g=G_('粗麻绳'); f=g.noise(g.obj(),160,5.,.8); f2=g.noise(g.obj(),900,2.); g.P(Base_Color=g.mix(g.mr(f,.3,.7),(.16,.098,.042),(.40,.285,.155)),Roughness=.92,Normal=g.bump(g.add(g.mul(f,.0015),g.mul(f2,.0004))),Specular_IOR_Level=.2); ROPE=g.m
g=G_('红布'); o_=g.obj(); wv=g.f('SINE',g.mul(g.sep(o_,'SeparateXYZ')[1],5200.)); fo=g.noise(g.map(o_,(1,2.2,1)),26,4.,.6,.8); g.P(Base_Color=g.mix(g.mr(g.noise(o_,11,5.,.65),.3,.7),(.13,.006,.007),(.33,.012,.014)),Roughness=.85,Sheen_Weight=.15,Sheen_Roughness=.4,Specular_IOR_Level=.2,Normal=g.bump(g.add(g.mul(fo,.006),g.mul(wv,.00006)))); RED=g.m
POLE=cedar('抬杠木','side',False,old=True); px,pz=.56,.93; seg=10 if LOD else 28; ci=0
for s_ in(-1,1):
    tube('寿板_抬杠_'+('右' if s_>0 else '左'),[(s_*px,-2.1,pz),(s_*px,0,pz-.012),(s_*px,2.1,pz)],.036,POLE,seg,step=.03)
    for y0,y1 in((-2.0,-1.15),(-.45,.45),(1.15,2.0)):
        ci+=1; tube(f'寿板_红布{ci}',[(s_*px,y,pz-.012*(1-abs(y)/2.1)) for y in np.linspace(y0,y1,30)],.0385,RED,seg,step=.008 if LOD else .003,cloth=ci*.37)
ci=0
for k,y in enumerate((-.72,.70)):
    r=.0125; zp=pz-.012*(1-abs(y)/2.1); q=[]
    for x,z,dx,dz in((.30,.0,0,-r-.003),(.368,.0,.004,-r-.003),(.386,.06,r+.006,0),(.386,.11,r+.006,0),(.4625,.43,r+.004,0)):
        X,Z=taper(np.array(x),np.array(z),y); q.append((float(X)+dx,float(Z)+dz))
    q+=[(px+.036+r-.004,zp-.02)]+[(px+(.036+r)*math.cos(a),zp+(.036+r)*math.sin(a)) for a in np.linspace(0,math.pi*1.25,14)]
    P=[(-x,y,z) for x,z in q[::-1]]+[(x,y,z) for x,z in q]; tube(f'寿板_麻绳{k+1}',P,r,ROPE,5 if LOD else 7,3)
    for s_ in(-1,1):
        for m_ in(1,2): ci+=1; tube(f'寿板_绳圈{ci}',[(s_*px+(.036+r)*math.cos(a),y+.027*m_+.025*a/6.3,zp+(.036+r)*math.sin(a)) for a in np.linspace(0,6.35,40)],r,ROPE,5 if LOD else 7,3)
