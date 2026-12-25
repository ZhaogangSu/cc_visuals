import sys,os; ROOT=os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../..')); sys.path.insert(0,ROOT+'/cluster/lib')
import bpy,math,random; import text3d as T, s20, look, room_s20
import numpy as np
from mathutils import Vector,Matrix,Euler
N=360; HERE=os.path.dirname(os.path.abspath(__file__)); D=bpy.data; S=s20.begin(N); R=random.Random(2005); C0=S.collection; PI=math.pi
def lerp(p,x): return float(np.interp(x,[a for a,_ in p],[b for _,b in p]))
def bb(o):
    P=[o.matrix_world@Vector(c) for c in o.bound_box]; return [min(p[i] for p in P) for i in range(3)]+[max(p[i] for p in P) for i in range(3)]
bpy.context.view_layer.update()

def mat(name,col,rough=.6,var=.12,metal=0.,bump=.0,bs=60,coat=0.,trans=0.,tex=None,sheen=0.,emit=0.):
    m=D.materials.new('T5_'+name); m.use_nodes=True; t=m.node_tree; n=t.nodes; b=next(x for x in n if x.type=='BSDF_PRINCIPLED'); L=t.links.new; out=next(x for x in n if x.type=='OUTPUT_MATERIAL')
    b.inputs['Roughness'].default_value=rough; b.inputs['Metallic'].default_value=metal; b.inputs['Coat Weight'].default_value=coat; b.inputs['Sheen Weight'].default_value=sheen
    tc=n.new('ShaderNodeTexCoord'); nz=n.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value=7; nz.inputs['Detail'].default_value=6; L(tc.outputs['Object'],nz.inputs['Vector'])
    if tex:
        im=n.new('ShaderNodeTexImage'); im.image=tex if not isinstance(tex,str) else D.images.load(HERE+'/'+tex); im.extension='EXTEND'; uv=n.new('ShaderNodeUVMap'); uv.uv_map='UVMap'; L(uv.outputs[0],im.inputs[0]); src=im.outputs[0]
    else:
        r=n.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].position=.3; r.color_ramp.elements[1].position=.7
        r.color_ramp.elements[0].color=(*[c*(1-var) for c in col],1); r.color_ramp.elements[1].color=(*[min(1,c*(1+var)) for c in col],1); L(nz.outputs[0],r.inputs[0]); src=r.outputs[0]
    L(src,b.inputs['Base Color'])
    if emit: L(src,b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value=emit
    if bump:
        z=n.new('ShaderNodeTexNoise'); z.inputs['Scale'].default_value=bs; z.inputs['Detail'].default_value=4; L(tc.outputs['Object'],z.inputs['Vector']); bp=n.new('ShaderNodeBump'); bp.inputs['Distance'].default_value=bump; bp.inputs['Strength'].default_value=.7; L(z.outputs[0],bp.inputs['Height']); L(bp.outputs[0],b.inputs['Normal'])
    if trans:
        tr=n.new('ShaderNodeBsdfTranslucent'); mx=n.new('ShaderNodeMixShader'); mx.inputs[0].default_value=trans; L(src,tr.inputs[0]); L(b.outputs[0],mx.inputs[1]); L(tr.outputs[0],mx.inputs[2]); L(mx.outputs[0],out.inputs[0])
    return m
def translucent_copy(m,k=.6):
    m=m.copy(); t=m.node_tree; b=next(x for x in t.nodes if x.type=='BSDF_PRINCIPLED'); out=next(x for x in t.nodes if x.type=='OUTPUT_MATERIAL' and x.is_active_output)
    src=b.inputs['Base Color'].links[0].from_socket; tr=t.nodes.new('ShaderNodeBsdfTranslucent'); mx=t.nodes.new('ShaderNodeMixShader'); mx.inputs[0].default_value=k
    t.links.new(src,tr.inputs[0]); t.links.new(b.outputs[0],mx.inputs[1]); t.links.new(tr.outputs[0],mx.inputs[2]); t.links.new(mx.outputs[0],out.inputs[0]); return m
def scan(m,img,scale,strength,grey=None,gmix=.6,uvname='UVMap'):
    """render script"""
    t=m.node_tree; n=t.nodes; L=t.links.new; uv=n.new('ShaderNodeUVMap'); uv.uv_map=uvname; mp=n.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(*scale,1); L(uv.outputs[0],mp.inputs[0])
    oi=n.new('ShaderNodeObjectInfo'); cx=n.new('ShaderNodeCombineXYZ'); L(oi.outputs['Random'],cx.inputs[0]); L(oi.outputs['Random'],cx.inputs[1]); L(cx.outputs[0],mp.inputs['Location'])
    im=n.new('ShaderNodeTexImage'); im.image=D.images.load(HERE+'/'+img,check_existing=True); im.image.colorspace_settings.name='Non-Color'; L(mp.outputs[0],im.inputs[0]); nm=n.new('ShaderNodeNormalMap'); nm.uv_map=uvname; nm.inputs['Strength'].default_value=strength; L(im.outputs[0],nm.inputs['Color'])
    for b in [x for x in n if x.type in('BSDF_PRINCIPLED','BSDF_TRANSLUCENT')]:
        P=b.inputs['Normal']; up=P.links[0].from_node if P.is_linked else None
        if up and up.type=='BUMP' and not up.inputs['Normal'].is_linked: L(nm.outputs[0],up.inputs['Normal'])
        elif not up: L(nm.outputs[0],P)
        if grey and b.type=='BSDF_PRINCIPLED':
            g=n.new('ShaderNodeTexImage'); g.image=D.images.load(HERE+'/'+grey,check_existing=True); g.image.colorspace_settings.name='Non-Color'; L(mp.outputs[0],g.inputs[0])
            mr=n.new('ShaderNodeMapRange'); L(g.outputs[0],mr.inputs[0]); mr.inputs[1].default_value=.40; mr.inputs[2].default_value=.80; mr.inputs[3].default_value=.35; mr.inputs[4].default_value=1.5; mx=n.new('ShaderNodeMix'); mx.data_type='RGBA'; mx.blend_type='MULTIPLY'; mx.inputs[0].default_value=gmix
            C=b.inputs['Base Color']; src=C.links[0].from_socket; L(src,mx.inputs[6]); L(mr.outputs[0],mx.inputs[7]); L(mx.outputs[2],C)
    return m
def mesh(name,V,F,mats,uv=None,smooth=False,parent=None,loc=(0,0,0),rot=(0,0,0),s=1.):
    m=D.meshes.new(name); m.from_pydata([tuple(map(float,v)) for v in V],[],F); m.update()
    for x in(mats if isinstance(mats,(list,tuple)) else [mats]): m.materials.append(x)
    if uv is not None: m.uv_layers.new(name='UVMap').data.foreach_set('uv',np.array(uv,'f').ravel())
    if smooth: m.polygons.foreach_set('use_smooth',[True]*len(F))
    return put(m,parent,loc,rot,s,name)
def put(m,parent=None,loc=(0,0,0),rot=(0,0,0),s=1.,name=None):
    o=D.objects.new(name or m.name,m); C0.objects.link(o); o.parent=parent; o.location=loc; o.rotation_euler=rot; o.scale=(s,)*3; return o
def box(name,lo,hi,m,parent=None,bev=0.,rot=(0,0,0)):
    c=[(a+b)/2 for a,b in zip(lo,hi)]; h=[(b-a)/2 for a,b in zip(lo,hi)]
    V=[(x*h[0],y*h[1],z*h[2]) for z in(-1,1) for x,y in((-1,-1),(1,-1),(1,1),(-1,1))]; F=[(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(4,5,6,7),(3,2,1,0)]
    o=mesh(name,V,F,m,uv=[(0,0),(1,0),(1,1),(0,1)]*6,parent=parent,loc=c,rot=rot)
    if bev: q=o.modifiers.new('b','BEVEL'); q.width=bev; q.segments=2
    return o
def tube(name,P,r,m,parent=None,n=10,rr=None):
    P=[Vector(p) for p in P]; V=[]; F=[]
    for i,p in enumerate(P):
        d=(P[min(i+1,len(P)-1)]-P[max(i-1,0)]).normalized(); a=d.orthogonal().normalized() if abs(d.z)>.98 else d.cross(Vector((0,0,1))).normalized(); b=d.cross(a); q=rr[i] if rr else r
        V+=[p+a*q*math.cos(2*PI*j/n)+b*q*math.sin(2*PI*j/n) for j in range(n)]
    for i in range(len(P)-1): F+=[(i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j) for j in range(n)]
    F+=[tuple(range(n))[::-1],tuple(range((len(P)-1)*n,len(P)*n))]; return mesh(name,V,F,m,smooth=True,parent=parent)
def light(name,kind,loc,energy,col,size=.05,to=None,parent=None,spot=60,cam=False,gl=True):
    d=D.lights.new(name,kind); d.energy=energy; d.color=col
    if kind=='AREA': d.size=size
    else: d.shadow_soft_size=size
    if kind=='SPOT': d.spot_size=math.radians(spot); d.spot_blend=.5
    o=D.objects.new(name,d); C0.objects.link(o); o.parent=parent; o.location=loc; o.visible_camera=cam; o.visible_glossy=gl
    if to: o.rotation_euler=(Vector(to)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
    return o

for old,new in(('car_front.jpg','car_front.jpg'),('phone.jpg','phone_box.jpg')):
    a=D.images.get(old); im=D.images.load(HERE+'/'+new); im.name='T5_'+new
    for m in D.materials:
        if m.node_tree:
            for n in m.node_tree.nodes:
                if n.type=='TEX_IMAGE' and n.image==a: n.image=im

cl=D.objects['蓝布']; keep=[cl]+[o for o in D.objects if o.name.startswith('刨花') and o.parent and o.parent.name=='寿板_根']; C_=D.collections['寿板']
for o in keep:
    w=o.matrix_world.copy(); o.parent=None; o.matrix_world=w
    for c in list(o.users_collection): c.objects.unlink(o)
    C0.objects.link(o)
for o in list(C_.all_objects): D.objects.remove(o)
for c in [*C_.children_recursive,C_]: D.collections.remove(c)
for m in [m for m in D.materials if m.name.startswith(('大漆','杉木','底漆','旧板凳')) and not m.users]: D.materials.remove(m)
s20.append('coffin_s20.blend',['寿板2']); D.objects['寿板_根'].location=(.22,8.98,.36)
for md in cl.modifiers:
    if md.type=='SHRINKWRAP': md.target=D.objects[md.name[2:]]
for m in D.materials:
    q=m.node_tree and m.node_tree.nodes.get('灰量')
    if q and m.name.startswith(('大漆','金箔')): q.outputs[0].default_value=.08
for n in('盒_box_wash.008','盒_box_tv.003','wooden_ladder','网_价牌2.013'):
    if n in D.objects: D.objects[n].hide_render=True
bpy.context.view_layer.update()

rig=room_s20.rig('flicker',start=12,frames=N,power=dict(TUBE_FRONT=2.6,TUBE_BACK=0,SHRINE=.32,STREET=.6,DAWN=.5)); G=room_s20.GROUPS; G['IN1']=(('日光灯_里1_光',1.),); G['IN2']=(('日光灯_里2_光',1.),)
PULL=262
FL=((0,.85),(1,.60),(2,0),(12,0),(13,.55),(14,.30),(15,0),(17,0),(18,.95),(19,.80),(20,.35),(22,.70),(27,.70),(29,.28),(31,1.))
FB=((0,.7),(1,.4),(2,0),(5,0),(6,.9),(7,.6),(8,.05),(11,.05),(12,1.),(14,.45),(16,.85),(18,.3),(20,1.))
room_s20.key('IN1',[(1,0),(PULL+6,0)]+[(PULL+7+f,3.0*v) for f,v in FB]); room_s20.key('IN2',[(1,0),(PULL+14,0)]+[(PULL+15+f,1.5*v) for f,v in FB])
room_s20.key('EDGE',[(1,0),(PULL+27,0),(PULL+45,.5)])
hl=light('灵车大灯','SPOT',(-3.2,-3.0,.85),60,(1,.90,.74),.05,to=(.2,2.2,1.),spot=40)
for f,p,to in((1,(-3.4,-3.4,.85),(-.9,2.6,1.05)),(20,(-2.0,-3.4,.85),(1.1,2.2,1.05))):
    hl.location=p; hl.rotation_euler=(Vector(to)-Vector(p)).to_track_quat('-Z','Y').to_euler(); hl.keyframe_insert('location',frame=f); hl.keyframe_insert('rotation_euler',frame=f)
s20.key(hl.data,'energy',[(1,60),(17,60),(21,8),(27,0)])

VL=D.objects['纸别墅']; VM=VL.matrix_world.copy()
def vw(x,y,z): return tuple(VM@Vector((x,y,z)))
trm={}
for o in VL.children:
    if o.type=='MESH' and o.name.startswith(('别墅1层','别墅2层','别墅3层')):
        for i,m in enumerate(o.data.materials):
            if m.name not in trm: trm[m.name]=scan(translucent_copy(m,.62),'crease_nor.jpg',(1.3,.7),.85)
            o.material_slots[i].link='OBJECT'; o.material_slots[i].material=trm[m.name]
W2=next(o for o in VL.children if o.name.startswith('别墅2层')); mf,ms=[x.material for x in W2.material_slots]; W2.hide_render=True
z0,z1=.456,.786; a,b,yc=.31,.20,.08; H=z1-z0
U0,U1,V0,V1=.402,.602,.105,.885
def wall(y,sgn,name):
    us=[0,U0,U1,1]; vs=[0,V0,V1,1]; V=[];F=[];uv=[]
    for i in range(3):
        for j in range(3):
            if i==1 and j==1: continue
            q=[(us[i],vs[j]),(us[i+1],vs[j]),(us[i+1],vs[j+1]),(us[i],vs[j+1])]; k=len(V); V+=[((u*2-1)*a*sgn,y,z0+v*H) for u,v in q]; F.append((k,k+1,k+2,k+3)); uv+=q
    return mesh(name,V,F,mf,uv,parent=VL)
wall(yc-b,1,'别墅二楼前墙'); wall(yc+b,-1,'别墅二楼后墙')
for sg in(-1,1):
    V=[(sg*a,yc-sg*b,z0),(sg*a,yc+sg*b,z0),(sg*a,yc+sg*b,z1),(sg*a,yc-sg*b,z1)]; mesh('别墅二楼侧墙',V,[(0,1,2,3)],ms,[(0,0),(1,0),(1,1),(0,1)],parent=VL)
paper=mat('白卡纸',(.86,.80,.68),.75,.06,bump=.0015,bs=40,trans=.35); floor=mat('纸地板',(.50,.27,.10),.5,.25,bump=.0008,bs=30); gold=D.materials['金箔纸']; red=mat('红蜡光纸',(.62,.03,.03),.28,.15,bump=.0012,bs=26,coat=.5)
grn=mat('绿蜡光纸',(.05,.33,.22),.35,.15,bump=.001,bs=30,coat=.3); blu=mat('蓝蜡光纸',(.08,.20,.46),.35,.15,bump=.001,bs=30,coat=.3); pink=mat('粉皱纸',(.80,.40,.42),.8,.1,bump=.0018,bs=70,trans=.3)
box('纸屋地板',(-a+.002,yc-b+.002,z0-.004),(a-.002,yc+b-.002,z0),floor,VL); box('纸屋天花',(-a+.002,yc-b+.002,z1-.003),(a-.002,yc+b-.002,z1),paper,VL)
for i in range(1,9): x=-a+i*2*a/9; box('地板缝',(x-.0006,yc-b+.004,z0),(x+.0006,yc+b-.004,z0+.0004),mat('缝',(.16,.08,.03),.8) if i==1 else D.materials['T5_缝'],VL)
def edge(y):
    x0,x1=(U0*2-1)*a,(U1*2-1)*a; zz0,zz1=z0+V0*H,z0+V1*H; w=.0035
    for lo,hi in(((x0-w,y-.002,zz0-w),(x1+w,y+.002,zz0)),((x0-w,y-.002,zz1),(x1+w,y+.002,zz1+w)),((x0-w,y-.002,zz0),(x0,y+.002,zz1)),((x1,y-.002,zz0),(x1+w,y+.002,zz1))): box('窗框纸边',lo,hi,paper,VL)
    return x0,x1,zz0,zz1
for y,dr,fr in((yc-b,-1,103),(yc+b,1,133)):
    x0,x1,zz0,zz1=edge(y); w=(x1-x0)/2
    for sd in(-1,1):
        h=T._empty('窗扇轴',VL,(x0 if sd<0 else x1,y+dr*.003,zz0)); d_=-sd; um=(U0+U1)/2
        us=[U0,um] if sd<0 else [U1,um]
        V=[];F=[];uv=[]; n=6
        for i in range(n+1):
            t=i/n; c=.010*math.sin(t*PI)*dr
            for zz,v in((0,V0),(zz1-zz0,V1)): V.append((d_*w*t,c,zz));
        for i in range(n):
            F.append((2*i,2*i+2,2*i+3,2*i+1)); uv+=[(us[0]+(us[1]-us[0])*i/n,V0),(us[0]+(us[1]-us[0])*(i+1)/n,V0),(us[0]+(us[1]-us[0])*(i+1)/n,V1),(us[0]+(us[1]-us[0])*i/n,V1)]
        mesh('窗扇',V,F,mf,uv,True,h)
        base=math.radians(118 if sd<0 else 126)*dr*(-sd)*1.0
        s20.key(h,'rotation_euler',[(1,base),(fr-14,base),(fr-2,base*1.10),(fr+8,base*.94),(fr+20,base*1.05),(fr+36,base)],2)

def fur(name,lo,hi,m,bev=.002,rot=(0,0,0)): return box(name,(lo[0],lo[1]+yc,lo[2]+z0),(hi[0],hi[1]+yc,hi[2]+z0),m,VL,bev,rot)
fur('纸床',(-.295,-.10,.008),(-.115,.17,.040),red); fur('纸床头',(-.298,.155,0),(-.112,.172,.125),gold); fur('纸褥',(-.29,-.095,.040),(-.12,.155,.056),paper,.006); fur('纸被',(-.297,-.10,.044),(-.110,.075,.066),pink,.008); fur('纸被边',(-.298,.055,.060),(-.109,.085,.069),gold,.003)
for x in(-.25,-.165): fur('纸枕',(x-.033,.098,.055),(x+.033,.146,.078),paper,.010)
fur('纸柜',(.205,-.16,0),(.300,-.03,.205),grn)
for x in(-.128,-.066): fur('纸柜门',(.2025,x-.027,.012),(.2055,x+.029,.195),grn,.001); fur('柜把手',(.199,x+(.020 if x<-.1 else -.022),.095),(.203,x+(.024 if x<-.1 else -.018),.125),gold,.001)
fur('纸沙发座',(.20,.03,.0),(.298,.175,.040),blu,.007); fur('纸沙发背',(.265,.03,.035),(.300,.175,.105),blu,.010)
for y in(.018,.170): fur('沙发扶手',(.20,y,0),(.298,y+.018,.062),blu,.006)
fur('纸茶几面',(.105,.062,.042),(.180,.142,.047),gold,.001)
for x in(.110,.172):
    for y in(.066,.134): fur('茶几腿',(x,y,0),(x+.004,y+.004,.042),red,0)
def lathe(name,prof,m,loc,parent=VL,n=14):
    V=[(r*math.cos(2*PI*j/n),r*math.sin(2*PI*j/n),z) for r,z in prof for j in range(n)]; F=[(i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j) for i in range(len(prof)-1) for j in range(n)]; return mesh(name,V,F,m,smooth=True,parent=parent,loc=loc)
lathe('纸茶壶',[(.0,0),(.009,0),(.013,.006),(.013,.012),(.006,.018),(.002,.020),(.002,.023),(0,.024)],red,(.135,yc+.10,z0+.047))
for q in range(3): lathe('纸茶杯',[(0,0),(.004,0),(.006,.008),(.0055,.008),(.0035,.001),(0,.001)],paper,(.158+.004*q,yc+.080+.018*q,z0+.047))
gl=mat('灯罩纸',(1,.80,.50),.8,.03,trans=.75); lathe('纸吊灯',[(.004,.045),(.030,.030),(.036,.0),(.033,.0),(.027,.028),(.003,.043)],gl,(.0,yc+.02,z1-.085)); tube('吊灯绳',[(0,yc+.02,z1-.045),(0,yc+.02,z1)],.0012,red,VL,6)
for q in range(8): an=q*PI/4; tube('灯穗',[(.034*math.cos(an),yc+.02+.034*math.sin(an),z1-.086),(.034*math.cos(an),yc+.02+.034*math.sin(an),z1-.106)],.0011,gold,VL,5)
bulb=light('纸屋小灯','POINT',(0,yc+.02,z1-.072),.045,(1,.66,.32),.010,parent=VL)
g1=light('纸屋一楼','POINT',(0,.08,.24),.020,(1,.60,.28),.03,parent=VL); g3=light('纸屋三楼','POINT',(0,.08,.98),.012,(1,.60,.28),.03,parent=VL)
gx=[light('窗外日光灯余光','AREA',(-.05,yc+b+.42,z1+.10),.55,(.90,1,.92),.5,to=(0,yc,z0+.15),parent=VL,gl=False),light('窗外日光灯余光','AREA',(a+.45,yc+.05,z1+.12),.30,(.92,1,.92),.45,to=(0,yc,z0+.15),parent=VL,gl=False)]
for o in gx:
    E=o.data.energy; o.data.energy=0; o.data.keyframe_insert('energy',frame=1)
    for f,v in FL: o.data.energy=E*v; o.data.keyframe_insert('energy',frame=12+f)
cal=D.images.get('calendar.jpg'); pm=mat('画',(1,1,1),.6,tex=cal); o=mesh('纸屋挂历',[(-.025,0,0),(.025,0,0),(.025,0,.075),(-.025,0,.075)],[(0,1,2,3)],pm,[(0,0),(1,0),(1,1),(0,1)],parent=VL,loc=(-.19,yc+b-.003,z0+.165))
rug=lathe('纸地毯',[(0,.0008),(.075,.0008),(.078,0)],pink,(.0,yc+.01,z0),n=28); lathe('地毯金边',[(.066,.0012),(.071,.0012)],gold,(.0,yc+.01,z0),n=28)

def hide(cond):
    for o in D.objects:
        if o.type=='MESH' and o.users_collection and o.users_collection[0].name in('店内_纸扎','店内_杂物') and not o.hide_render and cond(o,bb(o)): o.hide_render=True
hide(lambda o,q:o.name.startswith('袋_') and q[0]>.1 and q[3]<.75 and 3.3<q[1] and q[4]<4.35)
hide(lambda o,q:q[0]>.0 and q[3]<.56 and q[1]>3.3 and q[4]<4.2 and q[5]<.56 and o.name.startswith(('盒_joss','盒_shirt')))
hide(lambda o,q:q[0]>.10 and q[3]<.80 and q[1]>.95 and q[4]<2.0 and o.name.startswith(('盒_','袋_','网_散纸','网_价牌')))

for o in D.objects:
    if o.type=='MESH' and o.name.startswith(('网_纸人','袖','手','领')) and bb(o)[1]<6 and o.name not in('手电',): o.hide_render=True
for m in D.materials:
    if m.name.startswith('印刷_carton') and m.node_tree and m.users: scan(m,'crease_nor.jpg',(1,1),.35)
s20.prop('zhizha_figures')
for m in D.materials:
    if m.name.startswith('ZZ_') and m.node_tree:
        for x in m.node_tree.nodes:
            if x.type=='BSDF_PRINCIPLED':
                for kk,v in(('Metallic',.15),('Roughness',.75),('Coat Weight',0),('Specular IOR Level',.2)):
                    for l in list(x.inputs[kk].links): m.node_tree.links.remove(l)
                    x.inputs[kk].default_value=v
FG={3:(.13,4.62,16,1.12),2:(-.17,4.52,30,1.05),1:(-1.52,7.92,86,1.),4:(-1.50,8.42,97,1.)}
for i in range(1,7):
    e=D.objects[f'FIG_{i}']
    if i in FG: x,y,a_,k_=FG[i]; e.location=(x,y,0); e.rotation_euler=(0,0,math.radians(a_)); e.scale=(k_,)*3
    else:
        for o in [e,*e.children_recursive]: o.hide_render=True
for o in D.objects:
    if o.name.startswith('网_纸人') and bb(o)[1]>6.4 and o.type=='MESH':
        for q in [o,*o.children_recursive]: q.hide_render=True
bpy.context.view_layer.update()
hide(lambda o,q:q[3]<.6 and q[0]>-.6 and q[1]>4.0 and q[4]<5.0 and o.name.startswith(('盒_','网_香把','网_价牌','袋_')))

cart=next(o.data for o in D.objects if o.name.startswith('盒_carton_1.006')); cart2=next(o.data for o in D.objects if o.name.startswith('盒_carton_0.008'))
put(cart,None,(.12,3.90,0),(0,0,.06)); put(cart2,None,(.13,3.91,.361),(0,0,-.05)); TOP=.722
BN={k:next(o.data for o in D.objects if o.name.startswith('盒_money_'+k)) for k in 'abc'}
NM={}
for k in 'abc':
    m0=[m for m in BN[k].materials if 'edge' not in m.name][0]; NM[k]=scan(translucent_copy(m0,.12),'crease_nor.jpg',(.55,.26),.55)
band=scan(mat('扎钞纸条',(.66,.60,.48),.85,.12),'crease_nor.jpg',(1,1),.5)
def bundle(k,seed,ns=52):
    """render script"""
    r=random.Random(seed); V=[];F=[];uv=[]; nu,nv=12,4; w,d,H=.165,.078,.046; a0=r.uniform(-.004,.004); top=[]
    for q in range(ns):
        t=q/(ns-1); dx,dy,rz=r.gauss(0,.0011),r.gauss(0,.0008),r.gauss(0,.006); lift=r.uniform(.3,1.) if q>ns-7 else 0; b0=len(V)
        for j in range(nv+1):
            for i in range(nu+1):
                u,v=i/nu,j/nv; x,y=(u-.5)*w,(v-.5)*d; pin=1-math.exp(-((u-.74)/.16)**2)*.16
                z=.0006+t*H*pin+a0*math.sin(u*PI)+lift*(.010*max(0,.35-u)**1.6*4*(.4+v)+.0012*math.sin(u*17+q))
                V.append((x*math.cos(rz)-y*math.sin(rz)+dx,x*math.sin(rz)+y*math.cos(rz)+dy,z))
        for j in range(nv):
            for i in range(nu): c=[(i,j),(i+1,j),(i+1,j+1),(i,j+1)]; F.append(tuple(b0+y*(nu+1)+x for x,y in c)); uv+=[(x/nu,y/nv) for x,y in c]
    n0=len(F); x0,x1=.018,.060; pr=[(-d/2-.0012,-.0004),(d/2+.0012,-.0004),(d/2+.0014,H*.84+.0005),(d*.25,H*.85+.0018),(-d*.25,H*.85+.0016),(-d/2-.0014,H*.84+.0005)]; b0=len(V)
    for y,z in pr+pr[:1]:
        for x in(x0,x1): V.append((x+r.gauss(0,.0004),y,z+a0*.7))
    for i in range(6): F.append((b0+2*i,b0+2*i+1,b0+2*i+3,b0+2*i+2)); uv+=[(0,i/6),(1,i/6),(1,(i+1)/6),(0,(i+1)/6)]
    b1=len(V); X,Y=w/2*.990,d/2*.978
    for z in(.0008,H*.86):
        for x,y in((-X,-Y),(X,-Y),(X,Y),(-X,Y)): V.append((x,y,z+a0*.7))
    for q in((0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)): F.append(tuple(b1+i for i in q)); uv+=[(0,0),(1,0),(1,1),(0,1)]
    m=D.meshes.new('钞捆_'+k); m.from_pydata(V,[],F); m.update(); m.materials.append(NM[k]); m.materials.append(band); m.materials.append(next(q for q in BN[k].materials if 'edge' in q.name)); m.uv_layers.new(name='UVMap').data.foreach_set('uv',np.array(uv,'f').ravel())
    m.polygons.foreach_set('material_index',[0]*n0+[1]*6+[2]*4); m.polygons.foreach_set('use_smooth',[True]*n0+[False]*10); return m
BD={k:[bundle(k,10*i+ord(k)) for i in range(2)] for k in 'abc'}; r=random.Random(4)
for ix in range(4):
    for iy in range(3):
        for t in range((1,3,5)[iy]):
            if r.random()<.9 or t==0: put(BD['abac'[(ix+iy+t)%4]][r.randrange(2)],None,(-.12+.172*ix+r.gauss(0,.006),3.76+.100*iy+r.gauss(0,.005),TOP+.0475*t),(r.gauss(0,.012),r.gauss(0,.012),r.gauss(0,.07)))
for x,y,z,rx,ry,rz,k in((.02,3.742,TOP+.052,.62,.03,.14,'b'),(.205,3.735,TOP+.056,.70,-.04,-.07,'a'),(.36,3.80,TOP+.050,.30,.05,.30,'c')): put(BD[k][1],None,(x,y,z),(rx,ry,rz),1.0,'冥币_主')
scr=scan(mat('纸手机屏',(1,1,1),.42,tex='phone_screen.jpg',coat=.15),'crease_nor.jpg',(.4,.8),.6); wht=scan(mat('白纸盒',(.62,.60,.54),.8,.10),'crease_nor.jpg',(.6,.6),.7); blk=mat('黑卡纸',(.015,.015,.018),.3,.2,coat=.4)
def paper_phone(loc,rot,s=1.):
    e=T._empty('纸手机',None,loc); e.rotation_euler=rot; e.scale=(s,)*3; w,h,t=.082,.172,.012
    box('手机壳',(-w/2,-t/2,0),(w/2,t/2,h),blk,e,.004); mesh('手机屏',[(-w/2+.003,-t/2-.0006,.004),(w/2-.003,-t/2-.0006,.004),(w/2-.003,-t/2-.0006,h-.004),(-w/2+.003,-t/2-.0006,h-.004)],[(0,1,2,3)],scr,[(0,0),(1,0),(1,1),(0,1)],parent=e)
    P=[(0,0,-.002)]+[(.03+.075*math.sin(i/14*4.4)*(.5+.5*i/14),-.03-.06*i/14-.025*math.sin(i*.9),.002-.0) for i in range(1,15)]
    V=[];F=[]
    for i,p in enumerate(P):
        d=Vector(P[min(i+1,14)])-Vector(P[max(i-1,0)]); q=Vector((-d.y,d.x,0)).normalized()*.0035; V+=[Vector(p)+q,Vector(p)-q]
    F=[(2*i,2*i+1,2*i+3,2*i+2) for i in range(14)]; mesh('纸线',V,F,wht,parent=e)
    c=Vector(P[-1]); g=T._empty('充电头',e,c); g.rotation_euler=(0,0,.5); box('充电器',(-.022,-.04,.0),(.022,.004,.040),wht,g,.003)
    for x in(-.010,.010): box('纸插脚',(x-.002,-.060,.014),(x+.002,-.040,.026),gold,g,0)
    return e
PH=paper_phone((.47,3.80,TOP+.0),(0,0,0),1.0); PH.rotation_euler=(-.30,0,.22); PH.location=(.475,3.735,TOP+.012)
for c in PH.children:
    if c.name.startswith(('纸线','充电头')): c.rotation_euler=(.30,0,c.rotation_euler.z)

def banknote(k,cv,tw):
    nu,nv=20,10; V=[];F=[];uv=[]
    for j in range(nv+1):
        for i in range(nu+1): u,v=i/nu,j/nv; V.append(((u-.5)*.165,(v-.5)*.078,cv*math.sin(u*PI*1.6+tw)+.4*cv*math.sin(v*PI+u*3)))
    for j in range(nv):
        for i in range(nu): q=[(i,j),(i+1,j),(i+1,j+1),(i,j+1)]; F.append(tuple(y*(nu+1)+x for x,y in q)); uv+=[(x/nu,y/nv) for x,y in q]
    return mesh('飞起的冥币',V,F,NM[k],uv,True)
CAMPATH=[]
def flutter(st,k,p0,wind,lift,seed,scale=1.,dur=95):
    r=random.Random(seed); o=banknote(k,r.uniform(.008,.02),r.uniform(0,3)); o.scale=(scale,)*3; w1,w2,w3=r.uniform(.12,.2),r.uniform(.1,.17),r.uniform(.05,.09); ph=r.uniform(0,6); p0=Vector(p0); rz=r.uniform(-.3,.3)
    for f in [1]+list(range(st-1,min(N,st+dur)+1,3)):
        t=max(0,f-st)/30; e=1-math.exp(-2.2*t); side=.09*e*math.sin(w3*30*t+ph)
        z=p0.z+lift*(1-math.exp(-3*t))-.36*max(0,t-.35)+.03*e*math.sin(w1*30*t)
        o.location=(p0.x+wind[0]*e+side,p0.y+wind[1]*e+.06*e*math.cos(w3*30*t+ph),max(.012,z)); k_=e*(1 if z>.03 else .1)
        o.rotation_euler=(.9*k_*math.sin(w1*30*t+ph)+.5*k_,1.1*k_*math.sin(w2*30*t),rz+1.2*e*math.sin(w3*20*t+ph)); o.keyframe_insert('location',frame=f); o.keyframe_insert('rotation_euler',frame=f)
    return o
for i,(st,k,p,wd,lf) in enumerate(((162,'b',(.02,3.98,TOP+.235),(-.12,.75,),.26),(170,'a',(.24,4.0,TOP+.235),(.10,1.0),.36),(178,'c',(.16,3.86,TOP+.125),(.16,1.25),.42),(184,'b',(.36,3.98,TOP+.235),(-.05,1.1),.30),(190,'a',(-.04,3.88,TOP+.125),(-.25,.9),.33),(197,'c',(.33,3.90,TOP+.125),(.22,1.5),.45),(203,'a',(.12,4.02,TOP+.24),(.05,1.6),.36))): flutter(st,k,p,wd,lf,40+i)
for i in range(3): flutter(202+5*i,'abc'[i%3],(R.uniform(.5,1.1),5.0+.33*i,.02),(R.uniform(-.2,.2),.6),R.uniform(.12,.2),80+i,.9,38)

st_=D.objects['STOOL_COAT']; st_.location=(.48,1.42,0); st_.rotation_euler=(0,0,1.9)

k=D.objects['蓝布'].data.shape_keys; k.eval_time=0; k.keyframe_insert('eval_time',frame=PULL); k.eval_time=k.key_blocks[-1].frame; k.keyframe_insert('eval_time',frame=PULL+75)
scan(D.materials['旧蓝布'],'linen_nor.jpg',(2.6,2.6),1.1,'linen_grey.jpg',.75)
def dust(f0,n=110,peak=3.6):
    rt=D.objects['寿板_根']; me=D.meshes.new('灰雾'); x0,x1,y0,y1,za,zb=-1.05,.95,-2.25,1.15,.02,1.75
    V=[(x,y,z) for z in(za,zb) for y in(y0,y1) for x in(x0,x1)]; me.from_pydata(V,[],[(0,2,3,1),(4,5,7,6),(0,1,5,4),(2,6,7,3),(0,4,6,2),(1,3,7,5)])
    o=D.objects.new('灰雾',me); C0.objects.link(o); o.parent=rt; m=D.materials.new('灰雾'); m.use_nodes=True; t=m.node_tree; t.nodes.clear(); A=t.nodes.new; L=t.links.new
    g=A('ShaderNodeTexCoord'); mp=A('ShaderNodeMapping'); L(g.outputs['Object'],mp.inputs[0]); ns=A('ShaderNodeTexNoise'); ns.noise_dimensions='4D'
    for a_,v in(('Scale',2.6),('Detail',5),('Roughness',.62),('Distortion',.7)): ns.inputs[a_].default_value=v
    L(mp.outputs[0],ns.inputs['Vector']); rp=A('ShaderNodeValToRGB'); rp.color_ramp.elements[0].position=.44; rp.color_ramp.elements[1].position=.72; L(ns.outputs[0],rp.inputs[0])
    ds=A('ShaderNodeVectorMath'); ds.operation='SUBTRACT'; ds.inputs[1].default_value=(-.05,-.45,.85); L(g.outputs['Object'],ds.inputs[0]); dv=A('ShaderNodeVectorMath'); dv.operation='DIVIDE'; dv.inputs[1].default_value=(1.,1.6,.85); L(ds.outputs[0],dv.inputs[0]); le=A('ShaderNodeVectorMath'); le.operation='LENGTH'; L(dv.outputs[0],le.inputs[0])
    fo=A('ShaderNodeMapRange'); fo.inputs[1].default_value=1.; fo.inputs[2].default_value=.25; L(le.outputs['Value'],fo.inputs[0]); a1=A('ShaderNodeMath'); a1.operation='MULTIPLY'; L(rp.outputs[0],a1.inputs[0]); L(fo.outputs[0],a1.inputs[1]); kk=A('ShaderNodeValue'); b1=A('ShaderNodeMath'); b1.operation='MULTIPLY'; L(a1.outputs[0],b1.inputs[0]); L(kk.outputs[0],b1.inputs[1])
    vs=A('ShaderNodeVolumeScatter'); vs.inputs['Color'].default_value=(.95,.92,.88,1); vs.inputs['Anisotropy'].default_value=.35; L(b1.outputs[0],vs.inputs['Density']); ou=A('ShaderNodeOutputMaterial'); L(vs.outputs[0],ou.inputs['Volume']); me.materials.append(m)
    for f,v in((0,0),(6,.35),(22,1.),(44,.42),(66,.10),(n,.03)): kk.outputs[0].default_value=v*peak; kk.outputs[0].keyframe_insert('default_value',frame=f0+f)
    for f,w,z in((0,0,0),(24,.35,-.10),(n,1.3,.12)): ns.inputs['W'].default_value=w; ns.inputs['W'].keyframe_insert('default_value',frame=f0+f); mp.inputs['Location'].default_value=(0,0,z); mp.inputs['Location'].keyframe_insert('default_value',frame=f0+f)
    rg=np.random.default_rng(7); K=3200; P=np.stack([rg.uniform(-.6,.6,K),rg.uniform(-1.5,.9,K),rg.uniform(.35,1.05,K)],1); sz=rg.lognormal(math.log(.0010),.4,K); T4=np.array([(1,1,1),(1,-1,-1),(-1,1,-1),(-1,-1,1)])/1.7
    up=P+np.stack([rg.normal(0,.32,K),rg.normal(-.22,.32,K),rg.uniform(.05,.8,K)],1); dn=up+np.stack([rg.normal(.05,.15,K),rg.normal(0,.14,K),-rg.uniform(.1,.6,K)],1); dn[:,2]=np.maximum(dn[:,2],0); q=lambda c:(c[:,None]+T4[None]*sz[:,None,None]).reshape(-1,3); F=[(4*i+a,4*i+b,4*i+d) for i in range(K) for a,b,d in((0,1,2),(0,3,1),(0,2,3),(1,3,2))]
    e=mesh('灰粒',q(P),F,mat('灰粒',(.70,.66,.58),.9,0),parent=rt); e.shape_key_add(name='静')
    for nm,c in(('扬',up),('落',dn)): e.shape_key_add(name=nm).data.foreach_set('co',q(c).astype('f').ravel())
    sk=e.data.shape_keys; sk.use_relative=False; fr=[b.frame for b in sk.key_blocks]
    for f,v in((0,fr[0]),(28,fr[1]),(n,fr[2])): sk.eval_time=v; sk.keyframe_insert('eval_time',frame=f0+f)
    for x in(o,e):
        for f,h in((1,True),(f0-1,True),(f0,False)): x.hide_render=h; x.keyframe_insert('hide_render',frame=f)
dust(PULL+3)
rg=np.random.default_rng(12); K_=1500; P=np.stack([rg.uniform(-.9,1.2,K_),rg.uniform(6.75,8.3,K_),rg.uniform(.45,1.75,K_)],1); sz=rg.lognormal(math.log(.00055),.35,K_); T4=np.array([(1,1,1),(1,-1,-1),(-1,1,-1),(-1,-1,1)])/1.7
mo=mesh('浮尘',(P[:,None]+T4[None]*sz[:,None,None]).reshape(-1,3),[(4*i+a,4*i+b,4*i+d) for i in range(K_) for a,b,d in((0,1,2),(0,3,1),(0,2,3),(1,3,2))],mat('浮尘',(.95,.90,.80),.8,0,emit=.25))
s20.key(mo,'location',[(1,(0,0,.03)),(244,(0,0,0)),(262,(.004,-.003,-.006)),(275,(-.05,-.10,.03)),(330,(-.12,-.22,.10)),(360,(-.13,-.24,.09))])

cam=s20.camera('CAM',50,4.);
def V_(x,y,z): return vw(x,y,z)
K=[(1,(1.02,.72,.99),(.47,1.40,.60),50),
   (22,(.92,.73,.98),(.45,1.40,.61),50),
   (44,(.72,.73,.98),(.38,1.42,.64),50),
   (62,(.42,.70,1.00),(.06,1.36,.86),50),
   (82,(.04,.68,1.01),V_(.06,-.12,.62),48),
   (100,(-.30,.87,.985),V_(-.01,.05,.605),42),
   (115,V_(0,-.13,.612),V_(-.06,.40,.575),32,.26),
   (127,V_(-.004,-.01,.610),V_(-.13,.42,.565),30,.24),
   (139,V_(.010,.13,.606),V_(.08,.80,.57),32,.30),
   (151,V_(.004,.268,.606),V_(.42,1.15,.50),36,.62),
   (163,(-.20,1.90,.99),(.04,3.0,.82),42,1.0),
   (175,(.12,2.62,1.00),(.09,3.74,.82),50),
   (187,(.13,3.33,.99),(.07,3.745,.785),62),
   (205,(.36,3.37,.99),(.35,3.745,.795),62),
   (217,(.60,3.95,1.03),(.22,5.20,.90),46),
   (231,(.68,5.45,1.10),(.24,7.65,.92),40),
   (244,(.54,6.35,1.02),(.24,7.75,.93),40),
   (262,(.49,6.42,1.00),(.24,7.75,.93),40),
   (277,(.28,6.54,.86),(.23,7.92,.88),38),
   (305,(-.15,6.84,.70),(.23,7.92,.82),42),
   (335,(-.17,7.08,.68),(.15,7.92,.78),45),
   (360,(-.01,7.27,.72),(.17,7.91,.80),45)]
s20.fly(cam,K,N,shake=.0025,rot=.06,seed=2005,roll=[(f_,[v_]) for f_,v_ in((1,0),(115,0),(163,2),(187,0),(217,1),(244,0),(262,0),(305,-2),(360,-1))])

for nme in('外景_楼','外景_面包店','外景_鱼档','外景_街上物件','灯_面包店','灯_鱼档','灯_远处'):
    if nme in D.collections: D.collections[nme].hide_render=True
S.cycles.volume_max_steps=96; S.cycles.volume_bounces=0
look.wear(.4,only=[m.name for m in D.materials if m.name.startswith('T5_') and not m.name.startswith(('T5_绒','T5_浮','T5_灰'))])
look.haze(.012,box=((-1.87,.27,.01),(1.87,11.5,2.9)))
S.frame_set(1); look.camera(cam,focus=None,depth=.20,frames=(1,N))
S.frame_set(1)
T.finish(cam)
