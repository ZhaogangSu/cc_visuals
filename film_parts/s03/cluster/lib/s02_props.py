"""render script"""
import bpy, math, os, random
from mathutils import Vector, Matrix, Euler
from mathutils.bvhtree import BVHTree
D=bpy.data; LIB=os.path.join(os.path.dirname(os.path.abspath(__file__)),'../sets/s02_props.blend'); _ALL=None; _BV={}; _PT={}

def names():
    global _ALL
    if _ALL is None:
        with D.libraries.load(LIB,link=False) as (a,b): _ALL=[n for n in a.meshes if n.startswith('P_')]
    return [n[2:] for n in _ALL]
def _coll():
    c=D.collections.get('S02_PROPS')
    if not c: c=D.collections.new('S02_PROPS'); bpy.context.scene.collection.children.link(c)
    return c
def _mesh(name):
    n='P_'+name.removeprefix('P_')
    for m in D.meshes:
        if m.get('s02')==n: return m
    names()
    if n not in _ALL: raise KeyError(f'道具库里没有 {name}；有：{" ".join(names())}')
    have={m.name:m for m in D.materials if m.get('s02')}
    with D.libraries.load(LIB,link=False) as (a,b): b.meshes=[n]
    m=b.meshes[0]; m['s02']=n
    for i,x in enumerate(m.materials):
        k=x.name.rsplit('.',1)[0] if x.name[-4:-3]=='.' and x.name[-3:].isdigit() and x.name.rsplit('.',1)[0] in have else x.name
        if k in have and have[k]!=x: m.materials[i]=have[k]
        else: x['s02']=1; _tame(x)
    return m
def _tame(m):
    """render script"""
    b=next((n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED'),None)
    if not b: return
    e=b.inputs['Emission Strength']
    for l in list(e.links): m.node_tree.links.remove(l)
    e.default_value=0
def place(name,loc=(0,0,0),rot=(0,0,0),scale=1,parent=None):
    o=D.objects.new(name.removeprefix('P_'),_mesh(name)); _coll().objects.link(o); o.parent=parent; o.location=loc
    o.rotation_euler=(0,0,rot) if isinstance(rot,(int,float)) else rot; o.scale=(scale,)*3 if isinstance(scale,(int,float)) else scale; return o

def _bvh(me):
    k=me.name
    if k not in _BV: _BV[k]=BVHTree.FromPolygons([v.co for v in me.vertices],[p.vertices for p in me.polygons])
    return _BV[k]
def _low(me,R):
    """render script"""
    k=me.name
    if k not in _PT: v=[x.co.copy() for x in me.vertices]; _PT[k]=v if len(v)<2500 else v[::len(v)//2500]
    g={}; P=[R@v for v in _PT[k]]; w=max(max(p.x for p in P)-min(p.x for p in P),max(p.y for p in P)-min(p.y for p in P))/8+1e-6
    for p in P:
        q=(int(p.x//w),int(p.y//w))
        if q not in g or p.z<g[q].z: g[q]=p
    return list(g.values()),sum(p.z for p in P)/len(P)
class _Pile:
    def __init__(s,z=0,floor=True): s.it=[]; s.z=z
    def height(s,x,y,skip=None):
        h=s.z
        for me,M,Mi,(a,b,c,d,t) in s.it:
            if x<a or x>b or y<c or y>d or t<=h: continue
            o=Mi@Vector((x,y,t+.01)); dr=(Mi.to_3x3()@Vector((0,0,-1))); hit=_bvh(me).ray_cast(o,dr)
            if hit[0] is not None: h=max(h,(M@hit[0]).z)
        return h
    def add(s,o,M):
        P=[M@Vector(c) for c in o.bound_box]; s.it.append((o.data,M,M.inverted(),(min(p.x for p in P),max(p.x for p in P),min(p.y for p in P),max(p.y for p in P),max(p.z for p in P))))
    def drop(s,me,x,y,yaw,base=None,tilt=.24,sink=.0006):
        """render script"""
        best=None; B=(base or Matrix.Identity(3)); Z=Matrix.Rotation(yaw,3,'Z'); c={}
        def H(p):
            k=(round(p.x,3),round(p.y,3))
            if k not in c: c[k]=s.height(x+p.x,y+p.y)
            return c[k]
        def test(ax,ay):
            nonlocal best
            R=Matrix.Rotation(ax,3,'X')@Matrix.Rotation(ay,3,'Y')@Z@B; L,cz=_low(me,R); z=max(H(p)-p.z for p in L)
            if best is None or z+cz<best[0]-1e-5: best=(z+cz,z,R,(ax,ay))
        test(0,0)
        if tilt:
            st=tilt/2
            for _ in range(4):
                a,b=best[3]
                for i,j in((1,0),(-1,0),(0,1),(0,-1)):
                    if abs(a+i*st)<=tilt*1.3 and abs(b+j*st)<=tilt*1.3: test(a+i*st,b+j*st)
                st/=2
        _,z,R,t=best; return Matrix.Translation((x,y,z-sink))@R.to_4x4(),z,math.hypot(*t)
def _size(me):
    P=[v.co for v in me.vertices]; return [max(p[i] for p in P)-min(p[i] for p in P) for i in range(3)]
def _rect(x,y,w,d,a): c,s=abs(math.cos(a)),abs(math.sin(a)); W,H=(w*c+d*s)/2,(w*s+d*c)/2; return x-W,x+W,y-H,y+H
def _hit(r,q,m=0): return r[0]<q[1]-m and r[1]>q[0]+m and r[2]<q[3]-m and r[3]>q[2]+m

def _mat(n,col,rough=.6,**k):
    m=D.materials.get(n)
    if m: return m
    m=D.materials.new(n); m.use_nodes=True; b=next(x for x in m.node_tree.nodes if x.type=='BSDF_PRINCIPLED'); b.inputs['Base Color'].default_value=(*col,1); b.inputs['Roughness'].default_value=rough
    for a,v in k.items(): b.inputs[a.replace('_',' ')].default_value=v
    return m
def _own(n,data,parent,loc=(0,0,0),rot=(0,0,0)):
    o=D.objects.new(n,data); _coll().objects.link(o); o.parent=parent; o.location=loc; o.rotation_euler=rot; return o
def _curl(o,r,amt=.006):
    """render script"""
    me=o.data.copy(); me['s02']=''; o.data=me; S=_size(me); a,b,c,d=[r.uniform(0,1)**2 for _ in range(4)]; ph=r.uniform(0,6)
    for v in me.vertices:
        u,w=v.co.x/S[0]+.5,v.co.y/S[1]+.5; v.co.z+=amt*(a*max(0,1-math.hypot(u,w)*2)**2*2.2+b*max(0,1-math.hypot(1-u,w)*2)**2*2.2+c*max(0,1-math.hypot(u,1-w)*2)**2*2.2+d*max(0,1-math.hypot(1-u,1-w)*2)**2*2.2+.18*(1+math.sin(u*5+w*3+ph)))
    for p in me.polygons: p.use_smooth=True
    return o
_NOTE=['22:41  2 in','22:58  1 out','23:05  black SUV','23:10  no plate','23:26  door shut','23:31  15 inside','23:40  hearse','23:44  1 smoking','00:02  lights off','00:15  2 out, 1 in','00:20  coffee','call garage re: heater','tape 412 full','tape 413 - side B','batteries!!','roll 6 - 36 exp','heater AGAIN']
def writing(o,lines,size=.0072,col=(.02,.03,.12),seed=0,margin=.10,parent=None,top=None):
    """render script"""
    r=random.Random(seed); S=_size(o.data); f=next((x for x in D.fonts if x.get('src')=='LiuJianMaoCao-Regular.ttf'),None)
    if not f: f=D.fonts.load(os.path.join(os.path.dirname(os.path.abspath(__file__)),'../fonts/LiuJianMaoCao-Regular.ttf')); f['src']='LiuJianMaoCao-Regular.ttf'; f.pack()
    zt=top if top is not None else max(v.co.z for v in o.data.vertices)+.0004
    for i,t in enumerate(lines):
        c=D.curves.new('笔迹','FONT'); c.body=t; c.font=f; c.size=size*r.uniform(.92,1.1); c.offset=.00010; c.resolution_u=2; c.materials.append(_mat('圆珠笔_%.2f'%col[2],col,.45)); q=_own('笔迹',c,o,(-S[0]*(.5-margin)+r.uniform(0,.006),S[1]*.5-size*(2.2+1.45*i),zt),(0,0,r.uniform(-.035,.05))); q.visible_shadow=False
def coffee_ring(parent,x,y,z,R=.036,seed=0):
    """render script"""
    n='咖啡印'; m=D.materials.get(n)
    if not m:
        m=D.materials.new(n); m.use_nodes=True; t=m.node_tree; N=t.nodes.new; L=t.links.new; b=next(q for q in t.nodes if q.type=='BSDF_PRINCIPLED'); b.inputs['Base Color'].default_value=(.10,.042,.014,1); b.inputs['Roughness'].default_value=.32
        tc=N('ShaderNodeTexCoord'); ln=N('ShaderNodeVectorMath'); ln.operation='LENGTH'; L(tc.outputs['Object'],ln.inputs[0]); oi=N('ShaderNodeObjectInfo'); ad=N('ShaderNodeVectorMath'); ad.operation='ADD'; L(tc.outputs['Object'],ad.inputs[0]); cb=N('ShaderNodeCombineXYZ'); mu=N('ShaderNodeMath'); mu.operation='MULTIPLY'; mu.inputs[1].default_value=40; L(oi.outputs['Random'],mu.inputs[0]); L(mu.outputs[0],cb.inputs[2]); L(cb.outputs[0],ad.inputs[1])
        nz=N('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value=1.6; nz.inputs['Detail'].default_value=6; L(ad.outputs[0],nz.inputs['Vector']); w=N('ShaderNodeMath'); w.operation='MULTIPLY_ADD'; w.inputs[1].default_value=.10; L(nz.outputs[0],w.inputs[0]); L(ln.outputs['Value'],w.inputs[2])
        cr=N('ShaderNodeValToRGB'); L(w.outputs[0],cr.inputs[0]); e=cr.color_ramp.elements; e[0].position=0; e[0].color=(.10,)*3+(1,); e[1].position=1; e[1].color=(0,0,0,1)
        for p,v in((.80,.12),(.90,.62),(.945,.95),(.98,.20)): q=e.new(p); q.color=(v,v,v,1)
        mr=N('ShaderNodeMapRange'); mr.inputs[1].default_value=.36; mr.inputs[2].default_value=.56; L(nz.outputs[0],mr.inputs[0]); a=N('ShaderNodeMath'); a.operation='MULTIPLY'; L(cr.outputs[0],a.inputs[0]); L(mr.outputs[0],a.inputs[1]); L(a.outputs[0],b.inputs['Alpha'])
    me=D.meshes.get('咖啡印') or D.meshes.new('咖啡印')
    if not me.vertices: me.from_pydata([(-1.1,-1.1,0),(1.1,-1.1,0),(1.1,1.1,0),(-1.1,1.1,0)],[],[(0,1,2,3)]); me.materials.append(m)
    o=_own('咖啡印',me,parent,(x,y,z),(0,0,random.Random(seed).uniform(0,6))); o.scale=(R,R,1); o.visible_shadow=False; return o
def cable(parent,pts,r=.0022,col=(.012,.012,.013),coil=0,seed=0,n=60):
    """render script"""
    R=random.Random(seed); P=[Vector(p) for p in pts]; Q=[]; seg=max(6,n//(len(P)-1))
    for i in range(len(P)-1):
        a,b,c,d=P[max(0,i-1)],P[i],P[i+1],P[min(len(P)-1,i+2)]
        for k in range(seg):
            t=k/seg; Q.append(.5*((2*b)+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3))
    Q.append(P[-1])
    if coil:
        S=[]; L_=sum((q-p).length for p,q in zip(Q,Q[1:])); turns=L_/(r*2.5); tot=0
        for p,q in zip(Q,Q[1:]):
            T=(q-p); l=T.length; T.normalize(); s=T.cross(Vector((0,0,1))); s=s.normalized() if s.length>.01 else Vector((1,0,0)); u=s.cross(T); m=max(1,int(l/(r*2.5)*10))
            for k in range(m): a=(tot+l*k/m)/L_*turns*2*math.pi; S.append(p+T*l*k/m+(s*math.cos(a)+u*math.sin(a))*coil+Vector((0,0,coil)))
            tot+=l
        Q=S
    c=D.curves.new('电线','CURVE'); c.dimensions='3D'; c.bevel_depth=r; c.bevel_resolution=3; s=c.splines.new('POLY'); s.points.add(len(Q)-1); s.use_smooth=True
    for p,q in zip(s.points,Q): p.co=(*q,1)
    c.materials.append(_mat('电线皮_%.3f_%.3f_%.3f'%col,col,.42)); return _own('电线',c,parent)
def _crumbs(parent,pile,r,rects,n):
    vs=[];fs=[];mi=[]
    for i in range(n):
        a,b,c,d=rects; cx,cy=(r.uniform(a,b),r.uniform(c,d)) if i%9==0 or not vs else (cx+r.gauss(0,.014),cy+r.gauss(0,.014))
        if not(a<cx<b and c<cy<d): cx,cy=r.uniform(a,b),r.uniform(c,d)
        z=pile.height(cx,cy); s=r.choice((.0005,.0007,.0010,.0016,.0024)); k=len(vs); T=Euler([r.uniform(0,6) for _ in range(3)]).to_matrix()
        for v in((1,0,-.6),(-.6,.9,-.6),(-.5,-.9,-.5),(.1,.1,.8)): vs.append(tuple(T@(Vector(v)*s)+Vector((cx,cy,z+s*.6))))
        fs+=[(k,k+2,k+1),(k,k+1,k+3),(k+1,k+2,k+3),(k+2,k,k+3)]; mi+=[0 if r.random()<.6 else 1 if r.random()<.6 else 2]*4
    me=D.meshes.new('碎屑'); me.from_pydata(vs,[],fs)
    for m in(_mat('面包屑',(.42,.24,.10),.9),_mat('灰粒',(.10,.095,.09),.95),_mat('纸屑',(.62,.60,.55),.9)): me.materials.append(m)
    for p,i in zip(me.polygons,mi): p.material_index=i
    return _own('碎屑',me,parent)
def tape_strip(parent,x,y,z,yaw,L=.06,seed=0):
    r=random.Random(seed); n=10; w=.0095; vs=[]
    for i in range(n+1):
        u=i/n; h=.0004+(.006*max(0,u-.8)**2*25 if seed%2 else 0); j=(r.uniform(-.0012,.0012) if i in(0,n) else 0); vs+=[((u-.5)*L+j,-w,h),((u-.5)*L-j,w,h)]
    me=D.meshes.new('纸胶带'); me.from_pydata(vs,[],[(2*i,2*i+2,2*i+3,2*i+1) for i in range(n)]); me.materials.append(_mat('美纹纸',(.50,.42,.26),.8)); return _own('纸胶带',me,parent,(x,y,z),(0,0,yaw))

GEAR=['transceiver','cassette_recorder','retro_multimeter','binder_closed','walkman','vintage_video_camera','circuit_board','binoculars','camera','plastic_thermos','can_rusted','pencil_cup','small_plastic_torch','clipboard','book_a','ammo_box']
SMALL=['cassette','cassette','cassette','cassette','medical_tape','vintage_stapler','round_spectacles','cigarette_pack','vintage_lighter','measuring_tape','screwdriver','pliers','sticky_stack','digital_wrist_watch','signal_flashlight','magnifying_glass','lightbulb','eraser','transceiver_morse','note_stack']
TINY=['pen_blue','pen_red','pen_blue','pencil_old','pencil_used','pencil_new','pen_fancy','pencil_old','sticky','sticky','sticky','pen_red','cassette']
FLATLIE={'book_a','book_b','book_c','book_d'}; ONSIDE={'cigarette_pack':'X','can_rusted':'X','vintage_stapler':None}
def _basis(n,r):
    if n in FLATLIE: return Matrix.Rotation(math.pi/2,3,'Y')
    if n=='cigarette_pack' and r.random()<.7: return Matrix.Rotation(math.pi/2,3,'X')
    return None
def _root(center,rot,parent,n):
    e=_own(n,None,parent,center,(0,0,rot)); e.empty_display_size=.05; return e
def _put(root,pile,out,n,x,y,yaw,r,base=None,tilt=.24,box=None):
    o=place(n,parent=root); M,z,t=pile.drop(o.data,x,y,yaw,base,tilt)
    if box:
        P=[M@Vector(c) for c in o.bound_box]; dx=max(0,box[0]-min(p.x for p in P))-max(0,max(p.x for p in P)-box[1]); dy=max(0,box[2]-min(p.y for p in P))-max(0,max(p.y for p in P)-box[3])
        if abs(dx)+abs(dy)>.002: x+=dx; y+=dy; M,z,t=pile.drop(o.data,x,y,yaw,base,tilt)
    o.matrix_basis=M; pile.add(o,M); out['objs'].append(o); return o,z,t
def desk_mess(center,size,seed=1,parent=None,rot=0,avoid=(),hero=(),density=1.0,write=True,cables=True):
    r=random.Random(f'desk{seed}'); W,H=size; root=_root(center,rot,parent,'桌面'); out={'root':root,'objs':[],'cables':[],'paper':[]}; pile=_Pile(0); box=(-W/2,W/2,-H/2,H/2)
    ri=Matrix.Rotation(-rot,3,'Z'); av=[]
    for a in avoid:
        q=[ri@(Vector((x,y,0))-Vector((center[0],center[1],0))) for x in a[:2] for y in a[2:4]]; av.append((min(p.x for p in q),max(p.x for p in q),min(p.y for p in q),max(p.y for p in q)))
    area=W*H; k=max(.45,min(1.6,(area/.75)**.6))*density; used=[]
    free=lambda q,m=0: not any(_hit(q,a,m) for a in av)
    def spot(w,d,yaw,tries=40,apart=None,m=.0):
        b=None
        for _ in range(tries):
            q=_rect(0,0,w,d,yaw); hw,hh=q[1],q[3]
            if hw*2>W or hh*2>H: yaw+=math.pi/2; hw,hh=hh,hw
            if hw*2>W or hh*2>H: return None
            x,y=r.uniform(-W/2+hw,W/2-hw),r.uniform(-H/2+hh,H/2-hh); q=_rect(x,y,w,d,yaw)
            if not free(q): continue
            ov=0 if apart is None else sum(max(0,min(q[1],u[1])-max(q[0],u[0]))*max(0,min(q[3],u[3])-max(q[2],u[2])) for u in apart)
            if b is None or ov<b[0]: b=(ov,x,y,yaw,q)
            if ov<=1e-5: break
        return b

    for i in range(max(3,int(7*k))):
        x,y=r.uniform(*box[:2])*.9,r.uniform(*box[2:])*.9
        if free((x-.04,x+.04,y-.04,y+.04)): coffee_ring(root,x,y,.0004+.00005*i,r.uniform(.033,.041),seed+i)
    for h,(x,y),a in hero:
        v=ri@(Vector((x,y,0))-Vector((center[0],center[1],0))); o,_,_=_put(root,pile,out,h,v.x,v.y,a-rot,r,_basis(h,r)); S=_size(o.data); used.append(_rect(v.x,v.y,S[0],S[1],a-rot))
    n=0
    for i in range(int(11*k)):
        nm=r.choice(('paper_a','paper_b','paper_c','yellow_sheet','note_sheet','paper_stack','yellow_pad')) if i else 'yellow_pad'; o=None; yaw=r.gauss(0,.35)+(math.pi/2 if r.random()<.25 else 0); s=_size(_mesh(nm)); b=spot(s[0],s[1],yaw,apart=used)
        if not b: continue
        o,z,_=_put(root,pile,out,nm,b[1],b[2],b[3],r,tilt=.05,box=box)
        if 'stack' not in nm and nm!='yellow_pad':
            o.data.name; _curl(o,r)
            pile.it[-1]=(o.data,)+pile.it[-1][1:]
        out['paper'].append(o)
        if write and nm in('yellow_pad','yellow_sheet','note_sheet','paper_a') and n<5:
            m=2 if nm=='note_sheet' else r.randint(6,12); j=r.randrange(len(_NOTE)); writing(o,[_NOTE[(j+q)%len(_NOTE)] for q in range(m)],size=.0095,seed=seed*31+i,margin=.17 if 'yellow' in nm else .09,col=r.choice(((.02,.03,.16),(.02,.02,.025),(.02,.03,.16)))); n+=1

    g=GEAR[:]; r.shuffle(g); g=[x for x in g if x not in {h[0] for h in hero}]; gu=list(used);
    for nm in g[:max(3,int(9*k))]:
        s=_size(_mesh(nm)); b_=_basis(nm,r); w,d=(s[2],s[1]) if nm in FLATLIE else s[:2]
        if w*d>area*.22: continue
        b=spot(w*.94,d*.94,r.gauss(0,.45)+(math.pi if r.random()<.15 else 0),60,gu)
        if not b or b[0]>w*d*.12: continue
        o,z,t=_put(root,pile,out,nm,b[1],b[2],b[3],r,b_,tilt=.10,box=box); gu.append(b[4])

    seeds=[(r.uniform(*box[:2])*.8,r.uniform(*box[2:])*.8) for _ in range(max(2,int(4*k)))]
    def small(nm,tl):
        s=_size(_mesh(nm));
        for _ in range(14):
            c=r.choice(seeds); x,y=(c[0]+r.gauss(0,.075),c[1]+r.gauss(0,.06)) if r.random()<.75 else (r.uniform(*box[:2])*.95,r.uniform(*box[2:])*.95); yaw=r.uniform(0,6.3); q=_rect(x,y,s[0],s[1],yaw)
            if q[0]<box[0] or q[1]>box[1] or q[2]<box[2] or q[3]>box[3] or not free(q): continue
            me=_mesh(nm); M,z,t=pile.drop(me,x,y,yaw,_basis(nm,r),tl)
            if z>.10 or t>tl*1.15: continue
            o=place(nm,parent=root); o.matrix_basis=M; pile.add(o,M); out['objs'].append(o); return o
    L=SMALL[:]; r.shuffle(L)
    for nm in L[:max(6,int(16*k))]: small(nm,.34)
    L=TINY[:]; r.shuffle(L)
    for nm in (L*2)[:max(6,int(15*k))]:
        o=small(nm,.40)
        if o and nm=='sticky' and write: writing(o,[r.choice(('call back','tape 413','batteries','heater!','plate?','lunch  $9'))],size=.0135,seed=len(out['objs']),margin=.10)
    for i in range(max(2,int(4*k))):
        x,y=r.uniform(*box[:2])*.92,r.uniform(*box[2:])*.92
        if free((x-.03,x+.03,y-.02,y+.02)): out['paper'].append(tape_strip(root,x,y,pile.height(x,y)+.0004,r.uniform(0,6.3),r.uniform(.03,.07),seed+i))

    if cables:
        for i in range(max(2,int(5*k))):
            x=r.uniform(*box[:2])*.9; y=box[3]; P=[]; a=-math.pi/2; rad=r.choice((.0016,.0022,.0022,.0030))
            tw=r.choice((0,0,1,-1)); turned=0
            for j in range(r.randint(26,44)):
                P.append((x,y)); a+=r.gauss(0,.30)+(.42*tw if 8<j<8+16 and tw else 0); x+=math.cos(a)*.026; y+=math.sin(a)*.026
                if x<box[0]+.03 or x>box[1]-.03: a=math.pi-a; x=max(box[0]+.03,min(box[1]-.03,x))
                if y<box[2]+.03: a=-a; y=box[2]+.03
                if y>box[3]: break
            hz=[pile.height(px,py) if free((px-.005,px+.005,py-.005,py+.005)) else .0 for px,py in P]; hz=[min(h,.16) for h in hz]
            up=[max(hz[max(0,j-1):j+2]) for j in range(len(hz))]; sm=[max(up[j],(up[max(0,j-1)]+up[j]*2+up[min(len(up)-1,j+1)])/4) for j in range(len(up))]
            pts=[(px,py,h+rad+.0004+.0018*(j%7==3)*i*.3) for j,((px,py),h) in enumerate(zip(P,sm))]
            if len(pts)>4: out['cables'].append(cable(root,[(pts[0][0],box[3]+.02,-.06)]+pts,rad,r.choice(((.012,.012,.013),(.012,.012,.013),(.16,.15,.13),(.10,.012,.010))),n=len(pts)*4,seed=i))
    out['crumbs']=_crumbs(root,pile,r,box,int(420*k)); out['pile']=pile; return out

BIG=['cardboard_box','metal_toolbox','suitcase_a','plastic_crate_03','books_row','ammo_box','boombox','filmstrip_projector_8mm','transceiver_set','power_box','portable_searchlight','cardboard_box','books_row','plastic_thermos','security_camera','pastic_torch_6v','vintage_flashlight','retro_multimeter','camera','ammo_box','binoculars']
def shelf_mess(center,size,seed=1,parent=None,rot=0,avoid=(),density=1.0,items=None):
    r=random.Random(f'shelf{seed}'); W,H,Z=size; root=_root(center,rot,parent,'架子'); out={'root':root,'objs':[],'cables':[],'paper':[]}; pile=_Pile(0); x=-W/2+r.uniform(0,.02); L=[]; pool=list(items or BIG)
    ri=Matrix.Rotation(-rot,3,'Z'); av=[]
    for a in avoid:
        q=[ri@(Vector((u,v,0))-Vector((center[0],center[1],0))) for u in a[:2] for v in a[2:4]]; av.append((min(p.x for p in q),max(p.x for p in q)))
    while x<W/2-.05:
        if not L: L=pool[:]; r.shuffle(L)
        fit=None
        for nm in L:
            s=_size(_mesh(nm)); yaw=r.gauss(0,.10); w,d=s[0],s[1]
            if d>H and w<=H: yaw+=math.pi/2; w,d=d,w
            if s[2]<Z-.01 and d<=H*1.12 and x+w<=W/2+.01 and not any(x<b and x+w>a for a,b in av): fit=(nm,w,d,yaw,s); break
        L=[q for q in L if not fit or q!=fit[0]]
        if not fit:
            x+=.04; continue
        nm,w,d,yaw,s=fit; q=_rect(0,0,s[0],s[1],yaw); hw=q[1]; y=r.uniform(-1,1)*max(0,(H-(q[3]-q[2]))/2)*.8
        o,z,_=_put(root,pile,out,nm,x+hw,y,yaw,r,tilt=0); x+=hw*2+(r.uniform(.0,.012) if r.random()<.7 else r.uniform(.03,.09))*(2-density)

    for nm in ('cassette','cassette','cassette','binder_closed','book_b','clipboard','walkman','medical_tape','paper_stack','cassette','measuring_tape','signal_flashlight','book_d','note_stack','pliers','cassette_recorder','screwdriver','can_rusted','lightbulb')*2:
        if r.random()>.75*density: continue
        me=_mesh(nm); s=_size(me)
        for _ in range(10):
            u,v,yaw=r.uniform(-W/2,W/2),r.uniform(-H/2,H/2),r.uniform(0,6.3); q=_rect(u,v,s[0],s[1],yaw)
            if q[0]<-W/2 or q[1]>W/2 or q[2]<-H/2-.02 or q[3]>H/2 or any(q[0]<b and q[1]>a for a,b in av): continue
            M,z,t=pile.drop(me,u,v,yaw,_basis(nm,r),.30); top=max((M@Vector(c)).z for c in [(a*s[0]/2,b*s[1]/2,k*s[2]) for a in(-1,1) for b in(-1,1) for k in(0,1)])
            if top>Z-.012 or t>.34: continue
            o=place(nm,parent=root); o.matrix_basis=M; pile.add(o,M); out['objs'].append(o); break
    for i in range(max(1,int(W*2*density))):
        u=r.uniform(-W/2+.05,W/2-.05); h=pile.height(u,0); dr=r.uniform(.05,.16); u2=u+r.uniform(-.2,.2)
        out['cables'].append(cable(root,[(u,H*.3,h+.004),(u+.01,-H*.2,pile.height(u+.01,-H*.2)+.004),(u+.02,-H/2-.006,.004),((u+u2)/2,-H/2-.012,-dr),(u2,-H/2-.006,.003),(u2,-H*.25,pile.height(u2,-H*.25)+.004)],r.choice((.0022,.003)),r.choice(((.012,.012,.013),(.16,.15,.13),(.30,.10,.012))),n=70,seed=i))
    out['crumbs']=_crumbs(root,pile,r,(-W/2,W/2,-H/2,H/2),int(160*W)); out['pile']=pile; return out
