"""render script"""
import bpy,sys,math,random,os
import numpy as np
from mathutils import Vector as V,Matrix
A=sys.argv[sys.argv.index('--')+1:]; DL,OUT=A[0],A[1]; HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE)
bpy.ops.wm.read_factory_settings(use_empty=True); D=bpy.data; S=bpy.context.scene; S.render.fps=30; S.frame_start,S.frame_end=1,90
COL=D.collections.new('phone_tablet'); S.collection.children.link(COL); STAGE=D.collections.new('test_stage'); S.collection.children.link(STAGE)
mm=.001; RNG=np.random.default_rng(5); random.seed(5)

class N:
    def __init__(s,name):
        s.m=D.materials.new(name); s.m.use_nodes=True; s.t=s.m.node_tree; s.t.nodes.clear(); s.out=s.n('ShaderNodeOutputMaterial'); f=s.n('NodeFrame'); f.name='LOOK'; f.label='worn by hand: look.wear leaves it alone'
    def n(s,t,**k):
        x=s.t.nodes.new(t)
        for a,b in k.items(): setattr(x,a,b)
        return x
    def put(s,i,v):
        if v is None: return
        if hasattr(v,'links') and hasattr(v,'is_output'): s.t.links.new(v,i)
        else: i.default_value=v
    def M(s,op,a,b=None,c=None,cl=False):
        x=s.n('ShaderNodeMath',operation=op,use_clamp=cl)
        for i,v in enumerate((a,b,c)): s.put(x.inputs[i],v)
        return x.outputs[0]
    def add(s,*a):
        r=a[0]
        for b in a[1:]: r=s.M('ADD',r,b)
        return r
    def mul(s,*a):
        r=a[0]
        for b in a[1:]: r=s.M('MULTIPLY',r,b)
        return r
    def sub(s,a,b): return s.M('SUBTRACT',a,b)
    def ss(s,x,a,b,c=0.,d=1.):
        n=s.n('ShaderNodeMapRange',interpolation_type='SMOOTHSTEP')
        for i,v in enumerate((x,a,b,c,d)): s.put(n.inputs[i],v)
        return n.outputs[0]
    def xyz(s,v): n=s.n('ShaderNodeSeparateXYZ'); s.put(n.inputs[0],v); return n.outputs
    def com(s,a,b,c=0.):
        n=s.n('ShaderNodeCombineXYZ')
        for i,v in enumerate((a,b,c)): s.put(n.inputs[i],v)
        return n.outputs[0]
    def mix(s,f,a,b,blend='MIX'):
        n=s.n('ShaderNodeMix',data_type='RGBA',blend_type=blend); s.put(n.inputs[0],f); s.put(n.inputs[6],a if not isinstance(a,tuple) else (*a,1)[:4]); s.put(n.inputs[7],b if not isinstance(b,tuple) else (*b,1)[:4]); return n.outputs[2]
    def attr(s,name): return s.n('ShaderNodeAttribute',attribute_type='OBJECT',attribute_name=name).outputs['Fac']
    def tex(s,im,vec,ext='CLIP',interp='Cubic'): n=s.n('ShaderNodeTexImage',image=im,extension=ext,interpolation=interp); s.put(n.inputs[0],vec); return n.outputs[0]
    def noise(s,v,sc,det=4.,rough=.55,dist=0.):
        n=s.n('ShaderNodeTexNoise'); s.put(n.inputs['Vector'],v)
        for k,x in (('Scale',sc),('Detail',det),('Roughness',rough),('Distortion',dist)): n.inputs[k].default_value=x
        return n.outputs[0]
    def obj(s): return s.n('ShaderNodeTexCoord').outputs['Object']
    def scale(s,v,k): n=s.n('ShaderNodeVectorMath',operation='MULTIPLY'); s.put(n.inputs[0],v); n.inputs[1].default_value=k; return n.outputs[0]
    def bump(s,h,st,d,nrm=None): n=s.n('ShaderNodeBump'); n.inputs['Strength'].default_value=st; n.inputs['Distance'].default_value=d; s.put(n.inputs['Height'],h); s.put(n.inputs['Normal'],nrm); return n.outputs[0]
    def pbsdf(s,**k):
        n=s.n('ShaderNodeBsdfPrincipled')
        for a,b in k.items(): s.put(n.inputs[a.replace('_',' ')],(*b,1) if isinstance(b,tuple) and len(b)==3 else b)
        return n
    def ao(s,d): n=s.n('ShaderNodeAmbientOcclusion',samples=6); n.inputs['Distance'].default_value=d; return n.outputs['AO']
    def end(s,x,disp=None): s.t.links.new(x.outputs[0] if hasattr(x,'outputs') else x,s.out.inputs[0]); return s.m
def img(p,cs='sRGB',size=None):
    i=D.images.load(p);
    if size: i.scale(size,size); i.filepath_raw=f'{DL}/small_{os.path.basename(os.path.dirname(p))}_{os.path.basename(p)}'; i.file_format='JPEG'; i.save(); q=i.filepath_raw; D.images.remove(i); i=D.images.load(q)
    i.colorspace_settings.name=cs; i.name=os.path.basename(i.filepath); return i

def contour(w,h,r,ns=.9,nc=34,ex=2.35):
    """render script"""
    p=[]; nx,ny=int((w-2*r)/ns)+1,int((h-2*r)/ns)+1
    def cor(cx,cy,a0):
        for i in range(nc):
            a=a0+math.pi/2*i/nc; c,s=math.cos(a),math.sin(a); f=(abs(c)**ex+abs(s)**ex)**(-1/ex); p.append((cx+r*c*f,cy+r*s*f))
    X,Y=w/2-r,h/2-r
    cor(X,Y,0); p+=[(X-2*X*i/nx,h/2) for i in range(nx)]; cor(-X,Y,math.pi/2); p+=[(-w/2,Y-2*Y*i/ny) for i in range(ny)]; cor(-X,-Y,math.pi); p+=[(-X+2*X*i/nx,-h/2) for i in range(nx)]; cor(X,-Y,1.5*math.pi); p+=[(w/2,-Y+2*Y*i/ny) for i in range(ny)]
    P=np.array(p); T=np.roll(P,-1,0)-np.roll(P,1,0); T/=np.linalg.norm(T,axis=1)[:,None]; return P,np.stack([T[:,1],-T[:,0]],1)
def mesh(name,v,f,mats,par=None,smooth=True,col=COL,loc=None):
    me=D.meshes.new(name); me.from_pydata([tuple(float(c)*mm for c in x) for x in v],[],[tuple(int(i) for i in q) for q in f]); me.validate(); me.polygons.foreach_set('use_smooth',[smooth]*len(me.polygons)); o=D.objects.new(name,me); col.objects.link(o)
    for m in (mats if isinstance(mats,(list,tuple)) else [mats]): me.materials.append(m)
    o.parent=par
    if loc: o.location=[c*mm for c in loc]
    return o
def loft(name,ct,rings,mats,par=None,cap0=True,cap1=True,bulge=None,closed=False,**k):
    P,Nn=ct; n=len(P); v=[]; f=[]
    for o,z in rings:
        q=P+Nn*(o if bulge is None else (o+bulge(P,o,z))[:,None] if hasattr(bulge(P,o,z),'shape') else o); v+= [(x,y,z) for x,y in q]
    R=len(rings)
    for i in range(R-1 if not closed else R):
        a,b=i*n,((i+1)%R)*n
        for j in range(n): j2=(j+1)%n; f.append((a+j,a+j2,b+j2,b+j))
    if cap0: f.append(tuple(range(n))[::-1])
    if cap1: f.append(tuple(range((R-1)*n,R*n)))
    return mesh(name,v,f,mats,par,**k)
def arcp(cx,cz,r,a0,a1,n): return [(cx+r*math.cos(math.radians(a0+(a1-a0)*i/n)),cz+r*math.sin(math.radians(a0+(a1-a0)*i/n))) for i in range(n+1)]
def pill(name,w,h,d,bev,mats,par,axis='x',loc=(0,0,0),n=10,r=None,ex=2.0):
    """render script"""
    r=min(w,h)/2-.001 if r is None else r; ct=contour(w,h,r,.6,n,ex); o=loft(name,ct,[(-.6*bev,0),(0,0)][1:]+[(0,d-bev)]+[(-bev+bev*math.cos(a),d-bev+bev*math.sin(a)) for a in (.4,.8,1.2,1.57)]+[(-bev-.06,d)],mats,None)
    R={'x':Matrix(((0,0,1),(1,0,0),(0,1,0))),'-x':Matrix(((0,0,-1),(-1,0,0),(0,1,0))),'-y':Matrix(((1,0,0),(0,0,-1),(0,1,0))),'z':Matrix.Identity(3),'-z':Matrix(((1,0,0),(0,-1,0),(0,0,-1)))}[axis].to_4x4()
    o.data.transform(R); o.data.transform(Matrix.Translation([c*mm for c in loc])); o.parent=par; return o
def cut(o,cs):
    """render script"""
    for c in cs:
        m=o.modifiers.new('cut','BOOLEAN'); m.operation='DIFFERENCE'; m.solver='EXACT'; m.object=c
    bake(o)
    for c in cs: D.objects.remove(c)
def bake(o):
    bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get(); me=D.meshes.new_from_object(o.evaluated_get(dg)); o.modifiers.clear(); old=o.data; o.data=me; D.meshes.remove(old); me.name=o.name
def join(name,obs):
    vs=[];fs=[];b=0
    for o in obs: vs+=[tuple(c/mm for c in v.co) for v in o.data.vertices]; fs+=[tuple(i+b for i in p.vertices) for p in o.data.polygons]; b=len(vs)
    m=obs[0].data.materials[0] if obs[0].data.materials else None; par=obs[0].parent
    for o in obs: D.objects.remove(o)
    r=mesh(name,vs,fs,[m] if m else [],par); return r
def empty(n,par=None,size=.03,col=COL): e=D.objects.new(n,None); e.empty_display_size=size; col.objects.link(e); e.parent=par; return e
def sharp(o,deg=32): o.data.set_sharp_from_angle(angle=math.radians(deg))
def inside(x,z,r,ang0,ang1): pass
def fibres(name,starts,mat,par,rad=(.008,.016),seg=14,step=(.07,.2),curl=.35,flat=True,lift=.02):
    """render script"""
    c=D.curves.new(name,'CURVE'); c.dimensions='3D'; c.bevel_depth=mm*.011; c.bevel_resolution=1; c.use_fill_caps=False
    for (x,y,z,a) in starts:
        s=c.splines.new('POLY'); n=random.randint(seg//2,seg); s.points.add(n-1); cu=random.gauss(0,curl); st=random.uniform(*step); ra=random.uniform(.7,1.4); zz=z
        for i in range(n):
            s.points[i].co=(x*mm,y*mm,zz*mm,1); s.points[i].radius=ra; cu+=random.gauss(0,.12); a+=cu*.5+random.gauss(0,.1); x+=st*math.cos(a); y+=st*math.sin(a); zz=z+lift*abs(math.sin(i*.7+ra*9))*(i/n) if flat else zz+random.gauss(0,.03)
    o=D.objects.new(name,c); COL.objects.link(o); c.materials.append(mat); o.parent=par; return o
def crumbs(name,pts,mat,par):
    vs=[];fs=[]
    for x,y,z,s in pts:
        b=len(vs); d=RNG.normal(size=(9,3)); d/=np.linalg.norm(d,axis=1)[:,None]; d*=s*RNG.uniform(.5,1.,(9,1)); d[:,2]=np.abs(d[:,2])*.55
        import mathutils.bvhtree
        from mathutils import geometry
        import bmesh; bm=bmesh.new(); [bm.verts.new(q) for q in d]; bmesh.ops.convex_hull(bm,input=bm.verts); bm.verts.ensure_lookup_table(); bm.verts.index_update()
        vs+=[(x+q.co.x,y+q.co.y,z+q.co.z) for q in bm.verts]; fs+=[tuple(q.index+b for q in p.verts) for p in bm.faces]; bm.free()
    return mesh(name,vs,fs,mat,par,smooth=False)

def metal(name,col,rough,bands=None,dirt=.6,aniso=0.):
    q=N(name); o=q.obj(); k=q.noise(o,900,3); big=q.noise(o,38,5,.6); edge=q.n('ShaderNodeNewGeometry').outputs['Pointiness']; ao=q.ao(.0012); cre=q.ss(ao,.75,.25)
    c=q.mix(q.mul(cre,dirt),col,(.05,.04,.03)); wear=q.mul(q.ss(edge,.53,.60),q.ss(big,.48,.66)); c=q.mix(wear,c,(.75,.74,.72)); me=1.; r=q.add(rough,q.mul(q.sub(big,.5),.30),q.mul(cre,.3))
    if bands is not None:
        b=bands(q,q.xyz(o)); c=q.mix(b,c,tuple(x*.72 for x in col)); me=q.sub(1.,b); r=q.add(r,q.mul(b,.18))
    p=q.pbsdf(Base_Color=c,Metallic=me,Roughness=r,Normal=q.bump(k,.12,.00002)); return q.end(p)
def plain(name,col,rough,**k):
    q=N(name); o=q.obj(); p=q.pbsdf(Base_Color=q.mix(q.ss(q.noise(o,300,4),.45,.75,0,.35),col,(.10,.09,.075)),Roughness=q.add(rough,q.mul(q.sub(q.noise(o,120,5),.5),.3)),**k); return q.end(p)
def screen_common(q,ui,W,H,GW,GH,R,hands,px,py,gain,black,lcd):
    """render script"""

    ax=q.sub(q.M('ABSOLUTE',q.sub(px,W/2)),W/2-R); ay=q.sub(q.M('ABSOLUTE',q.sub(py,H/2)),H/2-R); mx,my=q.M('MAXIMUM',ax,0.),q.M('MAXIMUM',ay,0.); d=q.sub(q.add(q.M('SQRT',q.add(q.mul(mx,mx),q.mul(my,my))),q.M('MINIMUM',q.M('MAXIMUM',ax,ay),0.)),R); lit=q.ss(d,.03,-.05)
    h=q.n('ShaderNodeSeparateColor'); g=(GW-W)/2; q.put(h.inputs[0],q.tex(hands,q.com(q.M('DIVIDE',q.add(px,g),GW),q.sub(1.,q.M('DIVIDE',q.add(py,(GH-H)/2),GH))),'EXTEND','Linear')); gr,du,sc=h.outputs[0],h.outputs[1],h.outputs[2]
    fc=q.n('ShaderNodeLayerWeight'); fc.inputs[0].default_value=.5; f=q.M('SUBTRACT',1.,fc.outputs['Facing'])

    un=q.noise(q.com(px,py),.021,3.); level=q.add(1.,q.mul(q.sub(un,.5),.10 if lcd else .04))
    if lcd: level=q.mul(level,q.ss(d,.5,-34.,.86,1.))
    blk=q.mix(q.ss(q.noise(q.com(px,py,3.),.012,3.),.35,.75),tuple(black),tuple(b*1.7 for b in black)) if lcd else (*black,1)
    e=q.mix(1.,ui,blk,'ADD'); e=q.mix(1.,e,q.mix(q.ss(f,.15,.80),(.62,.80,1.02) if lcd else (.70,.92,.98),(1.,1.,1.)),'MULTIPLY'); e=q.mix(1.,e,q.mix(q.mul(gr,.55),(1.,1.,1.),(.80,.83,.84)),'MULTIPLY')
    e=q.mix(1.,e,q.mix(q.mul(gr,.9),(0.,0.,0.),tuple(v*2.2 for v in black)),'ADD')
    st=q.mul(gain,q.attr('bright'),lit,level,q.sub(1.,q.mul(q.ss(du,.12,.6),.72)))
    r=q.add(.045,q.mul(q.M('POWER',gr,.8),.34),q.mul(sc,.10)); film=q.add(95.,q.mul(gr,240.))
    p=q.pbsdf(Base_Color=q.mix(lit,(.0035,.0035,.004),(.006,.007,.009)),Roughness=r,IOR=1.50,Emission_Color=e,Emission_Strength=st,Thin_Film_Thickness=film,Thin_Film_IOR=1.33,Normal=q.bump(q.add(q.mul(sc,-.5),q.mul(gr,.12)),.18,.000012))

    dirt=q.n('ShaderNodeBsdfDiffuse'); q.put(dirt.inputs[0],(.42,.39,.35,1)); x=q.n('ShaderNodeMixShader'); q.put(x.inputs[0],q.add(q.mul(q.ss(du,.10,.75),.80),q.mul(gr,.012))); q.t.links.new(p.outputs[0],x.inputs[1]); q.t.links.new(dirt.outputs[0],x.inputs[2]); return x

PW,PH,PT=71.4,147.0,7.9; CASE=1.2; GAP=.06; Z0=CASE+GAP; Z1=Z0+PT; GI=1.05; GW,GH=PW-2*GI,PH-2*GI; DW,DH=65.0,140.6; TIM=dict(x0=6.9,yc=45.2,cw=4.55,ch=9.1,gap=2.1)
def phone_screen_mat():
    q=N('phone_screen_glass'); X,Y,_=q.xyz(q.obj()); px=q.add(q.mul(X,1000.),DW/2); py=q.sub(DH/2,q.mul(Y,1000.)); base=q.tex(img(DL+'/tex/phone_ui.jpg'),q.com(q.M('DIVIDE',px,DW),q.sub(1.,q.M('DIVIDE',py,DH))))

    t=q.M('FLOOR',q.add(q.attr('timer_s'),.002)); sec=q.M('FLOOR',q.add(q.M('MODULO',t,60.),.5)); mi=q.M('FLOOR',q.add(q.M('MODULO',q.M('FLOOR',q.M('DIVIDE',q.add(t,.5),60.)),100.),.5)); dig=[]
    for v in (mi,sec): dig+=[q.M('FLOOR',q.M('DIVIDE',q.add(v,.5),10.)),q.M('FLOOR',q.add(q.M('MODULO',v,10.),.5))]
    T=TIM; u=0.; m=0.; first=True
    for i,dv in enumerate(dig):
        x0=T['x0']+i*T['cw']+(T['gap'] if i>1 else 0); lu=q.M('DIVIDE',q.sub(px,x0),T['cw']); k=q.mul(q.M('GREATER_THAN',lu,.0),q.M('LESS_THAN',lu,1.)); w=q.mul(k,q.M('DIVIDE',q.add(dv,q.M('MINIMUM',q.M('MAXIMUM',lu,.01),.99)),10.)); u,m=(w,k) if first else (q.add(u,w),q.add(m,k)); first=False
    vv=q.sub(1.,q.M('DIVIDE',q.sub(py,T['yc']-T['ch']/2),T['ch'])); a=q.mul(q.tex(img(DL+'/tex/digits.jpg','Non-Color'),q.com(u,vv)),m); base=q.mix(q.ss(a,.12,.88),base,(.62,.76,.71))

    lv=q.attr('level'); ti=q.attr('idle_t'); pit=1.6; cx,cy=DW/2,69.5; ix=q.M('ROUND',q.M('DIVIDE',q.sub(px,cx),pit)); lx=q.sub(q.sub(px,cx),q.mul(ix,pit)); ai=q.M('ABSOLUTE',ix); on=q.M('LESS_THAN',ai,16.5)
    wv=q.n('ShaderNodeTexNoise',noise_dimensions='2D'); q.put(wv.inputs['Vector'],q.com(q.add(q.mul(ix,.83),0.),q.mul(ti,4.2))); wv.inputs['Scale'].default_value=1.; wv.inputs['Detail'].default_value=2.; env=q.M('EXPONENT',q.mul(q.mul(ix,ix),-.0085)); hh=q.add(.05,q.mul(q.mul(lv,8.2),env,q.ss(wv.outputs[0],.28,.74,.06,1.)))
    dy=q.M('MAXIMUM',q.sub(q.M('ABSOLUTE',q.sub(py,cy)),hh),0.); sd=q.sub(q.M('SQRT',q.add(q.mul(lx,lx),q.mul(dy,dy))),.42); bar=q.mul(on,q.ss(sd,.035,-.035)); base=q.mix(q.mul(bar,q.ss(ai,17.,9.,.35,1.)),base,q.mix(q.ss(hh,.1,5.),(.045,.42,.20),(.16,.92,.36)))
    glow=q.mul(on,q.ss(sd,2.4,0.,0.,.09),lv); base=q.mix(glow,base,(.05,.55,.22),'ADD')

    hx,hy=q.sub(px,DW/2),q.sub(py,5.6); rh=q.M('SQRT',q.add(q.mul(hx,hx),q.mul(hy,hy))); base=q.mix(q.ss(rh,1.86,1.80),base,(0.,0.,0.))
    x=screen_common(q,base,DW,DH,GW,GH,6.6,img(DL+'/tex/phone_hands.jpg','Non-Color'),px,py,PHONE_GAIN,(.0011,.0014,.0018),False); return q.end(x)
PHONE_GAIN=1.5; TAB_GAIN=2.1
FRAME=(.60,.64,.68)
def bands(q,c):
    s=lambda a,p,w: q.M('LESS_THAN',q.M('ABSOLUTE',q.sub(q.M('ABSOLUTE',a),p)),w)
    return q.M('MINIMUM',q.add(q.mul(s(c[1],.0592,.00045),q.M('GREATER_THAN',q.M('ABSOLUTE',c[0]),.034)),q.mul(s(c[0],.0235,.00045),q.M('GREATER_THAN',q.M('ABSOLUTE',c[1]),.071))),1.)
ALU=metal('phone_aluminium',FRAME,.33,bands); HOLE=plain('dark_hole',(.006,.006,.007),.6); BTN=metal('phone_button',FRAME,.28)
def backmat():
    q=N('phone_back_glass'); o=q.obj(); return q.end(q.pbsdf(Base_Color=(.36,.44,.50),Roughness=q.add(.38,q.mul(q.noise(o,60,5),.15)),IOR=1.5))
BACK=backmat()
root=empty('phone_root'); ct=contour(PW,PH,11.2)
rim=[(-2.6,Z0),(-1.7,Z0)]+[(-1.35+1.35*math.sin(a),Z0+1.35-1.35*math.cos(a)) for a in np.linspace(.12,1.57,8)]+[(0,Z0+PT*.5)]+[(-1.0+1.0*math.cos(a),Z1-1.0+1.0*math.sin(a)-.06) for a in np.linspace(0,1.42,7)]+[(-1.0,Z1-.06),(-1.0,Z1-.7),(-1.6,Z1-.7)]
body=loft('phone_body',ct,rim,[ALU,HOLE],root); body.data.polygons[-1].material_index=1
back=loft('phone_back',contour(PW-3.2,PH-3.2,9.8),[(-.5,Z0-.004),(-.05,Z0-.004),(0,Z0+.02),(0,Z0+.3)],BACK,root)
ports=[pill('c1',9.0,3.15,6,.01,HOLE,None,'-y',(0,-PH/2+5.5,Z0+PT/2),16)]
hol=[ (s*(9.3+2.55*i),0) for s,n in ((-1,5),(1,5)) for i in range(n)]; hs=[pill('c',1.5,1.5,5,.01,HOLE,None,'-y',(x,-PH/2+4.4,Z0+PT/2),12) for x,_ in hol]
cut(body,ports+hs)
for i,p in enumerate(body.data.polygons):
    c=p.center
    if abs(c.x)<.024 and c.y<-PH/2*mm+.0052 and c.y>-PH/2*mm+.0004 and abs(c.z-(Z0+PT/2)*mm)<.0017: p.material_index=1
sharp(body)
pill('phone_port_tongue',6.5,.7,3.6,.12,HOLE,root,'-y',(0,-PH/2+5.4,Z0+PT/2),8)
for x in (-5.9,5.9): pill('phone_screw',1.35,1.35,.35,.1,BTN,root,'-y',(x,-PH/2+.12,Z0+PT/2),10)
for n,y,l in (('phone_button_up',26,10.4),('phone_button_down',12.6,10.4),('phone_button_side',40,5.2)): pill(n,2.7,l,.95,.32,BTN,root,'-x',(-PW/2+.5,y,Z0+PT/2),14)
pill('phone_button_power',2.7,17.0,.95,.32,BTN,root,'x',(PW/2-.5,22,Z0+PT/2),14)
SCR=phone_screen_mat(); gc=contour(GW,GH,11.2-GI)
scr=loft('phone_screen',gc,[(0,Z1-.65),(0,Z1-.12)]+[(-1.5*(1-math.cos(a)),Z1-.12+.19*math.sin(a)) for a in np.linspace(.2,1.57,8)]+[(-1.9,Z1+.07)],SCR,root); SZ=Z1+.07
for k,v in dict(timer_s=1421.,level=.7,idle_t=0.,bright=1.).items(): scr[k]=v

q=N('phone_lens'); X,Y,_=q.xyz(q.obj()); r_=q.M('SQRT',q.add(q.mul(X,X),q.mul(Y,Y))); LENS=q.end(q.pbsdf(Base_Color=q.mix(q.ss(r_,.00052,.00047),(.003,.003,.004),(.012,.012,.045)),Roughness=.04,Coat_Weight=1.,Coat_Roughness=.03))
le=loft('phone_front_camera',contour(3.1,3.1,1.549,.6,16,2.),[(0,0),(-.1,.004),(-.5,.006)],LENS,root,cap0=False); le.location=(0,(DH/2-5.6)*mm,(SZ+.001)*mm)
loft('phone_earpiece',contour(11.5,.55,.27,.6,8,2.),[(0,SZ-.14),(0,Z1+.012),(-.05,Z1+.014)],HOLE,root,cap0=False).location=(0,(GH/2-.55)*mm,.0)

CB=contour(29,29,7.5); loft('phone_camera_island',CB,[(0,Z0+.1),(0,.55),(-.3,.25),(-.5,.25)][::-1],BTN,root).location=(-(PW/2-19)*mm*-1,(PH/2-19)*mm,0)
for dx,dy in ((-6,6),(6,-6)): loft('phone_back_lens',contour(11.6,11.6,5.79,.6,20,2.),[(0,.5),(0,.12),(-.6,.08),(-.8,.2)][::-1],[LENS],root).location=((PW/2-19+dx)*mm,(PH/2-19+dy)*mm,0)

def casemat():
    q=N('case_yellowed_clear_glass'); o=q.obj(); X,Y,Z=q.xyz(o); cor=q.mul(q.ss(q.M('ABSOLUTE',X),.020,.036),q.ss(q.M('ABSOLUTE',Y),.050,.074)); edge=q.ss(Z,.0035,.0105); n1=q.noise(o,45,5,.6); ye=q.M('MINIMUM',q.add(.30,q.mul(cor,.45),q.mul(edge,.22),q.mul(q.sub(n1,.5),.6)),1.)
    col=q.mix(ye,(.975,.955,.86),(.90,.72,.33)); scr=q.n('ShaderNodeTexNoise'); q.put(scr.inputs['Vector'],q.scale(o,(90.,1500.,700.))); scr.inputs['Detail'].default_value=3.; scx=q.ss(scr.outputs[0],.60,.70); fine=q.noise(o,2200,2)
    cre=q.ss(q.ao(.0008),.62,.2); r=q.add(.10,q.mul(n1,.13),q.mul(scx,.20)); nr=q.bump(q.add(q.mul(fine,.4),q.mul(scx,-.6),q.mul(q.noise(o,160,3),.9)),.20,.00004)
    g=q.pbsdf(Base_Color=col,Roughness=r,IOR=1.49,Transmission_Weight=1.,Normal=nr); gr=q.pbsdf(Base_Color=(.16,.115,.06),Roughness=.8); x=q.n('ShaderNodeMixShader'); q.put(x.inputs[0],q.add(q.mul(cre,q.ss(n1,.42,.68),.22),q.mul(q.ss(q.noise(o,700,3),.66,.75),.10))); q.t.links.new(g.outputs[0],x.inputs[1]); q.t.links.new(gr.outputs[0],x.inputs[2])
    lp=q.n('ShaderNodeLightPath'); tr=q.n('ShaderNodeBsdfTransparent'); q.put(tr.inputs[0],q.mix(.35,(1.,1.,1.),col)); y=q.n('ShaderNodeMixShader'); q.put(y.inputs[0],lp.outputs['Is Shadow Ray']); q.t.links.new(x.outputs[0],y.inputs[1]); q.t.links.new(tr.outputs[0],y.inputs[2]); return q.end(y)
CASEM=casemat()
def sbox(x,a,b,s): return np.clip((x-a)/s+.5,0,1)*np.clip((b-x)/s+.5,0,1)
smo=lambda t:t*t*(3-2*t)
def bulge(P,o,z):
    if o<.45: return np.zeros(len(P))
    out=np.zeros(len(P)); cx=np.clip((np.abs(P[:,0])-(PW/2-10.5))/8,0,1); cy=np.clip((np.abs(P[:,1])-(PH/2-10.5))/8,0,1); zt=smo(float(np.clip((z-.6)/1.6,0,1)))*smo(float(np.clip((10.1-z)/1.3,0,1))); out+=.75*smo(np.minimum(cx,cy))*zt
    zb=smo(float(np.clip((2.6-abs(z-(Z0+PT/2)))/1.0,0,1)))
    for s,a,b in ((-1,20.4,31.6),(-1,7.0,18.2),(-1,37.0,43.),(1,13.2,30.8)): out+=.65*zb*smo(sbox(P[:,1],a,b,1.2))*(P[:,0]*s>PW/2-.5)
    return out
ci=[(-3.,CASE),(-1.9,CASE)]+[(-1.5+(1.5+GAP)*math.sin(a),CASE+1.55-1.55*math.cos(a)) for a in np.linspace(.15,1.57,8)]+[(GAP,z) for z in np.linspace(3.6,Z1-1.3,8)]+[(GAP-.03,Z1-.95),(-.16,Z1-.52),(-.36,Z1-.12),(-.42,Z1+.12),(-.46,Z1+.42)]
co=[(-.36,Z1+.66),(-.10,Z1+.80),(.25,Z1+.82),(.62,Z1+.66),(.95,Z1+.30),(1.18,Z1-.25),(1.30,Z1-1.0)]+[(1.33,z) for z in np.linspace(Z1-1.7,2.4,14)]+[(1.33-1.9*(1-math.cos(a)),1.9-1.9*math.sin(a)) for a in np.linspace(.15,1.45,8)]+[(-1.2,0),(-3.,0)]
case=loft('phone_case',ct,ci+co,CASEM,root,bulge=bulge)
cs=[pill('c',12.6,6.4,12,.01,CASEM,None,'-y',(0,-PH/2+3.,Z0+PT/2),14)]+[pill('c',14.5,4.6,12,.01,CASEM,None,'-y',(x,-PH/2+3.,Z0+PT/2),14) for x in (-15.6,15.6)]+[loft('c',CB,[(1.2,-1),(1.2,1.25)],CASEM,None)]
cs[-1].location=((PW/2-19)*mm,(PH/2-19)*mm,0); cut(case,cs); sharp(case,38)

LINT=[]
for n_,c_ in (('lint_white',(.62,.60,.56)),('lint_grey',(.16,.17,.20)),('lint_red',(.45,.05,.05))): q=N(n_); LINT.append(q.end(q.pbsdf(Base_Color=c_,Roughness=.8,Subsurface_Weight=.25,Subsurface_Scale=.0002)))
CRUMB=plain('crumb_dust',(.36,.29,.20),.85)
def along(ct,n,off,z,jit=.12,zj=.1,bias=None):
    P,Nn=ct; r=[]
    for _ in range(n):
        while True:
            i=random.randrange(len(P))
            if bias is None or random.random()<bias(P[i]): break
        t=math.atan2(-Nn[i][0],Nn[i][1]); p=P[i]+Nn[i]*(off+random.gauss(0,jit)); r.append((p[0],p[1],z+random.uniform(-zj,zj),t+random.gauss(0,.5)+(math.pi if random.random()<.5 else 0)))
    return r
cornerish=lambda p:.25+.75*(abs(p[0])>PW/2-9 and abs(p[1])>PH/2-14)
fibres('phone_lint_lip',along(ct,34,-1.02,SZ+.0,.18,.02,cornerish),LINT[0],root); fibres('phone_lint_lip_grey',along(ct,20,-1.2,SZ+.0,.25,.02),LINT[1],root)
fibres('phone_lint_side',along(ct,26,.0,Z1-.30,.02,.10,cornerish),LINT[1],root,lift=.0,curl=.05)
fibres('phone_lint_screen',[(-14,38,SZ+.02,.6),(9,-31,SZ+.02,2.2),(24,12,SZ+.02,1.2),(-26,-52,SZ+.02,.2)],LINT[0],root,seg=20,step=(.16,.34),lift=.12); fibres('phone_lint_red',[(18.5,47,SZ+.02,2.7)],LINT[2],root,seg=22,step=(.2,.3),lift=.2)
crumbs('phone_crumbs',[(x,y,SZ,abs(random.gauss(.0,.07))+.03) for x,y,_,_ in along(ct,120,-1.25,0,.3,0)]+[(x,y,Z1-.18,random.uniform(.03,.07)) for x,y,_,_ in along(ct,60,-.14,0,.03,0)],CRUMB,root)

TW,TH,TT=248.0,178.4,6.0; XW,XH=232.6,162.2; tr=empty('tablet_root'); tilt=empty('tablet_tilt',tr); LEAN=60.
SAL=(96.,51.5,136.,77.9)
def tablet_screen_mat():
    q=N('tablet_screen_glass'); X,Y,_=q.xyz(q.obj()); px=q.add(q.mul(X,1000.),XW/2); py=q.sub(TH/2+XH/2,q.mul(Y,1000.)); base=q.tex(img(DL+'/tex/map_ui.jpg'),q.com(q.M('DIVIDE',px,XW),q.sub(1.,q.M('DIVIDE',py,XH))))

    sx,sy=(SAL[0]+SAL[2])/2,(SAL[1]+SAL[3])/2; bx=q.sub(q.M('ABSOLUTE',q.sub(px,sx)),(SAL[2]-SAL[0])/2); by=q.sub(q.M('ABSOLUTE',q.sub(py,sy)),(SAL[3]-SAL[1])/2); dx,dy=q.M('MAXIMUM',bx,0.),q.M('MAXIMUM',by,0.); bd=q.M('SQRT',q.add(q.mul(dx,dx),q.mul(dy,dy))); sa=q.attr('salon')
    base=q.mix(q.mul(sa,q.M('EXPONENT',q.mul(bd,-.22))),base,(.55,.075,.22),'ADD')

    cx=q.mul(q.attr('dot_u'),XW); cy=q.mul(q.sub(1.,q.attr('dot_v')),XH); rx,ry=q.sub(px,cx),q.sub(py,cy); r=q.M('SQRT',q.add(q.mul(rx,rx),q.mul(ry,ry))); br=q.add(.5,q.mul(.5,q.M('SINE',q.mul(q.attr('breath'),2*math.pi)))); br=q.ss(br,0.,1.)
    R1=q.add(5.0,q.mul(br,3.6)); hal=q.mul(q.ss(q.sub(r,R1),.12,-.12),q.add(.16,q.mul(br,.20))); base=q.mix(hal,base,(.05,.85,.16)); base=q.mix(q.mul(q.M('EXPONENT',q.mul(q.mul(r,r),-.030)),q.add(.05,q.mul(br,.20))),base,(.05,.9,.15),'ADD')
    base=q.mix(q.ss(r,4.5,3.0,0.,.45),base,(0.,.015,.004)); base=q.mix(q.ss(r,3.36,3.26),base,(.90,.97,.90)); base=q.mix(q.ss(r,2.62,2.52),base,q.mix(br,(.035,.62,.10),(.09,1.05,.17)))
    LW,LH=26.,7.6; lu=q.M('DIVIDE',q.sub(rx,4.6),LW); lv=q.add(.5,q.M('DIVIDE',ry,-LH)); la=q.n('ShaderNodeSeparateColor'); q.put(la.inputs[0],q.tex(img(DL+'/tex/label.jpg','Non-Color'),q.com(lu,lv))); ok=q.mul(q.M('GREATER_THAN',lu,0.),q.M('LESS_THAN',lu,1.),q.M('GREATER_THAN',lv,0.),q.M('LESS_THAN',lv,1.))
    base=q.mix(q.mul(ok,la.outputs[1],.80),base,(.010,.022,.016)); base=q.mix(q.mul(ok,q.ss(la.outputs[0],.12,.88)),base,(.42,1.,.46))
    x=screen_common(q,base,XW,XH,TW-3.0,TH-3.0+1.0,5.0,img(DL+'/tex/tablet_hands.jpg','Non-Color'),px,py,TAB_GAIN,(.0026,.0031,.0042),True); return q.end(x)
TALU=metal('tablet_aluminium',(.46,.47,.49),.36); tc=contour(TW,TH,10.8,1.6); sh=lambda o:setattr(o,'location',(0,TH/2*mm,0))
trim=[(-3,0),(-1.2,0)]+[(-1.+1.*math.sin(a),1.-1.*math.cos(a)) for a in np.linspace(.2,1.57,6)]+[(0,TT/2)]+[(-.5+.5*math.cos(a),TT-.55+.5*math.sin(a)) for a in np.linspace(0,1.5,6)]+[(-.72,TT-.05),(-.74,TT-.8),(-1.6,TT-.8)]
tb=loft('tablet_body',tc,trim,[TALU,HOLE],tilt); tb.data.polygons[-1].material_index=1
hc=[pill('c',1.15,1.15,4,.01,HOLE,None,'x' if s>0 else '-x',(s*(TW/2-2.4),y0+i*2.35,TT/2-.1),8) for s in (-1,1) for y0 in (-66.,46.) for i in range(9)]+[pill('c',3.1,8.9,7,.01,HOLE,None,'x',(TW/2-5.4,0,TT/2-.1),12)]; cut(tb,hc)
for p in tb.data.polygons:
    c=p.center
    if TW/2*mm-.0056<abs(c.x)<TW/2*mm-.0003 and abs(c.z-(TT/2-.1)*mm)<.0016 and (abs(c.y)<.0047 or abs(abs(c.y)-.0566)<.0115): p.material_index=1
sharp(tb); sh(tb)
TS=tablet_screen_mat(); ts=loft('tablet_screen',contour(TW-1.5,TH-1.5,10.05,1.6),[(-.02,TT-.75),(-.02,TT-.02)]+[(-.22+.2*math.cos(a),TT-.02+.09*math.sin(a)) for a in (.4,.8,1.2,1.57)]+[(-.4,TT+.07)],TS,tilt)

for v in ts.data.vertices: v.co.y+=TH/2*mm
for k,v in dict(dot_u=.42,dot_v=.44,breath=0.,idle_t=0.,salon=0.,bright=1.).items(): ts[k]=v
l2=loft('tablet_front_camera',contour(2.6,2.6,1.299,.6,14,2.),[(0,0),(-.1,.004),(-.4,.006)],LENS,tilt,cap0=False); l2.location=(0,(TH-4.3)*mm,(TT+.071)*mm)
for n,x,l in (('tablet_button_up',-92,10.5),('tablet_button_down',-79,10.5)):
    o=pill(n,l,2.2,.75,.25,TALU,tilt,'z',(0,0,0),12); o.data.transform(Matrix.Rotation(-math.pi/2,4,'X')); o.data.transform(Matrix.Translation((x*mm,(TH-.35)*mm,TT/2*mm)))
o=pill('tablet_button_power',15.,2.4,.7,.2,TALU,tilt,'z',(0,0,0),12); o.data.transform(Matrix.Rotation(-math.pi/2,4,'X')); o.data.transform(Matrix.Translation((104*mm,(TH-.35)*mm,TT/2*mm)))
tilt.location=(0,0,2.35*mm); tilt.rotation_euler=(math.radians(LEAN),0,0)

def covermat(name,col,img_,k):
    q=N(name); uv=q.n('ShaderNodeTexCoord').outputs['UV']; u,v,_=q.xyz(uv); nt=q.n('ShaderNodeNormalMap'); nt.inputs[0].default_value=.55; mp=q.n('ShaderNodeMapping'); q.put(mp.inputs[0],uv); mp.inputs['Scale'].default_value=(k,k,1); q.put(nt.inputs['Color'],q.tex(img(DL+f'/ph/{img_}/nor_gl.jpg','Non-Color',1024),mp.outputs[0],'REPEAT','Linear'))
    fold=q.attr_geo('fold'); o=q.obj(); n1=q.noise(o,55,6,.6); n2=q.noise(o,420,4); wr=q.mul(fold,q.ss(n2,.42,.60)); po=q.n('ShaderNodeNewGeometry').outputs['Pointiness']; ed=q.mul(q.ss(po,.53,.62),q.ss(n1,.40,.62)); c=q.mix(q.ss(n1,.35,.7,0.,.55),col,tuple(x*.62 for x in col)); c=q.mix(q.mul(fold,.35),c,tuple(x*1.35+.02 for x in col)); c=q.mix(q.M('MAXIMUM',q.mul(wr,.55),q.mul(ed,.5)),c,(.42,.37,.31)); c=q.mix(q.mul(q.ss(q.ao(.004),.7,.2),.55),c,(.03,.025,.02))
    cr=q.noise(q.scale(uv,(9.,700.,1.)),1.,4,.6); nn=q.bump(q.mul(cr,fold),.5,.0003,nt.outputs[0]); return q.end(q.pbsdf(Base_Color=c,Roughness=q.add(.42,q.mul(n1,.2),q.mul(wr,.2)),Normal=nn,Sheen_Weight=.05))
N.attr_geo=lambda s,name: s.n('ShaderNodeAttribute',attribute_type='GEOMETRY',attribute_name=name).outputs['Fac']
PU=covermat('cover_leatherette',(.052,.085,.115),'fabric_leather_01',7.); MF=covermat('cover_microfibre',(.16,.17,.18),'cotton_jersey',9.)
def cover():
    a=V((math.cos(math.radians(LEAN)),math.sin(math.radians(LEAN)))); nf=V((-a.y,a.x)); B=V((0.,2.35)); th=2.0
    P=[B+nf*(TT-.9)-a*1.05,B-a*1.15+nf*.6,V((2.2,1.02)),V((60.5,1.02)),B+a*58.5-nf*1.12,B+a*2.8-nf*1.12]; R=[0,1.2,1.6,2.6,2.4,0]; pts=[]; fold=[]
    for i,p in enumerate(P):
        if not R[i]: pts.append(p); fold.append(0.); continue
        u,w=(P[i-1]-p).normalized(),(P[i+1]-p).normalized(); an=u.angle(w); l=min(R[i]/math.tan(an/2),7.5); s,e=p+u*l,p+w*l
        for k in range(13): t=k/12; pts.append(s*(1-t)**2+p*2*t*(1-t)+e*t*t); fold.append(math.sin(math.pi*t)**.5 if 0<t<1 else 0.)
    q=[];g=[]
    for (p,f),(p2,f2) in zip(zip(pts,fold),list(zip(pts,fold))[1:]):
        n=max(1,int((p2-p).length/3.2)); q+=[p.lerp(p2,k/n) for k in range(n)]; g+=[f+(f2-f)*k/n for k in range(n)]
    q.append(pts[-1]); g.append(0.); nx=96; Wd=TW-1.; vs=[];uv=[];L=0.; tot=[0.]
    for p,p2 in zip(q,q[1:]): tot.append(tot[-1]+(p2-p).length)
    for i,p in enumerate(q):
        for j in range(nx+1):
            x=-Wd/2+Wd*j/nx; t=(j/nx-.5)*2; zz=p.y; yy=p.x; flr=max(0.,min(1.,(p.x-12)/30))*(1 if zz<6 else 0)
            yy+= .35*math.sin(j*.31+i*.05)*g[i]; vs.append((x+.25*math.sin(tot[i]*.09),yy,max(zz,1.02) if zz<3 else zz+.0)); uv.append((x/Wd+.5,tot[i]/Wd))
    f=[(i*(nx+1)+j,(i+1)*(nx+1)+j,(i+1)*(nx+1)+j+1,i*(nx+1)+j+1) for i in range(len(q)-1) for j in range(nx)]
    o=mesh('tablet_cover',vs,f,[PU,MF],tr); me=o.data; ul=me.uv_layers.new(name='UVMap')
    for lp in me.loops: ul.data[lp.index].uv=uv[lp.vertex_index]
    at=me.attributes.new('fold','FLOAT','POINT'); vg=o.vertex_groups.new(name='th')
    for i,fv in enumerate(g):
        for j in range(nx+1): k=i*(nx+1)+j; at.data[k].value=fv; vg.add([k],1.-.42*fv,'REPLACE')
    m=o.modifiers.new('thick','SOLIDIFY'); m.thickness=th*mm; m.offset=0; m.use_even_offset=False; m.material_offset=1; m.material_offset_rim=0; m.vertex_group='th'
    m=o.modifiers.new('round','BEVEL'); m.width=.55*mm; m.segments=3; m.limit_method='ANGLE'; m.angle_limit=math.radians(50); bake(o); return o,q
cv,cpath=cover()
fibres('tablet_lint',[(random.uniform(-110,110),random.uniform(12,165),TT+.09,random.random()*6) for _ in range(16)],LINT[0],tilt,seg=16,step=(.1,.3),lift=.1)
P_,N_=contour(TW-1.5,TH-1.5,10.05,1.6); crumbs('tablet_crumbs',[(x,y+TH/2,TT+.07,random.uniform(.03,.10)) for x,y,_,_ in along((P_,N_),70,-1.,0,.8,0)],CRUMB,tilt)
root.location=(-.166,-.052,0); root.rotation_euler=(0,0,math.radians(13)); tr.location=(.055,.0,0); tr.rotation_euler=(0,0,math.radians(-6))

top=empty('phone_tablet_origin',None,.05); root.parent=top; tr.parent=top
import phone_tablet_anim as pt; pt.defaults()

def stage():
    n=420; sz=1.1; y,x=np.mgrid[-sz/2:sz/2:n*1j,-sz/2:sz/2:n*1j]; z=np.zeros_like(x); r=np.random.default_rng(3)
    for _ in range(46):
        a=r.normal(.5,.75); c=r.uniform(-.5,.5,2); u=(x-c[0])*math.cos(a)+(y-c[1])*math.sin(a); v=-(x-c[0])*math.sin(a)+(y-c[1])*math.cos(a)+.03*np.sin(u*9+r.random()*6); w=r.uniform(.006,.022); L=r.uniform(.08,.3); z+=r.uniform(.002,.0085)*np.exp(-np.abs(v/w)**1.7)*np.exp(-(u/L)**4)
    z+=.006*np.sin(x*7+1)*np.cos(y*6)

    def rect(o,w,h,cy=0): M=o.matrix_world.inverted(); X=M[0][0]*x+M[0][1]*y+M[0][3]; Y=M[1][0]*x+M[1][1]*y+M[1][3]-cy; return np.maximum(np.abs(X)-w/2,np.abs(Y)-h/2)
    bpy.context.view_layer.update()
    for d in (rect(root,.074,.150),rect(tr,.248,.066,.028)): k=np.clip(d/.03,0,1); k=k*k*(3-2*k); z=z*k+(-.0005)*(1-k)
    f=[(i*n+j,i*n+j+1,(i+1)*n+j+1,(i+1)*n+j) for i in range(n-1) for j in range(n-1)]
    q=N('test_sheet'); o=q.obj(); mp=q.scale(o,(6.,6.,6.)); nm=q.n('ShaderNodeNormalMap'); q.put(nm.inputs['Color'],q.tex(img(DL+'/ph/rough_linen/nor_gl.jpg','Non-Color',1024),mp,'REPEAT','Linear')); m=q.end(q.pbsdf(Base_Color=(.60,.57,.53),Roughness=.85,Sheen_Weight=.2,Normal=nm.outputs[0]))
    return mesh('test_sheet',[(a/mm,b/mm,c/mm) for a,b,c in zip(x.ravel(),y.ravel(),z.ravel())],f,m,col=STAGE)
stage()
def light(n,loc,to,size,pw,col):
    l=D.lights.new(n,'AREA'); l.shape='RECTANGLE'; l.size,l.size_y=size; l.energy=pw; l.color=col; o=D.objects.new(n,l); STAGE.objects.link(o); o.location=loc; o.rotation_euler=(V(to)-V(loc)).to_track_quat('-Z','Y').to_euler(); return o
light('test_key',(-.75,.95,.62),(-.08,0,0),(.24,.18),3.0,(1.,.70,.42)); light('test_fill',(1.2,-1.0,1.3),(0,0,0),(1.2,1.2),.7,(.62,.78,1.))
w=D.worlds.new('test_dark'); S.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.004,.005,.007,1)
def cam(n,loc,to,lens,foc=None,fs=5.6):
    c=D.cameras.new(n); c.lens=lens; c.clip_start=.01; o=D.objects.new(n,c); STAGE.objects.link(o); o.location=loc; o.rotation_euler=(V(to)-V(loc)).to_track_quat('-Z','Y').to_euler(); c.dof.use_dof=True; c.dof.focus_distance=(V(foc or to)-V(loc)).length; c.dof.aperture_fstop=fs; return o
C1=cam('test_cam_both',(-.40,-1.05,.50),(-.03,.01,.045),85,(-.10,-.02,.05),8); cam('test_cam_phone',(-.20,-.50,.34),(-.158,-.045,.01),90,(-.163,-.06,.01),8); cam('test_cam_edge',(-.40,-.32,.09),(-.185,-.105,.008),100,(-.185,-.11,.009),9); cam('test_cam_tablet',(.10,-.66,.24),(.045,-.0,.085),90,(.045,.03,.08),8); cam('test_cam_side',(.80,-.10,.12),(.17,.03,.045),75,(.17,.03,.03),8)
S.camera=C1; S.render.engine='CYCLES'; S.cycles.samples=64; S.cycles.max_bounces=12; S.cycles.transmission_bounces=10; S.cycles.transparent_max_bounces=12; S.cycles.caustics_reflective=False; S.cycles.sample_clamp_indirect=4.; S.render.resolution_x,S.render.resolution_y=1920,1080; S.view_settings.view_transform='AgX'

bpy.context.view_layer.update()
def size(o,par):
    M=par.matrix_world.inverted()@o.matrix_world; c=np.array([(M@v.co)[:] for v in o.data.vertices])/mm; return c.min(0).round(2),c.max(0).round(2)
for o,p in ((body,root),(scr,root),(case,root),(tb,tilt),(ts,tilt),(cv,tr),(tb,tr)):
    import bmesh; bm=bmesh.new(); bm.from_mesh(o.data); vol=bm.calc_volume(signed=True)*1e9; ne=sum(1 for e in bm.edges if not e.is_manifold); bm.free(); print('CHK',o.name,*size(o,p),'vol mm3',round(vol),'open edges',ne,'faces',len(o.data.polygons))
for i in D.images:
    if i.users: i.pack()
for i in list(D.images):
    if not i.users: D.images.remove(i)
bpy.ops.wm.save_as_mainfile(filepath=OUT,compress=True); print('SAVED',OUT,os.path.getsize(OUT)//1024,'KB')
