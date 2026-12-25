"""render script"""
import bpy,math,json,os,random
from mathutils import Vector,Matrix,Euler,noise
LIB=os.path.dirname(os.path.abspath(__file__));ROOT=os.path.dirname(LIB);FPS=30
S=bpy.context.scene;D=bpy.data;V=Vector
def rnd(seed):return random.Random(seed)
def sm(t):t=max(0,min(1,t));return t*t*(3-2*t)
def O(n):return D.objects[n]
def link(o,parent=None):
    S.collection.objects.link(o)
    if parent:o.parent=parent
    return o
def hide(names,h=True):
    """render script"""
    for n in([names] if isinstance(names,str) else names):
        for q in(D.collections.get(n),D.objects.get(n)):
            if q:q.hide_render=h;q.hide_viewport=h
def begin(frames,exposure=None,blur=True):
    S.frame_start,S.frame_end=1,frames;S.render.fps=FPS;S.render.fps_base=1;S.render.use_motion_blur=blur;S.render.motion_blur_shutter=.5
    if exposure is not None:S.view_settings.exposure=exposure
    S.cycles.volume_step_rate=2;S.frame_set(1)
def fcurves(idb):
    """render script"""
    a=idb.animation_data and idb.animation_data.action
    if not a:return []
    if hasattr(a,'fcurves'):
        try:return list(a.fcurves)
        except Exception:pass
    return [f for l in a.layers for s in l.strips for b in s.channelbags for f in b.fcurves]
def interp(idb,kind='LINEAR'):
    for f in fcurves(idb):
        for k in f.keyframe_points:k.interpolation=kind
def key(idb,path,pairs,kind='BEZIER',index=-1):
    """render script"""
    for f,v in pairs:
        if path.startswith('['):idb[path[2:-2]]=v
        elif index>=0:getattr(idb,path)[index]=v
        else:setattr(idb,path,v)
        idb.keyframe_insert(path,index=index,frame=f) if index>=0 else idb.keyframe_insert(path,frame=f)
    if kind!='BEZIER':
        for fc in fcurves(idb):
            if fc.data_path==path:
                for k in fc.keyframe_points:k.interpolation=kind
def skey(sock,pairs,kind='BEZIER'):
    """render script"""
    for f,v in pairs:sock.default_value=v;sock.keyframe_insert('default_value',frame=f)

def catmull(P,t):
    """render script"""
    n=len(P)
    if t<=P[0][0]:return P[0][1]
    if t>=P[-1][0]:return P[-1][1]
    i=max(j for j in range(n-1) if P[j][0]<=t);t0,p1=P[i];t1,p2=P[i+1];u=(t-t0)/(t1-t0);h=t1-t0
    m1=(p2-P[i-1][1])/(t1-P[i-1][0])*h if i>0 else (p2-p1)*.6
    m2=(P[i+2][1]-p1)/(P[i+2][0]-t0)*h if i+2<n else (p2-p1)*.6
    return (2*u**3-3*u*u+1)*p1+(u**3-2*u*u+u)*m1+(-2*u**3+3*u*u)*p2+(u**3-u*u)*m2
def camera(keys,hand=1.0,fstop=2.8,seed=1,breath=True):
    """render script"""
    c=D.cameras.new('cam');o=link(D.objects.new('cam',c));S.camera=o;c.sensor_width=36;c.clip_start=.003;c.clip_end=5000;c.dof.use_dof=True;c.dof.aperture_fstop=fstop;c.dof.aperture_blades=7
    for k in keys:k.setdefault('mm',35);k.setdefault('roll',0);k['focus']=k.get('focus') or k['to'];k.setdefault('fstop',fstop)
    tr=lambda n:[(k['f'],V(k[n]) if isinstance(k[n],(tuple,list,Vector)) else float(k[n])) for k in keys]
    T={n:tr(n) for n in('at','to','mm','focus','roll','fstop')};o.rotation_mode='QUATERNION';last=None
    N=lambda a,b,f:noise.noise((a*7.3+seed*3.1,b+seed*1.7,f))
    for f in range(S.frame_start-1,S.frame_end+2):
        g=max(S.frame_start,min(S.frame_end,f));p,q,fc=(catmull(T[n],g) for n in('at','to','focus'));mm=catmull(T['mm'],g);t=f/FPS;k=hand*35/max(mm,20)
        p=p+V((N(1,0,t*.45),N(2,0,t*.45),N(3,0,t*.5)))*.012*hand*min(1,(q-p).length)+(V((0,0,.0035*hand*math.sin(t*1.6))) if breath else V((0,0,0)))*min(1,(q-p).length)
        R=(q-p).to_track_quat('-Z','Y')@Euler((math.radians(k*(.55*N(4,0,t*.6)+.16*N(5,0,t*3.1))),math.radians(k*(.55*N(6,0,t*.55)+.16*N(7,0,t*3.4))),math.radians(catmull(T['roll'],g)+hand*.5*N(8,0,t*.4)))).to_quaternion()
        if last and R.dot(last)<0:R.negate()
        last=R;o.location=p;o.rotation_quaternion=R;c.lens=mm;c.dof.focus_distance=max(.01,(fc-p).length);c.dof.aperture_fstop=catmull(T['fstop'],g)
        o.keyframe_insert('location',frame=f);o.keyframe_insert('rotation_quaternion',frame=f);c.keyframe_insert('lens',frame=f);c.dof.keyframe_insert('focus_distance',frame=f);c.dof.keyframe_insert('aperture_fstop',frame=f)
    interp(o);interp(c);return o

WORDS=json.load(open(os.path.join(ROOT,'audio','23_words.json')))
def line(i,start):
    """render script"""
    return [(w,round((start+a)*FPS)+1,round((start+b)*FPS)+1) for w,a,b in WORDS[i]['words'] or []]

FONTS=os.path.join(ROOT,'fonts');CAST=json.load(open(os.path.join(LIB,'cast.json'),encoding='utf-8'));_MISS=json.load(open(os.path.join(FONTS,'missing.json'),encoding='utf-8'))
def font(who=None,ch='字'):
    """render script"""
    c=CAST.get(who) or CAST['标注'];n=c['font'] if ord(ch)>0x2e7f else c['latin']
    if ch in _MISS.get(n,''):n='NotoSansSC-Bold.otf'
    for f in D.fonts:
        if f.get('src')==n:return f
    f=D.fonts.load(os.path.join(FONTS,n));f['src']=n;f.pack();return f
def glyphs(text,who=None,size=.1,depth=.12,bevel=.012,mat=None,at=(0,0,0),rot=(math.pi/2,0,0),align='CENTER',track=.04,name='t',lead=1.25,res=4,fnt=None):
    """render script"""
    root=link(D.objects.new(name+'_root',None));root.location=at;root.rotation_euler=rot;root.empty_display_size=.01;out=[];L=text.split('\n');
    for li,row in enumerate(L):
        x=0;R=[]
        for ch in row:
            if ch==' ':x+=.28*size;continue
            c=D.curves.new(name,'FONT');c.body=ch;c.font=fnt or font(who,ch);c.size=size;c.extrude=depth*size/2;c.bevel_depth=bevel*size if depth else 0;c.bevel_resolution=2;c.resolution_u=res;o=D.objects.new(name,c);link(o);bpy.context.view_layer.update()
            me=D.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()));D.objects.remove(o);D.curves.remove(c);X=[v.co.x for v in me.vertices] or [0,0];Y=[v.co.y for v in me.vertices] or [0,0];cjk=ord(ch)>0x2e7f
            w=size if cjk else max(X)-min(X)+.08*size;ox=0 if cjk else min(X)-.04*size;cx,cy=(min(X)+max(X))/2,(min(Y)+max(Y))/2
            for v in me.vertices:v.co.x-=cx;v.co.y-=cy
            for p in me.polygons:p.use_smooth=False
            if mat:me.materials.append(mat)
            q=link(D.objects.new(f'{name}_{len(out):02d}',me),root);q['ch']=ch;q['line']=li;q['a']=1.0;q['w']=1.0;q['width']=max(X)-min(X);R.append((q,x+cx-ox,cy-li*lead*size));out.append(q);x+=w+track*size
        x-=track*size;dx={'CENTER':-x/2,'LEFT':0,'RIGHT':-x}[align]
        for q,px,py in R:q.location=(px+dx,py,0);q['x']=px+dx
    class G(list):pass
    g=G(out);g.root=root;return g
def timed(gl,tokens,skip='，。！？、“” ；：'):
    """render script"""
    B=[]
    for w,a,b in tokens:
        for j,ch in enumerate(w):
            if ch not in skip:B.append((ch,round(a+(b-a)*j/len(w)),b))
    i=0;last=(1,1)
    for o in gl:
        if o['ch'] in skip:o['in'],o['out']=last;continue
        k=next((j for j in range(i,min(i+4,len(B))) if B[j][0].lower()==o['ch'].lower()),min(i,len(B)-1));o['in'],o['out']=last=B[k][1],B[k][2];i=k+1
    return gl
def prop(o,n,pairs,kind='BEZIER'):key(o,f'["{n}"]',[(f,float(v)) for f,v in pairs],kind)
def born(o,f,end=None):
    """render script"""
    for g,h in((0,True),(f-1,True),(f,False))+(((end,True),) if end else ()):
        o.hide_render=o.hide_viewport=h;o.keyframe_insert('hide_render',frame=g);o.keyframe_insert('hide_viewport',frame=g)
    for c in fcurves(o):
        if c.data_path.startswith('hide'):
            for k in c.keyframe_points:k.interpolation='CONSTANT'
def write_on(gl,mat_ready=True,dur=7):
    """render script"""
    for o in gl:prop(o,'w',[(o['in'],0),(o['in']+dur,1)],'LINEAR');born(o,o['in'])
    return gl
def _mat(name):
    m=D.materials.new(name);m.use_nodes=True;t=m.node_tree;t.nodes.clear();return m,t,t.nodes.new,t.links.new
def _attr(N,n):a=N('ShaderNodeAttribute');a.attribute_type='OBJECT';a.attribute_name=n;return a.outputs['Fac']
def mat_solid(name,col,rough=.35,metal=0,emit=0,trans=0,sss=0,coat=0,ior=1.45):
    """render script"""
    m,t,N,L=_mat(name);b=N('ShaderNodeBsdfPrincipled');o=N('ShaderNodeOutputMaterial');I=b.inputs;I['Base Color'].default_value=(*col[:3],1);I['Roughness'].default_value=rough;I['Metallic'].default_value=metal;I['Transmission Weight'].default_value=trans;I['Subsurface Weight'].default_value=sss;I['Subsurface Scale'].default_value=.01;I['Coat Weight'].default_value=coat;I['IOR'].default_value=ior;I['Emission Color'].default_value=(*col[:3],1)
    if emit:mu=N('ShaderNodeMath');mu.operation='MULTIPLY';mu.inputs[1].default_value=emit;L(_attr(N,'e'),mu.inputs[0]);L(mu.outputs[0],I['Emission Strength'])
    tc=N('ShaderNodeTexCoord');no=N('ShaderNodeTexNoise');no.inputs['Scale'].default_value=90;no.inputs['Detail'].default_value=4;L(tc.outputs['Object'],no.inputs['Vector']);mr=N('ShaderNodeMapRange');mr.inputs[1].default_value=.25;mr.inputs[2].default_value=.75;L(no.outputs[0],mr.inputs[0]);gt=N('ShaderNodeMath');gt.operation='LESS_THAN';L(mr.outputs[0],gt.inputs[0])
    ad=N('ShaderNodeMath');ad.operation='MULTIPLY_ADD';ad.inputs[1].default_value=1.02;ad.inputs[2].default_value=-.005;L(_attr(N,'a'),ad.inputs[0]);L(ad.outputs[0],gt.inputs[1]);tr=N('ShaderNodeBsdfTransparent');mx=N('ShaderNodeMixShader');L(gt.outputs[0],mx.inputs[0]);L(tr.outputs[0],mx.inputs[1]);L(b.outputs[0],mx.inputs[2]);L(mx.outputs[0],o.inputs[0]);return m
def mat_wiped(name='wiped',tint=(.74,.78,.80),dark=1.0):
    """render script"""
    m,t,N,L=_mat(name);g=N('ShaderNodeBsdfPrincipled');g.inputs['Metallic'].default_value=1;g.inputs['Roughness'].default_value=.03;g.inputs['Base Color'].default_value=(*[c*dark for c in tint],1);o=N('ShaderNodeOutputMaterial');tc=N('ShaderNodeTexCoord');sp=N('ShaderNodeSeparateXYZ');L(tc.outputs['Generated'],sp.inputs[0]);no=N('ShaderNodeTexNoise');no.inputs['Scale'].default_value=140;L(tc.outputs['Object'],no.inputs['Vector'])
    a=N('ShaderNodeMath');a.operation='MULTIPLY_ADD';a.inputs[1].default_value=.16;L(no.outputs[0],a.inputs[0]);L(sp.outputs[0],a.inputs[2]);s=N('ShaderNodeMath');s.operation='MULTIPLY';s.inputs[1].default_value=1.2;L(_attr(N,'w'),s.inputs[0]);c=N('ShaderNodeMath');c.operation='LESS_THAN';L(a.outputs[0],c.inputs[0]);L(s.outputs[0],c.inputs[1])
    tr=N('ShaderNodeBsdfTransparent');mx=N('ShaderNodeMixShader');L(c.outputs[0],mx.inputs[0]);L(tr.outputs[0],mx.inputs[1]);L(g.outputs[0],mx.inputs[2]);L(mx.outputs[0],o.inputs[0]);return m
def mat_water(name='wet',tint=(1,1,1),ior=1.33):
    """render script"""
    m,t,N,L=_mat(name);g=N('ShaderNodeBsdfGlass');g.inputs['IOR'].default_value=ior;g.inputs['Roughness'].default_value=0;g.inputs['Color'].default_value=(*tint,1);tr=N('ShaderNodeBsdfTransparent');lp=N('ShaderNodeLightPath');mx=N('ShaderNodeMixShader');o=N('ShaderNodeOutputMaterial');L(lp.outputs['Is Shadow Ray'],mx.inputs[0]);L(g.outputs[0],mx.inputs[1]);L(tr.outputs[0],mx.inputs[2]);L(mx.outputs[0],o.inputs[0]);return m

MIRROR_Y=.0735
MIRROR_ROT=(math.pi/2,0,math.pi);WINDOW_ROT=(math.pi/2,0,0);WATER_Z=.50
def fog_mirror(amount=None,rough=.16,milk=.35):
    """render script"""
    t=D.materials['雾镜'].node_tree;b=max((n for n in t.nodes if n.type=='BSDF_PRINCIPLED'),key=lambda n:n.inputs['Roughness'].default_value);b.inputs['Roughness'].default_value=rough;b.inputs['Metallic'].default_value=1-milk;b.inputs['Base Color'].default_value=(.80,.83,.84,1)
    for n in t.nodes:
        if n.type=='BUMP':n.inputs['Strength'].default_value=.05
    if amount is not None:skey(t.nodes['雾量'].outputs[0],amount) if isinstance(amount,list) else setattr(t.nodes['雾量'].outputs[0],'default_value',amount)
def trickle(p,length,f0,f1,width=.0022,normal=(0,1,0),mat=None,seed=1,head=2.2):
    """render script"""
    r=rnd(seed);n=V(normal).normalized();s=n.cross(V((0,0,1))).normalized();N=36;vs=[];fs=[];mat=mat or mat_wiped('trail%d'%seed);T=[]
    for i in range(N+1):
        t=i/N;w=width*(.55+.45*noise.noise((t*9,seed,0)));x=.6*width*noise.noise((t*4,seed*2.3,5))*4;T.append((t,x))
        for k in(-1,1):vs.append(s*(x+k*w)+V((0,0,-t*length))+n*.0004)
    for i in range(N):fs.append((2*i,2*i+1,2*i+3,2*i+2))
    me=D.meshes.new('trail');me.from_pydata(vs,[],fs);me.materials.append(mat);o=link(D.objects.new('trail',me));o.location=p;o['w']=1.0;o['a']=1.0
    h=blob('dropl',[((0,0,0),width*head),((0,0,width*head*.9),width*head*.72)],None,width*.6);h.data.materials.clear();h.data.materials.append(D.materials.get('wetdrop') or mat_water('wetdrop'));M=0
    for f in range(f0,f1+1):
        u=(f-f0)/max(1,f1-f0);e=u+.09*math.sin(u*math.pi*2*3)*(1-u)*u*2;e=max(M,min(1,e));M=e;o.scale=(1,1,max(1e-4,e));o.keyframe_insert('scale',frame=f);x=next(b for a,b in reversed(T) if a<=e);h.location=V(p)+s*x+V((0,0,-e*length))+n*width*.4;h.keyframe_insert('location',frame=f)
    for q in(o,h):interp(q);q.hide_render=True;q.keyframe_insert('hide_render',frame=f0-1);q.hide_render=False;q.keyframe_insert('hide_render',frame=f0)
    return o,h
def blob(name,balls,mat,res=.012,smooth=5):
    """render script"""
    d=D.metaballs.new(name);d.resolution=d.render_resolution=res;d.threshold=.12
    for c,r in balls:e=d.elements.new();e.co=c;e.radius=r*1.55
    o=link(D.objects.new(name,d));bpy.context.view_layer.update();me=D.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()));D.objects.remove(o);D.metaballs.remove(d);me.materials.clear()
    if mat:me.materials.append(mat)
    me.polygons.foreach_set('use_smooth',[True]*len(me.polygons));o=link(D.objects.new(name,me));o['a']=1.0
    if smooth:q=o.modifiers.new('s','SMOOTH');q.iterations=smooth
    return o
def mat_foam(name='foam23'):
    """render script"""
    if name in D.materials:return D.materials[name]
    m,t,N,L=_mat(name);b=N('ShaderNodeBsdfPrincipled');I=b.inputs;I['Base Color'].default_value=(.93,.95,.95,1);I['Roughness'].default_value=.5;I['Subsurface Weight'].default_value=1;I['Subsurface Scale'].default_value=.02;I['Subsurface Radius'].default_value=(1,1,1);tc=N('ShaderNodeTexCoord');p=None;o=N('ShaderNodeOutputMaterial')
    for sc,st,di in((130,.55,.004),(330,.6,.002)):
        w=N('ShaderNodeTexVoronoi');w.inputs['Scale'].default_value=sc;L(tc.outputs['Object'],w.inputs['Vector']);u=N('ShaderNodeBump');u.invert=True;u.inputs['Strength'].default_value=st;u.inputs['Distance'].default_value=di;L(w.outputs['Distance'],u.inputs['Height'])
        if p:L(p.outputs[0],u.inputs['Normal'])
        p=u
    L(p.outputs[0],I['Normal']);w=N('ShaderNodeTexVoronoi');w.inputs['Scale'].default_value=75;L(tc.outputs['Object'],w.inputs['Vector']);sp=N('ShaderNodeSeparateColor');L(w.outputs['Color'],sp.inputs[0]);c=N('ShaderNodeMath');c.operation='LESS_THAN';ad=N('ShaderNodeMath');ad.operation='MULTIPLY_ADD';ad.inputs[1].default_value=1.02;ad.inputs[2].default_value=-.005;L(_attr(N,'a'),ad.inputs[0]);L(sp.outputs[0],c.inputs[0]);L(ad.outputs[0],c.inputs[1]);tr=N('ShaderNodeBsdfTransparent');mx=N('ShaderNodeMixShader');L(c.outputs[0],mx.inputs[0]);L(tr.outputs[0],mx.inputs[1]);L(b.outputs[0],mx.inputs[2]);L(mx.outputs[0],o.inputs[0]);return m
def tub_water(res=.012,amp=.0012,speed=1.0,rings=(),size=((4.24,5.86),(2.26,2.87)),amp_ring=.004):
    """render script"""
    hide('水面');(x0,x1),(y0,y1)=size;nx,ny=int((x1-x0)/res),int((y1-y0)/res);vs=[(x0+(x1-x0)*i/nx,y0+(y1-y0)*j/ny,0) for j in range(ny+1) for i in range(nx+1)];fs=[(j*(nx+1)+i,j*(nx+1)+i+1,(j+1)*(nx+1)+i+1,(j+1)*(nx+1)+i) for j in range(ny) for i in range(nx)]
    me=D.meshes.new('water23');me.from_pydata(vs,[],fs);me.materials.append(D.materials['洗澡水']);me.polygons.foreach_set('use_smooth',[True]*len(fs));o=link(D.objects.new('water23',me));o.location=(0,0,WATER_Z)
    for k,(sc,a) in enumerate(((.22,amp),(.075,amp*.4))):
        t=D.textures.new('w%d'%k,'CLOUDS');t.noise_scale=sc;e=link(D.objects.new('wE%d'%k,None));q=o.modifiers.new('d%d'%k,'DISPLACE');q.texture=t;q.texture_coords='OBJECT';q.texture_coords_object=e;q.strength=a*2;q.direction='Z'
        for f in(1,S.frame_end):e.location=(5+(.05+.05*k)*speed*f/FPS*(1-2*k),2.5+.03*speed*f/FPS,.09*speed*f/FPS*(1+k));e.keyframe_insert('location',frame=f)
        interp(e)
    for x,y,f,s_ in rings:
        q=o.modifiers.new('ring','WAVE');q.start_position_x,q.start_position_y=x,y;q.time_offset=f;q.lifetime=110;q.damping_time=60;q.speed=.0085;q.width=.055;q.narrowness=70;q.height=amp_ring*s_;q.falloff_radius=.75;q.use_normal=False
    return o
def steam(density=.10,box=((3.5,.1,.06),(7.0,2.95,2.8)),scale=2.2,rise=.12,seed=0,col=(.95,.97,1)):
    """render script"""
    hide('浴室_蒸汽');m,t,N,L=_mat('steam23');o_=N('ShaderNodeOutputMaterial');v=N('ShaderNodeVolumeScatter');v.inputs['Color'].default_value=(*col,1);v.inputs['Anisotropy'].default_value=.45;tc=N('ShaderNodeNewGeometry');mp=N('ShaderNodeMapping');no=N('ShaderNodeTexNoise');no.noise_dimensions='4D';no.inputs['Scale'].default_value=scale;no.inputs['Detail'].default_value=3;mr=N('ShaderNodeMapRange');mr.inputs[1].default_value=.42;mr.inputs[2].default_value=.75;mr.inputs[4].default_value=density
    L(tc.outputs['Position'],mp.inputs[0]);L(mp.outputs[0],no.inputs['Vector']);L(no.outputs[0],mr.inputs[0]);L(mr.outputs[0],v.inputs['Density']);L(v.outputs[0],o_.inputs['Volume'])
    for f in(1,S.frame_end):
        mp.inputs['Location'].default_value=(.03*f/FPS+seed,0,-rise*f/FPS);mp.inputs['Location'].keyframe_insert('default_value',frame=f);no.inputs['W'].default_value=seed+.10*f/FPS;no.inputs['W'].keyframe_insert('default_value',frame=f)
    interp(t);bpy.ops.mesh.primitive_cube_add(size=1);o=bpy.context.object;o.name='steam23';a,b=V(box[0]),V(box[1]);o.location=(a+b)/2;o.scale=b-a;o.data.materials.append(m);o.hide_render=bool(os.environ.get('S23_NOSTEAM'));return o
def area(at,to,e,size=.5,col=(1,1,1),name='fill',cam=False):
    d=D.lights.new(name,'AREA');d.energy=e;d.size=size;d.color=col;o=link(D.objects.new(name,d));o.location=at;o.rotation_euler=(V(to)-V(at)).to_track_quat('-Z','Y').to_euler();o.visible_camera=cam;return o
def finestone(*names,tile=.24,wet=0.):
    """render script"""
    done={}
    for o in [o for o in S.objects if o.type=='MESH' and any(o.name==n or o.name.startswith(n+'.') for n in names)]:
        for sl in o.material_slots:
            m=sl.material
            if not m or not m.node_tree:continue
            if m.name in done:sl.link='OBJECT';sl.material=done[m.name];continue
            src=m;m=m.copy();done[src.name]=m;t=m.node_tree;N,L=t.nodes.new,t.links.new;b=next((n for n in t.nodes if n.type=='BSDF_PRINCIPLED'),None)
            if not b:continue
            g=N('ShaderNodeNewGeometry');mp=N('ShaderNodeMapping');mp.inputs['Scale'].default_value=(1/tile,)*3;mp.inputs['Rotation'].default_value=(.31,.17,.73);L(g.outputs['Position'],mp.inputs['Vector'])
            w=N('ShaderNodeTexNoise');w.inputs['Scale'].default_value=3;L(g.outputs['Position'],w.inputs['Vector']);ad=N('ShaderNodeVectorMath');ad.operation='MULTIPLY_ADD';ad.inputs[1].default_value=(.35,)*3;L(w.outputs['Color'],ad.inputs[0]);L(mp.outputs[0],ad.inputs[2])
            im=N('ShaderNodeTexImage');im.image=D.images.load(os.path.join(os.path.dirname(os.path.abspath(__file__)),'tex23','marble_white_4k.jpg'),check_existing=True);im.projection='BOX';im.projection_blend=.25;L(ad.outputs[0],im.inputs['Vector'])
            def M(op,a,c,d=None):
                n=N('ShaderNodeMath');n.operation=op
                for i,v in enumerate((a,c,d)):
                    if v is None:continue
                    if isinstance(v,(int,float)):n.inputs[i].default_value=v
                    else:L(v,n.inputs[i])
                return n.outputs[0]
            def nz(sc,det=4):n=N('ShaderNodeTexNoise');n.inputs['Scale'].default_value=sc;n.inputs['Detail'].default_value=det;L(g.outputs['Position'],n.inputs['Vector']);return n.outputs[0]
            def vo(sc,feat='F1'):n=N('ShaderNodeTexVoronoi');n.feature=feat;n.inputs['Scale'].default_value=sc;L(g.outputs['Position'],n.inputs['Vector']);return n.outputs[0]
            lum=N('ShaderNodeRGBToBW');L(im.outputs[0],lum.inputs[0]);fine=M('MULTIPLY_ADD',lum.outputs[0],.75,.42);cr=vo(900);fine=M('MULTIPLY',fine,M('MULTIPLY_ADD',cr,.16,.92))
            pit=M('MULTIPLY',M('LESS_THAN',vo(420),.17),M('GREATER_THAN',nz(60),.56));edge=vo(38,'DISTANCE_TO_EDGE');hair=M('MULTIPLY',M('LESS_THAN',edge,.012),M('GREATER_THAN',nz(14),.57))
            k=M('SUBTRACT',fine,M('MULTIPLY_ADD',pit,.30,M('MULTIPLY',hair,.22)));k=M('MULTIPLY',k,1-.35*wet);bc=b.inputs['Base Color'];mx=N('ShaderNodeVectorMath');mx.operation='SCALE'
            if bc.is_linked:L(bc.links[0].from_socket,mx.inputs[0])
            else:mx.inputs[0].default_value=bc.default_value[:3]
            L(k,mx.inputs['Scale']);L(mx.outputs[0],bc)
            r=b.inputs['Roughness'];r0=r.links[0].from_socket if r.is_linked else r.default_value;L(M('MULTIPLY',M('ADD',r0,M('MULTIPLY_ADD',nz(35),.24,M('MULTIPLY_ADD',pit,.3,-.10))),1-.6*wet),r)
            bp=N('ShaderNodeBump');bp.inputs['Strength'].default_value=.35;bp.inputs['Distance'].default_value=.00025;L(M('SUBTRACT',M('MULTIPLY_ADD',lum.outputs[0],.5,M('MULTIPLY',cr,.15)),M('ADD',pit,M('MULTIPLY',hair,.6))),bp.inputs['Height'])
            if b.inputs['Normal'].is_linked:L(b.inputs['Normal'].links[0].from_socket,bp.inputs['Normal'])
            L(bp.outputs[0],b.inputs['Normal']);sl.link='OBJECT';sl.material=m
    return list(done.values())
