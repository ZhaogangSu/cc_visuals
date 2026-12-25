"""render script"""
import sys,os,bpy,bmesh,math,random
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,os.path.join(HERE,'..','_06b')); sys.path.insert(0,os.path.join(HERE,'..','..','lib'))
import util as U, text3d as T, look, numpy as np
from mathutils import Vector,Matrix
frames,_=U.setup(HERE)
D=bpy.data; COL=bpy.context.scene.collection; rnd=random.Random(612)
R=Vector((.744,-.668,0)).normalized(); N=Vector((-.668,-.744,0)).normalized(); O=Vector((10.66,14.63,0)); FL=.19; UP=Vector((0,0,1))
P=lambda u,n,z: O+R*u+N*n+Vector((0,0,z))
FR=np.arange(1,frames+1); TT=(FR-1)/30
bpy.context.view_layer.update()
U.hide('大道','远景','码头','灯_大道','灯_远景')

AS=os.path.join(HERE,'..','..','assets','06-52')

def fc(ob,path,idx,fs,vs,interp=1):
    """render script"""
    v=float(vs[0])
    if idx is None: setattr(ob,path,v if path!='hide_render' else bool(v)); ob.keyframe_insert(path,frame=float(fs[0])); c=U.curves(ob,path)[0]
    else: a=getattr(ob,path); a[idx]=v; ob.keyframe_insert(path,index=idx,frame=float(fs[0])); c=[x for x in U.curves(ob,path) if x.array_index==idx][0]
    n=len(fs); k=c.keyframe_points; k.add(n-len(k)); co=np.empty(2*n,'f'); co[::2]=fs; co[1::2]=vs; k.foreach_set('co',co); k.foreach_set('interpolation',np.full(n,interp,'i')); c.update()
def empty(name,M=None,parent=None):
    o=D.objects.new(name,None); COL.objects.link(o); o.empty_display_size=.05; o.parent=parent
    if M is not None: o.matrix_world=M
    return o
def obj(name,data,parent=None): o=D.objects.new(name,data); COL.objects.link(o); o.parent=parent; return o
def mesh(name,V,F,m=None,smooth=False,uv=None):
    me=D.meshes.new(name); me.from_pydata([tuple(v) for v in V],[],F); me.update()
    if m: me.materials.append(m)
    if smooth: me.polygons.foreach_set('use_smooth',[True]*len(me.polygons))
    if uv is not None:
        l=me.uv_layers.new(name='UVMap'); vi=np.empty(len(me.loops),'i'); me.loops.foreach_get('vertex_index',vi); l.data.foreach_set('uv',np.asarray(uv,'f')[vi].ravel())
    return me
def box(name,w,h,d,m):
    x,y,z=w/2,h/2,d/2; V=[(i,j,k) for i in(-x,x) for j in(-y,y) for k in(-z,z)]
    return mesh(name,V,[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)],m)
def basis(right,up,pos):
    r=right.normalized(); u=up.normalized(); n=r.cross(u); return Matrix(((r.x,u.x,n.x,pos.x),(r.y,u.y,n.y,pos.y),(r.z,u.z,n.z,pos.z),(0,0,0,1)))
def hide_until(o,f): fc(o,'hide_render',None,[0,f],[1,0],0)
def ring(t0,amp,f,damp,t=TT): x=np.clip(t-t0,0,None); return amp*np.exp(-damp*x)*np.sin(2*math.pi*f*x)
def wire(name,pts,rad,m,parent=None):
    c=D.curves.new(name,'CURVE'); c.dimensions='3D'; c.bevel_depth=rad; c.bevel_resolution=1; s=c.splines.new('POLY'); s.points.add(len(pts)-1)
    for p,q in zip(s.points,pts): p.co=(*q,1)
    c.materials.append(m); return obj(name,c,parent)

ch=D.objects['理发椅']; me=ch.data; nv=len(me.vertices); co=np.empty(nv*3,'f'); me.vertices.foreach_get('co',co); co=co.reshape(-1,3)
seen={}; root=list(range(nv))
def find(i):
    while root[i]!=i: root[i]=root[root[i]]; i=root[i]
    return i
for i,c in enumerate(np.round(co/.0008).astype(int)): root[find(i)]=find(seen.setdefault(tuple(c),i))
for e in me.edges: root[find(e.vertices[0])]=find(e.vertices[1])
isl=np.array([find(i) for i in range(nv)]); part=np.ones(nv,'i')
for k in np.unique(isl):
    q=co[isl==k]; lo,hi=q.min(0),q.max(0)
    if lo[0]<-.385 or hi[2]<.055 or (hi[0]<.16 and lo[0]>-.16 and lo[2]<.05): part[isl==k]=0
    elif lo[1]>.235 and lo[2]>.68 and hi[2]>.94: part[isl==k]=2
def cut(which):
    bm=bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table(); bmesh.ops.delete(bm,geom=[v for v in bm.verts if part[v.index]!=which],context='VERTS'); m=D.meshes.new(f'chair{which}'); bm.to_mesh(m); bm.free()
    for x in me.materials: m.materials.append(x)
    if which==1: subdiv_cushion(m)
    else:
        bm=bmesh.new(); bm.from_mesh(m); bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=.0006)
        done=set()
        for v in bm.verts:
            if v in done: continue
            st=[v]; done.add(v); I=[]
            while st:
                x=st.pop(); I.append(x)
                for e in x.link_edges:
                    y=e.other_vert(x)
                    if y not in done: done.add(y); st.append(y)
            if min(q.co.z for q in I)>1.30:
                for q in I: q.co.z-=.150; q.co.y-=.050
        for e in bm.edges: e.smooth=len(e.link_faces)<2 or e.calc_face_angle(0)<math.radians(38)
        for f in bm.faces: f.smooth=True
        bm.to_mesh(m); bm.free()
    a=m.attributes.get('crease_edge') or m.attributes.new('crease_edge','FLOAT','EDGE'); a.data.foreach_set('value',[.85*e.use_edge_sharp for e in m.edges])
    return m
def subdiv_cushion(m):
    """render script"""
    bm=bmesh.new(); bm.from_mesh(m); bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=.0006); bm.verts.ensure_lookup_table(); seen_=set()
    for v in bm.verts:
        if v in seen_: continue
        st=[v]; seen_.add(v); I=[]
        while st:
            x=st.pop(); I.append(x)
            for e in x.link_edges:
                y=e.other_vert(x)
                if y not in seen_: seen_.add(y); st.append(y)
        lo=min(q.co.z for q in I); hi=max(q.co.z for q in I); w=max(q.co.x for q in I)-min(q.co.x for q in I)
        if .58<lo<.62 and .74<hi<.79 and w>.6: break
    else: I=[]
    if I:
        S_=set(I); k0=I[0].co.copy(); ed=[e for e in bm.edges if e.verts[0] in S_]; bmesh.ops.subdivide_edges(bm,edges=ed,cuts=5,use_grid_fill=True,smooth=.35); a0=min(bm.verts,key=lambda q:(q.co-k0).length_squared); st=[a0]; S_={a0}
        while st:
            x=st.pop()
            for e in x.link_edges:
                y=e.other_vert(x)
                if y not in S_: S_.add(y); st.append(y)
        for v in S_:
            x,y,z_=v.co; rr_=math.hypot(x,y); an_=math.atan2(y,x)
            if z_>.66:
                k=min(1,(z_-.66)/.08); f_=U.noise.noise(Vector((x*9,y*9,3.))); w_=U.noise.noise(Vector((math.cos(an_)*7,math.sin(an_)*7,rr_*5)))
                v.co.z+=k*(-.024*math.exp(-(rr_/.19)**2)+.004*f_+.0045*w_*min(1,rr_/.25)); v.co.x*=1+k*.006*w_; v.co.y*=1+k*.006*w_
    for e in bm.edges: e.smooth=len(e.link_faces)<2 or e.calc_face_angle(0)<math.radians(38)
    for f in bm.faces: f.smooth=True
    bm.to_mesh(m); bm.free()
def chair_mat(m):
    """render script"""
    nt=m.node_tree; L=nt.links; X=nt.nodes; pb=next(n for n in X if n.type=='BSDF_PRINCIPLED'); P_=pb.inputs
    for n in X:
        if n.type=='TEX_IMAGE':
            k=[q for q in('diff','arm','nor') if q in n.image.name]
            if k: cs=n.image.colorspace_settings.name; n.image=D.images.load(os.path.join(AS,'barber_chair',k[0]+'_4k.jpg'),check_existing=True); n.image.colorspace_settings.name='sRGB' if k[0]=='diff' else 'Non-Color'
            if k==['diff']: dif=n
        if n.type=='HUE_SAT': n.inputs['Saturation'].default_value=.78; n.inputs['Value'].default_value=.62
    def M(op,a,b=None,c=None,cl=False):
        n=X.new('ShaderNodeMath'); n.operation=op; n.use_clamp=cl
        for i,v in enumerate((a,b,c)):
            if v is None: continue
            if hasattr(v,'links'): L.new(v,n.inputs[i])
            else: n.inputs[i].default_value=v
        return n.outputs[0]
    tc=X.new('ShaderNodeTexCoord').outputs['Object']
    def nz(sc,det=5,ro=.6,di=0.):
        n=X.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=sc; n.inputs['Detail'].default_value=det; n.inputs['Roughness'].default_value=ro; n.inputs['Distortion'].default_value=di; L.new(tc,n.inputs['Vector']); return n.outputs[0]
    bw=X.new('ShaderNodeRGBToBW'); L.new(dif.outputs[0],bw.inputs[0]); lea=M('SUBTRACT',1,M('MULTIPLY',M('SUBTRACT',bw.outputs[0],.035),18,cl=True),cl=True); met=P_['Metallic'].links[0].from_socket; lea=M('MULTIPLY',lea,M('SUBTRACT',1,met),cl=True)
    vo=X.new('ShaderNodeTexVoronoi'); vo.feature='DISTANCE_TO_EDGE'; vo.inputs['Scale'].default_value=520; L.new(tc,vo.inputs['Vector']); grain=M('MINIMUM',M('MULTIPLY',vo.outputs['Distance'],3.2),1)
    c1=M('ABSOLUTE',M('SUBTRACT',nz(26,3,.55,1.6),.5)); crease=M('MINIMUM',M('MULTIPLY',c1,14),1); c2=M('ABSOLUTE',M('SUBTRACT',nz(75,2,.5,.8),.5)); fine_=M('MINIMUM',M('MULTIPLY',c2,9),1); where=M('MULTIPLY',M('SUBTRACT',nz(5,3),.38),5,cl=True)
    h=M('ADD',M('MULTIPLY',grain,.10),M('MULTIPLY',where,M('ADD',M('MULTIPLY',crease,.62),M('MULTIPLY',fine_,.28))))
    bp=X.new('ShaderNodeBump'); bp.inputs['Distance'].default_value=.0011; L.new(M('MULTIPLY',lea,.75),bp.inputs['Strength']); L.new(h,bp.inputs['Height']); L.new(P_['Normal'].links[0].from_socket,bp.inputs['Normal']); L.new(bp.outputs[0],P_['Normal'])
    ro=P_['Roughness'].links[0].from_socket; worn=nz(3.1,6,.66,.4); lr=M('ADD',.46,M('ADD',M('MULTIPLY',M('SUBTRACT',worn,.5),.55),M('MULTIPLY',M('SUBTRACT',1,crease),.16))); L.new(M('ADD',M('MULTIPLY',ro,M('SUBTRACT',1,lea)),M('MULTIPLY',lr,lea)),P_['Roughness'])
    P_['Specular IOR Level'].default_value=.38; bc=P_['Base Color'].links[0].from_socket; mx=X.new('ShaderNodeMix'); mx.data_type='RGBA'; L.new(M('MULTIPLY',M('MULTIPLY',M('SUBTRACT',1,crease),where),M('MULTIPLY',lea,.75)),mx.inputs[0]); L.new(bc,mx.inputs[6]); mx.inputs[7].default_value=(.085,.066,.048,1); L.new(mx.outputs[2],P_['Base Color']); m.name='BarberShopChair_LOOKED'
M0=ch.matrix_world.copy(); ch.hide_render=True; chair_mat(me.materials[0])
cb=obj('chair_base',cut(0))
BANG,BACK_=12.25,13.0
tip=empty('chair_tip',basis(R,UP,P(0,.73,FL))); th=np.zeros(frames)
for i,t in enumerate(TT):
    if BANG-.32<t<=BANG: th[i]=23.6*((t-BANG+.32)/.32)**2
    elif BANG<t<=BACK_: x=t-BANG; th[i]=23.6-2.6*abs(math.sin(x*11))*math.exp(-5*x)-.25*math.sin(x*31)*math.exp(-2*x)
    elif BACK_<t<=BACK_+.46: th[i]=23.6*(1-((t-BACK_)/.46)**2)
    elif t>BACK_+.46: x=t-BACK_-.46; th[i]=2.6*abs(math.sin(x*8.5))*math.exp(-3.2*x)
tipr=empty('chair_tip_r',None,tip); fc(tipr,'rotation_euler',0,FR,-np.radians(th)); TI=tip.matrix_world.inverted()
spin=empty('chair_spin',M0); spin.rotation_mode='XYZ'; z0=spin.rotation_euler.z; bpy.context.view_layer.update()
for o in(cb,spin): o.parent=tipr; o.matrix_parent_inverse=TI.copy()
cb.matrix_basis=M0
obj('chair_seat',cut(1),spin); hinge=empty('chair_hinge',None,spin); hinge.location=(0,.28,.73); obj('chair_back',cut(2),hinge).location=(0,-.28,-.73)
A=-24+160*np.exp(-TT/1.6); x=np.clip((TT-BANG+.35)/.4,0,1); A=A*(1-.75*x*x*(3-2*x)); fc(spin,'rotation_euler',2,FR,z0+np.radians(A))
B=26*np.exp(-.8*TT)*np.cos(2*math.pi*.95*TT)+ring(BANG,11,2.1,3.)+ring(BACK_+.46,-9,1.5,2.2); fc(hinge,'rotation_euler',0,FR,np.radians(-np.clip(B,-6,30)))

def steam_mat(name,strength,speed,seed,w0=.3,h0=.6):
    m=D.materials.new(name); m.use_nodes=True; nt=m.node_tree; L=nt.links; nt.nodes.clear()
    def X(k,**a):
        n=nt.nodes.new(k)
        for i,j in a.items(): setattr(n,i,j)
        return n
    def mth(op,a,b):
        n=X('ShaderNodeMath',operation=op)
        for i,v in enumerate((a,b)):
            if isinstance(v,(int,float)): n.inputs[i].default_value=v
            else: L.new(v,n.inputs[i])
        return n.outputs[0]
    uv=X('ShaderNodeTexCoord'); mp=X('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(w0*3.2,h0*2.3,1); nz=X('ShaderNodeTexNoise',noise_dimensions='4D'); nz.inputs['Scale'].default_value=2.6; nz.inputs['Detail'].default_value=2.5; nz.inputs['Roughness'].default_value=.42; nz.inputs['Distortion'].default_value=1.7
    L.new(uv.outputs['UV'],mp.inputs[0]); L.new(mp.outputs[0],nz.inputs['Vector']); l=mp.inputs['Location']; w=nz.inputs['W']
    for f in(1,frames): l.default_value=(seed*3.1,-speed*h0*2.0*f/30,0); l.keyframe_insert('default_value',frame=f); w.default_value=seed+.16*f/30; w.keyframe_insert('default_value',frame=f)
    for la in nt.animation_data.action.layers:
        for st in la.strips:
            for c in st.channelbag(nt.animation_data.action_slot).fcurves:
                for k in c.keyframe_points: k.interpolation='LINEAR'
    r=X('ShaderNodeMapRange',interpolation_type='SMOOTHSTEP'); r.inputs[1].default_value=.40; r.inputs[2].default_value=.86; L.new(nz.outputs[0],r.inputs[0])
    sep=X('ShaderNodeSeparateXYZ'); L.new(uv.outputs['UV'],sep.inputs[0]); x,y=sep.outputs[0],sep.outputs[1]
    ex=mth('POWER',mth('MULTIPLY',mth('MULTIPLY',x,mth('SUBTRACT',1,x)),4),1.6); ey=mth('MULTIPLY',mth('MINIMUM',mth('MULTIPLY',y,9),1),mth('POWER',mth('SUBTRACT',1,y),1.3))
    al=mth('MULTIPLY',mth('MULTIPLY',mth('MULTIPLY',r.outputs[0],mth('MULTIPLY',ex,ey)),strength),X('ShaderNodeObjectInfo').outputs['Alpha'])
    d=X('ShaderNodeBsdfDiffuse'); d.inputs[0].default_value=(.9,.92,.95,1); tl=X('ShaderNodeBsdfTranslucent'); tl.inputs[0].default_value=(.9,.92,.95,1); ad=X('ShaderNodeMixShader'); ad.inputs[0].default_value=.88; L.new(d.outputs[0],ad.inputs[1]); L.new(tl.outputs[0],ad.inputs[2])
    mx=X('ShaderNodeMixShader'); L.new(al,mx.inputs[0]); L.new(X('ShaderNodeBsdfTransparent').outputs[0],mx.inputs[1]); L.new(ad.outputs[0],mx.inputs[2]); L.new(mx.outputs[0],X('ShaderNodeOutputMaterial').inputs[0]); return m
CARDS=[]
def steam(name,w,h,strength,speed,seed,parent=None,loc=(0,0,0),alpha=None):
    o=obj(name,mesh(name,[(-w/2,0,0),(w/2,0,0),(w*.75,h,0),(-w*.75,h,0)],[(0,1,2,3)],steam_mat(name,strength,speed,seed,w*1.25,h),uv=[(0,0),(1,0),(1,1),(0,1)]),parent); o.location=loc; o.visible_shadow=False; CARDS.append(o)
    for t,a in alpha or(): o.color=(1,1,1,a); o.keyframe_insert('color',frame=U.fr(t))
    return o

D.objects['毛巾_掉在地上'].hide_render=True
nx,ny=17,33; W,H=.34,.70; g=[(i/(nx-1)-.5,j/(ny-1)-.5) for j in range(ny) for i in range(nx)]; F=[(j*nx+i,j*nx+i+1,(j+1)*nx+i+1,(j+1)*nx+i) for j in range(ny-1) for i in range(nx-1)]
nzv=lambda x,y,s:U.noise.noise(Vector((x*3.1+s,y*3.7-s,s*1.7)))
def drape(off):
    def f(x,y):
        s=y*H+off; r=.048; q=s/r; w=max(0,abs(s)-r)/H
        if abs(q)<math.pi/2: yy,zz=r*math.sin(q),r*math.cos(q)
        else: yy,zz=math.copysign(r+.004+w*(.050*math.sin(x*13+math.copysign(1.3,q))+.030*nzv(x*1.5,y,7))+.010*w,q),-(abs(s)-r*math.pi/2)
        return (x*W*(1-.42*w)+.012*nzv(x,y,2),yy,zz+.012*math.sin(x*6)*w)
    return f
def fall(x,y): return (x*W*(.55+.35*abs(y))+.03*math.sin(y*7+1),.10+.05*math.sin(x*11+y*4)+.10*math.sin(y*4.6),-.30-y*H*.55+.04*math.cos(x*5))
def land(x,y): return (x*W*(.92-.12*math.cos(y*9)),y*H*.72+.05*math.sin(x*5),.012+.05*max(0,nzv(x*1.6,y*1.8,5))+.05*max(0,math.sin(y*13+x*4))**3*(.6+x)+.03*math.exp(-((y-.1)*9)**2))
def splat(x,y): return (x*W*1.05,y*H*.86,.008+.012*max(0,math.sin(y*16)))
m_tow=U.mat('towel_LOOKED',(.66,.62,.54),.82); nt=m_tow.node_tree; pb=nt.nodes['Principled BSDF']; pb.inputs['Sheen Weight'].default_value=.35; pb.inputs['Subsurface Weight'].default_value=.25; pb.inputs['Subsurface Radius'].default_value=(.004,.0025,.0015); pb.inputs['Subsurface Scale'].default_value=1.
uvn=nt.nodes.new('ShaderNodeAttribute'); uvn.attribute_name='tuv'; uvn.attribute_type='GEOMETRY'; uvi=nt.nodes.new('ShaderNodeAttribute'); uvi.attribute_name='tuvi'; uvi.attribute_type='INSTANCER'; uva=nt.nodes.new('ShaderNodeVectorMath'); nt.links.new(uvn.outputs['Vector'],uva.inputs[0]); nt.links.new(uvi.outputs['Vector'],uva.inputs[1]); sx=nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(uva.outputs[0],sx.inputs[0]); cr=nt.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.interpolation='CONSTANT'; e=cr.color_ramp.elements; e[0].position=0; e[0].color=(1,1,1,1); e[1].position=.105; e[1].color=(.12,.20,.42,1)
for p,c in((.125,(1,1,1,1)),(.135,(.12,.20,.42,1)),(.142,(1,1,1,1)),(.858,(.12,.20,.42,1)),(.865,(1,1,1,1)),(.875,(.12,.20,.42,1)),(.895,(1,1,1,1))): x=e.new(p); x.color=c
nt.links.new(sx.outputs[1],cr.inputs[0]); n1=nt.nodes.new('ShaderNodeTexNoise'); n1.inputs['Scale'].default_value=5; n1.inputs['Detail'].default_value=7; nt.links.new(uva.outputs[0],n1.inputs['Vector']); mr=nt.nodes.new('ShaderNodeMapRange'); mr.inputs[1].default_value=.35; mr.inputs[2].default_value=.68; mr.inputs[3].default_value=.42; mr.inputs[4].default_value=1.05; nt.links.new(n1.outputs[0],mr.inputs[0])
v1=nt.nodes.new('ShaderNodeVectorMath'); v1.operation='MULTIPLY'; nt.links.new(cr.outputs[0],v1.inputs[0]); v1.inputs[1].default_value=(.62,.575,.49); v2=nt.nodes.new('ShaderNodeVectorMath'); v2.operation='SCALE'; nt.links.new(v1.outputs[0],v2.inputs[0]); nt.links.new(mr.outputs[0],v2.inputs['Scale']); nt.links.new(v2.outputs[0],pb.inputs['Base Color'])
tme=mesh('towel',[drape(.03)(*p) for p in g],F,m_tow,True,[(p[0]+.5,p[1]+.5) for p in g]); tw=obj('towel',tme); tw.shape_key_add(name='Basis')
for nm,fn in(('slide',drape(.24)),('fall',fall),('splat',splat),('land',land)):
    k=tw.shape_key_add(name=nm)
    for i,p in enumerate(g): k.data[i].co=fn(*p)
kb=tme.shape_keys.key_blocks; TR,TS=4.4,4.92
for nm,ks in(('slide',[(0,0),(1.3,.16),(2.7,.42),(3.8,.80),(TR,1),(TR+.2,0)]),('fall',[(TR,0),(TR+.2,1),(TS-.05,1),(TS+.02,0)]),('splat',[(TS-.05,0),(TS+.02,1),(TS+.09,1),(TS+.45,0)]),('land',[(TS+.09,0),(TS+.45,1)])):
    for t,v in ks: kb[nm].value=v; kb[nm].keyframe_insert('value',frame=U.fr(t))
md=tw.modifiers.new('ss','SUBSURF'); md.levels=md.render_levels=2
def terry(o):
    """render script"""
    V=[];Q=[];n1=7;n2=4
    pts=[Vector((.55*math.sin(a),.25*math.sin(2*a+.5),1.15-1.25*math.cos(a))) for a in np.linspace(-2.6+math.pi*0,2.6,n1)]
    for i,p in enumerate(pts):
        t_=(pts[min(i+1,n1-1)]-pts[max(i-1,0)]).normalized(); u_=t_.cross(Vector((0,1,.1))).normalized(); v_=t_.cross(u_)
        for j in range(n2): a=2*math.pi*j/n2; V.append(p+(u_*math.cos(a)+v_*math.sin(a))*.30)
    for i in range(n1-1):
        for j in range(n2): Q.append((i*n2+j,(i+1)*n2+j,(i+1)*n2+(j+1)%n2,i*n2+(j+1)%n2))
    lp=obj('loop',mesh('loop',[v*.001 for v in V],Q,m_tow,True)); lp.hide_render=True; lp.location=(0,0,-5)
    ng=D.node_groups.new('terry','GeometryNodeTree'); ng.interface.new_socket('Geometry',in_out='INPUT',socket_type='NodeSocketGeometry'); ng.interface.new_socket('Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry'); nn=ng.nodes; L=ng.links; X=lambda k:nn.new(k)
    def mth(op,a,b):
        n=X('ShaderNodeMath'); n.operation=op
        for i,v in enumerate((a,b)):
            if isinstance(v,(int,float)): n.inputs[i].default_value=v
            else: L.new(v,n.inputs[i])
        return n.outputs[0]
    live=lambda n:[q for q in n.outputs if q.enabled][0]
    def rset(n,a,b):
        for k,v in(('Min',a),('Max',b)): [q for q in n.inputs if q.enabled and q.name==k][0].default_value=v
    gi=X('NodeGroupInput'); go=X('NodeGroupOutput'); uvm=X('GeometryNodeInputNamedAttribute'); uvm.data_type='FLOAT_VECTOR'; uvm.inputs[0].default_value='UVMap'; no=X('GeometryNodeInputNormal'); po=X('GeometryNodeInputPosition')
    ca0=X('GeometryNodeCaptureAttribute'); ca0.domain='POINT'; ca0.capture_items.new('VECTOR','n'); L.new(gi.outputs[0],ca0.inputs[0]); L.new(no.outputs[0],ca0.inputs['n'])
    st0=X('GeometryNodeStoreNamedAttribute'); st0.data_type='FLOAT_VECTOR'; st0.domain='CORNER'; st0.inputs['Name'].default_value='tuv'; L.new(ca0.outputs[0],st0.inputs['Geometry']); L.new(uvm.outputs[0],st0.inputs['Value'])
    outs=[st0.outputs[0]]
    for side in(1,-1):
        gr=X('GeometryNodeMeshGrid'); gr.inputs['Vertices X'].default_value=200; gr.inputs['Vertices Y'].default_value=400; idx=X('GeometryNodeInputIndex')
        rv=X('FunctionNodeRandomValue'); rv.data_type='FLOAT_VECTOR'; rset(rv,(-.0022,-.0011,0),(.0022,.0011,0)); rv.inputs['Seed'].default_value=5+side
        ad=X('ShaderNodeVectorMath'); L.new(gr.outputs['UV Map'],ad.inputs[0]); L.new(live(rv),ad.inputs[1])
        cap=X('GeometryNodeCaptureAttribute'); cap.domain='POINT'; cap.capture_items.new('VECTOR','uv'); L.new(gr.outputs[0],cap.inputs[0]); L.new(ad.outputs[0],cap.inputs['uv'])
        def samp(field):
            q=X('GeometryNodeSampleUVSurface'); q.data_type='FLOAT_VECTOR'; L.new(ca0.outputs[0],q.inputs['Mesh']); L.new(field,q.inputs['Value']); L.new(uvm.outputs[0],q.inputs['UV Map']); L.new(cap.outputs['uv'],q.inputs['Sample UV']); return q
        sp_=samp(po.outputs[0]); sn=samp(ca0.outputs['n']); vv=X('ShaderNodeVectorMath'); vv.operation='SCALE'; vv.inputs['Scale'].default_value=side; L.new(sn.outputs[0],vv.inputs[0])
        se=X('GeometryNodeSetPosition'); L.new(cap.outputs[0],se.inputs['Geometry']); L.new(sp_.outputs[0],se.inputs['Position'])
        su=X('ShaderNodeSeparateXYZ'); L.new(cap.outputs['uv'],su.inputs[0]); y_=su.outputs[1]; d_=mth('MINIMUM',y_,mth('SUBTRACT',1,y_)); hem=mth('MULTIPLY',mth('GREATER_THAN',d_,.045),mth('SUBTRACT',1,mth('MULTIPLY',mth('GREATER_THAN',d_,.092),mth('LESS_THAN',d_,.152)))); sel=mth('GREATER_THAN',mth('MULTIPLY',hem,sp_.outputs['Is Valid']),.5)
        al=X('FunctionNodeAlignRotationToVector'); al.axis='Z'; L.new(vv.outputs[0],al.inputs['Vector']); rr=X('FunctionNodeRandomValue'); rr.data_type='FLOAT_VECTOR'; rset(rr,(-.55,-.55,-3.1),(.55,.55,3.1)); rr.inputs['Seed'].default_value=11+side
        ro=X('FunctionNodeRotateRotation'); ro.rotation_space='LOCAL'; L.new(al.outputs[0],ro.inputs[0]); L.new(live(rr),ro.inputs[1]); sc=X('FunctionNodeRandomValue'); sc.data_type='FLOAT'; rset(sc,.75,1.25)
        oi=X('GeometryNodeObjectInfo'); oi.inputs[0].default_value=lp; ins=X('GeometryNodeInstanceOnPoints'); L.new(se.outputs[0],ins.inputs['Points']); L.new(sel,ins.inputs['Selection']); L.new(oi.outputs['Geometry'],ins.inputs['Instance']); L.new(ro.outputs[0],ins.inputs['Rotation']); L.new(live(sc),ins.inputs['Scale'])
        sa=X('GeometryNodeStoreNamedAttribute'); sa.data_type='FLOAT_VECTOR'; sa.domain='INSTANCE'; sa.inputs['Name'].default_value='tuvi'; L.new(ins.outputs[0],sa.inputs['Geometry']); L.new(cap.outputs['uv'],sa.inputs['Value']); outs.append(sa.outputs[0])
    jn=X('GeometryNodeJoinGeometry')
    for q in outs: L.new(q,jn.inputs[0])
    sm=X('GeometryNodeSetMaterial'); sm.inputs['Material'].default_value=m_tow; L.new(jn.outputs[0],sm.inputs[0]); L.new(sm.outputs[0],go.inputs[0]); md=o.modifiers.new('terry','NODES'); md.node_group=ng; md.show_viewport=False
terry(tw)
C0=M0.translation; hd=z0+math.pi/2; loc=[];rot=[]
ar=int(U.fr(TR)); aA=np.radians(A)
def onarm(a): v=Matrix.Rotation(a,3,'Z')@(M0.to_3x3()@Vector((-.312,-.03,0))); return Vector((C0.x+v.x,C0.y+v.y,C0.z+.925))
pr=onarm(aA[ar-1]); out=(pr-C0); out.z=0; out.normalize(); q1=pr+out*.15; q1.z=FL+.004; hs=pr.z-q1.z
for f in FR:
    t=(f-1)/30
    if f<=ar: p=onarm(aA[f-1]); r=hd+aA[f-1]
    else:
        x=min(1,(t-TR)/(TS-TR)); p=pr.lerp(q1,x); p.z=pr.z-hs*x**1.8; r=hd+aA[ar-1]+.35*x
    loc.append(p); rot.append(r)
for i in range(3): fc(tw,'location',i,FR,[p[i] for p in loc])
fc(tw,'rotation_euler',2,FR,rot)
stm=empty('towel_steam')
for i in range(3): fc(stm,'location',i,FR,[p[i]+(-.02 if i==2 else 0) for p in loc])
for i in range(4): steam(f'steam_towel{i}',.34+.06*i,.50+.10*i,.36,.32+.05*i,i+1,stm,(.09*math.cos(i*2.1),.09*math.sin(i*2.1),0),[(0,1),(9,1),(16,.5)])
m_wat=U.mat('water_drop',(1,1,1),.0); m_wat.node_tree.nodes['Principled BSDF'].inputs['Transmission Weight'].default_value=1; m_wat.node_tree.nodes['Principled BSDF'].inputs['IOR'].default_value=1.33
dm=D.meshes.new('drop'); bm=bmesh.new(); bmesh.ops.create_icosphere(bm,subdivisions=3,radius=1); bm.to_mesh(dm); bm.free(); dm.materials.append(m_wat); dm.polygons.foreach_set('use_smooth',[True]*len(dm.polygons)); rd=random.Random(77)
def ball(t0,p0,v0,rad,life=1.2):
    n=max(3,int(life*30)); fs=np.arange(int(U.fr(t0)),int(U.fr(t0))+n); o=obj('drop',dm); t=(fs-fs[0])/30; z=np.maximum(p0.z+v0.z*t-4.9*t*t,FL+.001); live=np.minimum(1,np.cumsum(z<=FL+.0011)); tt=np.minimum(t,t[np.argmax(z<=FL+.0011)] if live.any() else t[-1])
    for i,q in enumerate((p0.x+v0.x*tt,p0.y+v0.y*tt,z)): fc(o,'location',i,fs,q)
    sq=np.where(live>0,1.8,.95); fc(o,'scale',0,fs,rad*sq); fc(o,'scale',1,fs,rad*sq); fc(o,'scale',2,fs,rad*np.where(live>0,.25,1.15)); fc(o,'hide_render',None,[0,fs[0]],[1,0],0)
for t0 in(1.45,2.55,3.35,3.95): f_=int(U.fr(t0)); ball(t0,loc[f_-1]+out*.075+Vector((rd.uniform(-.05,.05),rd.uniform(-.05,.05),-.42)),Vector((0,0,0)),.0027,.6)
for i in range(34): a=rd.uniform(0,6.28); v=rd.uniform(.3,1.1); ball(TS,q1+Vector((math.cos(a)*.13,math.sin(a)*.13,.012)),Vector((math.cos(a)*v,math.sin(a)*v,rd.uniform(.5,1.7))),rd.uniform(.0008,.0026),.7)
for i in range(3): steam(f'steam_pot{i}',.20+.05*i,.40+.08*i,.35,.4,i+11,None,Vector((12.41+.03*math.cos(i*2),12.44+.03*math.sin(i*2),1.20)))

HITS=[(-.35,-.3,1.7,2.2),(TS+.03,-.3,1.5,.35),(BANG,0,1.55,7.),(BANG+.18,0,1.6,3.),(BACK_+.47,0,1.5,1.2)]
objs=list(D.collections['办公室'].objects); stem=lambda o:o.name.split('.')[0]
def un(p): d=p-O; return d.dot(R),d.dot(N),p.z
piv=[]; ft=np.arange(1,frames+1,2); tt=(ft-1)/30
for h in [o for o in objs if o.type=='MESH' and stem(o)=='钩']:
    hu,hn,hz=un(h.matrix_world.translation)
    e=empty('kp',basis(R,UP,h.matrix_world.translation+N*.02)); fq=rnd.uniform(1.25,2.0); a=rnd.uniform(1.0,2.6)*np.sin(2*math.pi*rnd.uniform(.4,.7)*tt+rnd.uniform(0,6)); b2=np.zeros_like(tt)
    for t,uu,zz,s in HITS:
        w=s*math.exp(-(math.hypot(uu-hu,zz-.06-hz)/1.0)**2)
        if w>.04: a=a+ring(t,rnd.uniform(-9,9)*w,fq,.9,tt); b2=b2-np.abs(ring(t,rnd.uniform(1,5)*w,fq*.8,1.3,tt))
    c=empty('kq',None,e); fc(c,'rotation_euler',2,ft,np.radians(62*np.tanh(a/62))); fc(c,'rotation_euler',0,ft,np.radians(-38*np.tanh(-b2/38))); piv.append((e,c,hu,hz))
bpy.context.view_layer.update(); hh=np.array([(p[2],p[3]) for p in piv])
for o in objs:
    if o.type=='MESH' and stem(o) in('Object_0','牌0','牌1','牌2','牌3','牌4','牌5','牌6','车钥匙坨'):
        u_,_,z_=un(o.matrix_world.translation)
        if abs(u_)>1.15 or not 1.2<z_<2.25: continue
        e,c,h1,h2=piv[int(np.argmin((hh[:,0]-u_)**2+(hh[:,1]-.05-z_)**2))]; W0=o.matrix_world.copy(); o.parent=c; o.matrix_parent_inverse=e.matrix_world.inverted(); o.matrix_basis=W0

CU,CN=2.10,.40; aim=(R*-.90+N*.43).normalized(); cr_=UP.cross(aim).normalized(); DT=.872
for o in objs:
    u_,n_,z_=un(o.matrix_world@(sum((Vector(b) for b in o.bound_box),Vector())/8)) if o.type=='MESH' else (9,9,9)
    if '单子' in o.name and .86<z_<1.05 and abs(u_-CU)<.33 and n_<CN+.36: o.hide_render=True
    if stem(o) in('Plane.119','Plane') and .86<z_<.9 and abs(u_-CU)<.35: o.hide_render=True
def grime(m,scale,lo,hi,dark,rough=None):
    """render script"""
    nt=m.node_tree; b=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED'); L=nt.links; g_=nt.nodes.new('ShaderNodeNewGeometry'); n=nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=scale; n.inputs['Detail'].default_value=9; n.inputs['Roughness'].default_value=.68; L.new(g_.outputs['Position'],n.inputs['Vector'])
    r=nt.nodes.new('ShaderNodeMapRange'); r.interpolation_type='SMOOTHSTEP'; r.inputs[1].default_value=lo; r.inputs[2].default_value=hi; L.new(n.outputs[0],r.inputs[0])
    mx=nt.nodes.new('ShaderNodeMix'); mx.data_type='RGBA'; mx.blend_type='MULTIPLY'; mx.inputs[0].default_value=1; i=b.inputs['Base Color']
    if i.links: L.new(i.links[0].from_socket,mx.inputs[6])
    else: mx.inputs[6].default_value=i.default_value
    c=nt.nodes.new('ShaderNodeMix'); c.data_type='RGBA'; c.inputs[6].default_value=(*dark,1); c.inputs[7].default_value=(1,1,1,1); L.new(r.outputs[0],c.inputs[0]); L.new(c.outputs[2],mx.inputs[7]); L.new(mx.outputs[2],i)
    if rough:
        q=nt.nodes.new('ShaderNodeMapRange'); q.inputs[3].default_value,q.inputs[4].default_value=rough; L.new(r.outputs[0],q.inputs[0]); L.new(q.outputs[0],b.inputs['Roughness'])
def lib(n,**k):
    with D.libraries.load(os.path.join(AS,n,n+'_2k.blend')) as(a,b):
        for x,y in k.items(): setattr(b,x,y)
    return b
KS=1.2; SY=.170*KS; ZF=.10
sys.path.insert(0,os.path.join(HERE,'..','..','props_s10')); import crt
root_=crt.build(430,645,strength=1.0); root_.matrix_world=basis(cr_,-aim,P(CU,CN,DT)+aim*ZF)@Matrix.Scale(KS,4)

lc=lib('desk_lamp_arm_01',collections=['desk_lamp_arm_01']).collections[0]; COL.children.link(lc); bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get(); lampo=empty('lamp'); LB=[]
for o in list(lc.all_objects):
    if o.name.startswith('geo') and o.type in('MESH','CURVE'):
        k=obj('L_'+o.name,D.meshes.new_from_object(o.evaluated_get(dg),depsgraph=dg),lampo); k.matrix_basis=o.matrix_world.copy(); LB+=[(o.name,k.matrix_basis@Vector(b)) for b in k.bound_box]
lc.hide_render=True

def cap(pos,rz):
    rh=random.Random(8); NC,NR=78,46; V=[];Q=[];Ccol=[]; el=[]
    a_,b_=6,5
    for j in range(b_):
        for i in range(a_): t=math.pi*(j+.5)/b_; q=2*math.pi*i/a_; el.append((math.sin(t)*math.cos(q),math.cos(t),math.sin(t)*math.sin(q)))
    el=np.array(el); fq=[(j*a_+i,j*a_+(i+1)%a_,(j+1)*a_+(i+1)%a_,(j+1)*a_+i) for j in range(b_-1) for i in range(a_)]+[tuple(range(a_))[::-1],tuple((b_-1)*a_+i for i in range(a_))]
    def surf(c,h):
        a=2*math.pi*c
        if h<.24: k=h/.24; rad=.101+.006*math.sin(math.pi*k); z=.058-.054*k; rad+=.0016*math.cos(a*39)
        else:
            k=(h-.24)/.76; z=.006+.128*math.sin(min(1,k*1.03)*math.pi/2)**.9; rad=.094*max(.03,math.cos(min(1,k)*math.pi/2)**.62)
        x,y=rad*math.cos(a)*1.10,rad*math.sin(a)*.93; n=U.noise.noise(Vector((x*17,y*17,z*13+2)))
        s_=max(0,(z-.03)/.10); x+=.034*s_*s_+.012*n*s_; y+=-.018*s_*s_+.010*U.noise.noise(Vector((x*21,y*15,z*19+7)))*s_; z=z*(1-.26*s_*(.5+.5*math.cos(a-.7)))+.010*n*s_
        return Vector((x,y,max(.0025,z)))
    base=0; HP=[]
    for j in range(NR):
        h=(j+.5)/NR; nc=NC if h<.45 else max(10,int(NC*max(.10,math.cos((h-.24)/.76*math.pi/2)**.62)))
        for i in range(nc):
            c=(i+.5)/nc; p=surf(c,h); du=surf(c+.3/nc,h)-surf(c-.3/nc,h); dv=surf(c,min(.999,h+.004))-surf(c,max(0,h-.004)); wu=du.length/.6; du.normalize()
            if dv.length<1e-6: continue
            hv=dv.length/.008/NR; dv.normalize(); n=du.cross(dv).normalized()
            if n.dot(p-Vector((0,0,.03)))<0: n.negate()
            f_=U.noise.noise(p*24+Vector((3,1,5))); mud=max(0,min(1,(U.noise.noise(p*13+Vector((9,4,1)))*1.6+f_*.5+.10-(p.x*4)))); band=1. if .085<h<.135 else (2. if .15<h<.185 else 0.)
            for _ in range(3):
                d_=(n*rh.uniform(.5,1)+du*rh.uniform(-1,1)+dv*rh.uniform(-1,1)).normalized(); cv=du*rh.uniform(-1,1)+dv*rh.uniform(-1,1); l_=rh.uniform(.003,.009); h0=p+du*rh.uniform(-.003,.003)+dv*rh.uniform(-.003,.003)
                HP+=[tuple(h0+d_*l_*q+cv*l_*.7*q*q) for q in(0,.33,.67,1)]
            for sd in(-1,1):
                sl=(dv*math.cos(.5)+du*sd*math.sin(.5)); sp=n.cross(sl); o_=p+du*sd*wu*.23+n*rh.uniform(-.0003,.0004); M_=np.array([sp*wu*.31,sl*hv*.86,n*.0025]); V.append(el@M_+np.array(o_)); Q+=[tuple(base+q for q in f) for f in fq]; base+=len(el); Ccol+=[(mud,band,rh.random(),1)]*len(el)
    me_=D.meshes.new('cap'); me_.from_pydata(np.concatenate(V).tolist(),[],Q); me_.polygons.foreach_set('use_smooth',[True]*len(me_.polygons)); at=me_.color_attributes.new('dirt','FLOAT_COLOR','POINT'); at.data.foreach_set('color',np.array(Ccol,'f').ravel())
    m=U.mat('cap_LOOKED',(.012,.035,.16),.88); nt=m.node_tree; L=nt.links; pb=nt.nodes['Principled BSDF']; pb.inputs['Sheen Weight'].default_value=.6; pb.inputs['Sheen Roughness'].default_value=.45; pb.inputs['Specular IOR Level'].default_value=.2; at=nt.nodes.new('ShaderNodeAttribute'); at.attribute_name='dirt'; se=nt.nodes.new('ShaderNodeSeparateColor'); L.new(at.outputs['Color'],se.inputs[0]); cr=nt.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.interpolation='CONSTANT'; e=cr.color_ramp.elements; e[0].color=(.010,.045,.27,1); e[1].position=.4; e[1].color=(.30,.012,.014,1); x=e.new(.8); x.color=(.42,.41,.38,1)
    hv_=nt.nodes.new('ShaderNodeMath'); hv_.operation='MULTIPLY'; hv_.inputs[1].default_value=.5; L.new(se.outputs[1],hv_.inputs[0]); L.new(hv_.outputs[0],cr.inputs[0]); hs=nt.nodes.new('ShaderNodeHueSaturation'); L.new(cr.outputs[0],hs.inputs['Color']); mr=nt.nodes.new('ShaderNodeMapRange'); mr.inputs[3].default_value=.65; mr.inputs[4].default_value=1.3; L.new(se.outputs[2],mr.inputs[0]); L.new(mr.outputs[0],hs.inputs['Value']); mx=nt.nodes.new('ShaderNodeMix'); mx.data_type='RGBA'; L.new(se.outputs[0],mx.inputs[0]); L.new(hs.outputs[0],mx.inputs[6]); mx.inputs[7].default_value=(.075,.052,.034,1); L.new(mx.outputs[2],pb.inputs['Base Color'])
    me_.materials.append(m); o=obj('cap',me_); o.location=pos; o.rotation_euler=(0,0,rz)
    hc_=D.hair_curves.new('cap_fuzz'); hc_.add_curves([4]*(len(HP)//4)); hc_.attributes['position'].data.foreach_set('vector',np.array(HP,'f').ravel()); ra=hc_.attributes.get('radius') or hc_.attributes.new('radius','FLOAT','POINT'); ra.data.foreach_set('value',np.tile(np.array([.00009,.00008,.00006,.00002],'f'),len(HP)//4))
    m2=U.mat('capfuzz_LOOKED',(.05,.10,.30),.8); hc_.materials.append(m2); ho=D.objects.new('cap_fuzz',hc_); COL.objects.link(ho); ho.parent=o; return o
capp=P(CU,CN,.8665)+aim*(ZF+.07)+cr_*.315; cap(capp,math.atan2(aim.y,aim.x)+.6)

cup=D.objects['纸杯']; D.objects['纸杯.001'].hide_render=True; SC0=P(CU,CN,DT); cp0=SC0+aim*(ZF-.22)+cr_*.47; cp0.z=.866; tdir=(aim+cr_*.08).normalized(); axc=UP.cross(tdir).normalized(); fs=np.arange(1,frames+1); x=np.clip((TT-BANG-.05)/.34,0,1); an_=np.radians(92)*x**2-np.radians(9)*np.where(x>=1,np.abs(np.sin((TT-BANG-.39)*14))*np.exp(-5*np.clip(TT-BANG-.39,0,9)),0)
cup.rotation_mode='QUATERNION'; q0=cup.matrix_world.to_quaternion(); rim=.036; Qs=[]; Ls=[]
for a,t in zip(an_,TT):
    q_=Matrix.Rotation(a,4,axc).to_quaternion(); pv_=cp0+tdir*rim; ro_=min(1,max(0,(t-BANG-.4)/.9)); Ls.append(pv_+q_@(-tdir*rim)+UP.cross(tdir)*(.035*(1-(1-ro_)**2))); Qs.append((Matrix.Rotation(-.9*(1-(1-ro_)**2),4,tdir).to_quaternion()@q_)@q0)
for i in range(3): fc(cup,'location',i,fs,[l[i] for l in Ls])
for i in range(4): fc(cup,'rotation_quaternion',i,fs,[q[i] for q in Qs])
m_cof=U.mat('coffee_water',(.020,.009,.004),.03,coat=.6); V=[(0,0,.0016)]; Q=[]; na,nr_=72,7
for j in range(1,nr_+1):
    for i in range(na):
        a=2*math.pi*i/na; e_=1+.34*U.noise.noise(Vector((math.cos(a)*1.4,math.sin(a)*1.4,4.4)))+.10*U.noise.noise(Vector((math.cos(a)*4,math.sin(a)*4,1.4))); q=j/nr_; V.append((q*e_*.125*math.cos(a),q*e_*.080*math.sin(a),.0016*(1-q**6)-.0002))
Q=[(0,1+i,1+(i+1)%na) for i in range(na)]+[(1+(j-1)*na+i,1+j*na+i,1+j*na+(i+1)%na,1+(j-1)*na+(i+1)%na) for j in range(1,nr_) for i in range(na)]
pud=obj('coffee_puddle',mesh('coffee_puddle',V,Q,m_cof,True)); pud.location=cp0+tdir*.17+UP*.0065; pud.rotation_euler=(0,0,math.atan2(tdir.y,tdir.x)); gw=1-np.exp(-np.clip(TT-BANG-.22,0,99)/.75)
for i in(0,1): fc(pud,'scale',i,fs,np.maximum(.001,gw*(1 if i==0 else .55+.45*gw)))
hide_until(pud,int(U.fr(BANG+.2)))

sc_=lambda n:P(CU,CN,DT+SY)+aim*(n*.9+ZF)
Q0=pr.copy(); QL=q1+UP*.05
KEYS=P(.02,.05,1.60)
DOG=P(-1.25,1.14,.38)
CAM=[(0,P(-2.40,.98,.74),P(-1.30,.86,.66),40,P(-1.4,.42,.7)),
 (.5,P(-2.40,.97,.72),P(-1.30,.92,.62),40,P(-1.4,.42,.7)),
 (2.1,P(-2.34,.80,.76),P(-1.08,1.44,.42),44,DOG),
 (3.0,P(-2.14,.75,.82),P(-.92,1.30,.56),47,DOG),
 (4.4,P(-1.42,.62,1.06),Q0+UP*-.10,50,Q0),
 (5.0,P(-1.33,.58,1.08),QL.lerp(Q0,.28),50,QL),
 (5.6,P(-1.28,.55,1.09),QL+UP*.05,50,QL),
 (6.8,P(-1.20,.49,1.14),QL+UP*.12+R*.08,50,QL),
 (8.0,P(-1.10,.41,1.27),P(.10,.80,1.02),52,P(-.1,.85,1.0)),
 (9.6,P(-.95,.32,1.42),P(.60,.24,1.45),55,KEYS),

 (11.7,P(-.79,.285,1.49),P(.95,.22,1.47),56,KEYS),
 (12.2,P(-.77,.28,1.49),P(1.0,.24,1.45),56,KEYS),
 (13.5,P(-.78,.27,1.50),P(1.1,.26,1.40),55,P(-.02,.12,1.5)),
 (14.4,P(-.40,.24,1.48),P(CU,CN,1.22),53,sc_(0)),
 (15.4,P(.22,.27,1.42),P(CU,CN,1.15),52,sc_(0)),
 (16.5,P(.78,.46,1.28),P(CU,CN,1.10),52,sc_(0)),
 (17.4,sc_(1.02)+UP*.05+cr_*.05,sc_(0)+UP*-.035+cr_*.05,49,sc_(0)),
 (18.5,sc_(.92)+UP*.04+cr_*.04,sc_(0)+UP*-.037+cr_*.065,48,sc_(0)),
 (20.2,sc_(.80)+UP*.03+cr_*.03,sc_(0)+UP*-.038+cr_*.080,46,sc_(0))]
cam=U.camera([(*k,0) for k in CAM],frames,shake=.3,fstop=6.3,seed=6)
for c in CARDS: k=c.constraints.new('LOCKED_TRACK'); k.target=cam; k.track_axis='TRACK_Z'; k.lock_axis='LOCK_Y'; c.rotation_euler=(math.pi/2,0,0)

cam.data.dof.aperture_ratio=1.33; T.shake_camera(cam,int(U.fr(BANG)),.006,12)

U.hide('灯_大门','灯_院子','盖雨布的车','压扁的车摞','压车机','大门')
for i in range(2): D.objects[f'日光灯{i}'].data.energy=0
for n in ('日光灯','日光灯.001'):
    for x in D.objects[n].material_slots:
        for q in x.material.node_tree.nodes:
            if q.type in('EMISSION','BSDF_PRINCIPLED'):
                for nm in('Strength','Emission Strength'):
                    if nm in q.inputs: q.inputs[nm].default_value=0

hc=P(-.775,1.37,0); f0=(R*-.97+N*.25).normalized(); f1=(N*-1+R*-.38).normalized(); ha=math.atan2(f1.y,f1.x)-math.atan2(f0.y,f0.x); HM=Matrix.Translation(P(-.60,2.04,0))@Matrix.Rotation(ha,4,'Z')@Matrix.Translation(-hc)
for n_ in('暖风机','暖风机_电热丝'): o=D.objects[n_]; o.matrix_world=HM@o.matrix_world
hl=D.objects['暖风机光']; hl.matrix_world=Matrix.Translation(P(-.60,2.04,.43)+f1*.13)@(f1-UP*.22).to_track_quat('-Z','Y').to_matrix().to_4x4(); hl.data.energy=13; hl.data.spread=math.radians(125)
for n in D.materials['电热丝'].node_tree.nodes:
    if n.type=='BSDF_PRINCIPLED': n.inputs['Emission Strength'].default_value=4.0
    if n.type=='EMISSION': n.inputs[1].default_value=4.0
lampo.matrix_world=Matrix.Translation(P(2.70,.88,.945))@Matrix.Rotation(math.radians(284-85),4,'Z')@Matrix.Scale(.8,4)
LH=P(2.688,.746,1.345); lb_=U.light(LH,34,(1,.62,.30),.032,'POINT',name='lamp_bulb'); m_bulb=U.mat('bulb_glass',(1,.8,.55),.3,emit=14,emit_color=(1,.62,.30))
me_=D.meshes.new('bulb'); bm=bmesh.new(); bmesh.ops.create_uvsphere(bm,u_segments=20,v_segments=12,radius=.024); bm.to_mesh(me_); bm.free(); me_.materials.append(m_bulb); b_=obj('bulb',me_); b_.location=LH; b_.visible_shadow=False
LW=lampo.matrix_world.copy(); lq=empty('lamp_wob',Matrix.Translation(LW.translation)); fc(lq,'rotation_euler',2,FR,np.radians(ring(BANG,5,1.7,1.0)+.12*np.sin(TT*1.3))); fc(lq,'rotation_euler',0,FR,np.radians(ring(BANG,2.5,2.3,1.4)))
for o in(lampo,lb_,b_): W0=o.matrix_world.copy() if o is lampo else Matrix.Translation(LH); o.parent=lq; o.matrix_parent_inverse=Matrix.Translation(-LW.translation); o.matrix_basis=W0

DC=(-1.15,1.42)
def curl(c):
    u,n,z=c.T; b=n-1.40; t=np.clip((u+1.90)/.65,-1.05,1.05); ph=math.radians(-90+236)+t*math.radians(112); rho=.37-np.where(b<.40,b*.62,.248+.075*(1-np.exp(-(b-.40)/.18))); h_=np.clip((u+1.55)/.25,0,1); h_=h_*h_*(3-2*h_); rho=np.maximum(.03,rho-.045*h_)
    lift=1.28-.35*np.clip((b-.34)/.12,0,1); return np.stack([DC[0]+rho*np.cos(ph),DC[1]+rho*np.sin(ph),.170+(z-.170)*lift+.02*h_*(z>.2)],1)
BA=np.array([[R.x,R.y,0],[N.x,N.y,0],[0,0,1]]); O_=np.array([O.x,O.y,0.])
for n_,get in(('狗',lambda d:(d.vertices,'co')),('狗毛',lambda d:(d.attributes['position'].data,'vector'))):
    o=D.objects[n_]; q,k=get(o.data); c=np.empty(len(q)*3,'f'); q.foreach_get(k,c); M=np.array(o.matrix_world); w=c.reshape(-1,3)@M[:3,:3].T+M[:3,3]; w=curl((w-O_)@BA.T)@BA+O_; c=(w-M[:3,3])@np.linalg.inv(M[:3,:3]).T; q.foreach_set(k,c.astype('f').ravel()); o.data.update_tag()
D.objects['狗'].data.update()
at=D.objects['狗毛'].data.attributes['毛色']; k='color' if at.data_type in('FLOAT_COLOR','BYTE_COLOR') else ('vector' if 'VECTOR' in at.data_type else 'value'); w_={'color':4,'vector':3,'value':1}[k]; c=np.empty(len(at.data)*w_,'f'); at.data.foreach_get(k,c); c=c.reshape(-1,w_); g_=np.random.default_rng(52); sh=np.where(g_.random(len(c))<.22,1.9,g_.uniform(.45,1.25,len(c)))[:,None]; c[:,:3]=np.clip(c[:,:3]*sh,0,.9); at.data.foreach_set(k,c.ravel())
de=empty('dog_breath',Matrix.Translation((8.16,14.63,FL))); bpy.context.view_layer.update()
for o in(D.objects['狗'],D.objects['狗毛']): W0=o.matrix_world.copy(); o.parent=de; o.matrix_parent_inverse=de.matrix_world.inverted(); o.matrix_basis=W0
ft=np.arange(1,frames+1,3); fc(de,'scale',2,ft,1+.050*np.sin(2*math.pi*(ft/30)/3.4)+.006*np.sin(2*math.pi*(ft/30)/1.7))
bpy.context.scene.view_settings.exposure=1.6
LK=np.where(TT<BANG,1.,.27+.10*np.exp(-np.clip(TT-BANG,0,99)/.5)); LK=np.where((TT>BANG+.03)&(TT<BANG+.14),.06,LK); LK=np.where((TT>BANG+.24)&(TT<BANG+.30),.15,LK); fl=np.arange(1,frames+1)
fc(lb_.data,'energy',None,fl,34*LK,0)
for n in m_bulb.node_tree.nodes:
    if n.type=='BSDF_PRINCIPLED':
        for f in[1]+list(range(int(BANG*30),int(BANG*30)+60)): q=n.inputs['Emission Strength']; q.default_value=float(14*LK[f-1]); q.keyframe_insert('default_value',frame=f)
gl=D.lights.new('crt_glow','AREA'); gl.shape='RECTANGLE'; gl.size=.236*KS; gl.size_y=.177*KS; gl.color=(.62,.95,1.); gl.energy=1.9; go=D.objects.new('crt_glow',gl); COL.objects.link(go); go.visible_camera=False; go.visible_glossy=False
go.matrix_world=Matrix.Translation(P(CU,CN,DT+SY)+aim*(ZF+.012))@basis(-cr_,UP,Vector())
def darker(m,k):
    b=next((n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED'),None) if m.node_tree else None
    if not b: return
    i=b.inputs['Base Color']; mx=m.node_tree.nodes.new('ShaderNodeVectorMath'); mx.operation='SCALE'; mx.inputs['Scale'].default_value=k
    if i.is_linked: m.node_tree.links.new(i.links[0].from_socket,mx.inputs[0])
    else: mx.inputs[0].default_value=i.default_value[:3]
    m.node_tree.links.new(mx.outputs[0],i)
def lived_in(m):
    """render script"""
    nt=m.node_tree; L=nt.links; X=nt.nodes; b=next(n for n in X if n.type=='BSDF_PRINCIPLED')
    for n in X:
        if n.type=='TEX_NOISE' and abs(n.inputs['Scale'].default_value-55)<1: n.inputs['Scale'].default_value=13; n.inputs['Detail'].default_value=3; n.inputs['Roughness'].default_value=.5
        if n.type=='MIX':
            for q in n.inputs:
                if q.type=='RGBA' and not q.is_linked and abs(q.default_value[0]-.055)<.002 and abs(q.default_value[1]-.038)<.002: q.default_value=(.60,.52,.36,1)
    def M(op,a,b_=None,cl=False):
        n=X.new('ShaderNodeMath'); n.operation=op; n.use_clamp=cl
        for i,v in enumerate((a,b_)):
            if v is None: continue
            if hasattr(v,'links'): L.new(v,n.inputs[i])
            else: n.inputs[i].default_value=v
        return n.outputs[0]
    tc=X.new('ShaderNodeTexCoord'); sp=X.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Object'],sp.inputs[0]); ax=M('MULTIPLY',M('ABSOLUTE',sp.outputs[0]),1/.158); az=M('MULTIPLY',M('ABSOLUTE',M('SUBTRACT',sp.outputs[2],.150)),1/.141)
    nz=X.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value=24; nz.inputs['Detail'].default_value=7; L.new(tc.outputs['Object'],nz.inputs['Vector'])
    cn=M('MULTIPLY',M('POWER',ax,5.),M('POWER',az,5.)); cn=M('MULTIPLY',M('ADD',cn,M('MULTIPLY',M('POWER',az,14.),.25)),M('MULTIPLY',nz.outputs[0],2.4),True); i=b.inputs['Base Color']; mx=X.new('ShaderNodeMix'); mx.data_type='RGBA'; L.new(M('MULTIPLY',cn,.85),mx.inputs[0]); L.new(i.links[0].from_socket,mx.inputs[6]); mx.inputs[7].default_value=(.050,.038,.026,1); L.new(mx.outputs[2],i)
for m in {q.material for o in D.objects if o.name.startswith('crt_shell') for q in o.material_slots}: lived_in(m)
dk={}
for o in objs:
    if o.type!='MESH': continue
    k={'胶合板内衬':.40,'办公室_框':.50}.get(stem(o),.42 if '单子' in o.name or (stem(o).startswith('牌') and un(o.matrix_world.translation)[0]>2.3) else None)
    if k:
        for q in o.material_slots:
            if q.material: dk.setdefault(q.material,k)
for m,k in dk.items(): darker(m,k)
ex=D.collections.new('not_by_bulb')
for o in lampo.children:
    if 'head' in o.name: ex.objects.link(o)
if ex.objects:
    lb_.light_linking.receiver_collection=ex
    for c in ex.collection_objects: c.light_linking.link_state='EXCLUDE'
for n_ in('chair_seat','chair_back'): q=D.objects[n_].modifiers.new('round','SUBSURF'); q.levels=0; q.render_levels=1
D.objects['单子3.041'].location.z-=.0185
def fine(m,sc,lo,bump,stretch=(1,1,1)):
    """render script"""
    nt=m.node_tree; L=nt.links; b=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED'); tc=nt.nodes.new('ShaderNodeTexCoord'); mp=nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=stretch; L.new(tc.outputs['Object'],mp.inputs[0]); n=nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=sc; n.inputs['Detail'].default_value=6; n.inputs['Roughness'].default_value=.7; n.inputs['Distortion'].default_value=.6; L.new(mp.outputs[0],n.inputs['Vector'])
    q=nt.nodes.new('ShaderNodeMapRange'); q.inputs[1].default_value=.32; q.inputs[2].default_value=.68; q.inputs[3].default_value=lo; q.inputs[4].default_value=1.15; L.new(n.outputs[0],q.inputs[0]); i=b.inputs['Base Color']; mx=nt.nodes.new('ShaderNodeVectorMath'); mx.operation='SCALE'; L.new(q.outputs[0],mx.inputs['Scale'])
    if i.is_linked: L.new(i.links[0].from_socket,mx.inputs[0]);
    else: mx.inputs[0].default_value=i.default_value[:3]
    L.new(mx.outputs[0],i); bp=nt.nodes.new('ShaderNodeBump'); bp.inputs['Distance'].default_value=bump; L.new(n.outputs[0],bp.inputs['Height']); q=b.inputs['Normal']
    if q.is_linked: L.new(q.links[0].from_socket,bp.inputs['Normal'])
    L.new(bp.outputs[0],q)
dm_=D.objects['狗'].data; nt=dm_.materials[0].node_tree; tx=next(n for n in nt.nodes if n.type=='TEX_IMAGE')
w_,h_=tx.image.size; px=np.empty(w_*h_*4,'f'); tx.image.pixels.foreach_get(px); px=px.reshape(h_,w_,4); uv_=np.empty(len(dm_.loops)*2,'f'); dm_.uv_layers.active.data.foreach_get('uv',uv_); uv_=uv_.reshape(-1,2); vi=np.empty(len(dm_.loops),'i'); dm_.loops.foreach_get('vertex_index',vi)
c=px[(np.clip(uv_[:,1]%1*h_,0,h_-1)).astype(int),(np.clip(uv_[:,0]%1*w_,0,w_-1)).astype(int)]; c[:,:3]=np.where(c[:,:3]<=.04045,c[:,:3]/12.92,((c[:,:3]+.055)/1.055)**2.4); col=np.ones((len(dm_.vertices),4),'f'); col[vi]=c; at=dm_.color_attributes.new('skin','FLOAT_COLOR','POINT'); at.data.foreach_set('color',col.ravel())
an=nt.nodes.new('ShaderNodeAttribute'); an.attribute_name='skin'
for l in list(tx.outputs['Color'].links): nt.links.new(an.outputs['Color'],l.to_socket)
nt.nodes.remove(tx)
fine(D.objects['狗'].data.materials[0],170,.25,.004,(1,1,.45)); fine(D.objects['Plane.016'].data.materials[0],60,.55,.0006)

for m in {x.material for o in objs if o.type=='MESH' and stem(o) in('Object_0','车钥匙坨','钩') for x in o.material_slots if x.material}:
    for n in list(m.node_tree.nodes):
        if n.type=='BSDF_PRINCIPLED':
            q=n.inputs['Roughness']
            if q.is_linked: k=m.node_tree.nodes.new('ShaderNodeMath'); k.operation='MULTIPLY'; k.inputs[1].default_value=.38; m.node_tree.links.new(q.links[0].from_socket,k.inputs[0]); m.node_tree.links.new(k.outputs[0],q)
            else: q.default_value*=.38

for o in D.objects:
    if o.type=='LIGHT' and o.name not in('lamp_bulb','暖风机光','crt_glow'): o.data.energy=0; o.data.animation_data_clear(); o.hide_render=True
for m in D.materials:
    if m.name.startswith('LED亮') and m.node_tree:
        for n in m.node_tree.nodes:
            if n.type=='EMISSION': n.inputs[1].default_value=0
            if n.type=='BSDF_PRINCIPLED': n.inputs['Emission Strength'].default_value=0
look.wear(1.0,skip=('LOOKED','drop')); look.haze(.010,box=((6.6,10.2,.1),(13.3,16.6,2.55)))

fr=U.fr
T.name_card('Kessler',start=fr(.5),end=fr(3.6))
for w,z,e,t0,t1 in(('Kessler','Richie，这辆灵车我没有收！',"Richie, I didn't take it!",.5,3.0),
 ('Kessler','我打开后门，里面有口棺材，标签写着 Mel Bonfiglio。',"I open the back, there's a casket, and the tag says Mel Bonfiglio.",3.95,8.2),
 ('Kessler','我认识 Mel 啊！我还给他送了花！','I know Mel! I sent flowers!',8.45,11.15),('Richie','你就这么让他走了？','You sent him away?',11.3,13.3),
 ('Kessler','那是一具尸体，Richie！装在一辆偷来的车里！',"It's a body, Richie! In a stolen car!",13.6,16.95),('Kessler','我这条街上到处都是摄像头！','I got cameras up and down this street!',17.0,19.6)): T.speak(w,z,en=e,start=fr(t0),dur=fr(t1)-fr(t0)).leave(fr(t1))
T.finish(cam)
