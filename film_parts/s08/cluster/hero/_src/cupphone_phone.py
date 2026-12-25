"""render script"""
import bpy,bmesh,math,os,sys,numpy as np
R=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))));HERE=R+'/hero/_src/'
W,H,T=.0710,.1470,.0078;RC=.0125;SW,SH=.0666,.1426;mm=.001

class E:
    def __init__(s,t,o):s.t,s.o=t,o
    def _m(s,op,*a,clamp=False):
        n=s.t.nodes.new('ShaderNodeMath');n.operation=op;n.use_clamp=clamp
        for i,v in enumerate((s,*a)):
            if isinstance(v,E):s.t.links.new(v.o,n.inputs[i])
            else:n.inputs[i].default_value=v
        return E(s.t,n.outputs[0])
    def __add__(s,b):return s._m('ADD',b)
    __radd__=__add__
    def __mul__(s,b):return s._m('MULTIPLY',b)
    __rmul__=__mul__
    def __sub__(s,b):return s._m('SUBTRACT',b)
    def __rsub__(s,b):return (s*-1)+b
    def __truediv__(s,b):return s._m('DIVIDE',b)
    def __lt__(s,b):return s._m('LESS_THAN',b)
    def __gt__(s,b):return s._m('GREATER_THAN',b)
    def __pow__(s,b):return s._m('POWER',b)
    def abs(s):return s._m('ABSOLUTE')
    def floor(s):return s._m('FLOOR')
    def frac(s):return s._m('FRACT')
    def max(s,b):return s._m('MAXIMUM',b)
    def min(s,b):return s._m('MINIMUM',b)
    def sin(s):return s._m('SINE')
    def clamp(s):return s._m('ADD',0,clamp=True)
    def ss(s,a,b):
        n=s.t.nodes.new('ShaderNodeMapRange');n.interpolation_type='SMOOTHSTEP';s.t.links.new(s.o,n.inputs[0]);n.inputs[1].default_value=a;n.inputs[2].default_value=b;return E(s.t,n.outputs[0])
def put(t,v,i):
    if isinstance(v,E):t.links.new(v.o,i)
    elif isinstance(v,(tuple,list)):i.default_value=(*v,1) if len(v)==3 and len(i.default_value)==4 else v
    else:i.default_value=v
def vec(t,x,y,z=0):
    n=t.nodes.new('ShaderNodeCombineXYZ')
    for i,v in enumerate((x,y,z)):put(t,v,n.inputs[i])
    return E(t,n.outputs[0])
def sep(t,v,k='XYZ'):
    n=t.nodes.new('ShaderNodeSeparateXYZ' if k=='XYZ' else 'ShaderNodeSeparateColor');t.links.new(v.o,n.inputs[0]);return [E(t,o) for o in n.outputs[:3]]
def coord(t):n=t.nodes.new('ShaderNodeTexCoord');return E(t,n.outputs['Object'])
def noise(t,v,sc,det=3,rough=.55,dist=0):
    n=t.nodes.new('ShaderNodeTexNoise');t.links.new(v.o,n.inputs['Vector']);n.inputs['Scale'].default_value=sc;n.inputs['Detail'].default_value=det;n.inputs['Roughness'].default_value=rough;n.inputs['Distortion'].default_value=dist;return E(t,n.outputs[0])
def mixc(t,f,a,b,mode='MIX'):
    n=t.nodes.new('ShaderNodeMix');n.data_type='RGBA';n.blend_type=mode;put(t,f,n.inputs[0]);put(t,a,n.inputs[6]);put(t,b,n.inputs[7]);return E(t,n.outputs[2])
def img(t,path,v,name=None,cs='sRGB',ext='CLIP',interp='Linear'):
    n=t.nodes.new('ShaderNodeTexImage');n.image=bpy.data.images.load(path,check_existing=True);n.image.colorspace_settings.name=cs;n.extension=ext;n.interpolation=interp;put(t,v,n.inputs[0])
    if name:n.name=n.label=name
    return E(t,n.outputs[0])
def bump(t,h,dist,strength=1,nrm=None):
    n=t.nodes.new('ShaderNodeBump');n.inputs['Distance'].default_value=dist;n.inputs['Strength'].default_value=strength;put(t,h,n.inputs['Height'])
    if nrm:t.links.new(nrm.o,n.inputs['Normal'])
    return E(t,n.outputs[0])
def mat(name,**k):
    m=bpy.data.materials.new('LOOK_cupphone_'+name);m.use_nodes=True;t=m.node_tree;b=t.nodes['Principled BSDF'];b.name='BSDF';f=k.pop('f',None);k={**k,**(f(t) if f else {})}
    for a,v in k.items():put(t,v,b.inputs[a.replace('_',' ')])
    return m

def glassy(t,path,oil=1.,front=True):
    c=coord(t);x,y,z=sep(t,c);v=vec(t,(x if front else x*-1)/W+.5,y/H+.5);o,s,d=sep(t,img(t,path,v,'GRIME','Non-Color','EXTEND'),'RGB')
    rough=.032+(o**1.15)*.25*oil+s*.38+d*.4;col=mixc(t,(d*.55+o*.012*oil+s*.05).clamp(),(.0035,.0036,.0042),(.42,.40,.37))
    return dict(Base_Color=col,Roughness=rough.min(.7),Specular_IOR_Level=.5,IOR=1.5,Normal=bump(t,s*-1+d*.6+o*.05,.00001))
def corner(t,x,y,a=.005,b=.013):
    q=(x.abs()+(W/2-.0125)*-1).max(0);r=(y.abs()+(H/2-.0125)*-1).max(0);return ((q*q+r*r)**.5).ss(a,b)
def metal(col,rough):
    def f(t):
        c=coord(t);x,y,z=sep(t,c);k=corner(t,x,y);uv=t.nodes.new('ShaderNodeUVMap');uv.uv_map='UVMap';u,w,_=sep(t,E(t,uv.outputs[0]))
        br=noise(t,vec(t,u*9,w*2600),1.,3,.7);sm=noise(t,c,95,4,.6,1.2);big=noise(t,c,38,3)
        ni=noise(t,c,620,2,.5);n2=noise(t,c,210,2,.5);nick=(ni.ss(.60,.68)*(k*.97+.03)*n2.ss(.50,.64)).clamp()
        band=((y.abs()-.0555).abs()<.00055).max(((x.abs()-.0165).abs()<.00055)*(y.abs()>.071))
        g=(1-z.ss(.0066,.0069)).max(0)*z.ss(.0009,.0012);base=mixc(t,sm.ss(.35,.7),col,tuple(v*.80 for v in col));base=mixc(t,nick*.5,base,(.62,.60,.57));base=mixc(t,band,base,tuple(v*.42 for v in col))
        LP=sum(math.dist(a,b) for a,b in zip(FRAME[:-1],FRAME[1:]));groove=(w<.00188).max(w>LP-.00188);base=mixc(t,groove*.92,base,(.012,.011,.010))
        return dict(Base_Color=base,Metallic=(1-band)*(1-groove*.8),Roughness=(rough+(br-.5)*.16+(sm.ss(.42,.75))*.17+nick*.08).max(.12),Anisotropic=.45,Normal=bump(t,br*.10-nick*.8+big*.05,.00004))
    return f
def soft(col,rough,grain=.00001):
    def f(t):
        c=coord(t);n=noise(t,c,3200,2);s=noise(t,c,70,4,.6,1.);return dict(Base_Color=mixc(t,s.ss(.3,.75)*.35,col,tuple(v*.6 for v in col)),Roughness=(rough+(s-.5)*.3).max(.1),Normal=bump(t,n,grain))
    return f

def outline(w=W,h=H,r=RC,n=2.35,nc=30,ns=(14,44,70)):
    """render script"""
    P,N=[],[];q=np.linspace(0,math.pi/2,nc)
    for k,(sx,sy) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
        a=q if k%2==0 else q[::-1];c,s=np.cos(a),np.sin(a);c[c<1e-9]=0;s[s<1e-9]=0
        p=np.stack([sx*(w/2-r+r*c**(2/n)),sy*(h/2-r+r*s**(2/n))],1);m=np.stack([sx*c**(2-2/n),sy*s**(2-2/n)],1);m/=np.linalg.norm(m,axis=1)[:,None];P.append(p);N.append(m)
    oP,oN=[],[]
    for k in range(4):
        a,b=P[k][-1],P[(k+1)%4][0];m=(ns[2],ns[0],ns[1],ns[0])[k];u=np.linspace(0,1,m+2)[1:-1,None];oP+=[P[k],a+(b-a)*u];oN+=[N[k],np.repeat(N[k][-1:],m,0)]
    return np.vstack(oP),np.vstack(oN)
def obj(name,me,col,m=None,parent=None):
    o=bpy.data.objects.new(name,me);col.objects.link(o)
    if m:me.materials.append(m)
    o.parent=parent;return o
def loft(name,rows,col,m,parent=None,ol=None,cap=(0,0),loop=False,fn=None,smooth=True):
    """render script"""
    P,N=ol or outline();n=len(P);m_=len(rows);V=np.zeros((m_,n,3))
    for j,(d,z) in enumerate(rows):
        dd,zz=np.full(n,float(d)),np.full(n,float(z))
        if fn:dd,zz=fn(j,P,N,dd,zz)
        V[j,:,:2]=P-N*dd[:,None];V[j,:,2]=zz
    F=[(j*n+i,(j+1)*n+i,(j+1)*n+(i+1)%n,j*n+(i+1)%n) for j in range(m_-1+(1 if loop else 0)) for i in range(n)]
    if loop:F=[tuple(v%(m_*n) for v in f) for f in F]
    if cap[0]:F.append(tuple(range(n)))
    if cap[1]:F.append(tuple(range((m_-1)*n,m_*n))[::-1])
    me=bpy.data.meshes.new(name);me.from_pydata(V.reshape(-1,3).tolist(),[],F);S=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))];L=np.r_[0,np.cumsum([math.dist(a,b) for a,b in zip(rows[:-1],rows[1:])])]
    uv=me.uv_layers.new(name='UVMap');vi=np.zeros(len(me.loops),int);me.loops.foreach_get('vertex_index',vi);uv.data.foreach_set('uv',np.stack([S[vi%n],L[vi//n]],1).ravel())
    bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=bm.faces);bm.to_mesh(me);bm.free()
    o=obj(name,me,col,m,parent)
    if smooth:shade(o)
    return o
def shade(o,ang=38):
    me=o.data;me.polygons.foreach_set('use_smooth',[True]*len(me.polygons));bm=bmesh.new();bm.from_mesh(me);a=math.radians(ang)
    for e in bm.edges:e.smooth=not(len(e.link_faces)==2 and e.calc_face_angle(0)>a)
    bm.to_mesh(me);bm.free();w=o.modifiers.new('法线','WEIGHTED_NORMAL');w.keep_sharp=True;w.weight=60
def arc(d0,z0,d1,z1,n,flip=False):
    """render script"""
    o=[]
    for i in range(n+1):
        a=math.pi/2*i/n;s,c=math.sin(a),1-math.cos(a);u,v=(s,c) if not flip else (c,s);o.append((d0+(d1-d0)*u,z0+(z1-z0)*v))
    return o
def frame_xf(o,origin,axu,axv,axw):
    from mathutils import Matrix
    M=Matrix(((axu[0],axv[0],axw[0],origin[0]),(axu[1],axv[1],axw[1],origin[1]),(axu[2],axv[2],axw[2],origin[2]),(0,0,0,1)))
    if M.to_3x3().determinant()<0:o.data.flip_normals()
    o.data.transform(M);return o
def pill(name,l,w,rows,col,m,parent,n=2.,cap=(0,1),r=None):
    return loft(name,rows,col,m,parent,ol=outline(l,w,(r or w/2)*.9999,n,10,(1,6,6)),cap=cap)
def boolean(o,cutters,mode='DIFFERENCE'):
    for c in cutters:
        b=o.modifiers.new('挖','BOOLEAN');b.object=c;b.operation=mode;b.solver='EXACT'
        try:b.material_mode='TRANSFER'
        except Exception:pass
    o.modifiers.move(0,len(o.modifiers)-1) if o.modifiers[0].type=='WEIGHTED_NORMAL' else None
    w=[m for m in o.modifiers if m.type=='WEIGHTED_NORMAL']
    for m in w:o.modifiers.remove(m)
    bpy.context.view_layer.update();me=bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()));o.modifiers.clear();old=o.data;o.data=me;bpy.data.meshes.remove(old)
    for c in cutters:bpy.data.objects.remove(c,do_unlink=True)
    shade(o,30)
def cyl(name,r,l,m,col,at,ax='y',n=28,r2=None):
    ol=outline(r*2,r*2,r*.9999,2.,n//4+1,(0,0,0));o=loft(name,[(0,0),(r-(r2 or r),l)],col,m,ol=ol,cap=(1,1));X={'y':((1,0,0),(0,0,1),(0,1,0)),'z':((1,0,0),(0,1,0),(0,0,1))}[ax];return frame_xf(o,at,*X)
def merge(name,L,col,parent):
    bm=bmesh.new();ms=[]
    for o in L:
        q=bmesh.new();q.from_mesh(o.data);m=o.data.materials[0]
        if m not in ms:ms.append(m)
        for f in q.faces:f.material_index=ms.index(m)
        t=bpy.data.meshes.new('t');q.to_mesh(t);q.free();bm.from_mesh(t);bpy.data.meshes.remove(t);d=o.data;bpy.data.objects.remove(o);bpy.data.meshes.remove(d)
    me=bpy.data.meshes.new(name);bm.to_mesh(me);bm.free()
    for m in ms:me.materials.append(m)
    o=obj(name,me,col,None,parent);shade(o);return o
CAMX,CAMY=.0168,.0548
FRAME=[(.0024,.0070),(.0009,.0070),(.0009,.00745)]+arc(.0009,.00745,.0006,.00764,4,True)+arc(.0006,.00764,0,.0063,9)[0:]+[(0,.0015)]+arc(.0,.0015,.0006,.00016,9,True)[0:]+arc(.0006,.00016,.0009,.00035,4)+[(.0009,.0008),(.0024,.0008)]
def notch(P,N,dd,am=.00062):
    return dd+am*np.clip((.0066-np.abs(P[:,0]))/.0012,0,1)**.5*(P[:,1]>H/2-.004)
def build():
    bpy.ops.wm.read_factory_settings(use_empty=True);S=bpy.context.scene;S.unit_settings.system='METRIC'
    C=bpy.data.collections.new('HERO_cupphone');S.collection.children.link(C);root=obj('cupphone',None,C);root.empty_display_size=.03
    root['size']=(W,H,T);root['用法']='后盖 z=0，屏朝 +Z，顶朝 +Y；平放桌上：抬 0、绕 X 转 rest_rx（度）'
    G=HERE+'cupphone_tex/phone_his_grime.png'
    M_ti=mat('titanium',f=metal((.40,.375,.345),.30));M_dk=mat('dark',Base_Color=(.004,.004,.004),Roughness=.6);M_gl=mat('glass_front',f=lambda t:glassy(t,G))
    def backf(t):
        k=glassy(t,G,.6,False);c=coord(t);fl=noise(t,c,900,2);r=k['Roughness'];k['Base_Color']=mixc(t,fl.ss(.35,.7)*.3,(.026,.031,.044),(.045,.052,.070));k['Roughness']=(r*.4+.27);k['Metallic']=.25;return k
    M_bk=mat('glass_back',f=backf);M_btn=mat('titanium_btn',f=metal((.37,.35,.32),.26));M_pl=mat('plastic',f=soft((.02,.02,.022),.45));M_gold=mat('gold',Base_Color=(.8,.55,.2),Metallic=1.,Roughness=.3)
    M_lens=mat('lens',f=lambda t:dict(Base_Color=(.002,.002,.004),Roughness=.03,Coat_Weight=1.,Coat_Tint=(.55,.5,1.),Thin_Film_Thickness=420.,Thin_Film_IOR=1.33));M_led=mat('led',Base_Color=(.80,.72,.45),Roughness=.25,Coat_Weight=1.)
    def grille(t):
        c=coord(t);x,y,z=sep(t,c);a=((x*4200).sin()*(y*4200).sin()).ss(-.2,.5);return dict(Base_Color=mixc(t,a,(.002,.002,.002),(.05,.05,.052)),Metallic=.6,Roughness=.5,Normal=bump(t,a,.00008))
    M_gr=mat('grille',f=grille)
    fr=loft('cupphone_frame',FRAME,C,M_ti,root,loop=True)
    cut=[];yb=-H/2-.001
    c=pill('c',.0091,.0031,[(0,0),(0,.0075)],C,M_dk,None,cap=(1,1));cut.append(frame_xf(c,(0,yb,T/2),(1,0,0),(0,0,1),(0,1,0)))
    for s in(-1,1):
        for i in range(5):cut.append(cyl('c',.00078,.0040,M_dk,C,(s*(.0112+i*.0027),yb,T/2)))
        cut.append(cyl('c',.00085,.0013,M_dk,C,(s*.0070,yb,T/2)))
    cut.append(cyl('c',.0006,.004,M_dk,C,(.0090,H/2-.003,T/2)))
    boolean(fr,cut)
    P=[frame_xf(pill('p',.0068,.0007,[(0,0),(0,.0048),(.0002,.0050)],C,M_pl,None),(0,-H/2+.0062,T/2),(1,0,0),(0,0,1),(0,-1,0))]
    P+=[frame_xf(pill('p',.00026,.0003,[(0,0),(.00003,.0034)],C,M_gold,None),(x*.0005,-H/2+.0052,T/2+.00038),(1,0,0),(0,0,1),(0,-1,0)) for x in range(-5,6)]
    P+=[cyl('p',.00062,.0004,M_ti,C,(s*.0070,-H/2+.00015,T/2)) for s in(-1,1)];merge('cupphone_port',P,C,root)
    gl=[(.00102,.0070),(.00102,.00738)]+arc(.00102,.00738,.0021,T,12,True)
    loft('cupphone_glass',gl,C,M_gl,root,cap=(0,1),fn=lambda j,P,N,d,z:(notch(P,N,d,.00062*(1-min(1,max(0,j-1)/12)*.55)),z))
    e=pill('cupphone_earpiece',.0136,.0012,[(0,0),(0,.0001)],C,M_gr,root);frame_xf(e,(0,H/2-.00125,.00712),(1,0,0),(0,1,0),(0,0,1))
    loft('cupphone_back',[(.00102,.0008),(.00102,.00042)]+arc(.00102,.00042,.0024,0,10,True),C,M_bk,root,cap=(0,1))

    def scr(t):
        k=glassy(t,G);uv=t.nodes.new('ShaderNodeUVMap');uv.uv_map='UVMap';c=img(t,R+'/hero/cupphone_screens/通话.png',E(t,uv.outputs[0]),'SCREEN');a=t.nodes.new('ShaderNodeAttribute');a.name='SCREEN_POWER';a.attribute_type='OBJECT';a.attribute_name='screen_power';k['Emission_Color']=c;k['Emission_Strength']=E(t,a.outputs['Fac']);return k
    M_sc=mat('screen',f=scr);M_sc.cycles.emission_sampling='FRONT'
    s=screen('cupphone_screen',C,M_sc,root,T+.00001);fc=cyl('cupphone_frontcam',.0016,.00001,M_lens,C,(.0068,H/2-.0022-.00515,T+.000012),'z',40);fc.parent=root

    for nm,sx,y,l in(('action',-1,.0410,.0075),('volup',-1,.0272,.0110),('voldown',-1,.0142,.0110),('power',1,.0238,.0180)):
        o=frame_xf(pill('b',l+.0004,.0034,[(0,0),(0,.00001)],C,M_dk,None),(sx*(W/2+.000006),y,T/2),(0,1,0),(0,0,1),(sx,0,0));b=frame_xf(pill('b',l,.0030,[(0,-.0003),(0,.00028)]+arc(0,.00028,.0004,.00048,5,True),C,M_btn,None),(sx*W/2,y,T/2),(0,1,0),(0,0,1),(sx,0,0));merge('cupphone_button_'+nm,[o,b],C,root)

    L=[frame_xf(loft('m',[(0,-.0004),(0,.0004)]+arc(0,.0004,.0005,.0008,6,True),C,M_bk,None,ol=outline(.0290,.0312,.0085,2.4,16,(2,2,2)),cap=(0,1)),(CAMX,CAMY,0),(1,0,0),(0,1,0),(0,0,-1))]
    for x,y,r in((-.0062,.0072,.0066),(-.0062,-.0072,.0066),(.0074,.0,.0046)):
        ol=outline(r*2,r*2,r*.9999,2.,16,(0,0,0));q=(CAMX+x,CAMY+y,-.0007);X=((1,0,0),(0,1,0),(0,0,-1))
        L+=[frame_xf(loft('m',[(0,0),(0,.0009)]+arc(0,.0009,.0003,.0012,4,True)+[(.0009,.0012),(.0011,.0010),(.0011,.0004)],C,M_ti,None,ol=ol),q,*X),frame_xf(loft('m',[(.0011,.00095)],C,M_lens,None,ol=ol,cap=(0,1)),q,*X)]
    L.append(cyl('m',.0024,-.00012,M_led,C,(CAMX+.0074,CAMY+.0104,-.0008),'z',32));L.append(cyl('m',.0005,-.00002,M_dk,C,(CAMX+.0074,CAMY-.0092,-.0008),'z',16));cam=merge('cupphone_camera',L,C,root)
    lo=min(v.co.z for v in cam.data.vertices);root['rest_rx']=round(math.degrees(math.atan2(-lo,CAMY-.0140+H/2-.0010)),3)

    D=bpy.data.collections.new('HERO_cupphone_LOD');S.collection.children.link(D);r2=obj('cupphone_LOD',None,D);ol=outline(nc=6,ns=(0,0,0));loft('cupphone_LOD_body',[(.0024,0),(.0006,.0003),(0,.0015),(0,.0063),(.0006,.0076),(.0021,T)],D,mat('LOD_body',Base_Color=(.34,.32,.30),Metallic=1.,Roughness=.4),r2,ol=ol,cap=(1,0));loft('cupphone_LOD_glass',[(.0009,.00765),(.0021,T)],D,mat('LOD_glass',Base_Color=(.004,.004,.005),Roughness=.12),r2,ol=ol,cap=(0,1))
    t=M_sc.copy();t.name='LOOK_cupphone_screen_LOD';b=t.node_tree.nodes['BSDF']
    for k in('Base Color','Roughness','Normal'):
        for l in list(b.inputs[k].links):t.node_tree.links.remove(l)
    b.inputs['Base Color'].default_value=(.004,.004,.005,1);b.inputs['Roughness'].default_value=.12;screen('cupphone_screen_LOD',D,t,r2,T+.00005,1,2)
    return root,C,D
def screen(name,C,m,root,z,nx=6,ny=12,power=.5):
    """render script"""
    r=.01045;xs=np.unique(np.r_[np.linspace(-SW/2+r,SW/2-r,nx+1)]);P,_=outline(SW,SH,r,2.35,14,(ny-1,nx-1,nx-1));me=bpy.data.meshes.new(name);bm=bmesh.new();vs=[bm.verts.new((x,y,0)) for x,y in P];f=bm.faces.new(vs)
    for i in range(1,ny):bmesh.ops.bisect_plane(bm,geom=bm.verts[:]+bm.edges[:]+bm.faces[:],plane_co=(0,-SH/2+SH*i/ny,0),plane_no=(0,1,0))
    for i in range(1,nx):bmesh.ops.bisect_plane(bm,geom=bm.verts[:]+bm.edges[:]+bm.faces[:],plane_co=(-SW/2+SW*i/nx,0,0),plane_no=(1,0,0))
    uv=bm.loops.layers.uv.new('UVMap')
    for f in bm.faces:
        if f.normal.z<0:f.normal_flip()
        for l in f.loops:l[uv].uv=(l.vert.co.x/SW+.5,l.vert.co.y/SH+.5)
    bm.to_mesh(me);bm.free();o=obj(name,me,C,m,root);o.location.z=z;o['screen_power']=power;o.id_properties_ui('screen_power').update(min=0.,max=20.,description='屏幕亮度：白色的辐射强度，0=黑屏');return o

def silicone(t):
    c=coord(t);x,y,z=sep(t,c);k=corner(t,x,y,.006,.0155);n=noise(t,c,85,7,.68,.2);b=noise(t,c,22,3);f=noise(t,c,2600,2);li=noise(t,c,420,4,.7,2.);col=(.58,.47,.36)
    top=z.ss(.0070,.0086);low=1-z.ss(-.0020,.0012)
    a=mixc(t,b.ss(.3,.7)*.30,col,(.49,.38,.28));a=mixc(t,(k*n.ss(.32,.75)*.38+top*n.ss(.35,.72)*.26).clamp(),a,(.20,.145,.10));a=mixc(t,(low*n.ss(.38,.76)*.38).clamp(),a,(.16,.19,.27));a=mixc(t,li.ss(.70,.76)*.5,a,(.12,.10,.09))
    return dict(Base_Color=a,Roughness=(.60-k*.22*n.ss(.3,.6)-top*.06+(n-.5)*.18).max(.25),Specular_IOR_Level=.42,Subsurface_Weight=.18,Subsurface_Radius=(.0022,.0012,.0007),Subsurface_Scale=1.,Normal=bump(t,f*.5+li.ss(.70,.76)*.6-(k*noise(t,c,900,2).ss(.62,.70))*2,.00002))
def case():
    C=bpy.data.collections.new('CASE_xiaoyu');bpy.context.scene.collection.children.link(C);root=obj('case_xiaoyu',None,C);M=mat('silicone',f=silicone)
    ol=outline(nc=36,ns=(210,110,90))
    rows=[(.0010,-.00004),(-.00005,.0009),(-.00005,.0070)]+arc(-.00005,.0070,.00062,.00765,5,True)+[(.00062,.0081)]+arc(.00062,.0081,-.0002,.00875,6,True)+[(-.0006,.00875)]+arc(-.0006,.00875,-.00155,.0076,8)+[(-.0016,.0066),(-.00165,.0052),(-.00165,.0039),(-.00165,.0026),(-.0016,.0012)]+arc(-.0016,.0012,.0008,-.0021,12,True)
    BT=[(-1,.0207,.0270,1),(-1,.0410,.0088,0),(1,.0238,.0192,0)]
    def f(j,P,N,d,z):
        w=np.zeros(len(P))
        if j<len(rows)-13 and d[0]<-.0009 or d[0]<-.0009:
            for sx,y,l,two in BT:
                on=(np.sign(P[:,0])==sx)&(np.abs(P[:,0])>W/2-.002);a=np.abs(P[:,1]-y)-l/2+.0019;q=np.hypot(np.maximum(a,0),np.maximum(np.abs(z-.0039)-.0004,0))-.0019;e=np.clip(.5-q/.0011,0,1);e=e*e*(3-2*e);g=np.exp(-((q-.0010)/.00055)**2)
                if two:e=e*(1-.75*np.exp(-((P[:,1]-y)/.0011)**2))
                w+=on*(e*.00075-g*.00022)
        return d-w,z
    rr=[]
    for a,b in zip(rows[:-1],rows[1:]):
        k=max(1,int(abs(b[1]-a[1])/.00038)) if a[0]<-.001 and b[0]<-.001 else 1;rr+=[(a[0]+(b[0]-a[0])*i/k,a[1]+(b[1]-a[1])*i/k) for i in range(k)]
    rows=rr+[rows[-1]];o=loft('case_xiaoyu_shell',rows,C,M,root,ol=ol,cap=(1,1),fn=f)

    c1=pill('c',.0500,.0064,[(-.0009,0),(-.0002,.0011),(0,.0019),(0,.004)],C,M,None,cap=(1,1));frame_xf(c1,(0,-H/2-.0022,T/2),(1,0,0),(0,0,1),(0,1,0))
    c2=loft('c',[(-.0010,0),(0,.0010),(0,.004)],C,M,None,ol=outline(.0302,.0324,.0090,2.4,16,(2,2,2)),cap=(1,1));frame_xf(c2,(CAMX,CAMY,-.0026),(1,0,0),(0,1,0),(0,0,1));boolean(o,[c1,c2])

    G=R+'/lib/props09/tex/phone_xiaoyu_grime.png'
    def chip(j,P,N,d,z):
        a=np.hypot(P[:,0]-W/2+.0044,P[:,1]+H/2-.0042);r=.5+.5*np.sin(P[:,0]*9000)*np.sin(P[:,1]*7000);return d+np.clip(1-a/.0021,0,1)**.6*(.00085+.0003*r)*(1.25 if j else 1),z
    ol=outline(nc=90,ns=(30,30,30))
    def edge(t):c=coord(t);n=noise(t,c,1500,3);d=noise(t,c,260,3);return dict(Base_Color=mixc(t,d.ss(.45,.7)*.7,(.035,.042,.040),(.20,.17,.13)),Roughness=.16+n*.25,IOR=1.52,Normal=bump(t,n,.00002))
    e=loft('case_xiaoyu_film_edge',[(.00150,T-.00002),(.00150,T+.00017),(.00166,T+.00027)],C,mat('film_edge',f=edge),root,ol=ol,fn=chip);loft('case_xiaoyu_film',[(.00166,T+.00027),(.00172,T+.00028)],C,mat('glass_film',f=lambda t:glassy(t,G,1.05)),root,ol=ol,cap=(0,1),fn=lambda j,P,N,d,z:chip(1,P,N,d,z));root['film_z']=.00028;return C
def save(path,cols):
    bpy.data.libraries.write(path,set(cols),fake_user=False,compress=True)
if __name__=='__main__':
    root,C,D=build();n=0
    for i in bpy.data.images:i.pack()
    D.hide_render=True;bpy.context.view_layer.update()
    P=[v.co for o in C.objects if o.type=='MESH' for v in o.data.vertices];print('打 尺寸毫米',[round((max(p[i] for p in P)-min(p[i] for p in P))*1000,2) for i in range(3)])
    for o in (*C.objects,*D.objects):
        if o.type=='MESH':b=bmesh.new();b.from_mesh(o.data);print('打',o.name,len(o.data.polygons),'面 开口边',sum(len(e.link_faces)==1 for e in b.edges),[m.name for m in o.data.materials]);b.free()
    print('打 平放角度',root['rest_rx']);bpy.context.preferences.filepaths.save_version=0
    K=case();[print('打',o.name,len(o.data.polygons)) for o in K.objects if o.type=='MESH'];[i.pack() for i in bpy.data.images if not i.packed_file];save(R+'/lib/props09/phone_case.blend',[K]);
    for o in list(K.objects):bpy.data.objects.remove(o)
    bpy.data.collections.remove(K);bpy.ops.outliner.orphans_purge(do_recursive=True);bpy.ops.wm.save_as_mainfile(filepath=HERE+'cupphone_phone.blend',compress=True)
