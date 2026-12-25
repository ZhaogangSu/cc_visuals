"""render script"""
import sys,os; R=os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path[:0]=[R+'/cluster/lib',R+'/cluster/props']; from h19 import *
from h19 import _cr
import numpy as np, look, ph19_05 as PH
from ph19_05 import nz3,sm,hide,const,skey,nodes,at,beads
from mathutils.bvhtree import BVHTree
S=begin('19-05'); switch(19,'内'); COL=S.collection; RND=random.Random(1905); NEND=S.frame_end
heroes(hearse=(0,0,0,0),casket=True)
for n in('警戒带','坐的鱼箱_19场','坐的空箱','白大褂铺车'):
    if n in bpy.data.collections: bpy.data.collections[n].hide_render=True
CUT=[1,58,106,154]; YEARS=['2007','2013','2019','2026']; F0=211; FB=219
YR=lambda f:max(i for i in range(4) if f>=CUT[i]); LOCK=[c+21 for c in CUT]

WOOL=os.environ.get('WOOL19','0')=='1'

cr=append('scan_19.blend','SC_crate_wood_a')[0]; c0=[o for o in cr.objects if o.type=='MESH'][0]; c0.rotation_mode='XYZ'
c0.location=(.325,7.24,.35);c0.rotation_euler=(0,0,math.pi/2+.045)
c1=c0.copy();COL.objects.link(c1);c1.location=(.305,7.21,0);c1.rotation_euler=(0,0,-math.pi/2-.07)

def bvh(objs,skip=('车线','扣线')):
    V=[];F=[]
    for o in objs:
        if o.type!='MESH' or o.name.startswith(skip):continue
        k=len(V);M=o.matrix_world;V+=[M@v.co for v in o.data.vertices];F+=[tuple(k+i for i in p.vertices) for p in o.data.polygons]
    return BVHTree.FromPolygons(V,F)
bpy.context.view_layer.update();TOPZ=max((c0.matrix_world@Vector(v)).z for v in c0.bound_box);BD=PH.planks(.325,7.24,TOPZ-.002,.045);bpy.context.view_layer.update();LID=bvh(BD);lid=lambda x,y:LID.ray_cast(Vector((x,y,1.5)),Vector((0,0,-1)))[:2]
if WOOL:
    import wool_coat as WC; XC=.90; COAT=[]
    for pose,loc in(('cart',(.9,6.3,0)),('collar',(.9,7.44,0))):
        B0=set(bpy.data.objects); WC.make(pose=pose,loc=loc,fuzz=1.3 if pose=='collar' else .6,hair=False,wet=0,stand=False); COAT=[o for o in bpy.data.objects if o not in B0]
        for o in COAT: hide(o,[(1,pose=='cart'),(FB,pose!='cart')]);const(o,'hide_render')

    NOTCH=Vector((.79,7.50,1.0))
else: XC=1.045; pc=PH.coat(XC,CUT); COAT=list(pc.all_objects); NOTCH=Vector(pc['notch'][:])
print('领口缺角',[round(v,3) for v in NOTCH])
SX,SY=.365,7.50; g=[lid(SX+.01*a,SY+.01*b)[0] for a in range(-3,4) for b in range(-3,4)]; zs=sorted(p.z for p in g if p); SAND=Vector((SX,SY,zs[int(len(zs)*.8)]+.0004)); print('箱盖高',zs[0],zs[-1])
CEND=SAND+Vector((-.165,.325,.178)); MIR=T._empty('三明治镜像',None,SAND); MIR.scale=(-1,1,1); MIR.rotation_euler=(0,0,math.atan2(.325,-.165)+math.radians(65))
import sandwich; SW=sandwich.make(loc=(0,0,0),rot=0,open=0,lid=False); SW.parent=MIR
sandwich.key_open(SW,[(1,0),(378,0),(384,.10),(389,.075),(400,.42),(405,.37),(415,.84),(421,.78),(429,.86),(435,.86)])
for m in bpy.data.materials:
    for n in(m.node_tree.nodes if m.node_tree else ()):
        if n.name.startswith('AGE'):
            for f,v in zip(CUT,(0.,.33,.66,1.)): n.outputs[0].default_value=v;n.outputs[0].keyframe_insert('default_value',frame=f)
            for fc in fcurves(m.node_tree):
                for k in fc.keyframe_points:k.interpolation='CONSTANT'

bpy.context.view_layer.update()
AIM=Vector((NOTCH.x-.012,7.50,NOTCH.z+.022)); D0=4.15; VW=.285; TELE=Vector((AIM.x+.03,7.50+D0,AIM.z+.33)); LENS=36/VW*D0
SKIN=bvh(COAT)
def hit(r,u):
    q=AIM+Vector((-r,0,u));d=(q-TELE).normalized();p,n,_,l=SKIN.ray_cast(TELE,d)
    return (None,None,9e9) if p is None else (p,n if n.dot(d)<0 else -n,l)
near=min(hit(r*.01,u*.01)[2] for r in range(-10,11) for u in range(-5,6))
FOC=hit(.0,.0)[0] or AIM; DF=(FOC-TELE).length; print('对焦%.3f  最近%.3f  画面宽%.3f'%(DF,near,VW))
CX=XC-.215
PO=[(7.27,(CX,8.50,1.30)),(8.2,(CX-.004,8.505,1.295)),(8.75,(CX-.004,8.51,1.295)),(9.15,(CX+.004,8.555,1.31)),(9.7,(CX-.02,8.54,1.295)),(10.6,(.50,8.28,1.14)),(11.4,(.28,8.01,.97)),(12.1,CEND),(14.6,CEND+Vector((.004,-.022,-.008)))]
LK=[(7.27,(CX+.03,7.45,.925)),(9.15,(CX+.025,7.45,.915)),(9.7,(CX,7.45,.90)),(10.5,(.50,7.47,.78)),(11.3,SAND+Vector((.02,0,.012))),(12.1,SAND+Vector((.003,0,.006))),(14.6,SAND+Vector((0,0,.008)))]
FX=[(7.27,(1.0,6.0,1.0)),(7.42,(1.0,6.1,1.0)),(7.85,FOC),(9.0,FOC),(10.0,FOC+Vector((-.12,.0,-.03))),(11.0,SAND+Vector((.20,.02,.08))),(12.0,SAND+Vector((-.006,.022,.016))),(14.6,SAND+Vector((-.008,.021,.018)))]
ZM=[(7.27,36),(9.2,36),(10.7,48),(12.1,88),(14.6,92)]; FS=[(7.27,2.0),(9.2,2.0),(10.7,2.8),(12.0,10),(14.6,11)]
c=bpy.data.cameras.new('CAM');CAM=bpy.data.objects.new('CAM',c);COL.objects.link(CAM);S.camera=CAM;c.sensor_width=36;c.clip_start,c.clip_end=.02,400;c.dof.use_dof=True;CAM.rotation_mode='QUATERNION'
RIG=T._empty('VF_RIG',CAM); q0=None
wob=lambda s,k,r:nz3(s*r,k*7.3+19,.5)+.5*nz3(s*r*2.7,k*3.1+19,2.5)
def cam_at(f):
    s=(f-1)/30
    if f<FB:
        i=YR(f);t=(f-CUT[i])/30;slap=math.exp(-t/.075) if t<.5 else 0
        r=[wob(s,1,.45)*.0062+wob(s,2,4.2)*.00045,wob(s,3,.40)*.0050+.0011*math.sin(s*1.75)+wob(s,4,4.6)*.00050]
        r[0]+=slap*.0007*math.cos(f*2.2);r[1]+=slap*.0017*math.cos(f*2.6);h=math.exp(-t/.16)
        off=(-.150,-.105,-.170,-.120)[i]*h*max(0,math.cos(t*9.5) if t<.165 else .32*abs(math.sin((t-.165)*9.5)))
        if f>204: r[1]-=.0025*sm(204,211,f)
        d=DF+off;p=TELE+Vector((wob(s,5,.5)*.003,0,wob(s,6,.5)*.003));look_=AIM+Vector((r[0],0,r[1]))
        return p,look_,LENS*(1-.32*off),d,14,wob(s,7,.4)*.0045
    P=[(t,Vector(v)) for t,v in PO];Q=[(t,Vector(v)) for t,v in LK];X=[(t,Vector(v)) for t,v in FX];k=1-.80*sm(11.3,12.2,s)
    p=_cr(P,s)+Vector([wob(s,j,.7)*.0065*k for j in(1,2,3)]);l=_cr(Q,s)+Vector([wob(s,j,.9)*.0060*k for j in(4,5,6)]);fx=X[-1][1]
    for (t0,a),(t1,b) in zip(X,X[1:]):
        if s<=t1: fx=a.lerp(b,max(0,(s-t0)/(t1-t0)) if t0>=9 else sm(t0,t1,s));break
    return p,l,_cr(ZM,s),max(.05,(fx-p).dot((l-p).normalized())),_cr(FS,s),wob(s,7,.6)*.004*k-.022*sm(10,12,s)
for f in range(0,NEND+3):
    p,l,z,d,fs,ro=cam_at(max(1,f));q=(l-p).to_track_quat('-Z','Y')@Euler((0,0,ro)).to_quaternion()
    if q0 and q0.dot(q)<0:q.negate()
    q0=q;CAM.location=p;CAM.rotation_quaternion=q;c.lens=z;c.dof.focus_distance=d;c.dof.aperture_fstop=fs
    for a in('location','rotation_quaternion'):CAM.keyframe_insert(a,frame=f)
    for a in('lens','dof.focus_distance','dof.aperture_fstop'):c.keyframe_insert(a,frame=f)
    if f<FB:
        dv=min(d,near-.004);w=36/z*dv;RIG.location=(0,0,-dv);RIG.scale=(w,w,w)
        for a in('location','scale'):RIG.keyframe_insert(a,frame=f)
for d in(CAM,c,RIG):
    for fc in fcurves(d):
        for k in fc.keyframe_points:k.interpolation='LINEAR'

VF=T._empty('VF',RIG)
for f in range(0,F0+1,2): VF.location=(.0042*nz3(f*.021,1.),.0036*nz3(f*.024,7.),0);VF.rotation_euler=(0,0,.004*nz3(f*.017,4.));VF.keyframe_insert('location',frame=f);VF.keyframe_insert('rotation_euler',frame=f)
y0,r0=VF.location.y,VF.rotation_euler.z
for k in range(1,11): t=k/8;VF.location=(.03*t*t,y0-.80*t*t,0);VF.rotation_euler=(0,0,r0-.05*t*t);VF.keyframe_insert('location',frame=F0+k);VF.keyframe_insert('rotation_euler',frame=F0+k)
for fc in fcurves(VF):
    for k in fc.keyframe_points:k.interpolation='LINEAR'
def vf(o,z=0.,kv=None):
    """render script"""
    o.parent=VF;o.location.z+=z;o.visible_shadow=o.visible_glossy=o.visible_diffuse=o.visible_transmission=False;K=[(f,v) for f,v in(kv or [(1,False)]) if f<FB]+[(FB,True)];hide(o,K);const(o,'hide_render');return o
blk=mat('VF黑',(.0025,.0025,.003),.6);edge=mat('VF倒角',(.022,.022,.026),.38,metal=.6)
X0,X1,Y0,Y1=-.425,.425,-.178,.205;rr=.013
def rrect(x0,x1,y0,y1,r,n=8): return [(cx+r*math.cos(a+math.pi/2*k/n),cy+r*math.sin(a+math.pi/2*k/n)) for cx,cy,a in((x1-r,y1-r,0),(x0+r,y1-r,math.pi/2),(x0+r,y0+r,math.pi),(x1-r,y0+r,1.5*math.pi)) for k in range(n+1)]
rings=[[(x,y,.006) for x,y in rrect(-1.1,1.1,-.75,1.10,.03)],[(x,y,.006) for x,y in rrect(X0-.003,X1+.003,Y0-.003,Y1+.003,rr+.003)],[(x,y,0) for x,y in rrect(X0,X1,Y0,Y1,rr)],[(x,y,-.012) for x,y in rrect(X0,X1,Y0,Y1,rr)]];n=len(rings[0])
fr=mesh('VF框',[v for r in rings for v in r],[(a*n+i,a*n+(i+1)%n,(a+1)*n+(i+1)%n,(a+1)*n+i) for a in range(3) for i in range(n)],blk);fr.data.materials.append(edge)
for i,p in enumerate(fr.data.polygons):p.material_index=int(i>=n)
vf(fr)
etch=mat('VF刻线',(.004,.004,.004),.7);GRN=(.42,1.,.30);lcdm=mat('VF读数',GRN,.5,emit=.62);red=mat('VF红框',(1,.035,.015),.5,emit=1.5)
cy=(Y0+Y1)/2
def strip(name,segs,w,mt,z=-.003,kv=None):
    V=[];F=[]
    for x0,y0_,x1,y1 in segs:
        d=Vector((x1-x0,y1-y0_)).normalized();s=Vector((-d.y,d.x))*w/2;b=len(V);V+=[(x0-s.x,y0_-s.y,0),(x1-s.x,y1-s.y,0),(x1+s.x,y1+s.y,0),(x0+s.x,y0_+s.y,0)];F.append((b,b+1,b+2,b+3))
    return vf(mesh(name,V,F,mt),z,kv)
corner=lambda hx,hy,l:[g for sx in(-1,1) for sy in(-1,1) for g in((sx*hx,cy+sy*hy,sx*(hx-l),cy+sy*hy),(sx*hx,cy+sy*hy,sx*hx,cy+sy*(hy-l)))]
arc=lambda r,a0,a1,k=40:[(r*math.cos(a0+(a1-a0)*i/k),cy+r*math.sin(a0+(a1-a0)*i/k),r*math.cos(a0+(a1-a0)*(i+1)/k),cy+r*math.sin(a0+(a1-a0)*(i+1)/k)) for i in range(k)]
strip('VF对焦框',corner(.046,.034,.017),.0017,etch);strip('VF中央圈',arc(.118,-.95,.95)+arc(.118,math.pi-.95,math.pi+.95),.0010,etch)
for sx in(-1,1):strip('VF侧框',[(sx*.215,cy-.020,sx*.215,cy+.020)],.0016,etch)
strip('VF红',corner(.046,.034,.017),.0024,red,-.002,[(1,True)]+[g for l in LOCK for g in((l,False),(l+4,True))])
SEG={'0':'abcdef','1':'bc','2':'abged','3':'abgcd','4':'fgbc','5':'afgcd','6':'afgedc','7':'abc','8':'abcdefg','9':'abcdfg','F':'aefg','-':'g',' ':''}
def lcd(s,x,y,h,kv=None,name='VF字'):
    w=h*.52;S7=dict(a=(0,h,w,h),b=(w,h,w,h/2),c=(w,h/2,w,0),d=(0,0,w,0),e=(0,0,0,h/2),f=(0,h/2,0,h),g=(0,h/2,w,h/2));G=[]
    for ch in s:
        if ch=='.':G.append((x-h*.16,y,x-h*.16+h*.10,y));continue
        for k in SEG[ch]:
            a,b,c_,d=S7[k];e=h*.075;ux,uy=(c_>a)-(c_<a),(d>b)-(d<b);a+=ux*e;c_-=ux*e;b+=uy*e;d-=uy*e;G.append((x+a+b*.10,y+b,x+c_+d*.10,y+d))
        x+=w+h*.34
    return strip(name,G,h*.125,lcdm,.0075,kv)
H=.026;YL=Y1+.0225
lcd('250',X0+.012,YL,H);lcd('F8',X0+.150,YL,H)
strip('VF测光',[(-.075+.0136*k,YL+(.004 if k%3 else 0),-.075+.0136*k,YL+.011) for k in range(12)],.0016,lcdm,.0075)
for i in range(4):
    a=CUT[i];e=CUT[i+1] if i<3 else 999;kv=[(1,i>0)]+([(a,False)] if i else [])+([(e,True)] if e<999 else [])
    lcd(YEARS[i],X1-.225,YL-.002,H*1.18,kv);lcd('%2d'%(36-i),X1-.050,YL,H,kv);k=(2,-1,-3,1)[i];x=-.075+.0136*(5.5+k);strip('VF针',[(x,YL+.015,x,YL+.026)],.0042,lcdm,.0075,kv)

m,nt,N,L=nodes('VF磨砂玻璃');N.clear()
def nd(t,**k):
    n=N.new(t)
    for a,v in k.items():setattr(n,a,v)
    return n
def mth(op,a,b=None,c_=None):
    n=nd('ShaderNodeMath',operation=op)
    for k,v in enumerate((a,b,c_)):
        if v is None:continue
        if hasattr(v,'links'):L.new(v,n.inputs[k])
        else:n.inputs[k].default_value=v
    return n.outputs[0]
out=nd('ShaderNodeOutputMaterial');tr=nd('ShaderNodeBsdfTransparent');L.new(tr.outputs[0],out.inputs[0]);tc=nd('ShaderNodeTexCoord')
sn=nd('ShaderNodeVectorMath',operation='SNAP');sn.inputs[1].default_value=(1/760,)*3;L.new(tc.outputs['Object'],sn.inputs[0]);wn=nd('ShaderNodeTexWhiteNoise');L.new(sn.outputs[0],wn.inputs['Vector'])
grit=mth('MULTIPLY_ADD',wn.outputs['Value'],.085,.915);ln=nd('ShaderNodeVectorMath',operation='LENGTH');L.new(tc.outputs['Object'],ln.inputs[0]);rad=ln.outputs['Value'];ring=mth('MULTIPLY_ADD',mth('SINE',mth('MULTIPLY',rad,2300.)),.012,.988)
eye=nd('ShaderNodeVectorMath',operation='SUBTRACT');L.new(tc.outputs['Object'],eye.inputs[0]);el=nd('ShaderNodeVectorMath',operation='LENGTH');L.new(eye.outputs[0],el.inputs[0]);vg=nd('ShaderNodeMapRange',interpolation_type='SMOOTHSTEP')
for k,v in enumerate((.20,.50,1.,.30)):vg.inputs[k+1].default_value=v
L.new(el.outputs['Value'],vg.inputs[0])
for f in range(1,FB,6):
    k=sm(200,211,f)*.10;eye.inputs[1].default_value=(.075*nz3(f*.013,2.),.05*nz3(f*.016,8.)+k,0);eye.inputs[1].keyframe_insert('default_value',frame=f)
cb=nd('ShaderNodeCombineColor');g_=mth('MULTIPLY',mth('MULTIPLY',grit,ring),vg.outputs[0])
for k,v in enumerate((.93,.95,.90)):L.new(mth('MULTIPLY',g_,v),cb.inputs[k])
L.new(cb.outputs[0],tr.inputs[0])
quad=lambda name,x0,x1,y0,y1,m,z,kv=None:vf(mesh(name,[(x0,y0,0),(x1,y0,0),(x1,y1,0),(x0,y1,0)],[(0,1,2,3)],m),z,kv)
quad('VF玻璃',X0-.01,X1+.01,Y0-.01,Y1+.01,m,-.0045)

m,nt,N,L=nodes('反光镜黑_LOOK');N.clear();out=nd('ShaderNodeOutputMaterial');em=nd('ShaderNodeEmission');em.inputs[0].default_value=(0,0,0,1);tr=nd('ShaderNodeBsdfTransparent');mx=nd('ShaderNodeMixShader');tc=nd('ShaderNodeTexCoord');sx=nd('ShaderNodeSeparateXYZ');L.new(tc.outputs['Object'],sx.inputs[0]);mr=nd('ShaderNodeMapRange',interpolation_type='SMOOTHSTEP');L.new(sx.outputs['Y'],mr.inputs[0]);mr.inputs[1].default_value=.42;mr.inputs[2].default_value=.24
L.new(mr.outputs[0],mx.inputs[0]);L.new(tr.outputs[0],mx.inputs[1]);L.new(em.outputs[0],mx.inputs[2]);L.new(mx.outputs[0],out.inputs[0])
mir=mesh('反光镜',[(-.5,-.42,0),(.5,-.42,0),(.5,.42,0),(-.5,.42,0)],[(0,1,2,3)],m);vf(mir,-.0012);UP,DN=0.,-.72
kv=[(0,UP),(2,UP),(3,-.33),(4,DN),(5,-.50),(6,DN)]
for a in CUT[1:]:kv+=[(a-3,DN),(a-2,-.36),(a-1,UP),(a+1,UP),(a+2,-.33),(a+3,DN),(a+4,-.52),(a+5,DN)]
for f,y in kv:mir.location.y=y;mir.keyframe_insert('location',index=1,frame=f)
for fc in fcurves(mir):
    if fc.data_path=='location':
        for k in fc.keyframe_points:k.interpolation='LINEAR'

body=mat('机身黑',(.006,.006,.007),.5,bump=.2,scale=300);BR=T._empty('机身',CAM);W_=.19
prof=[(-.62,-.62),(.62,-.62),(.62,.30),(.40,.335),(.235,.35),(.18,.43),(-.16,.43),(-.215,.35),(-.62,.33)];n=len(prof)
bo=mesh('机身',[(x*W_*1.05,y*W_*1.05,z) for z in(0,-.012) for x,y in prof],[tuple(range(n))]+[(i,i+n,(i+1)%n+n,(i+1)%n) for i in range(n)],body);bo.parent=BR;bo.visible_shadow=bo.visible_glossy=bo.visible_diffuse=False
for k,y in((0,.0),(1,-.012),(2,-.045),(3,-.095),(4,-.155),(5,-.23),(6,-.31)):BR.location=(.004*k,y,-.17);BR.rotation_euler=(0,0,-.035*k);BR.keyframe_insert('location',frame=FB+k);BR.keyframe_insert('rotation_euler',frame=FB+k)
for fc in fcurves(BR):
    for k in fc.keyframe_points:k.interpolation='LINEAR'
hide(bo,[(1,True),(FB,False),(FB+7,True)]);const(bo,'hide_render')

KEYP=(1.98,7.66,1.74);LUM=[26,19,21,24];HUE=[(1,.52,.18),(.62,.86,.92),(.50,.68,1.),(1,.80,.56)]
KL=light('主光','AREA',KEYP,LUM[0],HUE[0],.22,at=(.78,7.48,.86));KL.data.spread=2.4
for f,e,h in zip(CUT,LUM,HUE):KL.data.energy=e;KL.data.color=h;KL.data.keyframe_insert('energy',frame=f);KL.data.keyframe_insert('color',frame=f)
const(KL.data,'energy');const(KL.data,'color')
done=set()
for o in S.objects:
    if o.type!='LIGHT' or o.data in done or o is KL:continue
    done.add(o.data);e=o.data.energy;key(o.data,'energy',[(1,0),(FB,e*(.010 if o.name.startswith('顶灯') else .10))],'CONSTANT')

m,nt,N,L=nodes('虚景_LOOK');N.clear();out=nd('ShaderNodeOutputMaterial');em=nd('ShaderNodeEmission');L.new(em.outputs[0],out.inputs[0]);tc=nd('ShaderNodeTexCoord');sx=nd('ShaderNodeSeparateXYZ');L.new(tc.outputs['Object'],sx.inputs[0])
nz=nd('ShaderNodeTexNoise');nz.inputs['Scale'].default_value=3.1;L.new(tc.outputs['Object'],nz.inputs['Vector']);gd=nd('ShaderNodeMapRange',interpolation_type='SMOOTHSTEP');L.new(mth('MULTIPLY_ADD',nz.outputs[0],.35,sx.outputs['Z']),gd.inputs[0])
for k,v in enumerate((-.05,.55,.010,.075)):gd.inputs[k+1].default_value=v
tot=gd.outputs[0];rb=random.Random(77)
for x,z,r,a in((-.150,.115,.020,2.6),(-.045,.185,.014,1.7),(.085,.105,.017,1.3),(.165,.170,.024,.9),(.240,.090,.012,2.),(-.255,.205,.022,.8),(.02,.250,.016,1.1),(-.33,.10,.014,1.4),(.36,.21,.02,1.)):
    v=nd('ShaderNodeVectorMath',operation='DISTANCE');L.new(tc.outputs['Object'],v.inputs[0]);v.inputs[1].default_value=(x,0,z);q=nd('ShaderNodeMapRange',interpolation_type='SMOOTHSTEP');L.new(v.outputs['Value'],q.inputs[0])
    for k,w in enumerate((r,r*.8,0.,a)):q.inputs[k+1].default_value=w
    tot=mth('ADD',tot,q.outputs[0])
cl=nd('ShaderNodeRGB');L.new(cl.outputs[0],em.inputs[0]);L.new(tot,em.inputs[1])
for f,h in zip(CUT,((1,.46,.14),(.42,.78,.80),(.36,.56,1.),(.86,.80,.66))):cl.outputs[0].default_value=(*h,1);cl.outputs[0].keyframe_insert('default_value',frame=f)
for fc in fcurves(nt):
    for k in fc.keyframe_points:k.interpolation='CONSTANT'
bg=mesh('虚景',[(-.9,0,-.7),(.9,0,-.7),(.9,0,.7),(-.9,0,.7)],[(0,1,2,3)],m,loc=(XC-.10,5.05,.86));bg.visible_shadow=bg.visible_diffuse=bg.visible_glossy=False;hide(bg,[(1,False),(FB,True)]);const(bg,'hide_render')

def yr(o,i,last=False):
    kv=[(1,i>0)]+([(CUT[i],False)] if i else [])+([] if last or i==3 else [(CUT[i+1],True)]);hide(o,kv);const(o,'hide_render');return o
WAT=mat('雪水',(1,1,1),.0,trans=1.,ior=1.33);SN=mat('落雪_LOOK',(.86,.90,.96),.75,bump=.4,scale=900)
def scatter(seed,n,rmin,rmax,h,box_=((-.15,.15),(-.10,.06)),top=0.):
    r=random.Random(seed);o=[]
    for _ in range(n*3):
        if len(o)>=n:break
        p,nn_,l=hit(r.uniform(*box_[0]),r.uniform(*box_[1]))
        if p is None or p.y<7.40 or nn_.z<top*r.random() or nz3(p.x*26,p.z*26,seed)<-.12:continue
        o.append((p+nn_*h,nn_,(rmin+(rmax-rmin)*r.random()**2.5)*(1.7 if r.random()<.05 else 1)))
    return o
yr(beads('雨珠',scatter(3,900,.00035,.0011,.0016),WAT),1)

def flakes(name,pts,seed):
    r=random.Random(seed);V=[];F=[]
    for p,nn_,a in pts:
        for j in range(5):
            d=(nn_*r.uniform(.1,.9)+Vector((r.gauss(0,1),r.gauss(0,.7),r.gauss(0,1)))).normalized();s=d.cross(Vector((r.random(),r.random(),r.random()))).normalized();t=d.cross(s);w=a*.16;l=a*r.uniform(.7,1.3);c_=p+nn_*a*.35;b=len(V)
            V+=[c_-d*l,c_+s*w,c_+t*w,c_-s*w,c_-t*w,c_+d*l];F+=[(b,b+1,b+2),(b,b+2,b+3),(b,b+3,b+4),(b,b+4,b+1),(b+5,b+2,b+1),(b+5,b+3,b+2),(b+5,b+4,b+3),(b+5,b+1,b+4)]
    return mesh(name,V,F,SN)
yr(flakes('落雪',scatter(5,1500,.0005,.0013,.0022,top=.9),5),2);yr(flakes('积雪',scatter(6,2600,.0005,.0012,.0016,top=2.2),6),2)
yr(beads('雪珠',scatter(9,1100,.0003,.0010,.0016,((-.30,.24),(-.42,.06))),WAT),3);yr(flakes('残雪',scatter(11,170,.0005,.0011,.0020,((-.26,.22),(-.30,.06)),1.6),11),3)
def rain():
    r=random.Random(13);n=(CUT[2]-CUT[1])/30;V=[];F=[];m=mat('雨丝_LOOK',(.62,.86,.92),.1,emit=.55,alpha=.38)
    for i in range(5200):
        x,y,z=XC-.09+r.uniform(-.40,.30),7.54+r.random()**2*1.5 if i%3 else 7.42-r.uniform(0,1.6),r.uniform(.5,.5+1.2+7.2*n);a=r.uniform(.00012,.00034);l=a*r.uniform(5,16);b=len(V);V+=[(x,y,z-l),(x+a,y,z),(x,y+a,z),(x-a,y,z),(x,y,z+l)];F+=[(b,b+1,b+2),(b,b+2,b+3),(b+4,b+2,b+1),(b+4,b+3,b+2)]
    o=mesh('雨丝',V,F,m);o.visible_shadow=False
    for f,k in((CUT[1],0),(CUT[2],1)):o.location=(.55*n*k,0,-7.2*n*k);o.keyframe_insert('location',frame=f)
    for fc in fcurves(o):
        for k in fc.keyframe_points:k.interpolation='LINEAR'
    yr(o,1)
rain()
for q,(y,k,a) in enumerate(((6.75,900,(.0010,.0030)),(7.85,260,(.0006,.0014)))):
    for o in snow((XC-.09,y,.45),size=(.8,1.0 if q==0 else .5,1.3),n=k,speed=.62,wind=(.13,0),r=a,seed=8+q):yr(o,2)

HP=[(-.062,-.030),(-.051,-.038),(-.035,-.034),(-.021,-.019),(-.009,-.005),(.005,-.003),(.018,-.008)]
FREE=[(.010,.009,.006),(.016,.020,.012),(.0135,.031,.016),(.004,.0365,.017),(-.006,.034,.015)]
pts=[]
for r,u in HP: p,n_,_=hit(r,u);assert p is not None,('头发没落在大衣上',r,u);pts.append(p+n_*.0021+Vector((0,.0004,0)))
e=pts[-1];pts+=[e+Vector((-r,t,u)) for r,u,t in FREE]
M=300;K=[(i/(len(pts)-1),p) for i,p in enumerate(pts)];u0=(len(HP)-1)/(len(pts)-1);w_=lambda t:Vector((nz3(t*19,1.),nz3(t*17,2.),nz3(t*21,3.)))*.0009+Vector((nz3(t*70,4.),nz3(t*70,5.),nz3(t*70,6.)))*.00016
hp=[_cr(K,i/(M-1))+w_(i/(M-1)) for i in range(M)]
rad=[.000082*(1.22-.30*min(1,i/M*12) if i<M/12 else 1)*(1+.10*nz3(i*.045,8.)+.05*nz3(i*.31,9.))*(1-.62*sm(.72,1,i/(M-1))) for i in range(M)]
hc=bpy.data.hair_curves.new('那根头发');hc.add_curves([M]);hc.attributes['position'].data.foreach_set('vector',np.array([p[:] for p in hp],np.float32).ravel());at(hc,'radius','POINT',rad);at(hc,'free','POINT',[max(0,(i/(M-1)-u0)/(1-u0)) for i in range(M)]);at(hc,'t','POINT',[i/(M-1) for i in range(M)]);HAIR=bpy.data.objects.new('那根头发',hc);COL.objects.link(HAIR)

m,nt,N,L=nodes('头发');N.clear();out=nd('ShaderNodeOutputMaterial');hb=nd('ShaderNodeBsdfHairPrincipled');hb.parametrization='COLOR';hb.inputs['Roughness'].default_value=.22;hb.inputs['Radial Roughness'].default_value=.36;hb.inputs['Random Roughness'].default_value=0;hb.inputs['IOR'].default_value=1.55;L.new(hb.outputs[0],out.inputs[0])
a=nd('ShaderNodeAttribute',attribute_name='t');ns=nd('ShaderNodeTexNoise',noise_dimensions='1D');ns.inputs['Scale'].default_value=14;L.new(a.outputs['Fac'],ns.inputs['W']);T_=nd('ShaderNodeValue');pos=mth('MULTIPLY_ADD',mth('SUBTRACT',ns.outputs[0],.5),.22,a.outputs['Fac']);mr=nd('ShaderNodeMapRange',interpolation_type='SMOOTHSTEP');L.new(mth('SUBTRACT',T_.outputs[0],pos),mr.inputs[0]);mr.inputs[1].default_value=-.09;mr.inputs[2].default_value=.09
mx=nd('ShaderNodeMix',data_type='RGBA');L.new(mr.outputs[0],mx.inputs[0]);ca,cb_=nd('ShaderNodeRGB'),nd('ShaderNodeRGB');L.new(ca.outputs[0],mx.inputs[6]);L.new(cb_.outputs[0],mx.inputs[7]);L.new(mx.outputs[2],hb.inputs['Color'])
for f,v,c0,c1 in((CUT[0],-1.,(.30,.115,.030),(.30,.115,.030)),(CUT[1],.36,(.27,.125,.045),(.46,.45,.43)),(CUT[2],.86,(.30,.20,.12),(.62,.62,.61)),(CUT[3],2.,(.93,.94,.96),(.93,.94,.96))):
    for n_,x in((T_,v),(ca,(*c0,1)),(cb_,(*c1,1))):n_.outputs[0].default_value=x;n_.outputs[0].keyframe_insert('default_value',frame=f)
for fc in fcurves(nt):
    for k in fc.keyframe_points:k.interpolation='CONSTANT'
hc.materials.append(m)
g=bpy.data.node_groups.new('SWAY','GeometryNodeTree');g.interface.new_socket('Geometry',in_out='INPUT',socket_type='NodeSocketGeometry');g.interface.new_socket('Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
A=g.nodes.new;gi=A('NodeGroupInput');go=A('NodeGroupOutput');sp=A('GeometryNodeSetPosition');fa=A('GeometryNodeInputNamedAttribute');fa.data_type='FLOAT';fa.inputs[0].default_value='free';po=A('GeometryNodeInputPosition');tm=A('GeometryNodeInputSceneTime')
nn=A('ShaderNodeTexNoise');nn.noise_dimensions='4D';nn.inputs['Scale'].default_value=14;nn.inputs['Detail'].default_value=1;mu=A('ShaderNodeMath');mu.operation='MULTIPLY';mu.inputs[1].default_value=1.15;sb=A('ShaderNodeVectorMath');sb.operation='SUBTRACT';sb.inputs[1].default_value=(.46,.5,.5)
pw=A('ShaderNodeMath');pw.operation='POWER';pw.inputs[1].default_value=1.5;ad=A('ShaderNodeMath');ad.operation='MULTIPLY';ad.inputs[1].default_value=.050;sc=A('ShaderNodeVectorMath');sc.operation='SCALE'
lk=g.links.new;lk(gi.outputs[0],sp.inputs[0]);lk(tm.outputs['Seconds'],mu.inputs[0]);lk(mu.outputs[0],nn.inputs['W']);lk(po.outputs[0],nn.inputs['Vector']);lk(nn.outputs['Color'],sb.inputs[0]);lk(fa.outputs[0],pw.inputs[0]);lk(pw.outputs[0],ad.inputs[0]);lk(sb.outputs[0],sc.inputs[0]);lk(ad.outputs[0],sc.inputs['Scale']);lk(sc.outputs[0],sp.inputs['Offset']);lk(sp.outputs[0],go.inputs[0]);HAIR.modifiers.new('SWAY','NODES').node_group=g
on=lambda t:hp[int(t*(M-1))]
yr(beads('发上水珠',[(on(t)-Vector((0,0,.0002)),Vector((0,1,.2)).normalized(),r) for t,r in((.07,.0007),(.16,.0011),(.215,.0005),(.30,.0009),(.41,.0006),(.47,.0010))],WAT,.95,3),1)
yr(flakes('发上雪',[(on(t),Vector((0,.6,.8)),r) for t,r in((.10,.0010),(.20,.0014),(.215,.0009),(.36,.0011),(.45,.0013))],21),2)
b=beads('滑下来的水珠',[(Vector(),Vector((0,1,0)),.0009)],WAT,1.,3);yr(b,1)
for f in range(CUT[1],CUT[2]+1):k=sm(CUT[1]+14,CUT[1]+42,f);b.location=on(.36-.235*k);b.keyframe_insert('location',frame=f)

def dup(name,loc,rot,scale=(1,1,1)):
    a=bpy.data.objects[name];o=a.copy();o.animation_data_clear();o.parent=None;COL.objects.link(o);o.hide_render=False;o.hide_viewport=False;q=Euler(rot).to_matrix().to_4x4()@Matrix.Diagonal((*scale,1));cc=sum((Vector(v) for v in a.bound_box),Vector())/8;o.matrix_world=Matrix.Translation(Vector(loc))@q@Matrix.Translation(-cc);return o
dup('冰面0',(.90,6.28,.792),(0,0,math.pi/2),(.90,.66,.58))
for x,y,z,r in((.625,6.98,.846,(.04,.10,.06)),(.640,6.27,.842,(-.03,-.06,3.05))):dup('Object_0.031',(x,y,z),r)
def discs(name,pts,mt):
    V=[];F=[];r=random.Random(len(pts))
    for p,n_,a in pts:
        q=(n_+Vector((r.gauss(0,.16),r.gauss(0,.16),0))).normalized().to_track_quat('Z','Y').to_matrix();b=len(V);V+=[p+n_*.0004+q@Vector((a*math.cos(k*math.pi/6),a*.86*math.sin(k*math.pi/6),a*.22*math.cos(k*math.pi/6)**2)) for k in range(12)];F.append(tuple(range(b,b+12)))
    return mesh(name,V,F,mt)
r=random.Random(31);SC=[];DR=[];IC=[]
for k in range(700):
    x,y=r.uniform(.12,.53),r.uniform(6.85,7.66);p,nn_=lid(x,y)
    if p is None or nn_.z<.75 or p.z<SAND.z-.03 or (Vector((x,y))-SAND.xy).length<.050 or nz3(x*9,y*9,4.)<-.02:continue
    (SC if k%5==0 else IC if k%11==0 else DR).append((p,nn_,r.uniform(.0014,.0026) if k%5==0 else r.uniform(.002,.0055) if k%11==0 else .0005+.0028*r.random()**3))
discs('鳞片',SC,mat('鳞片_LOOK',(.62,.66,.68),.16,metal=.35,alpha=.55));beads('箱盖水珠',DR,WAT,.42,3)
import bmesh
V=[];F=[]
for p,nn_,a in IC:
    bm=bmesh.new();bmesh.ops.create_icosphere(bm,subdivisions=1,radius=1);bm.verts.ensure_lookup_table();b=len(V);q=Euler([r.uniform(0,6) for _ in range(3)]).to_matrix()
    V+=[p+nn_*a*.45+q@Vector((v.co.x*a*r.uniform(.7,1.1),v.co.y*a*r.uniform(.6,1.),v.co.z*a*r.uniform(.4,.7))) for v in bm.verts];F+=[tuple(b+v.index for v in f.verts) for f in bm.faces];bm.free()
mesh('冰碴',V,F,mat('冰碴_LOOK',(.93,.97,1),.08,trans=.92,ior=1.31,bump=.3,scale=300))

look.wear(.6,skip=('VF','_LOOK','虚景','保鲜膜','头发','扣','衬里','机身','反光镜'))
hz=look.haze(.007,box=((-3.5,2.6,.0),(3.5,9.4,2.7)));hz.data.materials[0].node_tree.nodes.new('ShaderNodeBsdfTransparent')
S.view_settings.view_transform='AgX';S.view_settings.look='AgX - Medium High Contrast';S.view_settings.exposure=.9

T.narr('他在长焦镜头里看了她19年。',sec(1.0),sec(4.2))
T.narr('今天，是第一次面对面。',sec(5.3),sec(7.8))
T.speak('Rosalie','Haggerty 探员，','Agent Haggerty,',start=sec(8.0),dur=79)
T.speak('Rosalie','我父亲一直说，你中午吃得太差了。','my father always said you had terrible lunches.',start=sec(10.8),dur=101)
S.frame_set(1)
T.finish(S.camera)
