import sys,os; sys.path.insert(0,os.path.abspath(os.path.join(os.path.dirname(__file__),'../../lib')))
from s02 import *; import s02, s02_photos as PH
import numpy as np

S,N=begin('02-06',.6); STREET=set(m.name for m in D.materials); van=load_van(light=3); S.cycles.transparent_max_bounces=32
GOLD=(1,.50,.13)
def key(o,path,kv,index=-1,kind='BEZIER'):
    for f,v in kv:
        if index>=0: getattr(o,path)[index]=v; o.keyframe_insert(path,index=index,frame=f)
        else: setattr(o,path,v); o.keyframe_insert(path,frame=f)
    if kind!='BEZIER':
        for c in curves(o):
            if c.data_path==path:
                for k in c.keyframe_points: k.interpolation=kind
def child(o,loc=(0,0,0)): link(o); o.parent=van; o.location=loc; return o

ROPE=PH.hang(van,N); L0=[a['loc'] for a in ROPE['layout']]

for c_ in('HEARSE','CAR_A'):
    if c_ in D.collections: D.collections[c_].hide_render=True; D.collections[c_].hide_viewport=True

rd=D.objects['road'].data; n=len(rd.vertices); co=np.empty(n*3,np.float32); rd.vertices.foreach_get('co',co); co=co.reshape(-1,3); at={}
for k in('snow','wet','tone'):
    a=np.empty(n,np.float32); rd.attributes[k].data.foreach_get('value',a); at[k]=a
for i in np.nonzero(abs(co[:,0]-5)<7)[0]:
    x,y=float(co[i,0]),float(co[i,1]); p=Vector((x*3.1,y*3.1,0)); e=.045*noise.noise(p)+.03*noise.noise(p*4); d=max(abs(x)-.95,abs(y-.75)-3.05)+e; k=1-ease(-.05,.05,d)
    pud=max(0,min(1,.62+.75*noise.noise(Vector((x*.45,y*.45,3)))))
    at['wet'][i]=(1-k)*max(at['wet'][i],pud); at['snow'][i]=at['snow'][i]*(1-k)-.12*k; at['tone'][i]=lerp(at['tone'][i]*.8,3.0+.5*noise.noise(p*2),k)
for k in at: rd.attributes[k].data.foreach_set('value',at[k])
D.objects['DOOR_SHUT'].hide_render=True; D.objects['DOOR_SHUT'].hide_viewport=True; D.objects['leaf'].hide_render=True
for n in('open','in1','in2'): D.objects[n].hide_render=False; D.objects[n].hide_viewport=False
src=D.objects['DOOR_SHUT']; me=src.data.copy(); dl=link(D.objects.new('door_ajar',me)); dl.location=(-5.6,1.95,0); dl.scale=(1,-1,1)
for i,m in enumerate(me.materials):
    if m and m.name.startswith('sign'): me.materials[i]=D.materials['brownpaint']
bake(dl,'rotation_euler',[math.radians(lerp(6,17,(.30*ease(300,470,f)+.70*ease(498,526,f)))+.8*noise.noise((f/40,3,1))) for f in range(1,N+1)],2)
sp=D.lights.new('door_spill','SPOT'); sp.color=GOLD; sp.spot_size=math.radians(74); sp.spot_blend=.6; sp.shadow_soft_size=.12; so=link(D.objects.new('door_spill',sp)); so.location=(-5.35,2.72,2.05); so.visible_camera=False
so.rotation_euler=(Vector((.2,.9,0))-so.location).to_track_quat('-Z','Y').to_euler(); key(sp,'energy',[(1,500),(300,520),(498,420),(526,1050),(N,1100)])
key(D.lights[D.objects['in1'].data.name],'energy',[(1,520),(498,520),(526,800)])

gm=mat('door_blade',(0,0,0),1,emit=(1,.40,.07),power=9); me=D.meshes.new('blade'); me.from_pydata([(-.5,-1,0),(.5,-1,0),(.5,1,0),(-.5,1,0)],[],[(0,1,2,3)]); me.materials.append(gm); bl=link(D.objects.new('door_blade',me)); bl.location=(-5.42,2.80,1.27); bl.visible_shadow=False
bl.rotation_euler=(0,0,0); dv=V(-.4,-.7,0)-bl.location; bl.rotation_euler=(math.pi/2,0,math.atan2(dv.y,dv.x)+math.pi/2); key(bl,'scale',[(1,(.045,1.05,1)),(496,(.055,1.05,1)),(502,(.06,1.05,1)),(526,(.15,1.05,1)),(N,(.16,1.05,1))])

hm=D.materials.new('halo'); hm.use_nodes=True; t=hm.node_tree; t.nodes.clear(); A=t.nodes.new; L=t.links.new
tc=A('ShaderNodeTexCoord'); gr=A('ShaderNodeTexGradient'); gr.gradient_type='SPHERICAL'; L(tc.outputs['Object'],gr.inputs[0]); pw=A('ShaderNodeMath'); pw.operation='POWER'; L(gr.outputs[1],pw.inputs[0]); pw.inputs[1].default_value=2.6
mu=A('ShaderNodeMath'); mu.operation='MULTIPLY'; L(pw.outputs[0],mu.inputs[0]); em=A('ShaderNodeEmission'); em.inputs[0].default_value=(*GOLD,1); L(mu.outputs[0],em.inputs[1]); tr=A('ShaderNodeBsdfTransparent'); ad=A('ShaderNodeAddShader'); L(em.outputs[0],ad.inputs[0]); L(tr.outputs[0],ad.inputs[1]); ou=A('ShaderNodeOutputMaterial'); L(ad.outputs[0],ou.inputs[0])
for f,v in((1,.25),(300,.35),(486,.30),(526,.60),(N,.65)): mu.inputs[1].default_value=v; mu.inputs[1].keyframe_insert('default_value',frame=f)
me=D.meshes.new('halo'); me.from_pydata([(-1,-1,0),(1,-1,0),(1,1,0),(-1,1,0)],[],[(0,1,2,3)]); me.materials.append(hm); ha=link(D.objects.new('halo',me)); ha.location=(-5.2,2.5,1.75); ha.scale=(2.6,2.6,2.6); ha.rotation_euler=(V(-.4,-.7,1.75)-ha.location).to_track_quat('Z','Y').to_euler(); ha.visible_shadow=False; ha.visible_diffuse=False
snow((4,-12),(16,26,8),N,density=1.1,keepout=(9.1,11.3,-29,-23,2.7))

def lamp(n,kv):
    o=next(o for o in D.collections['V_lights'].objects if o.name.startswith(n)); e=o.data.energy; key(o.data,'energy',[(f,e*v) for f,v in kv]); return o.data
for n in('灯_屏1','灯_屏2'): lamp(n,[(1,1.5),(180,1.35),(300,.6),(400,.22),(N,.10)]).color=(.34,.78,1)
lamp('灯_录音机',[(1,1.6),(N,.6)]); lamp('灯_仪表',[(1,1),(430,.8),(500,.2)])
lamp('灯_桌灯',[(1,.5),(150,.3),(270,0)])
flick=[(1,.30),(196,.28),(198,.05),(201,.26),(214,.24),(216,.02),(222,.18),(225,0)]
lamp('灯_拍拍灯1',flick); lamp('灯_拍拍灯2',[(1,.35),(100,.25),(240,0)])
lamp('灯_挡风玻璃天光',[(1,.8),(300,.55),(470,.25),(N,.2)])
def emis(name,kv):
    m=D.materials.get(name)
    if not m: return
    for n in m.node_tree.nodes:
        s=n.inputs[1] if n.type=='EMISSION' else n.inputs['Emission Strength'] if n.type=='BSDF_PRINCIPLED' else None
        if s is None or s.is_linked: continue
        v0=s.default_value
        for f,v in kv: s.default_value=v0*v; s.keyframe_insert('default_value',frame=f)
emis('拍灯面',flick); emis('灯珠暖',[(1,.2),(270,0)]); emis('仪表',[(1,1),(430,.8),(500,.12)]); emis('屏_蓝',[(1,1),(430,.8),(500,.1)])
for n in('屏1','屏2'): emis(n,[(1,1.1),(300,.7),(400,.3)])
for o in S.objects:
    if o.type=='LIGHT' and o.name.split('.')[0] in('sl','flood','xm','esc_hl','coach','bak','neonl','hl2') : e=o.data.energy; key(o.data,'energy',[(1,e),(330,e*.75),(480,e*.07)])

for n_,kv in(('club',[(1,26),(380,24),(N,22)]),('sl0',[(1,420),(380,300),(480,230),(N,230)])): key(D.objects[n_].data,'energy',kv)
for nm in STREET:
    m=D.materials.get(nm)
    if not m or not m.node_tree or nm in('amberwall','inlamp','floorin','tinceil','brownpaint','frame','pic','cloth'): continue
    t=m.node_tree
    for n in list(t.nodes):
        k=n.inputs['Strength'] if n.type=='EMISSION' else n.inputs['Emission Strength'] if n.type=='BSDF_PRINCIPLED' else None
        if k is None or not(k.is_linked or k.default_value>0): continue
        q=t.nodes.new('ShaderNodeMath'); q.operation='MULTIPLY'; q.inputs[0].default_value=k.default_value
        if k.is_linked: t.links.new(k.links[0].from_socket,q.inputs[0])
        t.links.new(q.outputs[0],k)
        for f,v in(((1,.9),(480,.40)) if nm in('roomwarm','roomwarm2','walllamp') else ((1,.9),(260,.7),(360,.5),(480,.045))): q.inputs[1].default_value=v; q.inputs[1].keyframe_insert('default_value',frame=f)
for n in S.world.node_tree.nodes:
    if n.type=='BACKGROUND' and not n.inputs[1].is_linked:
        e=n.inputs[1].default_value
        for f,v in((1,1),(330,.8),(480,.30)): n.inputs[1].default_value=e*v; n.inputs[1].keyframe_insert('default_value',frame=f)

ch=next(o for o in D.collections['V_chairs'].objects if o.name.startswith('转椅1')); M0=ch.matrix_local.copy(); C=Matrix.Translation((.05,.62,0)); ch.rotation_mode='QUATERNION'
for f in range(1,421,3):
    a=math.radians(13)*math.exp(-f/130)*math.cos(f/34)-math.radians(4); M=C@Matrix.Rotation(a,4,'Z')@C.inverted()@M0; ch.location=M.translation; ch.rotation_quaternion=M.to_quaternion(); ch.keyframe_insert('location',frame=f); ch.keyframe_insert('rotation_quaternion',frame=f)
for k,o in enumerate(o for o in D.collections['V_shelf_stuff'].objects if o.name.startswith('湿袜子')):
    r0=o.rotation_euler.copy()
    for f in range(1,N+1,6): o.rotation_euler=(r0.x,r0.y,r0.z+.10*noise.noise((f/45,k*4,2))); o.keyframe_insert('rotation_euler',frame=f)

AZ,DIST=math.radians(30),.66
_S=[(1,-1.0),(50,0),(374,8.0),(462,9.0),(N,9.06)]
def st(f): s=s02._spline(_S,f); return s-.55*math.sin(2*math.pi*s)/(2*math.pi)*(1 if 0<s<8.6 else 0)
def campos(f):
    s=st(f); a=PH._rope(PH.Y0-PH.STEP*s); d=lerp(DIST,.60,ease(470,N,f))
    return Vector((a.x-d*math.sin(AZ),a.y+d*math.cos(AZ),a.z-lerp(.055,.017,ease(392,462,f)))),s
keys=[]
for f in [*range(1,N,4),N]:
    p,s=campos(f); az=lerp(math.radians(22),AZ,ease(1,60,f))-math.radians(1.2)*ease(430,470,f); el=math.radians(lerp(.5,1.6,ease(400,470,f)))
    d=Vector((math.sin(az)*math.cos(el),-math.cos(az)*math.cos(el),math.sin(el)))
    k=max(0,min(8,int(math.floor(s)))); u=ease(.30,.70,s-k); t=L0[k].lerp(L0[k+1],u)-Vector((0,0,.045)); fo=math.exp(lerp(math.log((t-p).dot(d)),math.log(8),ease(482,508,f))); keys.append((f,V(*p),V(*(p+d)),85,fo))
cam=camera(keys,N,shake=.5,seed=26,clip=(.02,300)); cam.data.dof.aperture_ratio=1.33
key(cam.data.dof,'aperture_fstop',[(1,3.2),(430,3.2),(466,5.6),(508,16),(N,16)])

bk=D.lights.new('key_back','SPOT'); bk.color=(1,.60,.27); bk.spot_size=math.radians(22); bk.spot_blend=.6; bk.shadow_soft_size=.34; bo=child(D.objects.new('key_back',bk),(.48,-2.75,2.075)); bo.visible_camera=False
bo.rotation_euler=(Vector((.15,.9,1.99))-bo.location).to_track_quat('-Z','Y').to_euler(); key(bk,'energy',[(1,1450),(150,1400),(374,900),(460,120),(N,40)])
rk=D.lights.new('key_screen','AREA'); rk.shape='RECTANGLE'; rk.size=.50; rk.size_y=.30; rk.color=(.36,.78,1); ro=child(D.objects.new('key_screen',rk)); ro.visible_camera=False
for f in range(1,N+1,8):
    y=lerp(1.55,.20,ease(60,420,f)); q=Vector((-.62,y,1.93)); ro.location=q; ro.rotation_euler=(Vector((.62,.06,.05))).to_track_quat('-Z','Y').to_euler(); ro.keyframe_insert('location',frame=f); ro.keyframe_insert('rotation_euler',frame=f)
key(rk,'energy',[(1,9.0),(120,8.0),(260,4.6),(374,3.0),(440,.8),(486,.10),(N,.05)])
gl=D.lights.new('gold_in','SPOT'); gl.color=(1,.52,.15); gl.spot_size=math.radians(26); gl.spot_blend=.5; gl.shadow_soft_size=.10; go=child(D.objects.new('gold_in',gl)); e=L0[9]+Vector((0,0,-.01)); go.location=e+Vector((math.sin(math.radians(27))*4,-math.cos(math.radians(27))*4,-.05)); go.visible_camera=False
go.rotation_euler=(e-go.location).to_track_quat('-Z','Y').to_euler(); key(gl,'energy',[(1,0),(280,10),(374,60),(486,45),(526,110),(N,115)])

cc=D.collections.new('只照空夹子'); [cc.objects.link(o) for o in(D.objects['pin_10'],D.objects['spring_10'])]
c9=L0[9]+Vector((0,0,.02)); fw=Vector((math.sin(math.radians(29)),-math.cos(math.radians(29)),0)); rt=Vector((-fw.y,fw.x,0))
for nm,off,sz,col,kv in(('key_pin_rim',fw*.34+rt*.20+Vector((0,0,.10)),.05,(1,.56,.20),[(1,0),(385,0),(455,2.6),(N,3.0)]),('key_pin_rim2',fw*.40-rt*.16+Vector((0,0,.02)),.04,(1,.50,.15),[(1,0),(385,0),(455,1.1),(N,1.4)]),('key_pin_fill',-fw*.40-rt*.34+Vector((0,0,.12)),.20,(.80,.78,.70),[(1,0),(385,0),(455,.40),(486,.32),(N,.26)])):
    l=D.lights.new(nm,'AREA'); l.size=sz; l.color=col; o=child(D.objects.new(nm,l),c9+off); o.rotation_euler=(-off).to_track_quat('-Z','Y').to_euler(); o.visible_camera=False; o.light_linking.receiver_collection=cc; key(l,'energy',kv)

r=random.Random(66); dm=D.materials.new('dust_mote'); dm.use_nodes=True; t=dm.node_tree; t.nodes.clear(); A=t.nodes.new; em=A('ShaderNodeEmission'); em.inputs[0].default_value=(1,.72,.42,1); tr=A('ShaderNodeBsdfTransparent'); ad=A('ShaderNodeAddShader'); ou=A('ShaderNodeOutputMaterial'); t.links.new(em.outputs[0],ad.inputs[0]); t.links.new(tr.outputs[0],ad.inputs[1]); t.links.new(ad.outputs[0],ou.inputs[0])
for f,v in((1,.55),(374,.45),(480,.22),(N,.25)): em.inputs[1].default_value=v; em.inputs[1].keyframe_insert('default_value',frame=f)
for k in range(4):
    vs=[];fs=[]
    for _ in range(170):
        u=r.random(); y=2.1-2.6*u; p=Vector((PH._rope(max(-.4,min(2.2,y))).x+r.uniform(-.40,.22),y,r.uniform(1.86,2.16))); s=r.uniform(.00010,.00032)*(2 if r.random()<.06 else 1); n=len(vs); D3=[Vector([r.uniform(-1,1) for _ in range(3)])*s for _ in range(4)]; vs+=[p+q for q in D3]; fs+=[(n,n+1,n+2),(n,n+2,n+3),(n,n+3,n+1),(n+1,n+3,n+2)]
    me=D.meshes.new('dust'); me.from_pydata(vs,[],fs); me.materials.append(dm); o=child(D.objects.new(f'dust_{k}',me)); o.visible_shadow=False; o.visible_diffuse=False; o.visible_glossy=False
    for f in range(1,N+13,12): o.location=(.05*noise.noise((f/210,k*3,1)),.07*noise.noise((f/240,k*3,5)),-.012*f/N*(k-1)+.03*noise.noise((f/180,k*3,8))); o.keyframe_insert('location',frame=f)

import look
look.lowkey(key=['key_back','key_screen','gold_in','door_spill','in1','in2','club','sl0','key_pin'],fill=.10)
look.wear(.15,skip=('ph_back','ph_front','ph_fuzz','dust','halo','door_blade','bulb'))
a,b=V(.82,2.8,.8),V(-.82,-1.3,2.45); pass
end('02-06')
