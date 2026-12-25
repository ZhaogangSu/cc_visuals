

import bpy,math,random,os,json,sys
from mathutils import Vector,Matrix,Quaternion
D=bpy.data;FPS=30
HERE=os.path.dirname(os.path.abspath(__file__));ROOT=os.path.dirname(HERE)
def sm(t): t=max(0.,min(1.,t));return t*t*t*(t*(6*t-15)+10)
def setup(n):
    S=bpy.context.scene;S.render.fps=FPS;S.frame_start=1;S.frame_end=n;S.render.use_motion_blur=True;S.render.motion_blur_shutter=.5
    if D.objects.get('钟_分针'):
        try: t0={'12-52':0,'12-53':28,'12-54':48,'12-55':69,'12-56':101,'12-57':126}.get(os.path.basename(os.path.dirname(os.path.abspath(sys.argv[sys.argv.index('-P')+1]))),0)
        except (ValueError,IndexError): t0=0
        T0=3600+44*60+t0
        for nm,per in(('钟_时针',43200),('钟_分针',3600),('钟_秒针',60)):
            o=D.objects.get(nm)
            if not o: continue
            o.animation_data_clear()
            for i in range(n//FPS+2):
                o.rotation_euler.z=-math.tau*(T0+i)/per;o.keyframe_insert('rotation_euler',index=2,frame=1+i*FPS-3);o.keyframe_insert('rotation_euler',index=2,frame=1+(i+1)*FPS-4)
    return S
def fbm(n,hz,seed,oct=3):
    R=random.Random(seed);out=[0.]*n;amp=1.;tot=0.
    for o in range(oct):
        k=[R.uniform(-1,1) for _ in range(int(n/FPS*hz)+6)]
        for i in range(n):
            x=i/FPS*hz;j=int(x);u=x-j;a,b,c,d=k[j],k[j+1],k[j+2],k[j+3]
            out[i]+=amp*(b+.5*u*(c-a+u*(2*a-5*b+4*c-d+u*(3*(b-c)+d-a))))
        tot+=amp;amp*=.45;hz*=2.1
    return [v/tot for v in out]
def path(keys,t,ease=False):
    ks=sorted(keys,key=lambda k:k[0])
    if len(ks[0][1])==1: return Vector((path([(a,(b[0],0.)) for a,b in ks],t)[0],0.))
    if t<=ks[0][0]: return Vector(ks[0][1])
    if t>=ks[-1][0]: return Vector(ks[-1][1])
    i=max(j for j in range(len(ks)) if ks[j][0]<=t);i=min(i,len(ks)-2)
    P=lambda j:Vector(ks[max(0,min(len(ks)-1,j))][1]);T=lambda j:ks[max(0,min(len(ks)-1,j))][0]
    def tan(j):
        if j<=0 or j>=len(ks)-1: return Vector((0,)*len(P(0)))
        return (P(j+1)-P(j-1))/max(1e-6,T(j+1)-T(j-1))
    h=T(i+1)-T(i);u=(t-T(i))/h;a,b=P(i),P(i+1);m,k=tan(i)*h,tan(i+1)*h
    return a*(2*u**3-3*u*u+1)+m*(u**3-2*u*u+u)+b*(-2*u**3+3*u*u)+k*(u**3-u*u)
def cam(n,pos,look,lens=35,focus=None,fstop=2.8,shake=1.,roll=0,seed=1,name='CAM'):
    """render script"""
    S=bpy.context.scene;c=D.cameras.new(name);o=D.objects.new(name,c);S.collection.objects.link(o);S.camera=o
    c.clip_start=.004;c.clip_end=400;c.dof.use_dof=True;c.dof.aperture_fstop=fstop;c.sensor_width=36
    o.rotation_mode='QUATERNION';N=[fbm(n,.45,seed*10+i) for i in range(6)];q0=None
    for f in range(1,n+1):
        t=(f-1)/FPS;i=f-1;p=path(pos,t);l=path(look,t);q=(l-p).to_track_quat('-Z','Y')
        d=(l-p).length;amp=min(1.,d/1.2)*shake
        p2=p+Vector((N[0][i],N[1][i],N[2][i]))*.010*amp
        q=q@Quaternion((1,0,0),math.radians(N[3][i]*.45*shake))@Quaternion((0,1,0),math.radians(N[4][i]*.45*shake))@Quaternion((0,0,1),math.radians(N[5][i]*.5*shake+(roll if not isinstance(roll,list) else path(roll,t)[0])))
        if q0 and q0.dot(q)<0: q.negate()
        q0=q;o.location=p2;o.rotation_quaternion=q;o.keyframe_insert('location',frame=f);o.keyframe_insert('rotation_quaternion',frame=f)
        c.lens=lens if not isinstance(lens,list) else path(lens,t)[0]
        if isinstance(lens,list): c.keyframe_insert('lens',frame=f)
        fp=path(focus,t) if focus else l;c.dof.focus_distance=max(.01,(q.inverted()@(fp-p2)).z*-1);c.dof.keyframe_insert('focus_distance',frame=f)
    return o
def key(o,prop,ks,interp='BEZIER',index=-1):
    for t,v in ks: setattr(o,prop,v);o.keyframe_insert(prop,frame=1+t*FPS,index=index)
def times(take):
    take=take.replace('12-1','12-5')
    return json.load(open(os.path.join(ROOT,'takes',take,'times.json')))
def steam(loc,h=.16,w=.05,strength=.5,seed=1,n=600,off=None,name='steam'):
    """render script"""
    m=D.materials.new(name);m.use_nodes=True;nt=m.node_tree;nt.nodes.clear();N=nt.nodes.new;L=nt.links.new
    out=N('ShaderNodeOutputMaterial');mix=N('ShaderNodeMixShader');tr=N('ShaderNodeBsdfTransparent');df=N('ShaderNodeEmission');df.inputs[0].default_value=(.8,.87,.95,1);df.inputs[1].default_value=.55
    uv=N('ShaderNodeTexCoord');mp=N('ShaderNodeMapping');no=N('ShaderNodeTexNoise');no.inputs['Scale'].default_value=2.2;no.inputs['Detail'].default_value=4;no.inputs['Distortion'].default_value=1.2
    mp.inputs['Scale'].default_value=(1.6,1.,1);L(uv.outputs['UV'],mp.inputs[0]);L(mp.outputs[0],no.inputs[0])
    rp=N('ShaderNodeValToRGB');rp.color_ramp.elements[0].position=.50;rp.color_ramp.elements[1].position=.78;L(no.outputs[0],rp.inputs[0])
    sx=N('ShaderNodeSeparateXYZ');L(uv.outputs['UV'],sx.inputs[0]);M=lambda op,a,b:(lambda q:(setattr(q,'operation',op),L(a,q.inputs[0]) if hasattr(a,'links') else setattr(q.inputs[0],'default_value',a),L(b,q.inputs[1]) if hasattr(b,'links') else setattr(q.inputs[1],'default_value',b),q.outputs[0])[-1])(N('ShaderNodeMath'))
    ex=M('MULTIPLY',M('MULTIPLY',sx.outputs[0],M('SUBTRACT',1.,sx.outputs[0])),4.);ey=M('MULTIPLY',M('MULTIPLY',M('MINIMUM',M('MULTIPLY',sx.outputs[1],8.),1.),M('SUBTRACT',1.,sx.outputs[1])),1.)
    s=N('ShaderNodeValue');s.outputs[0].default_value=strength
    if off: key(s.outputs[0],'default_value',[(0,strength),(off[0],strength),(off[1],0.)])
    fac=M('MULTIPLY',M('MULTIPLY',M('MULTIPLY',rp.outputs[0],M('POWER',ex,1.5)),ey),s.outputs[0]);L(fac,mix.inputs[0]);L(tr.outputs[0],mix.inputs[1]);L(df.outputs[0],mix.inputs[2]);L(mix.outputs[0],out.inputs[0])
    lo=mp.inputs['Location']
    for f,y in((1,0.),(n,-n/FPS*.42)): lo.default_value=(seed*3.1,y,seed*1.7);lo.keyframe_insert('default_value',frame=f)
    act=nt.animation_data.action
    for fc in [fc for l in act.layers for st in l.strips for cb in st.channelbags for fc in cb.fcurves if 'Mapping' in fc.data_path]:
        for k in fc.keyframe_points:k.interpolation='LINEAR'
    r=[]
    for a in(20,110):
        me=D.meshes.new(name);me.from_pydata([(-w/2,0,0),(w/2,0,0),(w*.8,0,h),(-w*.8,0,h)],[],[(0,1,2,3)]);u=me.uv_layers.new()
        for i,c in enumerate(((0,0),(1,0),(1,1),(0,1))):u.data[i].uv=c
        o=D.objects.new(name,me);bpy.context.scene.collection.objects.link(o);o.location=loc;o.rotation_euler.z=math.radians(a);me.materials.append(m);o.visible_shadow=False;r.append(o)
    return r
LAMPS={'后右':'日光灯光.006','后左':'日光灯光.005','会闪':'会闪的那盏','中左':'日光灯光.004','案板右':'日光灯光.003','案板左':'日光灯光.002','前右':'日光灯光.001','前左':'日光灯光'}
HIDE=('墙上的羽绒服1','墙上的羽绒服2','墙上的羽绒服3','箱里的枪1','箱里的枪2')
TUBES=('灯管亮','灯管会闪','灯管_会闪','灯管暖')
def varnish():
    """render script"""
    m=D.materials.get('扫描_桌面')
    if not m or m.node_tree.nodes.get('VARN'): return m
    nt=m.node_tree;N=nt.nodes;L=nt.links;b=N['Principled BSDF'];P=b.inputs
    lk=P['Base Color'].links[0].from_socket
    g=N.new('ShaderNodeGamma');g.name='VARN';g.inputs[1].default_value=1.25;L.new(lk,g.inputs[0])
    x=N.new('ShaderNodeMix');x.data_type='RGBA';x.blend_type='MULTIPLY';x.inputs[0].default_value=1;L.new(g.outputs[0],x.inputs[6]);x.inputs[7].default_value=(.95,.50,.36,1);L.new(x.outputs[2],P['Base Color'])
    ge=N.new('ShaderNodeNewGeometry')
    def noise(sc,scale,det=3,dist=0):
        mp=N.new('ShaderNodeMapping');mp.inputs['Scale'].default_value=scale;L.new(ge.outputs['Position'],mp.inputs[0]);n=N.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value=sc;n.inputs['Detail'].default_value=det;n.inputs['Distortion'].default_value=dist;L.new(mp.outputs[0],n.inputs[0]);return n.outputs[0]
    def rng(s_,a,b_,c,d):
        r=N.new('ShaderNodeMapRange');r.interpolation_type='SMOOTHSTEP';L.new(s_,r.inputs[0])
        for i,v in enumerate((a,b_,c,d)): r.inputs[i+1].default_value=v
        return r.outputs[0]
    def add(a,b_):
        q=N.new('ShaderNodeMath');q.operation='ADD';q.use_clamp=True;L.new(a,q.inputs[0]);L.new(b_,q.inputs[1]);return q.outputs[0]
    hand=rng(noise(7,(1,1.6,1),4,1.2),.54,.70,.0,.05);worn=rng(noise(2.3,(1,1,1),5,.6),.56,.72,.0,.09)
    P['Coat Weight'].default_value=.45;P['Coat IOR'].default_value=1.5;P['Coat Tint'].default_value=(1,.93,.84,1)
    r=add(hand,worn);bs=N.new('ShaderNodeMath');bs.operation='ADD';L.new(r,bs.inputs[0]);bs.inputs[1].default_value=.045;L.new(bs.outputs[0],P['Coat Roughness'])
    bp=None
    for sc,st,k in((60,(1,30,1),.12),(48,(26,1.5,1),.10)):
        q=N.new('ShaderNodeBump');q.inputs['Distance'].default_value=.00025;q.inputs['Strength'].default_value=k;L.new(rng(noise(sc/10,st,2,.3),.60,.66,0,1),q.inputs['Height'])
        if bp: L.new(bp.outputs[0],q.inputs['Normal'])
        bp=q
    L.new(bp.outputs[0],P['Coat Normal'])
    P['Specular IOR Level'].default_value=.08
    return m
def litter(avoid=(),seed=21,box=(-.55,9.80,1.0,10.22)):
    """render script"""
    R=random.Random(seed);S=bpy.context.scene
    for o in list(D.objects):
        if o.name.startswith('碎屑'): o.hide_render=True
    def shell(col,name):
        V=[];F=[];n=8
        for i in range(n+1):
            u=i/n;w=math.sin(math.pi*u**.8)*.5
            for j in range(5):
                a=(j/4-.5)*2;V.append(((u-.5)*.0125,a*w*.0066,(1-a*a)*w*.0034+.0002))
        for i in range(n):
            for j in range(4): k=i*5+j;F.append((k,k+1,k+6,k+5))
        me=D.meshes.new(name);me.from_pydata(V,[],F);me.shade_smooth();m=D.materials.new(name);m.use_nodes=True;P=m.node_tree.nodes['Principled BSDF'].inputs;P['Base Color'].default_value=(*col,1);P['Roughness'].default_value=.5;me.materials.append(m);return me
    A=shell((.055,.045,.038),'瓜子壳_外');B=shell((.42,.35,.25),'瓜子壳_里')
    f=os.path.join(ROOT,'sets','cup_p02.blend');leaf=[]
    if os.path.exists(f):
        with D.libraries.load(f,link=False) as (a,b): b.collections=[c for c in a.collections if c=='散茶']
        leaf=[o.data for c in b.collections for o in c.all_objects if o.type=='MESH' and '叶' in o.name]
    cl=[(R.uniform(box[0],box[2]),R.uniform(box[1],box[3]),R.uniform(.012,.045)) for _ in range(9)]
    def put(me,x,y,flip):
        if any((x-a)**2+(y-c)**2<r*r for a,c,r in avoid): return
        o=D.objects.new('桌上碎壳',me);S.collection.objects.link(o);o.location=(x,y,.7352+(.0036 if flip else 0));o.rotation_euler=(math.pi*flip+R.gauss(0,.25),R.gauss(0,.2),R.random()*6.28);o.scale=(R.uniform(.8,1.1),)*3
    for k in range(80):
        x,y,r=cl[k%6];flip=R.random()<.45;put(B if flip else A,R.gauss(x,r),R.gauss(y,r),flip)
    for k in range(34 if leaf else 0): x,y,r=cl[6+k%3];put(R.choice(leaf),R.gauss(x,r*1.6),R.gauss(y,r*1.6),0)
def dress(avoid=(),money=False,tea=True,floor=True):
    """render script"""
    import dress13 as Q
    Q.table(avoid=avoid,money=money);varnish()
    if floor: Q.floor()
    if tea:
        from props import teaware as TW
        for q in('盖碗',):
            o=D.objects.get(q)
            if o and o.data.name.split('.')[0]=='盖碗': o.data.name='旧茶具'
        done=TW.dress()
        if '盖碗' not in done: print('PV !! 茶具没换上')
        import blueline;blueline.paint()
        return TW
def softglow(W):
    """render script"""
    W.visible_glossy=False;ar=W.data.size**2;l=D.lights.new('暖光倒影','AREA');l.shape='RECTANGLE';l.size=.50;l.size_y=.40;l.color=W.data.color;l.use_nodes=True
    o=D.objects.new('暖光倒影',l);bpy.context.scene.collection.objects.link(o);o.location=W.location;o.rotation_euler=W.rotation_euler
    o.visible_camera=o.visible_diffuse=o.visible_volume_scatter=False
    nt=l.node_tree;N=nt.nodes.new;L=nt.links.new;em=next(q for q in nt.nodes if q.type=='EMISSION')
    g=N('ShaderNodeNewGeometry');a=N('ShaderNodeVectorMath');a.operation='SUBTRACT';a.inputs[1].default_value=(.5,.5,0);b=N('ShaderNodeVectorMath');b.operation='MULTIPLY';b.inputs[1].default_value=(1,1,0)
    c=N('ShaderNodeVectorMath');c.operation='LENGTH';m=N('ShaderNodeMapRange');m.interpolation_type='SMOOTHERSTEP'
    for i,v in enumerate((0.,.5,1.,0.)): m.inputs[i+1].default_value=v
    L(g.outputs['Parametric'],a.inputs[0]);L(a.outputs[0],b.inputs[0]);L(b.outputs[0],c.inputs[0]);L(c.outputs['Value'],m.inputs[0]);L(m.outputs[0],em.inputs['Strength'])
    d=l.driver_add('energy').driver;d.type='SCRIPTED';v=d.variables.new();v.name='w';v.targets[0].id_type='LIGHT';v.targets[0].id=W.data;v.targets[0].data_path='energy';d.expression=f'w*{.3/ar*l.size*l.size_y:.5f}'
    return o
def film(cam=None,focus=None,n=None,key=True,power=24.,fill=.03,warm=9.,haze=.010,wear=.7,depth=.3,skip=(),spread=88,tilt=-.48,glow=True,**kw):
    """render script"""
    import look,dress13 as Q
    S=bpy.context.scene
    for h in HIDE:
        o=D.objects.get(h)
        if o: o.hide_render=o.hide_viewport=True
    K=W=None
    if key:
        K,_=Q.tube(loc=(key if isinstance(key,tuple) else (.05,11.02,1.62)),power=power)
        K.data.spread=math.radians(spread);K.rotation_euler.x=tilt
        for o in D.objects:
            if o.name.startswith('桌上灯管_管'): o.visible_diffuse=False
    if warm: W=Q.warm(power=warm)
    old={o.name for o in S.objects if o.type=='LIGHT' and (o.name.startswith('日光灯光') or o.name in('会闪的那盏','楼上透下来的光','楼梯口灯'))}
    look.lowkey(key=[o.name for o in S.objects if o.type=='LIGHT' and o.name not in old] or ('没有',),fill=fill)
    for m in TUBES:
        x=D.materials.get(m)
        if x and 'Principled BSDF' in x.node_tree.nodes: x.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value=.25
    if wear:
        soft=[m.name for m in D.materials if any(k in m.name for k in('瓷','盖碗','杯','手机'))]
        if soft: look.wear(.25,only=soft,skip=skip)
        look.wear(wear,skip=(*skip,'扫描_桌面','瓜子壳'))
    if haze: look.haze(haze,box=((-3.4,-.5,0),(3.4,12.6,2.6)))
    if cam and focus is not None: look.camera(cam,focus=focus,depth=depth,frames=(1,n) if n else None)
    if W and glow: softglow(W)
    import blueline,slab;blueline.thin(.63);slab.edge()
    return K,W
def mood(*a,**k): pass
def say(line,part,en='',**kw):
    """render script"""
    import text3d as T,re
    fr=lambda t:1+t*FPS
    src=line['en'] or line['zh'];want=en if line['en'] else part
    nz=lambda s:re.sub(r'\s','',s);full=nz(src);w=nz(want);p=full.find(w)
    if p<0: raise ValueError('不是原文里连着的一段: '+want)
    q=0;W=[]
    for x,a,b in line['words']:
        x=nz(x)
        if q+len(x)>p and q<p+len(w):
            y=x[max(0,p-q):p+len(w)-q];W.append((y,fr(a),fr(b)))
        q+=len(x)
    st,ed=W[0][1],W[-1][2];ww=[(a,b) for a,b,_ in W]
    if line['en']: return T.speak(line['who'],part,en=en,start=kw.pop('start',st),dur=ed-st,words_en=ww,**kw)
    return T.speak(line['who'],part,start=kw.pop('start',st),dur=ed-st,words=ww,**kw)
def subs(take,cam):
    """render script"""
    import text3d as T
    fr=lambda t:1+round(t*FPS)
    for l in times(take)['lines']:
        if l['who']=='旁白': T.narr(l['zh'],fr(l['start']),fr(l['end']))
        else: T.CUES.append({'k':'line','who':l['who'],'zh':l['zh'],'en':l['en'],'f0':fr(l['start']),'f1':fr(l['end'])})
    T.finish(cam)
