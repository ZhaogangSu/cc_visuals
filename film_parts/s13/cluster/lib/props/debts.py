"""render script"""
import bpy,os,math,random,numpy as np
from mathutils import Vector,Matrix,Quaternion
TX=os.path.join(os.path.dirname(os.path.abspath(__file__)),'tex'); D=bpy.data; pi=math.pi
SIZE=((.148,.210),(.148,.196),(.210,.099),(.210,.099),(.080,.186),(.130,.184),(.178,.138),(.148,.210),(.148,.210))
FOLD=(([.34,.67],[.5]),([.5],[.33,.67]),([],[.33,.66]),([.5],[.5]),([.28,.60],[]),([.5],[.5]),([.5],[.5]),([.33,.66],[]),([.5],[.5]))
FPS=30.; _FLD={}; G_=.004
def _img(p,data=False): i=D.images.load(os.path.join(TX,p),check_existing=True); i.colorspace_settings.name='Non-Color' if data else 'sRGB'; return i
def _mat(k):
    m=D.materials.get(f'债纸_{k}')
    if m: return m
    m=D.materials.new(f'债纸_{k}'); m.use_nodes=True; t=m.node_tree; N=t.nodes.new; L=t.links.new; b=t.nodes['Principled BSDF']; out=t.nodes['Material Output']
    c=N('ShaderNodeTexImage'); c.image=_img(f'debt_{k}.jpg'); h=N('ShaderNodeTexImage'); h.image=_img(f'debt_{k}_h.jpg',True); g=N('ShaderNodeNewGeometry')

    back=N('ShaderNodeMix'); back.data_type='RGBA'; back.inputs[0].default_value=.86; L(c.outputs[0],back.inputs[6]); back.inputs[7].default_value=(.60,.57,.50,1) if k!=3 else (.68,.42,.42,1)
    mx=N('ShaderNodeMix'); mx.data_type='RGBA'; L(g.outputs['Backfacing'],mx.inputs[0]); L(c.outputs[0],mx.inputs[6]); L(back.outputs[2],mx.inputs[7]); L(mx.outputs[2],b.inputs['Base Color'])
    nz=N('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value=38; nz.inputs['Detail'].default_value=5; tc=N('ShaderNodeTexCoord'); L(tc.outputs['Object'],nz.inputs['Vector']); r=N('ShaderNodeMapRange'); r.inputs[1].default_value,r.inputs[2].default_value=.3,.7; r.inputs[3].default_value,r.inputs[4].default_value=(.38,.62) if k in(4,2,3) else (.68,.92); L(nz.outputs[0],r.inputs[0]); L(r.outputs[0],b.inputs['Roughness'])
    bp=N('ShaderNodeBump'); bp.inputs['Strength'].default_value=.75; bp.inputs['Distance'].default_value=.0011; L(h.outputs[0],bp.inputs['Height']); L(bp.outputs[0],b.inputs['Normal'])
    tr=N('ShaderNodeBsdfTranslucent'); L(mx.outputs[2],tr.inputs[0]); L(bp.outputs[0],tr.inputs[1]); ms=N('ShaderNodeMixShader'); ms.inputs[0].default_value=.24; L(b.outputs[0],ms.inputs[1]); L(tr.outputs[0],ms.inputs[2]); L(ms.outputs[0],out.inputs[0]); return m
def _sheet(k,curl,seed):
    w,h=SIZE[k]; R=random.Random(seed*31+k); nx,ny=max(14,int(w/.0052)),max(14,int(h/.0052)); u,v=np.meshgrid(np.linspace(0,1,nx+1),np.linspace(0,1,ny+1)); x,y=(u-.5)*w,(v-.5)*h; hf,vf=FOLD[k]; z=np.zeros_like(x)
    sg=1 if R.random()<.7 else -1
    for i,p in enumerate(hf): z+=sg*(-1)**i*R.uniform(.030,.085)*np.sqrt(((1-v)-p)**2*h*h+1.6e-6)
    for i,p in enumerate(vf): z-=sg*(-1)**i*R.uniform(.030,.085)*np.sqrt((u-p)**2*w*w+1.6e-6)
    a,b,c=[R.uniform(0,6.28) for _ in range(3)]; z+=curl*(.16*np.sin(u*4.2+a)*np.cos(v*3.6+b)+.07*np.sin(u*9+v*7+c))
    for cu,cv in((0,0),(0,1),(1,0),(1,1)): d=np.hypot((u-cu)*w,(v-cv)*h); z+=curl*R.random()**2*1.9*np.clip(1-d/.062,0,1)**2
    z-=z.min(); z+=.0004; V=np.stack([x,y,z],-1).reshape(-1,3); n=nx+1; F=[(j*n+i,j*n+i+1,(j+1)*n+i+1,(j+1)*n+i) for j in range(ny) for i in range(nx)]
    me=D.meshes.new(f'债纸_{k}'); me.from_pydata(V.tolist(),[],F); me.polygons.foreach_set('use_smooth',[True]*len(F)); uv=me.uv_layers.new(); vi=np.empty(len(me.loops),np.int32); me.loops.foreach_get('vertex_index',vi); uv.data.foreach_set('uv',np.stack([u.ravel()[vi],v.ravel()[vi]],-1).astype(np.float32).ravel()); me.materials.append(_mat(k)); me.update()
    o=D.objects.new('债纸',me); bpy.context.scene.collection.objects.link(o); o.shape_key_add(name='Basis')
    P=x if w<=h else y; l=min(w,h); X,Y,Z=[V[:,i].reshape(x.shape) for i in range(3)]
    def key(nm,A): s=o.shape_key_add(name=nm); s.slider_min,s.slider_max=-3,3; s.data.foreach_set('co',np.stack(A,-1).astype(np.float32).ravel())

    ra=l/1.15; th=P/ra; q=ra*np.sin(th); dz=ra*(1-np.cos(th)); key('卷',(q if w<=h else X,Y if w<=h else q,Z+dz))

    d=np.clip((x/w+y/h)*.7071-.30,0,None)*math.hypot(w,h)*.75; rr=.022; an=np.minimum(d/rr,2.4); ex=np.clip(d-2.4*rr,0,None); inn=rr*np.sin(an)+ex*math.cos(2.4)-d; up=rr*(1-np.cos(an))+ex*math.sin(2.4); key('翻',(X+inn*.7071,Y+inn*.7071,Z+up))
    key('拱',(X,Y,Z+.022*np.cos((Y/h if h>=w else X/w)*pi)**2)); return o
def _link(e): bpy.context.scene.collection.objects.link(e)
def build(loc=(0,0,0),rz=0,k=0,curl=.006,seed=0):
    e=D.objects.new(f'债_{k}',None); e.empty_display_size=.03; _link(e); o=_sheet(k,curl,seed); o.parent=e; e.location=loc; e.rotation_euler=(0,0,rz); e['k']=k; return e
def _kb(e): return e.children[0].data.shape_keys
def _curves(i):
    a=i.animation_data.action if i.animation_data else None
    return [] if not a else [c for l in a.layers for s in l.strips for b in s.channelbags for c in b.fcurves]
def _lin(e):
    for i in(e,_kb(e)):
        for c in _curves(i):
            for p in c.keyframe_points: p.interpolation='CONSTANT' if 'hide' in c.data_path else 'LINEAR'
def _show(e,f):
    o=e.children[0]
    for q,v in((1,True),(max(2,f),False)): o.hide_render=o.hide_viewport=v; o.keyframe_insert('hide_render',frame=q); o.keyframe_insert('hide_viewport',frame=q)
def _put(e,f,p,q,st):
    if st.get('q') is not None and q.dot(st['q'])<0: q=-q
    st['q']=q; e.location=p; e.rotation_quaternion=q; e.keyframe_insert('location',frame=f); e.keyframe_insert('rotation_quaternion',frame=f)
def _sk(e,f,**v):
    for n,a in v.items(): b=_kb(e).key_blocks[n]; b.value=a; b.keyframe_insert('value',frame=f)

def _cells(e_loc,yaw,k):
    w,h=SIZE[k]; a=np.arange(-w/2,w/2+G_,G_); b=np.arange(-h/2,h/2+G_,G_); X,Y=np.meshgrid(a,b); c,s=math.cos(yaw),math.sin(yaw); return set(zip(np.round((e_loc[0]+X*c-Y*s)/G_).astype(int).ravel().tolist(),np.round((e_loc[1]+X*s+Y*c)/G_).astype(int).ravel().tolist()))
def _rest(e,x,y,yaw,k,f):
    """render script"""
    C=_cells((x,y),yaw,k); b=max([_FLD.get(c,0) for c in C] or [0]);
    for c in C: _FLD[c]=b+.0014
    return b
def _hop(e,p,q,hits,after,seed,st):
    """render script"""
    R=random.Random(seed); p=Vector(p); hs=[h for h in (hits or ()) if h[0]>after]; dist=max(.35,p.y-.1)
    for i,(f,a) in enumerate(hs):
        g=a/(1+(dist/.8)**2); nx_=hs[i+1][0] if i+1<len(hs) else 10**9; _put(e,f,p,q,st); _sk(e,f,拱=0)
        if f+2<nx_: _put(e,f+2,p+Vector((R.gauss(0,.0008),.0014*g,.0035*g)),Quaternion((1,0,0),.018*g)@q,st); _sk(e,f+2,拱=.22*g)
        p=p+Vector((R.gauss(0,.0006),.0022*g,0))
        if f+6<nx_: _put(e,f+6,p,q,st); _sk(e,f+6,拱=0)

def _fall(l,H,n=240,seed=0,vert=True,gsm=.078):
    r=np.random.default_rng(seed); rho=1.2; m=gsm*l; m11=rho*pi*(.02*l)**2; m22=rho*pi*l*l/4; I=m*l*l/12+pi*rho*l**4/128; dt=1/900.; CT,CR,A,B,mu=1.,pi,1.4,1.,.2
    th=(pi/2+r.choice((-1,1),n)*r.uniform(.25,.95,n)) if vert else r.uniform(-.45,.45,n); y=np.stack([np.zeros(n),np.zeros(n),th,r.uniform(-.12,.12,n),-r.uniform(.02,.12,n),r.uniform(-3,3,n)])
    def f(s):
        _,_,t,u,v,w=s; V=np.sqrt(u*u+v*v)+1e-6; Ga=-CT*l*u*v/V+CR*l*l*w/2; F=.5*rho*l*(A-B*(u*u-v*v)/V**2)*V; du=((m+m22)*w*v-rho*Ga*v-m*9.81*np.sin(t)-F*u)/(m+m11); dv=(-(m+m11)*w*u+rho*Ga*u-m*9.81*np.cos(t)-F*v)/(m+m22); tq=pi*rho*l**4/16*(V/l*mu+mu*np.abs(w))*w
        return np.stack([u*np.cos(t)-v*np.sin(t),u*np.sin(t)+v*np.cos(t),w,du,dv,((m11-m22)*u*v-tq)/I])
    out=[y.copy()]; hit=np.full(n,-1)
    for i in range(1,int(3.4/dt)):
        a=f(y); b=f(y+a*dt/2); c=f(y+b*dt/2); d=f(y+c*dt); y=y+dt/6*(a+2*b+2*c+d); y=np.nan_to_num(y,nan=0,posinf=0,neginf=0); out.append(y.copy()); g=(y[1]-l/2*np.abs(np.sin(y[2]))<-H+.003)&(hit<0); hit[g]=i
        if (hit>=0).all(): break
    return np.array(out),hit,dt
def _smooth(t): t=min(1,max(0,t)); return t*t*(3-2*t)
def flutter(k,p0,to,yaw,f0,f1,land=None,via='缝',floor=.49,hits=(),n=4,seed=None,curl=.006):
    seed=seed if seed is not None else int(f0*7+k); R=random.Random(seed); w,h=SIZE[k]; port=w<=h; l,span=min(w,h),max(w,h); e=build((0,0,0),0,k,curl,seed); e.rotation_mode='QUATERNION'; _show(e,f0); st={}; p0=Vector(p0); vert=via=='缝'

    base=0 if port else pi/2; ys=min((base+pi*j for j in range(-3,4)),key=lambda a:abs(a-yaw)); dY=yaw-ys; rel=p0+Vector((0,span/2+.006,-.012)); H=rel.z-floor
    Y_,hit,dt=_fall(l,H,seed=seed,vert=vert); ch0=Vector((math.cos(ys),math.sin(ys),0)) if port else Vector((-math.sin(ys),math.cos(ys),0))
    tauy=.55; best=None
    for i in range(Y_.shape[1]):
        a=hit[i]
        if a<0: continue
        T=a*dt; X=Y_[:a+1,0,i]; t=np.arange(a+1)*dt; s=np.clip(t/T,0,1); yw=dY*s*s*(3-2*s); ca,sa=np.cos(yw),np.sin(yw); dx=np.diff(X,prepend=0); hx=np.cumsum(dx*(ca*ch0.x-sa*ch0.y)); hy=np.cumsum(dx*(sa*ch0.x+ca*ch0.y)); py=tauy*(1-np.exp(-t/tauy)); push=min(1.1,max(.12,(to[1]-rel.y-hy[a]-.05)/py[a])); hy=hy+push*py; j=max(0,a-12); vh=Vector(((hx[a]-hx[j])/(12*dt),(hy[a]-hy[j])/(12*dt),0)); sp=vh.length; vh=vh*(min(.95,max(.35,sp))/max(sp,1e-3)); tau=.17; end=Vector((rel.x+hx[a],rel.y+hy[a],0))+vh*tau; er=Vector((to[0],to[1],0))-end
        sc=er.length/.10+4*max(0,float((np.abs(np.sin(Y_[:a+1,2,i]))>.93).mean())-.18); tm=1.
        if land: tm=min(1.15,max(.78,(land-f1)/FPS/T)); sc+=abs(f1+T*tm*FPS-land)/5
        turns=abs(Y_[a,2,i]-Y_[0,2,i]); sc+=.35*max(0,turns-1.5*pi)-.10*min(5,np.abs(np.diff(np.sign(np.diff(X[::20])))).sum()/2)
        if best is None or sc<best[0]: best=(sc,i,a,T,hx,hy,vh,tau,er,tm,yw)
    sc,i,a,T,hx,hy,vh,tau,er,tm,yw=best; TH=Y_[:a+1,2,i]; Z=Y_[:a+1,1,i]; U=Y_[:a+1,4,i]; nn=round(TH[a]/pi); flip=nn%2
    def ori(yy,th):
        ax=Vector((0,1,0)) if port else Vector((1,0,0)); sg=-1 if port else 1; return Quaternion((0,0,1),yy)@Quaternion(ax,sg*(th-flip*pi))

    ks=[]; a0=rel-Vector((0,span+.006,-.012)); done=0
    for j in range(n):
        fa=f0+(f1-f0)*j/n; fb=f0+(f1-f0)*(j+1)/n; tgt=(j+1)/n
        for f in range(int(round(fa)),int(round(fb))):
            u=(f-fa)/max(1,fb-fa); q=1-(1-min(1,u*2.2))**2 if u>0 else 0; val=done+(tgt-done)*q-.012*max(0,u-.6)*(j<n-1); ks.append((f,val))
        done=tgt-.005*(j<n-1)
    for f,s in ks:
        p=a0.lerp(rel,s); q=ori(ys,(TH[0] if not vert else pi/2+(TH[0]-pi/2)*_smooth((s-.5)/.5))+.05*math.sin(f*1.9)*(1-s)); _put(e,f,p,q,st); _sk(e,f,卷=.10+.05*math.sin(f*1.3),拱=.5*max(0,math.sin(f*2.1))*(1-s),翻=.12)
    fl=f1+T*tm*FPS; f=f1
    while f<fl:
        j=min(a,int((f-f1)/FPS/tm/dt)); s=_smooth(j/max(1,a)); p=Vector((rel.x+hx[j]+er.x*s,rel.y+hy[j]+er.y*s,rel.z+Z[j])); q=ori(ys+yw[j],TH[j]); wob=.10*math.sin(j*dt*9+seed)*min(1,j*dt*3)*(1-j/a); q=q@Quaternion((1,0,0) if port else (0,1,0),wob); _put(e,f,p,q,st)
        ld=max(-1,min(1,-U[j]/.75))*(-1 if flip else 1); _sk(e,f,卷=.10+.42*ld,翻=.12+.10*math.sin(j*dt*13+seed),拱=.25*math.sin(j*dt*17)); f+=1

    b=_rest(e,to[0],to[1],yaw,k,f); dth=TH[a]-nn*pi; vz=0; kk=13.; en=int(f+34); lf=f
    for f in range(lf,en+1):
        t=(f-fl)/FPS; q=dth*(1+kk*t)*math.exp(-kk*t); d=vh*tau*(1-math.exp(-t/tau)); z=floor+b+l/2*abs(math.sin(q))+.0045*math.exp(-t/.20)*abs(math.cos(t*16)); p=Vector((to[0],to[1],0))-vh*tau+d; p.z=z; _put(e,f,p,ori(yaw,nn*pi+q),st); _sk(e,f,卷=.10*math.exp(-t/.3)+.03,翻=.12*math.exp(-t/.25)+.02,拱=.35*math.exp(-t/.16)*math.cos(t*22))
    e['落地'],e['停住'],e['硬拉']=lf,en,round(er.length,3); _hop(e,(to[0],to[1],floor+b),ori(yaw,nn*pi),hits,en,seed,st); _lin(e); return e
def slip(k,x,y0,to,yaw,f0,floor=.49,n=3,gap=7,hits=(),seed=None,curl=.004):
    """render script"""
    seed=seed if seed is not None else int(f0*5+k); R=random.Random(seed); w,h=SIZE[k]; hs=max(abs(w*math.cos(yaw)),abs(h*math.sin(yaw)))/2 if abs(math.cos(yaw))<.7 else max(abs(h*math.cos(yaw)),abs(w*math.sin(yaw)))/2; e=build((0,0,0),0,k,curl,seed); e.rotation_mode='QUATERNION'; _show(e,f0); st={}; b=_rest(e,to[0],to[1],yaw,k,f0); y=y0-hs-.01; out=y0+hs*.75; yw=yaw+R.uniform(-.10,.10); yw0=yw; xx=x; f=f0
    qz=lambda a: Quaternion((0,0,1),a)
    for j in range(n):
        s=(out-y)/(n-j); a=R.uniform(-.05,.05);
        for i in range(gap):
            u=1-(1-min(1,i/(gap*.55)))**2; _put(e,f+i,Vector((xx,y+s*u,floor+.0015)),qz(yw+a*u),st); _sk(e,f+i,拱=.75*math.sin(pi*min(1,i/(gap*.6)))*(.4+.6*j/n),卷=.02)
        y+=s; yw+=a; f+=gap
    dx=Vector((to[0]-xx,to[1]-y,0)); T=int(max(12,min(34,30*2*dx.length/1.35)))
    for i in range(T+1): u=i/T; q=1-(1-u)**2; _put(e,f+i,Vector((xx,y,floor+.0015+(b-.001)*_smooth(u*2)))+dx*q+Vector((0,0,.005*math.sin(pi*u)*(1-u))),qz(yw+(yaw-yw)*q),st); _sk(e,f+i,拱=.18*math.sin(pi*u*3)*(1-u),卷=.02+.10*(1-u)*math.sin(pi*u))
    e['落地'],e['停住']=f,f+T; _hop(e,(to[0],to[1],floor+b),qz(yaw),hits,f+T,seed,st); _lin(e); return e
def litter(n,box,floor=.49,hits=(),seed=1,avoid=(),yaw=pi,spread=1.3,after=1):
    R=random.Random(seed); out=[]; ks=[]
    while len(ks)<n: a=list(range(9)); R.shuffle(a); ks+=a
    for i in range(n):
        for _ in range(60):
            x,y=R.uniform(box[0],box[2]),box[1]+(box[3]-box[1])*R.random()**1.5
            if all((x-a)**2+(y-b)**2>r*r for a,b,r in avoid): break
        k=ks[i]; yy=yaw+R.gauss(0,spread*.6); e=build((0,0,0),0,k,R.choice((.004,.006,.010)),seed*50+i); e.rotation_mode='QUATERNION'; b=_rest(e,x,y,yy,k,0); q=Quaternion((0,0,1),yy)
        if i%6==5: q=q@Quaternion((0,1,0),pi); b+=.009
        _sk(e,1,卷=R.uniform(0,.10),翻=R.choice((0,0,0,.25,.6)) if i%6!=5 else 0); e.location=(x,y,floor+b); e.rotation_quaternion=q; _hop(e,(x,y,floor+b),q,hits,after,seed+i,{}); _lin(e); out.append(e)
    return out
