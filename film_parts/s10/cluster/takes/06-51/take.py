"""render script"""
import sys,os,bpy,math,random
HERE=os.path.dirname(os.path.abspath(__file__))
for d in ('../_06b','../../lib','../../props_s10'): sys.path.insert(0,os.path.normpath(os.path.join(HERE,d)))
import util as U, text3d as T, look
from mathutils import Vector,Matrix,noise
frames,_=U.setup(HERE)
S=bpy.context.scene; O=bpy.data.objects; fr=U.fr
ASSET=os.path.join(HERE,'..','..','assets','06-51')
def prop(name):
    """render script"""
    try: return __import__(name)
    except ImportError: return None
yard=prop('yard_dress')
if yard: yard.dress('near',headlights=False,air_strength=.15,passing_car=None)
U.hide('待装集装箱')
ICE=(.78,.90,1.); HB=2.0

root,body=O['LINCOLN_ROOT'],O['LINCOLN_BODY']
for n,sg,t0,t1 in (('DOOR_FL',-1,.25,1.62),('DOOR_FR',1,.42,1.84)):
    o=O[n]; o.rotation_mode='XYZ'; z=o.rotation_euler.z; D=lambda a:z+sg*math.radians(a)
    U.key(o,'rotation_euler',[(0,D(0)),(t0,D(0)),(t0+.10,D(5)),(t0+.62,D(57)),(t0+.80,D(60)),(t0+.92,D(57)),(t1-.36,D(54)),(t1-.05,D(6)),(t1,D(0))],index=2)
body.rotation_mode='XYZ'; bz=body.location.z
U.key(body,'location',[(0,bz),(.72,bz),(.98,bz+.013),(1.12,bz+.009),(1.36,bz+.024),(1.6,bz+.020),(1.67,bz+.012),(1.78,bz+.022),(1.90,bz+.013),(2.15,bz+.020)],index=2)
U.key(body,'rotation_euler',[(0,0),(.72,0),(.95,math.radians(-.8)),(1.15,math.radians(-.35)),(1.35,math.radians(.25)),(1.6,0),(1.67,math.radians(.5)),(1.79,math.radians(-.1)),(1.90,math.radians(-.5)),(2.06,math.radians(.12)),(2.3,0)],index=1)
for n in ('L_INT_DOME','L_INT_DOME_REAR'):
    U.key(O[n].data,'energy',[(0,0),(.33,0),(.40,2.2),(1.9,2.2),(2.6,0)])
for n in ('L','R'):
    l=O['L_LIGHT_近光_'+n].data; c0,e0=tuple(l.color),l.energy
    U.key(l,'color',[(0,c0),(HB,c0),(HB+.10,ICE)]); U.key(l,'energy',[(0,e0),(HB,e0),(HB+.07,5200),(HB+.22,4300),(16.1,4300)])

def lincoln():
    """render script"""
    done=set()
    for o in [x for x in root.children_recursive if x.type=='MESH']:
        for m in o.data.materials:
            if not m or m.name in done or not m.node_tree or not m.name.startswith('L_') or any(k in m.name for k in ('反光','琥','水珠','牌','灯','玻璃','镜','透镜','车标')): continue
            done.add(m.name); nt=m.node_tree; b=next((x for x in nt.nodes if x.type=='BSDF_PRINCIPLED'),None)
            if not b or b.inputs['Transmission Weight'].default_value>.2 or b.inputs['Emission Strength'].default_value>.5 and max(b.inputs['Emission Color'].default_value[:3])>.05: continue
            nt,n,L,out,nd,ma=nodes(m); i=b.inputs; g=nd('ShaderNodeNewGeometry'); sp=nd('ShaderNodeSeparateXYZ'); L(g.outputs['Position'],sp.inputs[0]); sn=nd('ShaderNodeSeparateXYZ'); L(g.outputs['Normal'],sn.inputs[0])
            a=nd('ShaderNodeTexNoise',Scale=9,Detail=7,Roughness=.72); c=nd('ShaderNodeTexNoise',Scale=70,Detail=5,Roughness=.7); L(g.outputs['Position'],a.inputs['Vector']); L(g.outputs['Position'],c.inputs['Vector'])
            nz=ma('ADD',ma('MULTIPLY',a.outputs['Fac'],1.2),ma('MULTIPLY',c.outputs['Fac'],.6)); mud=ma('MULTIPLY',ma('SUBTRACT',ma('ADD',nz,ma('MULTIPLY',ma('SUBTRACT',.62,sp.outputs[2]),1.6)),.80,True),1.7,True)
            roof=ma('MULTIPLY',ma('MULTIPLY',ma('SUBTRACT',sn.outputs[2],.8,True),6.,True),ma('MULTIPLY',ma('SUBTRACT',ma('ADD',nz,ma('MULTIPLY',ma('SUBTRACT',1.3,sp.outputs[1]),.25)),.95,True),5.,True),True)
            def mix(f,c):
                x=nd('ShaderNodeMix'); x.data_type='RGBA'
                if isinstance(f,float): x.inputs[0].default_value=f
                else: L(f,x.inputs[0])
                x.inputs[7].default_value=c
                if i['Base Color'].is_linked: L(i['Base Color'].links[0].from_socket,x.inputs[6])
                else: x.inputs[6].default_value=i['Base Color'].default_value
                L(x.outputs[2],i['Base Color'])
            mix(.72,(.006,.006,.007,1)); mix(mud,(.060,.052,.045,1)); mix(roof,(.55,.58,.62,1))
            rg=ma('MAXIMUM',ma('MULTIPLY',mud,.85),roof); r0=i['Roughness'].links[0].from_socket if i['Roughness'].is_linked else i['Roughness'].default_value; L(ma('MAXIMUM',rg,r0),i['Roughness'])
            if '漆' in m.name:
                L(ma('SUBTRACT',1,rg,True),i['Coat Weight']); i['Coat Roughness'].default_value=.07
    print('PR lincoln',sorted(done))

import numpy as np
def at_car(x,y,z): return tuple(MW@Vector((x,y,z)))
u=O['雨布05']; car=O['车05']; MW=Matrix.Translation((-3.2,14.9,-.01))@Matrix.Rotation(-.454,4,'Z'); u.matrix_world=MW
G=np.load(os.path.join(ASSET,'grid.npz')); NX,NY,F0=(int(x) for x in G['n']); E,Y0C=float(G['e']),float(G['y0']); P0=G['P0'].astype(np.float32)
def mesh(name,V,F,mats,smooth=True):
    me=bpy.data.meshes.new(name); me.from_pydata([],[],[]); V=np.asarray(V,np.float32); F=np.asarray(F,np.int32); k=F.shape[1]
    me.vertices.add(len(V)); me.vertices.foreach_set('co',V.ravel()); me.loops.add(F.size); me.loops.foreach_set('vertex_index',F.ravel()); me.polygons.add(len(F)); me.polygons.foreach_set('loop_start',np.arange(0,F.size,k,dtype=np.int32)); me.update(calc_edges=True); me.validate()
    if smooth: me.polygons.foreach_set('use_smooth',np.ones(len(F),bool))
    for m in mats: me.materials.append(m)
    o=bpy.data.objects.new(name,me); S.collection.objects.link(o); return o
I,J=np.meshgrid(np.arange(NX-1),np.arange(NY-1),indexing='ij'); q=(I*NY+J).ravel()
tarp=mesh('hero_tarp',P0.reshape(-1,3),np.stack([q,q+NY,q+NY+1,q+1],1),[u.data.materials[0].copy()]); tarp.matrix_world=MW
uv=tarp.data.uv_layers.new(name='cloth'); li=np.empty(len(tarp.data.loops),np.int32); tarp.data.loops.foreach_get('vertex_index',li); uv.data.foreach_set('uv',np.stack([(li//NY)*E*.2,(li%NY)*E*.2],1).astype(np.float32).ravel())
import tempfile,struct,atexit,shutil
SIM=np.load(os.path.join(ASSET,'tarp.npz'))['a'].cumsum(0,dtype=np.int32)*np.float32(.0002)
TMP=tempfile.mkdtemp(prefix='0651_'); atexit.register(shutil.rmtree,TMP,True); PC2=os.path.join(TMP,'tarp.pc2')
with open(PC2,'wb') as f_: f_.write(b'POINTCACHE2\0'+struct.pack('<iiffi',1,NX*NY,0.,1.,len(SIM))); f_.write(SIM.astype('<f4').tobytes())
m=tarp.modifiers.new('wind','MESH_CACHE'); m.cache_format='PC2'; m.filepath=PC2; m.time_mode='FRAME'; m.play_mode='SCENE'; m.frame_start=(F0+1)*.5; m.frame_scale=.5; m.interpolation='LINEAR'; m.forward_axis='POS_Y'; m.up_axis='POS_Z'
rows=np.array([int(np.argmin(np.abs(P0[i,:,1]+1.27)+(P0[i,:,2]<.02)*.3)) for i in range(NX)]); near=np.abs(np.arange(NY)[None]-rows[:,None])*E
a_=tarp.data.attributes.new('pinch','FLOAT','POINT'); a_.data.foreach_set('value',np.exp(-near/.11).astype(np.float32).ravel())
m=tarp.modifiers.new('fine','SUBSURF'); m.render_levels=2; m.levels=1

import bmesh
b=bmesh.new(); b.from_mesh(u.data); b.verts.ensure_lookup_table(); bmesh.ops.delete(b,geom=[v for v in b.verts if v.co.y<-.12],context='VERTS'); u.data=u.data.copy(); b.to_mesh(u.data); b.free()
car.hide_render=True; O['绳子砖头05'].hide_render=True
pz=np.load(os.path.join(ASSET,'paint.npz')); PV,PF=pz['V'],pz['F']; panel=mesh('hero_paint',PV,PF[:,::-1],[bpy.data.materials['urus_orange']]); panel.matrix_world=MW; panel.data.normals_split_custom_set_from_vertices(pz['N'].astype(np.float32))
def nodes(m):
    nt=m.node_tree; n=nt.nodes; L=nt.links.new; out=next(x for x in n if x.type=='OUTPUT_MATERIAL' and x.is_active_output)
    def nd(t,**kw):
        x=n.new(t)
        for k,v in kw.items():
            if k in x.inputs: x.inputs[k].default_value=v
            else: setattr(x,k,v)
        return x
    def ma(op,a,b,clamp=False):
        x=n.new('ShaderNodeMath'); x.operation=op; x.use_clamp=clamp
        for i,v in enumerate((a,b)):
            if isinstance(v,(int,float)): x.inputs[i].default_value=v
            else: L(v,x.inputs[i])
        return x.outputs[0]
    return nt,n,L,out,nd,ma
def droplets(nd,ma,L,vec,scale,cover):
    """render script"""
    v=nd('ShaderNodeTexVoronoi',Scale=scale,Randomness=.9); L(vec,v.inputs['Vector']); r=nd('ShaderNodeSeparateColor'); L(v.outputs['Color'],r.inputs[0])
    rad=ma('MULTIPLY',ma('ADD',r.outputs[0],.25),.36); d=ma('DIVIDE',v.outputs['Distance'],rad); h=ma('SUBTRACT',1,ma('MULTIPLY',d,d),True); h=ma('POWER',h,.5); return ma('MULTIPLY',h,ma('LESS_THAN',r.outputs[1],cover))
def wet_tarp(m,cloth=False):
    """render script"""
    nt,n,L,out,nd,ma=nodes(m); b=next((x for x in n if x.type=='BSDF_PRINCIPLED'),None)
    if not b: return
    tc=nd('ShaderNodeTexCoord'); o=tc.outputs['Object']; i=b.inputs
    if cloth:
        mp=nd('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(5,5,5); L(tc.outputs['UV'],mp.inputs[0]); o=mp.outputs[0]
    big=nd('ShaderNodeTexNoise',Scale=1.5,Detail=2.5,Roughness=.45,Distortion=.5); L(o,big.inputs['Vector']); cr=ma('POWER',ma('SUBTRACT',1,ma('MULTIPLY',ma('ABSOLUTE',ma('SUBTRACT',big.outputs['Fac'],.5),0),16),True),1.6)
    pat=nd('ShaderNodeTexNoise',Scale=2.6,Detail=1); L(o,pat.inputs['Vector']); patch=ma('MULTIPLY',ma('SUBTRACT',pat.outputs['Fac'],.53,True),7.,True)
    med=nd('ShaderNodeTexNoise',Scale=8,Detail=3,Roughness=.5,Distortion=.4); L(o,med.inputs['Vector']); crum=ma('MULTIPLY',ma('POWER',ma('SUBTRACT',1,ma('MULTIPLY',ma('ABSOLUTE',ma('SUBTRACT',med.outputs['Fac'],.5),0),9),True),2.),patch)
    xy=nd('ShaderNodeSeparateXYZ'); L(o,xy.inputs[0]); fold=None
    for ax,step,off in ((0,.61,.11),(1,.53,.07)):
        d=ma('ABSOLUTE',ma('SUBTRACT',ma('FRACT',ma('ADD',ma('DIVIDE',ma('ADD',xy.outputs[ax],ma('MULTIPLY',big.outputs['Fac'],.035)),step),off),0),.5),0); d=ma('POWER',ma('SUBTRACT',1,ma('MULTIPLY',d,step/.011),True),1.5); fold=d if fold is None else ma('MAXIMUM',fold,d)
    w1=nd('ShaderNodeTexWave',Scale=52); w1.bands_direction='X'; L(o,w1.inputs['Vector']); w2=nd('ShaderNodeTexWave',Scale=52); w2.bands_direction='Y'; L(o,w2.inputs['Vector']); wv=ma('MAXIMUM',w1.outputs['Fac'],w2.outputs['Fac'])
    dr=ma('MAXIMUM',droplets(nd,ma,L,o,85,.55),ma('MULTIPLY',droplets(nd,ma,L,o,230,.5),.4))
    old=i['Normal'].links[0].from_socket if i['Normal'].is_linked else None; last=old
    pin=nd('ShaderNodeAttribute'); pin.attribute_name='pinch'; pin=pin.outputs['Fac']; pm=nd('ShaderNodeMapping'); pm.inputs['Scale'].default_value=(1,.10,1); L(o,pm.inputs[0]); pl=nd('ShaderNodeTexNoise',Scale=34,Detail=2,Roughness=.5,Distortion=.3); L(pm.outputs[0],pl.inputs['Vector'])
    pleat=ma('SUBTRACT',ma('MULTIPLY',ma('POWER',ma('SUBTRACT',1,ma('MULTIPLY',ma('ABSOLUTE',ma('SUBTRACT',pl.outputs['Fac'],.5),0),7),True),1.4),pin),ma('MULTIPLY',ma('POWER',pin,7.),1.2))
    for h,dist,st in ((pleat,.016,1.),(ma('ADD',ma('MULTIPLY',cr,1.),ma('ADD',ma('MULTIPLY',crum,.35),ma('MULTIPLY',fold,.45))),.011,.8),(wv,.0009,.8),(dr,.0022,1.)):
        bp=nd('ShaderNodeBump',Strength=st,Distance=dist); L(h,bp.inputs['Height'])
        if last: L(last,bp.inputs['Normal'])
        last=bp.outputs[0]
    def tint(fac,c):
        x=nd('ShaderNodeMix'); x.data_type='RGBA'; L(fac,x.inputs[0]); x.inputs[7].default_value=c
        if i['Base Color'].is_linked: L(i['Base Color'].links[0].from_socket,x.inputs[6])
        else: x.inputs[6].default_value=i['Base Color'].default_value
        L(x.outputs[2],i['Base Color'])
    g1=nd('ShaderNodeTexWave',Scale=9.5); g1.bands_direction='X'; L(o,g1.inputs['Vector']); g2=nd('ShaderNodeTexWave',Scale=9.5); g2.bands_direction='Y'; L(o,g2.inputs['Vector']); rip=ma('POWER',ma('MAXIMUM',g1.outputs['Fac'],g2.outputs['Fac']),26)
    fine=nd('ShaderNodeTexNoise',Scale=130,Detail=4,Roughness=.7); L(o,fine.inputs['Vector']); worn=ma('MULTIPLY',ma('MAXIMUM',ma('POWER',cr,5.),ma('MULTIPLY',fold,.9)),ma('MULTIPLY',ma('SUBTRACT',fine.outputs['Fac'],.36,True),3.4),True)
    tint(ma('MULTIPLY',ma('ADD',ma('MULTIPLY',rip,.5),ma('MULTIPLY',wv,.35)),.35,True),(.10,.14,.125,1)); tint(ma('MULTIPLY',worn,.75),(.46,.49,.47,1))
    L(last,i['Normal']); i['Coat Weight'].default_value=.35; i['Coat Roughness'].default_value=.16; L(last,i['Coat Normal'])
    tr=nd('ShaderNodeBsdfTranslucent'); L(last,tr.inputs['Normal'])
    if i['Base Color'].is_linked:
        hs=nd('ShaderNodeHueSaturation',Saturation=1.25,Value=1.5); L(i['Base Color'].links[0].from_socket,hs.inputs['Color']); L(hs.outputs[0],tr.inputs[0])
    else: tr.inputs[0].default_value=i['Base Color'].default_value
    mx=nd('ShaderNodeMixShader'); mx.inputs[0].default_value=.30; src=out.inputs['Surface'].links[0].from_socket; L(src,mx.inputs[1]); L(tr.outputs[0],mx.inputs[2]); L(mx.outputs[0],out.inputs['Surface'])
def paint(m):
    """render script"""
    nt,n,L,out,nd,ma=nodes(m); b=n['Principled BSDF']; i=b.inputs; tc=nd('ShaderNodeTexCoord'); o=tc.outputs['Object']
    lw=nd('ShaderNodeLayerWeight'); lw.inputs[0].default_value=.35; mx=nd('ShaderNodeMix'); mx.data_type='RGBA'; L(lw.outputs['Facing'],mx.inputs[0]); mx.inputs[6].default_value=(.80,.165,.018,1); mx.inputs[7].default_value=(.54,.070,.010,1)
    gr=nd('ShaderNodeTexNoise',Scale=6,Detail=8,Roughness=.7); L(o,gr.inputs['Vector']); sp=nd('ShaderNodeSeparateXYZ'); L(o,sp.inputs[0]); low=ma('MULTIPLY',ma('SUBTRACT',.75,sp.outputs[2],True),ma('MULTIPLY',gr.outputs['Fac'],1.5),True)
    dm=nd('ShaderNodeMix'); dm.data_type='RGBA'; L(low,dm.inputs[0]); L(mx.outputs[2],dm.inputs[6]); dm.inputs[7].default_value=(.045,.036,.028,1);
    ds=nd('ShaderNodeTexNoise',Scale=750,Detail=3,Roughness=.8); L(o,ds.inputs['Vector']); d2=nd('ShaderNodeTexNoise',Scale=7,Detail=4); L(o,d2.inputs['Vector']); dust=ma('MULTIPLY',ma('MULTIPLY',ma('SUBTRACT',ds.outputs['Fac'],.50,True),4.,True),ma('MULTIPLY',ma('SUBTRACT',d2.outputs['Fac'],.38,True),2.2,True))
    scr=None
    for ang,per,off in ((.35,.31,.2),(-.9,.43,.6),(1.25,.37,.05)):
        mp=nd('ShaderNodeMapping'); mp.inputs['Rotation'].default_value=(0,0,ang); L(o,mp.inputs[0]); q=nd('ShaderNodeSeparateXYZ'); L(mp.outputs[0],q.inputs[0]); wn=nd('ShaderNodeTexNoise',Scale=2.2,Detail=1); L(o,wn.inputs['Vector']); k=ma('ABSOLUTE',ma('SUBTRACT',ma('FRACT',ma('ADD',ma('DIVIDE',ma('ADD',q.outputs[0],ma('MULTIPLY',wn.outputs['Fac'],.09)),per),off),0),.5),0)
        gm=nd('ShaderNodeTexNoise',Scale=6+off*5,Detail=2); L(o,gm.inputs['Vector']); k=ma('MULTIPLY',ma('SUBTRACT',1,ma('MULTIPLY',k,per/.0005),True),ma('MULTIPLY',ma('SUBTRACT',gm.outputs['Fac'],.54,True),14.,True)); scr=k if scr is None else ma('MAXIMUM',scr,k)
    d3=nd('ShaderNodeMix'); d3.data_type='RGBA'; L(ma('ADD',ma('MULTIPLY',dust,.30),ma('MULTIPLY',scr,.45),True),d3.inputs[0]); L(dm.outputs[2],d3.inputs[6]); d3.inputs[7].default_value=(.42,.38,.34,1); L(d3.outputs[2],i['Base Color'])
    i['Metallic'].default_value=.35; L(ma('ADD',.30,ma('MULTIPLY',low,.45)),i['Roughness']); i['Coat Weight'].default_value=1; L(ma('ADD',.05,ma('MULTIPLY',dust,.22)),i['Coat Roughness'])
    fl=nd('ShaderNodeTexNoise',Scale=1400,Detail=1); L(o,fl.inputs['Vector']); f=nd('ShaderNodeBump',Strength=.10,Distance=.0004); L(fl.outputs['Fac'],f.inputs['Height']); L(f.outputs[0],i['Normal'])
    dr=ma('MAXIMUM',droplets(nd,ma,L,o,70,.65),ma('MULTIPLY',droplets(nd,ma,L,o,190,.6),.45)); d=nd('ShaderNodeBump',Strength=1.,Distance=.0026); L(ma('SUBTRACT',dr,ma('MULTIPLY',scr,.12)),d.inputs['Height']); L(d.outputs[0],i['Coat Normal'])
wet_tarp(tarp.data.materials[0],True)
paint(bpy.data.materials['urus_orange']); lincoln()

def curve(name,pts,r,mat,mw=MW):
    c=bpy.data.curves.new(name,'CURVE'); c.dimensions='3D'; c.bevel_depth=r; c.bevel_resolution=3; sp=c.splines.new('POLY'); sp.points.add(len(pts)-1)
    for p,x in zip(sp.points,pts): p.co=(*x,1)
    c.materials.append(mat); o=bpy.data.objects.new(name,c); S.collection.objects.link(o); o.matrix_world=mw; return o
rope=U.mat('hero_rope',(.20,.15,.055),.85); nt,n_,L_,out_,nd_,ma_=nodes(rope); tc=nd_('ShaderNodeTexCoord'); mp=nd_('ShaderNodeMapping'); mp.inputs['Rotation'].default_value=(.0,.6,.6); L_(tc.outputs['Object'],mp.inputs[0]); wv=nd_('ShaderNodeTexWave',Scale=55); L_(mp.outputs[0],wv.inputs['Vector']); bp=nd_('ShaderNodeBump',Strength=1.,Distance=.003); L_(wv.outputs['Fac'],bp.inputs['Height']); L_(bp.outputs[0],n_['Principled BSDF'].inputs['Normal'])
sm=lambda a:np.convolve(np.pad(a,4,mode='edge'),np.ones(9)/9,'valid')
RP=np.array([P0[i,rows[i]] for i in range(12,NX-12)]); RP=np.stack([sm(RP[:,0]),sm(RP[:,1]),sm(RP[:,2])],1)
curve('hero_rope',[Vector(p)+Vector((0,0,.003)) for p in RP],.0045,rope)
snow=U.mat('hero_snow',(.80,.84,.90),.7); snow.node_tree.nodes['Principled BSDF'].inputs['Subsurface Weight'].default_value=.35; snow.node_tree.nodes['Principled BSDF'].inputs['Subsurface Radius'].default_value=(.01,.012,.016)
water=U.mat('hero_water',(1,1,1),0.); water.node_tree.nodes['Principled BSDF'].inputs['Transmission Weight'].default_value=1; water.node_tree.nodes['Principled BSDF'].inputs['IOR'].default_value=1.333
steel=U.mat('hero_steel',(.30,.29,.27),.42,1.)
def ride(name,uvs,sizes,seeds,make,mat,squash):
    """render script"""
    me=bpy.data.meshes.new(name); me.from_pydata([(0,0,0)]*len(uvs),[],[]); o=bpy.data.objects.new(name,me); S.collection.objects.link(o); o.matrix_world=MW
    a=me.attributes.new('at','FLOAT_VECTOR','POINT'); a.data.foreach_set('vector',np.array([(x*.2,y*.2,0) for x,y in uvs],np.float32).ravel())
    a=me.attributes.new('sz','FLOAT','POINT'); a.data.foreach_set('value',np.array(sizes,np.float32))
    g=bpy.data.node_groups.new(name,'GeometryNodeTree'); g.interface.new_socket('Geometry',in_out='INPUT',socket_type='NodeSocketGeometry'); g.interface.new_socket('Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry'); n=g.nodes; L=g.links.new
    gi,go=n.new('NodeGroupInput'),n.new('NodeGroupOutput'); oi=n.new('GeometryNodeObjectInfo'); oi.inputs[0].default_value=tarp; oi.transform_space='ORIGINAL'
    def at(nm,ty): q=n.new('GeometryNodeInputNamedAttribute'); q.data_type=ty; q.inputs[0].default_value=nm; return next(x for x in q.outputs if x.enabled and x.name=='Attribute')
    def surf(val):
        q=n.new('GeometryNodeSampleUVSurface'); q.data_type='FLOAT_VECTOR'; L(oi.outputs['Geometry'],q.inputs['Mesh']); L(val,q.inputs['Value']); L(at('cloth','FLOAT_VECTOR'),q.inputs['UV Map' if 'UV Map' in q.inputs else 'Source UV Map']); L(at('at','FLOAT_VECTOR'),q.inputs['Sample UV']); return next(x for x in q.outputs if x.enabled and x.name=='Value')
    ps=surf(n.new('GeometryNodeInputPosition').outputs[0]); nm=surf(n.new('GeometryNodeInputNormal').outputs[0])
    sp=n.new('GeometryNodeSetPosition'); L(gi.outputs[0],sp.inputs['Geometry']); L(ps,sp.inputs['Position']); al=n.new('FunctionNodeAlignRotationToVector'); al.axis='Z'; L(nm,al.inputs['Vector'])
    shp=make(n,L); st=n.new('GeometryNodeSetMaterial'); L(shp,st.inputs[0]); st.inputs['Material'].default_value=mat
    ip=n.new('GeometryNodeInstanceOnPoints'); L(sp.outputs[0],ip.inputs['Points']); L(st.outputs[0],ip.inputs['Instance']); L(al.outputs[0],ip.inputs['Rotation'])
    cs=n.new('ShaderNodeCombineXYZ'); r=n.new('FunctionNodeRandomValue'); rr=[x for x in r.inputs if x.enabled]; rr[0].default_value=.75; rr[1].default_value=1.3; mu=n.new('ShaderNodeMath'); mu.operation='MULTIPLY'; L(at('sz','FLOAT'),mu.inputs[0]); L(next(x for x in r.outputs if x.enabled),mu.inputs[1]); m2=n.new('ShaderNodeMath'); m2.operation='MULTIPLY'; m2.inputs[1].default_value=squash; L(at('sz','FLOAT'),m2.inputs[0])
    L(at('sz','FLOAT'),cs.inputs[0]); L(mu.outputs[0],cs.inputs[1]); L(m2.outputs[0],cs.inputs[2]); L(cs.outputs[0],ip.inputs['Scale']); L(ip.outputs[0],go.inputs[0]); o.modifiers.new(name,'NODES').node_group=g; return o
def lump(n,L):
    i=n.new('GeometryNodeMeshIcoSphere'); i.inputs['Radius'].default_value=1; i.inputs['Subdivisions'].default_value=3; nz=n.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value=1.7; nz.inputs['Detail'].default_value=4; sb=n.new('ShaderNodeMath'); sb.operation='SUBTRACT'; sb.inputs[1].default_value=.5; L(nz.outputs[0],sb.inputs[0]); mv=n.new('ShaderNodeVectorMath'); mv.operation='SCALE'; L(n.new('GeometryNodeInputNormal').outputs[0],mv.inputs[0]); mm=n.new('ShaderNodeMath'); mm.operation='MULTIPLY'; mm.inputs[1].default_value=1.5; L(sb.outputs[0],mm.inputs[0]); L(mm.outputs[0],mv.inputs['Scale']); sp=n.new('GeometryNodeSetPosition'); L(i.outputs[0],sp.inputs['Geometry']); L(mv.outputs[0],sp.inputs['Offset']); return sp.outputs[0]
def bead(n,L): i=n.new('GeometryNodeMeshIcoSphere'); i.inputs['Radius'].default_value=1; i.inputs['Subdivisions'].default_value=3; return i.outputs[0]
def ring(n,L):
    a,b=n.new('GeometryNodeCurvePrimitiveCircle'),n.new('GeometryNodeCurvePrimitiveCircle'); a.inputs['Radius'].default_value=1; a.inputs['Resolution'].default_value=24; b.inputs['Radius'].default_value=.28; b.inputs['Resolution'].default_value=10; c=n.new('GeometryNodeCurveToMesh'); L(a.outputs[0],c.inputs[0]); L(b.outputs[0],c.inputs[1]); return c.outputs[0]
R=np.random.RandomState(651); WX,WY=(NX-1)*E,(NY-1)*E
def nz2(x,y): return noise.noise(Vector((x*2.3,y*2.3,4.4)))+.5*noise.noise(Vector((x*7.1,y*7.1,1.4)))
gn=np.cross(np.gradient(P0,axis=0),np.gradient(P0,axis=1)); gn/=np.linalg.norm(gn,axis=2,keepdims=True)+1e-9
def blur(a,k):
    for _ in range(k): q=np.pad(a,((1,1),(1,1))+((0,0),)*(a.ndim-2),mode='edge'); a=(q[:-2,1:-1]+q[2:,1:-1]+q[1:-1,:-2]+q[1:-1,2:]+2*q[1:-1,1:-1])/6
    return a
P32=P0.astype(np.float64); hol=np.clip(((blur(P32,7)-P32)*gn).sum(2)/.012,-1,1)
lie=np.clip((blur(gn[:,:,2],2)-.70)/.22,0,1); lee=0*np.clip(-gn[:,:,0]*.5+.1,0,.35); lie=lie*lie*(3-2*lie)
keep=np.clip(lie*(.62+.55*hol)+lee-.02,0,1.2)*(P0[:,:,2]>.12)*(P0[:,:,0]<.75)*(P0[:,:,1]<-.75)
def snow_layer():
    o=mesh('hero_snow',P0.reshape(-1,3),np.stack([q,q+NY,q+NY+1,q+1],1),[snow]); o.matrix_world=MW
    ul=o.data.uv_layers.new(name='cloth'); ul.data.foreach_set('uv',np.stack([(li//NY)*E*.2,(li%NY)*E*.2],1).astype(np.float32).ravel())
    for nm,a in (('keep',keep),('hol',hol)): x=o.data.attributes.new(nm,'FLOAT','POINT'); x.data.foreach_set('value',a.astype(np.float32).ravel())
    x=o.data.attributes.new('cl','FLOAT_VECTOR','POINT'); I2,J2=np.meshgrid(np.arange(NX)*E,np.arange(NY)*E,indexing='ij'); x.data.foreach_set('vector',np.stack([I2,J2,I2*0],2).astype(np.float32).ravel())
    m=o.modifiers.new('wind','MESH_CACHE')
    for a in ('cache_format','filepath','time_mode','play_mode','frame_start','frame_scale','interpolation','forward_axis','up_axis'): setattr(m,a,getattr(tarp.modifiers['wind'],a))
    g=bpy.data.node_groups.new('snow_layer','GeometryNodeTree'); g.interface.new_socket('Geometry',in_out='INPUT',socket_type='NodeSocketGeometry'); g.interface.new_socket('Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry'); n=g.nodes; L=g.links.new; gi,go=n.new('NodeGroupInput'),n.new('NodeGroupOutput'); shed=n.new('ShaderNodeValue')
    def at(nm,ty='FLOAT'): a=n.new('GeometryNodeInputNamedAttribute'); a.data_type=ty; a.inputs[0].default_value=nm; return next(x for x in a.outputs if x.enabled and x.name=='Attribute')
    def ma(op,a,b=0.,clamp=False):
        x=n.new('ShaderNodeMath'); x.operation=op; x.use_clamp=clamp
        for i,v in enumerate((a,b)):
            if isinstance(v,(int,float)): x.inputs[i].default_value=v
            else: L(v,x.inputs[i])
        return x.outputs[0]
    def nz(sc,det,ro=.6,di=0.): x=n.new('ShaderNodeTexNoise'); L(at('cl','FLOAT_VECTOR'),x.inputs['Vector']); x.inputs['Scale'].default_value=sc; x.inputs['Detail'].default_value=det; x.inputs['Roughness'].default_value=ro; x.inputs['Distortion'].default_value=di; return ma('SUBTRACT',x.outputs[0],.5)
    dl=n.new('GeometryNodeDeleteGeometry'); dl.domain='FACE'; L(gi.outputs[0],dl.inputs[0]); L(ma('LESS_THAN',at('keep'),.04),dl.inputs[1])
    sb=n.new('GeometryNodeSubdivisionSurface'); L(dl.outputs[0],sb.inputs[0]); sb.inputs['Level'].default_value=3
    big,mid,sml=nz(3.2,3,.6,.8),nz(17,4,.65,.5),nz(85,5,.75)
    f=ma('ADD',at('keep'),ma('ADD',ma('MULTIPLY',big,1.5),ma('ADD',ma('MULTIPLY',mid,.75),ma('MULTIPLY',sml,.55)))); f=ma('SUBTRACT',f,ma('ADD',.40,shed.outputs[0]))
    th=ma('ADD',ma('MULTIPLY',ma('POWER',ma('MULTIPLY',f,1.8,True),.55),.026),ma('MULTIPLY',ma('MULTIPLY',f,2.5,True),ma('ADD',ma('MULTIPLY',mid,.016),ma('MULTIPLY',sml,.009))))
    sv=n.new('ShaderNodeVectorMath'); sv.operation='SCALE'; L(n.new('GeometryNodeInputNormal').outputs[0],sv.inputs[0]); L(ma('SUBTRACT',th,.0008),sv.inputs['Scale'])
    d2=n.new('GeometryNodeDeleteGeometry'); d2.domain='FACE'; cp=n.new('GeometryNodeStoreNamedAttribute'); cp.data_type='FLOAT'; cp.domain='POINT'; L(sb.outputs[0],cp.inputs['Geometry']); cp.inputs['Name'].default_value='f'; L(f,next(x for x in cp.inputs if x.enabled and x.name=='Value'))
    sp=n.new('GeometryNodeSetPosition'); L(cp.outputs[0],sp.inputs['Geometry']); L(sv.outputs[0],sp.inputs['Offset']); L(sp.outputs[0],d2.inputs[0]); L(ma('LESS_THAN',at('f'),-.01),d2.inputs[1])
    ss=n.new('GeometryNodeSetShadeSmooth'); L(d2.outputs[0],ss.inputs[0]); L(ss.outputs[0],go.inputs[0]); m=o.modifiers.new('snow','NODES'); m.node_group=g
    for t,v in ((0,0.),(9.45,0.),(9.75,.22),(10.4,.34),(16,.36)): shed.outputs[0].default_value=v; shed.outputs[0].keyframe_insert('default_value',frame=fr(t))
    return o
nt,n_,L_,out_,nd_,ma_=nodes(snow); sb_=n_['Principled BSDF'].inputs; tc=nd_('ShaderNodeTexCoord'); vo=nd_('ShaderNodeTexVoronoi',Scale=170); L_(tc.outputs['UV'],vo.inputs['Vector']); vo.inputs['Scale'].default_value=3600
no=nd_('ShaderNodeTexNoise',Scale=900,Detail=5,Roughness=.75); L_(tc.outputs['UV'],no.inputs['Vector']); bp=nd_('ShaderNodeBump',Strength=1.,Distance=.0012); L_(ma_('ADD',vo.outputs['Distance'],no.outputs['Fac']),bp.inputs['Height']); L_(bp.outputs[0],sb_['Normal'])
se=nd_('ShaderNodeSeparateColor'); L_(vo.outputs['Color'],se.inputs[0]); L_(ma_('SUBTRACT',.75,ma_('MULTIPLY',ma_('GREATER_THAN',se.outputs[0],.965),.6)),sb_['Roughness'])
snow_layer()
k=7000; ride('hero_beads',list(zip(R.uniform(.35,3.2,k),R.uniform(.12,2.4,k))),.0009+.0030*R.rand(k)**5,0,bead,water,.55)
hem=[(x,.05) for x in np.arange(.06,WX,.45)]+[(.05,y) for y in np.arange(.30,WY,.45)]+[(WX-.05,y) for y in np.arange(.30,WY,.45)]; ride('hero_eyelets',hem,[.0105]*len(hem),0,ring,steel,.6)

PF=PF[:,::-1]; fn=np.cross(PV[PF[:,1]]-PV[PF[:,0]],PV[PF[:,2]]-PV[PF[:,0]]); ar=np.linalg.norm(fn,axis=1); c=PV[PF].mean(1); pr=ar*(c[:,2]>.5)*(c[:,0]<.3); idx=R.choice(len(PF),9000,p=pr/pr.sum()); w=R.dirichlet((1,1,1),9000); pts=(PV[PF[idx]]*w[:,:,None]).sum(1); nr=fn[idx]/ar[idx][:,None]
def scatter(name,pts,nr,size,make,mat,squash):
    me=bpy.data.meshes.new(name); me.from_pydata(pts.tolist(),[],[]); o=bpy.data.objects.new(name,me); S.collection.objects.link(o); o.matrix_world=MW
    a=me.attributes.new('nr','FLOAT_VECTOR','POINT'); a.data.foreach_set('vector',nr.astype(np.float32).ravel()); a=me.attributes.new('sz','FLOAT_VECTOR','POINT'); a.data.foreach_set('vector',np.stack([size,size*R.uniform(.8,1.3,len(size)),size*squash],1).astype(np.float32).ravel())
    g=bpy.data.node_groups.new(name,'GeometryNodeTree'); g.interface.new_socket('Geometry',in_out='INPUT',socket_type='NodeSocketGeometry'); g.interface.new_socket('Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry'); n=g.nodes; L=g.links.new; gi,go=n.new('NodeGroupInput'),n.new('NodeGroupOutput')
    def at(nm): q=n.new('GeometryNodeInputNamedAttribute'); q.data_type='FLOAT_VECTOR'; q.inputs[0].default_value=nm; return next(x for x in q.outputs if x.enabled and x.name=='Attribute')
    al=n.new('FunctionNodeAlignRotationToVector'); al.axis='Z'; L(at('nr'),al.inputs['Vector']); st=n.new('GeometryNodeSetMaterial'); L(make(n,L),st.inputs[0]); st.inputs['Material'].default_value=mat; ip=n.new('GeometryNodeInstanceOnPoints'); L(gi.outputs[0],ip.inputs['Points']); L(st.outputs[0],ip.inputs['Instance']); L(al.outputs[0],ip.inputs['Rotation']); L(at('sz'),ip.inputs['Scale']); L(ip.outputs[0],go.inputs[0]); o.modifiers.new(name,'NODES').node_group=g
scatter('paint_beads',pts[:7600],nr[:7600],.0011+.0046*R.rand(7600)**4,bead,water,.5)

def berms():
    seen=[]; bpy.context.view_layer.update()
    for o in root.children_recursive:
        if o.type!='MESH' or o.hide_render: continue
        B=np.array([o.matrix_world@Vector(c) for c in o.bound_box]); a,b=B.min(0),B.max(0); d=b-a
        if a[2]<.08 and .5<d[2]<.95 and .5<d[1]<.95 and d[0]<.45 and not any(np.hypot(*(p-(a+b)[:2]/2))<.3 for p in seen): seen.append((a+b)[:2]/2)
    nx,ny=60,96; X,Y=np.meshgrid(np.linspace(-.42,.42,nx),np.linspace(-.66,.66,ny),indexing='ij'); I3,J3=np.meshgrid(np.arange(nx-1),np.arange(ny-1),indexing='ij'); k=(I3*ny+J3).ravel(); Fb=np.stack([k,k+ny,k+ny+1,k+1],1); rs=np.random.RandomState(7)
    m=U.mat('hero_slush',(.17,.175,.18),.42); nt,n,L,out,nd,ma=nodes(m); t=nd('ShaderNodeTexNoise',Scale=45,Detail=6,Roughness=.7); L(nd('ShaderNodeNewGeometry').outputs['Position'],t.inputs['Vector']); bp=nd('ShaderNodeBump',Strength=1.,Distance=.012); L(t.outputs['Fac'],bp.inputs['Height']); L(bp.outputs[0],n['Principled BSDF'].inputs['Normal'])
    for c in seen:
        nz=blur(rs.normal(size=(nx,ny)),2)*2.2+blur(rs.normal(size=(nx,ny)),9)*5; r=np.maximum(np.abs(X)/.135,np.abs(Y)/.19); h=.062*np.exp(-((r-1.35)/.42)**2)*(.75+.5*nz)*np.clip((r-.85)/.3,0,1)-.004
        edge=np.clip(np.minimum(.42-np.abs(X),.66-np.abs(Y))/.12,0,1); h=h*edge-.03*(1-edge)
        o=mesh('hero_berm',np.stack([X+c[0],Y+c[1],h+.012],2).reshape(-1,3),Fb,[m])
    print('PR wheels',[tuple(np.round(c,2)) for c in seen])
berms()

C=at_car
K=[
 (0.0,(-2.20,9.50,1.35),(0,.60,.85),35,(0,3.55,.75)),
 (0.3,(-2.199,9.508,1.35),(0,.60,.85),35,(0,3.55,.75)),
 (1.3,(-2.28,9.75,1.345),(0,1.1,.88),39,(0,3.55,.75)),
 (2.7,(-3.75,11.00,1.24),(-.15,3.9,.86),66,(0,3.55,.75)),
 (4.1,C(-2.15,-3.25,1.08),C(-.62,-2.95,.76),46,C(-1.0,-2.75,.7)),
 (5.4,C(-2.05,-2.95,1.07),C(-.66,-2.45,.80),50,C(-1.0,-2.5,.8)),
 (7.0,C(-1.98,-2.50,1.12),C(-.55,-2.30,.86),52,C(-.95,-2.3,.85)),
 (9.0,C(-1.88,-2.10,1.20),C(-.42,-2.12,.94),54,C(-.9,-2.1,.92)),
 (12.0,C(-1.79,-1.87,1.25),C(-.38,-2.06,.99),54,C(-.75,-2.05,.95)),
 (16.0,C(-1.74,-1.76,1.26),C(-.36,-2.05,1.0),55,C(-.75,-2.05,.95))]
K=[(*k,0) for k in K]

c0=U.camera(K,frames,shake=0,fstop=2.8,seed=11,name='still'); still={}
def tracks(c): return {(p,x.array_index):x for p in ('location','rotation_quaternion') for x in U.curves(c,p)}
def pose(T,f): return Vector([T['location',i].evaluate(f) for i in range(3)]),__import__('mathutils').Quaternion([T['rotation_quaternion',i].evaluate(f) for i in range(4)])
T0_=tracks(c0); still={f:pose(T0_,f) for f in range(0,61)}
bpy.data.objects.remove(c0); cam=U.camera(K,frames,shake=.35,fstop=2.8,seed=11); T1_=tracks(cam)
moved={f:pose(T1_,f) for f in still}
for f,(l0,q0) in still.items():
    e=U.smooth((f-1)/59); l1,q1=moved[f]; cam.location=l0.lerp(l1,e); q_=q0.slerp(q1,e); q_=-q_ if q_.dot(q1)<0 else q_; cam.rotation_quaternion=q_; cam.keyframe_insert('location',frame=f); cam.keyframe_insert('rotation_quaternion',frame=f)
cd=cam.data; cd.dof.aperture_ratio=1.33
for t,x in ((0,2.8),(2.8,2.8),(4.1,5.6),(16,6.6)): cd.dof.aperture_fstop=x; cd.dof.keyframe_insert('aperture_fstop',frame=fr(t))

X=((0,0.),(HB,0.),(HB+.4,-.8),(HB+1.0,-1.0),(4.4,-.45),(16,-.35))
for t,x in X: S.view_settings.exposure=x; S.keyframe_insert('view_settings.exposure',frame=fr(t))
for o in bpy.data.collections['灯_院子'].objects:
    e=o.data.energy; U.key(o.data,'energy',[(0,e),(HB+.1,e),(HB+.45,e*.05)])

rim=U.light(at_car(.9,-4.3,1.75),0,ICE,.22,'AREA',at_car(-.8,-2.2,.85),'rim'); U.key(rim.data,'energy',[(0,0),(HB,0),(HB+1.3,85),(16.1,85)])
sp=U.light(at_car(2.6,-.6,1.7),0,(1.,.56,.22),.7,'AREA',at_car(-.6,-1.9,.95),'office_spill'); U.key(sp.data,'energy',[(0,0),(HB,0),(HB+1.3,5),(16.1,5)])

def strip():
    a,b,t=(Vector(at_car(*p)) for p in ((.9,-1.9,2.7),(.9,-3.4,2.1),(-.6,-1.9,.92))); c=(a+b)/2; x=(b-a).normalized(); z=c-t; z=(z-x*z.dot(x)).normalized(); y=z.cross(x)
    d=bpy.data.lights.new('coat_strip','AREA'); d.shape='RECTANGLE'; d.size=(b-a).length; d.size_y=.17; d.color=ICE; o=bpy.data.objects.new('coat_strip',d); S.collection.objects.link(o); o.matrix_world=Matrix.Translation(c)@Matrix((x,y,z)).transposed().to_4x4(); o.visible_camera=False
    d.use_nodes=True; nt=d.node_tree; em=next(x for x in nt.nodes if x.type=='EMISSION'); g=nt.nodes.new('ShaderNodeNewGeometry'); sx=nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(g.outputs['Parametric'],sx.inputs[0]); mr=nt.nodes.new('ShaderNodeMath'); mr.operation='PINGPONG'; mr.inputs[1].default_value=.5; nt.links.new(sx.outputs[0],mr.inputs[0]); mt=nt.nodes.new('ShaderNodeMath'); mt.operation='MULTIPLY'; mt.inputs[1].default_value=3.4; nt.links.new(mr.outputs[0],mt.inputs[0]); nt.links.new(mt.outputs[0],em.inputs['Strength'])
    U.key(d,'energy',[(0,0),(9.2,0),(9.9,26),(16.1,26)])
strip()
edge=U.light((2.6,-3.4,3.3),0,ICE,.35,'AREA',(0,1.2,1.),'edge'); edge.visible_camera=False; U.key(edge.data,'energy',[(0,0),(HB,0),(HB+.5,130),(4.2,130),(5.5,0)])

m=bpy.data.materials.get('地面_雪') or bpy.data.materials['地面']; nt,n,L,out,nd,ma=nodes(m); b=next(x for x in n if x.type=='BSDF_PRINCIPLED'); g=nd('ShaderNodeNewGeometry'); a=nd('ShaderNodeTexNoise',Scale=.9,Detail=6,Roughness=.62); L(g.outputs['Position'],a.inputs['Vector']); sp=nd('ShaderNodeSeparateXYZ'); L(g.outputs['Position'],sp.inputs[0])
tr0=nd('ShaderNodeAttribute'); tr0.attribute_name='雪面'; tr_=nd('ShaderNodeSeparateColor'); L(tr0.outputs['Color'],tr_.inputs[0])
dry=ma('MULTIPLY',ma('LESS_THAN',ma('ABSOLUTE',sp.outputs[0],0),1.9),ma('MULTIPLY',ma('GREATER_THAN',sp.outputs[1],7.),ma('LESS_THAN',sp.outputs[1],15.4))); f=ma('MULTIPLY',ma('MULTIPLY',ma('SUBTRACT',a.outputs['Fac'],.40,True),9.,True),ma('SUBTRACT',.88,ma('MAXIMUM',dry,ma('MAXIMUM',ma('MULTIPLY',tr_.outputs[2],1.2,True),ma('MULTIPLY',tr_.outputs[1],.8,True))),True))
x=nd('ShaderNodeMix'); x.data_type='RGBA'; L(f,x.inputs[0]); L(b.inputs['Base Color'].links[0].from_socket,x.inputs[6]); x.inputs[7].default_value=(.40,.43,.48,1); L(x.outputs[2],b.inputs['Base Color']); L(ma('MAXIMUM',ma('MULTIPLY',f,.6),b.inputs['Roughness'].links[0].from_socket),b.inputs['Roughness'])
for m in bpy.data.materials:
    if m.name.startswith('扫描_redwreck') and m.node_tree:
        nt,n,L,out,nd,ma=nodes(m); b=next((x for x in n if x.type=='BSDF_PRINCIPLED'),None)
        if b and b.inputs['Base Color'].is_linked: h=nd('ShaderNodeHueSaturation',Saturation=.08,Value=.35); L(b.inputs['Base Color'].links[0].from_socket,h.inputs['Color']); L(h.outputs[0],b.inputs['Base Color'])
        elif b: b.inputs['Base Color'].default_value=(.02,.02,.02,1)
look.haze(.0008,box=((-8,-3,-.1),(12,25,6)),color=(.88,.94,1),aniso=.62)

T.narr('废车场的老板 Kessler，认识这辆林肯。',fr(.4),fr(4.0))
T.narr('他专收赃车，每个月交给 Mel 的家族8000美元。',fr(4.3),fr(8.9))
T.note('兰博基尼 Urus\n新车25万美元左右',at_car(-.15,-2.0,1.16),at_car(-.6,-2.05,.99),int(fr(11.8)),int(fr(15.2)),face=cam)
look.wear(1.0,skip=('雨布','urus','地面','hero'),bevel=0)
HEAVY=[m for o in O if o.name.startswith('hero_') or o.name.startswith('paint_') for m in o.modifiers if m.type in('NODES','SUBSURF')]
for m in HEAVY: m.show_viewport=False
S.frame_set(1)
air=prop('night_air')
if air: air.snow(cam,density=170.); H=air.headlights('low',gain=2.2,air=.0036); air.headlights('high',frame=int(fr(HB)))
S.frame_set(1); T.finish(cam)
for m in HEAVY: m.show_viewport=True
