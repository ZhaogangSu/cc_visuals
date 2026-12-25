"""render script"""
import bpy,math,os
from mathutils import Vector,Matrix
D=bpy.data
TEX=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'tex','steam')
PL=150
CUT=41
VN=77

def _curves(i):
    a=i.animation_data and i.animation_data.action
    return [f for l in a.layers for s in l.strips for b in s.channelbags for f in b.fcurves] if a else []
def _kind(i,k):
    for f in _curves(i):
        for p in f.keyframe_points:p.interpolation=k
class _T:
    """render script"""
    def __init__(s,name):
        s.m=D.materials.new(name);s.m.use_nodes=True;s.nt=s.m.node_tree;s.nt.nodes.clear()
    def n(s,t,*ins,**k):
        x=s.nt.nodes.new('ShaderNode'+t)
        for a,v in k.items():setattr(x,a,v)
        for i,v in enumerate(ins):
            if v is None:continue
            if hasattr(v,'is_output'):s.nt.links.new(v,x.inputs[i])
            else:x.inputs[i].default_value=v
        return x
    def f(s,op,*a):return s.n('Math',*a,operation=op).outputs[0]
    def v(s,op,*a):
        x=s.n('VectorMath',*a,operation=op);return x.outputs['Value' if op in('DOT_PRODUCT','LENGTH') else 0]
    def val(s,keys,kind='LINEAR'):
        x=s.nt.nodes.new('ShaderNodeValue');o=x.outputs[0]
        for f,v in keys:o.default_value=v;o.keyframe_insert('default_value',frame=f)
        s.keyed=True;return o
    def seq(s,stem,idx,uv):
        """render script"""
        p=os.path.join(TEX,f'{stem}_0001.jpg');im=next((i for i in D.images if i.get('steam')==stem),None)
        if not im:im=D.images.load(p);im.source='SEQUENCE';im.colorspace_settings.name='Non-Color';im['steam']=stem
        t=s.n('TexImage',uv,extension='CLIP',interpolation='Cubic');t.image=im;u=t.image_user;u.frame_start=-100;u.frame_duration=1;u.use_cyclic=False;u.use_auto_refresh=True
        for f,i in idx:u.frame_offset=int(i)-1;u.keyframe_insert('frame_offset',frame=f)
        c=s.n('SeparateColor',t.outputs[0]);return c.outputs
    def done(s,surf):
        o=s.n('OutputMaterial',surf);_kind(s.nt,'LINEAR')
        for f in _curves(s.nt):
            if 'frame_offset' in f.data_path:
                for p in f.keyframe_points:p.interpolation='CONSTANT'
        s.m.surface_render_method='BLENDED';return s.m
def _strength(st,a,b):
    if callable(st):return st
    if not hasattr(st,'__len__'):return lambda f:st
    def g(f):
        if f<=st[0][0]:return st[0][1]
        for (p,q),(r,t) in zip(st,st[1:]):
            if f<=r:x=(f-p)/max(1e-6,r-p);return q+(t-q)*x*x*(3-2*x)
        return st[-1][1]
    return g
def _pos(k):
    if k is None:return None
    return k.matrix_world.translation.copy() if hasattr(k,'matrix_world') else Vector(k)

def steam(origin,frames,strength=1.,wind=(0,0,0),dir=(0,0,1),height=.34,speed=None,seed=0,key=None,cam=None,color=(.93,.95,1.),density=1.,spread=1.,cards=2,forward=.62,parent=None,tag=''):
    S=bpy.context.scene;cam=cam or S.camera;a,b=frames;speed=speed or min(1.,math.sqrt(.42/height));g=_strength(strength,a,b);bpy.context.view_layer.update()
    root=D.objects.new('汽'+tag,None);S.collection.objects.link(root);root.empty_display_size=.02;root.rotation_mode='QUATERNION'
    root.location=origin;root.rotation_quaternion=Vector(dir).normalized().to_track_quat('Y','Z')
    if parent:root.parent=parent
    travel=30/speed;m0=max(1e-4,max(g(a+(b-a)*i/80) for i in range(81)));wd=Vector(wind);w=height*.40625*spread

    now=S.frame_current;sh=[];ks=sorted({*range(int(a),int(b)+1,20),int(b)})
    if wd.length>1e-6:
        for f in ks:
            S.frame_set(f);o=root.matrix_world.translation;up=(root.matrix_world.to_3x3()@Vector((0,1,0))).normalized();r=up.cross(cam.matrix_world.translation-o);sh.append((f,wd.dot(r.normalized())/w if r.length>1e-6 else 0))
        S.frame_set(now)
    kp=_pos(key)
    for c in range(cards):
        t=_T(f'汽{tag}_{c}');uv=t.n('SeparateXYZ',t.n('TexCoord').outputs['UV']).outputs;x,y=uv[0],uv[1];mir=(c+seed)%2;sc=(1.,.82,1.18)[c%3]
        cx=t.f('SUBTRACT',x,.5)
        if sh:cx=t.f('SUBTRACT',cx,t.f('MULTIPLY',t.f('POWER',y,1.6),t.val([(f,q/2.2) for f,q in sh])))
        u=t.f('MULTIPLY_ADD',cx,(-2.2 if mir else 2.2)/sc,.5);co=t.n('CombineXYZ',u,y).outputs[0]
        ph=(seed*47+c*71)%PL;idx=[(f,ph+(f-a)*speed) for f in range(int(a),int(b)+2)];ch='Red' if (c+seed//2)%2==0 else 'Green'
        d=t.seq('plume',[(f,int(i)%PL+1) for f,i in idx],co)[ch]
        if speed<.95:
            e=t.seq('plume',[(f,(int(i)+1)%PL+1) for f,i in idx],co)[ch];fr=t.val([(f,i%1) for f,i in idx],'C');d=t.f('ADD',t.f('MULTIPLY',d,t.f('SUBTRACT',1.,fr)),t.f('MULTIPLY',e,fr))
        d=t.f('MULTIPLY',d,d)

        q=t.f('SUBTRACT',t.val([(a,0.),(b,1.)]),t.f('MULTIPLY',y,travel/max(1,b-a)));fc=t.nt.nodes.new('ShaderNodeFloatCurve');cu=fc.mapping.curves[0];n=min(60,max(2,int((b-a)/3)))
        for i in range(n+1):
            v=g(a+(b-a)*i/n)/m0
            if i in(0,n):p=cu.points[0 if i==0 else -1];p.location=(i/n,v)
            else:cu.points.new(i/n,v)
        fc.mapping.update();t.nt.links.new(q,fc.inputs['Value'])
        top=t.n('MapRange',y,1.,.55,0.,1.,interpolation_type='SMOOTHSTEP').outputs[0];od=t.f('MULTIPLY',t.f('MULTIPLY',d,fc.outputs[0]),t.f('MULTIPLY',top,1.15*m0*density*(1,.6,.5)[c%3]))
        al=t.f('SUBTRACT',1.,t.f('EXPONENT',t.f('MULTIPLY',od,-1.)))
        geo=t.n('NewGeometry')
        if kp is not None:
            L=t.v('NORMALIZE',t.v('SUBTRACT',tuple(kp),geo.outputs['Position']));dt=t.v('DOT_PRODUCT',geo.outputs['Incoming'],L);h=forward
            hg=t.f('MULTIPLY',t.f('POWER',t.f('MULTIPLY_ADD',dt,2*h,1+h*h),-1.5),(1-h*h)*.62);hg=t.f('MINIMUM',t.f('ADD',hg,.05),1.)
            col=t.v('SCALE',(*color,),None,None);sn=col.node;t.nt.links.new(hg,sn.inputs['Scale'])
            fr=t.n('BsdfDiffuse',col);t.nt.links.new(L,fr.inputs['Normal']);bk=t.n('BsdfTranslucent',col);t.nt.links.new(t.v('SCALE',L),bk.inputs['Normal']);bk.inputs['Normal'].links[0].from_node.inputs['Scale'].default_value=-1.
            sf=t.n('MixShader',t.f('GREATER_THAN',dt,0.),bk.outputs[0],fr.outputs[0]).outputs[0]
        else:sf=t.n('MixShader',.65,t.n('BsdfDiffuse',(*color,1)).outputs[0],t.n('BsdfTranslucent',(*color,1)).outputs[0]).outputs[0]
        mat=t.done(t.n('MixShader',al,t.n('BsdfTransparent').outputs[0],sf).outputs[0])
        W=w*2.2/2;me=D.meshes.new(f'汽{tag}_{c}');me.from_pydata([(-W,0,0),(W,0,0),(W,height,0),(-W,height,0)],[],[(0,1,2,3)]);me.uv_layers.new()
        for l,q in zip(me.uv_layers[0].data,((0,0),(1,0),(1,1),(0,1))):l.uv=q
        me.materials.append(mat);o=D.objects.new(f'汽{tag}_{c}',me);S.collection.objects.link(o);o.parent=root;o.location=(0,0,(c-.5)*height*.02);o.visible_shadow=False
        k=o.constraints.new('LOCKED_TRACK');k.target=cam;k.track_axis='TRACK_Z';k.lock_axis='LOCK_Y'
        for f,h_ in((a-1,True),(a,False),(b+1,True)):o.hide_render=h_;o.keyframe_insert('hide_render',frame=f)
        _kind(o,'CONSTANT')
    return root

def breath(origin,dir,start,cam=None,key=None,size=.30,strength=.55,wind=(0,0,.03),**k):
    return steam(origin,(start,start+52),[(start,0),(start+4,strength),(start+15,strength*.75),(start+23,0),(start+52,0)],wind,dir,size,key=key,cam=cam,spread=1.35,tag=k.pop('tag',f'哈{start}'),**k)
def exhaust(origin,dir,frames,cam=None,key=None,size=1.6,strength=.8,wind=(0,0,.35),**k):
    return steam(origin,frames,strength,wind,dir,size,key=key,cam=cam,spread=1.15,tag=k.pop('tag','排气'),**k)

KITCHEN=((1.,.80,.58),(.085,.095,.115))
STREET=((1.,.77,.54),(.056,.072,.103))
def veil(cam,side,cut,ev,gain=1.55,amb=1.):
    """render script"""
    S=bpy.context.scene;base=cut-CUT if side=='in' else cut-CUT-1;a=max(S.frame_start,base+1);b=min(S.frame_end,base+VN)
    if side=='in':b=cut
    c=cam.data;t=_T('漫镜头的汽');F=[];Z=[];now=S.frame_current
    for f in range(a,b+1):S.frame_set(f);F.append((f,c.dof.focus_distance if c.dof.use_dof else 1.));Z.append((f,c.lens*2/c.sensor_width))
    S.frame_set(now)
    P=t.n('TexCoord').outputs['Object'];I=t.n('VectorTransform',t.n('NewGeometry').outputs['Incoming'],vector_type='VECTOR',convert_from='WORLD',convert_to='CAMERA').outputs[0]
    p=t.n('SeparateXYZ',P).outputs;i=t.n('SeparateXYZ',I).outputs;fd=t.val(F);zm=t.f('DIVIDE',t.val(Z),fd)
    k=t.f('DIVIDE',t.f('SUBTRACT',fd,DIST),t.f('MAXIMUM',t.f('ABSOLUTE',i[2]),1e-3))
    X=t.f('MULTIPLY',t.f('SUBTRACT',p[0],t.f('MULTIPLY',i[0],k)),zm);Y=t.f('MULTIPLY',t.f('SUBTRACT',p[1],t.f('MULTIPLY',i[1],k)),zm)
    uv=t.n('CombineXYZ',t.f('MULTIPLY_ADD',X,.5,.5),t.f('MULTIPLY_ADD',Y,.5/.5625,.5)).outputs[0]
    ch=t.seq('veil',[(f,min(VN,max(1,f-base))) for f in range(a,b+2)],uv);A,L,B=ch[0],t.f('MULTIPLY',ch[1],ch[1]),ch[2];e=2**-ev
    u=t.val([(f,max(0,min(1,(f-base-CUT+22)/44))) for f in range(a,b+1)])
    cl=lambda i_,g:t.n('Mix',u,None,None,None,None,None,(*[q*g for q in KITCHEN[i_]],1),(*[q*g for q in STREET[i_]],1),data_type='RGBA').outputs[2]
    lit=t.n('Emission',cl(0,1),t.f('MULTIPLY',L,gain*e)).outputs[0];am=t.n('Emission',cl(1,1),t.f('MULTIPLY',B,amb*e*1.6)).outputs[0]
    r=t.f('SUBTRACT',1.,A);tr=t.n('BsdfTransparent',t.n('CombineColor',r,r,r).outputs[0]).outputs[0]
    m=t.done(t.n('AddShader',t.n('AddShader',lit,am).outputs[0],tr).outputs[0])
    me=D.meshes.new('漫镜头的汽');s=.2;me.from_pydata([(-s,-s,0),(s,-s,0),(s,s,0),(-s,s,0)],[],[(0,1,2,3)]);me.materials.append(m);o=D.objects.new('漫镜头的汽',me);S.collection.objects.link(o);o.parent=cam;o.location=(0,0,-DIST)
    for q in('visible_shadow','visible_diffuse','visible_glossy','visible_transmission','visible_volume_scatter'):setattr(o,q,False)
    for f,h in((a-1,True),(a,False),(b+1,True)):o.hide_render=h;o.keyframe_insert('hide_render',frame=f)
    _kind(o,'CONSTANT');return o
DIST=.06
