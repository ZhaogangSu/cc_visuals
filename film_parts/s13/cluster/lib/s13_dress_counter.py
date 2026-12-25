"""render script"""
import numpy as np
WHERE='basement'
PHASE={1:-110,2:-118,3:0,4:-20}
PITCH=16
LEAD=2;TAIL=11
SLAP=9.0
UP,DOWN=6,12

CFG={1:dict(rate=1.90,runs=((100,1),(100,1),(100,1)),rest=(44,52,40)),
     2:dict(rate=1.62,runs=((100,1),(100,1),(100,1)),rest=(40,46,64)),
     3:dict(rate=0,runs=(),rest=(),loop=750),
     4:dict(rate=2.00,runs=((37,0),(63,1),(58,0),(42,1)),rest=(38,54,30,58))}
TAKE,TAKEN=8,9
FILL,FILLED=22,8
TWITCH=(37,49,212,231,243,471,640,652)
_T={}
def timeline(n):
    """render script"""
    if n in _T:return _T[n]
    c=CFG[n]
    if not c['runs']:
        r=_T[n]=dict(loop=c['loop'],t=np.array([0.,c['loop']]),w=np.zeros(2),notes=[],runs=[],events=[(f,'抽动') for f in TWITCH]);return r
    dt=.1;v0=1/c['rate'];t=[0.];w=[0.];notes=[];ev=[];runs=[];pile=0;base=0
    for k,((cnt,full),rest) in enumerate(zip(c['runs'],c['rest'])):
        goal=LEAD+cnt-1+TAIL
        if k==len(c['runs'])-1:goal+=-(base+goal)%PITCH
        a=t[-1];ev.append((a,'启动'));q=0.
        spd=lambda x:v0*(1+.022*np.sin(x*.171+n)+.012*np.sin(x*.61+2*n))
        while True:
            x=t[-1]-a;v=spd(t[-1])*min(1,(x+dt/2)/UP)
            if q+v*DOWN/2>=goal:break
            q+=v*dt;t.append(t[-1]+dt);w.append(base+q)
        b=t[-1];left=goal-q;z=2*left/v;m=int(np.ceil(z/dt));z=m*dt
        for i in range(1,m+1):
            s=i/m;t.append(b+z*s);w.append(base+q+left*(2*s-s*s))
        notes+=[(base+LEAD+j,pile+j) for j in range(cnt)];runs.append((a,t[-1],base,cnt,full));pile+=cnt;base+=goal
        stop=t[-1];ev.append((stop,'停'))
        if full:ev+=[(stop+TAKE,'取走'),(stop+FILL,'上钱')];pile=0
        e=np.ceil(stop+rest);t.append(e);w.append(base)
    r=_T[n]=dict(loop=int(t[-1]),t=np.array(t),w=np.array(w),notes=notes,runs=runs,events=ev);return r
LOOP={n:timeline(n)['loop'] for n in CFG}
def _wrap(n,fr,f0,f1):
    L=LOOP[n];out=[]
    for f in fr:
        f=f+1+PHASE[n];k=int(np.ceil((f0-f)/L))
        while f+k*L<=f1:out.append(round(float(f+k*L),2));k+=1
    return sorted(out)
def beats(n,f0=1,f1=540,what='slap'):
    T=timeline(n)
    if not T['notes']:return []
    s=np.array([j for j,_ in T['notes']],float)+(SLAP if what=='slap' else 0)
    return _wrap(n,np.interp(s,T['w'],T['t']),f0,f1)
def events(n,f0=1,f1=540):
    return sorted((f,k) for t,k in timeline(n)['events'] for f in _wrap(n,[t],f0,f1))
HINGE=(0,.025,.150);OPEN=-50
DIRT={1:(.42,(3.1,1.7,.4),.8),2:(.78,(-2.3,4.9,1.1),1.25),3:(.92,(5.7,-3.3,2.2),1.5),4:(.60,(0,0,0),1.)}
def _bodies(O):
    """render script"""
    import bpy,os,s12kit as K
    from mathutils import Matrix
    D=bpy.data;had=set(D.materials)
    with D.libraries.load(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','sets','bench_p02.blend')) as (a,b):b.objects=[q for q in a.objects]
    al=[o for o in b.objects if o];steel=next(o.data.materials[0] for o in al if o.name.split('.')[0]=='案板台面')
    for m in set(D.materials)-had:m['done']=1
    root=next(o for o in al if o.name.split('.')[0]=='点钞机_根');par=[o for o in root.children_recursive];nm={o:o.name for o in par};E={}
    OUT=('出钞','叶轮毂','走钞','进钞沓')
    for n in(1,2,3,4):
        mp={root:O[f'点钞机{n}']};mats={};E[n]={}
        def cp(o):
            for k in o.children:
                if nm[k].startswith(OUT):continue
                q=k.copy();q.animation_data_clear();q.name=f'钞机{n}壳_{nm[k]}';bpy.context.scene.collection.objects.link(q);q.parent=mp[o];q.matrix_parent_inverse=Matrix.Translation((0,-.125,0)) if o==root else k.matrix_parent_inverse;mp[k]=q;E[n][nm[k]]=q
                if q.type=='LIGHT':q.data=q.data.copy()
                for sl in q.material_slots:
                    m=sl.material
                    if n==4 or not m or m.name.split('.')[0] not in('机壳灰塑料','机壳黑塑料'):continue
                    if m not in mats:
                        c=mats[m]=m.copy();t=c.node_tree;lv,of,wr=DIRT[n]
                        tc=t.nodes['Texture Coordinate'];ls=[(l.from_socket,l.to_socket) for l in t.links if l.from_node==tc];v=t.nodes.new('ShaderNodeVectorMath');v.inputs[1].default_value=of
                        for k_,(a_,z_) in enumerate(ls):
                            if k_==0:t.links.new(a_,v.inputs[0])
                            t.links.new(v.outputs[0],z_)
                        for i_ in t.nodes['Math.003'].inputs:
                            if not i_.is_linked:i_.default_value=lv;break
                        for q_ in t.nodes['Map Range'].inputs:
                            if q_.name=='To Max' and q_.enabled:q_.default_value=min(1.,.66*wr)
                    sl.link='OBJECT';sl.material=mats[m]
                cp(k)
        cp(root)
    for o in al:O.remove(o)
    return E,steel
def _table(O,steel):
    """render script"""
    import bpy
    from mathutils import Vector
    S=bpy.context.scene;m=[O[f'点钞机{n}'].matrix_world.translation for n in(1,2,3,4)];c=sum(m,Vector())/4
    for o in O:
        if o.type!='MESH' or '案板3' not in o.name:continue
        for sl in o.material_slots:
            if sl.material and any(k in sl.material.name for k in('台面','不锈钢','钢')):print('台面换',o.name,sl.material.name);sl.link='OBJECT';sl.material=steel
def apply():
    import bpy,os,math,s12kit as K
    from mathutils import Matrix
    O=bpy.data.objects;S=bpy.context.scene;SETS=os.path.join(os.path.dirname(K.LIB),'sets')
    if O.get('点钞机1') is None or S.get('点钞机换好'):return
    if not all(os.path.exists(os.path.join(q,f)) for q,f in((SETS,'s13_a_counter.blend'),(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','sets'),'bench_p02.blend'))):print('点钞机：缺 s13_a_counter.blend 或 bench_p02.blend，先用旧的');return
    S['点钞机换好']=1;bpy.context.view_layer.update();I=Matrix.Identity(4)
    E,steel=_bodies(O);_table(O,steel)
    for n in(1,2,3,4):
        m=O[f'点钞机{n}'];m.hide_render=m.hide_viewport=True
        for c in list(m.children):
            if c.name.startswith(('数码窗','数底','数_')):c.animation_data_clear();c.hide_render=c.hide_viewport=True
    P=K.bring('s13_a_counter.blend',collection='点钞机_新');acts={}
    for o in P.values():
        if not hasattr(o,'animation_data'):continue
        for d in(o,getattr(getattr(o,'data',None),'shape_keys',None)):
            if d is not None and d.animation_data and d.animation_data.action:acts[d.animation_data.action]=o.get('机',0)
    for a,n in acts.items():
        if not PHASE.get(n):continue
        for ly in a.layers:
            for st in ly.strips:
                for b in st.channelbags:
                    for c in b.fcurves:
                        k=c.keyframe_points;m=len(k)
                        for q in('co','handle_left','handle_right'):
                            v=np.empty(m*2,'f4');k.foreach_get(q,v);v[::2]+=PHASE[n];k.foreach_set(q,v)
                        c.update()
    def act(old,new):
        old.animation_data_clear()
        if new.animation_data and new.animation_data.action:d=old.animation_data_create();d.action=new.animation_data.action;d.action_slot=new.animation_data.action_slot
    def give(old,new):
        """render script"""
        old.data=new.data;act(old,new)
        for m in list(old.modifiers):old.modifiers.remove(m)
        old.scale=(1,1,1);old.hide_render=new.hide_render;old.hide_viewport=False
        for c in list(new.children):c.parent=old;c.matrix_parent_inverse=I
    for n in(1,2,3,4):
        m,e=O[f'点钞机{n}'],E[n]
        for q in[f'点钞机{n}_飞钞{i}' for i in range(4)]+[f'钱捆6.{100+n}',f'钱捆2.{107+n}']:
            o,w=O[q],O['新_'+q];give(o,w);o.location=w.location;o.rotation_mode='XYZ';o.rotation_euler=w.rotation_euler;o.matrix_parent_inverse=I;O.remove(w)
        w=O[f'新_点钞机{n}'];lid=[]
        for c in list(w.children):
            c.parent=m;c.matrix_parent_inverse=I
            if c.get('盖') and n==3:lid.append(c)
        O.remove(w)
        for p in range(3):
            for g in'abcdefg':
                w=O[f'钞机{n}_数{p}{g}'];o=e[f'计数屏_段{p}{g}'];act(o,w);o.hide_render=w.hide_render;o.hide_viewport=False;O.remove(w)
        a=O[f'钞机{n}_搓轮转'];a.location=(0,-.005,.163);wh=[o for k,o in e.items() if k.startswith(('进钞胶轮','进钞轴'))]
        for o in wh:o.parent=a;o.matrix_parent_inverse=Matrix.Translation((0,-.120,-.163))
        w=O.get(f'钞机{n}_号')
        if w:
            q=e['胶带_几号'];mt=q.data.materials[0];q.data=w.data;O.remove(w);q.data.materials.clear();q.data.materials.append(mt)
            dx,rz={1:(-.004,-.16),2:(.002,.13),3:(-.002,-.05)}[n]
            for k in('胶带_几号','胶带_号'):e[k].delta_location=(0,dx,dx*1.0);e[k].delta_rotation_euler=(0,0,rz)
            if n!=2:
                for k in('贴纸_字','贴纸_褪色'):e[k].hide_render=e[k].hide_viewport=True
        if n==3:
            h=O.new('点钞机3_盖轴',None);h.empty_display_size=.02;S.collection.objects.link(h);h.parent=m;h.location=HINGE;T=Matrix.Translation(HINGE).inverted()
            for o in[a]+lid:M=o.matrix_basis.copy();o.parent=h;o.matrix_parent_inverse=T;o.matrix_basis=M
            for k in('点钞机_面板','点钞机_面板系','面板缝'):
                o=e[k];M=o.matrix_basis.copy();o.parent=h;o.matrix_parent_inverse=T@Matrix.Translation((0,-.125,0));o.matrix_basis=M
            h.rotation_euler.x=math.radians(OPEN)
if __name__=='__main__':
    import sys
    N=int(sys.argv[1]) if len(sys.argv)>1 else 540
    for n in CFG:
        b=beats(n,1,N);print(f'点钞机{n} 循环 {LOOP[n]} 帧，{N} 帧里拍下 {len(b)} 张；',[(round((f-1)/30,2),k) for f,k in events(n,1,N)])
