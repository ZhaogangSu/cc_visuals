"""render script"""
import sys,os,subprocess,tempfile
HD=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(os.path.dirname(HD)); sys.path.insert(0,os.path.join(os.path.dirname(ROOT),'脚本'))
from lib import *
import numpy as np, lib as LB
L7=os.environ.get('S11_L7','/tmp/a/k/07-06/lib')
bpy.ops.wm.read_factory_settings(use_empty=True); TMP=tempfile.mkdtemp(); sys.path.insert(0,ROOT+'/lib'); import hero
S=bpy.context.scene; W=bpy.data.worlds.new('夜'); S.world=W; W.use_nodes=True; W.node_tree.nodes['Background'].inputs[0].default_value=(.10,.14,.22,1); W.node_tree.nodes['Background'].inputs[1].default_value=.02
S.view_settings.view_transform='AgX'; S.view_settings.look='AgX - Medium High Contrast'
r=random.Random(76); RIM=1.02; HX,HY,RAD=1.06,.37,.09; IX,IY=.985,.295; BZ=.90

def velvet(name,color,size=.22,bump=.35):
    """render script"""
    s=N(name); I=s.b.inputs; o=s.new('ShaderNodeTexCoord').outputs['Object']; mp=s.new('ShaderNodeMapping'); s.set(mp,0,o); mp.inputs['Scale'].default_value=(1/size,)*3
    x=s.new('ShaderNodeTexImage',projection='BOX',projection_blend=.3); x.image=img(f'{LIB}/t/velour_velvet/Displacement.jpg',True); s.set(x,0,mp.outputs[0])
    n=s.noise(s.scale(o,(1,1.8,1)),1700,2); wv=s.new('ShaderNodeTexNoise'); s.set(wv,'Vector',s.scale(o,(1,2.1,1.3))); wv.inputs['Scale'].default_value=6.5; wv.inputs['Detail'].default_value=3; wv.inputs['Distortion'].default_value=1.6
    nap=s.ramp(wv.outputs[0],.44,.56); st=s.noise(s.scale(o,(2.2,26,8)),3.4,4,.6); fing=s.ramp(st,.56,.64); f=s.math('ADD',s.math('MULTIPLY',nap,.62),s.math('MULTIPLY',fing,.38))
    c=s.mix(f,tuple(k*.70 for k in color),color); c=s.mix(s.ramp(x.outputs[0],.3,.7,.30,0),c,tuple(k*.5 for k in color)); c=s.mix(s.ramp(s.noise(o,3,7,.7),.5,.75,0,.18),c,(.42,.35,.25))
    s.set(s.b,'Base Color',c); I['Roughness'].default_value=.92; I['Specular IOR Level'].default_value=.12
    s.set(s.b,'Sheen Weight',s.ramp(f,0,1,.35,1.)); s.set(s.b,'Sheen Roughness',s.ramp(f,0,1,.50,.24)); I['Sheen Tint'].default_value=(1,.95,.86,1)
    I['Subsurface Weight'].default_value=.10; I['Subsurface Radius'].default_value=(.006,.004,.003)
    h=s.math('ADD',s.math('MULTIPLY',x.outputs[0],.0010),s.math('MULTIPLY',n,.0007)); h=s.math('ADD',h,s.math('MULTIPLY',f,.0011)); s.set(s.b,'Normal',s.bump(h,.85,1.)); return s.m
VV=velvet('象牙白天鹅绒',(.80,.735,.62)); VF=velvet('象牙白天鹅绒_盖布',(.80,.745,.64))
def translu(m,k):
    t=m.node_tree; n=t.nodes; o=next(x for x in n if x.type=='OUTPUT_MATERIAL'); p=next(x for x in n if x.type=='BSDF_PRINCIPLED'); tr=n.new('ShaderNodeBsdfTranslucent'); tr.inputs[0].default_value=(.90,.80,.66,1); mx=n.new('ShaderNodeMixShader'); mx.inputs[0].default_value=k; t.links.new(p.outputs[0],mx.inputs[1]); t.links.new(tr.outputs[0],mx.inputs[2]); t.links.new(mx.outputs[0],o.inputs[0])
translu(VF,.48); VF.use_fake_user=True; VB=velvet('象牙白天鹅绒_包边',(.83,.765,.65))
BLACK=mat('棺内的黑',(0,0,0),1,spec=0,var=0); RUB=mat('橡胶密封条',(.012,.012,.013),.55,spec=.4,var=.2,bumpy=.2,bscale=300)
CHIP=mat('木屑',(.80,.62,.40),.85,var=.3); BLK=mat('黑胶线',(.02,.02,.02),.5)

col('棺材'); Z0=.598; H=hero.add('casket',at=(0,0,Z0),rotz=90)
def inroot(o,p='CASKET_ROOT'):
    o.parent=H[p]; o.matrix_parent_inverse=Matrix(); return o

bm=bmesh.new(); v=[bm.verts.new((x,y,z)) for z in(.034,.2795) for x,y in((-.312,-1.012),(.312,-1.012),(.312,1.012),(-.312,1.012))]
for f in((0,1,2,3),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)): bm.faces.new([v[i] for i in f])
inroot(obj('夹层里的黑',bm,BLACK))

CH=mat('推架_铬',(.55,.55,.57),.2,metal=1,var=.1); BLK=mat('推架_轮',(.02,.02,.02),.5)
bx('推架_面',-.8,.8,-.26,.26,.555,.598,mat('推架_毡',(.03,.03,.035),.95,sheen=.4));
for a in(-1,1):
    for b in(-1,1): tube(f'推架_腿{a}{b}',[(a*.62,b*.22,.56),(-a*.55,b*.22,.09)],.013,CH); cyl(f'推架_轮{a}{b}',.055,.03,(a*.55,b*.22+.015,.055),BLK,rot=(pi/2,0,0))

bm=bmesh.new()
for i in range(2600):
    y=r.gauss(.38,.36); x=-.276+.004+abs(r.gauss(0,.030)) if r.random()<.75 else r.uniform(-.26,.26)
    if abs(y)>.96 or abs(x)>.272: continue
    s_=r.uniform(.0003,.0011)*(1.8 if r.random()<.05 else 1); M=Matrix.Translation((x,y,.0092+s_*.3))@Matrix.Rotation(r.uniform(0,6),4,'Z')@Matrix.Rotation(r.uniform(-.5,.5),4,'X'); bmesh.ops.create_cube(bm,size=1,matrix=M@Matrix.Diagonal((s_*r.uniform(1,3),s_,s_*.5,1)))
inroot(obj('锯末',bm,CHIP),'PINE_BOARD_ROOT')

col('原件')
lathe('原件_钉子',[(0,-.052),(.0014,-.046),(.0014,-.0025),(.0019,-.0012),(.0040,-.0009),(.0043,-.0004),(.0042,.0002),(.0030,.0007),(0,.0009)],bpy.data.materials['S16_nail'],n=20)
bm=bmesh.new()
for k in range(5):
    bm=bmesh.new(); L=r.uniform(.0016,.0040); nseg=7; cu=r.uniform(20,60)*(1 if k else 0); v=[]
    for i in range(nseg+1):
        t=i/nseg; a=t*2.4*(k>0); R_=L/2.4; p=(sin(a)*R_,0,(1-cos(a))*R_) if k else ((t-.5)*L,0,0); wd=.0007*(1-.5*abs(2*t-1)); v.append((bm.verts.new((p[0],-wd,p[2])),bm.verts.new((p[0],wd,p[2]+.0001))))
    for a,b in zip(v,v[1:]): bm.faces.new((a[0],b[0],b[1],a[1]))
    obj(f'原件_木屑{k}',bm,CHIP,180)
BD=mat('念珠_乌木',(.040,.016,.010),.22,coat=.7,var=.3); SV=mat('念珠_旧银',(.72,.69,.64),.24,metal=1,var=.25,dirt=.45,dirtc=(.05,.045,.04))
lathe('原件_珠',[(.0006,-.0040),(.0016,-.0037),(.0031,-.0026),(.0038,-.0009),(.0038,.0009),(.0031,.0026),(.0016,.0037),(.0006,.0040)],BD,rot=(0,0,0),n=20,smooth=60)
lathe('原件_大珠',[(.0007,-.0056),(.0026,-.0052),(.0045,-.0036),(.0053,-.0012),(.0053,.0012),(.0045,.0036),(.0026,.0052),(.0007,.0056)],SV,n=24,smooth=60,flute=.05,fn=8)
tube('原件_链环',[(0,0,-.0026),(.0007,0,-.0012),(-.0007,0,.0012),(0,0,.0026)],.00035,SV,n=6,smooth_path=2)

bm=bmesh.new()
for sz,lc in(((.0058,.0032,.034),(0,0,-.017)),((.022,.0032,.0058),(0,0,-.0115))):
    k=bmesh.new(); bmesh.ops.create_cube(k,size=1); bmesh.ops.scale(k,vec=sz,verts=k.verts); bmesh.ops.bevel(k,geom=k.edges[:],offset=.0009,segments=3,profile=.5,affect='EDGES'); bmesh.ops.translate(k,vec=lc,verts=k.verts); me=bpy.data.meshes.new('t'); k.to_mesh(me); k.free(); bm.from_mesh(me)
for x,z in((.0118,-.0115),(-.0118,-.0115),(0,-.0348),(0,.0012)): bmesh.ops.create_uvsphere(bm,u_segments=16,v_segments=10,radius=.0033,matrix=Matrix.Translation((x,0,z)))
obj('原件_十字',bm,SV,40)
lathe('原件_圣牌',[(0,.0010),(.0062,.0010),(.0070,.0014),(.0078,.0008),(.0078,-.0008),(.0070,-.0014),(.0062,-.0010),(0,-.0010)],SV,n=36)

col('房间'); WL=tmat('墙_灰泥',"worn_plaster_wall",1.9,tint=(.42,.47,.44),gain=.75,rough=(.55,.95),bump=.8,dist=.006,dirt=.5,drip=.5); CE=mat('天花',(.10,.10,.095),.9,bumpy=.4); WD=tmat('深色木作','dark_wood',.9,tint=(.9,.72,.6),gain=.5,rough=(.25,.6),bump=.5,dist=.002)
def l7(name,tid,size,tint,gain,rough,bump,**k):
    LB.LIB=L7; m=tmat(name,tid,size,tint=tint,gain=gain,rough=rough,bump=bump,**k); LB.LIB=LIB; return m
TILE=l7('墙砖','long_white_tiles',1.1,(.62,.68,.63),.62,(.10,.55),.6,dirt=.45,drip=.5,dist=.004); FL=l7('地砖','worn_tile_floor',1.3,(.75,.78,.76),.55,(.18,.75),.7,dirt=.3,dist=.004)
X0,X1,Yb,Yf,Zt=-3.3,3.5,2.35,-4.7,3.1; bx('地',X0,X1,Yf,Yb,-.05,0,FL); bx('天花板',X0,X1,Yf,Yb,Zt,Zt+.05,CE); bx('左墙',X0-.1,X0,Yf,Yb,0,Zt,WL); bx('右墙',X1,X1+.1,Yf,Yb,0,Zt,WL); bx('前墙',X0,X1,Yf-.1,Yf,0,Zt,WL)
WX0,WX1,WZ0,WZ1=.75,2.85,1.32,2.78; M=Matrix(((1,0,0,X0),(0,1,0,Yb),(0,0,1,0),(0,0,0,1))); wall('窗墙',M,X1-X0,Zt,[(WX0-X0,WX1-X0,WZ0,WZ1)],WL,thick=.22)
bx('墙砖_左',X0,WX0-.10,Yb-.014,Yb+.001,.0,1.52,TILE); bx('墙砖_中',WX0-.10,WX1+.10,Yb-.014,Yb+.001,0,1.27,TILE); bx('墙砖_右',WX1+.10,X1,Yb-.014,Yb+.001,0,1.52,TILE)
fr=.055
for a in((WX0-.09,WX1+.09,Yb-.03,Yb+.0,WZ1,WZ1+.10),(WX0-.09,WX0,Yb-.03,Yb,WZ0,WZ1),(WX1,WX1+.09,Yb-.03,Yb,WZ0,WZ1),(WX0-.12,WX1+.12,Yb-.09,Yb+.08,WZ0-.045,WZ0),(WX0,WX1,Yb+.06,Yb+.10,WZ0,WZ0+fr),(WX0,WX1,Yb+.06,Yb+.10,WZ1-fr,WZ1),(WX0,WX1,Yb+.05,Yb+.10,2.03,2.075),(WX0,WX0+fr,Yb+.06,Yb+.10,WZ0,WZ1),(WX1-fr,WX1,Yb+.06,Yb+.10,WZ0,WZ1)): bx('窗框',*a,WD)
for i in(1,2): x=WX0+(WX1-WX0)*i/3; bx('窗棂',x-.014,x+.014,Yb+.065,Yb+.095,WZ0,WZ1,WD)
sn=mat('窗外积雪',(.80,.84,.90),.8,bumpy=.5,bscale=40,sss=.2)
snowcap('窗台雪',WX0,WX1,Yb+.10,Yb+.215,WZ0+.01,.07,sn,step=.02,seed=3); snowcap('中梃雪',WX0+.05,WX1-.05,Yb+.098,Yb+.125,2.07,.022,sn,step=.012,seed=6)
s=N('窗外夜空'); p=s.new('ShaderNodeSeparateXYZ'); s.set(p,0,s.pos()); c=s.mix(s.ramp(p.outputs[2],.8,4.2),(.105,.125,.165),(.020,.030,.052)); cl=s.noise(s.pos(),.55,4); c=s.mix(s.ramp(cl,.4,.75,0,.4),c,(.13,.12,.12)); s.b.inputs['Base Color'].default_value=(0,0,0,1); s.set(s.b,'Emission Color',c); s.b.inputs['Emission Strength'].default_value=1.8; SKY=s.m
quad('夜空幕',16,9,(0,7.5,2.8),(pi/2,0,0),SKY); BM=tmat('对街楼','red_brick_03',2.2,gain=.35)
for i,(a,b_,z) in enumerate(((-6,-2.4,3.0),(-2.4,-.4,2.35),(.9,3.0,2.7),(3.0,6,3.6))): bx(f'对街楼{i}',a,b_,6.6,6.9,-1,z,BM); snowcap(f'对街雪{i}',a,b_,6.55,6.9,z,.10,sn,step=.06,seed=i)
for i,(x,z,k) in enumerate(((-4.1,2.2,(1,.55,.2)),(-3.3,1.6,(1,.62,.28)),(1.6,2.0,(1,.6,.25)),(2.3,1.45,(1,.5,.2)),(-1.5,1.75,(1,.66,.33)))): quad(f'对街窗{i}',.30,.42,(x,6.58,z),(pi/2,0,0),emis(f'对街窗光{i}',k,3))
FK=emis('雪花',(.80,.87,1.),.7)
for L_,(ya,yb,ra,rb,n) in enumerate(((2.75,3.3,.0035,.008,900),(3.4,5.2,.006,.013,1500))):
    bm=bmesh.new()
    for i in range(n): bmesh.ops.create_icosphere(bm,subdivisions=1,radius=r.uniform(ra,rb),matrix=Matrix.Translation((r.uniform(-2.6,2.8)*(1+.3*L_),r.uniform(ya,yb),r.uniform(0,16))))
    obj(f'落雪{L_}',bm,FK,180)
def P(mid,loc,rz=0,sc=1.,rot=None,l7_=True,name=None):
    LB.LIB=L7 if l7_ else LIB; o=imp(mid,loc,rot or (0,0,rz),sc,name=name); LB.LIB=LIB; return o

LX,LY,LZ=-.30,.05,2.28; P('hanging_industrial_lamp',(LX,LY,LZ),.6,1.,name='工作灯'); lathe('工作灯_泡',[(0,-.055),(.022,-.050),(.038,-.030),(.040,-.008),(.028,.02),(.018,.04),(0,.04)],emis('灯泡光1',(1,.72,.42),40),loc=(LX,LY,LZ+.10),n=32,smooth=180)
LP_=bpy.data.objects.new('工作灯_轴',None); link(LP_); LP_.location=(LX,LY,3.05); tube('工作灯_线',[(LX,LY,LZ+1.3),(LX+.02,LY+.05,Zt-.02),(X1,LY+.4,Zt-.03)],.006,BLK,smooth_path=2)
d=Vector((-.15,-.05,.95))-Vector((LX,LY,LZ));d=Vector((.30,-.16,.95))-Vector((LX,LY,LZ)); light('灯_工作灯','SPOT',(LX,LY,LZ+.045),60,(1,.72,.42),.045,rot=d.to_track_quat('-Z','Y').to_euler(),spot=82); bpy.data.lights['灯_工作灯'].spot_blend=.6;
light('灯_工作灯余光','POINT',(LX,LY,LZ-.05),2,(1,.72,.42),.12); bpy.data.objects['灯_工作灯余光'].visible_glossy=False

for n_ in('工作灯','工作灯_泡','灯_工作灯','灯_工作灯余光'): o_=bpy.data.objects[n_]; o_.parent=LP_; o_.matrix_parent_inverse=Matrix.Translation(-LP_.location)
light('灯_窗光','AREA',(1.80,Yb-.02,2.05),7,(.50,.68,1.),2.0,rot=(-pi/2+.25,0,0),sy=1.4); bpy.data.objects['灯_窗光'].visible_camera=False; bpy.data.objects['灯_窗光'].visible_glossy=False

quad('走廊门_板',.30,1.35,(X0+.012,-1.35,1.30),(pi/2,0,pi/2),emis('走廊光',(1,.74,.46),1.2))
light('灯_门缝','AREA',(-.35,-1.75,.30),3,(.62,.76,1.),2.4,rot=(radians(-60),0,0),sy=.03); o_=bpy.data.objects['灯_门缝']; o_.visible_camera=False; o_.rotation_euler=(Vector((0,-.36,.95))-o_.location).to_track_quat('-Z','Y').to_euler()
for a in((-1.62,-1.50,0,2.16),(-1.20,-1.08,0,2.16),(-1.50,-1.20,0,.62),(-1.50,-1.20,1.98,2.16),(-1.50,-1.20,1.28,1.31)): bx('走廊门_框',X0,X0+.05,a[0],a[1],a[2],a[3],WD)

P('tool_cart',(1.78,1.55,0),-.18); P('drawer_cabinet',(-1.75,2.06,0),.02); P('drawer_cabinet',(-2.92,2.05,0),-.015); P('vintage_cabinet_01',(-.42,2.0,0),0); P('industrial_storage_cart',(-2.55,.55,0),1.45); P('metal_trash_can',(-2.8,1.35,0),1.2,.8,l7_=False); P('metal_stool_01',(-1.9,-.95,0),.7,.9); P('trashbag',(3.05,.2,0),.4,.9,l7_=False); P('wooden_ladder_02',(3.0,-.9,0),1.7,.95,l7_=False); P('wooden_broom',(1.33,2.24,0),.2,rot=(.10,.07,.2),l7_=False)
P('side_table_01',(-1.55,1.35,0),.3,1.2,l7_=False); P('potted_plant_01',(-3.0,-.9,0),1,.9,l7_=False) if 0 else None
Tz=.955
for m,x,y,rz,sc,a in(('medical_box',1.52,1.60,.3,.8,1),('garden_gloves_01',1.92,1.38,1.1,1,1),('bleach_bottle',2.18,1.66,.4,1,1),('multi_cleaner_bottle',2.08,1.74,2,1,1),('plastic_bottle_gallon',2.24,1.42,1.2,1,1),('medical_tape',1.72,1.32,0,1.2,1),('medical_tape',1.76,1.37,.6,1.1,1),('measuring_tape_01',1.62,1.30,.8,1,1),('spray_paint_bottles',1.98,1.72,.3,1,1),('cleaner_tin_01',1.86,1.70,0,1,0),('can_rusted',1.30,1.66,0,.9,0)): P(m,(x,y,Tz-.03),rz,sc,l7_=bool(a))
for m,x,y,z,rz,sc,a in(('metal_toolbox',-1.95,2.02,1.88,.2,1,1),('cardboard_box_01',-1.42,2.02,1.88,1.5,.8,0),('cardboard_box_01',-2.75,2.0,1.88,1.65,.95,0),('plastic_crate_01',-3.05,2.0,1.88,.1,.9,0),('brass_vase_01',-1.62,1.28,.66,0,.75,0),('ceramic_vase_01',-1.42,1.42,.66,0,.7,0),('brass_vase_03',-1.72,1.44,.66,0,1,0),('cardboard_box_01',2.75,1.12,0,.3,1,0),('cardboard_box_01',2.70,1.14,.34,.55,.85,0),('wooden_crate_01',-2.4,-2.2,0,1.4,1,0),('plastic_crate_01',-2.45,-2.1,.35,1.2,1,0),('wooden_crate_02',2.95,-1.3,0,.1,.9,0),('wooden_bucket_01',1.35,1.98,0,.1,.9,0),('dustpan',1.05,2.12,0,.6,1,0),('brass_candleholders',-1.02,2.28,.0,0,1,0),('power_box_01',-3.05,-.6,1.5,0,.9,0),('metal_stool_01',.35,1.95,0,.2,.85,1),('medical_box',.35,1.95,.75,.4,.8,1),('bleach_bottle',-1.60,2.05,.02,.1,1,1),('cleaner_tin_01',-1.24,1.30,.66,.3,1,0)): P(m,(x,y,z),rz,sc,l7_=bool(a))
P('industrial_wall_lamp',(.55,2.33,2.2),0,.8); P('modular_industrial_pipes_01',(-2.9,-2.2,0),pi/2,1.1,l7_=False)
for i in range(4): bx(f'叠布{i}',.17+.01*i,.53-.008*i,1.80,2.10,.86+.028*i,.884+.028*i,VV,bev=.011,seg=4)
tube('地上的线',[(1.9,1.2,.004),(1.6,.6,.004),(1.75,-.1,.004),(1.3,-.6,.004),(1.55,-1.3,.004),(2.6,-1.6,.004)],.0045,BLK,smooth_path=3)
q=bpy.data.collections['原件'];
for o in list(q.objects): o.hide_render=True
bpy.data.orphans_purge(do_recursive=True)
KEEP={n.image.name for c_ in hero.colls() for o in c_.all_objects for s_ in o.material_slots if s_.material and s_.material.node_tree for n in s_.material.node_tree.nodes if n.type=='TEX_IMAGE' and n.image}
for k,i in enumerate(list(bpy.data.images)):
    w_=i.size[0]
    if w_<1: continue
    if i.packed_file and i.name in KEEP: continue
    if w_>1024: i.scale(1024,1024)
    if any(o_ in i.name for o_ in('K-JPG','Diffuse','Rough','Displacement')): i.pack(); continue

    if w_>512: i.scale(512,512)
    f_=f'{TMP}/bg{k}.jpg'; i.file_format='JPEG'; i.save(filepath=f_,quality=88); n_=bpy.data.images.load(f_); n_.colorspace_settings.name=i.colorspace_settings.name; nm=i.name; i.user_remap(n_); bpy.data.images.remove(i); n_.name=nm; n_.pack()
out=ROOT+'/sets/coffin_07-06.blend'; bpy.context.preferences.filepaths.save_version=0; hero.done(out); print('SET',round(os.path.getsize(out)/1e6,1),'MB',sum(len(o.data.polygons) for o in bpy.data.objects if o.type=='MESH'),'面')

