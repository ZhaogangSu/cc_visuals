"""render script"""
import bpy,math,random,json,os,sys
from mathutils import Vector,Matrix,Euler,Quaternion
HERE=os.path.dirname(os.path.abspath(__file__));CL=os.path.dirname(HERE);SETS=os.path.join(CL,'sets');sys.path.insert(0,os.path.join(CL,'lib'))
import text3d as T
FPS=30;TABLE=Vector((-1.55,6.3,.66));CART=Vector((.9,6.3,.77));PHONE_HOME=Vector((-1.55,6.0,.80))
D=bpy.data
HERO_CASKET=True
SQUEEZE=1.0
def F(sec): return int(round(sec*SQUEEZE*FPS))+1
def sc(): return bpy.context.scene
def upd(): bpy.context.view_layer.update()
def ob(n): return D.objects[n]
def link(o,coll='S17'):
    c=D.collections.get(coll) or D.collections.new(coll)
    if c.name not in sc().collection.children: sc().collection.children.link(c)
    c.objects.link(o);return o
def curves(idb):
    ad=idb.animation_data
    if not ad or not ad.action: return []
    out=[]
    for l in ad.action.layers:
        for s in l.strips:
            for b in s.channelbags: out+=list(b.fcurves)
    return out
def key(idb,path,frame,value=None,index=-1,interp='BEZIER'):
    """render script"""
    if value is not None:
        if index>=0: getattr(idb,path)[index]=value
        else: setattr(idb,path,value)
    idb.keyframe_insert(path,index=index,frame=frame)
    if interp!='BEZIER':
        for fc in curves(idb):
            if fc.data_path==path and(index<0 or fc.array_index==index):
                for k in fc.keyframe_points:
                    if abs(k.co.x-frame)<.01: k.interpolation=interp
def vis(o,frame,on):
    for x in(o if isinstance(o,(list,tuple)) else[o]): key(x,'hide_render',frame,not on,interp='CONSTANT')
def ease(t): t=max(0,min(1,t));return t*t*(3-2*t)

def start(frames,cart_dressed=False,hearse=True,lid=0.0,mattress=True,velvet=True,board=True,casket='table'):
    """render script"""
    S=sc();S.frame_start=1;S.frame_end=frames;S.render.fps=FPS;S.render.use_motion_blur=True;S.render.motion_blur_shutter=.5
    for i in (0,1,3,4): D.lights[f'顶灯_{i}']['满']=D.lights[f'顶灯_{i}'].energy
    exec(D.texts['market_switch'].as_string(),globals());globals()['场'](17,'后' if cart_dressed else '前')
    with D.libraries.load(os.path.join(SETS,'hearse_casket.blend')) as(a,b): b.collections=['CASKET','PHONE_CHEN','CASKET_CRANK']+(['HEARSE'] if hearse else [])
    for c in b.collections: S.collection.children.link(c)
    if hearse:
        ob('DEFROST_REAR').hide_render=True;ob('DOOR_REAR').rotation_euler.z=-1.75
    r=ob('CASKET_ROOT');r.location=TABLE if casket=='table' else (0,2.05,.75)
    if HERO_CASKET:
        sys.path.insert(0,os.path.join(os.path.dirname(HERE),'lib'));import swap_casket;swap_casket.swap()
        for o in [x for x in D.objects if x.name.endswith('~old')]: D.objects.remove(o,do_unlink=True)
        r=ob('CASKET_ROOT')
    if casket is None:
        for o in D.collections['CASKET'].all_objects: o.hide_render=True
    upd();setlid(lid)
    if lid<.02 or not mattress: hide(D.collections['CASKET_THROW'].all_objects)
    if not mattress: hide(D.collections['CASKET_MATTRESS'].all_objects)
    if not velvet: hide([ob('VELVET_SHEET')]+[o for o in D.objects if o.name.startswith('TACK_')])
    if not board: hide([o for o in D.objects if o.parent==ob('PINE_BOARD_ROOT')])
    for k in('ring','talk'):
        i=D.images.get(f'screen_{k}.png')
        if i:
            j=D.images.load(os.path.join(HERE,f'screen_{k}.png'));j.colorspace_settings.name=i.colorspace_settings.name;i.user_remap(j)
    p=ob('PHONE_ROOT');p.location=PHONE_HOME;hide(p.children_recursive);hide([ob('CRANK')])
    for n in('停车场','警车','飘雪','灯光_室外','灯光_门外','门外东西','法医白车','灯光_面包车大灯','分镜机位'):
        if n in D.collections: D.collections[n].hide_render=True;D.collections[n].hide_viewport=True
    upd()
def hide(objs,on=True):
    for o in list(objs):
        if o: o.hide_render=on
def setlid(v,which=('HEAD','FOOT')):
    for n in which: ob(f'LID_{n}_HINGE').rotation_euler.y=-math.radians(100*v)
def casket_moves():
    """render script"""
    g={};exec(compile(open(os.path.join(HERE,'casket_moves.py'),encoding='utf8').read(),'casket_moves','exec'),g)
    return dict(crank=g['摇把'],lid=g['开盖'],tacks_velvet=g['蹦图钉和掀绒布'],pry=g['撬板'],phone=g['手机闪'])
def show_phone(on=True): hide(ob('PHONE_ROOT').children_recursive,not on)
def screen(which,bright=None,frame=None):
    """render script"""
    t=D.materials['S16_ph_screen'].node_tree.nodes
    for n,v in(('屏幕画面',which),('屏幕亮度',bright)):
        if v is None: continue
        s=t[n].outputs[0];s.default_value=v
        if frame: s.keyframe_insert('default_value',frame=frame)

def dim(keys,env=True):
    """render script"""
    for i in range(5):
        l=D.lights[f'顶灯_{i}'];b=l.get('满',l.energy);l['满']=b
        for s,v in keys: l.energy=b*v;l.keyframe_insert('energy',frame=F(s))
    for l in [x for x in D.lights if x.name.startswith('S16_BULB')]:
        b=l.get('满',l.energy);l['满']=b
        for s,v in keys: l.energy=b*v;l.keyframe_insert('energy',frame=F(s))
    for m in D.materials:
        if not m.node_tree or m.users==0: continue
        for n in m.node_tree.nodes:
            if n.type=='EMISSION' and not n.inputs['Strength'].is_linked and ('灯' in m.name or 'tube' in m.name.lower() or 'light' in m.name.lower()):
                b=n.inputs['Strength'].default_value
                for s,v in keys: n.inputs['Strength'].default_value=b*max(v,.02);n.inputs['Strength'].keyframe_insert('default_value',frame=F(s))
    if env:
        for n in D.worlds['夜'].node_tree.nodes:
            if n.type=='BACKGROUND' and not n.inputs['Strength'].is_linked:
                b=n.inputs['Strength'].default_value
                for s,v in keys: n.inputs['Strength'].default_value=b*max(v,.03);n.inputs['Strength'].keyframe_insert('default_value',frame=F(s))
def area(loc,to,size,watts,col=(1,1,1),name='key',spread=180):
    l=D.lights.new(name,'AREA');l.shape='DISK';l.size=size;l.energy=watts;l.color=col;l.spread=math.radians(spread);o=link(D.objects.new(name,l));o.location=loc;o.rotation_euler=(Vector(to)-Vector(loc)).to_track_quat('-Z','Y').to_euler();return o
def spot(loc,to,deg,watts,col=(1,1,1),name='spot',blend=.6,radius=.05):
    l=D.lights.new(name,'SPOT');l.spot_size=math.radians(deg);l.spot_blend=blend;l.energy=watts;l.color=col;l.shadow_soft_size=radius;o=link(D.objects.new(name,l));o.location=loc;o.rotation_euler=(Vector(to)-Vector(loc)).to_track_quat('-Z','Y').to_euler();return o
def haze(lo,hi,density=.02,col=(.9,.95,1)):
    """render script"""
    import bmesh
    me=D.meshes.new('haze');bm=bmesh.new();bmesh.ops.create_cube(bm,size=1);bm.to_mesh(me);bm.free();o=link(D.objects.new('haze',me));lo,hi=Vector(lo),Vector(hi);o.location=(lo+hi)/2;o.scale=hi-lo
    m=D.materials.new('haze');t=m.node_tree;t.nodes.clear();v=t.nodes.new('ShaderNodeVolumeScatter');v.inputs['Density'].default_value=density;v.inputs['Color'].default_value=(*col,1);v.inputs['Anisotropy'].default_value=.35;u=t.nodes.new('ShaderNodeOutputMaterial');t.links.new(v.outputs[0],u.inputs['Volume']);me.materials.append(m);return o

def _noise(t,seed):
    r=random.Random(seed);return sum(math.sin(t*2*math.pi*f+r.uniform(0,6.28))*a for f,a in((.13,1),(.31,.6),(.57,.35),(1.1,.16),(2.3,.05)))/2.16
def camera(keys,hand=1.0,seed=1,frames=None,clip=.01):
    """render script"""
    S=sc();frames=frames or S.frame_end;c=D.cameras.new('cam');c.sensor_width=36;c.clip_start=clip;c.clip_end=300;c.dof.use_dof=True;c.dof.aperture_blades=0;o=link(D.objects.new('cam',c));S.camera=o;o.rotation_mode='QUATERNION'
    T=[k['t']*SQUEEZE for k in keys];last=dict(mm=35,f=2.8,roll=0);R=[]
    for k in keys:
        last.update({q:k[q] for q in('mm','f','roll') if q in k});at=Vector(k['at']);fo=Vector(k.get('focus') or at);R.append([*k['p'],*at,math.log(last['mm']),math.log(last['f']),last['roll'],*fo])
    n=len(R);m=len(R[0]);S_=[[(R[i+1][j]-R[i][j])/(T[i+1]-T[i]) for j in range(m)] for i in range(n-1)]
    M=[[0]*m for _ in range(n)]
    for j in range(m):
        for i in range(n):
            if n==1: break
            if i==0: M[i][j]=S_[0][j]*.75
            elif i==n-1: M[i][j]=S_[-1][j]*.75
            else:
                h0,h1=T[i]-T[i-1],T[i+1]-T[i];M[i][j]=(S_[i-1][j]*h1+S_[i][j]*h0)/(h0+h1)
    q0=None
    for f in range(1,frames+1):
        t=(f-1)/FPS;i=max(0,min(n-2,next((a for a in range(n-1) if t<T[a+1]),n-2)));h=T[i+1]-T[i];u=(t-T[i])/h;u=max(0,min(1,u)) if t<=T[-1] else 1;u2,u3=u*u,u*u*u
        v=[(2*u3-3*u2+1)*R[i][j]+(u3-2*u2+u)*h*M[i][j]+(-2*u3+3*u2)*R[i+1][j]+(u3-u2)*h*M[i+1][j] for j in range(m)]
        p=Vector(v[:3]);at=Vector(v[3:6]);d=(at-p).length;am=.0055*hand*min(1,d/1.2);p+=Vector((_noise(t,seed)*am,_noise(t,seed+1)*am,_noise(t,seed+2)*am));at+=Vector((_noise(t,seed+3),_noise(t,seed+4),_noise(t,seed+5)))*am*1.3
        q=(at-p).to_track_quat('-Z','Y')@Quaternion((0,0,1),math.radians(v[8]+_noise(t,seed+6)*.35*hand))
        if q0 and q.dot(q0)<0: q.negate()
        q0=q.copy();o.location=p;o.rotation_quaternion=q;c.lens=math.exp(v[6]);c.dof.aperture_fstop=math.exp(v[7]);fwd=q@Vector((0,0,-1));c.dof.focus_distance=max(.02,(Vector(v[9:12])-p).dot(fwd))
        o.keyframe_insert('location',frame=f);o.keyframe_insert('rotation_quaternion',frame=f);c.keyframe_insert('lens',frame=f);c.dof.keyframe_insert('aperture_fstop',frame=f);c.dof.keyframe_insert('focus_distance',frame=f)
    return o
def facing(loc,eye,tilt=1.0):
    """render script"""
    d=Vector(eye)-Vector(loc);d.z*=tilt;q=d.to_track_quat('Z','Y');return q.to_euler()

LINES=dict(rosalie_open='Rosalie',anthony_no='Anthony',anthony_cant='Anthony',paul_sweat='Paul',rosalie_papa='Rosalie',xiuyun_call='林秀云',weng_call='翁老板',he_911='他')
T.CAST.setdefault('林秀云',{"id":"林秀云　陈建平的妻子","font":"LXGWWenKaiTC-Regular.ttf","latin":"LXGWWenKaiTC-Regular.ttf","mat":"light","color":[.45,.70,1.0],"glow":2.2,"enter":"breath","stay":"shake","weight":.05})
def spoken(file,at):
    """render script"""
    d=json.load(open(os.path.join(HERE,'words',file+'.json'),encoding='utf8'));return [(w[0],F(w[1]+at)) for w in d['words']]
def say(file,at,zh,en='',loc=(0,0,1),rot=None,eye=None,size=.2,tilt=1.0,i0=0,i1=None,**kw):
    """render script"""
    who=kw.pop('who',None) or LINES[file];w=spoken(file,at)[i0:i1];d=json.load(open(os.path.join(HERE,'words',file+'.json'),encoding='utf8'));f0=w[0][1];f1=F(d['words'][i0:i1][-1][2]+at)
    if rot is None and eye is not None: rot=facing(loc,eye,tilt)
    zhw=w if any(ord(c)>0x2e80 for c in w[0][0]) else None
    L=T.speak(who,zh,en=en,start=f0,dur=max(8,(f1-f0)*.9),loc=loc,rot=rot,size=size,words=zhw,words_en=None if zhw else w,**kw)
    L.root['s17line']=zh;L.f0,L.f1=f0,f1;return L
def place(who,zh,loc,rot,size,en='',**kw):
    """render script"""
    kw.setdefault('enter','still');L=T.speak(who,zh,en=en,start=1,dur=1,loc=loc,rot=rot,size=size,**kw);L.root['s17line']=zh;return L

def mat(name,col,rough=.5,metal=0,emit=0,bump=0,scale=60,trans=0,coat=0):
    m=D.materials.get('S17_'+name)
    if m: return m
    m=D.materials.new('S17_'+name);t=m.node_tree;p=t.nodes.get('Principled BSDF')
    if not p: t.nodes.clear();p=t.nodes.new('ShaderNodeBsdfPrincipled');u=t.nodes.new('ShaderNodeOutputMaterial');t.links.new(p.outputs[0],u.inputs[0])
    I=p.inputs;I['Base Color'].default_value=(*col,1);I['Roughness'].default_value=rough;I['Metallic'].default_value=metal;I['Transmission Weight'].default_value=trans;I['Coat Weight'].default_value=coat
    if emit: I['Emission Color'].default_value=(*col,1);I['Emission Strength'].default_value=emit
    if bump:
        N,L=t.nodes.new,t.links.new;tc=N('ShaderNodeTexCoord');ns=N('ShaderNodeTexNoise');ns.inputs['Scale'].default_value=scale;ns.inputs['Detail'].default_value=6;b=N('ShaderNodeBump');b.inputs['Strength'].default_value=bump;b.inputs['Distance'].default_value=.002;L(tc.outputs['Object'],ns.inputs['Vector']);L(ns.outputs[0],b.inputs['Height']);L(b.outputs[0],I['Normal'])
    return m
def mesh(name,verts,faces,m,loc=(0,0,0),smooth=True,parent=None):
    me=D.meshes.new(name);me.from_pydata(verts,[],faces);me.materials.append(m)
    if smooth: me.shade_smooth()
    o=link(D.objects.new(name,me));o.location=loc;o.parent=parent;return o
def rosary(points,bead=.0042,parent=None,seed=2):
    """render script"""
    import bmesh
    W=mat('rosary',(.012,.009,.008),.38,coat=.4,bump=.2,scale=300);P=[Vector(p) for p in points];n=len(P);dense=[]
    for i in range(n):
        a,b,c,d=P[i-1],P[i],P[(i+1)%n],P[(i+2)%n]
        for k in range(24):
            u=k/24;dense.append(.5*((2*b)+(-a+c)*u+(2*a-5*b+4*c-d)*u*u+(-a+3*b-3*c+d)*u*u*u))
    bm=bmesh.new();dist=0;nxt=0;k=0;prev=dense[0];r=random.Random(seed)
    for q in dense:
        dist+=(q-prev).length;prev=q
        if dist>=nxt:
            big=k%11==10;s=bead*(1.35 if big else 1);bmesh.ops.create_uvsphere(bm,u_segments=14,v_segments=9,radius=s,matrix=Matrix.Translation(q+Vector((0,0,s)))@Euler([r.uniform(0,3) for _ in range(3)]).to_matrix().to_4x4()@Matrix.Diagonal((1,1,1.08,1)));k+=1;nxt=dist+s*2.35+(bead*1.6 if big or k%11==10 else 0)
    e=P[0]+(P[0]-P[n//2]).normalized()*bead*4;d=(P[0]-P[n//2]);d.z=0;d.normalize();side=Vector((-d.y,d.x,0));e.z=P[0].z
    for i in range(3): bmesh.ops.create_uvsphere(bm,u_segments=14,v_segments=9,radius=bead,matrix=Matrix.Translation(e+d*i*bead*2.4+Vector((0,0,bead))))
    R=Matrix((side,d,Vector((0,0,1)))).transposed().to_4x4()
    for off,sz in(((0,bead*13,bead*.7),(bead*1.5,bead*8,bead*1.3)),((0,bead*11,bead*.7),(bead*5.4,bead*1.5,bead*1.3))): bmesh.ops.create_cube(bm,size=1,matrix=Matrix.Translation(e)@R@Matrix.Translation(off)@Matrix.Diagonal((*sz,1)))
    me=D.meshes.new('rosary');bm.to_mesh(me);bm.free();me.shade_smooth();me.materials.append(W);o=link(D.objects.new('ROSARY',me));o.parent=parent;return o
def motes(center,size,n=160,frames=None,seed=4,r=(.0004,.0012),drift=(.02,.01,.03),col=(1,.96,.9),emit=.6):
    """render script"""
    frames=frames or sc().frame_end;R=random.Random(seed);m=mat(f'mote{seed}',col,.9,emit=emit);me=D.meshes.new('mote');import bmesh;bm=bmesh.new();bmesh.ops.create_icosphere(bm,subdivisions=1,radius=1);bm.to_mesh(me);bm.free();me.materials.append(m);out=[]
    for i in range(n):
        o=link(D.objects.new('mote',me),'MOTES');s=R.uniform(*r);o.scale=(s,s,s*.6);p=Vector([center[k]+R.uniform(-.5,.5)*size[k] for k in range(3)]);v=Vector([R.gauss(0,.6)+1 if k<2 else R.gauss(.4,.6) for k in range(3)])
        for q in range(0,frames+60,45): o.location=p+Vector([v[k]*drift[k]*q/30+math.sin(q*.03+i+k)*.012 for k in range(3)]);o.keyframe_insert('location',frame=q+1)
        o.visible_shadow=False;out.append(o)
    return out
