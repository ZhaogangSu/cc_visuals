"""render script"""
import os,math,sys
import numpy as np
HERE=os.path.dirname(os.path.abspath(__file__)); TEX=os.path.join(HERE,'tex'); PI2=2*math.pi; SZ=.066

_G=[np.random.default_rng(100+i).random((64,64)) for i in range(8)]
def nz(x,y,s,k=0):
    """render script"""
    g=_G[k]; u,v=np.asarray(x)*s+13.7,np.asarray(y)*s+7.3; iu,iv=np.floor(u).astype(int),np.floor(v).astype(int); fu,fv=u-iu,v-iv; fu=fu*fu*(3-2*fu); fv=fv*fv*(3-2*fv); w=lambda a,b:g[(iv+b)%64,(iu+a)%64]; return (w(0,0)*(1-fu)+w(1,0)*fu)*(1-fv)+(w(0,1)*(1-fu)+w(1,1)*fu)*fv
def fbm(x,y,s,o=4,k=0): return sum(nz(x,y,s*2**i,(k+i)%8)*.5**(i+1) for i in range(o))/(1-.5**o)
def outline(a):
    """render script"""
    a=np.asarray(a,float); e=1/np.sqrt((np.cos(a)/.0290)**2+(np.sin(a)/.0232)**2); c,s=np.cos(a),np.sin(a); r=e*(1+.030*np.cos(2*a+.8)+.028*np.cos(3*a+2.)+.012*np.cos(5*a+.4)+.030*(fbm(c*.01,s*.01,260,3,2)-.5)); d=lambda q,w:np.exp(-(((a-q+math.pi)%PI2-math.pi)/w)**2); return r-.0021*d(2.45,.10)*(1+.5*np.sin(a*47))-.0011*d(5.2,.22)
BL=[(-.0125,.0072,.0062,.00185,1),(.0088,.0098,.0050,.0015,1),(.0148,-.0066,.0056,.0017,1),(-.0050,-.0120,.0043,.0013,-1),(-.0182,-.0052,.0040,.0012,1),(.0022,.0012,.0036,.0009,-1),(.0215,.0035,.0030,.0009,1),(-.0045,.0165,.0032,.0010,1),(.0065,-.0165,.0030,.0009,1),(-.0215,.0035,.0026,.0008,-1),(.0115,.0018,.0022,.0006,1),(-.0095,-.0030,.0024,.0007,1)]
def _small():
    """render script"""
    rn=np.random.default_rng(77); out=[]
    for _ in range(2600):
        a,q=rn.uniform(0,PI2),math.sqrt(rn.random())*.95; R=q*float(outline(a)); x,y=R*math.cos(a),R*math.sin(a); r=float(np.clip(rn.lognormal(math.log(.00085),.42),.0005,.0021))
        if all(math.hypot(x-b[0],y-b[1])>(r+b[2])*.92 for b in out) and all(math.hypot(x-b[0],y-b[1])>r+b[2]*.8 for b in BL): out.append((x,y,r,r*rn.uniform(.28,.52),1 if rn.random()<.56 else -1))
        if len(out)>=150: break
    return out
def rim(x,y): a=np.arctan2(y,x); return np.hypot(x,y)/outline(a)
def mid(x,y):
    q=np.hypot(x,y)/.026; z=7.2*(x*x*1.05-y*y*.95)+3.*x*y+.0024*(fbm(x,y,55,2,1)-.5)+.0006*(fbm(x,y,190,3,3)-.5); a=np.arctan2(y,x); z=z+np.clip(q-.62,0,1)**2*(.0062*np.sin(3*a+.6)+.0042*np.sin(5*a+2.)+.002*np.sin(9*a+1)); return z+.0036*np.exp(-(((a-.75+math.pi)%PI2-math.pi)/.36)**2)*np.clip(q-.45,0,1)**1.6*2
SM=_small()
def small(x,y,side):
    x,y=np.asarray(x,float),np.asarray(y,float); z=np.zeros(x.shape)
    reg=x.ndim==2 and min(x.shape)>1 and x[0,0]==x[1,0] and y[0,0]==y[0,1]
    for bx,by,r,h,s in SM:
        if reg: i,j=np.searchsorted(x[0],(bx-r*1.15,bx+r*1.15)),np.searchsorted(y[:,0],(by-r*1.15,by+r*1.15)); w=(slice(*j),slice(*i)); n=(j[1]-j[0])*(i[1]-i[0])
        else: w=np.nonzero((np.abs(x-bx)<r*1.15)&(np.abs(y-by)<r*1.15)); n=len(w[0])
        if n: dx,dy=x[w]-bx,y[w]-by; d=np.hypot(dx*(1+.18*math.sin(bx*3e3)),dy*(1+.18*math.cos(by*3e3)))/r; z[w]+=h*np.clip(1-d*d,0,1)**.95*(1. if s==side else -.25)
    return z
def blis(x,y,side):
    x,y=np.atleast_1d(np.asarray(x,float)),np.atleast_1d(np.asarray(y,float)); z=small(x,y,side)
    for bx,by,r,h,s in BL: d=np.hypot((x-bx)*(1+.2*math.sin(bx*900)),(y-by))/(r*(.9+.25*nz(x,y,240,4))); z=z+h*np.clip(1-d*d,0,1)**1.05*(1. if s==side else -.18)
    return z+.00022*(fbm(x,y,900,3,5)-.5)+.00016*np.clip(nz(x,y,620,6)-.62,0,1)*4
TK=.00125
def _sh(x,v): return v if np.ndim(x) else float(v[0])
def top(x,y,k=1.): return mid(x,y)+k*(TK/2+_sh(x,blis(x,y,1)))
def bot(x,y,k=1.): return mid(x,y)-k*(TK/2+_sh(x,blis(x,y,-1)))
def _knots():
    rn=np.random.default_rng(64); y=[-.03]
    while y[-1]<.03: y.append(y[-1]+float(rn.choice([.0007,.0013,.0024,.0042],p=[.3,.33,.25,.12]))*rn.uniform(.7,1.3))
    y=np.array(y); d=rn.normal(0,.00062,len(y))*np.clip(np.gradient(y)/.0013,.45,1.7); return y,d
CK=_knots()
def crack(y):
    """render script"""
    y=np.asarray(y,float); return .0022+.0030*np.sin(y*150+.4)+.0012*np.sin(y*390+1.)+np.interp(y,*CK)
def make_tex():
    from PIL import Image
    rn=np.random.default_rng(31); N=2048; st=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1)); Y,X=(np.mgrid[0:N,0:N]+.5)/N*SZ-SZ/2; q=rim(X,Y); f1,f2,f3=fbm(X,Y,120,5,0),fbm(X,Y,420,4,2),fbm(X,Y,2600,3,4); bh=blis(X,Y,1); bl=np.clip(bh/.0016,0,1); bd=np.clip(blis(X,Y,-1)/.0012,0,1); a=np.arctan2(Y,X); sm=np.clip(small(X,Y,1)/.00036,0,1)
    sr=lambda c:np.array(c)/255
    c=sr([238,218,130])*(1-f1[...,None])+sr([250,238,170])*f1[...,None]
    ring=st(.80,1.02,q+.16*(f2-.5)+.10*(f1-.5)); burn=st(.92,1.10,q+.22*(f1-.5)+.12*np.cos(a-.9)+.05*(f2-.5)-.02)
    br=np.clip(.5*ring+.42*st(.12,.5,bl+.4*(f2-.5))*(1-.5*st(.6,1,bl))+.42*st(.62,1.05,sm+.5*(f2-.5))+.22*st(.58,.75,f1)*st(.4,.6,f2),0,1)[...,None]; c=c*(1-.72*br)+sr([204,152,64])*.72*br; b=(np.clip(burn+.30*st(.80,1.05,bl+.35*(f2-.5)),0,1)*.8)[...,None]; c=c*(1-b)+sr([128,70,28])*b
    oil=st(.50,.66,fbm(X,Y,85,4,6)+.22*bd-.10*bl); c=c*(1-.20*oil[...,None]*np.array([.35,.80,1.5]))
    cell=(f3-.5); c=c*(1+.09*cell[...,None]); sp=np.zeros((N,N))
    for _ in range(420):
        x,y=rn.uniform(0,N,2); r=abs(rn.normal(0,3))+1.2; s=(slice(max(0,int(y-3*r)),int(y+3*r)+1),slice(max(0,int(x-3*r)),int(x+3*r)+1)); yy,xx=np.mgrid[s[0].start:min(N,s[0].stop),s[1].start:min(N,s[1].stop)]; s=(slice(s[0].start,min(N,s[0].stop)),slice(s[1].start,min(N,s[1].stop))); sp[s]=np.maximum(sp[s],rn.uniform(.08,.30)*np.exp(-((np.hypot(xx-x,yy-y)/r)**2)))
    c=c*(1-sp[...,None])+sr([120,62,20])*sp[...,None]; Image.fromarray((np.clip(c,0,1)*255).astype(np.uint8)[::-1]).save(os.path.join(TEX,'chip_col.jpg'),quality=88,subsampling=0)
    pit=np.clip(nz(X,Y,1700,3)-.55,0,1)*2; h=np.clip(.45+.5*(fbm(X,Y,1300,4,1)-.5)+.35*cell-.35*pit,0,1); Image.fromarray((np.clip(np.stack([h,oil,np.clip(.25+.55*st(.7,1.,q)+.35*oil-.3*bl,0,1)],-1),0,1)*255).astype(np.uint8)[::-1]).save(os.path.join(TEX,'chip_h.jpg'),quality=85,subsampling=0)
    print({f:os.path.getsize(os.path.join(TEX,f))//1024 for f in os.listdir(TEX) if f.startswith('chip')})
try: import bpy; from mathutils import Vector as V,Matrix,Quaternion as Q
except ImportError: bpy=None
def _mesh(name,vs,fs,mats,par,uv=None,mi=None,attr=None,smooth=True):
    vs=np.asarray(vs,np.float32); fs=np.asarray(fs,np.int32); tri=fs[:,2]==fs[:,3]; cnt=np.where(tri,3,4).astype(np.int32); keep=np.ones(fs.shape,bool); keep[tri,3]=False
    me=bpy.data.meshes.new(name); me.vertices.add(len(vs)); me.vertices.foreach_set('co',vs.ravel()); me.loops.add(int(cnt.sum())); me.loops.foreach_set('vertex_index',fs[keep]); me.polygons.add(len(fs)); me.polygons.foreach_set('loop_start',np.concatenate([[0],np.cumsum(cnt)[:-1]]).astype(np.int32)); me.polygons.foreach_set('loop_total',cnt)
    if uv is not None: me.uv_layers.new(name='UVMap').data.foreach_set('uv',np.asarray(uv,np.float32)[keep].ravel())
    for m in (mats if isinstance(mats,(list,tuple)) else [mats]): me.materials.append(m)
    if mi is not None: me.polygons.foreach_set('material_index',np.asarray(mi,np.int32))
    me.update(calc_edges=True); me.polygons.foreach_set('use_smooth',np.broadcast_to(smooth,len(fs)).copy())
    for k,a in (attr or {}).items(): me.attributes.new(k,'FLOAT','POINT').data.foreach_set('value',np.asarray(a,np.float32))
    o=bpy.data.objects.new(name,me); bpy.context.scene.collection.objects.link(o); o.parent=par; return o
def _boundary(side,na):
    """render script"""
    a=np.arange(na)/na*PI2
    if side==0: return (0.,0.),a,outline(a),np.zeros(na)
    cx,cy=(.0155*side+.001,.0005); t=np.linspace(0,.045,2600); X,Y=cx+t[:,None]*np.cos(a),cy+t[:,None]*np.sin(a); out=rim(X,Y)>1; cut=(X-crack(Y))*side<0; bad=out|cut; k=bad.argmax(0); return (cx,cy),a,t[np.maximum(k-1,1)],cut[k,np.arange(na)].astype(float)
def _slab(name,side,mats,par,na=360,nr=60):
    (cx,cy),a,R,fr=_boundary(side,na); q=1-(1-np.linspace(0,1,nr))**1.35; q[0]=.004; X,Y=cx+q[:,None]*R*np.cos(a),cy+q[:,None]*R*np.sin(a); e=(1-q)[:,None]*R
    k=np.where(fr[None]>.5,1.,np.sqrt(np.clip(1-(1-np.clip(e/.00075,0,1))**2,0,1))*(.55+.45*np.clip(e/.006,0,1))+.10); T_,B_=top(X,Y,k),bot(X,Y,k); m=4; w=np.linspace(0,1,m+2)[1:-1][:,None]; n1,n2=nz(X[-1],Y[-1],3100,5)-.5,nz(X[-1],Y[-1],5200,6)-.5; bul=np.where(fr>.5,.00030*n1+.00030*n2*np.sin(w*9),.00022*np.sin(w*math.pi)*(1+.4*n1)); WX,WY=X[-1]+bul*np.cos(a),Y[-1]+bul*np.sin(a); WZ=T_[-1]*(1-w)+B_[-1]*w
    vs=np.concatenate([np.stack([X,Y,T_],-1),np.stack([WX,WY,WZ],-1),np.stack([X,Y,B_],-1)[::-1]]); nv=len(vs); j,i=np.mgrid[0:nv-1,0:na]; j,i=j.ravel(),i.ravel(); i2=(i+1)%na; fs=np.stack([j*na+i,(j+1)*na+i,(j+1)*na+i2,j*na+i2],1); P=vs.reshape(-1,3); uv=P[fs][...,:2]/SZ+.5; wall=(j>=nr-1)&(j<nr+m); mi=np.where(wall&(fr[i]>.5),1,0); fsm=np.array(mi==0)
    ed=np.concatenate([np.clip(rim(X,Y),0,1.05),np.ones((m,na)),np.clip(rim(X,Y),0,1.05)[::-1]]); return _mesh(name,P,fs,mats,par,uv,mi,dict(edge=np.clip((ed-.6)/.4,0,1).ravel()),fsm)
def _mats():
    m=bpy.data.materials.new('LOOK_薯片'); m.use_nodes=True; nt=m.node_tree; N,L=nt.nodes,nt.links; p=next(n for n in N if n.type=='BSDF_PRINCIPLED'); out=next(n for n in N if n.type=='OUTPUT_MATERIAL')
    def tex(f,col): im=bpy.data.images.load(os.path.join(TEX,f),check_existing=True); q=N.new('ShaderNodeTexImage'); q.image=im; q.interpolation='Cubic'; im.colorspace_settings.name='sRGB' if col else 'Non-Color'; return q.outputs[0]
    def mad(a,k,b):
        q=N.new('ShaderNodeMath'); q.operation='MULTIPLY_ADD'; q.use_clamp=True; q.inputs[1].default_value=k; L.new(a,q.inputs[0])
        if hasattr(b,'links'): L.new(b,q.inputs[2])
        else: q.inputs[2].default_value=b
        return q.outputs[0]
    c=tex('chip_col.jpg',True); s=N.new('ShaderNodeSeparateColor'); L.new(tex('chip_h.jpg',False),s.inputs[0]); h,oil,thin=s.outputs; ed=N.new('ShaderNodeAttribute'); ed.attribute_name='edge'
    b=N.new('ShaderNodeBump'); b.inputs['Distance'].default_value=.00011; b.inputs['Strength'].default_value=.55; L.new(h,b.inputs['Height']); L.new(b.outputs[0],p.inputs['Normal']); L.new(c,p.inputs['Base Color']); L.new(mad(oil,-.12,mad(h,.20,.46)),p.inputs['Roughness']); p.inputs['Coat Weight'].default_value=.0; L.new(mad(oil,.14,.0),p.inputs['Coat Weight']); p.inputs['Coat Roughness'].default_value=.24; p.inputs['Coat IOR'].default_value=1.46; p.inputs['Subsurface Weight'].default_value=.30; p.inputs['Subsurface Radius'].default_value=(1.,.90,.50); p.inputs['Subsurface Scale'].default_value=.0011

    t=N.new('ShaderNodeBsdfTranslucent'); g=N.new('ShaderNodeMix'); g.data_type='RGBA'; g.blend_type='MULTIPLY'; g.inputs[0].default_value=1; L.new(c,g.inputs[6]); g.inputs[7].default_value=(.86,1.,.62,1); hs=N.new('ShaderNodeHueSaturation'); hs.inputs['Value'].default_value=1.45; hs.inputs['Saturation'].default_value=1.1; L.new(g.outputs[2],hs.inputs['Color']); L.new(hs.outputs[0],t.inputs[0]); mx=N.new('ShaderNodeMixShader'); L.new(mad(ed.outputs['Fac'],.16,mad(thin,.16,.26)),mx.inputs[0]); L.new(p.outputs[0],mx.inputs[1]); L.new(t.outputs[0],mx.inputs[2]); L.new(mx.outputs[0],out.inputs[0])
    f=bpy.data.materials.new('LOOK_薯片断口'); f.use_nodes=True; q=next(n for n in f.node_tree.nodes if n.type=='BSDF_PRINCIPLED'); nn=f.node_tree.nodes; v=nn.new('ShaderNodeTexNoise'); v.inputs['Scale'].default_value=2600; o=nn.new('ShaderNodeTexCoord'); f.node_tree.links.new(o.outputs['Object'],v.inputs['Vector']); r=nn.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].position=.30; r.color_ramp.elements[1].position=.52; r.color_ramp.elements[0].color=(.55,.36,.14,1); r.color_ramp.elements[1].color=(.92,.84,.62,1); f.node_tree.links.new(v.outputs[0],r.inputs[0]); f.node_tree.links.new(r.outputs[0],q.inputs['Base Color']); b=nn.new('ShaderNodeBump'); b.inputs['Distance'].default_value=.0002; f.node_tree.links.new(v.outputs[0],b.inputs['Height']); f.node_tree.links.new(b.outputs[0],q.inputs['Normal']); q.inputs['Roughness'].default_value=.6; q.inputs['Subsurface Weight'].default_value=.4; q.inputs['Subsurface Scale'].default_value=.001; q.inputs['Subsurface Radius'].default_value=(1,.6,.2)
    s=bpy.data.materials.new('LOOK_盐'); s.use_nodes=True; q=next(n for n in s.node_tree.nodes if n.type=='BSDF_PRINCIPLED'); q.inputs['Base Color'].default_value=(.94,.94,.92,1); q.inputs['Roughness'].default_value=.25; q.inputs['IOR'].default_value=1.54; q.inputs['Subsurface Weight'].default_value=.5; q.inputs['Subsurface Scale'].default_value=.0003; return m,f,s
CB=np.array([(x,y,z) for x in(-1,1) for y in(-1,1) for z in(-1,1)],float); CF=np.array([(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)])
def _salt(name,side,mat,par,n=240,seed=9):
    """render script"""
    rn=np.random.default_rng(seed); a=rn.uniform(0,PI2,n*3); q=np.sqrt(rn.random(n*3))*.96; x,y=q*outline(a)*np.cos(a),q*outline(a)*np.sin(a); k=rn.random(n*3)<np.clip((fbm(x,y,150,2,7)-.32)*2.4,.05,1); x,y=x[k][:n],y[k][:n]; s=np.clip(rn.lognormal(math.log(.00019),.42,len(x)),.00007,.00048); ax=rn.normal(size=(len(x),3)); an=rn.normal(0,.6,len(x)); yw=rn.uniform(0,PI2,len(x)); sq=rn.uniform(.6,1,(len(x),3)); keep=(np.ones(len(x),bool) if side==0 else (x-crack(y))*side>.0003); vs=[]
    for i in np.nonzero(keep)[0]:
        d=.0003; nx,ny=(top(x[i]+d,y[i])-top(x[i]-d,y[i]))/(2*d),(top(x[i],y[i]+d)-top(x[i],y[i]-d))/(2*d); nn=V((-nx,-ny,1)).normalized(); M=np.array((nn.to_track_quat('Z','Y').to_matrix()@Matrix.Rotation(yw[i],3,'Z')@Matrix.Rotation(an[i],3,V(ax[i])))); vs.append((CB*sq[i]*s[i])@M.T+np.array([x[i],y[i],top(x[i],y[i])])+np.array(nn)*s[i]*.55)
    n=len(vs); return _mesh(name,np.concatenate(vs),(CF[None]+8*np.arange(n)[:,None,None]).reshape(-1,4),mat,par,smooth=False)
def _crumb(name,s,mats,par,rn):
    """render script"""
    na=22; a=np.arange(na)/na*PI2; m_=int(rn.integers(4,7)); ca=np.sort((np.arange(m_)+rn.uniform(-.3,.3,m_))/m_*PI2); cr=s*rn.uniform(.55,1.5,m_); cx,cy=np.interp(a,ca,cr*np.cos(ca),period=PI2),np.interp(a,ca,cr*np.sin(ca),period=PI2); R=np.hypot(cx,cy)*(1+rn.normal(0,.035,na)); ox,oy=rn.uniform(-.018,.018),rn.uniform(-.013,.013); q=np.array([.02,.4,.75,1.]); X,Y=ox+q[:,None]*R*np.cos(a),oy+q[:,None]*R*np.sin(a); k=min(.8,.14+s/.0085); zt,zb=top(X,Y,k),bot(X,Y,k); c0=mid(ox,oy); vs=np.concatenate([np.stack([X-ox,Y-oy,zt-c0],-1),np.stack([X-ox,Y-oy,zb-c0],-1)[::-1]]); j,i=np.mgrid[0:7,0:na]; j,i=j.ravel(),i.ravel(); i2=(i+1)%na; fs=np.stack([j*na+i,(j+1)*na+i,(j+1)*na+i2,j*na+i2],1); P=vs.reshape(-1,3); uv=(P[fs][...,:2]+np.array([ox,oy]))/SZ+.5; return _mesh(name,P,fs,mats,par,uv,np.where(j==3,1,0),None,j!=3)
def build(show='whole',crumbs=34,seed=5,name='chip'):
    def E(n,p=None): o=bpy.data.objects.new(n,None); o.empty_display_size=.01; bpy.context.scene.collection.objects.link(o); o.parent=p; return o
    root=E(name); chipm,brk,salt=_mats(); H={}
    for k,s in(('whole',0),('a',-1),('b',1)):
        e=E('chip_'+k,root); _slab('薯片_'+k,s,[chipm,brk],e,440 if s==0 else 560,60 if s==0 else 50); _salt('盐_'+k,s,salt,e); root[k]=e
        for q in e.children: q.hide_render=(k=='whole')!=(show=='whole')
    e=E('chip_crumbs',root); root['crumbs']=e; rn=np.random.default_rng(seed)
    for i in range(crumbs): s=float(np.clip(rn.lognormal(math.log(.00095),.6),.00025,.0042)); o=_crumb('碎屑%02d'%i,s,[chipm,brk],e,rn); o['s']=s; o.hide_render=True; o.location=(.0022+rn.normal(0,.004),rn.uniform(-.022,.022),0)
    return root

def _pts(e):
    P=[]
    for o in e.children:
        if o.name.startswith('薯片'): a=np.empty(len(o.data.vertices)*3,np.float32); o.data.vertices.foreach_get('co',a); P.append(a.reshape(-1,3)[::7])
    return np.concatenate(P)
def _low(P,q): return float((P@np.array(q.to_matrix())[2]).min())
def _rest(P,q):
    """render script"""
    c=P.mean(0); rn=np.random.default_rng(1); hh=lambda q_:float(np.array(q_.to_matrix())[2]@c)-_low(P,q_); b=hh(q); st=.12
    for _ in range(420):
        r=Q(V((rn.normal(),rn.normal(),0)).normalized(),st*rn.random())@q; h=hh(r)
        if h<b-1e-8: q,b=r,h
        else: st=max(.004,st*.987)
    return q
def _keys(o,F,loc,rot):
    o.rotation_mode='QUATERNION'
    for i in range(1,len(rot)):
        if rot[i].dot(rot[i-1])<0: rot[i]=-rot[i]
    for f,l,r in zip(F,loc,rot): o.location=l; o.rotation_quaternion=r; o.keyframe_insert('location',frame=f); o.keyframe_insert('rotation_quaternion',frame=f)
    for ly in o.animation_data.action.layers:
        for s in ly.strips:
            for b in s.channelbags:
                for fc in b.fcurves:
                    for k in fc.keyframe_points: k.interpolation='LINEAR'
def _vis(o,f_on=None,f_off=None):
    if f_on is not None: o.hide_render=True; o.keyframe_insert('hide_render',frame=f_on-1); o.hide_render=False; o.keyframe_insert('hide_render',frame=f_on)
    if f_off is not None: o.hide_render=False if f_on is None else o.hide_render; o.keyframe_insert('hide_render',frame=f_off-1); o.hide_render=True; o.keyframe_insert('hide_render',frame=f_off)
def drop(root,f,loc,ground=None,yaw=.35,height=.16,bounce=.021,spread=.022,sink=.0003,seed=3,start=None):
    g=9.81; L=V(loc); root.location=(0,0,0); root.rotation_euler=(0,0,0); root.scale=(1,1,1); rn=np.random.default_rng(seed); cache={}
    def gr(x,y):
        k=(round(x*400),round(y*400))
        if k not in cache:
            if ground: p,n=ground(x,y); cache[k]=(float(p.z)+(n.x*(p.x-x)+n.y*(p.y-y))/max(.3,n.z),n)
            else: cache[k]=(L.z,V((0,0,1)))
        return cache[k]
    def slope(q,x,y): return V((0,0,1)).rotation_difference(gr(x,y)[1])@q
    W,A,B=_pts(root['whole']),_pts(root['a']),_pts(root['b']); sm=lambda u:(lambda t:t*t*(3-2*t))(min(1,max(0,u))); f=int(f); tb=2*math.sqrt(2*bounce/g); nb=max(2,round(tb*30)); f2=f+nb; tf=math.sqrt(2*height/g)*1.06; n0=math.ceil(tf*30); fa=f-n0; step=.25; Yaw=Q((0,0,1),yaw)
    q0=Yaw@Q((0,1,0),.42)@Q((1,0,0),.13); w0=V((.35,1.,-.25)).normalized(); qh=lambda t:Q(w0,-t*5.2)@q0
    q2=Yaw@Q((0,1,0),-.16)@Q((1,0,0),-.10)
    def whole(t):
        if t<=f: s=(f-t)/30; q=qh(s); x,y=L.x-.030*s/tf*math.cos(yaw),L.y-.030*s/tf*math.sin(yaw); return x,y,max(0,height-.5*g*(tf/1.06-s/1.06)**2) if s<tf else height,q
        u=(t-f)/nb; q=q0.slerp(q2,1-(1-u)**1.5); return L.x+.007*u*math.cos(yaw+.3),L.y+.007*u*math.sin(yaw+.3),4*bounce*u*(1-u),q
    def at(P,x,y,h,q): return V((x,y,gr(x,y)[0]+h-sink-_low(P,q)))
    F=np.arange(fa,f2+step/2,step); pose=[whole(t) for t in F]; _keys(root['whole'],F,[at(W,*p) for p in pose],[p[3] for p in pose]); xe,ye,_,qe=pose[-1]; pe=at(W,xe,ye,0,qe)
    end=f2+44; land=[]; stop=f2
    for k,P,s,hop,nh in(('a',A,-1,.0085,None),('b',B,1,.0052,None)):
        cm=V(P.mean(0)); c0=pe+qe@cm; d=qe@V((s,0,0)); d.z=0; d.normalize(); d=Q((0,0,1),s*.22+(.25 if s<0 else -.1))@d; dist=spread*(1.15 if s<0 else .8)*.5; xf,yf=c0.x+d.x*dist,c0.y+d.y*dist; spin=Q((0,0,1),s*(.42 if s<0 else .24)); ax=(qe@V((0,1,0))).normalized(); qk=slope(_rest(P,spin@Q(ax,-s*.10)@qe),xf,yf); t1=2*math.sqrt(2*hop/g)*30; h2=hop*.10; t2=2*math.sqrt(2*h2/g)*30; tw=t1+t2+7
        loc=[pe]; rot=[qe]; T=[f2]; q_=np.arange(f2+step,end+step/2,step); z0=c0.z-(gr(c0.x,c0.y)[0]-sink-_low(P-np.array(cm),qe))
        for t in q_:
            x=t-f2; h=(4*hop*(x/t1)*(1-x/t1)+max(0,z0)*(1-x/t1)) if x<t1 else 4*h2*((x-t1)/t2)*(1-(x-t1)/t2) if x<t1+t2 else 0; mv=1-math.exp(-x/(t1*.75)); mv=min(1,mv/(1-math.exp(-tw/(t1*.75)))); base=qe.slerp(qk,sm(x/tw)**.8 if x<tw else 1); fl=math.sin(min(1,x/t1)*math.pi)*(.30 if s<0 else .22); wob=(.055*math.exp(-(x-t1)/3.2)*math.sin((x-t1)*1.25) if x>t1 else 0); q=Q(ax,-s*fl+wob)@base; X,Y=c0.x+(xf-c0.x)*mv,c0.y+(yf-c0.y)*mv; o=q@cm; PC=P-np.array(cm); z=gr(X,Y)[0]-sink+h-_low(PC,q); loc.append(V((X,Y,z))-o); rot.append(q); T.append(float(t))
        F_=[fa-1.,*T]; _keys(root[k],F_,[loc[0],*loc],[rot[0].copy(),*rot]); land.append(round(f2+t1,1)); stop=max(stop,f2+tw)
    for o in root['whole'].children: _vis(o,start if start is not None else fa,f2)
    for k in('a','b'):
        for o in root[k].children: _vis(o,f2)
    lt=[]
    for o in root['crumbs'].children:
        s=o['s']; y=rn.uniform(-.021,.021); p0=pe+qe@V((float(crack(y)),y,float(mid(crack(y),y)))); an=yaw+(0 if rn.random()<.5 else math.pi)+rn.normal(0,.85); sp=rn.uniform(.05,.42)*(1.2-min(.8,s/.004)); vz=rn.uniform(.10,.55)*(1.15-min(.6,s/.005)); vx,vy=sp*math.cos(an),sp*math.sin(an); a=np.empty(len(o.data.vertices)*3,np.float32); o.data.vertices.foreach_get('co',a); P=a.reshape(-1,3); qa=Q(V(rn.normal(size=3)).normalized(),rn.uniform(0,3)); sa=V(rn.normal(size=3)).normalized(); sw=rn.uniform(8,32); T,Lc,Rt=[fa-1.,float(f2)],[p0,p0],[qa,qa]; t=0; hit=None
        while t<1.0:
            t+=step/30; x,y_=p0.x+vx*t*(1-.35*t),p0.y+vy*t*(1-.35*t); z=p0.z+vz*t-.5*g*t*t; q=Q(sa,sw*t)@qa; fl=gr(x,y_)[0]-sink-_low(P,q)
            if z<=fl and t>.02: hit=t; break
            T.append(f2+t*30); Lc.append(V((x,y_,max(z,fl)))); Rt.append(q)
        hit=hit or t; qk=slope(_rest(P,q),x,y_); r=.0022*rn.random()*sp/.2; x2,y2=x+math.cos(an)*r,y_+math.sin(an)*r
        for i in range(0,9): u=i/8; q3=q.slerp(qk,sm(u)); X,Y=x+(x2-x)*(1-(1-u)**2),y_+(y2-y_)*(1-(1-u)**2); T.append(f2+hit*30+i*.5); Lc.append(V((X,Y,gr(X,Y)[0]-sink-_low(P,q3)+.0012*math.sin(min(1,u*1.6)*math.pi)*(u<.625)))); Rt.append(q3)
        _keys(o,T,Lc,Rt); _vis(o,f2); lt.append(f2+hit*30)
    r={'开始掉':fa,'碰布':f,'断':f2,'半片落':sorted(land),'碎屑落':[round(min(lt),1),round(max(lt),1)],'停':math.ceil(stop)}; print('薯片 drop',r); return r
if __name__=='__main__' and bpy is None: make_tex()
