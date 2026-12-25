"""render script"""
import bpy,os,math,random
from mathutils import Vector,Matrix
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); LIB=R+'/sets/props13.blend'; TX=R+'/sets/tex13/'; D=bpy.data; TOP=.735
NAMES=('cardboard_box_01','cigarette_pack','clipboard','medical_tape','mounted_fluorescent_lights','office_notepads','plastic_crate_01','plastic_crate_02','plastic_monobloc_chair_01','plastic_thermos','round_spectacles','service_pistol','small_plastic_torch','stationery_supplies','tea_set_01','trashbag','vintage_lighter')
_C={}
def _load(n):
    if n not in _C:
        with D.libraries.load(LIB,link=False) as (a,t): t.collections=[n]
        _C[n]=t.collections[0]
    return _C[n]
def _empty(n,loc,rz):
    e=D.objects.new(n,None); e.empty_display_size=.03; bpy.context.scene.collection.objects.link(e); e.location=loc; e.rotation_euler=(0,0,rz); return e
def put(n,loc,rz=0,parts=None,center=False,rot=None,scale=1):
    """render script"""
    c=_load(n); e=_empty(n+'_根',loc,rz); e.scale=(scale,)*3
    for o in c.objects:
        if o.type!="MESH" or(parts and not o.name.split('.')[0].endswith(tuple(parts))): continue
        q=o.copy(); bpy.context.scene.collection.objects.link(q); q.parent=e; q.parent_type="OBJECT"; q.parent_bone=""; q.constraints.clear(); q.modifiers.clear(); q.matrix_parent_inverse=Matrix(); M=o.matrix_basis.copy()
        if center: M.translation=(0,0,0)
        if rot: M=rot.to_4x4()@M
        q.matrix_basis=M
        if center:
            zs=[(M@Vector(v)).z for v in o.bound_box]; q.location.z-=min(zs)
    return e
def pistol(loc=(.40,9.96),rz=2.30,z=TOP):
    """render script"""
    import sys; d=os.path.dirname(os.path.abspath(__file__))+'/props'; d in sys.path or sys.path.insert(0,d)
    import pistol19; return pistol19.build((loc[0],loc[1],z),rz)
def img(p,data=False):
    i=D.images.load(p,check_existing=True); i.colorspace_settings.name='Non-Color' if data else 'sRGB'; return i
def scanmat(name,tex,size=1.2,axis='OBJECT',tint=None,rough=(0,1),bump=1.0,disp=.0012,rot=0):
    """render script"""
    m=D.materials.new(name); m.use_nodes=True; nt=m.node_tree; N=nt.nodes; L=nt.links; b=N['Principled BSDF']
    tc=N.new('ShaderNodeTexCoord'); ge=N.new('ShaderNodeNewGeometry'); mp=N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(1/size,)*3; mp.inputs['Rotation'].default_value=(0,0,rot); L.new(ge.outputs['Position'] if axis=='WORLD' else tc.outputs['Object'],mp.inputs[0])
    def T(k,d): t=N.new('ShaderNodeTexImage'); t.image=img(TX+f'{tex}_{k}.jpg',d); t.projection='BOX'; t.projection_blend=.15; L.new(mp.outputs[0],t.inputs[0]); return t.outputs[0]
    c=T('Diffuse',False)
    if tint: x=N.new('ShaderNodeMix'); x.data_type='RGBA'; x.blend_type='MULTIPLY'; x.inputs[0].default_value=1; L.new(c,x.inputs[6]); x.inputs[7].default_value=(*tint,1); c=x.outputs[2]
    L.new(c,b.inputs['Base Color'])
    r=N.new('ShaderNodeMapRange'); L.new(T('Rough',True),r.inputs[0]); r.inputs[3].default_value,r.inputs[4].default_value=rough; L.new(r.outputs[0],b.inputs['Roughness'])
    h=N.new('ShaderNodeBump'); h.inputs['Distance'].default_value=disp; h.inputs['Strength'].default_value=bump; L.new(T('Displacement',True),h.inputs['Height']); L.new(h.outputs[0],b.inputs['Normal']); return m
def floor(wet=.5,spots=()):
    """render script"""
    m=scanmat('扫描_水泥地','concrete_floor_worn_001',2.2,'WORLD',tint=(.36,.33,.29),rough=(.45,.95),disp=.004); nt=m.node_tree; N=nt.nodes; L=nt.links; b=N['Principled BSDF']; ge=N.new('ShaderNodeNewGeometry')
    def noise(sc,d=7,dist=.4): n=N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=sc; n.inputs['Detail'].default_value=d; n.inputs['Distortion'].default_value=dist; L.new(ge.outputs['Position'],n.inputs['Vector']); return n.outputs[0]
    def ramp(x,a,b_,c=0,d=1): r=N.new('ShaderNodeMapRange'); r.interpolation_type='SMOOTHSTEP'; L.new(x,r.inputs[0]); [setattr(r.inputs[i+1],'default_value',v) for i,v in enumerate((a,b_,c,d))]; return r.outputs[0]
    def mix(f,x,col): q=N.new('ShaderNodeMix'); q.data_type='RGBA'; q.blend_type='MULTIPLY'; L.new(f,q.inputs[0]); L.new(x,q.inputs[6]); q.inputs[7].default_value=(*col,1); return q.outputs[2]
    w=ramp(noise(.95),.66-.18*wet,.70-.18*wet); dirt=ramp(noise(3.1,9,1.2),.44,.68)
    for x_,y_,r_ in spots:
        dv=N.new('ShaderNodeVectorMath'); dv.operation='DISTANCE'; L.new(ge.outputs['Position'],dv.inputs[0]); dv.inputs[1].default_value=(x_,y_,0)
        ad=N.new('ShaderNodeMath'); ad.operation='MULTIPLY_ADD'; L.new(noise(2.6,7,.8),ad.inputs[0]); ad.inputs[1].default_value=r_*1.3; L.new(dv.outputs['Value'],ad.inputs[2])
        mx=N.new('ShaderNodeMath'); mx.operation='MAXIMUM'; L.new(w,mx.inputs[0]); L.new(ramp(ad.outputs[0],r_*1.62,r_*1.74,1,0),mx.inputs[1]); w=mx.outputs[0]
    c=b.inputs['Base Color'].links[0].from_socket; c=mix(dirt,c,(.30,.26,.20)); c=mix(w,c,(.34,.33,.32)); L.new(c,b.inputs['Base Color'])
    r0=b.inputs['Roughness'].links[0].from_socket; q=N.new('ShaderNodeMix'); L.new(w,q.inputs[0]); L.new(r0,q.inputs[2]); pud=ramp(noise(1.7,3),.35,.7,.045,.10); L.new(pud,q.inputs[3]); L.new(q.outputs[0],b.inputs['Roughness'])
    for n_ in N:
        if n_.type=='BUMP': st=ramp(w,0,1,1,.016); L.new(st,n_.inputs['Strength'])
    k=0
    for o in D.objects:
        if o.type=='MESH' and o.name.split('.')[0] in('地面','地','地板','水泥地'):
            k+=1
            for s in o.material_slots: s.link='OBJECT'; s.material=m
    if not k: print('MSG 没找到地面物体')
    return m
def cabbage_bits(P,seed=0):
    """render script"""
    R_=random.Random(seed); m=_m('掉地菜叶',(.3,.36,.12),.42,**{'Subsurface Weight':.25}); nt=m.node_tree
    if not nt.nodes.get('叶色'): v=nt.nodes.new('ShaderNodeVertexColor'); v.name='叶色'; v.layer_name='叶色'; nt.links.new(v.outputs[0],nt.nodes['Principled BSDF'].inputs['Base Color'])
    for k,(x,y,l,rz) in enumerate(P):
        nu,nv=34,26; V=[];C=[]; a,b,c=[R_.uniform(0,6) for _ in range(3)]; tear=R_.uniform(.55,.95); br=R_.uniform(.35,1.0)
        for i in range(nu):
            t=i/(nu-1); half=l*(.11+.40*math.sin(min(1,t*1.12)*math.pi*.82)**1.3)
            for j in range(nv):
                q=j/(nv-1)*2-1; e=abs(q)**2.4*t; ruf=.055*l*e*(math.sin(19*t+a+q)+.6*math.sin(33*t+b)+.5*math.sin(11*q+7*t+c)); rib=max(0,1-abs(q)*(3+7*t))*(1-t)**.6; z=.004+.030*l*(1-rib)*abs(q)*t+max(-.003,ruf)+.045*l*rib*(1-abs(q))+.05*l*max(0,math.sin(t*3+c))**3
                px=half*q*(1+.06*math.sin(41*t+a)*e); py=l*(t-.4)+.02*l*math.sin(q*9+b)*t
                if t>tear: py=l*(tear-.4)+(py-l*(tear-.4))*(.75+.25*(.5+.5*math.sin(q*3+c)))
                V.append((px,py,max(.0006,z))); vein=.5+.5*math.cos(q*26*(1-.3*t)+t*9); g=(.50,.48,.34) if rib>.35 else None
                col=[.13+.10*vein,.165+.09*vein,.045+.035*vein] if not g else list(g); d=br*max(0,math.sin(t*11+a)*math.sin(q*6+b)); col=[u*(1-d)+w*d for u,w in zip(col,(.13,.075,.02))]; C.append((*col,1))
        o=_obj('白菜叶',V,[(i*nv+j,i*nv+j+1,(i+1)*nv+j+1,(i+1)*nv+j) for i in range(nu-1) for j in range(nv-1)],m,(x,y,0),rz); at=o.data.color_attributes.new('叶色','FLOAT_COLOR','POINT')
        for i,c_ in enumerate(C): at.data[i].color=c_
        md=o.modifiers.new('厚','SOLIDIFY'); md.thickness=.0016
def _m(name,col,rough=.6,**k):
    m=D.materials.get(name)
    if not m:
        m=D.materials.new(name); m.use_nodes=True; P=m.node_tree.nodes['Principled BSDF'].inputs; P['Base Color'].default_value=(*col,1); P['Roughness'].default_value=rough
        for a,b in k.items(): P[a].default_value=b
    return m
def _obj(name,V,F,m,loc=(0,0,0),rz=0,smooth=True):
    me=D.meshes.new(name); me.from_pydata(V,[],F); me.update(); me.materials.append(m); o=D.objects.new(name,me); bpy.context.scene.collection.objects.link(o); o.location=loc; o.rotation_euler=(0,0,rz)
    if smooth: me.shade_smooth()
    return o
def band(loc,r,seed=0,col=(.42,.17,.05)):
    """render script"""
    R_=random.Random(seed); cu=D.curves.new('皮筋','CURVE'); cu.dimensions='3D'; cu.bevel_depth=.0009; cu.bevel_resolution=2; s=cu.splines.new('NURBS'); n=14; s.points.add(n-1); s.use_cyclic_u=True; ph=R_.random()*6; e=R_.uniform(.35,.8)
    for i in range(n): a=6.2832*i/n; s.points[i].co=(r*math.cos(a)*(1+.18*math.sin(2*a+ph)),r*e*math.sin(a)*(1+.25*math.sin(3*a+ph)),.0011+.0016*max(0,math.sin(2*a+ph*2)),1)
    cu.materials.append(_m('皮筋_旧',col,.55,**{'Subsurface Weight':.2})); o=D.objects.new('皮筋',cu); bpy.context.scene.collection.objects.link(o); o.location=loc; o.rotation_euler=(0,0,R_.random()*6); return o
def paper(name,w,h,loc,rz,m,seed=0,curl=.006,nx=14,ny=18,crease=0,half=False):
    R_=random.Random(seed); a,b,c=[R_.uniform(0,6) for _ in range(3)]; V=[];F=[]
    for j in range(ny+1):
        for i in range(nx+1):
            u,v=i/nx*2-1,j/ny*2-1; z=curl*(max(0,abs(u)-.45)**2*2.2*(1+.6*math.sin(a))+max(0,abs(v)-.5)**2*2.4*(1+.6*math.sin(b)))+curl*.10*(1+math.sin(u*3+a)*math.cos(v*2.4+b))
            if crease: z+=crease*max(0,1-abs(v-.05)*9)
            V.append((u*w/2,v*h/2,z+.0006))
    F=[(j*(nx+1)+i,j*(nx+1)+i+1,(j+1)*(nx+1)+i+1,(j+1)*(nx+1)+i) for j in range(ny) for i in range(nx)]
    o=_obj(name,V,F,m,loc,rz); uv=o.data.uv_layers.new();
    for l in o.data.loops: v=V[l.vertex_index]; uv.data[l.index].uv=(.5+v[0]/w*.956,.75+v[1]/h*.452) if half else (v[0]/w+.5,v[1]/h+.5)
    return o
def papermat(name,path=None,col=(.62,.58,.50),rough=.85):
    m=_m(name,col,rough); nt=m.node_tree; N=nt.nodes; b=N['Principled BSDF']; b.inputs['Subsurface Weight'].default_value=.12; b.inputs['Subsurface Radius'].default_value=(.002,.0015,.001)
    if path and not N.get('T'):
        t=N.new('ShaderNodeTexImage'); t.name='T'; t.image=img(path); nt.links.new(t.outputs[0],b.inputs['Base Color'])
    return m
def _in(x,y,av): return any((x-a)**2+(y-b)**2<r*r for a,b,r in av)
def bills(n,loc,seed=0,spread=.02,rz=0,z=TOP):
    """render script"""
    p=R+'/takes/13-06/bill.jpg'; m=papermat('旧票子',p if os.path.exists(p) else None); R_=random.Random(seed); out=[]
    for i in range(n): out.append(paper('旧票',.156,.066,(loc[0]+R_.gauss(0,spread),loc[1]+R_.gauss(0,spread),z+.0008*i),rz+R_.gauss(0,.35 if spread>.01 else .05),m,seed*97+i,.004*R_.uniform(.4,2.2),16,8,R_.uniform(0,.0012),True))
    return out
def bundle(loc,rz=0,seed=0,n=46,z=TOP):
    """render script"""
    p=R+'/takes/13-06/bill.jpg'; R_=random.Random(seed); e=_empty('旧钞捆',(loc[0],loc[1],z),rz); mt=papermat('旧票子',p if os.path.exists(p) else None); V=[];F=[];U=[]; nx,ny=12,6; zc=0
    for k in range(n):
        dx,dy,tw=R_.gauss(0,.0016),R_.gauss(0,.0011),R_.gauss(0,.010); w,h=.156/2,.066/2; b0=len(V); lift=[R_.random()**5*.004 for _ in range(4)]; t=.00042*R_.uniform(.8,1.5); zc+=t
        for j in range(ny+1):
            for i in range(nx+1):
                u,v=i/nx*2-1,j/ny*2-1; sq=1-.34*math.exp(-(u/.10)**2)*(k/n); bulge=1+.22*abs(u)**2
                q=lift[(u>0)*2+(v>0)]*max(0,abs(u)-.6)*max(0,abs(v)-.3)*3.5
                x,y=u*w+dx,v*h+dy; V.append((x-y*tw,y+x*tw,zc*sq*bulge+q+.0002*math.sin(u*7+k))); U.append((.5+u*.478,.976-.226*(1-v)))
        F+=[(b0+j*(nx+1)+i,b0+j*(nx+1)+i+1,b0+(j+1)*(nx+1)+i+1,b0+(j+1)*(nx+1)+i) for j in range(ny) for i in range(nx)]
    o=_obj('旧钞捆_纸',V,F,mt,smooth=False); o.parent=e; uv=o.data.uv_layers.new()
    for l in o.data.loops: uv.data[l.index].uv=U[l.vertex_index]
    H=zc*.66; cu=D.curves.new('勒着的皮筋','CURVE'); cu.dimensions='3D'; cu.bevel_depth=.0011; s=cu.splines.new('POLY'); P=[(-.0345,-.0004),(-.034,H+.0012),(.034,H+.0012),(.0345,-.0004)]; s.points.add(3); s.use_cyclic_u=True
    for i,(y,zz) in enumerate(P): s.points[i].co=(.001*(i%2),y,zz+.0008,1)
    cu.materials.append(_m('皮筋_旧',(.42,.17,.05),.55)); b=D.objects.new('勒着的皮筋',cu); bpy.context.scene.collection.objects.link(b); b.parent=e; return e
def crumbs(n,box,m,size,seed,av=(),z=TOP,flat=.35):
    """render script"""
    R_=random.Random(seed); V=[];F=[]; cl=[(R_.uniform(box[0],box[2]),R_.uniform(box[1],box[3]),R_.uniform(.02,.09)) for _ in range(7)]
    for _ in range(n):
        cx,cy,cr=R_.choice(cl); x,y=R_.gauss(cx,cr),R_.gauss(cy,cr*.8)
        if not(box[0]<x<box[2] and box[1]<y<box[3]) or _in(x,y,av): continue
        s=size*R_.uniform(.35,1.3); a=R_.random()*6; l=R_.uniform(1.2,2.8); b0=len(V)
        for i in range(6): t=6.2832*i/6; px,py=math.cos(t)*s*l,math.sin(t)*s; V.append((x+px*math.cos(a)-py*math.sin(a),y+px*math.sin(a)+py*math.cos(a),z+.0002+R_.random()*s*.4))
        V.append((x,y,z+s*flat*2)); V.append((x,y,z)); F+=[(b0+i,b0+(i+1)%6,b0+6) for i in range(6)]+[(b0+(i+1)%6,b0+i,b0+7) for i in range(6)]
    return _obj('碎屑',V,F,m)
def shells(n,box,seed,av=(),z=TOP):
    """render script"""
    R_=random.Random(seed); V=[];F=[];K=[]; cl=[(R_.uniform(box[0],box[2]),R_.uniform(box[1],box[3])) for _ in range(4)]; nu,nv=9,7
    for _ in range(n):
        c=R_.choice(cl); x0,y0=R_.gauss(c[0],.045),R_.gauss(c[1],.035)
        if not(box[0]<x0<box[2] and box[1]<y0<box[3]) or _in(x0,y0,av): continue
        l,w,h=R_.uniform(.0060,.0078),R_.uniform(.0021,.0027),R_.uniform(.0012,.0017); a=R_.random()*6.28; up=R_.random()<.6; tl=R_.uniform(-.25,.25); b0=len(V)
        for i in range(nu):
            t=i/(nu-1); r=(math.sin(math.pi*t**.72))**.75
            for j in range(nv):
                q=(j/(nv-1)-.5)*math.pi; px,py=(t-.5)*2*l,w*r*math.sin(q); pz=h*r*math.cos(q); pz=pz if up else h-pz; pz+=tl*py*.5+abs(tl)*w*.5
                V.append((x0+px*math.cos(a)-py*math.sin(a),y0+px*math.sin(a)+py*math.cos(a),z+.0002+pz)); K.append(j)
        F+=[(b0+i*nv+j,b0+i*nv+j+1,b0+(i+1)*nv+j+1,b0+(i+1)*nv+j) for i in range(nu-1) for j in range(nv-1)]
    m=_m('瓜子壳条纹',(.3,.27,.22),.55); nt=m.node_tree
    o=_obj('瓜子壳',V,F,m); at=o.data.color_attributes.new('纹','FLOAT_COLOR','POINT')
    for i,j in enumerate(K): g=(.42,.37,.29) if j%2 else (.035,.028,.022); at.data[i].color=(*g,1)
    if not nt.nodes.get('纹'): v=nt.nodes.new('ShaderNodeVertexColor'); v.name='纹'; v.layer_name='纹'; nt.links.new(v.outputs[0],nt.nodes['Principled BSDF'].inputs['Base Color'])
    md=o.modifiers.new('厚','SOLIDIFY'); md.thickness=.00025; return o
def leaves(n,box,seed,av=(),z=TOP):
    """render script"""
    R_=random.Random(seed); V=[];F=[]; cl=[(R_.uniform(box[0],box[2]),R_.uniform(box[1],box[3])) for _ in range(3)]; nu,nv=12,5
    for _ in range(n):
        c=R_.choice(cl); x0,y0=R_.gauss(c[0],.05),R_.gauss(c[1],.04)
        if not(box[0]<x0<box[2] and box[1]<y0<box[3]) or _in(x0,y0,av): continue
        l,w=R_.uniform(.005,.012),R_.uniform(.0014,.0030); a=R_.random()*6.28; cv=R_.uniform(-1.6,1.6); roll=R_.uniform(1.2,2.9); b0=len(V); ph=R_.random()*6
        for i in range(nu):
            t=i/(nu-1); r=max(.10,math.sin(math.pi*t)**.8); an=a+cv*(t-.5); px,py=x0+l*(t-.5)*2*math.cos(a+cv*(t-.5)*.5),y0+l*(t-.5)*2*math.sin(a+cv*(t-.5)*.5)
            for j in range(nv):
                q=(j/(nv-1)-.5)*roll; d=w*r*math.sin(q); V.append((px-d*math.sin(an),py+d*math.cos(an),z+.0003+w*r*(1-math.cos(q))*.9+.0007*max(0,math.sin(t*5+ph))))
        F+=[(b0+i*nv+j,b0+i*nv+j+1,b0+(i+1)*nv+j+1,b0+(i+1)*nv+j) for i in range(nu-1) for j in range(nv-1)]
    o=_obj('湿茶叶',V,F,_m('茶叶片',(.075,.062,.022),.38,**{'Subsurface Weight':.15})); md=o.modifiers.new('厚','SOLIDIFY'); md.thickness=.0002; return o
def ring(x,y,r,seed):
    R_=random.Random(seed); V=[];F=[]; n=60; g=R_.uniform(1.5,5)
    for i in range(n):
        a=6.2832*i/n; w=.0016*(1+.7*math.sin(a+g)); k=1+.012*math.sin(3*a+g)
        for q in(-w,w): V.append((x+(r*k+q)*math.cos(a),y+(r*k+q)*math.sin(a),TOP+.0003))
    F=[(2*i,2*i+1,(2*i+3)%(2*n),(2*i+2)%(2*n)) for i in range(n) if math.sin(6.2832*i/n+g)>-.75]; return _obj('杯底印',V,F,_m('茶渍印',(.05,.018,.006),.22,Alpha=.62))
def table(avoid=(),seed=13,money=True,old=()):
    """render script"""
    m=scanmat('扫描_桌面','wood_table_worn',1.3,'WORLD',tint=(1.0,.50,.32),rough=(.05,.62),bump=.6,disp=.0008,rot=0); m.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value=.24
    o=D.objects.get('桌板')
    if o:
        for s in o.material_slots: s.link='OBJECT'; s.material=m
    av=list(avoid)+[(.17,10.37,.07),(.45,10.32,.24)]; ok=lambda x,y,r:not _in(x,y,[(a,b,c+r) for a,b,c in avoid]); r=random.Random(seed)
    for q in list(D.objects):
        if q.name.startswith(('cigarette_pack','茶渍圈')): q.hide_render=True
    lay=lambda ax,a:Matrix.Rotation(a,3,ax)
    if ok(.63,10.05,.05): put('cigarette_pack',(.65,10.06,TOP),.7,['pack_main','foil','cigarettes'],rot=lay('X',math.pi/2))
    for x,y,a in((.56,10.12,.3),(.60,9.90,2.1),(.20,9.86,1.2)):
        if ok(x,y,.04): put('cigarette_pack',(x,y,TOP),a,['pack_cigarette'],center=True,rot=lay('X',math.pi/2))
    if ok(.71,9.93,.04): put('vintage_lighter',(.71,9.93,TOP),1.9,rot=lay('X',math.pi/2))
    if ok(.02,10.06,.09): put('round_spectacles',(.02,10.08,TOP),2.7)
    if ok(-.12,9.93,.1): put('office_notepads',(-.14,9.95,TOP),.25,['note_stack'],center=True)
    if ok(.80,10.14,.05): put('office_notepads',(.80,10.14,TOP),.9,['sticky_stack'],center=True)
    for k,(x,y,a) in {'pen_blue':(.10,9.90,.5),'pen_red':(-.05,9.98,1.4),'pencil_old':(.74,10.02,2.4),'eraser':(.86,9.92,.3)}.items():
        if ok(x,y,.05): put('stationery_supplies',(x,y,TOP),a,[k],center=True)
    if ok(-.33,10.02,.05): put('medical_tape',(-.33,10.05,TOP),.5)
    if money:
        for i,(x,y,a) in enumerate(((.93,10.02,.2),(.97,9.95,-.1),(.95,10.0,1.2),(.92,10.12,.4),(-.02,10.21,.9))):
            if ok(x,y,.08): bundle((x,y),a,i,z=TOP+(.0 if i not in(2,) else .021))
        for x,y,n,s in((.72,10.0,4,.03),(.12,9.99,3,.025),(-.24,9.84,3,.03)):
            if ok(x,y,.09): bills(n,(x,y),int(x*100)+77,s,r.random()*3)
    for i in range(9):
        x,y=r.uniform(-.3,1.0),r.uniform(9.8,10.15)
        if ok(x,y,.03): band((x,y,TOP),r.uniform(.014,.026),i,(.42,.17,.05) if i%3 else (.35,.05,.04))
    for i in range(7):
        x,y=r.uniform(-.2,.85),r.uniform(9.82,10.2); ring(x,y,r.choice((.021,.024,.031)),i)
    b=(-.6,9.78,1.05,10.24); shells(34,b,5,avoid); leaves(16,b,6,avoid); crumbs(260,(.45,9.84,1.0,10.14),_m('烟灰末',(.33,.32,.30),.95),.0006,7,avoid)
    n=papermat('收据纸',None,(.66,.63,.57))
    for i,(x,y,w,h) in enumerate(((.24,9.93,.058,.15),(.66,9.86,.08,.12),(-.40,9.88,.058,.19))):
        if ok(x,y,.07): paper('收据',w,h,(x,y,TOP+.0004),r.random()*3,n,40+i,.012,10,22,.002)
def finish(cam,focus,N,keys=(),fill=.025,wear=.7,depth=.30,haze=.006):
    """render script"""
    import look
    for n in ('墙上的羽绒服1','墙上的羽绒服2','墙上的羽绒服3'):
        if n in D.objects: D.objects[n].hide_render=True
    for m in D.materials:
        if m.node_tree and '灯管' in m.name and m.name!='灯管亮着' and not m.get('暗过'):
            m['暗过']=1
            for q in m.node_tree.nodes:
                if q.type=='BSDF_PRINCIPLED' and not q.inputs['Emission Strength'].is_linked: q.inputs['Emission Strength'].default_value*=.35
                if q.type=='EMISSION': q.inputs['Strength'].default_value*=.35
    look.lowkey(key=['桌上灯管','暖边光',*keys],fill=fill); names=[m.name for m in D.materials]; soft=[n for n in names if any(k in n for k in('瓷','盖碗','杯','桌面','手机','白菜','cabbage'))]
    look.wear(.22,only=soft) if soft else None; look.wear(wear,skip=('茶汤','茶面','湿','PRINT')); look.haze(haze); look.camera(cam,focus=focus,depth=depth,frames=(1,N))
def tube(loc=(.05,11.02,1.62),rz=.10,power=24,color=(.86,1,.90),length=1.2):
    """render script"""
    e=_empty('灯吊架',(loc[0],loc[1],2.38),rz); dz=loc[2]-2.38; h=length/2
    gl=_m('灯管亮着',(.9,.95,1),.3); P=gl.node_tree.nodes['Principled BSDF'].inputs; P['Emission Color'].default_value=(*color,1); P['Emission Strength'].default_value=26
    wh=_m('灯架旧白漆',(.33,.33,.30),.5); mt=_m('灯架铁',(.10,.095,.09),.45,Metallic=.8)
    def cyl(name,a,b,r,m,n=24):
        a,b=Vector(a),Vector(b); d=(b-a).normalized(); u=d.orthogonal().normalized(); v=d.cross(u); V=[p+r*(u*math.cos(6.2832*i/n)+v*math.sin(6.2832*i/n)) for p in(a,b) for i in range(n)]
        o=_obj(name,V,[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)]+[tuple(range(n))[::-1],tuple(range(n,2*n))],m); o.parent=e; return o
    t=cyl('桌上灯管_管',(-h,0,dz),(h,0,dz),.013,gl); t.visible_shadow=False
    for s in(-1,1): cyl('灯头',(s*h,0,dz),(s*(h+.03),0,dz),.015,wh); cyl('吊链',(s*h*.8,0,dz+.06),(s*h*.8,0,0),.0016,mt,8)
    b=_obj('灯架',[(x,y,dz+z) for x in(-h-.04,h+.04) for y,z in((-.05,.03),(-.028,.066),(.028,.066),(.05,.03))],[(0,1,5,4),(1,2,6,5),(2,3,7,6),(0,3,2,1),(4,5,6,7)],wh,smooth=False); b.parent=e
    l=D.lights.new('桌上灯管','AREA'); l.shape='RECTANGLE'; l.size=length; l.size_y=.03; l.energy=power; l.color=color; o=D.objects.new('桌上灯管',l); bpy.context.scene.collection.objects.link(o); o.parent=e; o.location=(0,-.004,dz-.016); o.rotation_euler=(-.35,0,0); o.visible_camera=False
    return o,e
def warm(loc=(-1.25,10.75,1.05),to=(.35,10.0,.75),power=24,color=(1,.45,.16),size=.16):
    l=D.lights.new('暖边光','AREA'); l.size=size; l.energy=power; l.color=color; o=D.objects.new('暖边光',l); bpy.context.scene.collection.objects.link(o); o.location=loc; o.rotation_euler=(Vector(to)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); o.visible_camera=False; return o
