"""render script"""
from kit21 import *
import bmesh,numpy as np
from mathutils import Matrix,Quaternion
PI=math.pi;_H=os.path.join(os.path.dirname(os.path.abspath(__file__)),'../sets/hero21.blend')
def _img(n):
    if n not in D.images:
        with D.libraries.load(_H) as (a,b):b.images=[n]
    return D.images[n]
class _N:
    """render script"""
    def __init__(s,m):s.m=m;s.t=m.node_tree;s.N=s.t.nodes;s.L=s.t.links
    def put(s,sock,v):
        if v is None:return
        if hasattr(v,'is_output'):s.L.new(v,sock)
        else:sock.default_value=v
    def n(s,kind,out=0,ins=None,**kw):
        k=s.N.new('ShaderNode'+kind)
        for a,b in kw.items():setattr(k,a,b)
        for a,b in(ins or {}).items():s.put(k.inputs[a],b)
        return k.outputs[out]
    def math(s,op,a,b=None,c=None,clamp=False):
        k=s.N.new('ShaderNodeMath');k.operation=op;k.use_clamp=clamp
        for i,v in enumerate((a,b,c)):s.put(k.inputs[i],v)
        return k.outputs[0]
    def rng(s,x,a,b,c=0.,d=1.):
        k=s.N.new('ShaderNodeMapRange');k.interpolation_type='SMOOTHSTEP';s.L.new(x,k.inputs[0])
        for i,v in enumerate((a,b,c,d)):k.inputs[i+1].default_value=v
        return k.outputs[0]
    def noise(s,v,sc,det=5,rough=.55,dist=0.):return s.n('TexNoise','Factor' if 0 else 0,{'Vector':v,'Scale':sc,'Detail':det,'Roughness':rough,'Distortion':dist})
    def scale(s,v,k,off=(0,0,0),rot=(0,0,0)):return s.n('Mapping',0,{'Vector':v,'Scale':k if hasattr(k,'__len__') else (k,k,k),'Location':off,'Rotation':rot})
    def tex(s,name,v,box=False):
        k=s.N.new('ShaderNodeTexImage');k.image=_img(name);s.L.new(v,k.inputs[0])
        if box:k.projection='BOX';k.projection_blend=.25
        return k.outputs[0]
    def mix(s,f,a,b,mode='MIX'):
        k=s.N.new('ShaderNodeMix');k.data_type='RGBA';k.blend_type=mode;s.put(k.inputs[0],f);s.put(k.inputs[6],a);s.put(k.inputs[7],b);return k.outputs[2]
    def bump(s,h,strength=.3,dist=.001,normal=None):return s.n('Bump',0,{'Height':h,'Strength':strength,'Distance':dist,**({'Normal':normal} if normal else {})})
def _new(name):
    n='HERO_'+name
    if n in D.materials:return D.materials[n],None,None
    m=D.materials.new(n);m.use_nodes=True;return m,_N(m),next(x for x in m.node_tree.nodes if x.type=='BSDF_PRINCIPLED').inputs
def _link(name,data,loc=(0,0,0),parent=None):
    c=D.collections.get('近景21')
    if not c:c=D.collections.new('近景21');S.collection.children.link(c)
    o=D.objects.new(name,data);c.objects.link(o);o.location=loc;o.parent=parent;return o

def oak():
    """render script"""
    m,g,P=_new('老橡木')
    if not g:return m
    uv=g.n('UVMap');geo=g.N.new('ShaderNodeNewGeometry');obj=g.n('TexCoord','Object');oi=g.N.new('ShaderNodeObjectInfo').outputs['Random']
    sh=g.n('CombineXYZ',0,{0:g.math('MULTIPLY',oi,7.3),1:g.math('MULTIPLY',oi,3.1)});uv=g.n('VectorMath',0,{0:uv,1:sh},operation='ADD')
    wo=g.n('VectorMath',0,{0:obj,1:g.n('CombineXYZ',0,{0:g.math('MULTIPLY',oi,41.),1:g.math('MULTIPLY',oi,17.),2:g.math('MULTIPLY',oi,29.)})},operation='ADD')
    worn=g.n('Attribute','Fac',attribute_name='磨');hand=g.n('Attribute','Fac',attribute_name='摸')
    big=g.noise(wo,2.3,6,.62,.4);mid=g.noise(wo,17,6,.65);fine=g.noise(wo,95,5,.7)
    d=g.tex('H_oak_diff',uv);ro=g.tex('H_oak_rough',uv)

    c=g.n('Gamma',0,{'Color':d,'Gamma':1.75});c=g.mix(1.,c,(.62,.36,.19,1),'MULTIPLY');c=g.mix(g.rng(big,.34,.68,0,.62),c,g.mix(1.,c,(.42,.33,.27,1),'MULTIPLY'))
    c=g.mix(g.rng(g.n('RGBToBW',0,{0:ro}),.30,.10,0,.55),c,(.018,.010,.006,1))

    chip=g.math('ADD',g.math('MULTIPLY',worn,.62),g.math('ADD',g.math('MULTIPLY',mid,.42),g.math('MULTIPLY',fine,.22)))
    thin=g.rng(chip,.62,.86);bare=g.rng(chip,.89,.955)
    c=g.mix(g.math('MULTIPLY',thin,.55),c,g.mix(1.,d,(.60,.40,.24,1),'MULTIPLY'));c=g.mix(g.math('MULTIPLY',bare,.85),c,g.mix(1.,d,(.86,.70,.52,1),'MULTIPLY'))

    ao=g.N.new('ShaderNodeAmbientOcclusion');ao.samples=4;ao.inputs['Distance'].default_value=.035;cre=g.math('MULTIPLY',g.rng(ao.outputs['AO'],.80,.30),g.rng(mid,.25,.6,.4,1))
    c=g.mix(g.math('MULTIPLY',cre,.75),c,(.016,.010,.006,1))
    up=g.n('SeparateXYZ',2,{0:geo.outputs['Normal']});dust=g.math('MULTIPLY',g.math('MULTIPLY',g.rng(up,.8,.99),g.rng(big,.42,.70,.0,.20)),g.math('SUBTRACT',1,hand,None,True));c=g.mix(dust,c,(.26,.23,.19,1));g.put(P['Base Color'],c)
    im=g.scale(uv,(2.9,2.9,1),(.3,.7,0),(0,0,.35));pr=g.math('MULTIPLY',g.tex('H_print',im),g.rng(g.noise(wo,3.1,3),.40,.66));sc=g.tex('H_scr_a',g.scale(uv,(3.4,3.4,1),(0,0,0),(0,0,1.45)));sb=g.tex('H_scr_b',g.scale(uv,(2.2,2.2,1),(.2,.4,0),(0,0,1.2)))
    r=g.math('ADD',g.math('MULTIPLY',ro,.16),.24);r=g.math('ADD',r,g.math('MULTIPLY',pr,.20));r=g.math('ADD',r,g.math('MULTIPLY',g.math('SUBTRACT',mid,.5),.22));r=g.math('SUBTRACT',r,g.math('MULTIPLY',hand,.09));r=g.math('ADD',r,g.math('MULTIPLY',bare,.30));r=g.math('ADD',r,g.math('ADD',g.math('MULTIPLY',cre,.3),g.math('MULTIPLY',dust,.9)));r=g.math('MAXIMUM',g.math('MINIMUM',r,.95),.13);g.put(P['Roughness'],r)

    nm=g.n('NormalMap',0,{'Color':g.tex('H_oak_nor',uv),'Strength':1.1});h=g.math('ADD',g.math('MULTIPLY',bare,-.5),g.math('MULTIPLY',g.math('ADD',sc,g.math('MULTIPLY',sb,.6)),-.7));h=g.math('ADD',h,g.math('MULTIPLY',mid,.25));b=g.bump(h,.35,.0009,nm);g.put(P['Normal'],b)
    P['Coat IOR'].default_value=1.5;g.put(P['Coat Weight'],g.math('MULTIPLY',g.math('SUBTRACT',1,g.math('MAXIMUM',bare,dust),None,True),.55));cr=g.math('ADD',.10,g.math('ADD',g.math('MULTIPLY',pr,.25),g.math('MULTIPLY',g.math('SUBTRACT',1,hand,None,True),.10)));g.put(P['Coat Roughness'],cr)
    pe=g.bump(g.math('ADD',g.noise(wo,120,2),g.math('MULTIPLY',sc,-.8)),.10,.0006);g.put(P['Coat Normal'],pe);return m

def _dents(r,L,n):return [(r.uniform(0,L),r.randrange(4),r.uniform(.0012,.0052),r.uniform(.006,.022)) for _ in range(n)]
def _board(bm,o,ex,ey,ez,rad,seed,lay,hand=0.,dents=10,seg=.03,bull=None):
    """render script"""
    r=random.Random(seed);L=ez.length;A,B=ex.length,ey.length;x,y,z=ex/A,ey/B,ez/L;ns=max(2,int(L/seg));uvl,wl,hl=lay
    rs=[min(q,A*.45,B*.45) for q in(bull or [rad]*4)];cs=[(A,B),(0,B),(0,0),(A,0)];prof=[]
    for k,(cx,cy) in enumerate(cs):
        q=rs[k];sx=1 if cx else -1;sy=1 if cy else -1;px,py=cx-sx*q,cy-sy*q;a0=[0,PI/2,PI,1.5*PI][k]
        pts=[(px+q*math.cos(a0+PI/2*i/5),py+q*math.sin(a0+PI/2*i/5),math.sin(PI*i/5)*.65+.35,k) for i in range(6)]
        t0=Vector((-math.sin(a0),math.cos(a0)))*-min(.006,q*.6);t1=Vector((-math.sin(a0+PI/2),math.cos(a0+PI/2)))*min(.006,q*.6)
        prof+=[(pts[0][0]+t0.x,pts[0][1]+t0.y,.12,k)]+pts+[(pts[-1][0]+t1.x,pts[-1][1]+t1.y,.12,k)]

    full=[];M=len(prof)
    for i,p in enumerate(prof):
        full.append(p);q=prof[(i+1)%M];d=math.hypot(q[0]-p[0],q[1]-p[1])
        if d>.05:
            c=int(d/.05)
            for j in range(1,c+1):u=j/(c+1);full.append((p[0]+(q[0]-p[0])*u,p[1]+(q[1]-p[1])*u,0.,-1))
    M=len(full);per=[0.]
    for i in range(M):q=full[(i+1)%M];per.append(per[-1]+math.hypot(q[0]-full[i][0],q[1]-full[i][1]))
    dn=_dents(r,L,dents);u0,v0=r.uniform(0,9),r.uniform(0,9);sd=r.uniform(0,99);rings=[];W=[]
    for s_ in range(ns+1):
        t=L*s_/ns;ring=[];ww=[]
        for a,b,w,k in full:
            c=Vector((A/2,B/2));v=Vector((a,b));q=noise.noise((t*3.1+sd,a*9,b*9));dv=(c-v)/max((c-v).length,1e-5);off=.0005*q;wo=w
            if w>0:
                off+=.0011*w*max(0,noise.noise((t*13+sd,k*7.7,2))+.15)
                for tt,kk,dep,wid in dn:
                    if kk==k:g=math.exp(-((t-tt)/wid)**2);off+=dep*g*w;wo=min(1.5,wo+g*.55*w)
            v=v+dv*off;endw=max(0,1-min(t,L-t)/.012);wo=max(wo,endw*.5) if w>0 else wo
            e=.004*endw if s_ in(0,ns) else 0;v=v+dv*0;p=o+x*v.x+y*v.y+z*(t);vv=bm.verts.new(p);vv[wl]=wo;vv[hl]=hand*(1. if b>B*.5 or bull else .5);ring.append(vv)
        rings.append(ring)
    fs=[]
    for s_ in range(ns):
        for i in range(M):
            f=bm.faces.new((rings[s_][i],rings[s_][(i+1)%M],rings[s_+1][(i+1)%M],rings[s_+1][i]));f.smooth=True;fs.append(f)
            for lp,(pp,tt) in zip(f.loops,((per[i],s_),(per[i+1],s_),(per[i+1],s_+1),(per[i],s_+1))):lp[uvl].uv=(u0+pp/1.6,v0+tt*L/ns/1.6)
    for ring,t in((rings[0][::-1],0),(rings[-1],L)):
        f=bm.faces.new(ring);fs.append(f)
        for lp in f.loops:q=lp.vert.co-o;lp[uvl].uv=(u0+q.dot(x)/1.6,v0+q.dot(y)/1.6)
    return fs
def _outline(bm,pts,x0,x1,rad,seed,lay,hand=lambda y,z:0.):
    """render script"""
    uvl,wl,hl=lay;r=random.Random(seed);P=[Vector(p) for p in pts];n=len(P);area=sum(P[i].x*P[(i+1)%n].y-P[(i+1)%n].x*P[i].y for i in range(n))
    if area<0:P=P[::-1]
    Q=[]
    def ang(i):a=(P[i]-P[i-1]);b=(P[(i+1)%n]-P[i]);return abs(a.angle_signed(b,0))
    cor=[ang(i)>.72 for i in range(n)]
    for i in range(n):
        a,b=P[i],P[(i+1)%n];l=(b-a).length;ta=(b-a) if cor[i] else (b-P[i-1])*.5*l/max((b-P[i-1]).length*.5,1e-6)*1.0;tb=(b-a) if cor[(i+1)%n] else (P[(i+2)%n]-a)*l/max((P[(i+2)%n]-a).length,1e-6)
        if not cor[i]:ta=(b-P[i-1]).normalized()*l
        c=max(1,int(l/.012))
        for j in range(c):
            u=j/c;h=2*u**3-3*u*u+1;Q.append(a*h+ta*(u**3-2*u*u+u)+b*(1-h)+tb*(u**3-u*u))
    m=len(Q);nor=[]
    for i in range(m):
        d=(Q[(i+1)%m]-Q[i-1]).normalized();nor.append(Vector((d.y,-d.x)))
    nor=[(nor[i-1]+nor[i]*2+nor[(i+1)%m]).normalized() for i in range(m)];T=x1-x0;sd=r.uniform(0,99);dn=[(r.randrange(m),r.uniform(.001,.0045),r.uniform(.8,2.4),r.random()) for _ in range(16)]
    sec=[(-.010-rad,0,.0),(-.003,0,.15)]
    st=[(rad+.010,0.,0.),(rad+.003,0.,.12)]+[(rad*(1-math.sin(PI/2*i/5)),rad*(1-math.cos(PI/2*i/5)),.35+.65*math.sin(PI*i/5)) for i in range(6)]
    mid=[(0.,rad+.003,.3),(0.,T/2,.22),(0.,T-rad-.003,.3)];sec=st+mid+[(a,T-b,w) for a,b,w in st[::-1]];u0,v0=r.uniform(0,9),r.uniform(0,9);R=[]
    for a,b,w in sec:
        ring=[]
        for i in range(m):
            off=a+.0009*w*max(0,noise.noise((i*.21+sd,b*30,1))+.2);ww=w
            for c,dp,wd,side in dn:
                k=min(abs(i-c),m-abs(i-c));g=math.exp(-(k/wd)**2)*(1 if (side<.5)==(b<T/2) else 0);off+=dp*g*(w>.3);ww+=g*.5*(w>.3)
            q=Q[i]-nor[i]*off;v=bm.verts.new((x0+b,q.x,q.y));v[wl]=min(1.5,ww);v[hl]=hand(q.x,q.y);ring.append(v)
        R.append(ring)
    fs=[]
    for a in range(len(R)-1):
        for i in range(m):fs.append(bm.faces.new((R[a][i],R[a+1][i],R[a+1][(i+1)%m],R[a][(i+1)%m])))
    fs.append(bm.faces.new(R[0]));fs.append(bm.faces.new(R[-1][::-1]))
    for f in fs:
        f.smooth=True
        for lp in f.loops:c=lp.vert.co;lp[uvl].uv=(u0+(c.y+(c.x-x0)*1.)/1.6,v0+c.z/1.6)
    return fs
def pew_wood():
    M=oak()
    for me in {o.data for o in D.objects if o.name.startswith('长椅_')}:
        if me.materials[0].name.startswith('HERO'):continue
        idx=[i for i,m in enumerate(me.materials) if m and m.name in('橡木','橡木竖')];bm=bmesh.new();bm.from_mesh(me);uvl=bm.loops.layers.uv.active or bm.loops.layers.uv.new('UVMap')
        lay=(uvl,bm.verts.layers.float.new('磨'),bm.verts.layers.float.new('摸'));bm.verts.ensure_lookup_table();seen=set();comps=[]
        for v in bm.verts:
            if v in seen or not v.link_faces:continue
            st=[v];cp=[]
            while st:
                a=st.pop()
                if a in seen:continue
                seen.add(a);cp.append(a);st+=[e.other_vert(a) for e in a.link_edges]
            if v.link_faces[0].material_index in idx:comps.append(cp)
        boards=[];caps=[];kill=[]
        for cp in comps:
            kill+=cp;lo=[min(v.co[i] for v in cp) for i in range(3)];hi=[max(v.co[i] for v in cp) for i in range(3)]
            if len(cp)==8:
                a=cp[0];E=sorted([e.other_vert(a).co-a.co for e in a.link_edges],key=lambda q:q.length);boards.append((a.co.copy(),E,lo,hi))
            elif hi[0]-lo[0]<.002:
                bd=[e for v in cp for e in v.link_edges if len(e.link_faces)==1];s0=bd[0].verts[0];loop=[s0];cur=bd[0].verts[1];prev=s0
                while cur is not s0:
                    loop.append(cur);nx=[e.other_vert(cur) for e in cur.link_edges if len(e.link_faces)==1];q=[k for k in nx if k is not prev];prev,cur=cur,(q[0] if q else s0)
                caps.append((lo[0],[(v.co.y,v.co.z) for v in loop],hi[2]-lo[2]))
        rims=[(min(v.co.x for v in cp),max(v.co.x for v in cp),min(v.co.z for v in cp),max(v.co.z for v in cp),min(v.co.y for v in cp)) for cp in comps if len(cp)>=30 and max(v.co.x for v in cp)-min(v.co.x for v in cp)>.005]
        cp_=[(x,p,h) for x,p,h in caps];bmesh.ops.delete(bm,geom=kill,context='VERTS');new=[];sd=len(me.name)*7+ord(me.name[-1])
        for k,(o,E,lo,hi) in enumerate(boards):
            ex,ey,ez=E
            if ex.cross(ey).dot(ez)<0:ex,ey=ey,ex
            top=hi[2]>1.05;rail=hi[2]-lo[2]<.06 and top;bull=None
            if rail:
                bull=[]
                for cx,cy in((1,1),(0,1),(0,0),(1,0)):z=(o+ex*cx+ey*cy).z;bull.append(.017 if z>1.035 else .006)
            new+=_board(bm,o,ex,ey,ez,.0055 if hi[2]-lo[2]>.02 else .003,sd+k,lay,hand=1. if rail else (.55 if .40<lo[2]<.47 else .12),dents=26 if rail else 9,bull=bull)
        done=set()
        for x0,x1,z0,z1,y0 in rims:
            c=next((p for x,p,h in cp_ if x0-.004<x<x1+.004 and abs(h-(z1-z0))<.03),None)
            if not c:continue
            Pn=[Vector(p) for p in c];ctr=sum(Pn,Vector((0,0)))/len(Pn);big=z1-z0>.8;grow=.006 if big else .003

            ys=[p.x for p in Pn];zs=[p.y for p in Pn];Y0,Y1=min(ys),max(ys);Z0,Z1=min(zs),max(zs);yy1=max(Y1+grow,Y1);Pn=[Vector(((p.x-Y0)/(Y1-Y0)*(Y1-Y0+2*grow)+Y0-grow,(p.y-Z0)/(Z1-Z0)*(z1-z0)+z0)) for p in Pn]
            new+=_outline(bm,Pn,x0,x1,.0105 if big else .004,sd+int(x0*100),lay,hand=(lambda y,z:max(0,min(1,(z-.60)/.12))) if big else (lambda y,z:.1))
        for f in new:f.material_index=idx[0]
        bmesh.ops.recalc_face_normals(bm,faces=new);bm.to_mesh(me);bm.free()
        for i in idx:me.materials[i]=M
        me.update()
    return M

def lacquer(prints=1.,scratches=1.,dust=1.,rough=.034,brush=1.,peel=1.,snow=0.,drops=None,deep=1.45):
    """render script"""
    fine=bool(prints or scratches or dust or brush or peel)
    ks=snow if isinstance(snow,(list,tuple)) else None;wet=drops if drops is not None else (.8 if ks or snow else 0.)
    for n in('大漆_朱红','大漆_朱红_寿字'):
        m=D.materials.get(n)
        if not m or m.get('hero'):continue
        m['hero']=1;g=_N(m);b=next(x for x in g.N if x.type=='BSDF_PRINCIPLED');P=b.inputs;ob=g.n('TexCoord','Object')
        def src(k):return P[k].links[0].from_socket if P[k].is_linked else P[k].default_value
        M=g.math;big=g.noise(ob,2.6,4,.55)
        pr=g.tex('H_print',g.scale(ob,2.4,(.31,.17,.55)),True);pr=M('MULTIPLY',g.rng(pr,.18,.75),g.rng(g.noise(ob,3.3,3,.5),.44,.62))
        sc=M('ADD',M('MULTIPLY',g.rng(g.tex('H_scr_a',g.scale(ob,2.1,(.1,.6,.2)),True),.12,.6),g.rng(big,.38,.58)),M('MULTIPLY',g.rng(g.tex('H_scr_b',g.scale(ob,(1.7,1.7,1.7),(.4,.2,.7)),True),.10,.6),.55))
        up=g.n('SeparateXYZ',2,{0:g.n('NewGeometry','Normal')})

        vo=g.N.new('ShaderNodeTexVoronoi');vo.inputs['Scale'].default_value=150;g.L.new(ob,vo.inputs['Vector']);cell=g.n('SeparateColor',0,{0:vo.outputs['Color']});cg=g.n('SeparateColor',1,{0:vo.outputs['Color']})
        spk=M('MULTIPLY',M('LESS_THAN',vo.outputs['Distance'],M('MULTIPLY_ADD',cg,.07,.018)),M('GREATER_THAN',cell,g.rng(up,-.2,.9,.990,.90)));lint=M('MULTIPLY',g.rng(g.tex('H_dust',g.scale(ob,1.55,(.2,.9,.4)),True),.62,.85),g.rng(up,.1,.8,.1,.7));du=M('MULTIPLY',M('MAXIMUM',M('MULTIPLY',spk,.75),M('MULTIPLY',lint,.12)),dust,None,True)

        w1=g.noise(g.scale(ob,(24,1.5,24)),1.,2,.4,.5);w2=g.noise(g.scale(ob,(75,3.2,75),(3,1,7)),1.,3,.5);w3=g.noise(g.scale(ob,(5,2.2,5),(9,4,2)),1.,2,.4)
        op=g.noise(ob,430,2,.45)
        hh=M('ADD',M('MULTIPLY',w1,.00085*brush),M('MULTIPLY',w2,.00016*brush));hh=M('ADD',hh,M('MULTIPLY',w3,.0022*brush));hh=M('ADD',hh,M('MULTIPLY',op,M('MULTIPLY',g.rng(big,.35,.65,.45,1.),.000042*peel)));hh=M('ADD',hh,M('MULTIPLY',sc,-.000018*scratches));hh=M('ADD',hh,M('MULTIPLY',spk,.00025*dust))
        film=M('MULTIPLY',g.rng(big,.42,.68),.022);band=M('MULTIPLY',g.rng(w2,.52,.72),.020*brush)
        r=M('ADD',M('ADD',rough,film),band);r=M('ADD',r,M('MULTIPLY',pr,.13*prints));r=M('ADD',r,M('MULTIPLY',sc,.16*scratches));r=M('ADD',r,M('MULTIPLY',du,.7))
        if not fine:r=src('Roughness');hh=0.;du=0.
        met=src('Metallic');old=src('Roughness');gold=met if hasattr(met,'is_output') else 0.
        c=src('Base Color')
        if deep!=1.:
            gm=g.N.new('ShaderNodeGamma');gm.inputs['Gamma'].default_value=deep;g.put(gm.inputs[0],c);c=g.mix(1. if gold==0. else M('SUBTRACT',1.,gold),c,g.mix(.75,gm.outputs[0],(*[x**(deep/1.45) for x in(.27,.0075,.005)],1)))
        c=g.mix(du,c,(.42,.38,.32,1));ic=None
        if wet or ks or snow:
            sv=g.N.new('ShaderNodeValue');sv.name=sv.label='H_雪量';sv.outputs[0].default_value=0 if ks else snow
            if ks:
                for f in range(int(ks[0][0]),int(ks[-1][0])+1,2):sv.outputs[0].default_value=lerp(ks,f);sv.outputs[0].keyframe_insert('default_value',frame=f)
            top=g.rng(up,.25,.75)
            def grains(scale,share,rmin,rmax,off):
                v=g.N.new('ShaderNodeTexVoronoi');v.inputs['Scale'].default_value=scale;q=g.n('VectorMath',0,{0:ob,1:g.n('VectorMath',0,{0:g.n('TexNoise',1,{'Vector':ob,'Scale':scale*2.2}),1:(.0016,)*3},operation='MULTIPLY')},operation='ADD');g.L.new(g.scale(q,1.,off),v.inputs['Vector'])
                a=g.n('SeparateColor',0,{0:v.outputs['Color']});bb=g.n('SeparateColor',1,{0:v.outputs['Color']});cc=g.n('SeparateColor',2,{0:v.outputs['Color']})
                return v.outputs['Distance'],M('GREATER_THAN',a,1-share),M('MULTIPLY_ADD',bb,rmax-rmin,rmin),cc
            def dome(d,r_):return M('SQRT',M('MAXIMUM',M('SUBTRACT',1.,M('POWER',M('DIVIDE',d,M('MAXIMUM',r_,.001)),2.)),0.))
            S_=sv.outputs[0];cl=g.rng(g.noise(ob,6,3,.6),.40,.62,.25,1.)
            d1,on1,r1,k1=grains(170,.42,.20,.46,(.3,.1,.7));d2,on2,r2,k2=grains(75,.20,.14,.36,(1.3,2.1,.4))
            alive=M('MULTIPLY',g.rng(M('SUBTRACT',S_,M('MULTIPLY',k1,.75)),0.,.25),M('MULTIPLY',M('MULTIPLY',on1,top),cl));hs=dome(d1,M('MULTIPLY',r1,M('ADD',.35,M('MULTIPLY',alive,.65))));hs=M('MULTIPLY',hs,M('GREATER_THAN',alive,.02))
            dw=M('MULTIPLY',dome(d2,r2),M('MULTIPLY',M('MULTIPLY',on2,M('GREATER_THAN',M('MULTIPLY',top,cl),.35)),wet));dw2=M('MULTIPLY',dome(d1,M('MULTIPLY',r1,.62)),M('MULTIPLY',M('MULTIPLY',on1,M('GREATER_THAN',M('MULTIPLY',top,cl),.35)),wet))
            ww=M('MAXIMUM',dw,dw2);ic=g.rng(hs,.08,.45);wm=M('GREATER_THAN',ww,.02)
            hh=M('ADD',hh,M('ADD',M('MULTIPLY',ww,.0009),M('MULTIPLY',hs,M('ADD',.0012,M('MULTIPLY',g.noise(ob,1500,2,.6),.0006)))))
            r=M('ADD',M('MULTIPLY',r,M('SUBTRACT',1.,M('MULTIPLY',wm,.8))),M('MULTIPLY',ic,.42));c=g.mix(M('MULTIPLY',ic,.80),c,(.74,.79,.84,1))
        def bl(a,bb):
            if gold==0.:return a
            k=g.N.new('ShaderNodeMix');g.put(k.inputs[0],gold);g.put(k.inputs[2],a);g.put(k.inputs[3],bb);return k.outputs[0]
        if not fine:
            cr=src('Coat Roughness');cw=src('Coat Weight');g.put(P['Roughness'],r)
            if ic is not None:
                g.put(P['Coat Roughness'],M('ADD',M('MULTIPLY',cr,M('SUBTRACT',1.,M('MULTIPLY',wm,.8))),M('MULTIPLY',ic,.42)));g.put(P['Coat Weight'],M('MULTIPLY',cw,M('SUBTRACT',1.,M('MULTIPLY',ic,.85))))
                for k in('Normal','Coat Normal'):g.put(P[k],g.bump(hh,1.,1.,src(k) if P[k].is_linked else None))
            g.put(P['Base Color'],c);continue
        g.put(P['Roughness'],bl(r,old));cw=src('Coat Weight');g.put(P['Coat Weight'],bl(M('SUBTRACT',1.,M('MULTIPLY',ic,.85)) if ic is not None else 1.,cw));g.put(P['Coat Roughness'],bl(r,.12));P['Coat IOR'].default_value=1.58;g.put(P['Base Color'],c)

        for x in g.N:
            if x.type=='BUMP':x.inputs['Strength'].default_value*=.16
        old_n=src('Normal') if P['Normal'].is_linked else None;g.put(P['Coat Normal'],g.bump(hh,1.,1.));hw=M('ADD',M('MULTIPLY',w1,.00085*brush),M('MULTIPLY',w3,.0022*brush))
        g.put(P['Normal'],g.bump(hw if ic is None else hh,1.,1.,old_n))
    return D.materials.get('大漆_朱红')

class _G:
    def __init__(s):s.V=[];s.F=[];s.I=[]
    def add(s,V,F,i):b=len(s.V);s.V+=[tuple(v) for v in V];s.F+=[tuple(b+k for k in f) for f in F];s.I+=[i]*len(F)
    def sweep(s,pts,rad,n=32,i=0,cap=True,fn=None,flat=None):
        P=[Vector(p) for p in pts];V=[];up=None;m=len(P)
        for a in range(m):
            t=(P[min(a+1,m-1)]-P[max(a-1,0)]).normalized()
            if up is None:up=t.orthogonal().normalized()
            up=(up-t*up.dot(t)).normalized();q=t.cross(up)
            for k in range(n):
                th=2*PI*k/n;r=(rad[a] if hasattr(rad,'__len__') else rad);r=r+(fn(a,th,P[a]) if fn else 0);V.append(P[a]+(up*math.cos(th)*r+q*math.sin(th)*r*(flat[a] if flat else 1)))
        F=[(a*n+k,a*n+(k+1)%n,(a+1)*n+(k+1)%n,(a+1)*n+k) for a in range(m-1) for k in range(n)]
        if cap:F+=[tuple(range(n))[::-1],tuple((m-1)*n+k for k in range(n))]
        s.add(V,F,i)
    def lathe(s,prof,n,i,M=Matrix()):
        V=[M@Vector((r*math.cos(2*PI*k/n),r*math.sin(2*PI*k/n),z)) for r,z in prof for k in range(n)];s.add(V,[(a*n+k,a*n+(k+1)%n,(a+1)*n+(k+1)%n,(a+1)*n+k) for a in range(len(prof)-1) for k in range(n)],i)
    def done(s,name,mats):
        me=D.meshes.new(name);me.from_pydata(s.V,[],s.F)
        for m in mats:me.materials.append(m)
        me.polygons.foreach_set('material_index',s.I);me.polygons.foreach_set('use_smooth',[len(f)<9 for f in s.F]);me.update();return me
def _ebony():
    m,g,P=_new('黑檀')
    if not g:return m
    ob=g.n('TexCoord','Object');st=g.scale(ob,(1,1,.045));a=g.noise(st,230,6,.6);b=g.noise(g.scale(ob,(1,1,.10)),60,4,.6,.6);po=g.rng(g.noise(g.scale(ob,(1,1,.022)),620,2,.5),.62,.72)
    c=g.mix(g.rng(b,.35,.75),(.0065,.0050,.0045,1),(.036,.020,.012,1));c=g.mix(g.math('MULTIPLY',g.rng(a,.5,.8),.45),c,(.060,.036,.022,1));c=g.mix(g.math('MULTIPLY',po,.7),c,(.003,.002,.002,1));g.put(P['Base Color'],c)
    pr=g.math('MULTIPLY',g.tex('H_print',g.scale(ob,5.),True),g.rng(g.noise(ob,14,2),.4,.65));sc=g.rng(g.tex('H_scr_a',g.scale(ob,5.5),True),.12,.6)
    r=g.math('ADD',.17,g.math('MULTIPLY',pr,.16));r=g.math('ADD',r,g.math('MULTIPLY',sc,.22));r=g.math('ADD',r,g.math('MULTIPLY',po,.2));g.put(P['Roughness'],r);h=g.math('SUBTRACT',g.math('MULTIPLY',a,.12),g.math('ADD',po,g.math('MULTIPLY',sc,.5)));g.put(P['Normal'],g.bump(h,.22,.0004))
    P['Coat Weight'].default_value=.35;g.put(P['Coat Roughness'],g.math('ADD',.07,g.math('MULTIPLY',pr,.18)));return m
def _silver():
    m,g,P=_new('旧银')
    if not g:return m
    ob=g.n('TexCoord','Object');ao=g.N.new('ShaderNodeAmbientOcclusion');ao.samples=4;ao.inputs['Distance'].default_value=.0025;t=g.math('ADD',g.rng(ao.outputs['AO'],.85,.35),g.rng(g.noise(ob,170,5,.7),.56,.74,0,.55),None,True)
    c=g.mix(t,(.80,.76,.69,1),(.075,.058,.045,1));g.put(P['Base Color'],c);P['Metallic'].default_value=1;sc=g.rng(g.tex('H_scr_a',g.scale(ob,(11,11,11)),True),.08,.5);sb=g.rng(g.tex('H_scr_b',g.scale(ob,(9,9,9),(.3,.3,.1),(1.57,0,0)),True),.08,.5)
    r=g.math('ADD',.16,g.math('MULTIPLY',t,.36));r=g.math('ADD',r,g.math('MULTIPLY',g.math('ADD',sc,sb),.18));r=g.math('ADD',r,g.math('MULTIPLY',g.noise(ob,60,3),.10));g.put(P['Roughness'],r);g.put(P['Normal'],g.bump(g.math('ADD',g.math('MULTIPLY',g.math('ADD',sc,sb),-.6),g.math('MULTIPLY',g.noise(ob,85,3),.8)),.28,.0005));return m
def _rubber():
    m,g,P=_new('橡皮')
    if not g:return m
    ob=g.n('TexCoord','Object');n=g.noise(ob,260,5,.7);g.put(P['Base Color'],g.mix(g.rng(n,.45,.75),(.014,.013,.012,1),(.07,.062,.055,1)));P['Roughness'].default_value=.72;g.put(P['Normal'],g.bump(n,.4,.0006));return m
def _cane_me():
    if 'HERO_拐杖' in D.meshes:return D.meshes['HERO_拐杖']
    g=_G();r=.044;H_=.90;sn=random.Random(7);bend=lambda z:Vector((.0016*math.sin(z*5.1),.0012*math.sin(z*3.7+1),z));zs=[.030+(H_-r-.052-.030)*i/90 for i in range(91)]
    wob=lambda a,th,p:.00016*noise.noise((p.x*60+math.cos(th),p.y*60+math.sin(th),p.z*22))+.00008*noise.noise((math.cos(th)*3,math.sin(th)*3,p.z*90))
    g.sweep([bend(z) for z in zs],[.0086+.0030*((z-.03)/.8)**.8 for z in zs],40,0,True,wob)
    b0=bend(H_-r);arc=[b0+Vector((0,0,-.030)),b0+Vector((0,0,-.015))]+[b0+Vector((-r+r*math.cos(a),0,r*math.sin(a))) for a in [PI*1.08*i/44 for i in range(45)]];e=arc[-1];d=(arc[-1]-arc[-2]).normalized();arc+=[e+d*.010,e+d*.020]
    g.sweep(arc,[.0121+.0011*math.sin(PI*min(1,i/30)) for i in range(len(arc))],40,0,True,lambda a,th,p:.0002*noise.noise((p.x*50,p.y*50,p.z*50)))

    def ring(M,prof,sd):
        n=64;V=[];
        for rr,z in prof:
            for k in range(n):
                th=2*PI*k/n;dd=.00030*noise.noise((math.cos(th)*2.1+sd,math.sin(th)*2.1,z*160));dd-=.00045*math.exp(-((th-2.2)/.25)**2-((z-.004)/.004)**2);V.append(M@Vector(((rr+dd)*math.cos(th),(rr+dd)*math.sin(th),z)))
        g.add(V,[(a*n+k,a*n+(k+1)%n,(a+1)*n+(k+1)%n,(a+1)*n+k) for a in range(len(prof)-1) for k in range(n)],1)
    R=.0129;pf=[(.0112,-.0205),(R-.0002,-.0203),(R+.0004,-.0196),(R+.0004,-.0180),(R-.0002,-.0174),(R-.0002,-.0166),(R+.0004,-.0160),(R+.0004,-.0146),(R-.0001,-.0140)]+[(R+.0001*math.sin(i*1.3),-.0140+.0245*i/12) for i in range(1,13)]+[(R-.0001,.0106),(R+.0004,.0112),(R+.0004,.0126),(R-.0002,.0132),(R-.0002,.0140),(R+.0004,.0146),(R+.0004,.0162),(R-.0002,.0169),(.0112,.0171)]
    ring(Matrix.Translation(bend(H_-r-.041)),pf,1.)
    M=Matrix.Translation(arc[-1])@d.to_track_quat('Z','Y').to_matrix().to_4x4();ring(M,[(.0115,-.0085),(.0128,-.0083),(.0131,-.0076),(.0131,-.0062),(.0127,-.0056),(.0128,.0000),(.0126,.0022),(.0116,.0040),(.0092,.0053),(.0055,.0060),(.0001,.0062)],5.)

    rb=[(.0001,.0004),(.0098,0),(.0118,.0010),(.0126,.0035),(.0126,.0085),(.0121,.0092),(.0121,.0104),(.0125,.0111),(.0125,.0150),(.0120,.0157),(.0120,.0169),(.0123,.0176),(.0116,.0300),(.0108,.0330),(.0085,.0335)];b=len(g.V);g.lathe(rb,40,2)
    for k in range(b,len(g.V)):
        x,y,z=g.V[k]
        if z<.004:g.V[k]=(x,y,z+max(0,x)*.12*(1-z/.004))
    return g.done('HERO_拐杖',[_ebony(),_silver(),_rubber()])
def ebony_cane(loc,lean=.05,toward=(0,1),rot_z=0):
    """render script"""
    t=Vector((*toward,0)).normalized();Z=Vector((0,0,1));o=_link('HERO_拐杖',_cane_me(),loc);o.rotation_mode='QUATERNION';o.rotation_quaternion=Quaternion(Z.cross(t),lean)@Quaternion(Z,rot_z);o['t']=tuple(t);o['lean']=lean;return o

def _plastic(name,col,rough,sss=0.,trans=0.,yellow=.25):
    m,g,P=_new(name)
    if not g:return m
    ob=g.n('TexCoord','Object');n=g.noise(ob,140,5,.65);c=g.mix(g.rng(n,.45,.8,0,yellow),(*col,1),(col[0]*.62,col[1]*.50,col[2]*.32,1))
    ao=g.N.new('ShaderNodeAmbientOcclusion');ao.samples=4;ao.inputs['Distance'].default_value=.0016;c=g.mix(g.rng(ao.outputs['AO'],.75,.25,0,.8),c,(.05,.032,.018,1));g.put(P['Base Color'],c)
    sc=g.rng(g.tex('H_scr_a',g.scale(ob,14.),True),.1,.6);pr=g.tex('H_print',g.scale(ob,11.),True);r=g.math('ADD',rough,g.math('ADD',g.math('MULTIPLY',sc,.18),g.math('MULTIPLY',pr,.16)));g.put(P['Roughness'],r);g.put(P['Normal'],g.bump(g.math('SUBTRACT',g.noise(ob,900,2),g.math('MULTIPLY',sc,.8)),.10,.0002))
    P['Subsurface Weight'].default_value=sss;P['Subsurface Radius'].default_value=(1,.45,.25);P['Subsurface Scale'].default_value=.003;P['Transmission Weight'].default_value=trans;P['IOR'].default_value=1.46;return m
def _aid_me():
    if 'HERO_助听器' in D.meshes:return D.meshes['HERO_助听器']
    g=_G()

    def spine(t):a=-1.95+2.55*t;R=.0205;return Vector((R*math.cos(a),R*1.12*math.sin(a),0))
    m=72;n=48;V=[];g0=(.175,.62)
    for i in range(m+1):
        t=i/m;p=spine(t);d=(spine(min(1,t+.01))-spine(max(0,t-.01))).normalized();nn=Vector((d.y,-d.x,0));e=(1-abs(2*t-1)**5)**.42 if 0<t<1 else 0.;w=(.0066-.0021*t)*e;h=(.0041-.0008*t)*e
        gr=max(math.exp(-((t-g0[0])/.006)**2),0);w-=.00035*gr;h-=.00035*gr
        for k in range(n):
            th=2*PI*k/n;ct,st=math.cos(th),math.sin(th);x=math.copysign(abs(ct)**.80,ct)*w;z=math.copysign(abs(st)**.80,st)*h;se=1-.05*math.exp(-(st/.05)**2) if .19<t<.97 else 1.;V.append(p+nn*x*se+Vector((0,0,z)))
    g.add(V,[(a*n+k,a*n+(k+1)%n,(a+1)*n+(k+1)%n,(a+1)*n+k) for a in range(m) for k in range(n)],0)
    def side(t,out=1.):p=spine(t);d=(spine(t+.01)-spine(t-.01)).normalized();nn=Vector((d.y,-d.x,0));return p,d,nn,.0066-.0021*t

    p,d,nn,w=side(.47);M=Matrix.Translation(p+nn*(w-.0012))@Matrix((d,Vector((0,0,1)),nn)).transposed().to_4x4();g.lathe([(.0001,.0021),(.0014,.0020),(.0019,.0017),(.0020,.0012),(.0020,0)],28,1,M)
    for t in(.70,.76):
        p,d,nn,w=side(t);M=Matrix.Translation(p+nn*(w-.00015));g.sweep([M@(Vector((0,0,z))) for z in(-.0017,-.0009,0,.0009,.0017)],[.00016,.00030,.00032,.00030,.00016],10,2)

    a=spine(.985);d=(spine(1)-spine(.96)).normalized();hk=[a-d*.001,a+d*.003]
    c=a+d*.003;q=d.copy()
    for i in range(14):q=(q@Matrix.Rotation(.105,2) if 0 else Matrix.Rotation(.105,3,'Z')@q);c=c+q*.0011;hk.append(c.copy())
    g.sweep(hk,[.0024-.0009*i/(len(hk)-1) for i in range(len(hk))],24,3);
    tb=[hk[-1]-q*.002];c=hk[-1].copy()
    for i in range(30):q=Matrix.Rotation(.050+.035*math.sin(i*.21),3,'Z')@q;c=c+q*.00125+Vector((0,0,-.00006*i*(i<18)));tb.append(c.copy())
    lo=-.0036;tb=[Vector((p.x,p.y,max(p.z,lo+.0011))) for p in tb];g.sweep(tb,.00108,18,4);g.sweep(tb,.0006,10,5)

    E=tb[-1];n=40;V=[];F=[];mm=30
    for i in range(mm+1):
        ph=PI*i/mm
        for k in range(n):
            th=2*PI*k/n;v=Vector((math.sin(ph)*math.cos(th),math.sin(ph)*math.sin(th),math.cos(ph)));R=.0078*(1+.34*noise.noise(v*1.35+Vector((3,1,2)))+.10*noise.noise(v*3.1));y=v*R;y.z*=.62
            lob=max(0,v.dot(Vector((.86,-.45,.18)).normalized()))**7;y+=Vector((.86,-.45,.10))*lob*.0080;V.append(E+q*.0058+y)
    g.add(V,[(a*n+k,a*n+(k+1)%n,(a+1)*n+(k+1)%n,(a+1)*n+k) for a in range(mm) for k in range(n)],6)
    zm=min(v[2] for v in g.V);g.V=[(x,y,z-zm if z-zm>0 else 0) for x,y,z in g.V]
    hole=_plastic('深缝',(.01,.008,.007),.7);return g.done('HERO_助听器',[_plastic('米色塑料',(.60,.41,.27),.24,.12),_plastic('旋钮',(.33,.21,.13),.35),hole,_plastic('耳钩',(.93,.86,.70),.06,0,.92,.12),_plastic('导管',(.95,.87,.66),.08,0,.90,.3),hole if 0 else _plastic('管芯',(.95,.93,.85),.05,0,.95,0.),_plastic('耳模',(.86,.60,.47),.10,.35,.35,.2)])
def hearing_aid(loc,rot_z=0):
    o=_link('HERO_助听器',_aid_me(),loc);o.rotation_euler=(0,0,rot_z);return o
