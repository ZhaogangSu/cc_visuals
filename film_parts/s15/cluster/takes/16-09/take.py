

import sys,os; ROOT=os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))); sys.path.insert(0,ROOT+'/cluster/lib')
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import s16 as K, text3d as T, look, water16 as W, scans16 as SC, swap_casket as SW, cup as CUPLIB
import bpy, bmesh, math, random, time
_t0=time.time()
def TIC(w): print('TIC',w,round(time.time()-_t0,1),flush=True)
from mathutils import Vector as V, Matrix, noise
HERE=os.path.dirname(os.path.abspath(__file__)); D=bpy.data
K.setup(690, stage='后'); K.mood(level=.62, side=.05)
K.append('props_1603.blend',['ROSES_BARE','PHOTO_FRAME'])
K.append('hearse_casket.blend',['PETALS'])
SC.replace(); TIC('scans')
try:
    import hats16 as H; H.place_all(clear=[(2.9,-.6,.85)])
except Exception as e: print('NO HATS',e)
TIC('hats'); S=bpy.context.scene; COL=D.collections.new('S1609'); S.collection.children.link(COL); R=random.Random(1609)
D.objects['Wilson的咖啡杯'].hide_render=True

C=V((2.9,-.6,0)); A=.2; RT=V((-math.cos(A),-math.sin(A),0)); N=V((-math.sin(A),math.cos(A),0)); Z=V((0,0,1)); TOP=.318
def P(r,v,h): return C+RT*r+N*v+Z*h
FACE=(math.pi/2,0,math.pi+A)

def mat(name,col=(.8,.8,.8),rough=.5,metal=0,trans=0,ior=1.45,emi=None,es=0,sss=0,coat=0,alpha=1,bump=0,bscale=40):
    m=D.materials.new('S1609_'+name); m.use_nodes=True; nt=m.node_tree; b=nt.nodes['Principled BSDF'].inputs
    b['Base Color'].default_value=(*col,1); b['Roughness'].default_value=rough; b['Metallic'].default_value=metal; b['Transmission Weight'].default_value=trans; b['IOR'].default_value=ior
    b['Subsurface Weight'].default_value=sss; b['Coat Weight'].default_value=coat; b['Alpha'].default_value=alpha
    if emi:
        b['Emission Color'].default_value=(*emi,1); oi=nt.nodes.new('ShaderNodeObjectInfo'); sp=nt.nodes.new('ShaderNodeSeparateColor'); mu=nt.nodes.new('ShaderNodeMath'); mu.operation='MULTIPLY'; mu.inputs[1].default_value=es
        nt.links.new(oi.outputs['Color'],sp.inputs[0]); nt.links.new(sp.outputs[0],mu.inputs[0]); nt.links.new(mu.outputs[0],b['Emission Strength'])
    if bump:
        tc=nt.nodes.new('ShaderNodeTexCoord'); nz=nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value=bscale; nz.inputs['Detail'].default_value=6; bp=nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=bump; bp.inputs['Distance'].default_value=.002
        nt.links.new(tc.outputs['Object'],nz.inputs['Vector']); nt.links.new(nz.outputs[0],bp.inputs['Height']); nt.links.new(bp.outputs[0],b['Normal'])
    return m
def obj(name,bm,m,loc=(0,0,0),smooth=True):
    me=D.meshes.new(name); bm.to_mesh(me); bm.free()
    if smooth:
        for p in me.polygons: p.use_smooth=True
    for x in (m if isinstance(m,(list,tuple)) else [m]): me.materials.append(x)
    o=D.objects.new(name,me); COL.objects.link(o); o.location=loc; return o
def lin(o,path=None):
    for c in K.fcurves(o):
        for k in c.keyframe_points: k.interpolation='LINEAR'
def basis(x,y,z,o): return Matrix(((x.x,y.x,z.x,o.x),(x.y,y.y,z.y,o.y),(x.z,y.z,z.z,o.z),(0,0,0,1)))

ON,OFF=96,234
CALM=366
UPF,DOWNF=414,456

TOP=.324; CUP=P(-.135,-.02,TOP); BLACK=184
def node(nt,t,**k):
    n=nt.nodes.new(t)
    for a,v in k.items(): setattr(n,a,v)
    return n
def mth(nt,op,a,b=None,c=None):
    n=node(nt,'ShaderNodeMath',operation=op)
    for i,x in enumerate((a,b,c)):
        if x is None: continue
        if hasattr(x,'links'): nt.links.new(x,n.inputs[i])
        else: n.inputs[i].default_value=x
    return n.outputs[0]
def tools(nt):
    tc=node(nt,'ShaderNodeTexCoord'); L=nt.links
    def tex(scale,det=4,stretch=None,rot=(0,0,0),src='Object',rough=.55,dist=0):
        n=node(nt,'ShaderNodeTexNoise'); n.inputs['Scale'].default_value=scale; n.inputs['Detail'].default_value=det; n.inputs['Roughness'].default_value=rough; n.inputs['Distortion'].default_value=dist; v=tc.outputs[src]
        if stretch: mp=node(nt,'ShaderNodeMapping'); mp.vector_type='TEXTURE'; mp.inputs['Rotation'].default_value=rot; mp.inputs['Scale'].default_value=stretch; L.new(v,mp.inputs[0]); v=mp.outputs[0]
        L.new(v,n.inputs['Vector']); return n.outputs[0]
    def ramp(x,a,b_,c=0,d=1):
        m=node(nt,'ShaderNodeMapRange',interpolation_type='SMOOTHSTEP'); L.new(x,m.inputs[0])
        for i,v in enumerate((a,b_,c,d)): m.inputs[i+1].default_value=v
        return m.outputs[0]
    def mix(f,a,b_,mode='MIX'):
        m=node(nt,'ShaderNodeMix',data_type='RGBA',blend_type=mode)
        for k,v in((0,f),(6,a),(7,b_)):
            if hasattr(v,'links'): L.new(v,m.inputs[k])
            else: m.inputs[k].default_value=v if k==0 else (*v,1)
        return m.outputs[2]
    def bump(h,d,st=1,nrm=None):
        n=node(nt,'ShaderNodeBump'); n.inputs['Distance'].default_value=d; n.inputs['Strength'].default_value=st; L.new(h,n.inputs['Height'])
        if nrm: L.new(nrm,n.inputs['Normal'])
        return n.outputs[0]
    return tc,tex,ramp,mix,bump
def val(nt,name,keys,interp='LINEAR'):
    n=node(nt,'ShaderNodeValue',name=name)
    for f,v in keys: n.outputs[0].default_value=v; n.outputs[0].keyframe_insert('default_value',frame=f)
    if interp=='LINEAR': lin(nt)
    return n.outputs[0]
def bake(o,fr,loc,rot): o.location=loc; o.rotation_euler=rot; o.keyframe_insert('location',frame=fr); o.keyframe_insert('rotation_euler',frame=fr)
cup=CUPLIB.cup(COL); import numpy as np
im_=D.images['CUP_ART']; Wp,Qp=im_.size; px=np.empty(Wp*Qp*4,np.float32); im_.pixels.foreach_get(px); px=px.reshape(Qp,Wp,4); yy_,xx_=np.mgrid[0:Qp,0:Wp]; uu,vv=xx_/Wp,yy_/Qp; CIR=.236
sx_=np.rint(xx_+Wp*(.0040*np.sin(2*np.pi*uu+.7)+.0022*np.sin(6*np.pi*uu+2)+.0010*np.sin(vv*9+uu*40))).astype(int)%Wp; sy_=np.clip(np.rint(yy_+Qp*np.sin(np.pi*vv)*(.011*np.sin(2*np.pi*uu+1.1)+.006*np.sin(4*np.pi*uu+.4))),0,Qp-1).astype(int); px=px[sy_,sx_].copy()
rub=np.clip(.5+.5*np.sin(uu*23+np.sin(vv*7)*1.3)*np.cos(vv*11+uu*9),0,1)**3*(.10+.22*np.exp(-((uu-.72)/.035)**2-((vv-.45)/.16)**2)); px[...,:3]+=(np.array((.80,.78,.72),np.float32)-px[...,:3])*rub[...,None]*(px[...,0:1]<.5)
def tint(a,c): px[...,:3]*=1-np.clip(a,0,1)[...,None]*(1-np.array(c,np.float32))
wob_=.0011*np.sin(vv*31)+.0006*np.sin(vv*83+1); dd=np.abs(uu-(.170+wob_))/((.0010+.0007*np.clip((.60-vv)*6+.3,0,1))/CIR); run=(vv>.40)&(vv<1.0)
tint(np.where(run,np.clip(1.25-dd,0,1)*.42+np.exp(-((dd-.9)/.22)**2)*.38,0),(.40,.24,.12)); ell=np.hypot((uu-.170)*CIR/.0022,(vv-.398)*.092/.0032); tint(np.clip(1.1-ell,0,1)*.5+np.exp(-((ell-1)/.16)**2)*.55,(.36,.21,.10))
for u0,v0,r0 in((.655,.80,.0045),(.70,.30,.003),(.735,.62,.0016),(.618,.20,.0012)): e_=np.hypot((uu-u0)*CIR,(vv-v0)*.092)/r0+.10*np.sin(np.arctan2(vv-v0,(uu-u0)*2.5)*3+u0*90); tint(np.clip(1.05-e_,0,1)*.16+np.exp(-((e_-1)/.10)**2)*.28,(.52,.36,.20))
tint(np.clip(1-vv/.11,0,1)**1.5*.55,(.55,.47,.38)); im_.pixels.foreach_set(px.ravel()); im_.update()
for c_ in cup.children:
    if c_.name.startswith('CUP_WALL'):
        for v in c_.data.vertices:
            u_=(math.atan2(v.co.y,v.co.x)/(2*math.pi))%1; h_=v.co.z/.092; g_=0
            for uc,hc,am in((.712,.52,.0026),(.505,.60,.0017),(.655,.34,.0011)): g_+=math.exp(-(((u_-uc)*CIR/.010)**2+((h_-hc)*.092/.015)**2))*am-math.exp(-(((u_-uc)*CIR/.022)**2+((h_-hc)*.092/.028)**2))*am*.35
            r_=math.hypot(v.co.x,v.co.y); v.co.x*=1-g_/r_; v.co.y*=1-g_/r_
CROT=math.pi/2+A-.655*2*math.pi+.09
CM=D.materials[cup['coffee']].node_tree

def shake(f):
    a=.30+.10*math.sin(f*.077)*math.sin(f*.17)
    if f>CALM-14: a*=max(0,1-(f-CALM+14)/34)
    for f0,q,t_ in((ON-9,.75,18),(240,.10,20),(263,.14,14),(DOWNF,.9,13)):
        if f>=f0: a+=q*math.exp(-(f-f0)/t_)
    return a
VA,VP=(CM.nodes[k].outputs[0] for k in('AMP','PHASE'))
for f in range(1,691): VA.default_value=.42*shake(f)**1.5+.004; VA.keyframe_insert('default_value',frame=f); VP.default_value=-f*.62; VP.keyframe_insert('default_value',frame=f)
lin(CM)
LIFT=[(UPF,V(),0),(UPF+4,Z*.004,.012),(UPF+10,Z*.085+N*.035,-.05),(UPF+16,Z*.26+N*.16-RT*.03,-.16),(DOWNF-16,Z*.26+N*.16-RT*.03,-.09),(DOWNF-8,Z*.075+N*.03,-.03),(DOWNF-2,Z*.005,-.02),(DOWNF+1,V(),0),(691,V(),0)]
def lift(f):
    if f<=UPF: return V(),0
    for a_,b_ in zip(LIFT,LIFT[1:]):
        if a_[0]<=f<=b_[0]: t=(f-a_[0])/(b_[0]-a_[0]); t=t*t*(3-2*t); return a_[1].lerp(b_[1],t),a_[2]+(b_[2]-a_[2])*t
for f in range(1,692):
    a=shake(f); w_=f*1.95; o_,t_=lift(f); bake(cup,f,CUP+o_+V((.00030*a*math.sin(w_),.00026*a*math.cos(w_*.93),.00022*a*abs(math.sin(w_)))),(RT.x*t_+.005*a*math.sin(w_),RT.y*t_+.004*a*math.cos(w_*1.07),CROT))
lin(cup)
surf=next(o for o in cup.children if o.name.startswith('COFFEE_SURFACE')); bub=[o for o in cup.children if o.name.startswith('COFFEE_BUBBLE')]; z0=surf.location.z
for f,z_,k in((1,z0,1),(UPF+18,z0,1),(UPF+19,z0-.0065,.958),(690,z0-.0065,.958)): surf.location.z=z_; surf.scale=(k,k,1); surf.keyframe_insert('location',index=2,frame=f); surf.keyframe_insert('scale',frame=f)
for o in bub:
    p0=o.location.copy()
    for f,z_,k in((1,p0.z,1),(UPF+18,p0.z,1),(UPF+19,p0.z-.0065,.955)): o.location=(p0.x*k,p0.y*k,z_); o.keyframe_insert('location',frame=f)
lin(surf)
SIPA=math.pi/2+A+.45-CROT; stain=mat('stain',(.17,.080,.032),.30,alpha=.55); bm=bmesh.new(); rows=[]
for i in range(25):
    a=SIPA-.34+.68*i/24; e=math.sin(math.pi*i/24)**.5; rows.append([bm.verts.new((math.cos(a)*q_,math.sin(a)*q_,z_)) for q_,z_ in((.0440,.0922),(.0459,.0932),(.0476,.0923),(.0477-.0013*e,.0912-.0035*e))])
for a_,b_ in zip(rows,rows[1:]):
    for j in range(3): bm.faces.new((a_[j],b_[j],b_[j+1],a_[j+1]))
o=obj('LIP_MARK',bm,stain); o.parent=cup
for f,h in((1,True),(UPF+18,False)): o.hide_render=h; o.keyframe_insert('hide_render',frame=f)
for i,o in enumerate([o for o in cup.children if o.name.startswith('CUP_DEW')]):
    a=math.atan2(o.location.y,o.location.x)
    if abs((a-SIPA+math.pi)%(2*math.pi)-math.pi)<.42:
        for f,h in((1,False),(UPF+18,True)): o.hide_render=h; o.keyframe_insert('hide_render',frame=f)

ST=CUPLIB.steam(cup,COL,n=3,strength=1.)
for i,o in enumerate(ST):
    o.parent=None; o.location=CUP+Z*(CUPLIB.FILL+.002)+N*((i-1)*.010)+RT*((i-1)*.005); nd=o.data.materials[0].node_tree.nodes; q_=0.
    for f in range(1,560,3):
        still=max(0,min(1,(f-CALM)/34)) if f<DOWNF else max(0,min(1,(f-DOWNF-8)/40)); q_+=.1*(1.25-.75*still)
        gate=1 if f<UPF+4 else max(0,1-(f-UPF-4)/26) if f<DOWNF+2 else min(.9,(f-DOWNF-2)/22)
        nv=lambda s_,k: noise.noise(V((f/30*s_,k*3.7,.4)))
        for k,v_ in(('T',q_+i*3.7),('LEAN',(1.5*nv(1.7,20+i)+.55*nv(4.2,40+i))*(1-.93*still)),('S',(.50,.30,.20)[i]*(1+.8*nv(1.1,30+i)*(1-still)+.25*still)*gate)): nd[k].outputs[0].default_value=v_; nd[k].outputs[0].keyframe_insert('default_value',frame=f)
    lin(o.data.materials[0].node_tree); o.hide_render=False; o.keyframe_insert('hide_render',frame=1); o.hide_render=True; o.keyframe_insert('hide_render',frame=545)
TIC('cup')

water=mat('water',(1,1,1),.01,trans=1,ior=1.33)
def blob(name,loc,size,m,seed,rough=.25,sub=4,flat=0):
    bm=bmesh.new(); bmesh.ops.create_icosphere(bm,subdivisions=sub,radius=1)
    for v in bm.verts:
        n=v.co.normalized(); k=1+rough*noise.noise(n*1.7+V((seed*3.1,0,0)))+rough*.5*noise.noise(n*5+V((0,seed*2.3,0))); c=n*k; c.z=max(c.z,-flat) if flat else c.z; v.co=V((c.x*size[0],c.y*size[1],c.z*size[2]))
    return obj(name,bm,m,loc)

PC,PY=(.055,.045),.13
DROPS=[(263,.040,.078,.0080),(283,-.050,.030,.0100)]
lid=D.materials.new('S1609_lid'); lid.use_nodes=True; nt=lid.node_tree; b=nt.nodes['Principled BSDF'].inputs; L=nt.links; tc,ntex,ramp,mix,bump=tools(nt)
def sep(vec): s_=node(nt,'ShaderNodeSeparateXYZ'); L.new(vec,s_.inputs[0]); return s_.outputs
X=sep(tc.outputs['Object']); cx=mth(nt,'SUBTRACT',X[0],PC[0]); cy=mth(nt,'ADD',X[1],PC[1]); ca,sa=math.cos(PY),math.sin(PY)
u=mth(nt,'ADD',mth(nt,'MULTIPLY',cx,ca),mth(nt,'MULTIPLY',cy,sa)); w=mth(nt,'SUBTRACT',mth(nt,'MULTIPLY',cy,ca),mth(nt,'MULTIPLY',cx,sa))
ex=mth(nt,'MAXIMUM',mth(nt,'SUBTRACT',mth(nt,'ABSOLUTE',u),.0357-.0105),0); ey=mth(nt,'MAXIMUM',mth(nt,'SUBTRACT',mth(nt,'ABSOLUTE',w),.0733-.0105),0)
dist=mth(nt,'SUBTRACT',mth(nt,'SQRT',mth(nt,'ADD',mth(nt,'MULTIPLY',ex,ex),mth(nt,'MULTIPLY',ey,ey))),.0105); dist=mth(nt,'ADD',dist,mth(nt,'MULTIPLY',mth(nt,'SUBTRACT',ntex(130),.5),.0022))
inside=mth(nt,'SUBTRACT',1,ramp(dist,-.0012,.0006)); dry=mth(nt,'MULTIPLY',inside,val(nt,'dry',[(1,0),(ON+6,0),(ON+7,1),(690,1)]))
for f0,r,v,rad in DROPS:
    dx=mth(nt,'SUBTRACT',X[0],r); dy=mth(nt,'ADD',X[1],v); q=mth(nt,'SQRT',mth(nt,'ADD',mth(nt,'MULTIPLY',dx,dx),mth(nt,'MULTIPLY',dy,dy))); q=mth(nt,'ADD',q,mth(nt,'MULTIPLY',mth(nt,'SUBTRACT',ntex(190,2),.5),.006))
    g_=val(nt,f'drop{f0}',[(1,-.02),(f0-1,-.02),(f0+1,rad*.75),(f0+6,rad),(690,rad*1.12)]); dry=mth(nt,'MULTIPLY',dry,ramp(mth(nt,'SUBTRACT',q,g_),-.0006,.0009))
q=mth(nt,'SQRT',mth(nt,'ADD',mth(nt,'POWER',mth(nt,'SUBTRACT',X[0],-.135),2),mth(nt,'POWER',mth(nt,'ADD',X[1],-.02),2))); cring=mth(nt,'MULTIPLY',ramp(mth(nt,'ABSOLUTE',mth(nt,'SUBTRACT',mth(nt,'ADD',q,mth(nt,'MULTIPLY',mth(nt,'SUBTRACT',ntex(80),.5),.0016)),.0302)),.0016,.0006),ramp(ntex(45,3),.34,.50))
patch=ramp(ntex(9,5),.30,.42); wet=mth(nt,'MULTIPLY',mth(nt,'SUBTRACT',1,dry),mth(nt,'ADD',.55,mth(nt,'MULTIPLY',patch,.45)))
sc_=ramp(ntex(700,1,(30,1,1),(0,0,.5)),.70,.75)
for an,k_ in((-.35,760),(1.25,620),(.12,980),(2.2,840),(.8,1300)): sc_=mth(nt,'MAXIMUM',sc_,mth(nt,'MULTIPLY',ramp(ntex(k_,1,(34,1,1),(0,0,an)),.69,.76),.6))
dirt=ramp(ntex(14,8,rough=.68,dist=.6),.42,.68)
salt=mth(nt,'MULTIPLY',mth(nt,'MULTIPLY',ramp(ntex(5.5,6,rough=.7),.55,.68),ramp(ntex(420,4,rough=.7),.50,.62)),.55)
gr=mix(dirt,(.150,.158,.160),(.060,.056,.047)); gr=mix(mth(nt,'MULTIPLY',sc_,.30),gr,(.26,.27,.27)); wt=mix(1.0,gr,(.34,.35,.36),'MULTIPLY'); wt=mix(salt,wt,(.24,.25,.25)); gr=mix(1.0,gr,(.55,.55,.56),'MULTIPLY'); L.new(mix(mth(nt,'MULTIPLY',cring,.8),mix(wet,gr,wt),(.050,.021,.008)),b['Base Color'])
L.new(mth(nt,'ADD',mth(nt,'SUBTRACT',.60,mth(nt,'MULTIPLY',wet,.50)),mth(nt,'MULTIPLY',mth(nt,'MULTIPLY',ntex(45,5),mth(nt,'SUBTRACT',1,wet)),.25)),b['Roughness'])
L.new(bump(mth(nt,'MULTIPLY',wet,1.0),.0007,.5,bump(mth(nt,'MULTIPLY',sc_,-1.0),.0005,.7,bump(ntex(480,3),.00025,.6,bump(ntex(11,3),.004,.35)))),b['Normal'])
bm=bmesh.new(); rl=random.Random(309); per=[]
for sx,sy,q0_ in((1,1,0),(-1,1,90),(-1,-1,180),(1,-1,270)):
    cx_,cy_=sx*(.416-.030),sy*(.266-.030); arc=[(cx_+.030*math.cos(math.radians(q0_+k*5)),cy_+.030*math.sin(math.radians(q0_+k*5)),math.cos(math.radians(q0_+k*5)),math.sin(math.radians(q0_+k*5))) for k in range(19)]; per+=arc
fine=[]
for k in range(len(per)):
    a=per[k]; b_n=per[(k+1)%len(per)]; m=max(1,int(math.hypot(a[0]-b_n[0],a[1]-b_n[1])/.004)); fine+=[tuple(a[e]+(b_n[e]-a[e])*h/m for e in range(4)) for h in range(m)]
nick=[(rl.uniform(-.42,.42),rl.choice((-.266,.266)),rl.uniform(.004,.013),rl.uniform(.0012,.0034)) for _ in range(34)]+[(rl.choice((-.416,.416)),rl.uniform(-.26,.26),rl.uniform(.004,.013),rl.uniform(.0012,.0034)) for _ in range(20)]+[(.404,.254,.016,.004),(-.404,.254,.012,.003)]
rings_=[]
for ins,z_,g_ in((.004,-.005,.3),(.0012,-.0038,.6),(0,-.001,1),(.0004,.0014,1),(.0013,.0033,1),(.0028,.0045,.8),(.0046,.0050,.25)):
    row=[]
    for x_,y_,nx_,ny_ in fine:
        d_=sum(am*math.exp(-((x_-a)**2+(y_-b2)**2)/(w2*w2)) for a,b2,w2,am in nick)+.00035*noise.noise(V((x_*60,y_*60,2)))+.0005*noise.noise(V((x_*9,y_*9,7))); h_=ins+max(0,d_)*g_; row.append(bm.verts.new((x_-nx_*h_,y_-ny_*h_,z_-max(0,d_)*.35*g_*(ins<.0046))))
    rings_.append(row)
for a,b_n in zip(rings_,rings_[1:]):
    for k in range(len(a)): bm.faces.new((a[k],a[(k+1)%len(a)],b_n[(k+1)%len(a)],b_n[k]))
bm.faces.new(rings_[-1]); bm.faces.new(rings_[0][::-1])
o=obj('LID',bm,lid,smooth=True)
for p_ in o.data.polygons:
    if len(p_.vertices)>8: p_.use_smooth=False
def local(r,v): dx,dy=r-PC[0],-v+PC[1]; return dx*ca+dy*sa,dy*ca-dx*sa
def out_rect(r,v): a_,b_=local(r,v); return max(abs(a_)-.0357,abs(b_)-.0733)

_b=bmesh.new(); bmesh.ops.create_icosphere(_b,subdivisions=2,radius=1); _bv=[v.co.copy() for v in _b.verts]; _bf=[[v.index for v in f.verts] for f in _b.faces]; _b.free()
def beads(name,pts,m=water):
    vs=[];fs=[]
    for p,s in pts:
        k=len(vs); y_=R.uniform(.8,1.2); vs+=[(p.x+v.x*s,p.y+v.y*s*y_,p.z+v.z*s*.55) for v in _bv]; fs+=[[q+k for q in f] for f in _bf]
    me=D.meshes.new(name); me.from_pydata(vs,[],fs); me.materials.append(m); me.polygons.foreach_set('use_smooth',[True]*len(fs)); o=D.objects.new(name,me); COL.objects.link(o); return o
pts=[(R.uniform(-.40,.40),R.uniform(-.25,.25),min(.0032,.0005+R.expovariate(1/.0006))) for _ in range(1700)]; pts=[q for q in pts if math.hypot(q[0]+.135,q[1]+.02)>.032]; pts=[q for q in pts if out_rect(q[0],q[1])<.004 or noise.noise(V((q[0]*8+3,q[1]*8,1.7)))+.35*noise.noise(V((q[0]*27,q[1]*27,5)))>.02+R.uniform(-.12,.12)]
beads('BEADS',[(P(r,v,TOP+s*.1),s) for r,v,s in pts if out_rect(r,v)>s])
wiped=beads('BEADS_WIPED',[(P(r,v,TOP+s*.1),s) for r,v,s in pts if out_rect(r,v)<=s])
for f,h in((1,False),(ON-2,True)): wiped.hide_render=h; wiped.keyframe_insert('hide_render',frame=f)
edge=[]
for i in range(210):
    t=R.uniform(0,2*(.0714+.1466)); a_,b_=(t-.0357,-.0733) if t<.0714 else (.0357,t-.0714-.0733) if t<.218 else (t-.218-.0357,.0733) if t<.2894 else (-.0357,t-.2894-.0733)
    k=.0009; a_+=math.copysign(k,a_) if abs(a_)>.0356 else 0; b_+=math.copysign(k,b_) if abs(b_)>.0732 else 0
    s=R.uniform(.0006,.0017); edge.append((P(PC[0]+a_*ca-b_*sa,PC[1]-(a_*sa+b_*ca),TOP+s*.1),s))
eo=beads('BEADS_EDGE',edge)
for f,h in((1,True),(ON+4,False)): eo.hide_render=h; eo.keyframe_insert('hide_render',frame=f)
scale_m=mat('scale',(.50,.54,.55),.18,metal=.25,alpha=.34,coat=.8)
vs=[];fs=[]
for i in range(60):
    r,v=(R.gauss(-.02,.10),R.gauss(.07,.07)) if i<45 else (R.uniform(-.38,.38),R.uniform(-.24,.24))
    if out_rect(r,v)<.004 or math.hypot(r+.135,v+.02)<.035: continue
    if noise.noise(V((r*6+9,v*6,4.1)))<R.uniform(-.05,.30): continue
    p=P(r,v,TOP+.0003); q=R.uniform(.0014,.0030); a0=R.uniform(0,6.28); tx_,ty_=R.uniform(-.16,.16),R.uniform(-.16,.16); k=len(vs); vs.append((p.x,p.y,p.z+q*.18))
    for j in range(14): a_=a0+j*6.2832/14; e=q*(1+.10*math.cos(3*(a_-a0))); x_,y_=math.cos(a_)*e,math.sin(a_)*e*.86; vs.append((p.x+x_,p.y+y_,p.z+max(0,x_*tx_+y_*ty_)+.0001))
    fs+=[(k,k+1+j,k+1+(j+1)%14) for j in range(14)]
me=D.meshes.new('SCALES'); me.from_pydata(vs,[],fs); me.materials.append(scale_m); me.polygons.foreach_set('use_smooth',[True]*len(fs)); COL.objects.link(D.objects.new('SCALES',me))

for k,(f0,r,v,rad) in enumerate(DROPS):
    p=P(r,v,TOP); d=blob(f'MELT_{k}',p,(.0034,.0034,.0046),water,120+k,rough=.04,sub=3)
    for q in range(9): t=(8-q)/30; d.location=p+Z*(2.3*t+4.9*t*t); d.keyframe_insert('location',frame=f0-q)
    lin(d)
    for f,h in((1,True),(f0-8,False),(f0+1,True)): d.hide_render=h; d.keyframe_insert('hide_render',frame=f)
    for j in range(16):
        s=R.uniform(.0007,.0016); a_=R.uniform(0,6.283); vx=R.uniform(.12,.34); vz=R.uniform(.5,1.05); T1=int(2*vz/9.81*30)+1; c=blob(f'CROWN_{k}_{j}',p,(s,s,s),water,140+j,rough=.03,sub=1)
        for q in range(T1+1): t=q/30; c.location=p+V((math.cos(a_)*vx*t,math.sin(a_)*vx*t,max(s*.2,vz*t-4.9*t*t))); c.keyframe_insert('location',frame=f0+q)
        lin(c)
        for f,h in((1,True),(f0,False)): c.hide_render=h; c.keyframe_insert('hide_render',frame=f)
TIC('lid')

with D.libraries.load(ROOT+'/cluster/hero/cupphone.blend',link=False) as (a_,b_): b_.collections=['HERO_cupphone']
COL.children.link(b_.collections[0]); hp=D.objects['cupphone']; SC9=D.objects['cupphone_screen']; SC9.data.materials[0].node_tree.nodes['SCREEN'].image=D.images.load(HERE+'/screen9.png'); D.images['screen9.png'].pack()
ux=(RT*math.cos(PY)-N*math.sin(PY)).normalized(); uy=(-RT*math.sin(PY)-N*math.cos(PY)).normalized()
phone=D.objects.new('PHONE16',None); COL.objects.link(phone); phone.rotation_mode='QUATERNION'; hp.parent=phone; hp.location=(0,.0733,.0001); hp.rotation_euler=(math.radians(hp['rest_rx']),0,0)
PB=P(*PC,TOP)-uy*.0733
def phkey(f,off,pitch=0,yaw=0,roll=0):
    M=basis(ux,uy,Z,V()); q=(Matrix.Rotation(yaw,4,'Z')@M@Matrix.Rotation(pitch,4,'X')@Matrix.Rotation(roll,4,'Y')).to_quaternion(); phone.location=PB+off; phone.rotation_quaternion=q; phone.keyframe_insert('location',frame=f); phone.keyframe_insert('rotation_quaternion',frame=f)
for f,o_,p,y,r in((1,N*.42+RT*.30+Z*.20,.35,-.35,.1),(ON-34,N*.42+RT*.30+Z*.20,.35,-.35,.1),(ON-16,N*.075+RT*.05+Z*.022,.12,-.12,.03),(ON-10,N*.050+RT*.030+Z*.0012,.012,-.08,0),(ON-2,N*.010+RT*.006,0,-.02,0),(ON+2,V(),0,0,0),
                  (OFF-3,V(),0,0,0),(OFF+3,N*.004+Z*.002,.03,.01,0),(OFF+12,N*.11+RT*.07+Z*.09,.30,.10,-.06),(OFF+24,N*.46+RT*.34+Z*.30,.50,.35,-.2)): phkey(f,o_,p,y,r)
rd=D.lights.new('PHONE_GLOW','AREA'); rd.shape='RECTANGLE'; rd.size=.05; rd.size_y=.05; rd.color=(1,.10,.07); plo=D.objects.new('PHONE_GLOW',rd); COL.objects.link(plo); plo.parent=phone; plo.location=(0,.09,.012); plo.rotation_euler=(math.pi,0,0); plo.visible_camera=False; plo.visible_glossy=False

for f,v in((1,.55),(150,.55),(152,.30),(154,.55),(171,.55),(172,.18),(174,.50),(177,.50),(178,.10),(180,.42),(BLACK-1,.40),(BLACK,.07),(BLACK+2,.10),(BLACK+3,0),(690,0)): SC9['screen_power']=v; SC9.keyframe_insert('["screen_power"]',frame=f); rd.energy=.10*v; rd.keyframe_insert('energy',frame=f)
for o_ in(SC9,rd): lin(o_)

for fn_ in os.listdir(T.FONTS):
    for ch_ in range(33,0x2E80): T._W.setdefault((chr(ch_),fn_),.5)
T.speak('他','你是 Wilson 吗？','Are you Wilson?',start=16,dur=58)
T.speak('Wilson','还剩9%的电。',"It's at 9 percent.",start=ON+2,dur=58)
T.speak('Wilson','对不起。','Sorry.',start=ON+64,dur=40)
T.speak('他','你把他安安全全送到这里来了。','You brought him here safely.',start=270,dur=84)
T.speak('他','谢谢你。','Thank you.',start=362,dur=46)
T.narr('从来没有人因为一辆车，跟他说过谢谢。',DOWNF+22,DOWNF+130)

ptr=random.Random(77)
solew=mat('print_wet',(.012,.013,.014),.09,ior=1.6)
crumb=mat('print_slush',(.62,.70,.76),.32,sss=.0)
def outline(kind):
    if kind=='pointed': return [[(-.030,-.150),(-.034,-.118),(-.031,-.090),(.031,-.090),(.034,-.118),(.030,-.150)],[(-.026,-.052),(-.037,-.005),(-.045,.045),(-.041,.090),(-.026,.128),(-.005,.160),(.005,.160),(.026,.128),(.041,.090),(.045,.045),(.037,-.005),(.026,-.052)]]
    if kind=='lady': return [[(-.013,-.115),(-.013,-.092),(.013,-.092),(.013,-.115)],[(-.020,-.030),(-.031,.020),(-.034,.060),(-.024,.098),(-.008,.118),(.008,.118),(.024,.098),(.034,.060),(.031,.020),(.020,-.030)]]
    return [[(.047*(1+.12*math.sin(a)-.10*math.exp(-((math.sin(a)+.25)/.3)**2))*math.copysign(abs(math.cos(a))**.8,math.cos(a)),.135*math.copysign(abs(math.sin(a))**.9,math.sin(a))) for a in [i*2*math.pi/30 for i in range(30)]]]
_c=bmesh.new(); bmesh.ops.create_icosphere(_c,subdivisions=1,radius=1); _cv=[v.co.copy() for v in _c.verts]; _cf=[[v.index for v in f.verts] for f in _c.faces]; _c.free()
def printmesh(kind,seed):
    r=random.Random(f'{kind}{seed}'); vs=[];fs=[]
    for poly in outline(kind):
        n=len(poly); ar=sum(poly[i][0]*poly[(i+1)%n][1]-poly[(i+1)%n][0]*poly[i][1] for i in range(n)); poly=poly[::-1] if ar<0 else poly
        for i in range(n):
            (x0,y0),(x1,y1)=poly[i],poly[(i+1)%n]; L_=math.hypot(x1-x0,y1-y0)
            for _ in range(max(1,int(L_/.0045))):
                t=r.random(); o_=r.uniform(0,.013)+(r.expovariate(60) if r.random()<.2 else 0); nx,ny=(y1-y0)/L_,-(x1-x0)/L_; s_=r.uniform(.0014,.0055); k=len(vs); cx_,cy_=x0+(x1-x0)*t+nx*o_,y0+(y1-y0)*t+ny*o_
                vs+=[(cx_+v.x*s_*r.uniform(.6,1.4),cy_+v.y*s_*r.uniform(.6,1.4),.003+v.z*s_*.55) for v in _cv]; fs+=[[q+k for q in f] for f in _cf]
    n0=len(fs)
    for poly in outline(kind): k=len(vs); vs+=[(x_,y_,.0009) for x_,y_ in poly]; fs.append(list(range(k,len(vs))))
    me=D.meshes.new('PRINT_'+kind); me.from_pydata(vs,[],fs); me.materials.append(crumb); me.materials.append(solew); me.polygons.foreach_set('material_index',[0]*n0+[1]*(len(fs)-n0)); me.polygons.foreach_set('use_smooth',[True]*len(fs)); return me
PMESH={k:[printmesh(k,i) for i in range(3)] for k in('pointed','lady','cloth')}
W.reset()
W.puddle(center=(.75,5.15),size=(1.1,.75),seed=9,depth=.004,oil=.3,scales=8,petals=2,rough=.45)
W.puddle(center=(-.85,8.85),size=(1.55,1.05),seed=4,depth=.005,scales=9,ice=5)
W.puddle(center=(-2.95,8.95),size=(1.6,.9),seed=5,depth=.004,ice=8)
W.film(-4.2,4.4,-7.5,12.6,cover=.14,seed=6,depth=.0026)
def walk(kind,soft,path,stride,w_):
    q=[(-900+i*8,x_,y_) for i,(x_,y_) in enumerate(path)]
    for f_,x_,y_,yaw,side in W.footsteps(q,kind=kind,stride=stride,seed=len(path),wet=1.,dry=400.,spray=0.):
        o=D.objects.new('STEP_'+soft,ptr.choice(PMESH[soft])); COL.objects.link(o); o.location=(x_,y_,.0008); o.rotation_euler.z=yaw; o.scale=(side,1,1)
walk('oxford','pointed',[(-.55,46),(-.75,30),(-.62,18),(-.55,11),(.05,7.4),(.36,5.0)],.70,0)
walk('heel','lady',[(-13.6,-14.6),(-11.6,-11.4),(-8.6,-7.6),(-5.6,-3.6),(-3.35,.2),(-2.45,3.0),(-1.55,4.45),(-.55,4.72),(.05,4.80)],.54,0)
walk('clothshoe','cloth',[(-1.3,-60),(-1.4,-30),(-1.65,-8),(-1.62,-2),(-1.45,-.4),(-1.62,1.6),(-1.42,3.4),(-.95,4.15),(-.30,4.30),(.22,4.48)],.47,0)
src=[o for o in D.collections['PETALS'].all_objects if o.type=='MESH']
for o in src: o.hide_render=True
for i in range(140):
    y_=3.95+ptr.expovariate(1/1.25) if i<118 else ptr.uniform(7,30); x_=ptr.gauss(.35,.30+.05*min(6,y_-3.9))
    o=D.objects.new('PETAL_LYING',ptr.choice(src).data); COL.objects.link(o); k=ptr.uniform(1.1,1.7); o.scale=(k,k,k); o.location=(x_,y_,.003); o.rotation_euler=(ptr.uniform(-.15,.15),ptr.uniform(-.15,.15),ptr.uniform(0,6.28))

def stall():
    r=random.Random(169); X0,X1,Y0,Y1=-4.75,-2.32,4.05,12.4; gone=[]; bpy.context.view_layer.update()
    for o in list(S.objects):
        if o.name.startswith(('LOOK','S16_HAZE','CEIL')): continue
        if o.type=='EMPTY' and o.instance_type!='COLLECTION': continue
        if o.type not in('MESH','EMPTY'): continue
        q=[o.matrix_world@V(c) for c in o.bound_box] if o.type=='MESH' else [o.matrix_world.translation]; lo=V([min(c[k] for c in q) for k in range(3)]); hi=V([max(c[k] for c in q) for k in range(3)]); c=(lo+hi)/2
        if X0<c.x<X1 and Y0<c.y<Y1 and lo.z<2.2 and max(hi.x-lo.x,hi.y-lo.y)<4.6 and hi.z>.04: o.hide_render=True; o.hide_viewport=True; gone.append(o.name)
    print("STALL cleared",len(gone),sorted({g.split(".")[0] for g in gone if not g.startswith("HAT")}))
    SC._load(); foam=mat('foam',(.66,.67,.66),.62,bump=.5,bscale=90); riser=mat('riser',(.10,.105,.11),.45,metal=.6); icem=D.materials.get('碎冰') or D.materials['SCANMAT_water_ice']
    bm=bmesh.new(); L_,W_,H_,t=.60,.40,.21,.030
    def loop(a,b,z,rad): return [bm.verts.new((sx*(a-rad)+rad*math.cos(q),sy*(b-rad)+rad*math.sin(q),z)) for sx,sy,q0 in((1,1,0),(-1,1,90),(-1,-1,180),(1,-1,270)) for q in [math.radians(q0+k*22.5) for k in range(5)]]
    rows=[loop(L_/2-.012,W_/2-.012,0,.03),loop(L_/2,W_/2,H_-.01,.035),loop(L_/2-.006,W_/2-.006,H_,.03),loop(L_/2-t+.004,W_/2-t+.004,H_,.02),loop(L_/2-t,W_/2-t,H_-.008,.02),loop(L_/2-t-.01,W_/2-t-.01,.03,.02)]
    for a,b in zip(rows,rows[1:]):
        for i in range(20): bm.faces.new((a[i],a[(i+1)%20],b[(i+1)%20],b[i]))
    bm.faces.new(rows[-1]); boxm=D.meshes.new('S1609_FOAM'); bm.to_mesh(boxm); bm.free(); boxm.materials.append(foam)
    ice=[]
    for s_ in range(4):
        vs=[];fs=[]; n,k=34,22
        for i in range(n):
            for j in range(k): u,v=(i/(n-1)-.5)*(L_-2*t-.004),(j/(k-1)-.5)*(W_-2*t-.004); p=V((u*30,v*30,s_*7)); vs.append((u,v,.165+.012*noise.noise(p*.4)+.012*noise.noise(p*1.3)+.007*noise.noise(p*3)))
        fs=[(i*k+j,(i+1)*k+j,(i+1)*k+j+1,i*k+j+1) for i in range(n-1) for j in range(k-1)]
        for _ in range(170):
            u,v=r.uniform(-.25,.25),r.uniform(-.155,.155); q=r.uniform(.006,.014); b0=len(vs); vs+=[(u+c.x*q*r.uniform(.7,1.3),v+c.y*q*r.uniform(.7,1.3),.172+c.z*q) for c in _cv]; fs+=[[a+b0 for a in f] for f in _cf]
        me=D.meshes.new(f'S1609_ICE{s_}'); me.from_pydata(vs,[],fs); me.materials.append(icem); ice.append(me)
    FC=[('snapper',.40,5),('mackerel',.32,8),('squid',.30,7),('cod',.47,4)]; src={}
    for kd,_,_ in FC: src[kd]=next((o for o in D.objects if o.type=='MESH' and o.data.name==SC.FISH[kd]),None)
    print('STALL fish',{k:(v.name if v else None) for k,v in src.items()})
    def new(n,me,loc,rot=(0,0,0),sc=1): o=D.objects.new(n,me); COL.objects.link(o); o.location=loc; o.rotation_euler=rot; o.scale=(sc,)*3; return o
    bm=bmesh.new(); bmesh.ops.create_cube(bm,size=1); cube=D.meshes.new('S1609_RISER'); bm.to_mesh(cube); bm.free(); cube.materials.append(riser)
    ROWS=[(-2.62,.42),(-3.06,.58),(-3.50,.74),(-3.94,.90),(-4.38,1.06)]; ny=12
    for x_,z_ in ROWS: o=new('RISER',cube,(x_,Y0+.30+(ny-1)*.33+.02,z_/2)); o.scale=(.45,ny*.665,z_-.012)
    for j in range(ny):
        for i,(x_,z_) in enumerate(ROWS):
            kd,ln,cnt=FC[(j//3+(1 if i>=3 and j%6>2 else 0))%4]; y_=Y0+.35+j*.665; tilt=.10; yaw=math.pi/2+r.gauss(0,.025)
            if r.random()<.05: continue
            root=D.objects.new('S1609_BOX',None); COL.objects.link(root); root.location=(x_+r.gauss(0,.008),y_+r.gauss(0,.012),z_+.02); root.rotation_euler=(0,0,yaw)
            for me in(boxm,r.choice(ice)): new('STALL_'+me.name,me,(0,0,0)).parent=root
            f=src[kd]
            if not f: continue
            C=[v.co for v in f.data.vertices]; e=[max(c[k] for c in C)-min(c[k] for c in C) for k in range(3)]; ax=max(range(3),key=lambda k:e[k]); th=min(range(3),key=lambda k:e[k]); mid=V([(max(c[k] for c in C)+min(c[k] for c in C))/2 for k in range(3)])
            ux=V([1.0 if k==ax else 0. for k in range(3)]); uz=V([1.0 if k==th else 0. for k in range(3)]); uy_=uz.cross(ux); flat_=Matrix((ux,uy_,uz)).to_4x4()
            for n_ in range(cnt):
                sc_=ln/e[ax]*r.uniform(.88,1.06); a=r.gauss(0,.09)+(math.pi if r.random()<.25 else 0); across=ln<.36
                if across: X_=((n_+.5)/cnt-.5)*(L_-.10); Y_=r.gauss(0,.012); a+=math.pi/2
                else: X_=r.gauss(0,.015); Y_=((n_+.5)/cnt-.5)*(W_-.09)
                m_=Matrix.Translation((X_,Y_,.176+.5*e[th]*sc_*.75+.012*(n_%2)))@Matrix.Rotation(a,4,'Z')@Matrix.Rotation(r.gauss(0,.10),4,'X')@Matrix.Scale(sc_,4)@flat_@Matrix.Translation(-mid)
                o=D.objects.new('STALL_FISH',f.data); COL.objects.link(o); o.parent=root; o.matrix_local=m_
                for p_,q_ in zip(o.material_slots,f.material_slots):
                    if q_.link=='OBJECT': p_.link='OBJECT'; p_.material=q_.material

    bulb=mat('bulb',(1,.62,.28),.4,emi=(1,.60,.26),es=26); wire=mat('wire',(.02,.02,.02),.6); cap=mat('bulbcap',(.03,.03,.03),.5); bm=bmesh.new(); bmesh.ops.create_uvsphere(bm,u_segments=20,v_segments=14,radius=.034)
    for v in bm.verts: v.co.z*=1.18
    bme=D.meshes.new('S1609_BULB'); bm.to_mesh(bme); bm.free(); bme.materials.append(bulb); bme.polygons.foreach_set('use_smooth',[True]*len(bme.polygons)); em=bulb.node_tree.nodes['Principled BSDF'].inputs['Emission Strength']; pts_=[]
    for f,q in((470,0),(500,26),(640,26),(664,0)): em.default_value=q; em.keyframe_insert('default_value',frame=f)
    for i in range(9):
        y_=Y0+.25+i*.98; z_=2.30+.05*math.sin(i*2.1); pts_+=[(-2.95,y_-.49,z_+.27),(-2.95+.01*math.sin(i),y_,z_+.17)]; new('BULB',bme,(-2.95,y_,z_)); c_=new('BULBCAP',cube,(-2.95,y_,z_+.075)); c_.scale=(.035,.035,.085); c_.active_material=riser
        l_=light(f'BULB_{i}','POINT',(-2.95,y_,z_-.07),(-2.95,y_,0),20,(1,.62,.30),.035)
        for f,q in((470,0),(500,20),(640,20),(664,0)): l_.data.energy=q; l_.data.keyframe_insert('energy',frame=f)
    cu=D.curves.new('S1609_WIRE','CURVE'); cu.dimensions='3D'; cu.bevel_depth=.006; sp=cu.splines.new('NURBS'); sp.points.add(len(pts_)-1); sp.use_endpoint_u=True; cu.materials.append(wire)
    for a,p in zip(sp.points,pts_): a.co=(*p,1)
    COL.objects.link(D.objects.new('S1609_WIRE',cu))

b_=D.objects['BODY']; bm=bmesh.new(); bm.from_mesh(b_.data); im=[i for i,m in enumerate(b_.data.materials) if m and m.name.startswith('H_interior')]; mw=b_.matrix_world
bmesh.ops.delete(bm,geom=[q for q in bm.faces if q.material_index in im and all(3.5<(mw@v.co).y<3.8 and 1.26<(mw@v.co).z<1.38 for v in q.verts)],context='FACES'); bm.to_mesh(b_.data); bm.free()
D.objects['THROW'].hide_render=True; D.objects['ROSES_BARE_ROOT'].parent=D.objects['CASKET_ROOT']; FR=D.objects['FRAME_ROOT']; FR.location=(-.225,3.235,.752); FR.rotation_euler=(0,0,math.pi+.10)
D.objects['运鱼推车'].delta_location=(1.45,.2,0)
SW.swap(); TIC('casket')
for o in (list(D.collections['CASKET_TAG'].all_objects) if 'CASKET_TAG' in D.collections else []):
    if o: o.hide_render=True
for n_ in('CRANK','THROW'):
    if n_ in D.objects: D.objects[n_].hide_render=True

TIC('trails')

S.frame_set(1); bpy.context.view_layer.update(); KEY=D.objects['KEYHOLE_POS'].matrix_world.translation.copy(); print('KEY',KEY)
def orb(tgt,az,pitch,d): a=math.radians(az); p=math.radians(pitch); return V(tgt)+(N*math.cos(a)+RT*math.sin(a))*d*math.cos(p)+Z*d*math.sin(p)
CK=[(1,P(-.138,-.02,.402),-16,13.5,.66,92),(48,P(-.128,-.015,.396),-12,16,.72,90),(ON-4,P(-.060,.015,.362),-2,27,.93,84),(140,P(-.018,.034,.345),3,33,.98,84),(BLACK,P(.006,.040,.337),5,33,.95,82),
    (BLACK+30,P(.010,.042,.336),4,33,.94,82),(262,P(.004,.040,.338),3,32,.92,83),(320,P(-.035,.022,.346),0,27,.88,86),(CALM,P(-.110,-.005,.388),-7,17,.75,90),(UPF,P(-.098,-.003,.384),-8,17,.74,87),(DOWNF,P(-.080,.004,.372),-6,19.5,.78,84),(DOWNF+16,P(-.095,-.002,.376),-5,19,.80,84)]
CAMK=[(f_,tuple(orb(t,az,p,d)),tuple(t),l) for f_,t,az,p,d,l in CK]+[
 (487,P(-.02,1.22,.90),P(-.065,.03,.385),75),
 (506,P(.12,3.3,2.05),P(.05,.40,.40),62),
 (548,(1.35,12.0,4.85),(-.45,4.2,.25),44),
 (574,(1.30,14.6,5.00),(-.55,3.8,.35),45),
 (618,(.62,21.8,5.15),(-.55,2.9,.70),54),
 (634,(.62,21.8,5.05),(-.30,2.7,.95),58),
 (666,(-.10,9.4,1.95),tuple(KEY+Z*.01),190),
 (681,(.10,5.45,1.27),tuple(KEY),400),
 (690,(.11,5.30,1.25),tuple(KEY),420)]
FOC=[(1,CUP+Z*.088+N*.03),(60,CUP+Z*.088+N*.03),(ON-6,P(.02,.05,TOP)),(262,P(.0,.05,TOP)),(320,P(-.03,.03,TOP)),(CALM-10,CUP+Z*.088+N*.03),(UPF+4,CUP+Z*.088+N*.03),(UPF+14,CUP+Z*.002),(DOWNF-8,CUP+Z*.002),(DOWNF+4,CUP+Z*.088+N*.03),(500,CUP),(548,(-.3,4.6,0)),(618,(-.3,4.0,.8)),(650,tuple(KEY)),(690,tuple(KEY))]
cam=K.camera(CAMK,shake=.16,fstop=11,focus=FOC)

def dive(x):
    g=[(math.exp(-(d_/4.5)**2),min(691,x+d_)) for d_ in range(-9,10)]; W_=sum(a for a,_ in g); path=lambda L_: sum((K._hermite(L_,q)*a for a,q in g),V((0,0,0)))/W_
    return path([(k[0],V(k[1])) for k in CAMK]),path([(k[0],V(k[2])) for k in CAMK]),path([(k[0],V((math.log(k[3]),0,0))) for k in CAMK]).x,path([(a,V(b)) for a,b in FOC])
q0=None
for x in range(632,692):
    w_=min(1,(x-632)/18); w_=w_*w_*(3-2*w_); p0=K._hermite([(k[0],V(k[1])) for k in CAMK],x); t0=K._hermite([(k[0],V(k[2])) for k in CAMK],x); z0_=K._hermite([(k[0],V((k[3],0,0))) for k in CAMK],x).x
    n=lambda i,sp: noise.noise(V((x*sp,16*7.3+i*11.1,.5)))
    d0=(t0-p0).length; p0=p0+V((n(0,.03),n(1,.03),n(2,.045)))*.022*.16; t0=t0+V((n(3,.035),n(4,.035),n(5,.05)))*.02*.16*max(.4,d0*.5)
    p1,t1,lg,_f=dive(x); L1=math.exp(lg); s_=x/30*2*math.pi; hw_=(t1-p1).length*18/L1; r_=(t1-p1).cross(Z).normalized(); u_=r_.cross((t1-p1).normalized())
    t1=t1+r_*hw_*(.010*math.sin(.55*s_+.4)+.004*math.sin(1.25*s_+2))+u_*hw_*(.008*math.sin(.7*s_+1.3)+.003*math.sin(1.7*s_))
    p_=p0.lerp(p1,w_); t_=t0.lerp(t1,w_); q=(t_-p_).to_track_quat('-Z','Y')
    if q0 and q.dot(q0)<0: q.negate()
    q0=q.copy(); cam.location=p_; cam.rotation_quaternion=q; cam.data.lens=z0_+(L1-z0_)*w_; cam.data.dof.focus_distance=max(.05,(_f-p_).length)
    cam.keyframe_insert('location',frame=x); cam.keyframe_insert('rotation_quaternion',frame=x); cam.data.keyframe_insert('lens',frame=x); cam.data.dof.keyframe_insert('focus_distance',frame=x)
cam.data.dof.aperture_ratio=1.33
for f,v in((1,11),(60,12),(ON,16),(320,16),(CALM,11),(DOWNF,11),(520,2.0),(560,1.8),(622,1.6),(650,4),(680,11),(690,11)): cam.data.dof.aperture_fstop=v; cam.data.dof.keyframe_insert('aperture_fstop',frame=f)
for o in ST: c_=o.constraints.new('COPY_ROTATION'); c_.target=cam; c_.use_x=c_.use_y=False
try:
    SC.dress((-2.7,2.4,0),1.2,7,cam=cam,avoid=[(-1.7,2.4,.75),(-1.9,4.6,.8),(-2.6,2.9,.55),(-3.2,.4,.6)]); SC.dress((3.0,2.6,0),1.0,3,cam=cam,avoid=[(2.9,-.6,.9)])
except Exception as e: print('DRESS',e)

gl_=D.lights.new('GLINT','SPOT'); gl_.color=(1,.80,.50); gl_.spot_size=.10; gl_.spot_blend=1; gl_.shadow_soft_size=.02; go=D.objects.new('GLINT',gl_); COL.objects.link(go)
for f,x_,e in((650,.95,0),(666,.62,4),(676,.30,14),(684,.20,7),(690,.185,5)): go.location=(x_,5.4,1.36); go.rotation_euler=(KEY-go.location).to_track_quat('-Z','Y').to_euler(); gl_.energy=e; go.keyframe_insert('location',frame=f); go.keyframe_insert('rotation_euler',frame=f); gl_.keyframe_insert('energy',frame=f)

def light(name,kind,loc,aim,energy,color,size=.1,sy=None,angle=None):
    l=D.lights.new(name,kind); l.energy=energy; l.color=color
    if kind=='AREA':
        l.size=size
        if sy: l.shape='RECTANGLE'; l.size_y=sy
    else: l.shadow_soft_size=size
    if angle: l.spot_size=angle; l.spot_blend=.6
    o=D.objects.new(name,l); COL.objects.link(o); o.location=loc; o.rotation_euler=(V(aim)-V(loc)).to_track_quat('-Z','Y').to_euler(); o.visible_camera=False; return o
WARM=(1.0,.56,.24)
stall(); TIC('stall')
dome=light('REAR_WARM','AREA',(0,2.95,1.70),(0,2.95,0),34,WARM,.16); light('REAR_WARM2','AREA',(0,1.35,1.66),(0,1.35,0),18,WARM,.3)
spill=light('REAR_SPILL','SPOT',(0,3.30,1.62),(-.1,5.6,0),150,WARM,.12,angle=2.0)
back=light('BACK_TUBE','AREA',P(-.42,-1.15,1.02),P(-.12,0,.42),7.5,(.70,.86,1.0),.10,.9)
back2=light('BACK_TUBE_COFFEE','AREA',P(-.42,-1.15,1.02),P(-.12,0,.42),1.5,(.70,.86,1.0),.10,.9)
for l_,n_,st_ in((back,'S1609_not_coffee','EXCLUDE'),(back2,'S1609_only_coffee','INCLUDE')):
    c_=D.collections.new(n_); c_.objects.link(surf); l_.light_linking.receiver_collection=c_; c_.collection_objects[0].light_linking.link_state=st_
for f,e in((1,1.5),(470,1.5),(520,0)): back2.data.energy=e; back2.data.keyframe_insert('energy',frame=f)
side=light('SIDE_WARM','AREA',P(.62,.62,.80),P(-.10,0,.38),1.7,(1,.80,.58),.16)
line=light('TUBE_LINE','AREA',P(.20,-1.25,1.17),P(.05,.05,TOP),.55,(.80,.92,1.0),.016,.80); line.rotation_euler.rotate_axis('Z',.35)
for o_,k in((dome,.012),(D.objects['REAR_WARM2'],.02),(spill,.02)):
    e=o_.data.energy
    for f,q in((632,e),(664,e*.25),(676,e*k),(690,e*k)): o_.data.energy=q; o_.data.keyframe_insert('energy',frame=f)
slit=light('KEY_SLIT','AREA',(.72,3.62,1.42),tuple(KEY),1,WARM,.018,.42)
for f,e in((640,0),(672,.9),(690,.9)): slit.data.energy=e; slit.data.keyframe_insert('energy',frame=f)
sky=light('LAMP_ROWS','AREA',(-1.2,-10,6.10),(-1.2,-10,0),1,(.74,.87,1.0),7,60); sky.visible_diffuse=False; sky.visible_volume_scatter=False; sky.visible_camera=False
for f,e in((490,0),(540,5200),(640,5200),(660,0)): sky.data.energy=e; sky.data.keyframe_insert('energy',frame=f)

for o_,ks in((back,((1,7.5),(470,7.5),(520,0))),(side,((1,1.7),(480,1.7),(530,0))),(line,((1,.55),(480,.55),(520,0)))):
    for f,e in ks: o_.data.energy=e; o_.data.keyframe_insert('energy',frame=f)
l=D.objects['顶灯_2'].data; e0=l.energy
for f,k in((1,.30),(470,.30),(535,1.25),(634,1.25),(664,.25),(690,.10)): l.energy=e0*k; l.keyframe_insert('energy',frame=f)
for nm,loc,aim,e_,an in(('RAKE_EAST',(-1.5,-15,.55),(-1.55,-1,.0),900,.34),('RAKE_SOUTH',(-13.9,-14.6,.60),(-4.2,-1.5,.0),1300,.55),('HATS_L',(3.2,-9,5.6),(4.6,7,.8),1500,.75),('HATS_R',(-2.6,-9,5.6),(-4.4,7,.8),1500,.75),('RAKE_WEST',(-1.9,25,2.6),(-.6,8.5,0),650,.42)):
    q=light(nm,'SPOT',loc,aim,e_,(.72,.86,1.0),.10,angle=an)
    for f,e in((470,0),(530,e_),(640,e_),(664,0)): q.data.energy=e; q.data.keyframe_insert('energy',frame=f)
D.objects['灵车右暖灯'].hide_render=True
for n in S.world.node_tree.nodes:
    if n.type=='BACKGROUND': n.inputs[1].default_value*=.45

hk=D.objects.new('HOOK_ROOT',None); COL.objects.link(hk); hk.location=(1.02,21.3,8.75); rope=mat('rope',(.30,.23,.14),.9,bump=1,bscale=220); steel=mat('hooksteel',(.42,.42,.40),.35,1,bump=.5,bscale=60)
def tube(name,pts,rad,m):
    cu=D.curves.new(name,'CURVE'); cu.dimensions='3D'; cu.bevel_depth=rad; cu.bevel_resolution=4; sp=cu.splines.new('NURBS'); sp.points.add(len(pts)-1); sp.use_endpoint_u=True; sp.order_u=3
    for q,p in zip(sp.points,pts): q.co=(*p,1)
    cu.materials.append(m); o=D.objects.new(name,cu); COL.objects.link(o); o.parent=hk; return o
HZ=-3.78
tube('ROPE_A',[(-.006,0,0),(.006,0,-1.3),(-.005,0,-2.6),(.004,0,HZ+.20)],.008,rope); tube('ROPE_B',[(.008,.004,0),(-.007,.004,-1.3),(.007,-.004,-2.6),(-.004,.002,HZ+.20)],.007,rope)
tube('HOOK',[(0,0,HZ+.22),(0,0,HZ+.08),(-.002,0,HZ),(.035,0,HZ-.07),(.105,0,HZ-.055),(.125,0,HZ+.02),(.115,0,HZ+.055)],.0085,steel); tube('EYE',[(math.cos(a)*.022,0,HZ+.21+math.sin(a)*.022) for a in [i*math.pi/6 for i in range(13)]],.006,steel)
for f in range(560,691,5): hk.rotation_euler=(.010*math.sin(f*.09),.012*math.sin(f*.075+1),.35*math.sin(f*.03)); hk.keyframe_insert('rotation_euler',frame=f)

W.finish(); TIC('water')
CASKET_MATS={m.name for o in D.objects['CASKET_ROOT'].children_recursive if o.type=='MESH' for m in o.data.materials if m}
look.wear(1.0,skip=('S1609_','COFFEE','CUP','STEAM','water16','DROP',*CASKET_MATS))
_hs=D.materials['S16_HAZE'].node_tree.nodes['Map Range.004'].inputs['To Max']
for f,q in((470,.16),(530,.02),(640,.02),(668,0)): _hs.default_value=q; _hs.keyframe_insert('default_value',frame=f)
hz=look.haze(.006,box=((-14,-70,.02),(14,30,6.6)))
den=next(n for n in D.materials['LOOK_HAZE'].node_tree.nodes if n.type=='PRINCIPLED_VOLUME').inputs['Density']
for f,q in((470,.006),(530,.0010),(640,.0010),(668,0)): den.default_value=q; den.keyframe_insert('default_value',frame=f)
S.frame_set(1)
TIC('done')
T.finish(cam)
