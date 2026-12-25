"""render script"""
import sys,os; ROOT=os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))); sys.path.insert(0,ROOT+'/cluster/lib'); sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import bpy, math, random
from mathutils import Vector as V, Matrix, noise
import s16 as K, text3d as T, bustle as B, scans16 as SC, ice1601 as ICE, cup1601 as CUPLIB, numpy as np
from mathutils.bvhtree import BVHTree
from snapper import snapper
D=bpy.data; S=bpy.context.scene
K.setup(360, stage='前', hearse=False); K.mood(); SC.replace()
R=random.Random(1601)

def link(o): S.collection.objects.link(o); return o
def empty(n,loc=(0,0,0),parent=None): o=link(D.objects.new(n,None)); o.location=loc; o.parent=parent; o.empty_display_size=.05; return o
def pbr(n,col,rough=.5,metal=0,coat=0,trans=0,em=0):
    m=D.materials.new(n); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']; I=b.inputs; I['Base Color'].default_value=(*col,1); I['Roughness'].default_value=rough; I['Metallic'].default_value=metal; I['Coat Weight'].default_value=coat; I['Transmission Weight'].default_value=trans
    if em: I['Emission Color'].default_value=(*col,1); I['Emission Strength'].default_value=em
    return m
def mesh(n,v,f,m,parent=None,smooth=False):
    me=D.meshes.new(n); me.from_pydata(v,[],f); me.materials.append(m); o=link(D.objects.new(n,me)); o.parent=parent
    if smooth:
        for p in me.polygons: p.use_smooth=True
    return o
def disc(n,r,z,m,parent,seg=64,dome=0,rings=1):
    v=[(0,0,z+dome)]; f=[]
    for k in range(1,rings+1):
        a=k/rings
        for i in range(seg): t=2*math.pi*i/seg; v.append((r*a*math.cos(t),r*a*math.sin(t),z+dome*math.sqrt(max(0,1-a*a))))
    for i in range(seg): f.append((0,1+i,1+(i+1)%seg))
    for k in range(rings-1):
        for i in range(seg): a=1+k*seg; j=(i+1)%seg; f.append((a+i,a+seg+i,a+seg+j,a+j))
    return mesh(n,v,f,m,parent,True)
def label(txt,size,loc,parent,m,fn='NotoSansSC-Bold.otf',align='CENTER',ext=.0):
    c=D.curves.new('LBL','FONT'); c.body=txt; c.font=T.font(fn); c.size=size; c.extrude=ext; c.align_x=align; c.align_y='CENTER'; c.materials.append(m)
    o=link(D.objects.new('LBL_'+txt,c)); o.parent=parent; o.location=loc; return o

for o in D.objects:
    p=o.matrix_world.translation
    if o.users_collection and o.users_collection[0].name=='码箱' and -7.05<p.x<-5.6 and 5.7<p.y<7.1: o.hide_render=True

D.objects['价牌2'].hide_render=True
FB=[o for o in D.objects if o.name.startswith('泡沫箱') and not o.name.startswith('泡沫箱_') and o.type=='MESH' and len(o.data.polygons)==14][:12]
CX,CY=-5.03,7.05; z=0
for n_,h_,rz,dx in(('wood_crate',.35,1.53,0),('wood_crate',.35,1.60,.015),('wood_crate',.35,1.545,-.01),('carton',.34,.06,.01),('plastic_crate_b',.25,.05,0)): SC.put(n_,(CX+dx,CY,z),rz=rz); z+=h_
SC.put('cutting_board',(CX-.02,CY-.05,z),rz=.12); CUP=V((-5.11,6.97,z+.042)); D.objects['蓝白咖啡杯'].hide_render=D.objects['蓝白咖啡杯'].hide_viewport=True
cup=CUPLIB.cup(S.collection); cup.location=CUP; cup.rotation_euler=(0,0,2.2)
for n in range(1061,1088): D.objects[f'Object_0.{n}'].hide_render=D.objects[f'Object_0.{n}'].hide_viewport=True

def wet(m,scale=190,slime=1.0,sss=.10,tint=(1,.35,.25)):
    """render script"""
    nt=m.node_tree; N=nt.nodes; L=nt.links; b=next((n for n in N if n.type=='BSDF_PRINCIPLED'),None)
    if not b or N.get('WET'): return
    tc=N.new('ShaderNodeTexCoord'); tc.name='WET'; mp=N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(1,.8,1); L.new(tc.outputs['Object'],mp.inputs[0]); I=b.inputs
    vo=N.new('ShaderNodeTexVoronoi'); vo.feature='SMOOTH_F1'; vo.inputs['Scale'].default_value=scale; vo.inputs['Smoothness'].default_value=.25; vo.inputs['Randomness'].default_value=.45; L.new(mp.outputs[0],vo.inputs['Vector'])
    def nz(sc,det=4,dist=0): n=N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=sc; n.inputs['Detail'].default_value=det; n.inputs['Distortion'].default_value=dist; L.new(tc.outputs['Object'],n.inputs['Vector']); return n.outputs[0]
    def mr(x,a,b_,c,d): n=N.new('ShaderNodeMapRange'); L.new(x,n.inputs[0]); [setattr(n.inputs[k+1],'default_value',v) for k,v in enumerate((a,b_,c,d))]; return n.outputs[0]
    big=nz(14,5,.6); fine=nz(420,3)
    b1=N.new('ShaderNodeBump'); b1.invert=True; b1.inputs['Distance'].default_value=.0009; L.new(vo.outputs['Distance'],b1.inputs['Height']); L.new(mr(big,.32,.62,.25,.75),b1.inputs['Strength'])
    b2=N.new('ShaderNodeBump'); b2.inputs['Strength'].default_value=.25; b2.inputs['Distance'].default_value=.0004; L.new(fine,b2.inputs['Height']); L.new(b1.outputs[0],b2.inputs['Normal'])
    for k in('Normal','Coat Normal','Roughness'):
        for l in list(I[k].links): L.remove(l)
    L.new(b2.outputs[0],I['Normal']); L.new(mr(big,.35,.65,.22,.48),I['Roughness'])
    c1=N.new('ShaderNodeBump'); c1.inputs['Strength'].default_value=.55; c1.inputs['Distance'].default_value=.0022; L.new(nz(55,3,.8),c1.inputs['Height']); c2=N.new('ShaderNodeBump'); c2.invert=True; c2.inputs['Strength'].default_value=.22; c2.inputs['Distance'].default_value=.0006; L.new(vo.outputs['Distance'],c2.inputs['Height']); L.new(c1.outputs[0],c2.inputs['Normal']); L.new(c2.outputs[0],I['Coat Normal'])
    I['Coat Weight'].default_value=slime; I['Coat IOR'].default_value=1.38; L.new(mr(nz(30,4,1.2),.40,.68,.05,.30),I['Coat Roughness'])
    I['Subsurface Weight'].default_value=sss; I['Subsurface Radius'].default_value=tint; I['Subsurface Scale'].default_value=.004
    src=I['Base Color'].links[0].from_socket if I['Base Color'].is_linked else None
    if src:
        hs=N.new('ShaderNodeHueSaturation'); L.new(src,hs.inputs['Color']); sp=N.new('ShaderNodeSeparateColor'); L.new(vo.outputs['Color'],sp.inputs[0]); va=N.new('ShaderNodeMath'); va.operation='MULTIPLY'; L.new(mr(sp.outputs[0],0,1,.84,1.16),va.inputs[0]); L.new(mr(vo.outputs['Distance'],.35,.75,1.06,.72),va.inputs[1]); L.new(va.outputs[0],hs.inputs['Value']); L.new(hs.outputs[0],I['Base Color'])
fish=[o for o in D.objects if not o.hide_render and o.name.startswith('Object_0.1') and o.type=='MESH' and -7.1<o.matrix_world.translation.x<-5.5 and 2<o.matrix_world.translation.y<10.3]
for m in {m for o in fish for m in o.data.materials if m}: wet(m,slime=.55)
for m in {m for o in D.objects if o.name.startswith('龙虾') and o.type=='MESH' for m in o.data.materials if m and m.name.startswith(('Material','Q1'))}: wet(m,scale=330,slime=.8,sss=.03)
bed=D.materials['碎冰']; b=bed.node_tree.nodes['Principled BSDF']; I=b.inputs; I['Transmission Weight'].default_value=.12; I['IOR'].default_value=1.31; I['Subsurface Weight'].default_value=.9; I['Subsurface Radius'].default_value=(.45,.8,1); I['Subsurface Scale'].default_value=.025; I['Coat Weight'].default_value=.6; I['Coat Roughness'].default_value=.08

bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get(); bo=D.objects['冰面2.003']; BT=BVHTree.FromObject(bo,dg); BM_=bo.matrix_world.copy(); BI=BM_.inverted()
def bed_z(x,y):
    h=BT.ray_cast(BI@V((x,y,2)),(BI.to_3x3()@V((0,0,-1))).normalized()); return (BM_@h[0]).z if h[0] is not None else None
def bed_a(x,y,d=.8): z=bed_z(x,y); return d if z is None else z
VAR=[snapper('FISH_%d'%k,sd,bend=b_,tail_up=tu,seed=se,coll=S.collection) for k,(sd,b_,tu,se) in enumerate(((-1,.10,.10,5),(-1,-.06,.12,11),(-1,.05,.05,23),(1,.12,.08,31)))]
PARTS=[[(o.name,o.data,o.visible_shadow) for o in r.children] for r in VAR]; used=set()
def lay(k,x,y,yaw,roll,lift=.0):
    """render script"""
    if k in used:
        r=empty('FISH_R')
        for n_,me,vs_ in PARTS[k]: o=link(D.objects.new(n_,me)); o.parent=r; o.visible_shadow=vs_
    else: r=VAR[k]; used.add(k)
    sd=-1 if k<3 else 1; c,s_=math.cos(yaw),math.sin(yaw); ax=V((-c,-s_,0)); zs_=[np.mean([bed_a(x+ax.x*a+dx,y+ax.y*a+dy) for dx in(-.02,0,.02) for dy in(-.03,0,.03)]) for a in(.08,.18,.30)]; pt=math.atan2(zs_[2]-zs_[0],.22)*.8
    X=V((ax.x*math.cos(pt),ax.y*math.cos(pt),math.sin(pt))); up=V((0,-math.sin(roll),math.cos(roll))); up=(up-X*up.dot(X)).normalized(); Y=up*sd; Z=X.cross(Y); r.rotation_mode='QUATERNION'; r.rotation_quaternion=Matrix((X,Y,Z)).transposed().to_quaternion(); r.location=V((x,y,float(np.mean(zs_))+.022+lift))-V((0,0,math.sin(pt)*.18)); return r
HERO=lay(0,-5.915,6.545,.06,math.radians(17)); g5=random.Random(77)
for i,y in enumerate((5.76,5.92,6.075,6.23,6.385,6.71,6.865,7.02,7.18)): lay((1,2,0,1,2,1,3,2,0)[i],-5.905+g5.uniform(-.03,.02),y+g5.uniform(-.012,.012),g5.uniform(-.10,.12),math.radians(g5.uniform(12,24)))
for i in range(11): lay((2,0,1,3,2,1,0,2,1,0,2)[i],-6.385+g5.uniform(-.03,.02),5.60+.158*i+g5.uniform(-.015,.015),g5.uniform(-.12,.12),math.radians(g5.uniform(10,24)),.006)
bpy.context.view_layer.update(); co=next(o for o in HERO.children if 'CORNEA' in o.name); pts=np.array([co.matrix_world@v.co for v in co.data.vertices]); E=V(pts[:64].mean(0)); Nn=(E-V(pts[-64:].mean(0))).normalized(); print('EYE',[round(x,4) for x in E],[round(x,2) for x in Nn])

NEAR=[]; TR={}
for o in S.objects:
    if o.type!='MESH' or o.hide_render or o.name.startswith(('S16_','LOOK')) or not o.data.polygons or (o.name.startswith('FISH_') and '_SKIN' not in o.name): continue
    c=[o.matrix_world@V(q) for q in o.bound_box]; x0,x1,y0,y1=min(q.x for q in c),max(q.x for q in c),min(q.y for q in c),max(q.y for q in c)
    if x1<-7 or x0>-5.8 or y1<4.9 or y0>7.45 or max(q.z for q in c)<.75 or min(q.z for q in c)>1.4 or x1-x0>5: continue
    if o.data.name not in TR: TR[o.data.name]=BVHTree.FromPolygons([v.co for v in o.data.vertices],[p.vertices[:] for p in o.data.polygons]) if o.name.startswith('FISH_') else BVHTree.FromObject(o,dg)
    NEAR.append((x0,x1,y0,y1,o,TR[o.data.name],o.matrix_world.copy(),o.matrix_world.inverted()))
print('NEAR',len(NEAR))
def down(x,y,z=1.45):
    best=(None,None,None); bz=-9
    for x0,x1,y0,y1,o,tr,m,mi in NEAR:
        if x0<=x<=x1 and y0<=y<=y1:
            h=tr.ray_cast(mi@V((x,y,z)),(mi.to_3x3()@V((0,0,-1))).normalized())
            if h[0] is not None:
                p=m@h[0]
                if p.z>bz and p.z>.65: bz=p.z; best=(p,(mi.transposed().to_3x3()@h[1]).normalized(),o)
    return best

x_=np.arange(-6.56,-5.80,.012); y_=np.arange(4.94,7.42,.012); G_=np.array([[(lambda z: -.02 if z is None else z-.76)(bed_z(a,b)) for a in x_] for b in y_])
def H_ice(X,Y):
    u=np.clip((X-x_[0])/.012,0,len(x_)-1.001); v=np.clip((Y-y_[0])/.012,0,len(y_)-1.001); i,j=u.astype(int),v.astype(int); u,v=u-i,v-j; z=(G_[j,i]*(1-u)+G_[j,i+1]*u)*(1-v)+(G_[j+1,i]*(1-u)+G_[j+1,i+1]*u)*v; return z+.006+.007*ICE.fbm(X*13,Y*13,3)
ICE._build('BENNY_ICE',H_ice,(-6.52,-5.885,5.04,7.31),(0,0,.76),0,16,(.006,.022),.5,.22,520000,False,1.3)
CH=B._chunks()
L5=[(-6.10,5.17,.5,1),(-6.02,5.47,2.5,3),(-6.38,5.30,-1.0,1),(-6.33,5.60,1.9,4),(-6.60,5.12,.9,3)]
for i,(x,y,rz,k) in enumerate(L5):
    z=max((down(x+a,y+c)[0] or V((0,0,.9))).z for a in(-.06,0,.06) for c in(-.08,0,.08)); o=B.obj('LOB',D.objects[f'龙虾{k:02d}'].data,None,(x,y,z-.012),(R.uniform(-.08,.08),R.uniform(-.08,.08),rz)); B.crawl(o,None,i,.05)
wm=B.mat('DROP_WATER',(1,1,1),0); nt=wm.node_tree; N=nt.nodes; L=nt.links; g=N.new('ShaderNodeBsdfGlossy'); g.inputs['Roughness'].default_value=.03; tr=N.new('ShaderNodeBsdfTransparent'); fr=N.new('ShaderNodeFresnel'); fr.inputs['IOR'].default_value=1.5; mx=N.new('ShaderNodeMixShader'); L.new(fr.outputs[0],mx.inputs[0]); L.new(tr.outputs[0],mx.inputs[1]); L.new(g.outputs[0],mx.inputs[2]); L.new(mx.outputs[0],next(n for n in N if n.type=='OUTPUT_MATERIAL').inputs[0])
dm=B._drop(wm); nb=0
for i in range(4000):
    if nb>=150: break
    if i%4==0: x,y=E.x+R.gauss(0,.05),E.y+R.gauss(0,.05)
    else: x,y=R.uniform(-6.4,-5.87),R.uniform(5.6,6.95)
    p,nr,ob=down(x,y)
    if p is None or not ob.name.startswith('FISH_') or nr.z<.3 or (p-E).length<.02 or (nr.z>.80 and R.random()<.93): continue
    s=R.uniform(.0004,.0011)*(1.6 if R.random()<.08 else 1); o=B.obj('BEAD',dm,None,p+nr*.0009); o.rotation_mode='QUATERNION'; o.rotation_quaternion=nr.to_track_quat('Z','Y'); o.scale=(s*R.uniform(.9,1.3),s,s*.6); o.visible_shadow=False; nb+=1

wt=B.mat('MELT_WATER',(.93,.98,1),.0,0,0,1,ior=1.33); g_=[]; nx,ny=26,60
zs=sorted(p for p in (bed_z(R.uniform(-6.8,-5.95),R.uniform(5.1,7.3)) for _ in range(300)) if p is not None); zw=zs[int(len(zs)*.22)]+.006; print('water level',round(zw,3))
v=[(-6.87+.96*i/(nx-1),5.09+2.22*j/(ny-1),zw+.0009*noise.noise(V((i*.6,j*.6,2)))) for j in range(ny) for i in range(nx)]; mesh('MELT_WATER',v,[(j*nx+i,j*nx+i+1,(j+1)*nx+i+1,(j+1)*nx+i) for j in range(ny-1) for i in range(nx-1)],wt,None,True).visible_shadow=False

for i,o in enumerate(CUPLIB.steam(cup,S.collection,n=3,strength=1.)):
    o.parent=None; o.location=CUP+V(((i-1)*.006,(i-1)*.012,CUPLIB.FILL+.002)); o.rotation_euler=(0,0,-.22); nt=o.data.materials[0].node_tree; ix={n.name:n for n in nt.nodes}
    for f in range(238,364,4):
        nv=lambda s_,k: noise.noise(V((f/30*s_,k*3.7,.4)))
        for k,v_ in(('T',f/30*1.05+i*3.7),('LEAN',1.2*nv(1.3,20+i)+.5*nv(3.6,40+i)),('S',(.55,.34,.22)[i]*(1+.7*nv(1.1,30+i)))): B.kf(nt,f'nodes["{k}"].outputs[0].default_value',f,v_)

B.ROLL_OFF=('FISH_','EYE')

B.ice(E+V((-.02,-.05,0)),21,n=170,spread=(.30,.34),frm=(.75,-.25,.55),size=(.004,.015),seed=1,spray=9)
B.ice((-6.15,5.95,.95),74,n=120,spread=(.40,.45),frm=(-1.2,.2,.8),size=(.006,.022),seed=2)
B.ice((-6.2,5.35,.95),142,n=90,spread=(.45,.40),frm=(-1.2,.3,.8),size=(.006,.022),seed=3)
B.forklift([(258,(-3.0,24.5,0)),(300,(-2.3,18.6,0)),(335,(-.5,14.8,0)),(375,(1.8,11.0,0))])
def pan_fish(par):
    out=[]; M=Matrix(((1,0,0),(0,0,1),(0,-1,0))).to_4x4(); M.translation=V((-.19,-.008,0))
    for n_,me,vs_ in PARTS[1]: o=link(D.objects.new(n_,me)); o.parent=par; o.matrix_basis=M; o.visible_shadow=vs_; out.append(o)
    return out
B.PAN_FISH=pan_fish
B.build(3,24)
for n_ in('远窗',):
    for nd in D.materials[n_].node_tree.nodes:
        for k_ in('Emission Strength','Strength'):
            if k_ in nd.inputs and nd.type in('BSDF_PRINCIPLED','EMISSION'): nd.inputs[k_].default_value*=.05
SC.dress((-4.1,9.6,0),1.3,7,kinds=('plastic','carton'),avoid=[(CX,CY,.55)])

keys=[(1,E+Nn*.108+V((.034,-.020,0)),E,60),(26,E+Nn*.125+V((.042,-.060,.004)),E+V((-.004,-.004,0)),60),(75,(-5.83,5.93,1.10),(-6.09,6.34,.93),58),(125,(-5.77,5.05,1.16),(-6.11,5.52,.96),58),(160,(-5.74,4.80,1.20),(-6.06,5.32,1.0),62),
      (205,(-5.62,4.68,1.38),(-5.25,5.98,1.22),62),(255,(-5.56,4.70,1.66),(-5.12,6.15,1.72),70),(310,(-5.55,4.74,1.755),(-5.085,6.2,1.84),76),(360,(-5.54,4.80,1.765),(-5.085,6.25,1.845),79)]
FC=[(1,E),(40,E),(78,(-6.02,6.20,.91)),(125,(-6.05,5.45,.95)),(165,(-6.08,5.22,1.0)),(203,(-5.05,6.0,1.12)),(260,(-5.05,6.13,1.9)),(362,(-5.05,6.13,1.9))]
cam=K.camera(keys,shake=0,fstop=8,focus=FC)
def tremor(f):
    k=.0010+.0060*max(0,min(1,(f-25)/90))**1.5; n=lambda i,s: noise.noise(V((f*s,116.8+i*11.1,.5)))
    return V((n(0,.03),n(1,.03),n(2,.045)))*k, Matrix.Rotation(n(3,.04)*.3*k,3,'X')@Matrix.Rotation(n(4,.035)*.3*k,3,'Y')@Matrix.Rotation(n(5,.03)*.5*k,3,'Z')
C={(c.data_path,c.array_index):c for c in K.fcurves(cam)}; kl=[C['location',i].keyframe_points for i in range(3)]; kq=[C['rotation_quaternion',i].keyframe_points for i in range(4)]; CD={c.data_path:c for c in K.fcurves(cam.data)}
from mathutils import Quaternion
for n in range(len(kl[0])):
    f=kl[0][n].co.x; dp,dr=tremor(f); q=Quaternion([k[n].co.y for k in kq])@dr.to_quaternion()
    for i in range(3): kl[i][n].co.y+=dp[i]
    for i in range(4): kq[i][n].co.y=q[i]
for c in C.values(): c.update()
for f in range(0,362,5):
    z=CD['dof.focus_distance'].evaluate(f); le=CD['lens'].evaluate(f); cam.data.dof.aperture_fstop=max(2.0,min(13,.22*le*le/(50*z))); cam.data.dof.keyframe_insert('aperture_fstop',frame=f)
cam.data.dof.aperture_ratio=1.33

import look
def lamp(n,loc,to,size,power,col,sy=.05): d=D.lights.new(n,'AREA'); d.shape='RECTANGLE'; d.size=size; d.size_y=sy; d.energy=power; d.color=col; o=link(D.objects.new(n,d)); o.location=loc; o.rotation_euler=(V(to)-V(loc)).to_track_quat('-Z','Y').to_euler(); return o
k1=lamp('KEY_TUBE',(-6.95,7.25,1.95),(-6.05,5.9,1.0),1.2,20,(.80,.92,1)); k1.data.specular_factor=.55
lamp('KEY_WARM',(-4.62,7.45,2.10),(-5.05,6.3,1.8),.10,7,(1,.62,.30),.10)
lamp('KEY_EYE',E+V((-.34,.42,.30)),E,.07,.55,(1,.70,.42),.07)
lamp('KEY_DIAL',(-5.95,5.35,2.25),(-5.05,6.1,1.92),.10,1.6,(1,.78,.52),.10)
look.lowkey(key=['KEY_','EYE_','BEACON','FORK_HEAD'],fill=.03)
for n_ in('S16_HAZE','S16_BREATH'):
    if n_ in D.objects: D.objects[n_].hide_render=True
lk=D.collections.new('ONE_LAMP_IN_THE_EYE')
for o in S.objects:
    if o.name.startswith('FISH_') and ('CORNEA' in o.name or '_LID' in o.name): lk.objects.link(o)
for q_ in lk.collection_objects: q_.light_linking.link_state='EXCLUDE'
for o in S.objects:
    if o.type=='LIGHT' and o.name!='KEY_TUBE': o.light_linking.receiver_collection=lk
for f_ in(1,26):
    vc=((V([C['location',i].evaluate(f_) for i in range(3)]))-E).normalized(); print('GLINT',f_,[(o.name,round(math.degrees(((o.matrix_world.translation-E).normalized()+vc).angle(Nn)))) for o in S.objects if o.type=='LIGHT' and not o.hide_render and (o.matrix_world.translation-E).length<6])
if not S.get('LOOK_BAKED'):
    for n in S.world.node_tree.nodes:
        if n.type=='BACKGROUND': n.inputs[1].default_value*=.4
    look.haze(.007,box=((-8.2,3.2,.02),(1.5,24,4.2)))
look.wear(1.0,skip=('EYE','ICE','GLASS','STEAM','BEACON','CAB','DROP','WATER','DIAL','DRUM','CUP','COFFEE','SCAN'))

for ch in 'Benny Tedsco　66岁，家里卖了四代鱼': T._W.setdefault((ch,'NotoSansSC-Regular.otf'),.6)
T.name_card('Benny',258,360,loc=(-4.93,6.1,1.45),face=None,size=.115,title='Benny Tedesco　66岁，家里卖了四代鱼')
S.frame_set(1); T.finish(cam)
