"""render script"""
import bpy,json,math,os,random
from mathutils import Vector
import text3d as T
HERE=os.path.dirname(os.path.abspath(__file__)); D=bpy.data
_L=json.load(open(os.path.join(HERE,'words13.json'),encoding='utf-8'))
def dur(line): return _L[line]['dur']
def words(line,at,sub=None):
    """render script"""
    w=[tuple(x) for x in _L[line]['words']]
    if sub:
        s=''.join(x[0] for x in w); q=''.join(c for c in sub if c not in '，。？！、：； “”'); i=s.replace(' ','').find(q.replace(' ',''))
        if i<0: raise ValueError(f'{line} 里没有 {sub}：{s}')
        n=0;o=[]
        for x in w:
            k=len(x[0].replace(' ',''))
            if n+k>i and n<i+len(q.replace(' ','')): o.append(x)
            n+=k
        w=o
    f=lambda t:1+round((at+t)*30); a,b=f(w[0][1]),f(w[-1][2])
    return [(x[0],f(x[1])) for x in w],a,max(6,b-a)
def say(who,line,at,zh,sub=None,**kw):
    """render script"""
    w,a,n=words(line,at,sub or zh.replace('\n','')); return _wong(who,zh,words=w,start=a,dur=n,**kw)
def _wong(who,zh,**kw):
    kw.setdefault('light',False); return T.speak(who,zh,**kw)
def coll(name,show):
    c=D.collections.get(name)
    if c: c.hide_render=not show; c.hide_viewport=not show
def hide(*names,on=True):
    for n in names:
        o=D.objects.get(n)
        if o:
            for q in [o]+list(o.children_recursive): q.hide_render=on; q.hide_viewport=on
def clock(h=1,m=56,s=0,frames=None):
    """render script"""
    for n,v in(('钟_时针',(h%12+m/60)/12),('钟_分针',(m+s/60)/60),('钟_秒针',s/60)): D.objects[n].rotation_euler.z=-2*math.pi*v
    if frames:
        o=D.objects['钟_秒针']; z=o.rotation_euler.z; st=-2*math.pi/60
        for i in range(frames//30+2):
            f=1+i*30
            o.rotation_euler.z=z+st*i; o.keyframe_insert('rotation_euler',index=2,frame=f+3)
            o.rotation_euler.z=z+st*(i+1.12); o.keyframe_insert('rotation_euler',index=2,frame=f+30)
            o.rotation_euler.z=z+st*i; o.keyframe_insert('rotation_euler',index=2,frame=f+28)
KEY=[]
def state(spilled=False,box_open=True,machines=False,exposure=.5,light='one'):
    """render script"""
    if not machines:
        for o in list(D.objects):
            if '_飞钞' in o.name: o.animation_data_clear(); o.hide_render=True; o.hide_viewport=True
    coll('茶泼了_13场砸桌后',spilled)

    bpy.context.scene.view_settings.exposure=exposure
    bpy.context.view_layer.update(); lit={}
    for o in list(D.objects):
        if o.type=='LIGHT' and (o.name.startswith('日光灯光') or o.name=='会闪的那盏'):
            p=o.matrix_world.translation; o.data=o.data.copy(); key=p.x<0 and p.y>9
            k=(1.25 if key else .10 if p.y>9 else .05 if p.y>6 else .02) if light=='one' else (1.2 if key else .34 if p.x>0 else .22)
            o.data.energy*=k; lit[(p.x>0,round(p.y,1))]=k>.2
            if key: KEY.append(o); o.data.spread=2.35
    dead=D.materials.get('灯管坏')
    for o in list(D.objects):
        if o.type=='MESH' and o.name.startswith('灯管') and '端' not in o.name and dead:
            p=o.matrix_world.translation; k=min(lit,key=lambda q:abs(q[1]-p.y)+3*((p.x>0)!=q[0]))
            if not lit[k]:
                for m in o.material_slots: m.link='OBJECT'; m.material=dead
    for n,x,z in(('日历',-1.2,1.24),('电话单',.62,1.42),('塑料钟',1.03,2.0)):
        o=D.objects.get(n)
        if o: o.location.x=x; o.location.z=z
    if spilled: hide('盖碗','盖碗_盖')
    if box_open: hide('可搬开的白菜筐','可搬开的白菜筐.001','木箱盖')
def kill_line(*a,**k): return None
def lacquer_debris(*a,**k): return None
KILL=dict(loc=(-.05,11.75,1.88),rot=(math.pi/2,0,0),size=.28)
def _box(name,a,b,m,root,bev=.0012,taper=0):
    x0,y0,z0=a;x1,y1,z1=b; me=D.meshes.new(name); V=[(x,y+taper*(1 if x>x0 else 0),z) for x in(x0,x1) for y in(y0,y1) for z in(z0,z1)]
    me.from_pydata(V,[],[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]); me.update(); o=D.objects.new(name,me); bpy.context.scene.collection.objects.link(o); o.parent=root; me.materials.append(m)
    b=o.modifiers.new('倒角','BEVEL'); b.width=bev; b.segments=2; return o
def pistol(loc=(.40,9.96,.735),rz=2.30,name='手枪'):
    """render script"""
    import s12kit as K
    r=D.objects.new(name,None); bpy.context.scene.collection.objects.link(r); r.location=loc; r.rotation_euler=(0,0,rz)
    st=K.mat('枪_套筒',(.022,.022,.024),.34,.85); po=K.mat('枪_塑料',(.012,.012,.013),.62,0); bk=K.mat('枪_黑',(.002,.002,.002),.8); wr=K.mat('枪_磨白',(.16,.16,.165),.38,.9)
    for m,sc,bs in((st,900,.05),(po,1600,.35)):
        t=m.node_tree
        if not t.nodes.get('颗粒'):
            n=t.nodes.new('ShaderNodeTexNoise'); n.name='颗粒'; n.inputs['Scale'].default_value=sc; b=t.nodes.new('ShaderNodeBump'); b.inputs['Strength'].default_value=bs; b.inputs['Distance'].default_value=.0004; t.links.new(n.outputs[0],b.inputs['Height']); t.links.new(b.outputs[0],t.nodes['Principled BSDF'].inputs['Normal'])
    B=lambda n,a,b,m=st,**k:_box(name+n,a,b,m,r,**k)
    B('套筒',(-.030,-.088,.003),(-.002,.096,.028),bev=.0028); B('枪身',(-.004,-.070,.004),(.014,.088,.027),po,bev=.002); B('握把',(.010,-.080,.002),(.100,-.030,.029),po,bev=.005,taper=-.016); B('弹匣底',(.098,-.100,.001),(.108,-.042,.030),po,bev=.003)
    B('护圈前',(.012,.022,.012),(.040,.028,.019),po,bev=.002); B('护圈底',(.036,-.034,.012),(.042,.026,.019),po,bev=.002); B('扳机',(.012,-.008,.013),(.030,-.003,.018),po,bev=.0015)
    for i in range(6): B(f'齿{i}',(-.0285,-.082+i*.0052,.0272),(-.004,-.0800+i*.0052,.0288),wr if i==2 else st,bev=.0004)
    B('抛壳窗',(-.024,-.006,.0272),(-.010,.030,.0284),bk,bev=.0004); B('准星',(-.034,.084,.013),(-.029,.090,.018),st,bev=.0006); B('照门',(-.034,-.084,.008),(-.029,-.077,.023),st,bev=.0006)
    n=20; me=D.meshes.new(name+'枪口'); V=[(-.016+.0056*math.cos(6.2832*i/n),.0962,.0155+.0056*math.sin(6.2832*i/n)) for i in range(n)]; me.from_pydata(V,[],[tuple(range(n))]); o=D.objects.new(name+'枪口',me); bpy.context.scene.collection.objects.link(o); o.parent=r; me.materials.append(bk); return r
