"""render script"""
import bpy,math
from mathutils import Vector,Matrix
D=bpy.data;rad=math.radians
SODIUM=(1.0,.43,.10);COLD=(.70,.90,1.0);FISH=(.80,1.0,.95);WARM=(1.0,.66,.36)

CFG={
 'bruckner':dict(exposure=.0,look='AgX - Medium High Contrast',haze=dict(d0=12,L=130,top=.88,near=(.030,.013,.005),far=(.030,.013,.005)),world=.07,
    lights={'灯_桥下钠':(1.15,SODIUM,1.95),'灯_路灯钠':(.40,SODIUM,2.0),'灯_桥下白':(.75,SODIUM,1.8),'灯_路灯白':(.22,COLD,2.0),'灯_壁灯':(.25,None,None),'灯_帐篷里':(1.4,None,None),'灯_灵车_近光':(.55,None,None),'灯_育空_近光':(.7,None,None)}),
 'hunts':dict(exposure=-.1,look='AgX - Medium High Contrast',haze=dict(d0=12,L=120,top=.86,near=(.020,.011,.006),far=(.060,.088,.088)),world=.07,
    lights={'灯_路灯钠':(.45,SODIUM,1.9),'灯_路灯白':(.30,COLD,1.9),'灯_壁灯':(.18,None,None),'灯_卸货口':(1.15,FISH,None),'灯_雨棚':(1.1,COLD,None),'灯_市场漫光':(1.6,FISH,None),'灯_灵车_近光':(.4,None,None),'灯_育空_近光':(.5,None,None)}),
 'cabin':dict(exposure=-.1,look='AgX - Medium High Contrast',haze=dict(d0=12,L=120,top=.86,near=(.020,.011,.006),far=(.060,.088,.088)),world=.07,
    lights={'灯_路灯钠':(.8,SODIUM,1.9),'灯_路灯白':(.30,COLD,1.9),'灯_壁灯':(.18,None,None),'灯_卸货口':(1.15,FISH,None),'灯_雨棚':(1.1,COLD,None),'雪地反光':(.22,None,None)}),
 'suite':dict(exposure=-.2,look='AgX - Medium High Contrast',haze=None,world=.6,
    lights={'灯_台灯':(1.0,WARM,None),'灯_吊灯':(.14,WARM,None),'灯_壁灯':(.35,None,None),'灯_门厅':(.25,None,None),'灯_窗引导':(1.0,(.36,.56,1.0),None)}),
}
SUITE_KEY=Vector((-1.5,-2.8,1.1))

class X:
    """render script"""
    t=None
    def __init__(s,k):s.k=k
    def _(s,op,b=None,c=None):
        n=X.t.nodes.new('ShaderNodeMath');n.operation=op;n.hide=True
        for i,v in enumerate((s,b,c)):
            if v is None:continue
            if isinstance(v,X):X.t.links.new(v.k,n.inputs[i])
            else:n.inputs[i].default_value=v
        return X(n.outputs[0])
    def __add__(s,o):return s._('ADD',o)
    def __sub__(s,o):return s._('SUBTRACT',o)
    def __mul__(s,o):return s._('MULTIPLY',o)
    def __truediv__(s,o):return s._('DIVIDE',o)
    def __pow__(s,o):return s._('POWER',o)
    def __neg__(s):return s._('MULTIPLY',-1)
    __radd__=__add__;__rmul__=__mul__
    def max(s,o):return s._('MAXIMUM',o)
    def min(s,o):return s._('MINIMUM',o)
    def sqrt(s):return s._('SQRT')
    def sat(s):return s.max(0).min(1)
    def step(s,a,b):q=((s-a)/(b-a)).sat();return q*q*(q*-2+3)
def _node(t,kind,**kw):
    n=t.nodes.new(kind)
    for k,v in kw.items():setattr(n,k,v)
    return n
def _sep(t,sock):n=_node(t,'ShaderNodeSeparateXYZ');t.links.new(sock,n.inputs[0]);return [X(o) for o in n.outputs]
def _coll(name):
    c=D.collections.get(name)
    if not c:c=D.collections.new(name);bpy.context.scene.collection.children.link(c)
    return c

def _glow_mat(kind,fix=None):
    """render script"""
    n='LOOK_'+kind+('_%.3f_%.3f_%.3f_%.3f'%fix if fix else '');m=D.materials.get(n)
    if m:return m
    m=D.materials.new(n);m.use_nodes=True;t=m.node_tree;t.nodes.clear();X.t=t;L=t.links.new
    tc=_node(t,'ShaderNodeTexCoord');ge=_node(t,'ShaderNodeNewGeometry');vt=_node(t,'ShaderNodeVectorTransform',vector_type='VECTOR',convert_from='WORLD',convert_to='OBJECT');L(ge.outputs['Incoming'],vt.inputs[0])
    nm=_node(t,'ShaderNodeVectorMath',operation='NORMALIZE');L(vt.outputs[0],nm.inputs[0]);x,y,z=_sep(t,tc.outputs['Object']);u,v,w=_sep(t,nm.outputs[0]);cd=_node(t,'ShaderNodeCameraData');dist=X(cd.outputs['View Distance'])
    if kind=='halo':
        b=x*u+y*v+z*w;h=((x*x+y*y+z*z)-b*b).max(0).sqrt();q=(h*-1+1).sat();k=q*q*q*((h*h+.05)**-1)*.05;near=dist.step(.15,1.6)
    else:
        a=(u*u+v*v).max(1e-4);s=-(x*u+y*v)/a;ax=-(z+s*w);px=x+s*u;py=y+s*v;r2=px*px+py*py;zc=ax.max(.002);e=(-(r2/(zc*zc))+1).sat();e=e*e*(e*-.5+1.5)
        fall=(-ax+1).sat();fall=fall*fall*((zc+.07)**-1)*.07;k=e*fall*(a.sqrt()**-1).min(2.6);near=dist.step(.8,6)
        tx=_node(t,'ShaderNodeTexNoise');tx.noise_dimensions='4D';tx.inputs['Scale'].default_value=.55;tx.inputs['Detail'].default_value=2;L(ge.outputs['Position'],tx.inputs['Vector']);W=tx.inputs['W']
        for f,val in((0,0),(1200,14)):W.default_value=val;W.keyframe_insert('default_value',frame=f)
        for ly in t.animation_data.action.layers:
            for st in ly.strips:
                for cb in st.channelbags:
                    for fc in cb.fcurves:
                        for kp in fc.keyframe_points:kp.interpolation='LINEAR'
        k=k*(X(tx.outputs[0])*1.5+.25)
    front=X(ge.outputs['Backfacing'])*-1+1;oi=_node(t,'ShaderNodeObjectInfo');g=k*near*front*(fix[3] if fix else X(oi.outputs['Alpha']))
    em=_node(t,'ShaderNodeEmission');(setattr(em.inputs[0],'default_value',(*fix[:3],1)) if fix else L(oi.outputs['Color'],em.inputs[0]));L(g.k,em.inputs[1]);tr=_node(t,'ShaderNodeBsdfTransparent');ad=_node(t,'ShaderNodeAddShader');ou=_node(t,'ShaderNodeOutputMaterial')
    L(tr.outputs[0],ad.inputs[0]);L(em.outputs[0],ad.inputs[1]);L(ad.outputs[0],ou.inputs[0]);m.cycles.emission_sampling='NONE';return m
def _glow_mesh(kind):
    n='LOOK_'+kind;me=D.meshes.get(n)
    if me:return me
    import bmesh
    bm=bmesh.new()
    if kind=='halo':bmesh.ops.create_icosphere(bm,subdivisions=3,radius=1.02)
    else:
        N=48;a=bm.verts.new((0,0,0));R=[bm.verts.new((1.004*math.cos(i*math.tau/N),1.004*math.sin(i*math.tau/N),-1)) for i in range(N)]
        for i in range(N):bm.faces.new((a,R[i],R[(i+1)%N]))
        bm.faces.new(R[::-1]);bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:])
    me=D.meshes.new(n);bm.to_mesh(me);bm.free();me.materials.append(_glow_mat(kind));return me
def _glow(kind,name,scale,col,power,like,parent=None,mw=None,colls=None,inst=False):
    o=D.objects.new(name,_glow_mesh(kind))
    for c in (colls or like.users_collection):c.objects.link(o)
    if parent:o.parent=parent
    if mw is not None:o.matrix_basis=mw
    o.scale=scale;o.color=(*col,power)
    if inst:o.material_slots[0].link='OBJECT';o.material_slots[0].material=_glow_mat(kind,(*col,power))
    o.visible_shadow=o.visible_diffuse=o.visible_glossy=o.visible_volume_scatter=False;o.hide_viewport=True
    return o
def _follow(o,lamp,power,keep=False):
    """render script"""
    base=(lamp.data.energy if keep else lamp.data.get('look_e0')) or lamp.data.energy or 1;d=o.driver_add('color',3).driver;d.type='SCRIPTED'
    for n,idb,typ,path in(('e',lamp.data,'LIGHT','energy'),('h',lamp,'OBJECT','hide_render')):
        q=d.variables.new();q.name=n;q.targets[0].id_type=typ;q.targets[0].id=idb;q.targets[0].data_path=path
    d.expression=f'{power/base:.6g}*e*(1-h)'

def _grade(C,k,extra):
    v=bpy.context.scene.view_settings;v.view_transform='AgX';v.look=C['look'];v.exposure=v.exposure+C['exposure']*k+extra;v.gamma=1
def _dim(d,k):
    """render script"""
    d['look_e0']=d.get('look_e0') or d.energy;d.energy*=k;ad=d.animation_data
    if ad and ad.action:
        for ly in ad.action.layers:
            for st in ly.strips:
                for cb in st.channelbags:
                    for fc in cb.fcurves:
                        if fc.data_path=='energy':
                            for q in fc.keyframe_points:q.co.y*=k;q.handle_left.y*=k;q.handle_right.y*=k
def _lights(st,C,k):
    done=set();bpy.context.view_layer.update()
    for o in D.objects:
        if o.type!='LIGHT' or o.data in done:continue
        for n,(e,c,a) in C['lights'].items():
            if o.name.startswith(n):
                done.add(o.data);_dim(o.data,1+(e-1)*k)
                if c:o.data.color=c
                if a and o.data.type=='SPOT':o.data.spot_size=a;o.data.spot_blend=.85
                if st=='suite' and n=='灯_台灯' and (o.matrix_world.translation-SUITE_KEY).length>1:_dim(o.data,1-.68*k)
    for n,e in(('亮窗',.35),('仓库里亮',.3),('壁灯泡',.35),('rm_烛泡',.2),('rm_乳白玻璃',.5),('桥下灯泡白',.8),('路灯泡白',.45),('路灯泡钠',.6)):
        m=D.materials.get(n)
        for b in m.node_tree.nodes if m else():
            if b.type=='BSDF_PRINCIPLED':b.inputs['Emission Strength'].default_value*=1+(e-1)*k
    for m in D.materials:
        for n,c in(('灯泡钠',SODIUM),('桥下灯泡白',SODIUM),('路灯泡白',COLD)):
            if n in m.name and m.node_tree:
                for b in m.node_tree.nodes:
                    if b.type=='BSDF_PRINCIPLED':b.inputs['Emission Color'].default_value=(*c,1)
    w=bpy.context.scene.world
    if w and C['world']!=1:
        for n in w.node_tree.nodes:
            if n.type=='BACKGROUND':
                s=n.inputs['Strength'];f=1+(C['world']-1)*k
                if s.is_linked:
                    X.t=w.node_tree;src=s.links[0].from_socket;w.node_tree.links.new((X(src)*f).k,s)
                else:s.default_value*=f
def _haze(C,k):
    H=C['haze']
    if not H:return
    skip=('TXT_','LOOK_','雪片','火花','火焰','育空_白汽')
    for m in D.materials:
        if not m.node_tree or not m.users or m.name.startswith(skip) or m.get('look_haze') or m.grease_pencil:continue
        t=m.node_tree;ou=next((n for n in t.nodes if n.type=='OUTPUT_MATERIAL' and n.is_active_output),None)
        if not ou or not ou.inputs[0].is_linked:continue
        src=ou.inputs[0].links[0].from_node;tr=[n for n in t.nodes if n.type in('BSDF_TRANSPARENT','BSDF_GLASS','BSDF_REFRACTION','BSDF_TRANSLUCENT')]
        if src.type!='BSDF_PRINCIPLED' or tr:continue
        if src.inputs['Transmission Weight'].is_linked or src.inputs['Transmission Weight'].default_value>0:continue
        X.t=t;L=t.links.new;A=src.inputs['Alpha'];al=A.links[0].from_socket if A.is_linked else None;av=A.default_value
        cd=_node(t,'ShaderNodeCameraData');lp=_node(t,'ShaderNodeLightPath');ge=_node(t,'ShaderNodeNewGeometry');_,wy,_z=_sep(t,ge.outputs['Position'])
        d=(X(cd.outputs['View Distance'])-H['d0']).max(0);f=(((d/(-H['L']/max(k,.01)))._('EXPONENT'))*-1+1)*H['top']*X(lp.outputs['Is Camera Ray'])
        mc=_node(t,'ShaderNodeMix',data_type='RGBA');L(wy.step(5,-75).k,mc.inputs[0]);c=[i for i in mc.inputs if i.type=='RGBA'];c[0].default_value=(*H['near'],1);c[1].default_value=(*H['far'],1)
        em=_node(t,'ShaderNodeEmission');L(next(o for o in mc.outputs if o.type=='RGBA'),em.inputs[0]);mx=_node(t,'ShaderNodeMixShader');L(f.k,mx.inputs[0]);L(src.outputs[0],mx.inputs[1]);L(em.outputs[0],mx.inputs[2]);last=mx
        if al or av<1:
            if al:t.links.remove(A.links[0])
            A.default_value=1;tb=_node(t,'ShaderNodeBsdfTransparent');m2=_node(t,'ShaderNodeMixShader')
            if al:L(al,m2.inputs[0])
            else:m2.inputs[0].default_value=av
            L(tb.outputs[0],m2.inputs[1]);L(mx.outputs[0],m2.inputs[2]);last=m2
        L(last.outputs[0],ou.inputs[0]);m['look_haze']=1
        if not (src.inputs['Emission Strength'].is_linked or src.inputs['Emission Strength'].default_value>0):m.cycles.emission_sampling='NONE'
def _wet(k):
    for n,snow in(('路面_高架下','Map Range.003'),('路面_亨茨角','Map Range.002')):
        m=D.materials.get(n)
        if not m or m.get('look_wet'):continue
        t=m.node_tree;X.t=t;L=t.links.new;b=next(q for q in t.nodes if q.type=='BSDF_PRINCIPLED');sn=X(t.nodes[snow].outputs[0]).sat();dry=(sn*-1+1)
        ge=_node(t,'ShaderNodeNewGeometry');wx,wy,wz=_sep(t,ge.outputs['Position']);mp=_node(t,'ShaderNodeMapping');mp.inputs['Scale'].default_value=(.55,.16,1);L(ge.outputs['Position'],mp.inputs[0])
        nz=_node(t,'ShaderNodeTexNoise');nz.inputs['Scale'].default_value=1;nz.inputs['Detail'].default_value=4;L(mp.outputs[0],nz.inputs['Vector']);pud=X(nz.outputs[0]).step(.46,.62)
        r=b.inputs['Roughness'];src=X(r.links[0].from_socket);L((src*(1-.45*k)*dry+src*sn).k,r)
        L((dry*(pud*.75+.25)*k).min(1).k,b.inputs['Coat Weight']);b.inputs['Coat Roughness'].default_value=.07;b.inputs['Coat IOR'].default_value=1.33
        hv=_node(t,'ShaderNodeHueSaturation');c=b.inputs['Base Color'];L(c.links[0].from_socket,hv.inputs['Color']);L((dry*(pud*-.35-.15)*k+1).k,hv.inputs['Value']);L(hv.outputs[0],c);m['look_wet']=1
def _lamps(st,k_cone,k_halo,out):
    P={'灯_桥下钠':(5.0,6.0,.85,.95,1.6),'灯_桥下白':(5.0,6.0,.8,.95,1.5),'灯_路灯钠':(6.0,8.6,.9,1.5,1.7),'灯_路灯白':(6.0,8.6,.7,1.5,1.2),'灯_雨棚':(3.2,4.6,.35,.7,.8)}
    bpy.context.view_layer.update()
    for l in [o for o in D.objects if o.type=='LIGHT']:
        c=tuple(l.data.color)
        for n,(r,h,p,hr,hp) in P.items():
            if l.name.startswith(n):
                mw=l.matrix_world.copy();dim=min(1,l.data.energy/(l.data.get('look_e0') or l.data.energy or 1))**.6
                if k_cone:out['cones'].append(_glow('cone','LOOK_锥_'+n,(r,r,h),c,p*dim*k_cone,l,mw=mw,inst=True))
                if k_halo:out['halos'].append(_glow('halo','LOOK_晕_'+n,(hr,)*3,c,hp*dim*k_halo,l,mw=Matrix.Translation(mw.translation),inst=True))
        if '近光' in l.name:
            if k_cone:
                o=_glow('cone','LOOK_锥_近光',(3.6,1.25,17),(.82,.92,1),0,l,parent=l);_follow(o,l,.42*k_cone,True);out['cones'].append(o)
            if k_halo:
                o=_glow('halo','LOOK_晕_近光',(.55,)*3,(.82,.92,1),0,l,parent=l);_follow(o,l,1.6*k_halo,True);out['halos'].append(o)
        elif '_尾' in l.name and l.data.type=='POINT' and k_halo:
            o=_glow('halo','LOOK_晕_尾灯',(.42,)*3,(1,.04,.015),0,l,parent=l);_follow(o,l,.5*k_halo);out['halos'].append(o)
def _rim(st,k,out,cam=None):
    S=bpy.context.scene;now=S.frame_current;todo=[]
    for key,names in(('灵车',('灵车_整车','HEARSE_ROOT')),('育空',('育空_ROOT',))):
        r=next((o for n in names for o in D.objects if o.name.startswith(n)),None)
        if not r:continue
        rc=D.collections.get('LOOK_只照'+key) or D.collections.new('LOOK_只照'+key)
        for o in [r,*r.children_recursive]:
            if o.type=='MESH' and not o.name.startswith('LOOK_') and o.name not in rc.objects:rc.objects.link(o)
        for sd,c,e in((1,SODIUM,150),(-1,COLD,45)) if st=='bruckner' else((1,SODIUM,45),(-1,COLD,150)):
            l=D.objects.new(f'LOOK_轮廓_{key}_{"左" if sd>0 else "右"}',D.lights.new('LOOK_轮廓','AREA'));_coll('LOOK_灯').objects.link(l);l.parent=r;l.location=(sd*3.0,3.2,3.4);l.data.shape='RECTANGLE';l.data.size=.5;l.data.size_y=5
            l.data.color=c;l.data.energy=e*k;l.data.spread=rad(120);q=(Vector((0,.6,1.0))-l.location).to_track_quat('-Z','Y');l.rotation_mode='QUATERNION';l.rotation_quaternion=q;l.visible_camera=False;l.light_linking.receiver_collection=rc;out['rim'].append(l);todo.append((r,l,sd))
    if not cam or not todo:return
    F=sorted({*range(S.frame_start,S.frame_end+1,8),S.frame_end}) if cam.animation_data or cam.parent else [now]
    for f in F:
        S.frame_set(f);cw=cam.matrix_world.translation
        for r,l,sd in todo:
            c=r.matrix_world.inverted()@cw;a=math.tanh(c.y/2.5);b=math.tanh(c.x/2.5);l.location=(sd*2.6-b*1.4,.6-a*3.6,3.3);q=(Vector((0,.6,1.0))-l.location).to_track_quat('-Z','Y')
            if q.dot(l.rotation_quaternion)<0:q.negate()
            l.rotation_quaternion=q
            if len(F)>1:l.keyframe_insert('location',frame=f);l.keyframe_insert('rotation_quaternion',frame=f)
    S.frame_set(now)
def _suite_halos(k,out):
    for l in [o for o in D.objects if o.type=='LIGHT']:
        for n,R,p in(('灯_台灯',.34,.16),('灯_吊灯',.13,.5),('灯_壁灯',.16,.5)):
            if l.name.startswith(n):o=_glow('halo','LOOK_晕_'+n,(R,)*3,(1,.60,.30),0,l,parent=l);_follow(o,l,p*k);out['halos'].append(o)
def _volume(st,k):
    """render script"""
    import s15kit as K
    m=D.materials.new('LOOK_雾');m.use_nodes=True;t=m.node_tree;t.nodes.clear();v=_node(t,'ShaderNodeVolumeScatter');v.inputs['Density'].default_value=.006*k;v.inputs['Anisotropy'].default_value=.55;o=_node(t,'ShaderNodeOutputMaterial');t.links.new(v.outputs[0],o.inputs['Volume'])
    b=K.box('LOOK_雾盒',(60,760,12) if st=='bruckner' else (60,350,14),m,(0,0,5.5) if st=='bruckner' else (0,60,6.5),0);b.hide_viewport=True;b.visible_shadow=False
def apply(st,cam=None,grade=1,lights=1,haze=1,cones=1,halos=1,wet=1,rim=1,volume=0,exposure=0.):
    C=CFG[st];S=bpy.context.scene;out={'rim':[],'cones':[],'halos':[]};f=lambda v:float(v)
    if S.get('look_applied'):raise RuntimeError('LOOK.apply 只调一次')
    S['look_applied']=st;S.cycles.transparent_max_bounces=max(S.cycles.transparent_max_bounces,96)
    if grade or exposure:_grade(C,f(grade),exposure)
    if lights:_lights(st,C,f(lights))
    if wet:_wet(f(wet))
    if haze:_haze(C,f(haze))
    if st=='suite':
        if halos:_suite_halos(f(halos),out)
        return out
    if cones or halos:_lamps(st,f(cones),f(halos),out)
    if rim:_rim(st,f(rim)*(.6 if st=='cabin' else 1),out,cam)
    if volume:_volume(st,f(volume))
    return out
