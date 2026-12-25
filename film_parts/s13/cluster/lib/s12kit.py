"""render script"""
import bpy,math,numpy as np
from mathutils import Vector,Euler,Matrix
D=bpy.data
def start(frames,exposure=None):
    S=bpy.context.scene;S.frame_start,S.frame_end=1,frames;S.render.fps=30;S.render.use_motion_blur=True;S.render.motion_blur_shutter=.5
    if exposure is not None:S.view_settings.exposure=exposure
    c=S.cycles;c.max_bounces=max(c.max_bounces,8);c.transmission_bounces=max(c.transmission_bounces,8);c.transparent_max_bounces=max(c.transparent_max_bounces,32)
    return S
def curves(o):
    """render script"""
    a=o.animation_data.action if o.animation_data else None
    return [] if not a else [c for l in a.layers for st in l.strips for b in st.channelbags for c in b.fcurves]
def interp(o,kind='LINEAR'):
    for c in curves(o):
        for k in c.keyframe_points:k.interpolation=kind
def _spline(F,P,f):
    """render script"""
    F=np.asarray(F,float);P=np.asarray(P,float);n=len(F)
    if n==1:return np.repeat(P,len(f),0)
    h=np.diff(F);d=np.diff(P,axis=0)/h[:,None];m=np.zeros_like(P);m[0],m[-1]=d[0],d[-1]
    for i in range(1,n-1):
        w1,w2=2*h[i]+h[i-1],h[i]+2*h[i-1];ok=d[i-1]*d[i]>0
        with np.errstate(divide='ignore',invalid='ignore'):v=(w1+w2)/(w1/d[i-1]+w2/d[i])
        m[i]=np.where(ok,v,0)
    i=np.clip(np.searchsorted(F,f,'right')-1,0,n-2);t=((f-F[i])/h[i])[:,None];H=h[i][:,None]
    return (2*t**3-3*t**2+1)*P[i]+(t**3-2*t**2+t)*H*m[i]+(-2*t**3+3*t**2)*P[i+1]+(t**3-t**2)*H*m[i+1]
def noise(n,seed,hz,fps=30):
    """render script"""
    r=np.random.default_rng(seed);k=int(n/fps*hz)+8;v=r.normal(0,1,k);x=np.arange(n)/fps*hz+2;i=x.astype(int);t=x-i;t=t*t*(3-2*t);y=v[i]*(1-t)+v[i+1]*t;return y/max(v.std(),1e-6)
def camera(frames,keys,shake=1.,fstop=2.8,seed=1,name='CAM',sensor=36):
    """render script"""
    n=frames;f=np.arange(1,n+1).astype(float);F=[k[0] for k in keys]
    p=_spline(F,[k[1] for k in keys],f);l=_spline(F,[k[2] for k in keys],f);mm=_spline(F,[[k[3]] for k in keys],f)[:,0];fo=_spline(F,[(k[4] if len(k)>4 and k[4] else k[2]) for k in keys],f)
    for a in range(3):p[:,a]+=shake*(.006*noise(n,seed+a,.5)+.002*noise(n,seed+10+a,2.2))
    rot=[shake*(.10*noise(n,seed+20+a,.6)+.05*noise(n,seed+30+a,2.6)+.012*noise(n,seed+40+a,7)) for a in range(3)]
    c=D.cameras.new(name);o=D.objects.new(name,c);S=bpy.context.scene;S.collection.objects.link(o);S.camera=o
    c.sensor_width=sensor;c.clip_start=.01;c.clip_end=500;c.dof.use_dof=True;c.dof.aperture_fstop=fstop;o.rotation_mode='QUATERNION';q0=None
    for i in range(n):
        P=Vector(p[i]);q=(Vector(l[i])-P).to_track_quat('-Z','Y');q=q@Euler([math.radians(r[i]) for r in rot]).to_quaternion()
        if q0 and q.dot(q0)<0:q.negate()
        q0=q.copy();o.location=P;o.rotation_quaternion=q;c.lens=float(mm[i]);c.dof.focus_distance=max(.03,(Vector(fo[i])-P).length)
        o.keyframe_insert('location',frame=i+1);o.keyframe_insert('rotation_quaternion',frame=i+1);c.keyframe_insert('lens',frame=i+1);c.keyframe_insert('dof.focus_distance',frame=i+1)
    interp(o);interp(c);return o
def key(o,path,keys,kind='BEZIER',index=-1):
    """render script"""
    for f,v in keys:
        if index>=0:getattr(o,path)[index]=v
        else:setattr(o,path,v)
        o.keyframe_insert(path,index=index,frame=f)
    for c in curves(o):
        if c.data_path==path and (index<0 or c.array_index==index):
            for k in c.keyframe_points:k.interpolation=kind
def vis(o,keys):
    """render script"""
    for f,v in keys:
        o.hide_render=not v;o.hide_viewport=not v;o.keyframe_insert('hide_render',frame=f);o.keyframe_insert('hide_viewport',frame=f)
def mat(name,color,rough=.5,metal=0,emit=0,emit_color=None,trans=0,coat=0,alpha=1):
    m=D.materials.get(name)
    if m:return m
    m=D.materials.new(name);m.use_nodes=True;p=m.node_tree.nodes['Principled BSDF'].inputs
    p['Base Color'].default_value=(*color,1);p['Roughness'].default_value=rough;p['Metallic'].default_value=metal;p['Transmission Weight'].default_value=trans;p['Coat Weight'].default_value=coat;p['Alpha'].default_value=alpha
    if emit:p['Emission Color'].default_value=(*(emit_color or color),1);p['Emission Strength'].default_value=emit
    return m
def mesh(name,verts,faces,m=None,smooth=False):
    me=D.meshes.new(name);me.from_pydata(verts,[],faces);me.update();o=D.objects.new(name,me);bpy.context.scene.collection.objects.link(o)
    if m:me.materials.append(m)
    if smooth:me.polygons.foreach_set('use_smooth',[True]*len(me.polygons))
    return o
def steam(name,at,h=.16,r=.03,density=9,speed=.09,frames=600,seed=0,amount=None):
    """render script"""
    vs=[];n=14
    for z,k in((0,.7),(h*.35,.9),(h,1.6)):vs+=[(k*r*math.cos(2*math.pi*i/n),k*r*math.sin(2*math.pi*i/n),z) for i in range(n)]
    fs=[(j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i) for j in range(2) for i in range(n)]+[tuple(range(n))[::-1],tuple(range(2*n,3*n))]
    m=D.materials.new(name);m.use_nodes=True;t=m.node_tree;t.nodes.clear();N=t.nodes.new;L=t.links.new
    out=N('ShaderNodeOutputMaterial');v=N('ShaderNodeVolumePrincipled');v.inputs['Color'].default_value=(.95,.97,1,1);v.inputs['Anisotropy'].default_value=.35;L(v.outputs[0],out.inputs['Volume'])
    tc=N('ShaderNodeTexCoord');mp=N('ShaderNodeMapping');mp.inputs['Scale'].default_value=(1,1,.45);L(tc.outputs['Object'],mp.inputs[0])
    no=N('ShaderNodeTexNoise');no.noise_dimensions='4D';no.inputs['Scale'].default_value=1.3/r;no.inputs['Detail'].default_value=2.5;no.inputs['Distortion'].default_value=1.2;L(mp.outputs[0],no.inputs['Vector'])
    def rng(src,a,b,c,d):
        x=N('ShaderNodeMapRange')
        for i,q in enumerate((a,b,c,d)):x.inputs[i+1].default_value=q
        L(src,x.inputs[0]);return x.outputs[0]
    se=N('ShaderNodeSeparateXYZ');L(tc.outputs['Object'],se.inputs[0]);cx=N('ShaderNodeCombineXYZ');L(se.outputs[0],cx.inputs[0]);L(se.outputs[1],cx.inputs[1]);ln=N('ShaderNodeVectorMath');ln.operation='LENGTH';L(cx.outputs[0],ln.inputs[0])
    def mul(a,b):
        x=N('ShaderNodeMath');x.operation='MULTIPLY';L(a,x.inputs[0])
        if isinstance(b,(int,float)):x.inputs[1].default_value=b
        else:L(b,x.inputs[1])
        return x
    g=mul(mul(mul(rng(no.outputs[0],.52,.75,0,1),rng(se.outputs[2],0,h,1,0)).outputs[0],rng(ln.outputs['Value'],r*.3,r*1.2,1,0)).outputs[0],density*4);g.name='AMOUNT';L(g.outputs[0],v.inputs['Density'])
    for f,q in((1,0),(frames,1)):
        mp.inputs['Location'].default_value=(0,0,-q*frames/30*speed*.45);mp.inputs['Location'].keyframe_insert('default_value',frame=f);no.inputs['W'].default_value=seed+q*frames/30*.35;no.inputs['W'].keyframe_insert('default_value',frame=f)
    for f,q in amount or ():g.inputs[1].default_value=density*4*q;g.inputs[1].keyframe_insert('default_value',frame=f)
    interp(t);o=mesh(name,vs,fs,m);o.location=at;o.visible_shadow=False;return o
def footprints(steps,frames_at,size=.29,fade=None,name='PRINT'):
    """render script"""
    out=[];L=size
    for i,((x,y,a,s),f) in enumerate(zip(steps,frames_at)):
        k=-1 if s=='L' else 1
        def shape(cy,l,w,n=18,bend=0):
            return [(w*math.sin(2*math.pi*j/n)*(1-.12*math.cos(2*math.pi*j/n))+bend*k*(.5+.5*math.cos(2*math.pi*j/n)),cy+l*math.cos(2*math.pi*j/n),0) for j in range(n)]
        vs=shape(L*.17,L*.31,L*.165,bend=-.01)+shape(-L*.36,L*.14,L*.12);fs=[tuple(range(18))[::-1],tuple(range(18,36))[::-1]]
        m=D.materials.new(f'{name}_{i}');m.use_nodes=True;t=m.node_tree;p=t.nodes['Principled BSDF'].inputs;p['Base Color'].default_value=(.035,.034,.032,1);p['Roughness'].default_value=.08;p['Coat Weight'].default_value=.5
        nz=t.nodes.new('ShaderNodeTexNoise');nz.inputs['Scale'].default_value=60;nz.inputs['Detail'].default_value=4;mr=t.nodes.new('ShaderNodeMapRange');mr.inputs[1].default_value=.35;mr.inputs[2].default_value=.6;t.links.new(nz.outputs[0],mr.inputs[0])
        mm=t.nodes.new('ShaderNodeMath');mm.operation='MULTIPLY';t.links.new(mr.outputs[0],mm.inputs[0]);t.links.new(mm.outputs[0],p['Alpha'])
        K_=[(f-1,0),(f+2,.8)]+([(f+fade[0],.8*fade[1])] if fade else [])
        for fr,v in K_:mm.inputs[1].default_value=v;mm.inputs[1].keyframe_insert('default_value',frame=fr)
        o=mesh(f'{name}_{i:02d}',vs,fs,m);o.location=(x,y,.0025);o.rotation_euler.z=math.radians(a);out.append(o)
    return out

import os,json,sys
LIB=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,LIB);CUES=json.load(open(os.path.join(LIB,'s12cues.json'),encoding='utf-8'))
import text3d as T
CAST=T.CAST
KILL=dict(at=(.15,10.42,1.62),size=.178,lines=[4,2,3],lead=1.25,glow=.6)
def F(t):return int(round(t*30))+1
font=T.font
def cast_mat(who,glow=None):
    """render script"""
    c=CAST[who];return mat(f'字_{who}_{glow}',c['color'],.45,emit=.5 if glow is None else glow)
def glyph(name,s,size,who,m=None,fnt=None,depth=.10,spacing=1.):
    """render script"""
    c=D.curves.new(name,'FONT');c.body=s;c.font=font(fnt or CAST[who]['font']);c.size=size;c.extrude=size*depth/2;c.bevel_depth=size*.008;c.bevel_resolution=1;c.resolution_u=6;c.space_character=spacing
    o=D.objects.new(name,c);bpy.context.scene.collection.objects.link(o);c.materials.append(m or cast_mat(who));return o
def width(o):
    bpy.context.view_layer.update();return o.dimensions.x
def say(who,cue,at,face=0,size=.16,lines=None,out=None,align='CENTER',lead=1.25,tilt=0,sub=None,seed=0,enter=None,shift=0,leave='fade',**kw):
    """render script"""
    L=say_line(who,cue,at,face,size,lines,align,lead,tilt,sub,seed,enter,shift,**kw)
    if out:L.leave(out,leave)
    return L.root,[c['o'] for c in L.chars]
def say_line(who,cue,at,face=0,size=.16,lines=None,align='CENTER',lead=1.25,tilt=0,sub=None,seed=0,enter=None,shift=0,words=None,**kw):
    """render script"""
    W=CUES[cue]['words'];W=W[words[0]:words[1]] if words else W;lines=lines or [len(W)];t=[];k=0
    for n in lines:t.append(''.join(w+(' ' if w.isascii() else '') for w,_,_ in W[k:k+n]).rstrip());k+=n
    f=[(w,F(a+shift)) for w,a,_ in W];end=F(W[-1][2]+shift)
    L=T.speak(who,'\n'.join(t),en=sub or '',start=f[0][1],dur=max(8,end-f[0][1],math.ceil((sum(1 if ord(q)>255 else .35 for q in ''.join(t))/6+.65)*30)),words=f,loc=at,rot=(math.radians(90+tilt),0,math.radians(face)),size=size,width=60,align=align,line=lead,seed=seed+1,enter=enter,**kw)
    if who=='翁老板':
        for c in L.chars:c['o'].data.offset=.011
    return L

TUBE=(.30,10.62,1.98)
def teaset():
    """render script"""
    from props import teaware as TW
    import blueline,s12liquid as W
    O=D.objects;C=bpy.context
    if O['盖碗'].data.name.startswith('盖碗_碗'):return
    O['盖碗'].data.name='旧茶具'
    TW.dress([o.name for o in O if o.name not in('茶杯_客1','茶杯_客2')])
    if not O['盖碗'].data.name.startswith('盖碗_碗'):raise RuntimeError('茶具没换上')

    lid=O['盖碗_盖'];lid.data=lid.data.copy();dr=[c for c in lid.children if c.name.startswith('盖上水珠')]
    if dr:
        for c in dr:c.data=c.data.copy();c.driver_remove('hide_render');c.driver_remove('hide_viewport')
        with C.temp_override(active_object=lid,object=lid,selected_objects=[lid,*dr],selected_editable_objects=[lid,*dr]):bpy.ops.object.join()
    v=Vector((.0006,0,TW.LID));lid.data.transform(Matrix.Translation(v));lid.location-=v

    jug=O['公道杯'];tea,bub=TW.tea,TW.bubbles
    def dry(inner,*a,**k):m,_,inf=tea(inner,*a,**k);return m,float(inner[-1,1]),{**inf,'R':1e-6}
    try:TW.tea,TW.bubbles=dry,(lambda *a,**k:None);g=TW.pitcher()[0][1]
    finally:TW.tea,TW.bubbles=tea,bub
    jug.data=g;C.view_layer.update();z=jug.matrix_world@Vector((0,0,.0375));W.jug_tea(jug,z,name='公道杯里的茶');TW._follow(O['公道杯里的茶'],jug)

    with D.libraries.load(os.path.join(os.path.dirname(LIB),'sets','cup_p02.blend'),link=False) as (a,b):b.meshes=['茶杯_杯身']
    import bmesh;me=b.meshes[0];q=bmesh.new();q.from_mesh(me);r=min(v.co.xy.length for v in q.verts);V=[v for v in q.verts if v.co.xy.length<r*1.05];h=max(v.co.z for v in V)
    c={round(math.atan2(v.co.y,v.co.x)*200):v for v in V if v.co.z>h-.0004};c={k:v for k,v in c.items() if not(k==-628 and 628 in c)}
    f=q.faces.new([c[k] for k in sorted(c)]);f.smooth=True;f.normal_update()
    q.to_mesh(me);q.free()
    for n in('茶杯_客1','茶杯_客2'):o=O[n];o.modifiers.clear();o.data=me;o.location.z-=.0005
    blueline.paint();C.view_layer.update()
def dress(where):
    """render script"""
    import glob,importlib
    for p in sorted(glob.glob(os.path.join(LIB,'s13_dress_*.py'))):
        n=os.path.basename(p)[:-3]
        try:
            m=importlib.import_module(n)
            if getattr(m,'WHERE','basement') in(where,'both'):m.apply()
        except Exception as e:
            if os.environ.get('FILM_STRICT'):raise
            print('！！道具没装上',n,repr(e)[:300])
def bring(blend,collection=None,objects=(),materials=()):
    """render script"""
    out={}
    with D.libraries.load(os.path.join(os.path.dirname(LIB),'sets',blend),link=False) as (a,b):
        b.collections=[c for c in a.collections if c==collection];b.objects=[o for o in a.objects if o in objects];b.materials=[m for m in a.materials if m in materials]
    for c in b.collections:
        bpy.context.scene.collection.children.link(c);out.update({o.name:o for o in c.all_objects})
    for o in b.objects:bpy.context.scene.collection.objects.link(o);out[o.name]=o
    for m in b.materials:out[m.name]=m
    return out
def look(frames,table=1.,room=1.,hide=(),fill=.03,avoid=()):
    """render script"""
    import look as LK
    O=D.objects;S=bpy.context.scene;O['账本2'].location.x+=.19;O['账本2'].rotation_euler.z+=.13;S.view_settings.exposure=.5
    for n in ('墙上的羽绒服1','墙上的羽绒服2','墙上的羽绒服3','纸巾','纸巾盒',*hide):
        if n in O:O[n].hide_render=True
    LK.lowkey(key=['楼梯口灯'],fill=fill*room)

    import dress13 as Q
    Q.table(avoid=[(-.27,9.93,.10),(.55,9.94,.10),(.17,10.37,.10),(-.09,10.30,.10),(.0,10.15,.12),*avoid],money=False);import p02;p02.varnish()
    o,rig=Q.tube(power=26*table);o.data.spread=math.radians(88);o.rotation_euler.x=-.48;p02.softglow(Q.warm(power=9*table))
    for q in O:
        if q.name.startswith('桌上灯管_管'):q.visible_diffuse=False
    g=D.lights.new('电烛光','POINT');g.energy=2.5;g.color=(1,.10,.03);g.shadow_soft_size=.02;e=O.new('电烛光',g);S.collection.objects.link(e);e.location=(-1.55,12.2,.24)
    teaset();dress('basement')
    import chair;chair.place('dining_chair_02')
    return o
def done(cam,haze=.010,wear=.7):
    """render script"""
    import look as LK;keep=[]
    for m in D.materials:
        if m.get('done'):keep.append(m.name)
    soft=[m.name for m in D.materials if any(k in m.name for k in('瓷','盖碗','杯','桌面','手机')) and m.name not in keep and '茶面' not in m.name]
    if soft:LK.wear(.25,only=soft)
    LK.wear(wear,skip=('扫描_桌面','瓜子壳','茶面','流着的茶','茶汤','湿','PRINT','白瓷','陈_',*keep))
    import blueline;blueline.thin()
    if haze:LK.haze(haze,box=((-3.98,-.0,.004),(3.98,12.49,2.41)))
    T.finish(cam)
def tremble(o,frames,amp=.0004,seed=0,mask=None):
    """render script"""
    n=noise(frames+1,seed,9);m=np.interp(np.arange(frames+1),[f for f,_ in mask],[v for _,v in mask]) if mask else np.ones(frames+1)
    for f in range(1,frames+1,2):o.delta_location.z=float(n[f]*amp*m[f]);o.keyframe_insert('delta_location',index=2,frame=f)
def tea(name,at,r,frames,ripple=1.,rings=(),seed=0,color=(.30,.11,.02)):
    """render script"""
    nr,na=26,48;vs=[(0,0,0)]+[(r*i/nr*math.cos(2*math.pi*j/na),r*i/nr*math.sin(2*math.pi*j/na),0) for i in range(1,nr+1) for j in range(na)]
    fs=[(0,1+j,1+(j+1)%na) for j in range(na)]+[(1+(i-1)*na+j,1+i*na+j,1+i*na+(j+1)%na,1+(i-1)*na+(j+1)%na) for i in range(1,nr) for j in range(na)]
    m=mat('茶汤',color,.03,coat=1);o=mesh(name,vs,fs,m,smooth=True);o.location=at
    t=m.node_tree
    nm=D.materials.new('茶面_'+name);nm.use_nodes=True;t=nm.node_tree;p=t.nodes['Principled BSDF'].inputs;p['Base Color'].default_value=(*color,1);p['Roughness'].default_value=.03;p['Coat Weight'].default_value=1
    L=t.links.new;N=t.nodes.new;tc=N('ShaderNodeTexCoord');ln=N('ShaderNodeVectorMath');ln.operation='LENGTH';L(tc.outputs['Object'],ln.inputs[0])
    def M(op,a,b):
        x=N('ShaderNodeMath');x.operation=op
        for i,q in enumerate((a,b)):
            if isinstance(q,(int,float)):x.inputs[i].default_value=q
            elif q is not None:L(q,x.inputs[i])
        return x
    ph=M('MULTIPLY',1.,0.);ph.inputs[0].default_value=0;ph.inputs[1].default_value=1
    ph.inputs[0].keyframe_insert('default_value',frame=1);ph.inputs[0].default_value=frames/30*2*math.pi*7;ph.inputs[0].keyframe_insert('default_value',frame=frames)
    w=M('SINE',M('SUBTRACT',M('MULTIPLY',ln.outputs['Value'],2*math.pi*5/r).outputs[0],ph.outputs[0]).outputs[0],None);a=M('MULTIPLY',w.outputs[0],.12*ripple)
    K_=[(1,.12*ripple)]
    for f,q in rings:K_+=[(f-1,.12*ripple),(f+2,q),(f+28,q*.35),(f+70,.12*ripple)]
    for f,q in K_:a.inputs[1].default_value=q;a.inputs[1].keyframe_insert('default_value',frame=f)
    b=N('ShaderNodeBump');b.inputs['Distance'].default_value=r*.02;b.inputs['Strength'].default_value=1;L(a.outputs[0],b.inputs['Height']);L(b.outputs[0],p['Normal'])
    interp(t);o.data.materials.clear();o.data.materials.append(nm);return o
