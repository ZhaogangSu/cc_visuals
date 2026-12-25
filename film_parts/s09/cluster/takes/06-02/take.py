"""render script"""
import bpy,sys,os,math,random
import numpy as np
HERE=os.path.dirname(os.path.abspath(__file__)); CL=os.path.abspath(os.path.join(HERE,'..','..')); sys.path.insert(0,os.path.join(CL,'lib')); sys.path.insert(0,HERE)
sys.dont_write_bytecode=True
import s09_kit as K, text3d as T
import pile
from mathutils import Vector,Quaternion,Euler,Matrix,noise
D=bpy.data; N=870; S=K.scene(N,exposure=.35); P=K.P; HE_F=675

OFF=540; root=D.objects['HEARSE_ROOT']
def shift(o,d):
    for fc in K.fcurves(o):
        for k in fc.keyframe_points: k.co.x-=d; k.handle_left.x-=d; k.handle_right.x-=d
for o in D.objects:
    if o.name=='HEARSE_ROOT' or (o.type=='EMPTY' and o.name[:2] in('前车','后车') and o.animation_data): shift(o,OFF)
CARY=lambda f: 92.12-.677333*(f+OFF)
r=random.Random(5); LANES=(2.5,9.3,5.8)
for i in range(16):
    o=D.objects.get(f'对向{i}')
    if not o: continue
    x=LANES[i%3]; meet=20+i*58+r.uniform(-14,14); v=.70+r.uniform(-.05,.08); o.animation_data_clear()
    for f in(0,N+1): o.location=(x,CARY(meet)+v*(f-meet),0); o.keyframe_insert('location',frame=f)
    for fc in K.fcurves(o):
        for k in fc.keyframe_points: k.interpolation='LINEAR'
    on=1+max(0,int((-1080-CARY(meet))/v+meet));
    for q in [o,*o.children_recursive]:
        if on>1: q.hide_render=True; q.keyframe_insert('hide_render',frame=1)
        q.hide_render=False; q.keyframe_insert('hide_render',frame=on)
for o in D.objects:
    if o.name.startswith('桥灯_') and o.type=='LIGHT' and o.location.y>-150: o.hide_render=True
    if o.name.startswith('塔投光') and o.location.y>0: o.hide_render=True

car=K.lincoln(parent=root,snow=False,drops=False); body=D.objects['LINCOLN_BODY']

sn=D.objects['SNOW']; sn.animation_data_clear(); tiles=[o for o in D.collections['雪'].objects if o.parent==sn]
for o in tiles:
    x,y,z=o.location
    if not(-30<x<34 and -90<y<70): o.hide_render=True; o.hide_viewport=True
for f in range(0,N+2):
    for d in(-.45,.45):
        g=f+d; k0=f; Y=CARY(f); base=(8*math.floor(.25*k0/8),8*math.floor((-Y+.05*k0)/8),8*math.floor(-.0367*k0/8))
        sn.location=(.25*g-base[0]-8,.05*g-base[1],-.0367*g-base[2]); sn.keyframe_insert('location',frame=g)
for fc in K.fcurves(sn):
    for k in fc.keyframe_points: k.interpolation='LINEAR'
m=D.materials['雪花']; nt=m.node_tree; nn=nt.nodes; out=[n for n in nn if n.type=='OUTPUT_MATERIAL'][0]; src=out.inputs[0].links[0].from_socket
tc=nn.new('ShaderNodeTexCoord'); tc.object=car; sx=nn.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Object'],sx.inputs[0])
def cmp(sock,lo,hi):
    a=nn.new('ShaderNodeMath'); a.operation='COMPARE'; a.inputs[1].default_value=(lo+hi)/2; a.inputs[2].default_value=(hi-lo)/2; nt.links.new(sock,a.inputs[0]); return a.outputs[0]
def mul(a,b):
    q=nn.new('ShaderNodeMath'); q.operation='MULTIPLY'; nt.links.new(a,q.inputs[0]); nt.links.new(b,q.inputs[1]); return q.outputs[0]
ins=mul(mul(cmp(sx.outputs[0],-.97,.97),cmp(sx.outputs[1],-1.15,1.75)),cmp(sx.outputs[2],0,1.49))
mx=nn.new('ShaderNodeMixShader'); tr=nn.new('ShaderNodeBsdfTransparent'); nt.links.new(ins,mx.inputs[0]); nt.links.new(src,mx.inputs[1]); nt.links.new(tr.outputs[0],mx.inputs[2]); nt.links.new(mx.outputs[0],out.inputs[0])

nz=lambda f,s,k: noise.noise(Vector((f*s,k*7.7,3.1)))
def ease(u): u=max(0,min(1,u)); return u*u*(3-2*u)
calm=lambda f: 1-.94*ease((f-HE_F-2)/42)
SNAP=360
carcalm=lambda f: 1-.85*ease((f-655)/19)
CARH=[]
for f in range(0,N+2):
    u=f%45; c=carcalm(f)
    car[P['heave']]=float(c*(.013*math.exp(-u/7)*math.sin(u*.75))+.003*c*nz(f,.03,1)); car[P['pitch']]=float(c*(.28*math.exp(-u/8)*math.cos(u*.7)+.12*nz(f,.025,2)))
    car[P['roll']]=float(.32*c*nz(f,.02,3)); w=f%54; car[P['wiper']]=float(.5-.5*math.cos(2*math.pi*w/40)) if w<40 else 0.0
    car[P['travel']]=float(.677333*f)
    CARH.append((car[P['heave']],car[P['pitch']],car[P['roll']]))
    for k in('heave','pitch','roll','wiper','travel'): car.keyframe_insert('["%s"]'%P[k],frame=f)
def lin(o):
    for fc in K.fcurves(o):
        for k in fc.keyframe_points: k.interpolation='CONSTANT' if fc.data_path=='hide_render' else 'LINEAR'

def tremor(f): return (.55+.6*max(0,nz(f,.021,31)+.35))*(math.sin(f*1.17+1.6*nz(f,.13,32))+.55*math.sin(f*1.83+2*nz(f,.11,33))+.9*nz(f,.62,34))
def steer(f): return calm(f)*(1.05*tremor(f)+5.2*nz(f,.045,5)+2.6*nz(f,.12,6))+1.0*nz(f,.012,7)
st=D.objects['STEERING']; q0=st.rotation_euler.to_quaternion(); st.rotation_mode='QUATERNION'; p0=st.location.copy()
for f in range(0,N+2):
    st.rotation_quaternion=q0@Quaternion((0,0,1),math.radians(steer(f))); st.keyframe_insert('rotation_quaternion',frame=f)
    st.location=p0+Vector((.0005*tremor(f+91),0,.0007*tremor(f+37)))*calm(f); st.keyframe_insert('location',frame=f)
ball=D.objects['INT_BODY_BASEBALL']
def pend(o,per,kick,damp,extra,z=.5,base=Euler()):
    ax=ay=vx=vy=0.0; w2=(2*math.pi/per)**2; b=base.to_quaternion(); o.rotation_mode='QUATERNION'
    for f in range(0,N+2):
        for s in range(4):
            k=kick*max(.12,calm(f)) if f%45<2 else 0
            vx+=(-w2*ax-damp*vx+k*(1 if (f//45)%2 else -.7)+extra*calm(f)*tremor(f+11))/4; vy+=(-w2*ay-damp*vy+k*.8+extra*.6*calm(f)*tremor(f+53))/4; ax+=vx/4; ay+=vy/4
        o.rotation_quaternion=Euler((ay,ax,z*nz(f,.02,9))).to_quaternion()@b; o.keyframe_insert('rotation_quaternion',frame=f)

import s09_pendulum as PD
K.hide('INT_BODY_BASEBALL','REARVIEW_MIRROR','INT_BODY_MIRROR_STEM'); K.prop('baseball',body,PD.MOUNT)
for n_ in('INT_BODY_BASEBALL','REARVIEW_MIRROR','INT_BODY_MIRROR_STEM'):
    if D.objects.get(n_): D.objects[n_].hide_viewport=D.objects[n_].hide_render=True
_kick={45*b-1:(.105*(1 if b%2 else -.75),.075) for b in range(1,20) if 45*b<675}; _kick[0]=(.10,.05)
_A,_=PD.swing([(.10*nz(f,.05,71)*calm(f),.12*nz(f,.04,72)*calm(f)) for f in range(1,N+2)],damping=lambda i:.9 if i<672 else 2.6,kick=_kick)
PD.bake(D.objects['S09_baseball_PIVOT'],_A); PD.bake_spin(D.objects['S09_baseball_SPIN'],N)

def img(n):
    i=D.images.get(n) or D.images.load(os.path.join(HERE,'tex',n)); return i
def mat(name,col=(.8,.78,.72),rough=.62,tex=None,sheen=0,coat=0,metal=0,trans=0):
    m=D.materials.new('P62_'+name); m.use_nodes=True; nt=m.node_tree; b=nt.nodes['Principled BSDF']; I=b.inputs
    I['Base Color'].default_value=(*col,1); I['Roughness'].default_value=rough; I['Metallic'].default_value=metal; I['Sheen Weight'].default_value=sheen; I['Coat Weight'].default_value=coat; I['Transmission Weight'].default_value=trans
    if tex:
        t=nt.nodes.new('ShaderNodeTexImage'); t.image=img(tex); t.interpolation='Cubic'; t.extension='EXTEND'; nt.links.new(t.outputs[0],I['Base Color'])
        h=nt.nodes.new('ShaderNodeTexImage'); h.image=img(tex.replace('.png','_h.png')); h.image.colorspace_settings.name='Non-Color'; h.extension='EXTEND'; bp=nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=.8; bp.inputs['Distance'].default_value=.0006; nt.links.new(h.outputs[0],bp.inputs['Height']); nt.links.new(bp.outputs[0],I['Normal'])
        if tex=='kraft.png':
            c=nt.nodes.new('ShaderNodeTexCoord'); mp=nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(1/.27,1/.189,1); nt.links.new(c.outputs['Object'],mp.inputs[0]); t.extension=h.extension='MIRROR'
            for q in(t,h): nt.links.new(mp.outputs[0],q.inputs[0])
    return m
PLAIN=mat('纸背',(.70,.67,.60)); SATIN=mat('牛皮纸',rough=.78,tex='kraft.png'); LIN=mat('文件夹里子',(.40,.27,.15),.8); ELA=mat('松紧带',(.86,.84,.80),.5,sheen=.4); RIB=mat('缎带',(.50,.33,.21),.36,sheen=.7); STEEL=mat('钢',(.62,.62,.64),.22,metal=1); ALM=mat('喜糖',(.80,.74,.70),.35,coat=.3); ORG=mat('纱袋',(.85,.80,.74),.45,sheen=.8)
nt=ORG.node_tree; o_=nt.nodes['Material Output']; b_=nt.nodes['Principled BSDF']; mx=nt.nodes.new('ShaderNodeMixShader'); mx.inputs[0].default_value=.42; tr=nt.nodes.new('ShaderNodeBsdfTransparent'); nt.links.new(tr.outputs[0],mx.inputs[1]); nt.links.new(b_.outputs[0],mx.inputs[2]); nt.links.new(mx.outputs[0],o_.inputs[0])
def mesh(name,V,F,mats,uv=None,mi=None,parent=None,smooth=True):
    me=D.meshes.new(name); me.from_pydata(V,[],F); [me.materials.append(m) for m in mats]
    if uv:
        L=me.uv_layers.new()
        for p in me.polygons:
            for li,vi in zip(p.loop_indices,p.vertices): L.data[li].uv=uv[vi]
    for p in me.polygons:
        p.use_smooth=smooth
        if mi: p.material_index=mi[p.index]
    o=D.objects.new(name,me); S.collection.objects.link(o); o.parent=parent; return o
def paper(name,w,h,m,seed=0,curl=.004,t=.00022,back=PLAIN,parent=None,n=14,folds=()):
    """render script"""
    r=random.Random(seed); c1,c2,c3=[r.uniform(.3,1)*curl for _ in range(3)]; V=[];uv=[];F=[];mi=[]
    def z(u,v): return c1*max(0,u+v-1.35)**2*5+c2*max(0,(1-u)+v-1.45)**2*6+c3*.35*(2*u-1)**2+sum(k*max(0,(u if ax=='u' else v)-q)*(w if ax=='u' else h) for ax,q,k in folds)
    z0=min(z(i/n,j/n) for i in range(n+1) for j in range(n+1))
    for s in(1,0):
        for j in range(n+1):
            for i in range(n+1): u,v=i/n,j/n; V.append(((u-.5)*w,(v-.5)*h,z(u,v)-z0+(t if s else 0))); uv.append((u,v))
    N1=(n+1)**2; I=lambda i,j,s:(0 if s else N1)+j*(n+1)+i
    for j in range(n):
        for i in range(n): F.append((I(i,j,1),I(i+1,j,1),I(i+1,j+1,1),I(i,j+1,1))); mi.append(0); F.append((I(i,j,0),I(i,j+1,0),I(i+1,j+1,0),I(i+1,j,0))); mi.append(1)
    for i in range(n):
        for a,b in(((i,0),(i+1,0)),((i+1,n),(i,n)),((n,i),(n,i+1)),((0,i+1),(0,i))): F.append((I(*a,0),I(*b,0),I(*b,1),I(*a,1))); mi.append(1)
    return mesh(name,V,F,[m,back],uv,mi,parent)
def empty(n,p=body): o=D.objects.new(n,None); S.collection.objects.link(o); o.parent=p; o.rotation_mode='QUATERNION'; return o
def seen(o,a,b=None):
    for q in [o,*o.children_recursive]:
        if a>1: q.hide_render=True; q.keyframe_insert('hide_render',frame=0); q.hide_render=False; q.keyframe_insert('hide_render',frame=a)
        if b: q.hide_render=True; q.keyframe_insert('hide_render',frame=b)
        lin(q)

bpy.context.view_layer.update(); _dg=bpy.context.evaluated_depsgraph_get(); _e=D.objects['INT_BODY_DASH'].evaluated_get(_dg); _m=body.matrix_world.inverted()@_e.matrix_world
from mathutils.bvhtree import BVHTree
DASH=BVHTree.FromPolygons([_m@v.co for v in _e.data.vertices],[p.vertices[:] for p in _e.data.polygons])
def dash(x,y):
    h=DASH.ray_cast(Vector((x,y,1.3)),Vector((0,0,-1))); return h[0].z if h[0] and h[0].z>.95 else -9

SC=.787; PF='S09_folder_'; K.prop('folder'); FOLD_ALL=list(D.collections['S09_folder'].all_objects); USED=set()
def bake(o,s,M=None):
    """render script"""
    if o.data.shape_keys: k=np.empty(len(o.data.vertices)*3); o.data.shape_keys.key_blocks[0].data.foreach_get('co',k); o.shape_key_clear()
    else: k=np.empty(len(o.data.vertices)*3); o.data.vertices.foreach_get('co',k)
    k=k.reshape(-1,3)*s
    if M is not None: M=np.array(M); k=k@M[:3,:3].T+M[:3,3]*s
    return k
def put(o,k): o.data.vertices.foreach_set('co',k.ravel()); o.data.update(); USED.add(o)
PRIS={o.name:o for o in FOLD_ALL if o.type=='MESH'}; SPARE={}
def P62(src,name,s=SC,parent=None):
    o=PRIS[PF+src]
    if src in SPARE: o=D.objects.new(name,SPARE[src].copy()); S.collection.objects.link(o)
    elif 'REPLY' in src: SPARE[src]=o.data.copy()
    k=bake(o,s); k[:,2]-=k[:,2].min(); put(o,k); o.parent=parent; o.matrix_parent_inverse=Matrix(); o.matrix_basis=Matrix(); o.name=name; return o
def shrink(e,s=SC):
    USED.add(e)
    for c in e.children:
        c.location*=s; c.matrix_parent_inverse.translation*=s
        if c.type=='MESH': put(c,bake(c,s))
        shrink(c,s)
K.hide('INT_BODY_PAPERS'); D.objects['FLIP_PHONE'].location.x+=.105; D.objects['FLIP_PHONE'].location.y-=.01
W,H=.330*SC,.250*SC; FY=-.848; BUMPS=[45*i for i in range(1,15)]
def fx(f): return -.150-.003*sum(ease((f-b)/6) for b in BUMPS)-.012*ease((f-SNAP)/8)
def hop(f,h=.007,n=8):
    u=f%45; b=f-u
    if b<45 or u>n+4: return 0
    k=(h if b!=180 else h*.35) if b<=630 else .0006
    return 4*k*(u/n)*(1-u/n) if u<=n else k*.6*((u-n)/4)*(1-(u-n)/4)
PHI0=-math.degrees(D.objects[PF+'LID'].rotation_euler.y)
def phi(f):
    a=PHI0+.16*sum(ease((f-b)/5) for b in BUMPS if b<SNAP)
    if f>SNAP: v=f-SNAP; a+=1.25*(1-math.exp(-v/3)*math.cos(v*.9))
    return a+(35*hop(f) if f<=SNAP else 45*hop(f))
FQ=lambda f: Euler((0,0,math.pi+math.radians(2.5)+.012*nz(f,.004,20))).to_quaternion()
def FM(f): return Matrix.Translation((fx(f),FY,1.0375+hop(f)))@FQ(f).to_matrix().to_4x4()
def LM(f): return Matrix.Translation((-.165*SC,0,LIDZ))@Matrix.Rotation(-math.radians(phi(f)),4,'Y')
fold=D.objects[PF+'FOLDER']; lid=D.objects[PF+'LID']; o=D.objects[PF+'RIBBON_SATIN']; o.parent=None
LIDZ=lid.location.z*SC; shrink(fold); fold.parent=body; fold.name='婚礼文件夹'; lid.name='文件夹盖'
for a,b in(('COVER','文件夹面'),('BASE','文件夹底'),('SPINE','文件夹脊'),('ELASTIC','松紧带_绷着'),('STICKY_0','便签')): D.objects[PF+a].name=b
o=D.objects['便签']; o.matrix_parent_inverse=Matrix(); o.location=(.284*SC,.052*SC,.0085); o.rotation_euler=(0,.035,.10)
for i,(src,x,y,a) in enumerate((('REPLY_10',.055,-.070,.16),('REPLY_11',-.045,-.071,-.12),('REPLY_08',.098,.030,-.35),('REPLY_13',-.075,-.080,.07))):
    o=P62(src,f'探出{i}',parent=fold); o.location=(x,y,.0195+.0004*i); o.rotation_euler=(0,-.012,a)
band=D.objects['松紧带_绷着']; D.objects[PF+'ELASTIC_FRAY'].parent=band
for o in(fold,lid,band): o.rotation_mode='QUATERNION'
band2=P62('ELASTIC_SNAPPED','松紧带_断了',parent=body); band2.rotation_mode='QUATERNION'
seen(band,1,SNAP+1); seen(band2,SNAP+1)
a0=Vector((fx(SNAP)-.06,-.80,1.085)); a1=Vector((-.690,-.735,max(dash(-.690+x*.05,-.735+y*.04) for x in(-1,0,1) for y in(-1,0,1))+.0006))
for k in range(0,20):
    u=min(1,k/11); z=.055*4*u*(1-u) if k<=11 else .012*4*((k-11)/8)*(1-(k-11)/8); band2.location=a0.lerp(a1,u)+Vector((0,.02*math.sin(math.pi*u),z)); band2.rotation_quaternion=Euler((2.6*(1-u)**1.2,5*(1-u),3*(1-u)+.4)).to_quaternion(); band2.keyframe_insert('location',frame=SNAP+1+k); band2.keyframe_insert('rotation_quaternion',frame=SNAP+1+k)
lin(band2)
for f in range(0,N+2):
    m=FM(f); fold.location=m.translation; fold.rotation_quaternion=m.to_quaternion(); m=LM(f); lid.location=m.translation; lid.rotation_quaternion=m.to_quaternion()
    for o in(fold,lid): o.keyframe_insert('location',frame=f); o.keyframe_insert('rotation_quaternion',frame=f)
lin(fold); lin(lid)
for f in range(0,SNAP+1):
    band.scale=(1,1+.006*math.exp(-(f%45)/5)*math.sin((f%45)*2.1),1.03+.018*(phi(f)-PHI0)+3.5*hop(f)); band.keyframe_insert('scale',frame=f)
lin(band)
def solid(f):
    ff=f-f%45+44 if f<SNAP else max(f,SNAP+20); m=FM(ff); m.translation.z=1.0375; q=m.to_quaternion(); B=[]
    B.append(pile.Box(m@Vector((-.003,0,.0105)),q,(W/2+.004,H/2+.001,.0105))); M=m@LM(SNAP+30 if f>=SNAP else 1); B.append(pile.Box(M@Vector((W/2,0,.003)),M.to_quaternion(),(W/2,H/2,.0072))); B.append(pile.Box((-.68,-.875,1.066),Quaternion((1,0,0,0)),(.030,.027,.031))); return B

IT=[]; OB={}
def item(id,o,land,h,at,q,slide=.012,gone=None,n=120,src=None):
    d=dict(id=id,land=land,h=h,at=at,q=q,slide=slide,n=n,src=src)
    if gone: d['gone']=gone
    IT.append(d); OB[id]=o
FL=pile.flat
q_pl=lambda w,h:(w/2,h/2,.0014)
clip=empty('夹着的两张名片')
e=D.objects[PF+'CLIPPED_CARDS']; BB={}
for a,b in(('CARD_BAND','名片_乐队'),('CARD_QUARTET','名片_四重奏'),('PAPERCLIP','回形针')):
    o=D.objects[PF+a]; M=o.matrix_parent_inverse@o.matrix_basis; k=bake(o,.90,M); BB[b]=(k.min(0),k.max(0)); put(o,k); o.parent=clip; o.matrix_parent_inverse=Matrix(); o.matrix_basis=Matrix(); o.name=b

sx=BB['名片_四重奏'][1][0]-.019-BB['名片_乐队'][0][0]; D.objects['名片_乐队'].data.transform(Matrix.Translation((sx,.006,-.0009)))
D.objects['回形针'].data.transform(Matrix.Translation((BB['名片_四重奏'][1][0]-.0065-(BB['回形针'][0][0]+BB['回形针'][1][0])/2,.002,-.0003)))
k0=min(v.co.z for o in clip.children for v in o.data.vertices)
xy=np.array([v.co[:2] for o in clip.children for v in o.data.vertices]); cc=(xy.min(0)+xy.max(0))/2
for o in clip.children: o.data.transform(Matrix.Translation((-cc[0],-cc[1],-k0)))
CH=(xy.max(0)-xy.min(0))/2
item('clip',clip,-9,(CH[0],CH[1],.0022),(-.145,-.7165),FL(4),.013,n=60)
item('m1',P62('REPLY_09','散卡1'),-11,q_pl(.100,.070),(-.262,-.708),FL(9),.010)
item('m2',P62('REPLY_12','散卡2'),-10,q_pl(.100,.070),(-.040,-.706),FL(-8),.008)
item('invA',P62('INVITE_A','请柬A'),-8,q_pl(.100,.140),(-.485,-.845),FL(9),.006)
item('rs0',P62('REPLY_00','回执0'),-7,q_pl(.100,.070),(-.375,-.765),FL(-12),.016,gone=226)
item('rs1',P62('REPLY_01','回执1'),-6,q_pl(.100,.070),(-.395,-.840),FL(16),.015,gone=316)
item('quote',P62('QUOTE','报价单'),SNAP+17,q_pl(.170,.220),(-.462,-.826),FL(-6),.005,src='lid')
item('chart',P62('CHART','座位表'),SNAP+12,q_pl(.220,.170),(-.515,-.872),FL(13),.006,src='in')
item('invB',P62('INVITE_B','请柬B'),SNAP+29,q_pl(.100,.140),(-.600,-.825),FL(-14),.006,src='in')
item('rs2',P62('REPLY_02','回执2'),SNAP+38,q_pl(.100,.070),(-.535,-.765),FL(10),.015,src='in')
item('rs3',P62('REPLY_03','回执3'),462,q_pl(.100,.070),(-.400,-.752),FL(-18),.014,src='in')
MF=(748,778); menu_=D.objects[PF+'MENU']; put(menu_,bake(menu_,1)); ex=[c for c in menu_.children if c.type=='MESH']
for c in ex: M=c.matrix_parent_inverse@c.matrix_basis; put(c,bake(c,1,M)); c.parent=None; c.matrix_basis=Matrix()
menu_.parent=None; menu_.matrix_parent_inverse=Matrix(); menu_.matrix_basis=Matrix()
with bpy.context.temp_override(active_object=menu_,object=menu_,selected_objects=[menu_,*ex],selected_editable_objects=[menu_,*ex]): bpy.ops.object.join()
FOLD_ALL=[o for o in D.objects if o.name.startswith(PF)]
menu_=P62('MENU','菜单'); item('menu',menu_,MF[1],q_pl(.080,.160),(-.437,-.830),FL(-3),0,src='in',n=25)
FALL=[('f0',SNAP+5,-.36),('f1',SNAP+15,-.47),('f2',SNAP+25,-.31),('f3',407,-.42),('f4',414,-.52),('f5',453,-.38)]
IT.sort(key=lambda d:d['land']); REST=pile.simulate(IT,BUMPS,solid)

def key(o,f,c,q,last=[None]):
    q=q.copy(); l=o.get('_q')
    if l is not None and Quaternion(l).dot(q)<0: q.negate()
    o['_q']=tuple(q); o.location=c; o.rotation_quaternion=q; o.keyframe_insert('location',frame=f); o.keyframe_insert('rotation_quaternion',frame=f)
def inside(f,k=0):
    m=FM(f)@Matrix.Translation((.022,-.004+.006*k,.0155))@Matrix.Rotation(-math.radians(phi(f)*.55),4,'Y'); return m.translation,m.to_quaternion()
def onlid(f): m=FM(f)@LM(f)@Matrix.Translation((.0985,-.003,.0075)); return m.translation,m.to_quaternion()
def drop(o,f0,p0,qA,x,seed):
    """render script"""
    r=random.Random(seed); lip=Vector((x,-.672,1.040)); q1=pile.flat(r.uniform(-25,25),96); n1=9; n2=17; end=Vector((x+r.uniform(-.05,.05),r.uniform(-.40,-.30),.566+.0014*seed)); q3=pile.flat(r.uniform(-70,70),90)
    for k in range(n1+1): u=(k/n1)**1.4; key(o,f0+k,p0.lerp(lip,u)+Vector((0,0,.010*math.sin(math.pi*u))),qA.slerp(q1,u))
    for k in range(1,n2+1):
        u=k/n2; z=lip.z+(end.z-lip.z)*(.25*u+.75*u*u); s=math.sin(u*2*math.pi)*(1-u); key(o,f0+n1+k,Vector((lip.x+(end.x-lip.x)*u+.045*s,lip.y+(end.y-lip.y)*(1-(1-u)**1.6),z)),Euler((-.95*math.sin(math.pi*u)+.35*s,.7*s,0)).to_quaternion()@q1.slerp(q3,ease(u)))
    for b in range(((f0+n1+n2)//45+1)*45,N,45):
        h=.012 if b<=630 else .001
        for k in range(0,7): key(o,b+k,end+Vector((0,0,4*h*(k/6)*(1-k/6))),q3)
for it in IT:
    o=OB[it['id']]; o.parent=body; o.rotation_mode='QUATERNION'; seq=REST[it['id']]; R0=Vector(seq[0][2]); Q0=seq[0][3]; L=it['land']; i=sum(map(ord,it['id'])); rq=random.Random(i)
    if it['src']=='lid':
        for f in range(0,SNAP+1): key(o,f,*onlid(f))
        p0,qa=onlid(SNAP)
        for f in range(SNAP+1,L+1): u=(f-SNAP)/(L-SNAP); e=ease(u); lift=max(0,(LM(f).translation.z))*0; key(o,f,p0.lerp(R0,e)+Vector((0,0,.016*math.sin(math.pi*min(1,u*1.05)))),Euler((0,.08*math.sin(math.pi*u),0)).to_quaternion()@qa.slerp(Q0,e))
    elif it['src']=='in':
        a=MF[0] if it['id']=='menu' else L-12; pa=inside(a,rq.uniform(-1,1)); seen(o,a)
        for f in range(a,L+1):
            u=(f-a)/(L-a); e=1-(1-u)**2.2 if it['id']!='menu' else ease(u)**.9; key(o,f,pa[0].lerp(R0,e)+Vector((0,0,(.016*math.sin(math.pi*e) if it['id']!='menu' else .016*math.sin(math.pi*e)))),pa[1].slerp(Q0,ease(e)))
    else: key(o,0,R0,Q0)
    qp=Q0
    for j,(f,kind,c,q,h) in enumerate(seq[1:]):
        R1=Vector(c); n=max(4,round(2*math.sqrt(2*h/(9.8/900))*1.15)); key(o,f,R0,qp); m=n+4+round(it['slide']*700); d=0 if it['slide']>=.012 else 1
        for k in range(1,m+1):
            z=4*h*(k/n)*(1-k/n) if k<=n else (h*.5*((k-n)/3)*(1-(k-n)/3) if k<=n+3 else 0); u=max(0,(k-d)/(m-d)); e=1-(1-u)**2.2; w=math.sin(math.pi*min(1,k/n))
            key(o,f+k,R0.lerp(R1,e)+Vector((0,0,max(z,.0012*math.sin(math.pi*e)))),Euler((.10*w*rq.uniform(.4,1),.08*w*rq.uniform(-1,1),0)).to_quaternion()@qp.slerp(q,e))
        R0,qp=R1,q
    if it.get('gone'): drop(o,it['gone'],R0,qp,R0.x-.02,i%5)
    lin(o)

def world_bvh(o,M,extra=None):
    V=np.array([v.co for v in o.data.vertices])+(extra if extra is not None else 0); M=np.array(M); return BVHTree.FromPolygons((V@M[:3,:3].T+M[:3,3]).tolist(),[p.vertices[:] for p in o.data.polygons])
bpy.context.view_layer.update(); LAST={}; DR={}; REL={}; UP={}
for o in fold.children_recursive:
    if o.type=='MESH' and '带' not in o.name and 'F' not in o.name[-4:]:
        p=o; M=Matrix()
        while p not in(fold,lid): M=p.matrix_parent_inverse@p.matrix_basis@M; p=p.parent
        REL[o]=(p,M)
def toper(below):
    def top(x,y):
        z=-9
        for b in below:
            h=b.ray_cast(Vector((x,y,1.25)),Vector((0,0,-1)))
            if h[0] and h[0].z>z and h[0].z>.95: z=h[0].z
        return z
    return top
o=OB['quote']; DR['quote']=pile.Drape([v.co for v in o.data.vertices]); o.shape_key_add(name='Basis'); m_=FM(30)@LM(30)
c_,q_=onlid(30); dv=DR['quote'].solve(c_,q_,toper([world_bvh(o_,m_@M) for o_,(p,M) in REL.items() if p==lid]),sag=.5); k=o.shape_key_add(name='盖上',from_mix=False); k.data.foreach_set('co',(DR['quote'].co+dv).ravel())
for g,v in((0,1),(SNAP+2,1),(SNAP+9,0)): k.value=v; k.keyframe_insert('value',frame=g)
for f,order in pile.ORDER:
    ff=max(1,f); ff=ff-ff%45+30; ff=max(ff,SNAP+20) if f>=SNAP else ff; Fm=FM(ff); Lm=Fm@LM(ff); below=[DASH]+[world_bvh(o,(Fm if p==fold else Lm)@M) for o,(p,M) in REL.items()]
    top=toper(below)
    for id in order:
        e=[x for x in REST[id] if x[0]<=f][-1]; o=OB[id]; M=Matrix.Translation(Vector(e[2]))@e[3].to_matrix().to_4x4()
        if o.type!='MESH':
            P_=[M@ch.matrix_basis@v.co for ch in o.children if ch.type=='MESH' for v in list(ch.data.vertices)[::3]]; up=max(0,sorted(top(v.x,v.y)-v.z for v in P_)[int(len(P_)*.985)]+.0004); up=min(up,.012); M=Matrix.Translation((0,0,up))@M
            if e[0]==f:
                if UP.get(id) is not None and f>=0: o.delta_location=(0,0,UP[id]); o.keyframe_insert('delta_location',frame=f+3)
                UP[id]=up; o.delta_location=(0,0,up); o.keyframe_insert('delta_location',frame=f+9 if f>=0 else 0)
            below+=[world_bvh(ch,M@ch.matrix_basis) for ch in o.children if ch.type=='MESH']; continue
        if e[0]==f:
            if id not in DR: DR[id]=pile.Drape([v.co for v in o.data.vertices]); o.shape_key_add(name='Basis')
            dv=DR[id].solve(e[2],e[3],top); k=o.shape_key_add(name=f'搭{f}',from_mix=False); k.slider_min=0; k.slider_max=1; k.data.foreach_set('co',(DR[id].co+dv).ravel()); LAST.setdefault(id,[]).append((f,k,dv))
        below.append(world_bvh(o,M,LAST[id][-1][2]))
for it in IT:
    K_=LAST.get(it['id'],[])
    for j,(f,k,_) in enumerate(K_):
        a=(-1,0) if f<0 else (f-5,f) if j==0 else (f+3,f+9)
        nx=K_[j+1][0]+3 if j+1<len(K_) else it.get('gone')
        if nx and a[1]>=nx: k.value=0; continue
        for g,v in((a[0],0),(a[1],1))+(((nx,1),(nx+6,0)) if nx else ()): k.value=v; k.keyframe_insert('value',frame=g)
for i,(n,f0,x) in enumerate(FALL):
    o=P62(f'REPLY_{i+4:02d}','掉的回执'+n,parent=body); o.rotation_mode='QUATERNION'; p,q=inside(f0,.5-i%2); seen(o,f0); drop(o,f0,p,q,x,i+5); lin(o)

bag=D.objects[PF+'ALMOND_BAG']; shrink(bag); bag.parent=body; bag.rotation_mode='QUATERNION'; bag.name='喜糖袋'; D.objects[PF+'NET_BAG'].name='纱袋'
for f in range(0,N+2): bag.location=(-.684-.0008*(min(f,675)//45),-.875,1.0368+hop(f,.006,7)); bag.rotation_quaternion=Euler((9*hop(f),5*hop(f),.3)).to_quaternion(); bag.keyframe_insert('location',frame=f); bag.keyframe_insert('rotation_quaternion',frame=f)
lin(bag)

import bmesh
TIS=mat('纸巾',(.74,.73,.70),.9,sheen=.3)
def jumpy(o,at,rot,h,k):
    bpy.context.view_layer.update(); q=Euler(rot).to_matrix(); vs=[q@((o.matrix_world.inverted()@c.matrix_world)@v.co) for c in [o,*o.children_recursive] if c.type=='MESH' for v in c.data.vertices]
    at=(at[0],at[1],max(dash(at[0]+v.x,at[1]+v.y)-v.z for v in vs[::max(1,len(vs)//400)])-(.0012 if '巾' in o.name else -.0001))
    o.parent=body; o.rotation_mode='QUATERNION'
    for f in range(0,N+2):
        z=hop(f,h,6); o.location=Vector(at)+Vector((-.0011*sum(ease((f-b)/6) for b in BUMPS)*k,0,z)); o.rotation_quaternion=Euler((rot[0]+4*z*k,rot[1]+3*z,rot[2]+.012*k*(min(f,675)//45))).to_quaternion(); o.keyframe_insert('location',frame=f); o.keyframe_insert('rotation_quaternion',frame=f)
    lin(o)
def tissue(n,R,seed):
    bm=bmesh.new(); bmesh.ops.create_icosphere(bm,subdivisions=5,radius=1)
    for v in bm.verts:
        p=v.co.copy(); s=Vector((seed*3.1,seed,0)); a=1-abs(noise.noise(p*1.7+s))*1.5; b=1-abs(noise.noise(p*4.1+s))*1.4; c=noise.noise(p*9+s); k=.52+.36*a+.20*b+.05*c; v.co=Vector((p.x*k*1.15,p.y*k*.9,max(-.42,p.z*k*.62)))*R
    me=D.meshes.new(n); bm.to_mesh(me); bm.free(); me.materials.append(TIS); [setattr(p,'use_smooth',True) for p in me.polygons]; o=D.objects.new(n,me); S.collection.objects.link(o); return o
jumpy(tissue('纸巾1',.027,1),(-.018,-.985,0),(0,0,.4),.006,1); jumpy(tissue('纸巾2',.021,5),(.155,-.925,0),(0,0,1.9),.006,-.6)
o=P62('RIBBON_CURL','卷缎带'); jumpy(o,(.045,-.725,0),(0,0,math.pi+.15),.004,1.2)
NIK=mat('镍币',(.60,.58,.54),.34,metal=1); COP=mat('铜币',(.48,.24,.12),.42,metal=1)
for i,(x,y,r_,m) in enumerate(((.013,-.767,.01213,NIK),(.041,-.754,.01213,NIK),(.030,-.782,.0096,COP),(.115,-.752,.0106,NIK),(.072,-.772,.01213,NIK))):
    bpy.ops.mesh.primitive_cylinder_add(vertices=64,radius=r_,depth=.0018); o=bpy.context.object; o.name=f'零钱{i}'; o.data.materials.append(m); b=o.modifiers.new('b','BEVEL'); b.width=.0003; b.segments=2; jumpy(o,(x,y,float(pile.ground(x,y))+.0012+(.0004 if i==2 else 0)),(math.atan(-.10 if y>-.77 else 0),0,i),.004,.4)
pen=empty('圆珠笔')
for z0,z1,ra,rb,m in((-.070,.045,.0036,.0040,mat('笔杆',(.02,.03,.09),.25,coat=.5)),(.045,.062,.0040,.0014,STEEL),(-.078,-.070,.0022,.0022,STEEL)):
    bpy.ops.mesh.primitive_cone_add(vertices=32,radius1=ra,radius2=rb,depth=z1-z0,location=(0,0,(z0+z1)/2)); o=bpy.context.object; o.name='笔'; o.data.materials.append(m); o.parent=pen
jumpy(pen,(.105,-.990,1.0235),(math.pi/2,.0,1.52),.003,.2)
bm=bmesh.new(); rr=random.Random(21)
for i in range(420):
    x=rr.uniform(-.70,.60); y=-rr.triangular(.72,1.0,.95); s=rr.triangular(.0002,.0011,.0003); z=float(pile.ground(x,y))-.0012
    if .14<x: z+=.02*(1 if y>-.86 else .6)
    vs=[bm.verts.new((x+s*rr.uniform(-1,1)*1.4,y+s*rr.uniform(-1,1)*1.4,z+s*rr.uniform(-.2,1))) for _ in range(5)]
    for a_,b_,c_ in((0,1,2),(0,2,3),(0,3,4),(1,2,4),(1,3,4)): bm.faces.new((vs[a_],vs[b_],vs[c_]))
me=D.meshes.new('碎屑'); bm.to_mesh(me); bm.free(); me.materials.append(mat('碎屑',(.46,.38,.28),.9)); o=D.objects.new('碎屑',me); S.collection.objects.link(o); o.parent=body
def ball_mesh(n,rx,ry,rz,m,loc,parent,wob=0):
    V=[];F=[];a,b=18,12; r=random.Random(n)
    for j in range(b+1):
        t=math.pi*j/b
        for k in range(a): p=2*math.pi*k/a; w=1+wob*math.sin(5*p+2*t); V.append((rx*w*math.sin(t)*math.cos(p),ry*w*math.sin(t)*math.sin(p),rz*math.cos(t)))
    for j in range(b):
        for k in range(a): F.append((j*a+k,(j+1)*a+k,(j+1)*a+(k+1)%a,j*a+(k+1)%a))
    o=mesh(n,V,F,[m],parent=parent); o.location=loc; return o

keys=empty('钥匙圈'); keys.location=(.318,-.628,.842)
bpy.ops.mesh.primitive_torus_add(major_radius=.0125,minor_radius=.0009,location=(0,0,-.012),rotation=(math.pi/2,0,0)); o=bpy.context.object; o.name='圈'; o.data.materials.append(STEEL); o.parent=keys
BRASS=mat('铜钥匙',(.62,.42,.16),.3,metal=1)
for i,(an,m) in enumerate(((.22,STEEL),(-.18,BRASS),(.02,STEEL))):
    e=empty(f'钥匙{i}',keys); e.location=(.003*(i-1),.0012*(i-1),-.0245)
    k1=mesh(f'齿{i}',[(x,y,z) for y in(-.0009,.0009) for x,z in((-.003,-.018),(.003,-.018),(.003,-.045),(.0,-.049),(-.003,-.044),(-.0018,-.040),(-.003,-.036),(-.0016,-.031))],[tuple(range(7,-1,-1)),tuple(range(8,16))]+[(j,(j+1)%8,8+(j+1)%8,8+j) for j in range(8)],[m],parent=e,smooth=False)
    k2=ball_mesh(f'柄{i}',.0095,.0014,.0105,m,(0,0,-.0095),e); pend(e,11+i*2,.02,.05,.004,0,Euler((0,an,0)))
pend(keys,15,.015,.04,.0025,.3)

CP=[(1,(-.10,-.02,1.165)),(84,(-.17,-.13,1.148)),(146,(-.150,-.425,1.262)),(224,(-.158,-.445,1.262)),(262,(-.165,-.36,1.225)),(330,(-.200,-.35,1.212)),
    (362,(-.25,-.34,1.268)),(405,(-.33,-.37,1.300)),(448,(-.35,-.31,1.300)),(500,(-.05,-.055,1.312)),(612,(-.022,-.105,1.316)),(658,(-.13,-.05,1.165)),(722,(-.18,-.13,1.150)),(788,(-.385,-.35,1.262)),(870,(-.425,-.405,1.262))]
CT=[(1,(.35,-.60,1.045)),(84,(.35,-.60,1.045)),(146,(-.136,-.812,1.062)),(224,(-.141,-.812,1.064)),(262,(-.172,-.724,1.014)),(330,(-.205,-.724,1.012)),
    (362,(-.27,-.80,1.062)),(405,(-.40,-.795,1.030)),(448,(-.43,-.785,1.022)),(500,(-.01,-.415,1.330)),(612,(.012,-.415,1.338)),(658,(.35,-.60,1.045)),(722,(.35,-.60,1.045)),(788,(-.437,-.818,1.044)),(870,(-.446,-.814,1.046))]
LENS=[(1,50),(84,53),(146,68),(224,75),(262,50),(330,53),(362,50),(448,50),(500,45),(612,47),(658,50),(722,54),(788,63),(870,86)]
def pch(keys,f):
    """render script"""
    x=[k[0] for k in keys]; y=np.array([np.atleast_1d(np.asarray(k[1],float)) for k in keys])
    if f<=x[0]: return y[0]
    if f>=x[-1]: return y[-1]
    h=np.diff(x)[:,None]; d=np.diff(y,axis=0)/h; m=np.zeros_like(y); a,b=d[:-1],d[1:]; w1=2*h[1:]+h[:-1]; w2=h[1:]+2*h[:-1]
    with np.errstate(divide='ignore',invalid='ignore'): m[1:-1]=np.where(a*b>0,(w1+w2)/(w1/a+w2/b),0)
    i=next(j for j in range(len(x)-1) if x[j+1]>=f); H=x[i+1]-x[i]; u=(f-x[i])/H
    return (1+2*u)*(1-u)**2*y[i]+u*(1-u)**2*H*m[i]+u*u*(3-2*u)*y[i+1]+u*u*(u-1)*H*m[i+1]
DN=[1,*range(4,N,4),N]; CPd=[(f,tuple(pch(CP,f))) for f in DN]; CTd=[(f,tuple(pch(CT,f))) for f in DN]; LNd=[(f,float(pch(LENS,f)[0])) for f in DN]

RIM=(.33,-.605,1.085)
FOC=[(1,RIM),(96,RIM),(136,(-.134,-.812,1.078)),(228,(-.139,-.812,1.078)),(256,(-.16,-.722,1.030)),(334,(-.19,-.722,1.030)),(360,(-.27,-.78,1.06)),(405,(-.42,-.80,1.05)),(462,(-.44,-.80,1.04)),(488,None),(614,None),(648,RIM),(724,RIM),(770,(-.437,-.80,1.055)),(870,(-.446,-.795,1.055))]
FS=[(1,3.5),(108,4.5),(140,15),(228,15),(262,11),(325,11),(400,10),(494,20),(612,20),(655,4.5),(728,4.5),(784,10),(870,11)]
FP=[(1,.8),(870,.5)]
mono=K.mono
cam=K.camera(N,CPd,CTd,LNd,focus=FP,fstop=6.3,parent=car,shake=(.0022,.20),seed=11)
for f in range(0,N+2):
    d=cam.data.dof; d.aperture_fstop=mono(FS,f); d.keyframe_insert('aperture_fstop',frame=f)
def ride(f,k):
    return Matrix.Translation((0,0,k*CARH[f][0]))@Euler((-math.radians(k*CARH[f][1]),math.radians(k*CARH[f][2]),0)).to_matrix().to_4x4()
cam0=[]
for f in range(0,N+2):
    v=[next(fc for fc in CF if fc.data_path=='location' and fc.array_index==i).evaluate(f) for i in range(3)] if (CF:=K.fcurves(cam)) else 0; q=Quaternion([next(fc for fc in CF if fc.data_path=='rotation_quaternion' and fc.array_index==i).evaluate(f) for i in range(4)]); cam0.append((Vector(v),q))
for f,(v,q) in enumerate(cam0):
    m=ride(f,.68+.27*ease((f-126)/14)*(1-ease((f-222)/20)))@Matrix.LocRotScale(v,q,None); cam.location=m.translation; q2=m.to_quaternion(); q2=-q2 if q2.dot(q)<0 else q2; cam.rotation_quaternion=q2; cam.keyframe_insert('location',frame=f); cam.keyframe_insert('rotation_quaternion',frame=f)
    k_=next((i for i in range(len(FOC)-1) if FOC[i+1][0]>=f),len(FOC)-2); fw=q@Vector((0,0,-1)); dd=[1.35 if FOC[i][1] is None else (Vector(FOC[i][1])-v).dot(fw) for i in(k_,k_+1)]; u=ease((f-FOC[k_][0])/(FOC[k_+1][0]-FOC[k_][0])); cam.data.dof.focus_distance=max(.12,1/((1-u)/max(.1,dd[0])+u/max(.1,dd[1]))); cam.data.dof.keyframe_insert('focus_distance',frame=f)
cam.data.dof.aperture_ratio=1.33

mir=D.objects['S09_baseball_MIRROR']; PD.aim(mir,tuple(pch(CP,560)),(.0,1.15,.985))

SP=13.0; TOP=1.0
for j in range(3):
    o=K.area(f'SWEEP{j}',(-2.6,0,2.9),(0,0,1.0),(.26,.20),SWEEP_W:=115,K.SODIUM,car); o.data.energy=SWEEP_W
    for f in range(0,N+2):
        v=((f-1)/45+j+1.5-.10)%3-1.5; y=v*SP-.6; o.location=(-2.6,y,2.9); o.rotation_euler=(Vector((-.1,y*.10-.5,1.0))-o.location).to_track_quat('-Z','Y').to_euler(); o.data.energy=SWEEP_W*min(1,(1.5-abs(v))/.35)
        o.keyframe_insert('location',frame=f); o.keyframe_insert('rotation_euler',frame=f); o.data.keyframe_insert('energy',frame=f)
    lin(o); lin(o.data)
    for fc in K.fcurves(o):
        P_k=fc.keyframe_points
        if fc.data_path in('location','rotation_euler'):
            for a_,b_ in zip(P_k,list(P_k)[1:]):
                if abs(a_.co.y-b_.co.y)>SP and fc.data_path=='location': a_.interpolation='CONSTANT'
for nm,loc,to,size,w,cc in(('FILL_AHEAD',(-.5,-2.6,2.3),(-.1,-.5,1.0),(1.6,.7),12.0,(1,.62,.32)),('FILL_SIDE',(-2.2,-.5,1.7),(0,-.6,1.0),(1.2,.6),3.6,(1,.80,.62)),('FILL_BACK',(0,.55,1.42),(0,-.7,1.0),(.6,.12),.035,(1,.7,.42)),('FILL_REAR',(-.3,1.9,2.0),(0,1.0,.8),(1.2,.5),9.0,(1,.72,.45))):
    o=K.area(nm,loc,to,size,w,cc,car); o.visible_camera=False; o.visible_glossy=False
D.lights['L_INT_DASH'].energy=.05
K.area('DASH_GLOW',(.40,-.70,1.0),(.40,-.1,1.15),(.34,.06),.10,K.DASH,body)

for f in range(0,N+2):
    b_=D.lights['FILL_BACK']; b_.energy=mono([(1,.035),(236,.035),(262,.60),(345,.50),(362,.24),(462,.12),(490,.035)],f); b_.keyframe_insert('energy',frame=f)
    k_=mono([(1,1),(752,1),(790,.34)],f)
    for l in [D.lights['FILL_AHEAD']]+[D.lights[f'SWEEP{j}'] for j in range(3)]:
        if l.name=='FILL_AHEAD': l.energy=14*k_; l.keyframe_insert('energy',frame=f)
        elif f>=750:
            for fc in K.fcurves(l):
                for kp in fc.keyframe_points:
                    if round(kp.co.x)==f: kp.co.y*=k_
MK=K.area('MENU_KEY',(-1.02,-.42,1.50),(-.44,-.82,1.045),(.12,.12),6,(1,.66,.36),body); rm=D.collections.new('只照菜单'); rm.objects.link(OB['menu']); MK.light_linking.receiver_collection=rm; MK.visible_camera=False
for f in range(740,N+2): u=((f-1)%45)/45; MK.data.energy=11*mono([(748,0),(786,1)],f)*(.86+.14*math.cos(2*math.pi*(u-.10))); MK.data.keyframe_insert('energy',frame=f)

o=K.area('REAR_RAKE',(-.64,.80,1.24),(.25,1.12,.93),(.05,.16),5,K.SODIUM,car); o.visible_camera=False; o.visible_glossy=False
for f in range(470,650):
    u=((f%45)-33.5+22.5)%45-22.5; o.location=(-.64,.80+.010*u,1.24); o.data.energy=.9+7.5*math.exp(-(u/8.5)**2); o.keyframe_insert('location',frame=f); o.data.keyframe_insert('energy',frame=f)
lin(o); lin(o.data)
for f,v in((1,.5),(118,.5),(132,.28),(228,.28),(262,.4),(346,.4),(356,.2),(466,.2),(492,.4),(728,.5),(756,.25),(870,.25)): S.render.motion_blur_shutter=v; S.render.keyframe_insert('motion_blur_shutter',frame=f)

rc=D.collections.new('车内不吃桥灯')
def inside_car():
    yield from (o for o in D.collections['LINCOLN_INT'].all_objects if o.type=='MESH')
    for r_ in body.children_recursive:
        if r_.type in('MESH','CURVE') and r_.name not in D.collections['LINCOLN'].all_objects and r_.name not in D.collections['LINCOLN_INT'].all_objects: yield r_
for o in inside_car(): rc.objects.link(o)
for l in rc.collection_objects: l.light_linking.link_state='EXCLUDE'
for o in D.objects:
    if o.type=='LIGHT' and (o.name.startswith('桥灯_') or o.name.startswith('塔投光')): o.light_linking.receiver_collection=rc

import look
look.wear(1.0,skip=('P62_','S09_folder','S09_baseball','LI_gauge','LI_mirror'))

import json
for c in json.load(open(os.path.join(CL,'takes','s09_subs.json'),encoding='utf-8'))['06-02']:
    if c['k']=='card': T.CUES.append(dict(k='card',who='Richie',name='Richie Palmeri',role='给 Mel 开了多年车的司机',f0=c['start'],f1=c['start']+c['dur']))
    else: T.CUES.append(dict(k='line',who=c['who'],zh=c['zh'],en=c['en'],f0=c['start'],f1=c['start']+c['dur']))
for o in [o for o in D.objects if o.name.startswith(PF)]:
    if o not in USED: D.objects.remove(o)
S.frame_set(1)
T.finish(cam)
