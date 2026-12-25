"""render script"""
import sys,os,math
import numpy as np
HERE=os.path.dirname(os.path.abspath(__file__)); BLEND=os.path.join(HERE,'..','sets','props','champagne_s16.blend')
LV=.1965; H=.2258; R0=.0328
FZ0,FZ1=.070,H
LIPW,LIPO,LIPI=.032,.0110,.0080

def textures(out):
    from PIL import Image,ImageDraw,ImageFont,ImageFilter
    from scipy.ndimage import gaussian_filter as gf, zoom
    rg=np.random.default_rng(16)
    def ns(h,w,s):
        sy,sx=(s if isinstance(s,tuple) else (s,s)); k=max(1,int(min(sy,sx)/4)); a=rg.standard_normal((h//k+2,w//k+2)).astype('f4'); a=gf(a,(sy/k,sx/k),mode='wrap'); a=zoom(a,(h/a.shape[0],w/a.shape[1]),order=1)[:h,:w]
        a=np.pad(a,((0,h-a.shape[0]),(0,w-a.shape[1])),'edge'); a-=a.mean(); return a/(a.std()+1e-9)
    st=lambda x,a,b:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
    save=lambda a,n,**k:Image.fromarray((np.clip(a,0,1)*255).astype('u1')).save(out+'/'+n,**k)

    W,Hh=4096,3040; mm=2*math.pi*R0*1000/W; G=np.zeros((Hh,W),'f4'); clean=np.zeros((Hh,W),'f4')
    zpx=lambda z:(FZ1-z)/(FZ1-FZ0)*Hh
    def stamp(deg,z,a,b,rot,kind,drag=0,press=1.):
        n=int(max(a,b)*2.6/mm); y,x=np.mgrid[-n:n+1,-n:n+1]*mm; c,s=math.cos(rot),math.sin(rot); u=x*c+y*s; v=-x*s+y*c; rn=lambda q:gf(rg.standard_normal(u.shape),q)*q*3.5
        wx=rn(26); uu=u+wx*.5; vv=v+rn(26)*.5
        if kind=='whorl': d=np.hypot(uu*1.25,(vv+1.2)*.86)
        elif kind=='loop': d=np.where(vv<1,np.hypot(uu*1.1,vv-1),np.abs(uu+.10*np.maximum(vv-1,0)**1.35)*1.1)
        else: d=np.abs(vv*.8+uu*uu*.045)
        ridge=st(.5+.5*np.sin(2*math.pi*d/.47+wx*.6),.34,.72); q=(u/a)**2+(v/b)**2+rn(18)*.09; env=st(q,1.08,.62)
        m=env*(ridge*st(rn(9),-1.5,.2)*(1-.5*(rn(1.3)>1.6))*.95+.10)*press
        if drag: m=.45*m+.55*gf(m,(drag/mm*.3,2))
        cy=int(zpx(z)); cx=int(((deg/360)%1)*W); ys=np.arange(cy-n,cy+n+1); ok=(ys>=0)&(ys<Hh); ix=np.ix_(ys[ok],np.arange(cx-n,cx+n+1)%W); G[ix]=np.maximum(G[ix],m[ok]); clean[ix]=np.maximum(clean[ix],st(q,1.7,.8)[ok])
    for d,z,rot,k,dr,p in((38,.137,.25,'whorl',0,1),(152,.150,-1.15,'loop',0,.9),(158,.131,-1.3,'whorl',0,1),(166,.112,-1.42,'loop',2,.75),(-52,.168,.5,'loop',0,.7),(-60,.145,.35,'arch',5,.5),(-118,.121,-.4,'whorl',0,.62),(75,.187,1.2,'arch',0,.5),(212,.182,.9,'loop',3,.55),(-20,.103,-.2,'arch',0,.45)):
        stamp(d,z,7.2+rg.uniform(-.8,.8),9.6+rg.uniform(-1,1.4),rot,k,dr,p)
    wipe=st(ns(Hh,W,(26,190)),.7,2.2)*st(ns(Hh,W,(3,130)),-.4,1.3)*.30
    lipz=np.exp(-((np.arange(Hh)-zpx(.2195))/60.)**2)[:,None]*st(ns(Hh,W,(40,160)),.0,1.4)*.30
    G=np.clip(np.maximum(G,np.maximum(wipe,lipz)),0,1)
    z=(FZ1-(np.arange(Hh)+.5)/Hh*(FZ1-FZ0))[:,None]; edge=LV-.004+ns(Hh,W,120)[:1]*.0012+ns(Hh,W,26)[:1]*.0005
    fog=st(z,.076,.100)*st(z,edge+.0025,edge-.006)*(.52+.27*ns(Hh,W,210)+.14*ns(Hh,W,60)); fog=np.clip(fog,0,1)*(.55+.45*st(ns(Hh,W,2.1),-.7,1.0))*(1-.92*clean)
    for i in range(17):
        x0=rg.uniform(0,W); zt=rg.uniform(.12,.193); zb=rg.uniform(.082,zt-.02); ys=np.arange(int(zpx(zt)),int(zpx(zb))); xp=x0+np.cumsum(gf(rg.standard_normal(len(ys)),30)*1.6); w0=rg.uniform(9,24); k=np.arange(-30,31)
        for y,xx in zip(ys,xp): fog[y,(int(xx)+k)%W]*=1-.93*np.exp(-(k/w0)**4)
    save(np.dstack([G,fog,np.zeros_like(G)]),'ch_film.jpg',quality=78,subsampling=0); del G,fog,clean,wipe

    W,Hh=2048,1216; y,x=np.mgrid[0:Hh,0:W].astype('f4'); u=(x/W*2-1)*1.06+.012*ns(Hh,W,90); Y=(1-(y+.5)/Hh)*(LIPO+LIPI)*1000-LIPO*1000+.22*ns(Hh,W,110)+.5*u
    e=np.clip(1-np.abs(u)**2.2,0,1); lo=-(.4+8.6*e**.62); hi=.4+5.6*e**.8*(1-.33*np.exp(-(u/.17)**2)); n1=ns(Hh,W,95); n2=ns(Hh,W,60)
    lw=st(Y,lo-.15,lo+.9)*(Y<0); up=st(Y,hi+.15,hi-.8)*(Y>=0)
    cr=np.zeros_like(u)
    for f_,a_ in((13,.70),(24,.50),(43,.32)):
        p=rg.standard_normal(4000); xx=u*(1-.024*np.abs(Y))*f_+200+.33*ns(Hh,W,(70,40)); i=np.floor(xx).astype(int); t=xx-i; d=np.abs(t-(p[i%4000]*.13+.5)); wd=np.abs(.10+.05*p[(i*7+3)%4000]); cr=np.maximum(cr,st(d,wd+.10,wd*.4)*st(ns(Hh,W,(150,18)),-1.1,.4)*a_*1.35)
    press=.66+.25*ns(Hh,W,150)+.13*ns(Hh,W,45); edgek=np.where(Y<0,st(Y-lo,1.4,.0),st(hi-Y,1.2,.0))*.35
    a=(lw+up*.80)*np.clip(press+edgek,0,1.05)*(1-np.clip(cr,0,1)); a*=1-.95*st(n1,.55,1.25)
    a*=1-.97*st(u+.16*n2+.10*np.where(Y>0,2.2,0),.22,.62)
    a*=1-.75*st(np.abs(Y+.1),.75,.15)*st(ns(Hh,W,(30,90)),-.6,.5)
    a*=.70+.30*st(ns(Hh,W,2.4),-1.0,.6); a=np.clip(np.maximum(a,gf(a,(60,4))*.13*(ns(Hh,W,(120,30))>.2)),0,1); thick=np.clip(gf(a,2)*(.6+edgek),0,1); save(np.dstack([thick,thick,thick,a]),'ch_lips.png')

    W,Hh=2200,1640; im=Image.new('RGB',(W,Hh),(233,226,206)); d=ImageDraw.Draw(im); F=os.path.join(HERE,'..','fonts','FilmSerif.ttf'); ink=(38,34,30); gold=(150,118,58)
    for k,wd in((52,7),(68,2)): d.rectangle((k,k,W-k,Hh-k),outline=gold,width=wd)
    f=ImageFont.truetype(F,470); tw=[d.textlength(c,font=f) for c in 'BRUT']; sp=46; x0=(W-sum(tw)-3*sp)/2
    for c,w in zip('BRUT',tw): d.text((x0,560),c,font=f,fill=ink); x0+=w+sp
    d.line((520,1190,W-520,1190),fill=gold,width=5); d.line((640,1212,W-640,1212),fill=gold,width=2); cx,cy=W//2,330
    for sgn in(-1,1):
        for i in range(13):
            t=math.radians(100+i*12.2); px,py=cx+sgn*math.cos(t)*150,cy+math.sin(t)*150; leaf=Image.new('L',(80,80)); ImageDraw.Draw(leaf).ellipse((28,8,52,72),fill=255); leaf=leaf.rotate(-sgn*(math.degrees(t)-60)); im.paste(gold,(int(px-40),int(py-40)),leaf)
    a=np.asarray(im).astype('f4')/255; ink_=1-a.min(2); a=a*(1+.020*ns(Hh,W,(1.2,3))+.018*ns(Hh,W,8))[...,None]; a=np.where((ink_>.5)[...,None]&(ns(Hh,W,2.2)>1.55)[...,None],a*.4+.5,a)
    yy=np.linspace(0,1,Hh)[:,None]; wet=st(yy+.10*ns(Hh,W,170)+.03*ns(Hh,W,40),.50,.60); tide=np.exp(-((wet-.5)/.22)**2); a*=1-.30*wet[...,None]*np.array([.8,1,1.25]); a*=1-.16*tide[...,None]*np.array([.4,1,1.9])
    a*=1-.13*st(ns(Hh,W,34)+.5*ns(Hh,W,12),1.75,1.95)[...,None]*np.array([.6,1,1.5]); a*=(1-.30*gf(ink_,(38,4))*wet)[...,None]
    save(a,'ch_label.jpg',quality=90); Image.fromarray((np.clip(wet,0,1)*255).astype('u1')).resize((550,410)).save(out+'/ch_wet.png')

    W,Hh=4096,2048; S=Image.new('L',(W,Hh)); d=ImageDraw.Draw(S)
    for i in range(5200):
        x,y=rg.uniform(0,W),rg.uniform(0,Hh); L=rg.lognormal(4.2,.8); t=rg.normal(0,.55) if rg.random()<.6 else rg.uniform(0,3.14); cu=rg.normal(0,.0022); P=[]
        for _ in range(max(3,int(L/14))): P.append((x,y)); x+=math.cos(t)*14; y+=math.sin(t)*14; t+=cu*14
        c=int(rg.uniform(30,130) if rg.random()<.93 else rg.uniform(170,255)); w=1 if rg.random()<.94 else 2
        for ox in(-W,0,W): d.line([(p[0]+ox,p[1]) for p in P],fill=c,width=w)
    S=np.asarray(S).astype('f4')/255; pit=st(ns(Hh,W,2.2),3.0,3.6)*.8; tar=np.clip(.45+.30*ns(Hh,W,170)+.17*ns(Hh,W,50)+.09*ns(Hh,W,10),0,1);
    save(np.dstack([np.maximum(S,pit),tar,st(ns(Hh,W,(300,8)),.55,1.5)]),'ch_silver.jpg',quality=74,subsampling=0)

    n=1024; y,x=np.mgrid[0:n,0:n]/n; k=32; g=lambda s:gf(rg.standard_normal((n,n)),s,mode='wrap')
    a=np.abs(np.sin(math.pi*k*(x+g((60,3))*.03))); b=np.abs(np.sin(math.pi*k*(y+g((3,60))*.03))); hgt=np.where((np.floor(x*k)+np.floor(y*k))%2>0,a*(.72+.28*b),b*(.72+.28*a)); save(hgt*.75+.12+(g((90,2.5))+g((2.5,90)))*2.2+.03*rg.standard_normal((n,n)),'ch_linen.jpg',quality=90)

if __name__=='__main__' and len(sys.argv)>1 and sys.argv[1]=='tex':
    textures(sys.argv[2]); sys.exit()

import bpy,bmesh,random,subprocess,tempfile
from mathutils import Vector,Euler,noise as mn
from mathutils.bvhtree import BVHTree

def load(scene,*names,blend=BLEND):
    """render script"""
    with bpy.data.libraries.load(os.path.abspath(blend),link=False) as (a,b): want=[n for n in names if n in a.collections]; b.collections=list(want)
    r={}
    for n,c in zip(want,b.collections): scene.collection.children.link(c); r[n]=c
    return r
def flute(scene,marks=(),seed=0,blend=BLEND,**props):
    """render script"""
    r=load(scene,'FLUTE',*marks,blend=blend); root=next(o for o in r['FLUTE'].objects if o.type=='EMPTY'); root['seed']=float(seed)
    for k,v in props.items(): root[k]=float(v)
    for m in marks:
        for o in r[m].objects:
            if o.parent is None: o.parent=root
    return root

def napkin_sim(sc,nap,mk,lathe,N):
    """render script"""
    import time; t0=time.time(); D=bpy.data
    def warp(V): V=np.array(V,float); t=np.arctan2(V[:,1],V[:,0]); k=1+.16*np.cos(2*t+.6)+.08*np.cos(3*t+2); V[:,0]*=k*1.12; V[:,1]*=k*.92; return V
    V,F,_,_=lathe([(.27,.30),(.20,.20),(.125,.10),(.100,.05),(.094,.02),(.094,-.02)],64,warp); fu=mk('_漏斗',V,F,None,sc.collection,recalc=False); bpy.ops.mesh.primitive_plane_add(size=2); pl=bpy.context.object
    for o,fr in((fu,.5),(pl,18)): o.modifiers.new('c','COLLISION'); o.collision.thickness_outer=.0015; o.collision.cloth_friction=fr
    fu.keyframe_insert('location',frame=62); fu.location.z=.5; fu.keyframe_insert('location',frame=74)
    cm=nap.modifiers.new('布','CLOTH'); cs=cm.settings; cs.quality=8; cs.mass=.40; cs.tension_stiffness=cs.compression_stiffness=20; cs.shear_stiffness=5; cs.bending_stiffness=1.2; cs.air_damping=1.5; cc=cm.collision_settings; cc.distance_min=.0012; cc.use_self_collision=True; cc.self_distance_min=.0016; cc.collision_quality=4; cm.point_cache.frame_end=86; v=None
    for f in range(1,87): sc.frame_set(f)
    ev=nap.evaluated_get(bpy.context.evaluated_depsgraph_get()); v=np.array([q.co[:] for q in ev.data.vertices]); print('布料 %.0fs'%(time.time()-t0),v.min(0),v.max(0),flush=True)
    D.objects.remove(pl); D.objects.remove(fu); nap.modifiers.clear(); sc.frame_set(1); n=int(len(v)**.5); g=v.reshape(n,n,3)
    for _ in range(3): g[1:-1,1:-1]=.5*g[1:-1,1:-1]+.125*(g[:-2,1:-1]+g[2:,1:-1]+g[1:-1,:-2]+g[1:-1,2:])
    v=g.reshape(-1,3); v[:,2]=np.maximum(v[:,2],.0003); v[:,0]+=-.085-v[:,0].mean(); v[:,1]+=.02-v[:,1].mean(); return v

def main():
    rg=np.random.default_rng(2516); RD=random.Random(2516)
    bpy.ops.wm.read_factory_settings(use_empty=True); D=bpy.data; sc=bpy.context.scene
    tmp=os.environ.get('CH_TEX')
    if not tmp: tmp=tempfile.mkdtemp(prefix='chtex_'); subprocess.run(['python3',os.path.abspath(__file__),'tex',tmp],check=True)
    def img(n,data=True):
        i=D.images.load(tmp+'/'+n); i.name=n; i.colorspace_settings.name='Non-Color' if data else 'sRGB'; i.pack(); return i
    IM={k:img(k,k!='ch_label.jpg') for k in('ch_film.jpg','ch_lips.png','ch_label.jpg','ch_wet.png','ch_silver.jpg','ch_linen.jpg')}
    IM['ch_lips.png'].alpha_mode='CHANNEL_PACKED'
    COL={}
    def coll(n): c=D.collections.new(n); sc.collection.children.link(c); COL[n]=c; return c
    st=lambda x,a,b:(lambda t:t*t*(3-2*t))(np.clip((np.asarray(x,float)-a)/(b-a),0,1))
    def mk(n,V,F,mat,c,attrs=None,uv=None,smooth=True,recalc=True,parent=None):
        V=np.asarray(V,float); V=V if n in('FLUTE_glass','WINE') else np.round(V*2**20)/2**20
        me=D.meshes.new(n); me.from_pydata([tuple(map(float,v)) for v in V],[],[tuple(int(i) for i in f) for f in F])
        for k,v in(attrs or {}).items(): me.attributes.new(k,'FLOAT','POINT').data.foreach_set('value',np.asarray(v,'f4'))
        if recalc: bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.to_mesh(me); bm.free()
        if uv is not None:
            li=np.zeros(len(me.loops),'i4'); me.loops.foreach_get('vertex_index',li); ul=me.uv_layers.new(name='UV'); U=(np.round(np.asarray(uv,float)*2**15)/2**15).astype('f4')[li].copy()
            tot=np.zeros(len(me.polygons),'i4'); me.polygons.foreach_get('loop_total',tot); fi=np.repeat(np.arange(len(tot)),tot); mx=np.full(len(tot),-9.,'f4'); np.maximum.at(mx,fi,U[:,0]); U[(mx[fi]-U[:,0])>.6,0]+=1; ul.data.foreach_set('uv',U.ravel())
        me.polygons.foreach_set('use_smooth',[smooth]*len(me.polygons)); me.update()
        o=D.objects.new(n,me); c.objects.link(o); o.parent=parent
        if mat: me.materials.append(mat)
        return o
    def grid(nr,ns,closed=True):
        i,j=np.mgrid[0:nr-1,0:ns if closed else ns-1]; k=(j+1)%ns; return np.stack([i*ns+j,i*ns+k,(i+1)*ns+k,(i+1)*ns+j],-1).reshape(-1,4)
    def lathe(P,seg,d=None):
        """render script"""
        P=np.asarray(P,float); a0,a1=P[0,0]<1e-7,P[-1,0]<1e-7; Q=P[(1 if a0 else 0):(len(P)-1 if a1 else len(P))]; th=np.arange(seg)*2*math.pi/seg
        V=np.stack([Q[:,None,0]*np.cos(th),Q[:,None,0]*np.sin(th),np.repeat(Q[:,None,1],seg,1)],-1).reshape(-1,3); F=grid(len(Q),seg).tolist(); row=np.repeat(np.arange(len(Q)),seg)+(1 if a0 else 0); ang=np.tile(th,len(Q)); n=len(V)
        if a0: V=np.vstack([V,[0,0,P[0,1]]]); F+=[(n,(j+1)%seg,j) for j in range(seg)]; row=np.append(row,0); ang=np.append(ang,0); n+=1
        if a1: b=(len(Q)-1)*seg; V=np.vstack([V,[0,0,P[-1,1]]]); F+=[(n,b+j,b+(j+1)%seg) for j in range(seg)]; row=np.append(row,len(P)-1); ang=np.append(ang,0)
        return (d(V) if d else V),F,row,ang
    def spline(P,n):
        """render script"""
        P=np.asarray(P,float); t=np.r_[0,np.cumsum(np.hypot(*np.diff(P,axis=0).T))]; h=np.diff(t); m=len(P); A=np.eye(m); B=np.zeros((m,2))
        for i in range(1,m-1): A[i,i-1:i+2]=h[i-1],2*(h[i-1]+h[i]),h[i]; B[i]=6*((P[i+1]-P[i])/h[i]-(P[i]-P[i-1])/h[i-1])
        M=np.linalg.solve(A,B); x=np.linspace(0,t[-1],n); i=np.clip(np.searchsorted(t,x,'right')-1,0,m-2); a=(t[i+1]-x)[:,None]; b=(x-t[i])[:,None]; hh=h[i][:,None]
        return M[i]*a**3/(6*hh)+M[i+1]*b**3/(6*hh)+(P[i]/hh-M[i]*hh/6)*a+(P[i+1]/hh-M[i+1]*hh/6)*b
    def smooth(P,sig):
        k=np.arange(-3*sig,3*sig+1); w=np.exp(-.5*(k/sig)**2); w/=w.sum(); E=np.vstack([2*P[0]-P[1:3*sig+1][::-1],P,2*P[-1]-P[-3*sig-1:-1][::-1]]); return np.stack([np.convolve(E[:,i],w,'valid') for i in(0,1)],1)
    def pick(P,n): s_=np.r_[0,np.cumsum(np.hypot(*np.diff(P,axis=0).T))]; x=np.linspace(0,s_[-1],n); return np.stack([np.interp(x,s_,P[:,0]),np.interp(x,s_,P[:,1])],1)
    def tube(P,r,seg=8,cap=True):
        P=np.asarray(P,float); n=len(P); T=np.gradient(P,axis=0); T/=np.linalg.norm(T,axis=1)[:,None]+1e-12; r=np.broadcast_to(r,(n,)); u=np.cross(T[0],[.31,.2,.9]); u/=np.linalg.norm(u); U=[]
        for t in T: u=u-t*np.dot(u,t); u/=np.linalg.norm(u)+1e-12; U.append(u)
        U=np.array(U); W=np.cross(T,U); th=np.arange(seg)*2*math.pi/seg; V=(P[:,None]+r[:,None,None]*(U[:,None]*np.cos(th)[None,:,None]+W[:,None]*np.sin(th)[None,:,None])).reshape(-1,3); F=grid(n,seg).tolist()
        if cap: F+=[tuple(range(seg))[::-1],tuple(range((n-1)*seg,n*seg))]
        return V,F
    def join(L):
        V=[];F=[];n=0
        for v,f in L: V.append(np.asarray(v,float)); F+=[tuple(i+n for i in q) for q in f]; n+=len(v)
        return np.vstack(V),F

    class M:
        def __init__(s,name):
            s.m=D.materials.new(name)
            if not s.m.node_tree: s.m.use_nodes=True
            s.nt=s.m.node_tree; s.nt.nodes.clear(); s.N=s.nt.nodes; s.L=s.nt.links; s.out=s.N.new('ShaderNodeOutputMaterial')
        def set(s,sock,v):
            if v is None: return
            if hasattr(v,'is_output'): s.L.new(v,sock)
            else: sock.default_value=v
        def n(s,t,inp=None,**k):
            x=s.N.new('ShaderNode'+t)
            for a,v in k.items(): setattr(x,a,v)
            for i,q in(inp or {}).items(): s.set(x.inputs[i],q)
            return x
        def f(s,op,a,b=None,c=None,clamp=False):
            x=s.n('Math',operation=op,use_clamp=clamp); [s.set(x.inputs[i],v) for i,v in enumerate((a,b,c))]; return x.outputs[0]
        def ramp(s,x,a,b,c=0.,d=1.): return s.n('MapRange',{0:x,1:a,2:b,3:c,4:d},interpolation_type='SMOOTHSTEP').outputs[0]
        def mix(s,f,a,b): return s.n('Mix',{0:f},data_type='RGBA') if 0 else s._mix(f,a,b)
        def _mix(s,f,a,b): x=s.n('Mix',data_type='RGBA'); s.set(x.inputs[0],f); s.set(x.inputs[6],a); s.set(x.inputs[7],b); return x.outputs[2]
        def attr(s,n): return s.n('Attribute',attribute_name=n).outputs[2]
        def obj(s): return s.n('TexCoord').outputs['Object']
        def noise(s,sc_,det=4,rough=.55,dist=0,vec=None,stretch=None):
            v=vec or s.obj()
            if stretch: v=s.n('Mapping',{0:v,3:stretch}).outputs[0]
            return s.n('TexNoise',{'Vector':v,'Scale':sc_,'Detail':det,'Roughness':rough,'Distortion':dist}).outputs[0]
        def uv(s): return s.n('UVMap',uv_map='UV').outputs[0]
        def image(s,k,uv=None,ext='REPEAT'): return s.n('TexImage',{0:uv or s.uv()},image=IM[k],extension=ext)
        def sep(s,c): return s.n('SeparateColor',{0:c}).outputs
        def val(s,label,v): x=s.n('Value',label=label,name=label); x.outputs[0].default_value=v; return x.outputs[0]
        def pbr(s,**k): return s.n('BsdfPrincipled',{a.replace('_',' '):v for a,v in k.items()}).outputs[0]
        def bump(s,h,dist,strength=1.,normal=None): return s.n('Bump',{'Height':h,'Distance':dist,'Strength':strength,'Normal':normal}).outputs[0]
        def mixs(s,f,a,b): return s.n('MixShader',{0:f,1:a,2:b}).outputs[0]
        def clear(s,c=(1,1,1)): return s.n('BsdfTransparent',{0:(*c,1)}).outputs[0]
        def seethru(s,sh,tint,edge=None):
            """render script"""
            lp=s.n('LightPath'); k=s.f('MAXIMUM',lp.outputs['Is Shadow Ray'],lp.outputs['Is Diffuse Ray']); fc=s.n('LayerWeight',{0:.5}).outputs['Facing']
            col=s.mix(s.ramp(fc,.55,1.),(*tint,1),(*(edge or [c*.35 for c in tint]),1)); return s.mixs(k,sh,s.n('BsdfTransparent',{0:col}).outputs[0])
        def done(s,sh,vol=None):
            s.L.new(sh,s.out.inputs[0])
            if vol: s.L.new(vol,s.out.inputs[1])
            return s.m
    def absorb(m,sig): d=max(sig)*1.02; return m.n('VolumeAbsorption',{'Color':(*[1-x/d for x in sig],1),'Density':d}).outputs[0]
    def clear(name,ior,rough=0.,wall=None):
        m=M(name); a=dict(Base_Color=(1,1,1,1),Transmission_Weight=1.,IOR=ior,Roughness=rough)
        if wall: a['Specular_Tint']=m.mix(m.attr(wall),(1,1,1,1),(.12,.12,.12,1))
        return m,a
    m,a=clear('CH_杯玻璃',1.5,wall='wet'); sp=m.sep(m.image('ch_film.jpg').outputs[0]); ou=m.attr('outer')
    fac=m.f('MULTIPLY',ou,m.f('ADD',m.f('MULTIPLY',sp[0],m.val('指纹',.55)),m.f('MULTIPLY',sp[1],m.val('水汽',.38))),clamp=True)
    mGlass=m.done(m.seethru(m.mixs(fac,m.pbr(**a),m.pbr(Base_Color=(.95,.96,.97,1),Transmission_Weight=.78,IOR=1.5,Roughness=.28)),(.95,.96,.95)))
    m,a=clear('CH_香槟',1.343,wall='wall'); mWine=m.done(m.seethru(m.pbr(**a),(1,.97,.90),(.75,.62,.36)),absorb(m,(1.2,3.7,13.7)))
    m=M('CH_气泡'); mBub=m.done(m.seethru(m.n('BsdfGlass',{'IOR':1/1.343,'Roughness':0.}).outputs[0],(.99,.98,.95),(.8,.75,.6)))
    m=M('CH_泡膜'); mFilm=m.done(m.mixs(m.f('MULTIPLY',m.n('Fresnel',{0:1.34}).outputs[0],1.3,clamp=True),m.clear((.99,.985,.96)),m.n('BsdfGlossy',{'Roughness':.01}).outputs[0]))
    m,a=clear('CH_水珠',1.333); mDew=m.done(m.seethru(m.pbr(**a),(.98,.98,.98),(.6,.6,.6)))

    cF=coll('FLUTE'); root=D.objects.new('FLUTE_root',None); root.empty_display_size=.03; cF.objects.link(root)
    PR=dict(tilt_x=(0.,-12,12,'酒面往 +x 那边高起来几度（杯子自己的坐标）'),tilt_y=(0.,-12,12,'酒面往 +y 那边高起来几度'),level=(0.,-6,4,'液面升降，毫米'),ripple=(0.,-1,1,'一圈圈的水纹，1＝0.7毫米；烟花一响打一下再衰减'),speed=(.8,0,3,'气泡快慢；别打关键帧'),seed=(0.,0,99,'每只杯子给一个不同的数，气泡位置就不一样'),bubbles=(1.,0,2,'气泡大小总倍数，0＝没有'))
    for k,(v,a_,b_,t) in PR.items(): root[k]=v; root.id_properties_ui(k).update(min=float(a_),max=float(b_),soft_min=float(a_),soft_max=float(b_),description=t)
    fat=lambda z:1+.27*st(z,.074,.104)-.05*(1-st(z,0,.012))
    outP=[(.0325,.0019),(.0280,.0024),(.0180,.0034),(.0110,.0050),(.0068,.0082),(.0046,.0130),(.0037,.020),(.0034,.032),(.00335,.045),(.0034,.057),(.0038,.0665),(.0053,.0755),(.0104,.0870),(.0168,.1020),(.0222,.1220),(.0252,.1450),(.0258,.1680),(.0245,.1980),(.02265,.2250)]
    inP=[(.02145,.2250),(.0234,.1980),(.0247,.1680),(.0241,.1450),(.0211,.1220),(.0157,.1030),(.0094,.0895),(.0045,.0842),(0,.0826)]
    foot=[(0,.0013),(.010,.0013),(.022,.0010),(.0280,.0003),(.0303,0.),(.0317,.0002),(.0324,.0008),(.0323,.0013),(.0325*float(fat(.0019)),.0019)]
    O=spline(outP,420); O[:,0]*=fat(O[:,1]); O=smooth(O,8); In=spline(inP,260); In[:,0]=In[:,0]*fat(In[:,1])+.00035*st(In[:,1],.092,.125)+.00010*st(In[:,1],.19,.224); In=smooth(In,5); In[-1,0]=0; FO=spline(foot,30); FO[0,0]=0; FO[-1]=O[0]
    Op=pick(O,128); Ip=pick(In,96); c=(Op[-1]+Ip[0])/2; rr=np.hypot(*(Op[-1]-Ip[0]))/2; a0=math.atan2(*(Op[-1]-c)[::-1]); rim=np.array([c+np.array([math.cos(a0+t),math.sin(a0+t)*1.06])*rr*(1+.10*math.sin(t)) for t in np.linspace(0,math.pi,14)[1:-1]])
    P=np.vstack([FO[:-1],Op,rim,Ip]); P[-1,0]=0; nOut=len(FO)-1+len(Op)+6
    z_in=Ip[::-1,1]; r_in=Ip[::-1,0]; rin=lambda z:np.interp(z,z_in,r_in); z_o=Op[40:,1]; r_o=Op[40:,0]; rout=lambda z:np.interp(z,z_o,r_o)
    print('杯口顶 %.4f 肚子 %.4f 脚 %.4f 杯壁(z=.16) %.5f 口 %.5f 杯脚 %.4f'%(P[:,1].max(),r_o.max(),FO[:,0].max(),rout(.16)-rin(.16),rr*2,Op[25:55,0].min()))
    def D_(V):
        V=np.array(V,float); x,y,z=V.T; t=np.arctan2(y,x); r=np.hypot(x,y); up=st(z,.07,.15); q=1+up*(.0030*np.cos(2*t+.6)+.00055*np.sin(5*t+z*90)+.0004*np.sin(9*t-z*140+1)+.00035*np.sin(z*310+2*np.sin(t)))+(1-up)*.002*np.cos(3*t+1)*st(r,.004,.03)
        return np.stack([x*q+.00035*np.sin(z*13)*st(z,.004,.03),y*q-.00025*np.sin(z*17)*st(z,.004,.03),z+.00012*up*np.cos(t-1.1)*st(z,.2,.2258)],1)
    V,F,row,ang=lathe(P,256,D_); z=V[:,2]; wet=(row>=nOut)*st(z,LV+.0022,LV+.0012)
    mk('FLUTE_glass',V,F,mGlass,cF,dict(outer=(row<nOut)*st(z,FZ0+.001,FZ0+.006),wet=wet),np.stack([ang/(2*math.pi),(z-FZ0)/(FZ1-FZ0)],1),parent=root)

    EMB,MH,LC=.00016,.0018,.0020; IP=Ip[::-1]; T=np.gradient(IP,axis=0); T/=np.linalg.norm(T,axis=1)[:,None]; NO=np.stack([T[:,1],-T[:,0]],1); NO[0]=(0,-1); W=IP+NO*EMB; W[0,0]=0; W=W[W[:,1]<LV-.0004]
    zz=np.arange(LV-.0002,LV+MH,.0005); Rr=float(rin(LV+MH)); W=np.vstack([W,np.stack([rin(zz)+EMB,zz],1)]); nW=len(W)
    men=[(Rr-s_,LV+MH*math.exp(-s_/LC)) for s_ in np.linspace(0,1,34)**2.0*Rr]; men[-1]=(0,men[-1][1]); W=np.vstack([W,[(Rr+EMB,LV+MH)],men])
    V,F,row,ang=lathe(W,160,D_); band=lambda z:st(z,LV-.030,LV-.002); K10=math.tan(math.radians(10)); V[:,2]+=(row>=nW)*(row<nW+6)*(.00012*np.sin(3*ang+1)+.0001*np.sin(7*ang))
    wi=mk('WINE',V,F,mWine,cF,dict(wall=(row<nW+1).astype(float)),parent=root); wi.shape_key_add(name='Basis'); Vb=np.array([v.co[:] for v in wi.data.vertices])
    def lift(V,dz): k=rin(V[:,2]+dz)/np.maximum(rin(V[:,2]),1e-5); k=np.where(V[:,2]<LV-.03,1,k); out=V.copy(); out[:,0]*=k; out[:,1]*=k; out[:,2]+=dz; return out
    RP=float(rin(LV)); ripple=lambda r:.0007*np.cos(math.pi*3*r/RP)*(1-.45*r/RP)
    def driver(fc,expr,vars_):
        d=fc.driver; d.type='SCRIPTED'
        for n,pth in vars_: v=d.variables.new(); v.name=n; v.type='SINGLE_PROP'; v.targets[0].id=root; v.targets[0].data_path='["%s"]'%pth
        d.expression=expr
    for n,dz,ex,pn in(('TILT_X',Vb[:,0]*K10,'v/10','tilt_x'),('TILT_Y',Vb[:,1]*K10,'v/10','tilt_y'),('LEVEL',np.full(len(Vb),.004),'v/4','level'),('RIPPLE',ripple(np.hypot(Vb[:,0],Vb[:,1])),'v','ripple')):
        k=wi.shape_key_add(name=n,from_mix=False); k.slider_min=-10; k.slider_max=10; k.data.foreach_set('co',lift(Vb,dz*band(Vb[:,2])).ravel()); driver(k.driver_add('value'),ex,[('v',pn)])

    pts=[];A={k:[] for k in('kd','a0','gk','T','ph','z0','rnd')}
    def add(x,y,z,**k): pts.append((x,y,z)); [A[q].append(k.get(q,0.)) for q in A]
    C0=2/9*.7*9.81/1.6e-6/2.2
    TR=[(.0834,.0006,.4,24,370),(.0838,.0024,2.6,17,350),(.0842,.0036,4.6,20,365),(.0855,.93,5.2,13,335),(.0862,.95,1.3,16,360),(.0880,.95,3.6,21,380),(.0890,.97,.3,14,345),(.0902,.97,2.0,11,340),(.0925,.97,4.4,9,330),(.0965,.97,5.8,12,350),(.1060,.97,2.9,8,320),(.1200,.97,4.9,6,310)]
    for z0,rf,th,fq,gk in TR:
        r=rf if rf<.01 else rin(z0)*rf-.0001; gk*=1.3e-6; a0_=14e-6*rg.uniform(.8,1.6); trise=(((LV+.006-z0)*3*gk/C0+a0_**3)**(1/3)-a0_)/gk; n=int(math.ceil(trise*fq))+1; ph=rg.uniform()
        for i in range(n): add(r*math.cos(th),r*math.sin(th),z0,kd=0.,a0=a0_,gk=gk,T=n/fq,ph=(ph+(i+rg.normal(0,.05))/n)%1,z0=z0,rnd=rg.uniform())
    placed=[]; free=lambda x,y,a,k:not any((x-p[0])**2+(y-p[1])**2<((a+p[2])*k)**2 for p in placed)
    def ring(n,lo,hi,rf):
        for _ in range(n*14):
            if n<=0: break
            a=min(hi,lo*math.exp(rg.exponential(.62))); th=rg.uniform(0,2*math.pi); gap=.5+.5*math.sin(2*th+.7)*math.sin(3*th+2)
            if rg.uniform()>.35+.65*gap: continue
            s_=a*.96+rf(); r=Rr-s_; x,y=r*math.cos(th),r*math.sin(th)
            if not free(x,y,a,.93): continue
            placed.append((x,y,a)); add(x,y,LV+MH*math.exp(-s_/LC),kd=1.,a0=a,T=rg.uniform(2.5,9),ph=rg.uniform(),rnd=rg.uniform()); n-=1
    ring(230,.00020,.00062,lambda:0.); ring(330,.00013,.00040,lambda:rg.exponential(.00055)); ring(110,.00012,.0003,lambda:rg.exponential(.0022))
    for cx,cy,n in((.004,-.003,16),(-.009,.006,9),(.012,.010,6)):
        for _ in range(n*30):
            if n<=0: break
            a=rg.uniform(.00018,.00050); x,y=cx+rg.normal(0,.0011),cy+rg.normal(0,.0009)
            if free(x,y,a,.95): placed.append((x,y,a)); n-=1; add(x,y,LV,kd=1.,a0=a,T=rg.uniform(1.5,5),ph=rg.uniform(),rnd=rg.uniform())
    for _ in range(190):
        z=rg.uniform(.085,LV-.004); th=rg.uniform(0,2*math.pi); a=rg.uniform(.00006,.00022)*(1 if rg.uniform()<.9 else 1.6); r=rin(z)-a*.93; add(r*math.cos(th),r*math.sin(th),z,kd=2.,a0=a,T=1.,rnd=rg.uniform())
    pV=np.array(pts); s_=np.array(A['kd'])>0; pV[s_]=np.c_[D_(pV[s_])[:,:2],pV[s_][:,2]]
    bme=D.meshes.new('BUBBLES'); bme.from_pydata(pV.tolist(),[],[]); [bme.attributes.new('b_'+k,'FLOAT','POINT').data.foreach_set('value',np.array(v,'f4')) for k,v in A.items()]
    bub=D.objects.new('BUBBLES',bme); cF.objects.link(bub); bub.parent=root
    def unit(n,mat,fn): me=D.meshes.new(n); bm=bmesh.new(); fn(bm); bm.to_mesh(me); bm.free(); me.materials.append(mat); me.polygons.foreach_set('use_smooth',[True]*len(me.polygons)); return me
    ng=D.node_groups.new('CH_BUBBLES','GeometryNodeTree'); IF=ng.interface; IF.new_socket('Geometry',in_out='INPUT',socket_type='NodeSocketGeometry')
    S_={k:IF.new_socket(k,in_out='INPUT',socket_type='NodeSocketFloat') for k in PR}; IF.new_socket('Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
    nn=ng.nodes.new; L=ng.links.new; gi=nn('NodeGroupInput'); go=nn('NodeGroupOutput'); I={k:gi.outputs[k] for k in S_}
    def put(s,v):
        if hasattr(v,'is_output'): L(v,s)
        else: s.default_value=v
    def f(op,a,b=None,c=None):
        x=nn('ShaderNodeMath'); x.operation=op; [put(x.inputs[i],v) for i,v in enumerate((a,b,c)) if v is not None]; return x.outputs[0]
    ad=lambda *a:a[0] if len(a)==1 else f('ADD',a[0],ad(*a[1:])); mu=lambda *a:a[0] if len(a)==1 else f('MULTIPLY',a[0],mu(*a[1:])); su=lambda a,b:f('SUBTRACT',a,b); dv=lambda a,b:f('DIVIDE',a,b)
    def at(n): x=nn('GeometryNodeInputNamedAttribute'); x.data_type='FLOAT'; x.inputs['Name'].default_value='b_'+n; return x.outputs[0]
    def rcurve(z):
        x=nn('ShaderNodeFloatCurve'); cu=x.mapping.curves[0]; cu.points[0].location=(0,0); cu.points[1].location=(1,float(rin(.2249))/.04)
        for q in(.0826,.0832,.084,.0855,.088,.092,.098,.106,.116,.128,.140,.152,.165,.180,.195,.210,.2245): cu.points.new((q-.08)/.15,float(rin(q))/.04)
        x.mapping.update(); put(x.inputs['Value'],dv(su(z,.08),.15)); return mu(x.outputs[0],.04)
    po=nn('ShaderNodeSeparateXYZ'); L(nn('GeometryNodeInputPosition').outputs[0],po.inputs[0]); X0,Y0,Z0=po.outputs
    tm=ad(mu(nn('GeometryNodeInputSceneTime').outputs['Seconds'],I['speed']),mu(I['seed'],7.31)); cyc=f('FRACT',ad(dv(tm,at('T')),at('ph')))
    isT=f('LESS_THAN',at('kd'),.5); isC=f('COMPARE',at('kd'),1.,.1); isW=f('COMPARE',at('kd'),2.,.1); sw=lambda k,a,b:ad(mu(k,a),mu(su(1.,k),b))
    age=mu(cyc,at('T')); aT=ad(at('a0'),mu(at('gk'),age)); zT=ad(Z0,mu(dv(C0/3,f('MAXIMUM',at('gk'),1e-6)),su(f('POWER',aT,3.),f('POWER',at('a0'),3.))))
    climb=mu(isT,su(zT,Z0)); r0=f('SQRT',ad(mu(X0,X0),mu(Y0,Y0))); th=ad(f('ARCTAN2',Y0,X0),mu(I['seed'],2.399),mu(f('SINE',ad(mu(age,5.),mu(at('z0'),900.))),mu(climb,1.2)))
    rT=ad(r0,mu(climb,.012,f('SINE',ad(mu(age,7.),mu(at('rnd'),6.28)))),mu(climb,.02,f('SINE',ad(mu(tm,.31),mu(at('z0'),2100.)))))
    zb=sw(isT,zT,Z0); r1=sw(isT,f('ABSOLUTE',rT),r0); cx,sx=f('COSINE',th),f('SINE',th)
    mr=nn('ShaderNodeMapRange'); mr.interpolation_type='SMOOTHSTEP'; put(mr.inputs[0],zb); [put(mr.inputs[i+1],v) for i,v in enumerate((LV-.030,LV-.002,0.,1.))]
    fl=ad(mu(r1,cx,K10,dv(I['tilt_x'],10.)),mu(r1,sx,K10,dv(I['tilt_y'],10.)),mu(I['level'],.001),mu(I['ripple'],.0007,f('COSINE',mu(r1,math.pi*3/RP)),su(1.,mu(r1,.45/RP))))
    aa=mu(sw(isT,aT,at('a0')),I['bubbles']); z1=ad(zb,mu(fl,mr.outputs[0],isC)); z2=su(z1,mu(isC,mu(aa,1.10)))
    rl=su(rcurve(z2),mu(aa,.95)); r2=sw(isC,ad(su(rcurve(z1),rcurve(Z0)),r1),f('MINIMUM',r1,rl))
    top=su(ad(LV,fl),mu(aa,.9)); alive=sw(isT,f('LESS_THAN',zT,top),1.); born=sw(isT,f('MINIMUM',mu(age,25.),1.),sw(isC,mu(f('MINIMUM',mu(cyc,18.),1.),f('LESS_THAN',cyc,.985)),1.)); under=sw(isW,f('LESS_THAN',Z0,su(top,.001)),1.)
    sca=mu(aa,alive,born,under); cz=nn('ShaderNodeCombineXYZ'); put(cz.inputs[0],mu(r2,cx)); put(cz.inputs[1],mu(r2,sx)); put(cz.inputs[2],z2); spn=nn('GeometryNodeSetPosition'); L(gi.outputs[0],spn.inputs['Geometry']); L(cz.outputs[0],spn.inputs['Position'])
    units=coll('_u'); uo={}
    def ball(bm):
        bmesh.ops.create_icosphere(bm,subdivisions=4,radius=1)
        for v in bm.verts: v.co.z*=.97
    def dome(bm):
        bmesh.ops.create_uvsphere(bm,u_segments=28,v_segments=20,radius=1.03); bmesh.ops.delete(bm,geom=[v for v in bm.verts if v.co.z<.70],context='VERTS')
        for v in bm.verts: v.co.z+=.38
    outg=nn('GeometryNodeJoinGeometry')
    for n,mt,fn,sel in(('CH_u_ball',mBub,ball,None),('CH_u_dome',mFilm,dome,isC)):
        uo[n]=D.objects.new(n,unit(n,mt,fn)); units.objects.link(uo[n]); oi=nn('GeometryNodeObjectInfo'); oi.inputs[0].default_value=uo[n]; ip=nn('GeometryNodeInstanceOnPoints'); L(spn.outputs[0],ip.inputs['Points']); L(oi.outputs['Geometry'],ip.inputs['Instance']); L(sca,ip.inputs['Scale']); L(ip.outputs[0],outg.inputs[0])
        if sel: L(sel,ip.inputs['Selection'])
    L(outg.outputs[0],go.inputs[0]); md=bub.modifiers.new('B','NODES'); md.node_group=ng
    for k,s_ in S_.items(): getattr(md.properties.inputs,s_.identifier).value=PR[k][0]; driver(bub.driver_add('modifiers["B"].properties.inputs.%s.value'%s_.identifier),'v',[('v',k)])

    def beads(name,surf,items,mat,c,parent=None,emb=.00005,dmin=.96,lod=1.):
        """render script"""
        gridc={};cell=max(i[2] for i in items)*2.2; Vs=[];Fs=[];n0=0; cnt=0
        for u,v,a,el,sd_ in sorted(items,key=lambda i:-i[2]):
            p,n=surf(u,v); key=tuple(int(q//cell) for q in p); w_=a*max(1,el*.8)
            if any((p-q).length<(w_+b)*dmin for ix in np.ndindex(3,3,3) for q,b in gridc.get((key[0]+ix[0]-1,key[1]+ix[1]-1,key[2]+ix[2]-1),())): continue
            gridc.setdefault(key,[]).append((p,a)); cnt+=1; dn=Vector((0,0,-1)); dn=dn-n*dn.dot(n); dn=dn.normalized() if dn.length>1e-3 else n.orthogonal().normalized(); sd=n.cross(dn)
            seg,rings=(10,3) if a<.00028*lod else (16,5) if a<.0009*lod else (28,8); r_=random.Random(sd_); w=[r_.uniform(-.10,.10) for _ in range(6)]; ha=(.50+r_.uniform(-.1,.12))*(1 if a<.001 else .82); big=min(1,a/.0016)
            for i in range(rings+1):
                t=(i+.3)/(rings+.3); rr_=math.sin(t*math.pi/2); hh=math.cos(t*math.pi/2)**.85*a*ha if i<rings else -emb
                for j in range(seg):
                    th=2*math.pi*j/seg; k=rr_*a*(1+rr_*(w[0]*math.cos(2*th+w[1]*30)+w[2]*math.cos(3*th+w[3]*30)+w[4]*.6*math.cos(5*th+w[5]*30))); dd=math.cos(th); x_=k*dd; s_=k*math.sin(th); h2=hh
                    if hh>0: h2*=1+big*.35*dd*rr_
                    if x_<0:
                        x_*=el; q=min(1,-x_/(a*el))
                        if el>1.3: s_*=1-.45*q; h2*=(1-.55*q) if hh>0 else 1
                    Vs.append(tuple(p+dn*(x_+big*.10*a*(1-t))+sd*s_+n*h2))
            Fs+=[(n0+i*seg+j,n0+i*seg+(j+1)%seg,n0+(i+1)*seg+(j+1)%seg,n0+(i+1)*seg+j) for i in range(rings) for j in range(seg)]
            Fs.append(tuple(range(n0+rings*seg,n0+rings*seg+seg))); Fs.append(tuple(range(n0+seg-1,n0-1,-1))); n0+=(rings+1)*seg
        o=mk(name,Vs,Fs,mat,c,parent=parent); print(name,'水珠',cnt,'面',len(Fs))
        for i,q in enumerate(q for q in o.data.polygons if len(q.vertices)>4): q.use_smooth=bool(i%2)
        return o
    def gsurf(u,z):
        q=D_([(rout(z)*math.cos(u),rout(z)*math.sin(u),z)])[0]; s_=(rout(z+.001)-rout(z-.001))/.002; return Vector(q),Vector((math.cos(u),math.sin(u),-s_)).normalized()
    it=[]
    for i in range(1000):
        z=.087+(LV-.003-.087)*rg.beta(1.5,1.15); u=rg.uniform(0,2*math.pi)
        if mn.noise(Vector((math.cos(u)*2.2,math.sin(u)*2.2,z*38+4)))<rg.uniform(-.25,.30): continue
        q=rg.uniform(); a=rg.uniform(.00011,.00026) if q<.45 else rg.uniform(.00028,.00068) if q<.96 else rg.uniform(.0008,.0013); it.append((u,z,a,1+rg.uniform(0,.25),i))
    for i in range(7): it.append((rg.uniform(0,2*math.pi),rg.uniform(.09,.15),rg.uniform(.0011,.0016),rg.uniform(1.7,2.9),9000+i))
    beads('FLUTE_dew',gsurf,it,mDew,cF,root)

    c=coll('MARK_LIPS'); i0=nOut-6-1; full=P[60:nOut+40]; nrm=np.gradient(full,axis=0); nrm/=np.linalg.norm(nrm,axis=1)[:,None]; nrm=np.stack([nrm[:,1],-nrm[:,0]],1); pf=full+nrm*.00004; s_=np.r_[0,np.cumsum(np.hypot(*np.diff(pf,axis=0).T))]; s0=s_[np.argmax(pf[:,1])]
    nu,nv=84,100; V=[];U=[]
    for j in range(nv):
        v=j/(nv-1); q=s0-LIPO+v*(LIPO+LIPI); r=np.interp(q,s_,pf[:,0]); z=np.interp(q,s_,pf[:,1])
        for i in range(nu): u=i/(nu-1); t=(u-.5)*LIPW/.0289; V.append((r*math.cos(t),r*math.sin(t),z)); U.append((u,v))
    m=M('CH_唇印'); t=m.image('ch_lips.png',ext='EXTEND'); th=m.sep(t.outputs[0])[0]; al=m.f('MULTIPLY',t.outputs[1],m.val('浓淡',.94),clamp=True)
    p=m.pbr(Base_Color=m.mix(th,(.34,.006,.012,1),(.150,.0015,.005,1)),Roughness=m.ramp(m.noise(900,2),.3,.7,.28,.5),Specular_IOR_Level=.55,Normal=m.bump(th,.00006))
    mLip=m.done(m.mixs(al,m.clear(),m.mixs(.38,p,m.n('BsdfTranslucent',{0:(.36,.006,.010,1)}).outputs[0]))); mk('MARK_lips',D_(V),grid(nv,nu,False).tolist(),mLip,c,uv=U,recalc=False)

    c=coll('MARK_SEQUINS'); m=M('CH_亮片'); mSeq=m.done(m.pbr(Base_Color=(.86,.87,.90,1),Metallic=1.,Roughness=m.ramp(m.noise(420,3),.35,.7,.07,.24),Thin_Film_Thickness=310.,Thin_Film_IOR=1.45,Normal=m.bump(m.noise(260,2),.00005)))
    zfoot=lambda r:float(np.interp(r,Op[:40,0][::-1],Op[:40,1][::-1])); L_=[]
    def sequin(p,n,rad,spin_,bend):
        q=Vector(n).to_track_quat('Z','Y').to_matrix(); hx,hy=math.cos(spin_),math.sin(spin_); V=[];ks=36; rows=[(.13,0),(.16,.00002),(.5,.00010),(.80,.00022),(.94,.00040),(1.0,.00054),(1.0,.00060),(.93,.00046),(.80,.00028),(.5,.00016),(.16,.00008),(.13,.00006)]
        for k,h in rows:
            for j in range(ks): t=2*math.pi*j/ks; x,y=k*rad*math.cos(t),k*rad*math.sin(t); V.append(tuple(Vector(p)+q@Vector((x*hx-y*hy,x*hy+y*hx,h+bend*x*x+.00002*math.sin(3*t)*k))))
        F=grid(len(rows),ks).tolist(); F+=[((len(rows)-1)*ks+j,(len(rows)-1)*ks+(j+1)%ks,(j+1)%ks,j) for j in range(ks)]; L_.append((V,F))
    for d,r,rad,tl_ in((20,.0232,.0026,.10),(47,.0172,.0026,.22),(71,.0262,.0020,.08),(-37,.0205,.0026,.14),(-52,.0238,.0026,.35),(118,.0215,.0020,.12),(205,.0200,.0026,.10)):
        a=math.radians(d); e=Vector((RD.uniform(-tl_,tl_),RD.uniform(-tl_,tl_),0)); n=(Vector((0,0,1))+e+Vector((math.cos(a),math.sin(a),0))*.12).normalized(); sequin((r*math.cos(a),r*math.sin(a),zfoot(r)+.00012+rad*e.length*.8),n,rad,RD.random()*6,RD.uniform(0,14))
    for d,z,rad in((31,.108,.0026),(8,.1265,.0026),(-24,.0985,.0020),(140,.119,.0026)):
        p,n=gsurf(math.radians(d),z); n=(n+Vector((0,0,RD.uniform(-.12,.12)))).normalized(); sequin(p+n*.00026,n,rad,RD.random()*6,0)
    for x,y in((.041,.014),(.036,-.022),(.052,-.006),(-.012,.043)): sequin((x,y,.0003),(RD.uniform(-.06,.06),RD.uniform(-.06,.06),1),.0026,RD.random()*6,0)
    V,F=join(L_); mk('MARK_sequins',V,F,mSeq,c)

    c=coll('MARK_CHAIN'); pth=[]; rstem=lambda z:float(np.interp(z,Op[:60,1],Op[:60,0]))
    for i in range(2600):
        u=i/2599; a=math.radians(200)+u*math.radians(1130); r=.0066+.0165*u**.75+.0011*math.sin(a*1.7+1)*u; lo=max(0,1-u*2.6); z=zfoot(r)+.00062+.0075*lo**2; r=max(r,rstem(z)+.0008); pth.append((r*math.cos(a),r*math.sin(a),z))
    e=Vector(pth[-1]); rl_=e.xy.length; dr=Vector((e.x,e.y,0))/rl_; tg=Vector((-dr.y,dr.x,0))
    for i in range(1,700):
        u=i/699; q=dr*(rl_+.024*(u*u*(3-2*u)))+tg*(.034*u+.004*math.sin(u*5)); r=q.length; pth.append((q.x,q.y,zfoot(r)+.00062 if r<.0312 else max(.00085,.0027-.0022*float(st(r,.0312,.0352)))))
    Pn=np.array(pth); Pn=np.stack([np.convolve(np.pad(Pn[:,i],12,'edge'),np.ones(25)/25,'valid') for i in range(3)],1); SS=np.r_[0,np.cumsum(np.linalg.norm(np.diff(Pn,axis=0),axis=1))]
    onp=lambda s_:Vector([float(np.interp(s_,SS,Pn[:,i])) for i in range(3)]); links=[];stones=[];pitch=.00118; n=int(SS[-1]/pitch)
    def link(p,t,roll):
        s_=Vector((0,0,1)).cross(t).normalized(); up_=t.cross(s_); s2=s_*math.cos(roll)+up_*math.sin(roll); b_=t.cross(s2); V=[]
        for k in range(14):
            a=2*math.pi*k/14; c0=p+t*(.00090*math.cos(a))+s2*(.00054*math.sin(a)); o_=(t*(math.cos(a)*.6)+s2*math.sin(a)).normalized(); V+=[tuple(c0+(o_*math.cos(b)+b_*math.sin(b))*.00017) for b in(2*math.pi*j/6 for j in range(6))]
        links.append((V,[(k*6+j,k*6+(j+1)%6,((k+1)%14)*6+(j+1)%6,((k+1)%14)*6+j) for k in range(14) for j in range(6)]))
    def brill(p,R_):
        q=Vector((RD.uniform(-.3,.3),RD.uniform(-.3,.3),1)).normalized().to_track_quat('Z','Y').to_matrix(); V=[]; idx=[]
        for r,h,o_,k in((.56,.32,0,8),(.80,.20,math.pi/8,8),(1.,.03,0,16),(1.,-.03,0,16),(0,-.86,0,1)): idx.append(list(range(len(V),len(V)+k))); V+=[tuple(p+q@Vector((r*R_*math.cos(o_+2*math.pi*j/k),r*R_*math.sin(o_+2*math.pi*j/k),h*R_))) for j in range(k)]
        a,b,c_,d,e=idx; F=[tuple(a)]
        for j in range(8): k=(j+1)%8; g=c_[(2*j+2)%16]; F+=[(a[j],b[j],a[k]),(b[j],c_[2*j+1],g),(b[j],c_[2*j],c_[2*j+1]),(a[k],b[j],g),(b[k],a[k],g)]
        F+=[(c_[j],d[j],d[(j+1)%16],c_[(j+1)%16]) for j in range(16)]+[(d[j],e[0],d[(j+1)%16]) for j in range(16)]; stones.append((V,F)); V=[];ks=20
        for r,h in((1.02,.02),(1.16,.10),(1.20,-.12),(1.0,-.62),(.55,-.80),(.40,-.62),(.86,-.30),(1.0,-.08)): V+=[tuple(p+q@Vector((r*R_*math.cos(2*math.pi*j/ks),r*R_*math.sin(2*math.pi*j/ks),h*R_))) for j in range(ks)]
        links.append((V,grid(8,ks).tolist()+[(7*ks+j,7*ks+(j+1)%ks,(j+1)%ks,j) for j in range(ks)]))
    i=0
    while i<n:
        p=onp(i*pitch); t=(onp(i*pitch+.0004)-onp(i*pitch-.0004)).normalized()
        if i%8==5: brill(onp((i+.35)*pitch)+Vector((0,0,.00045)),.00105); i+=2; continue
        link(p,t,(math.pi/4 if i%2 else -math.pi/4)+RD.uniform(-.25,.25)); i+=1
    brill(onp(SS[-1])+Vector((0,0,.0015)),.0025)
    m=M('CH_白金'); mPt=m.done(m.pbr(Base_Color=(.80,.79,.77,1),Metallic=1.,Roughness=m.ramp(m.noise(700,2),.3,.7,.10,.24))); m,a=clear('CH_钻',2.417); mDia=m.done(m.seethru(m.pbr(**a),(.9,.9,.9)))
    V,F=join(links); mk('MARK_chain',V,F,mPt,c); V,F=join(stones); mk('MARK_diamonds',V,F,mDia,c,smooth=False)

    cB=coll('BOTTLE'); Rb=.0442
    oB=[(.0290,.0030),(.0330,.0004),(.0365,0.),(.0405,.0012),(.0432,.0045),(.0441,.0100),(.0442,.020),(.0442,.050),(.0442,.095),(.0441,.135),(.0434,.157),(.0410,.178),(.0368,.198),(.0310,.218),(.0246,.237),(.0194,.254),(.0164,.269),(.0150,.283),(.0147,.2945)]
    ring_=[(.0147,.2945),(.0152,.2956),(.0163,.2966),(.0167,.2985),(.0165,.3010),(.0156,.3022),(.0149,.3034),(.0148,.3060),(.0149,.3100),(.0150,.3130),(.0145,.3147),(.0132,.3154),(.0116,.3150),(.0104,.3140),(.0092,.3120)]
    iB=[(.0092,.3120),(.0088,.300),(.0092,.280),(.0112,.264),(.0145,.250),(.0198,.233),(.0262,.215),(.0320,.196),(.0360,.177),(.0384,.158),(.0393,.135),(.0395,.095),(.0394,.050),(.0390,.022),(.0372,.0135),(.0330,.0110),(.0285,.0140),(.0200,.0290),(.0110,.0395),(0,.0425)]
    pu=[(0,.0345),(.0060,.0335),(.0130,.0275),(.0210,.0165),(.0290,.0030)]
    PB=np.vstack([spline(pu,24)[:-1],pick(smooth(spline(oB,300),4),110)[:-1],spline(ring_,42)[:-1],pick(smooth(spline(iB,300),4),110)]); PB[0,0]=PB[-1,0]=0; PB[:,1]-=PB[:,1].min()
    def dB(V): x,y,z=np.array(V,float).T; t=np.arctan2(y,x); q=1+.0022*np.cos(2*t+1)*st(z,.01,.05)+.0010*np.sin(4*t+z*30)+.0006*np.sin(7*t-z*70); return np.stack([x*q+.0006*st(z,.2,.31),y*q,z],1)
    V,F,row,ang=lathe(PB,160,dB); seam=np.exp(-(((ang+.5+math.pi/2)%math.pi-math.pi/2)*np.hypot(V[:,0],V[:,1])/.0011)**2)*(row>23)*(row<172)*st(V[:,2],.012,.02); V[:,0]+=np.cos(ang)*seam*.00016; V[:,1]+=np.sin(ang)*seam*.00016
    m,a=clear('CH_瓶玻璃',1.52); a['Normal']=m.bump(m.noise(24,3),.00035); scuf=m.f('MULTIPLY',m.ramp(m.noise(60,6,.7),.56,.72),m.ramp(m.n('SeparateXYZ',{0:m.obj()}).outputs[2],.010,.002,.05,.8)); a['Roughness']=m.f('ADD',m.f('MULTIPLY',m.ramp(m.noise(14,6,.65,1.4),.45,.72),.10),m.f('MULTIPLY',scuf,.4))
    mBot=m.done(m.seethru(m.pbr(**a),(.95,.97,.93)),absorb(m,(340,150,520))); mk('BOTTLE_glass',V,F,mBot,cB)
    zB,rB=PB[23:131,1],PB[23:131,0]; k=np.argmin(zB); zB,rB=zB[k:],rB[k:]; rbo=lambda z:np.interp(z,zB,rB)

    nu,nv=230,160; lw_,lh_=.108,.0805; z0=.046; V=[];U=[]; ct,st_=math.cos(math.radians(-1.6)),math.sin(math.radians(-1.6))
    for j in range(nv):
        for i in range(nu):
            u,v=i/(nu-1),j/(nv-1); x=(u-.5)*lw_; y=(v-.5)*lh_; x2=x*ct-y*st_; y2=x*st_+y*ct; q=Vector((u*3.1,v*1.5,3.3)); n1=mn.noise(Vector((u*9+1.2*mn.noise(q*1.3),v*2.6,1))); n2=mn.noise(Vector((u*21,v*8+2*mn.noise(q*2),5))); n3=mn.noise(Vector((u*4,v*17,9)))
            wetk=.35+.65*float(st(1-v+.15*mn.noise(q),.35,.65)); off=.00012+wetk*(.00110*max(0,n1-.02)**1.15+.0004*max(0,n2)+.0009*max(0,.12-abs(n3)))
            pe=max(0,(u-.86)/.14)*max(0,(.20-v)/.20); off+=.0085*pe**1.35+.0035*max(0,(.05-u)/.05)*max(0,(v-.80)/.2); r=float(rbo(z0+lh_/2+y2))+off; t=x2/Rb; V.append((r*math.cos(t),r*math.sin(t),z0+lh_/2+y2-.0012*pe)); U.append((u,v))
    bad=lambda u,v:(1-u)*.9+(1-v)*1.2<.055+.02*mn.noise(Vector((u*30,v*30,2))) or min(u,1-u,v,1-v)<.0025+.0022*mn.noise(Vector((u*70,v*70,1)))
    F=[q for q in grid(nv,nu,False).tolist() if not bad(*U[q[0]])]
    m=M('CH_酒标'); t=m.image('ch_label.jpg'); we=m.image('ch_wet.png').outputs[0]; mLab=m.done(m.mixs(.10,m.pbr(Base_Color=t.outputs[0],Roughness=m.f('SUBTRACT',.68,m.f('MULTIPLY',we,.36)),Specular_IOR_Level=.4,Normal=m.bump(m.noise(2600,3),.00004,.7)),m.n('BsdfTranslucent',{0:t.outputs[0]}).outputs[0]))
    o=mk('BOTTLE_label',dB(V),F,mLab,cB,uv=U,recalc=False); md=o.modifiers.new('厚','SOLIDIFY'); md.thickness=.00010; md.offset=1

    m=M('CH_锡箔'); inn=m.n('NewGeometry').outputs['Backfacing']; col=m.mix(m.ramp(m.noise(90,5,.6),.40,.72),(.42,.30,.11,1),(.27,.185,.065,1)); mFoil=m.done(m.pbr(Base_Color=m.mix(inn,col,(.62,.61,.58,1)),Metallic=1.,Roughness=m.ramp(m.noise(330,4,.6),.3,.72,.24,.50),Normal=m.bump(m.noise(520,4,.65,.8),.00022)))
    N=lambda x,y,z:mn.noise(Vector((x,y,z))); nu,nv=430,54; V=[]
    for j in range(nv):
        for i in range(nu):
            t=2*math.pi*i/nu; c1,s1=math.cos(t),math.sin(t); v=j/(nv-1); top=.2835+.0060*N(c1*1.6,s1*1.6,3)+.0042*N(c1*6,s1*6,8)+.0016*N(c1*23,s1*23,1)+.0062*max(0,math.cos(t-2.2))**5; low=.2215+.0012*c1+.0003*N(c1*9,s1*9,5); z=low+(top-low)*v; fl_=max(0,(v-.84)/.16); pl=max(0,N(c1*3.2,s1*3.2,11)+.12)
            r=float(rbo(z))+.00022+.00095*abs(N(c1*7,s1*7,z*98))+.00055*max(0,N(c1*22,s1*22,z*45))+.0007*max(0,N(c1*3,s1*3,z*40))+.00012*N(c1*35,s1*35,z*490)+fl_**1.6*(.0009+.0040*pl); V.append((r*c1,r*s1,z-fl_**2*.0012*pl))
    o=mk('BOTTLE_foil',dB(V),grid(nv,nu).tolist(),mFoil,cB,recalc=False); md=o.modifiers.new('厚','SOLIDIFY'); md.thickness=.00005; md.offset=1
    V=[];nu,nv=90,26
    for j in range(nv):
        for i in range(nu): u,v=i/(nu-1),j/(nv-1); t=-.5+1.25*u; hh=.0062*max(0,math.sin(math.pi*min(1,u*.98+.01)))**.5*(.75+.5*N(u*8,2,1))+.0004; z=.2944-hh*v+.0009*N(u*13,v*2,3); r=float(rbo(z))+.0003+.0006*abs(N(u*16,v*5,4))+.0030*v**1.6*max(0,N(u*4,0,7)+.4); V.append((r*math.cos(t),r*math.sin(t),z))
    o=mk('BOTTLE_foilbit',dB(V),grid(nv,nu,False).tolist(),mFoil,cB,recalc=False); md=o.modifiers.new('厚','SOLIDIFY'); md.thickness=.00005; md.offset=1
    def bsurf(u,z): q=dB([(rbo(z)*math.cos(u),rbo(z)*math.sin(u),z)])[0]; s_=(rbo(z+.001)-rbo(z-.001))/.002; return Vector(q),Vector((math.cos(u),math.sin(u),-s_)).normalized()
    it=[]
    for i in range(1500):
        z=rg.uniform(.012,.215); u=rg.uniform(0,2*math.pi); du=(u+math.pi)%(2*math.pi)-math.pi
        if abs(du)<lw_/2/Rb+.05 and .042<z<.131: continue
        if N(math.cos(u)*1.7,math.sin(u)*1.7,z*22)<rg.uniform(-.5,.3): continue
        q=rg.uniform(); a=rg.uniform(.0002,.0006) if q<.70 else rg.uniform(.0007,.0014) if q<.95 else rg.uniform(.0016,.0026); it.append((u,z,a,1+rg.uniform(0,.4)+(rg.uniform(.6,2.2) if a>.0016 and rg.uniform()<.5 else 0),i))
    beads('BOTTLE_dew',bsurf,it,mDew,cB,lod=1.8)

    cU=coll('BUCKET'); T_=.0013
    oU=[(.0610,.0006),(.0625,.0002),(.0640,.0010),(.0642,.0030),(.0628,.0052),(.0618,.0080),(.0632,.0105),(.0685,.0135),(.0745,.0200),(.0790,.0300),(.0830,.0480),(.0868,.0750),(.0900,.1050),(.0930,.1350),(.0958,.1620),(.0982,.1800),(.1002,.1920),(.1020,.1985)]
    A_=pick(smooth(spline(oU,300),3),150); T2=np.gradient(A_,axis=0); T2/=np.linalg.norm(T2,axis=1)[:,None]; B_=A_+np.stack([-T2[:,1],T2[:,0]],1)*T_; B_=B_[B_[:,1]>.0165][::-1]; ru0=A_.copy()
    A_[:,0]-=.00055*(np.exp(-((A_[:,1]-.1700)/.0009)**2)+np.exp(-((A_[:,1]-.1735)/.0009)**2)+np.exp(-((A_[:,1]-.0285)/.0009)**2))
    rimU=[(.1032+.0042*math.sin(t),.2005+.0042*(1-math.cos(t))*.62) for t in np.linspace(.15,2.75,22)]; PU=np.vstack([[(0,.0120),(.040,.0118),(.0585,.0105),(.0600,.0040)],A_,rimU,[(.1026,.2046),(.1012,.2030)],B_,[(.060,.0152),(.030,.0152),(0,.0153)]]); PU[:,1]-=PU[:,1].min(); nR0=4+len(A_); nR1=nR0+len(rimU)
    DN=[(.6,.100,.0026,.021),(2.35,.062,.0022,.015),(-1.9,.110,.0020,.014),(-.55,.045,.0015,.011),(3.6,.128,.0032,.026),(1.45,.095,.0014,.007),(-1.15,.090,.0016,.006),(.15,.155,.0012,.005)]
    def dU(V):
        V=np.array(V,float); x,y,z=V.T; t=np.arctan2(y,x); r=np.hypot(x,y); d_=np.zeros(len(V))
        for a,zc,dp,wd in DN: s_=((t-a+math.pi)%(2*math.pi)-math.pi)*.09; q=(s_**2*.8+(z-zc)**2)/wd**2; d_-=dp*(np.exp(-q)*1.12-.12*np.exp(-q*.35))
        d_+=.0010*np.cos(2*t+.4)*st(z,.05,.2)+.0005*np.cos(3*t+2)*st(z,.05,.2)+.00012*np.sin(11*t+z*130)*np.sin(7*t-z*95); d_*=st(r,.055,.068); k=(r+d_)/np.maximum(r,1e-6); return np.stack([x*k,y*k,z+.0007*np.cos(t+2)*st(z,.15,.205)],1)
    V,F,row,ang=lathe(PU,240); bead_=.00065*np.abs(np.cos(ang*30))**.6*((row>=nR0+3)&(row<nR1-3)); V[:,0]+=np.cos(ang)*bead_; V[:,1]+=np.sin(ang)*bead_; V=dU(V); WL=.148; ins=(row>=nR1).astype(float)
    def silver(name,uvd=True):
        m=M(name)
        if uvd: t=m.image('ch_silver.jpg')
        else: t=m.n('TexImage',{0:m.n('Mapping',{0:m.obj(),3:(3,3,3)}).outputs[0]},image=IM['ch_silver.jpg'],projection='BOX',projection_blend=.3)
        s_=m.sep(t.outputs[0]); crev=m.ramp(m.n('AmbientOcclusion',{'Distance':.007},samples=4,only_local=True).outputs[1],.88,.45); tn=m.f('ADD',m.f('MULTIPLY',m.ramp(s_[1],.50,1.),.20),m.f('MULTIPLY',crev,.60),clamp=True); tn=m.f('ADD',tn,m.f('MULTIPLY',m.attr('dark'),m.f('ADD',.35,m.f('MULTIPLY',s_[1],.75))),clamp=True)
        c2=m.mix(m.ramp(tn,.50,1.),m.mix(m.ramp(tn,.0,.55),(.86,.835,.79,1),(.52,.43,.31,1)),(.085,.070,.060,1)); fb=m.f('MULTIPLY',m.attr('fog'),m.f('MULTIPLY',m.ramp(m.noise(55,5,.6),.32,.62,.25,1.),m.f('SUBTRACT',1.,m.f('MULTIPLY',s_[2],.92))),clamp=True)
        ro=m.f('ADD',m.f('ADD',.085,m.f('MULTIPLY',tn,.36)),m.f('MULTIPLY',m.ramp(m.noise(19,6,.65,1.8),.42,.72),.09)); ro=m.f('ADD',ro,m.f('MULTIPLY',s_[0],.16)); ro=m.f('ADD',ro,m.f('MULTIPLY',fb,.22),clamp=True)
        return m.done(m.pbr(Base_Color=m.mix(m.f('MULTIPLY',fb,.22),c2,(.62,.62,.62,1)),Metallic=1.,Roughness=ro,Normal=m.bump(s_[0],-.00005,1.,m.bump(m.noise(120,3),.00010))))
    mSil=silver('CH_旧银'); mSilB=silver('CH_旧银件',False); hd=np.minimum(np.linalg.norm(V-[.0966,0,.168],axis=1),np.linalg.norm(V-[-.0966,0,.168],axis=1)); mk('BUCKET_silver',V,F,mSil,cU,dict(dark=np.exp(-(hd/.017)**2)*.85*(1-ins),fog=(1-ins)*st(V[:,2],WL+.012,WL-.012)*st(V[:,2],.012,.03)),np.stack([ang/(2*math.pi),V[:,2]/.3+ins*.5],1))
    ruo=lambda z:np.interp(z,ru0[20:,1],ru0[20:,0]); rui=lambda z:ruo(z)-T_
    for sgn in(0,math.pi):
        p=Vector((float(ruo(.168))+.0004,0,.168)); v,f_,_,_=lathe([(0,.0062),(.0040,.0058),(.0068,.0042),(.0085,.0030),(.0105,.0026),(.0120,.0010),(.0122,-.0030)],48); w=1+.05*np.cos(np.arctan2(v[:,1],v[:,0])*8)*st(np.hypot(v[:,0],v[:,1]),.007,.011); v[:,:2]*=w[:,None]; L_=[(np.stack([v[:,2]+p.x-.0012,v[:,0],v[:,1]*1.25+p.z],1),f_)]
        L_.append(tube([(p.x+.0035+.0062*math.sin(a),0,p.z+.0008+.0055*math.cos(a)) for a in np.linspace(-.1,math.pi+.1,18)],.0021,12)); hr=.0265; sw_=.12 if sgn else -.07; ln=.165 if sgn else .115; q=[]
        for a in np.linspace(0,2*math.pi,97): y,z_=hr*math.sin(a),-hr+hr*math.cos(a); z2=z_*math.cos(ln); q.append((p.x+.0083-z_*math.sin(ln)*.4,y*math.cos(sw_)-z2*math.sin(sw_),p.z+.0002+z2*math.cos(sw_)+y*math.sin(sw_)))
        L_.append(tube(q,.0023+.0009*np.abs(np.sin(np.linspace(0,math.pi,97))),14,False)); V,F=join(L_); c1,s1=math.cos(sgn),math.sin(sgn); mk('BUCKET_handle_%s'%('B' if sgn else 'A'),np.stack([V[:,0]*c1-V[:,1]*s1,V[:,0]*s1+V[:,1]*c1,V[:,2]],1),F,mSilB,cU,dict(dark=.6*np.exp(-((V[:,0]-p.x-.004)/.005)**2)*st(V[:,2],.150,.160)))

    NI=34; Rw=float(rui(WL)); X=np.c_[rg.uniform(-.06,.06,NI),rg.uniform(-.06,.06,NI),rg.uniform(WL-.03,WL+.035,NI)]; hs=rg.uniform(.0105,.0150,NI)
    for _ in range(900):
        X[:,2]+=.03*(WL-.004+.012*np.exp(-((X[:,0]-.02)**2+(X[:,1]+.02)**2)/.0016)-X[:,2]); d=X[:,None]-X[None]; l=np.linalg.norm(d,axis=2)+np.eye(NI); ov=np.clip((hs[:,None]+hs[None])*1.16-l,0,1)*(1-np.eye(NI)); X+=(d/l[...,None]*ov[...,None]*.28).sum(1); r=np.hypot(X[:,0],X[:,1]); k=np.minimum(1,(rui(np.clip(X[:,2],.02,.19))-hs*1.22-.002)/np.maximum(r,1e-6)); X[:,0]*=k; X[:,1]*=k
    ice=[];core=[];trees=[]; bm=bmesh.new(); bmesh.ops.create_cube(bm,size=2); bmesh.ops.subdivide_edges(bm,edges=bm.edges[:],cuts=11,use_grid_fill=True); cv=np.array([v.co[:] for v in bm.verts]); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.verts.index_update(); cf=[[v.index for v in f_.verts] for f_ in bm.faces]; bm.free(); un=cv/np.linalg.norm(cv,axis=1)[:,None]; bm=bmesh.new(); bmesh.ops.create_icosphere(bm,subdivisions=3,radius=1); u2=np.array([v.co[:] for v in bm.verts]); cf2=[[v.index for v in f_.verts] for f_ in bm.faces]; bm.free()
    for i in range(NI):
        ex=rg.uniform(3.2,6.); r=(np.abs(un)**ex).sum(1)**(-1/ex); E=np.array(Euler(rg.uniform(-.5,.5,3)*np.array([1,1,6])).to_matrix()); asp=np.array([rg.uniform(.85,1.12),rg.uniform(.85,1.12),rg.uniform(.68,.98)]); s_=rg.uniform(0,90); nz=np.array([N(q[0]*1.5+s_,q[1]*1.5,q[2]*1.5)*.13+N(q[0]*3.6,q[1]*3.6+s_,q[2]*3.6)*.045 for q in un]); v=un*(r*(1+nz))[:,None]*asp; v[:,2]-=np.exp(-((v[:,0]**2+v[:,1]**2)/.20))*(v[:,2]>0)*rg.uniform(.05,.32); v=v@E.T*hs[i]+X[i]; ice.append((v,cf)); trees.append(BVHTree.FromPolygons(v.tolist(),cf))
        w=u2*(.42+.30*np.array([N(q[0]*2.4+9,q[1]*2.4+s_,q[2]*2.4) for q in u2]))[:,None]*asp*np.array([1,1,.8]); core.append((w@E.T*hs[i]+X[i],cf2))
    V,F=join(ice); m=M('CH_冰'); p=m.pbr(Base_Color=(.985,.993,1,1),Transmission_Weight=1.,IOR=m.f('SUBTRACT',1.31,m.f('MULTIPLY',m.attr('sub'),.29)),Roughness=m.ramp(m.noise(40,5),.45,.75,.0,.10),Normal=m.bump(m.noise(110,3,.5),.00045)); mIce=m.done(m.seethru(p,(.95,.97,.99),(.7,.75,.8))); mk('BUCKET_ice',V,F,mIce,cU,dict(sub=st(V[:,2],WL+.0006,WL-.0002)))
    V,F=join(core); m=M('CH_冰心'); ok=m.f('MULTIPLY',m.f('SUBTRACT',1.,m.n('LayerWeight',{0:.5}).outputs['Facing']),m.ramp(m.noise(230,5,.7,.5),.44,.68,.0,.42)); s1=m.n('AddShader',{0:m.n('BsdfDiffuse',{0:(.42,.44,.46,1)}).outputs[0],1:m.n('BsdfTranslucent',{0:(.42,.44,.46,1)}).outputs[0]}).outputs[0]; mk('BUCKET_icecore',V,F,m.done(m.mixs(ok,m.clear(),s1)),cU)
    n=230; ax=np.linspace(-Rw-.001,Rw+.001,n); xx,yy=np.meshgrid(ax,ax); rr2=np.hypot(xx,yy); sd=np.full(xx.shape,1.)
    for i,t in enumerate(trees):
        for a,b in np.argwhere(np.hypot(xx-X[i,0],yy-X[i,1])<hs[i]*1.9): p=Vector((xx[a,b],yy[a,b],WL)); q,nr,_,dd=t.find_nearest(p); sd[a,b]=min(sd[a,b],-dd if (p-q).dot(nr)<0 else dd)
    hh=WL+.0011*np.exp(-np.clip(sd,0,1)/.0022)+.0013*np.exp(-np.clip(Rw-rr2,0,1)/.0022)+.00012*np.sin(xx*210+yy*90)*np.sin(yy*170); bad_=(sd<-.0006).ravel(); keep=np.array([q for q in grid(n,n,False).tolist() if not bad_[q].any() and rr2.ravel()[q].min()<Rw+.0007]); V=np.c_[xx.ravel(),yy.ravel(),hh.ravel()]; us=np.unique(keep); rm=-np.ones(len(V),int); rm[us]=np.arange(len(us))
    m,a=clear('CH_桶里的水',1.333); mWat=m.done(m.seethru(m.pbr(**a),(.97,.98,.98),(.8,.8,.8))); o=mk('BUCKET_water',V[us],rm[keep].tolist(),mWat,cU,recalc=False)
    if o.data.polygons[0].normal.z<0: o.data.flip_normals()
    def usurf(u,z): e1=.0012; q,a,b=dU([(ruo(z)*math.cos(u),ruo(z)*math.sin(u),z),(ruo(z)*math.cos(u+.01),ruo(z)*math.sin(u+.01),z),(ruo(z+e1)*math.cos(u),ruo(z+e1)*math.sin(u),z+e1)]); return Vector(q),Vector(a-q).cross(Vector(b-q)).normalized()
    it=[]
    for i in range(2700):
        z=.022+(WL+.022-.022)*rg.beta(1.3,1.1); u=rg.uniform(0,2*math.pi)
        if z>WL and rg.uniform()<(z-WL)/.022: continue
        if min(u,2*math.pi-u,abs(u-math.pi))<.17 and z>.108: continue
        if N(math.cos(u)*2.4,math.sin(u)*2.4,z*26)<rg.uniform(-.7,.2): continue
        q=rg.uniform(); a=rg.uniform(.00028,.0008) if q<.72 else rg.uniform(.0009,.0017) if q<.96 else rg.uniform(.0019,.0029); it.append((u,z,a,1+rg.uniform(0,.35)+(rg.uniform(.6,2.4) if a>.0019 and rg.uniform()<.6 else 0),i))
    for i in range(26):
        u=rg.uniform(0,2*math.pi); z=rg.uniform(.05,.12); zt=min(WL,z+rg.uniform(.02,.07)); it.append((u,z,rg.uniform(.0018,.0026),rg.uniform(2.2,3.4),7000+i)); q=z+.010
        while q<zt: a=rg.uniform(.0005,.0011); it.append((u+rg.normal(0,.004),q,a,rg.uniform(1.2,2.4),8000+int(q*1e5))); q+=rg.uniform(.003,.009)
    beads('BUCKET_dew',usurf,it,mDew,cU,lod=3.)

    cK=coll('CORKBITS')
    PC=smooth(spline([(.0001,0.),(.0110,.0001),(.0142,.0006),(.0151,.0022),(.0152,.0060),(.0142,.0130),(.0126,.0200),(.0119,.0245),(.0126,.0285),(.0148,.0325),(.0168,.0360),(.0174,.0400),(.0168,.0445),(.0150,.0475),(.0110,.0486),(.0001,.0488)],150),2); PC[0,0]=PC[-1,0]=0; V,F,row,ang=lathe(PC,120); z=V[:,2].copy()
    nz=np.array([mn.noise(Vector(p*230))*.00022+mn.noise(Vector(p*90))*.00030-max(0,mn.noise(Vector(p*340)+Vector((5,0,0)))-.42)*.0030 for p in V]); r=np.hypot(V[:,0],V[:,1]); k=1+nz/np.maximum(r,.004)+.010*np.cos(2*ang+1)-.0008/np.maximum(r,.004)*np.exp(-((((ang+.2)%(math.pi/2))-math.pi/4)*.017/.0011)**2)*st(z,.034,.040); V[:,0]*=k; V[:,1]*=k; V[:,0]+=.0018*(z/.049)**2
    m=M('CH_软木'); ob=m.obj(); cd=m.sep(m.n('TexVoronoi',{'Vector':ob,'Scale':520.}).outputs['Color'])[0]; ed=m.ramp(m.n('TexVoronoi',{'Vector':ob,'Scale':520.},feature='DISTANCE_TO_EDGE').outputs[0],.02,.12); zz_=m.attr('zz'); disc=m.ramp(zz_,.0105,.0100); lam=m.ramp(m.f('ABSOLUTE',m.f('SUBTRACT',zz_,.0053)),.00012,.00028)
    base=m.mix(cd,(.42,.265,.135,1),(.60,.42,.245,1)); base=m.mix(m.ramp(cd,.86,.9),base,(.22,.12,.055,1)); base=m.mix(m.f('MULTIPLY',m.f('SUBTRACT',1.,ed),.65),base,(.25,.15,.075,1)); nat=m.mix(m.ramp(m.noise(260,5,.6,0,ob,(1,1,.25)),.50,.66),(.60,.42,.245,1),(.26,.15,.07,1)); base=m.mix(disc,base,nat); base=m.mix(m.f('MULTIPLY',m.f('SUBTRACT',1.,lam),disc),base,(.18,.10,.05,1)); wet_=m.ramp(zz_,.024,.002); base=m.mix(m.f('MULTIPLY',wet_,.55),base,(.20,.105,.045,1))
    mCork=m.done(m.pbr(Base_Color=base,Roughness=m.f('SUBTRACT',.82,m.f('MULTIPLY',wet_,.30)),Specular_IOR_Level=.35,Normal=m.bump(m.f('ADD',m.f('MULTIPLY',ed,.5),m.f('MULTIPLY',m.noise(1600,3),.6)),.00018))); cork=mk('CORK_cork',V,F,mCork,cK,dict(zz=z))
    def rest(obs,eul,xy,z=0.):
        R_=np.array(Euler(eul).to_matrix()); vs=[np.array([q.co[:] for q in o.data.vertices])@R_.T for o in obs]; a=np.vstack(vs); sh=np.array([(a[:,0].max()+a[:,0].min())/2-xy[0],(a[:,1].max()+a[:,1].min())/2-xy[1],a[:,2].min()-z])
        for o,v in zip(obs,vs): o.data.vertices.foreach_set('co',(v-sh).ravel()); o.data.update()
    rest([cork],(math.radians(92.5),math.radians(6),math.radians(38)),(.052,-.030))

    L_=[]; wr=.00042
    def warp(P): P=np.array(P,float); z=P[:,2]; k=st(z,.022,0.); P[:,0]+=k*(.0030+.0018*np.sin(np.arctan2(P[:,1],P[:,0])*2+1)); P[:,1]+=k*.0012*np.sin(P[:,0]*220); P[:,0]*=1+.10*k; return P
    t=np.linspace(0,2*math.pi*.985,420)
    for ph in(0,math.pi): q=.0162+.00045*np.cos(t*26+ph); L_.append(tube(warp(np.c_[q*np.cos(t),q*np.sin(t),.00045*np.sin(t*26+ph)+.0006]),wr,8))
    for q in range(4):
        a=q*math.pi/2+.25; s_=np.linspace(0,1,120); rc=np.where(s_<.86,.0163-.0008*np.sin(s_*3),.0163-.0008*math.sin(2.58)-(s_-.86)/.14*.0045)
        for ph in(0,math.pi): tw=np.where(s_<.42,.00042,.00042+.0022*np.sin(np.clip((s_-.42)/.58,0,1)*math.pi/2)); aa_=a+tw*np.cos(np.minimum(s_,.42)*46+ph)/.0163; L_.append(tube(warp(np.c_[rc*np.cos(aa_),rc*np.sin(aa_),.0008+.0262*s_]),wr,8))
    s_=np.linspace(0,1,260)
    for ph in(0,math.pi): b=s_*2*math.pi*5; L_.append(tube(np.c_[.0195+.017*s_,.00042*np.cos(b+ph)*(1-s_)+.0032*np.sin(s_*math.pi)*(1 if ph else -1)*st(s_,.3,.6),.0008+.00042*np.sin(b+ph)*(1-s_)+.006*s_**2],wr,8))
    V,F=join(L_); m=M('CH_铁丝'); cg=mk('CORK_cage',V,F,m.done(m.pbr(Base_Color=m.mix(m.ramp(m.noise(380,4),.5,.72),(.50,.49,.47,1),(.20,.15,.11,1)),Metallic=1.,Roughness=m.ramp(m.noise(500,3),.3,.7,.24,.46))),cK)
    pl=spline([(0,.0285),(.004,.0286),(.0085,.0282),(.0108,.0276),(.0122,.0262),(.0128,.0248),(.0131,.0244),(.0129,.0242),(.0124,.0246),(.0119,.0258),(.0105,.0273),(.0083,.0279),(.004,.0283),(0,.0282)],70); pl[0,0]=pl[-1,0]=0; v,f_,rw,an=lathe(pl,144); r=np.hypot(v[:,0],v[:,1]); v[:,2]+=.00022*np.cos(an*4+1)*st(r,.006,.012)-.0012*np.exp(-((v[:,0]-.004)**2+(v[:,1]+.003)**2)/.000012)+.00018*np.exp(-((r-.0068)/.0003)**2)
    m=M('CH_铁皮盖'); sc1=m.sep(m.image('ch_silver.jpg',m.n('Mapping',{0:m.obj(),3:(9,9,9)}).outputs[0]).outputs[0])[0]; cp=mk('CORK_cap',v,f_,m.done(m.pbr(Base_Color=m.mix(m.ramp(sc1,.25,.7),(.10,.018,.022,1),(.46,.40,.30,1)),Metallic=.75,Roughness=m.ramp(m.noise(240,4),.3,.7,.24,.42),Normal=m.bump(sc1,-.00006))),cK)
    rest([cg,cp],(math.radians(-113),math.radians(8),math.radians(-28)),(.098,.028))
    for q,(sx,sy,x,y,rz) in enumerate(((.034,.020,.020,.038,.4),(.022,.013,.085,-.062,1.9),(.015,.009,.013,-.066,.9),(.026,.007,.126,-.020,-.6),(.008,.006,.060,.014,.2))):
        nu,nv=64,44; V=[]
        for j in range(nv):
            for i in range(nu):
                u,v=i/(nu-1)-.5,j/(nv-1)-.5; X_=u*sx*(1+.35*N(v*5,q*7,1)+.10*N(v*23,q*7,2)); Y_=v*sy*(1+.4*N(u*5,q*5,3)+.12*N(u*26,q*5,4)); a,b,c1=X_*95,Y_*95,q*3.7; fd=abs(N(a,b,c1))*.55+abs(N(a*2.1+4,b*2.1+1,c1))*.28+abs(N(a*4.7,b*4.7,c1))*.12; curl=(abs(u)*2)**3*.35*(1 if q%2 else .6)+(max(0,v)*2)**3*.30; V.append((X_*(1-.10*fd)*(1-.12*curl),Y_*(1-.1*fd),min(sx,.022)*(.62*fd+curl*.55)))
        o=mk('CORK_foil%d'%q,V,grid(nv,nu,False).tolist(),mFoil,cK,recalc=False); rest([o],(0,0,rz),(x,y),.00015); md=o.modifiers.new('厚','SOLIDIFY'); md.thickness=.00005

    n=84; S0=.30; ax=np.linspace(-S0/2,S0/2,n); xx,yy=np.meshgrid(ax,ax); V=np.c_[xx.ravel()*.985,yy.ravel()*.985,[.262+.012*N(x*14,y*14,.7)+.05*(x+.4*y) for x,y in zip(xx.ravel(),yy.ravel())]]
    nap=mk('CORK_napkin',V,grid(n,n,False).tolist(),None,cK,uv=np.c_[xx.ravel()/S0+.5,yy.ravel()/S0+.5])
    q=os.environ.get('CH_NAP'); v=np.load(q) if q else napkin_sim(sc,nap,mk,lathe,N)
    nap.data.vertices.foreach_set('co',v.ravel()); nap.data.update()
    m=M('CH_湿亚麻'); uvn=m.uv(); t=m.image('ch_linen.jpg',m.n('Mapping',{0:uvn,3:(13.,13.,1)}).outputs[0]).outputs[0]; q=m.n('SeparateXYZ',{0:uvn}).outputs; ed1=m.f('MINIMUM',m.f('MINIMUM',q[0],m.f('SUBTRACT',1.,q[0])),m.f('MINIMUM',q[1],m.f('SUBTRACT',1.,q[1]))); hem=m.ramp(m.f('ABSOLUTE',m.f('SUBTRACT',ed1,.030)),.0015,.0032); we=m.ramp(m.noise(7,4,.6,.5,uvn),.46,.55); stn=m.ramp(m.noise(11,4,.6,.3,uvn),.60,.70)
    c_=m.mix(t,(.42,.39,.33,1),(.78,.755,.70,1)); c_=m.mix(m.f('MULTIPLY',we,.75),c_,(.40,.37,.30,1)); c_=m.mix(m.f('MULTIPLY',stn,.35),c_,(.42,.30,.13,1)); nap.data.materials.append(m.done(m.mixs(m.ramp(we,0.,1.,.14,.28),m.pbr(Base_Color=c_,Roughness=m.f('SUBTRACT',.88,m.f('MULTIPLY',we,.40)),Specular_IOR_Level=.35,Sheen_Weight=.18,Sheen_Roughness=.4,Normal=m.bump(m.f('MULTIPLY',hem,.8),.0004,1.,m.bump(t,.00045))),m.n('BsdfTranslucent',{0:c_}).outputs[0])))
    md=nap.modifiers.new('细','SUBSURF'); md.levels=md.render_levels=2; md=nap.modifiers.new('厚','SOLIDIFY'); md.thickness=.00035

    for o in uo.values(): cF.objects.link(o); units.objects.unlink(o); o.hide_render=True; o.hide_viewport=True
    D.collections.remove(units); del COL['_u']; sc.cycles.max_bounces=24; sc.cycles.transmission_bounces=24; sc.cycles.glossy_bounces=8; sc.cycles.transparent_max_bounces=48; sc.cycles.caustics_refractive=sc.cycles.caustics_reflective=False; sc.frame_set(40); dg=bpy.context.evaluated_depsgraph_get()
    for n,c in COL.items():
        t=0
        for o in c.objects:
            if o.type!='MESH' or o.hide_render: continue
            e=o.evaluated_get(dg); b_=np.array([b[:] for b in e.bound_box]); lo,hi=b_.min(0),b_.max(0); k=len(e.data.polygons); t+=k; bm=bmesh.new(); bm.from_mesh(o.data); op=sum(1 for q in bm.edges if not q.is_manifold); vol=bm.calc_volume(signed=True) if len(bm.faces) else 0; bm.free(); print('  ',o.name,'面',k,'开边',op,'体积ml %.2f'%(vol*1e6),'z %.4f–%.4f'%(lo[2],hi[2]),'xy %.3f×%.3f'%(hi[0]-lo[0],hi[1]-lo[1]))
        print('COLL',n,'共',t,'面')
    ins_=[(i.matrix_world.translation.copy(),i.matrix_world.to_scale().x) for i in dg.object_instances if i.is_instance and i.object.original.name=='BUBBLES' and i.object.data.name.startswith('CH_u_ball')]; live=[(p,s) for p,s in ins_ if s>1e-6] or [(Vector(),0)]; print({i.object.data.name for i in dg.object_instances if i.is_instance}); print('泡',len(ins_),'活着',len(live),'最大半径 %.5f'%max(s for _,s in live),'出壁',sum(1 for p,s in live if p.xy.length>rin(p.z)+.0003),'出液面',sum(1 for p,s in live if p.z>LV+MH+.0002))
    os.makedirs(os.path.dirname(BLEND),exist_ok=True); bpy.context.preferences.filepaths.save_version=0; D.orphans_purge(do_recursive=True); bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(BLEND),compress=True); print('SAVED %.1f MB'%(os.path.getsize(BLEND)/1e6))
if __name__=='__main__': main()
