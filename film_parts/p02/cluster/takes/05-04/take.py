"""render script"""
import os,sys; H_=os.path.dirname(os.path.abspath(__file__)); R_=os.path.abspath(os.path.join(H_,'..','..')); sys.path[:0]=[os.path.join(R_,'lib'),H_]
import bpy,bmesh,math,random
import numpy as np
from mathutils import Vector as V,Matrix,noise
from mathutils.bvhtree import BVHTree
import s05 as S, room05 as R, s05_detail as DT, mel, mianmo as MM
N=S.begin('05-04');sc=bpy.context.scene;D=bpy.data;rnd=random.Random(504);link=sc.collection.objects.link
M0=V((.50,-1.36));AZ=math.radians(14);F=V((-math.cos(AZ),-math.sin(AZ)));U_=V((F.y,-F.x));Z0=.4560
def W(u,v,z=0.):p=M0+U_*u+F*v;return V((p.x,p.y,Z0+z))
ROT=math.atan2(U_.y,U_.x)
near=tuple(W(0,.1,.03))
R.setup(near=near,detail=False);DT.apply(near=near,phone=False,mini=False,bubbles=False,haze=False,drops=False,cloth=False,crumbs=False,tissue=False,dust=False,lips=False)
def ob(n,d,p=None,loc=(0,0,0)):
    o=D.objects.new(n,d);link(o);o.parent=p;o.location=loc;return o
def ss(a,b,x):u=min(1,max(0,(x-a)/(b-a)));return u*u*(3-2*u)
def lin(o):S.T._interp(o,'LINEAR')

for n in('pr_club','pr_fork','pr_knife','pr_tray','pr_cloche','pr_napkin','pr_iphone','pr_latiao','pr_salt','pr_ketchup','pr_mask_pack','pr_mask_pack.001'):S.hide(n)
for o in D.objects:
    if o.name.startswith('dt_薯条') and o.location.z>.3:o.hide_render=o.hide_viewport=True
def put(n,u,v,rz=None,z=None):
    o=D.objects[n];p=W(u,v);o.location=(p.x,p.y,o.location.z if z is None else z)
    if rz is not None:o.rotation_euler.z=rz
put('FLUTE_0',-.195,.35);put('FLUTE_1',.235,.60);S.hide('FLUTE_2')
put('BUCKET_root',.0,.60,.9);put('pr_fries',.118,.345,1.1);put('CORK_cork',-.075,.265,2.3);put('BOTTLE_root',.40,.42)

cl=D.objects['亚麻桌布'];dg=bpy.context.evaluated_depsgraph_get();bpy.context.view_layer.update();CM=cl.matrix_world.copy();CI=CM.inverted()
me=D.meshes.new_from_object(cl.evaluated_get(dg));cl.modifiers.clear();cl.data=me
def swell(x,y):
    h=.00030*(np.sin(x*61+y*23+.4)*np.sin(y*47-x*19+1.1)+.6*np.sin(x*113-y*87)*np.sin(y*71+2.))
    for a,b,c,k,w in((.93,.36,.052,.00075,.0060),(.30,.95,-.968,.00060,.0050),(.80,-.60,1.352,.0006,.0055)):
        d=a*x+b*y+c+.004*np.sin((b*x-a*y)*19);h=h+k*np.exp(-(d/w)**2)*(.5+.5*np.sin((b*x-a*y)*11+k*9e3))
    return h
n=len(me.vertices);co=np.empty(n*3,np.float32);me.vertices.foreach_get('co',co);co=co.reshape(-1,3).astype(float);Rm=np.array(CM.to_3x3());wo=co@Rm.T+np.array(CM.translation)
flat=wo[:,2]>.4535;UVW=lambda w:((w[:,:2]-np.array(M0))@np.array(U_),(w[:,:2]-np.array(M0))@np.array(F))
u,v=UVW(wo);uvl=me.uv_layers[0].data;uv=np.empty(len(uvl)*2,np.float32);uvl.foreach_get('uv',uv);uv=uv.reshape(-1,2);lv=np.empty(len(me.loops),np.int32);me.loops.foreach_get('vertex_index',lv)
k=flat[lv]&(np.abs(u[lv])<.2)&(np.abs(v[lv])<.17);AF=np.linalg.lstsq(np.c_[wo[lv[k]][:,:2],np.ones(k.sum())],uv[k],rcond=None)[0]
top=wo[(np.abs(u)<.15)&(np.abs(v)<.12)][:,2].max()
wo[:,2]+=swell(wo[:,0],wo[:,1])*np.clip((wo[:,2]-.450)/.004,0,1);me.vertices.foreach_set('co',((wo-np.array(CM.translation))@Rm).astype(np.float32).ravel())
HU,HV=.205,.170;inn=(np.abs(u)<HU-.006)&(np.abs(v)<HV-.006)&(wo[:,2]>.44)
bm=bmesh.new();bm.from_mesh(me);bm.verts.ensure_lookup_table();bmesh.ops.delete(bm,geom=[f for f in bm.faces if all(inn[q.index] for q in f.verts)],context='FACES');bm.to_mesh(me);bm.free()
st=.0006;gu=np.arange(-HU,HU+1e-9,st);gv=np.arange(-HV,HV+1e-9,st);GU,GV=np.meshgrid(gu,gv);nu,nv=len(gu),len(gv)
seg,dist=mel.field(GU,GV);fol=mel.folds(GU,GV);edge=np.clip(np.minimum(HU-np.abs(GU),HV-np.abs(GV))/.012,0,1)
X=M0.x+GU*U_.x+GV*F.x;Y=M0.y+GU*U_.y+GV*F.y;base=top+swell(X,Y)+.00006
def loc(z):w=np.stack([X,Y,z],-1).reshape(-1,3);return ((w-np.array(CM.translation))@Rm).astype(np.float32).ravel()
idx=np.arange(nu*nv,dtype=np.int32).reshape(nv,nu);q=np.stack([idx[:-1,:-1],idx[:-1,1:],idx[1:,1:],idx[1:,:-1]],-1).reshape(-1,4)
pm=D.meshes.new('MEL_布');pm.vertices.add(nu*nv);pm.loops.add(q.size);pm.polygons.add(len(q));pm.loops.foreach_set('vertex_index',q.ravel());pm.polygons.foreach_set('loop_start',np.arange(0,q.size,4,dtype=np.int32))
pm.vertices.foreach_set('co',loc(base));pm.update(calc_edges=True);pm.polygons.foreach_set('use_smooth',np.ones(len(q),bool))
wq=np.stack([X,Y],-1).reshape(-1,2)[q.ravel()];pm.uv_layers.new(name='UVMap').data.foreach_set('uv',(np.c_[wq,np.ones(len(wq))]@AF).astype(np.float32).ravel())
pat=ob('MEL_布',pm);pat.matrix_world=CM;pat.shape_key_add(name='Basis')

T0,T1=5.85,6.72
for i,h in enumerate(seg):
    kb=pat.shape_key_add(name=f'压{i:02d}');kb.data.foreach_set('co',loc(base+h*edge));t=T0+(T1-T0)*i/(mel.NS-1)
    for tt,v_ in((t-.03,0),(t+.05,.55),(t+.14,.90),(t+.50,.97),(t+1.5,1)):kb.value=v_;kb.keyframe_insert('value',frame=1+tt*30)
kb=pat.shape_key_add(name='扯褶');kb.data.foreach_set('co',loc(base+fol*edge))
for tt,v_ in((T0+.1,0),(T0+.55,.45),(T1+.12,.92),(T1+1.6,1)):kb.value=v_;kb.keyframe_insert('value',frame=1+tt*30)
fr_=ob('MEL_框',D.meshes.new('MEL_框'));fr_.data.from_pydata([W(a*.125,b*.10,.001) for a in(-1,1) for b in(-1,1)],[(0,1),(1,3),(3,2),(2,0)],[]);fr_.hide_render=True

mt=cl.data.materials[0].copy();mt.name='MEL亚麻_LOOK'
for o in(cl,pat):o.data.materials.clear();o.data.materials.append(mt)
G=DT.G(mt);nt=mt.node_tree;nd=nt.nodes;L=nt.links.new;b=next(x for x in nd if x.type=='BSDF_PRINCIPLED')
geo=nd.new('ShaderNodeNewGeometry');sp=nd.new('ShaderNodeSeparateXYZ');tc=nd.new('ShaderNodeTexCoord');L(tc.outputs['Object'],sp.inputs[0])
def m(op,*a):
    x=nd.new('ShaderNodeMath');x.operation=op
    for i,q_ in enumerate(a):
        if hasattr(q_,'links'):L(q_,x.inputs[i])
        else:x.inputs[i].default_value=q_
    return x.outputs[0]
def nz(scale,vec,det=2.):
    mp=nd.new('ShaderNodeMapping');mp.inputs['Scale'].default_value=vec;L(tc.outputs['Object'],mp.inputs[0]);x=nd.new('ShaderNodeTexNoise');x.inputs['Scale'].default_value=scale;x.inputs['Detail'].default_value=det;L(mp.outputs[0],x.inputs['Vector']);return x.outputs[0]
ox,oy=sp.outputs[0],sp.outputs[1];p_=math.pi/.00085
wx=m('SINE',m('ADD',m('MULTIPLY',ox,p_),m('MULTIPLY',nz(1,(900,16,1)),2.2)));wy=m('SINE',m('ADD',m('MULTIPLY',oy,p_),m('MULTIPLY',nz(1,(16,900,1)),2.2)))
weave=m('MULTIPLY',wx,wy);slub=m('ADD',nz(1,(1150,30,1),3),nz(1,(30,1150,1),3))
hgt=m('ADD',m('MULTIPLY',weave,.5),m('MULTIPLY',slub,1.5))
bp=nd.new('ShaderNodeBump');bp.inputs['Strength'].default_value=.55;bp.inputs['Distance'].default_value=.00016;L(hgt,bp.inputs['Height'])
old=b.inputs['Normal'].links[0].from_socket if b.inputs['Normal'].is_linked else None
if old:
    L(old,bp.inputs['Normal'])
L(bp.outputs[0],b.inputs['Normal'])

f=None
for (u0,v0),r0,w0,am in(((-.150,.105),.030,.0022,.55),((.150,.175),.031,.0018,.45),((-.165,-.065),.012,.0016,.50),((-.140,-.090),.0045,.0014,.6)):
    p=W(u0,v0);x=G.ring((p.x,p.y),r0,w0,(G.noise(38,3)-.5)*.0060,G.noise(23,2).step(.36,.58))*am;f=x if f is None else f+x
    x=(G.dist((p.x,p.y))+(G.noise(60,4)-.5)*.012).step(r0,r0*.8)*(.10 if r0>.02 else .24);f=f+x
G.color(f.m('MINIMUM',.85),(.46,.28,.10),'MULTIPLY')

bv=BVHTree.FromPolygons([V(x) for x in np.stack([X,Y,base],-1).reshape(-1,3)[::1].tolist()] if 0 else [W(-1,-1),W(1,-1),W(1,1),W(-1,1)],[(0,1,2,3)])
vs0,fs0=DT.ico(2);VV=[];FF=[]
def crumb(u,v,a):
    iu,iv=int((u+HU)/st),int((v+HV)/st)
    if 0<=iu<nu and 0<=iv<nv and dist[iv,iu]<.017:return
    c0=W(u,v);z=float(swell(np.array(c0.x),np.array(c0.y)))+top;k=len(VV);s=V((rnd.uniform(.7,1.5),rnd.uniform(.6,1.1),rnd.uniform(.45,.8)))*a;rt=Matrix.Rotation(rnd.uniform(0,6.28),3,'Z');sd=rnd.random()*99
    for q_ in vs0:c=q_*(1+.7*noise.noise(q_*1.9+V((sd,0,0)))+.25*noise.noise(q_*5+V((sd,3,0))));VV.append(V((c0.x,c0.y,z))+rt@V((c.x*s.x,c.y*s.y,max(-.35,c.z)*s.z+s.z*.32)))
    FF.extend([[k+i for i in f_] for f_ in fs0])
for cu,cv,su,sv,n_ in((.155,.085,.022,.030,26),(-.165,.030,.020,.045,18),(.02,.150,.060,.020,20),(.10,-.115,.05,.012,9),(.09,.24,.05,.02,16)):
    for i in range(n_):crumb(rnd.gauss(cu,su),rnd.gauss(cv,sv),rnd.choice((.0005,.0006,.0008,.0011,.0017,.0023)))
cm=DT.newmat('面包屑54',(.50,.29,.11),.85);g_=DT.G(cm);g_.color(g_.noise(700,2).step(.45,.6),(.74,.55,.31));ob('面包屑',DT.mesh('面包屑54',VV,FF,cm,False))

pr=ob('铅笔',None);pr.rotation_mode='XYZ'
for src,nm in(('pr_pencil.001','铅笔_杆'),('pr_ferrule','铅笔_箍')):o=D.objects[src];c=ob(nm,o.data,pr);c.matrix_basis=o.matrix_basis.copy();c.location.x-=.058
aa=math.radians(52);dr=V((math.sin(aa),-math.cos(aa)));E_=V((.168,-.072));HR=.0037;TR=.31
def roll(t):
    t_=min(t,4.75);s=.0625*t_+.0042*math.sin(t_*2.3+.5)+.0020*math.sin(t_*5.1);s0=.0042*math.sin(.5)
    if t>4.75:x=min(t-4.75,.42);s+=.058*(x-x*x/.84)
    return s-s0
SE=roll(9);k6=round(SE/HR);SC=k6*HR/SE
for f_ in range(1,S.f(5.9)):
    t=(f_-1)/30;s=roll(t)*SC;fa=s/HR;n6=math.floor(fa);y=fa-n6;y=y-.115*math.sin(2*math.pi*y)
    if t>5.17:x=t-5.17;y+=.10*math.exp(-9*x)*math.sin(26*x);s+=.10*HR*math.exp(-9*x)*math.sin(26*x)
    ph=(n6+y)*math.pi/3;q_=((ph+math.pi/6)%(math.pi/3))-math.pi/6;h=HR*math.cos(math.pi/6-abs(q_))
    c=E_-dr*(k6*HR-s);w=W(c.x,c.y);pr.location=(w.x,w.y,top+float(swell(np.array(w.x),np.array(w.y)))+h+.0002)
    M=Matrix.Rotation(ROT+aa+.05*math.sin(s*21)*(1-ss(4.4,5.2,t)),3,'Z')@Matrix.Rotation(-ph,3,'X');pr.rotation_euler=M.to_euler('XYZ',pr.rotation_euler);pr.keyframe_insert('location',frame=f_);pr.keyframe_insert('rotation_euler',frame=f_)
lin(pr)

def phase(t):
    if t<5.05:return .8*t
    x=min(t-5.05,.5);return .8*5.05+.8*(x-x*x)
for i in(0,1):
    r=R.FL[i][0]
    for f_ in range(1,N+1):
        t=(f_)/30;r['speed']=phase(t)/t;r.keyframe_insert('["speed"]',frame=f_)
    lin(r)
R.pulse(0,'ripple',[(0,.30),(1.2,.18),(2.5,.45),(3.4,.2),(4.6,.30),(5.4,0),(15.38,0),(15.45,.32),(15.7,-.12),(15.95,.05),(16.2,0)])

ice=D.objects['BUCKET_ice'];bm=bmesh.new();bm.from_mesh(ice.data);bm.verts.ensure_lookup_table();isl=[];seen=set()
for v0 in bm.verts:
    if v0.index in seen:continue
    st_=[v0];seen.add(v0.index);c=[]
    while st_:
        a=st_.pop();c.append(a)
        for e in a.link_edges:
            o_=e.other_vert(a)
            if o_.index not in seen:seen.add(o_.index);st_.append(o_)
    isl.append(c)
def cube(i,name,sc_):
    c=isl[i];ix={v_.index:j for j,v_ in enumerate(c)};ce=sum((v_.co for v_ in c),V())/len(c);fs=[[ix[v_.index] for v_ in f_.verts] for f_ in {f_ for v_ in c for f_ in v_.link_faces}];fs.sort()
    me_=DT.mesh(name,[(v_.co-ce)*sc_ for v_ in c],fs,ice.data.materials[0]);return ob(name,me_,D.objects['BUCKET_root'])
q0=D.objects['BUCKET_root'].rotation_euler.z;fw=V((-F.x,-F.y,0)).to_2d();fa_=math.atan2(fw.y,fw.x)-q0;fd=V((math.cos(fa_),math.sin(fa_)));sd_=V((-fd.y,fd.x))
for i,(a,b_,z,s_) in enumerate(((.045,-.045,.196,1.35),(.050,.030,.194,1.3),(-.01,-.012,.205,1.45),(-.03,.055,.198,1.3),(-.045,-.06,.196,1.35),(.02,.072,.190,1.2),(.082,-.008,.186,1.15))):
    o=cube((i*3+1)%len(isl),f'冰块{i}',s_);p=fd*a+sd_*b_;o.location=(p.x,p.y,z);o.rotation_euler=(rnd.uniform(0,3),rnd.uniform(0,3),rnd.uniform(0,3))
sl=cube(2,'冰块_滑',1.5)
for t,a,b_,z,ry in((0,.004,.012,.238,0),(2.20,.005,.012,.238,.03),(2.33,.030,.010,.228,.35),(2.45,.066,.004,.214,.95),(2.52,.074,.002,.217,1.05),(2.62,.077,.002,.212,1.02),(3.0,.079,.002,.2115,1.0)):
    p=fd*a+sd_*b_;sl.location=(p.x,p.y,z);sl.rotation_euler=(.4,ry,.3+fa_);sl.keyframe_insert('location',frame=S.f(t));sl.keyframe_insert('rotation_euler',frame=S.f(t))
bm.free()

SU,SV,SH=.318,-.020,.062
def stack(ids,z0,u,v,rz):
    os_=[D.objects['杂志封面'+(f'.{i:03d}' if i else '')] for i in ids]+[D.objects['杂志页'+(f'.{i//2 if i<8 else 4+(i-8)//2:03d}' if i//2 else '')] for i in ids[::2]]
    B=[o.matrix_world@V(c) for o in os_ for c in o.bound_box];c=V(((min(p.x for p in B)+max(p.x for p in B))/2,(min(p.y for p in B)+max(p.y for p in B))/2,min(p.z for p in B)));p=W(u,v);T_=Matrix.Translation((p.x,p.y,z0))@Matrix.Rotation(rz,4,'Z')@Matrix.Translation(-c);r=[]
    for o in os_:
        q=o.copy();link(q);q.matrix_world=T_@o.matrix_world;q.name='摞_'+o.name;r.append(q)
    return r
A_=stack(list(range(0,8)),Z0+.0004,SU+.006,SV+.152,AZ+math.pi/2*0+.03+ROT-math.pi/2+math.pi/2);bpy.context.view_layer.update()
ztop=lambda L_:max((o.matrix_world@V(c)).z for o in L_ for c in o.bound_box)
za=ztop(A_);B_=stack(list(range(8,14)),za+.0002,SU-.004,SV+.150,ROT-.05);bpy.context.view_layer.update();zb=ztop(B_);print('PV 摞高',round(za-Z0,4),round(zb-Z0,4))
SH=zb-Z0+.0012
LW,LH=.184,.267;nx,ny=46,90;vs=[];uvs=[]
for j in range(ny+1):
    for i in range(nx+1):
        x=(i/nx-.5)*LW;s=j/ny*LH-.020;r_=.0065
        if s<0:a=min(-s/r_,1.15);y=r_-r_*math.sin(a)-max(0,-s-r_*1.15)*.42;z=-r_+r_*math.cos(a)-max(0,-s-r_*1.15)*.9;y-=r_
        else:y=s;z=.0012*math.sin(x*31+s*17)*ss(0,.05,s)*.6+.010*ss(.05,.09,abs(x))*ss(.17,.247,s)
        q_=V((x*math.cos(-.10)-y*math.sin(-.10)*ss(0,.1,s),y));vs.append(W(SU+q_.x,SV+q_.y+.001,SH-.0008+z));uvs.append((i/nx,j/ny))
fs=[(j*(nx+1)+i,j*(nx+1)+i+1,(j+1)*(nx+1)+i+1,(j+1)*(nx+1)+i) for j in range(ny) for i in range(nx)]
lm=DT.mesh('信纸',vs,fs,D.materials['pr_paper_letter']);uvd=lm.uv_layers.new(name='UVMap').data
for lp in lm.loops:uvd[lp.index].uv=uvs[lp.vertex_index]
ob('信纸',lm)
TS,TE=11.4,15.95
P_=MM.run(TS,TE,MM.creep,15.27,H=SH)
src=D.objects['pr_mask'].data;mk=src.copy();mk.name='面膜';c=np.empty(len(mk.vertices)*3,np.float32);mk.vertices.foreach_get('co',c);c=c.reshape(-1,3).astype(float);mx,my=c[:,0],c[:,1]
def wpos(Q):
    p=MM.bspl(Q,mx,my);z=p[:,2]+.0002;return np.stack([M0.x+U_.x*(SU+p[:,0])+F.x*(SV+p[:,1]),M0.y+U_.y*(SU+p[:,0])+F.y*(SV+p[:,1]),Z0+z],-1)
FR=[wpos(Q) for Q in P_];mk.vertices.foreach_set('co',FR[0].astype(np.float32).ravel());mk.polygons.foreach_set('use_smooth',np.ones(len(mk.polygons),bool));mo=ob('面膜',mk);mo.shape_key_add(name='Basis')
f0=S.f(TS)
for i in range(1,len(FR)):
    kb=mo.shape_key_add(name=f'm{i:03d}');kb.data.foreach_set('co',FR[i].astype(np.float32).ravel())
    for a,v_ in((f0+i-1,0),(f0+i,1),(f0+i+1,0 if i<len(FR)-1 else 1)):kb.value=v_;kb.keyframe_insert('value',frame=a)
lin(mk.shape_keys)

mm=D.materials.new('面膜_LOOK');mm.use_nodes=True;nt=mm.node_tree;nd=nt.nodes;L=nt.links.new;b=next(x for x in nd if x.type=='BSDF_PRINCIPLED');out=next(x for x in nd if x.type=='OUTPUT_MATERIAL')
tc=nd.new('ShaderNodeTexCoord');im=nd.new('ShaderNodeTexImage');im.image=next(x.image for x in D.materials['pr_mask'].node_tree.nodes if x.type=='TEX_IMAGE');L(tc.outputs['UV'],im.inputs[0])
def nz2(s_,vec,det=3):
    mp=nd.new('ShaderNodeMapping');mp.inputs['Scale'].default_value=vec;L(tc.outputs['UV'],mp.inputs[0]);x=nd.new('ShaderNodeTexNoise');x.inputs['Scale'].default_value=s_;x.inputs['Detail'].default_value=det;L(mp.outputs[0],x.inputs['Vector']);return x.outputs[0]
fib=m('ADD',nz2(1,(420,38,1)),nz2(1,(44,420,1)));wetn=nz2(7,(1,1,1),2)
b.inputs['Base Color'].default_value=(.86,.88,.86,1);b.inputs['Roughness'].default_value=.38;b.inputs['Coat Weight'].default_value=.9;b.inputs['Coat Roughness'].default_value=.06
bp=nd.new('ShaderNodeBump');bp.inputs['Strength'].default_value=.45;bp.inputs['Distance'].default_value=.0003;L(fib,bp.inputs['Height']);L(bp.outputs[0],b.inputs['Normal'])
tl=nd.new('ShaderNodeBsdfTranslucent');tl.inputs[0].default_value=(.90,.90,.84,1);L(bp.outputs[0],tl.inputs['Normal']);tr=nd.new('ShaderNodeBsdfTransparent')
m1=nd.new('ShaderNodeMixShader');m1.inputs[0].default_value=.42;L(b.outputs[0],m1.inputs[1]);L(tl.outputs[0],m1.inputs[2])
mr=nd.new('ShaderNodeMapRange');mr.inputs['From Min'].default_value=.35;mr.inputs['From Max'].default_value=.68;mr.inputs['To Min'].default_value=.10;mr.inputs['To Max'].default_value=.46;L(wetn,mr.inputs[0])
m2=nd.new('ShaderNodeMixShader');L(mr.outputs[0],m2.inputs[0]);L(m1.outputs[0],m2.inputs[1]);L(tr.outputs[0],m2.inputs[2])
al=im.outputs['Alpha'] if im.image.depth in(32,64,128) else im.outputs['Color'];m3=nd.new('ShaderNodeMixShader');L(al,m3.inputs[0]);L(tr.outputs[0],m3.inputs[1]);L(m2.outputs[0],m3.inputs[2]);L(m3.outputs[0],out.inputs[0])
mk.materials.clear();mk.materials.append(mm);print('PV 面膜图',im.image.name,im.image.depth,tuple(im.image.size))

low=[]
kk=np.argsort(FR[20][:,2])[:40];kk=kk[np.argmin(np.abs(FR[20][kk][:,2]-FR[20][kk][:,2].min()))]
dm=D.materials.new('精华_LOOK');dm.use_nodes=True;b=next(x for x in dm.node_tree.nodes if x.type=='BSDF_PRINCIPLED');b.inputs['Transmission Weight'].default_value=1;b.inputs['Roughness'].default_value=.02;b.inputs['IOR'].default_value=1.36;b.inputs['Base Color'].default_value=(.97,.97,.93,1)
vs1,fs1=DT.ico(3);dp=ob('精华',DT.mesh('精华',[V((q_.x*(1-.35*max(0,q_.z)),q_.y*(1-.35*max(0,q_.z)),q_.z*(1.25 if q_.z>0 else .95))) for q_ in vs1],fs1,dm));TD=14.35
for f_ in range(1,N+1,1):
    t=(f_-1)/30
    if t<11.35:
        if f_>1:continue
    i=min(len(FR)-1,max(0,f_-f0));p=FR[i][kk];r_=.0006+.0022*ss(11.5,14.2,t)
    if t<TD:z=p[2]-r_*.75;s=(r_,r_,r_*(1+.35*ss(13.8,TD,t)));w_=p
    else:
        if t==TD or 'pd' not in globals():pd=FR[f_-1-f0][kk].copy()
        x=t-TD;z=max(pd[2]-r_*.8-4.9*x*x,Z0+.0006);w_=pd;gd=z<=Z0+.0007;s=(r_*1.7,r_*1.7,r_*.35) if gd else (r_*.95,r_*.95,r_*1.15)
    dp.location=(w_[0],w_[1],z);dp.scale=s;dp.keyframe_insert('location',frame=f_);dp.keyframe_insert('scale',frame=f_)
lin(dp)

KEY=R.key(at=W(-.80,.46,.150),to=W(.02,.02,.0),e=7.,size=(.07,.07))
R.glow(at=W(-.255,.62,.10),to=W(-.195,.35,.13),e=.30)
R.glow(at=W(.30,.80,.12),to=W(.235,.60,.13),e=.14)
bl=[];t=0
while t<4.55:bl+=[(t,1),(t+.20,1),(t+.24,0),(t+.42,0),(t+.46,1)];t+=.46
R.led(bl+[(4.62,1),(16.9,1)])
kb=D.objects['窗帘_南窗_北幅'].data.shape_keys.key_blocks['拉开'];kb.value=1

def C(t,al,r,el,tu,tv,tz,mm_,fo):
    al,el=math.radians(al),math.radians(el);return (t,tuple(W(r*math.cos(el)*math.sin(al),-r*math.cos(el)*math.cos(al),r*math.sin(el))),tuple(W(tu,tv,tz)),mm_,tuple(W(*fo)))
cam=S.camera([
 C(0,   -9,.74,15.0,-.075,.18,.055,44,(-.195,.33,.12)),
 C(3.2, -6,.70,15.5,-.045,.16,.050,44,(-.195,.33,.12)),
 C(4.9, -4,.67,16.0,-.020,.14,.045,43,(.13,-.03,.004)),
 C(6.4, -2,.64,16.5,.000,.12,.040,43,(.0,-.01,.0)),
 C(10.8, 3,.62,16.5,.010,.12,.038,43,(.0,-.01,.0)),
 C(12.6, 8,.62,17.0,.16,.07,.035,44,(.30,-.03,.045)),
 C(14.6,12,.61,17.5,.265,.03,.028,45,(.30,-.03,.040)),
 C(17.0,14,.60,18.0,.275,.02,.022,46,(.30,-.08,.010))],shake=.12,fstop=7.)
R.done(cam,wear=.5)
