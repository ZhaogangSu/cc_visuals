"""render script"""
import bpy,math,os,random
import numpy as np
from mathutils import Vector,Matrix,noise
import dress_cem21 as DC
D=bpy.data
def _unit(v):return v/(np.linalg.norm(v,axis=-1,keepdims=True)+1e-12)

def wreath(at=(-1.52,-.40,.05),yaw=-.10,seed=31,R=.225,r0=.062,sprigs=250):
    """render script"""
    old=D.objects['花圈_主'];D.objects.remove(old,do_unlink=True)
    q=np.random.default_rng(seed);NV=[];NF=[];NC=[];tips=[];acc=DC._Acc();n0=0
    for i in range(sprigs):
        a=2*math.pi*(i+q.uniform(-.5,.5))/sprigs*7%(2*math.pi);b=q.uniform(-2.1,2.1)
        ca,sa=math.cos(a),math.sin(a);rad=np.array((ca,0,sa));tan=np.array((-sa,0,ca));fr=np.array((0,-1.,0))
        nrm=rad*math.sin(b)+fr*math.cos(b);p0=rad*R+nrm*r0*q.uniform(.35,.8)-tan*.03
        dry=q.random()<.15;L=q.uniform(.085,.15)*(1.15 if dry else 1);d=_unit(tan+nrm*q.uniform(.25,.75)+q.normal(0,.16,3));bend=nrm*q.uniform(-.25,.10)+np.array((0,0,-.12))
        def stem(p0,d,L,k,lv):
            t=np.linspace(0,1,9)[:,None];P=p0+d*L*t+bend*L*t*t;V,F=DC._tube(P,np.linspace(.0017,.0007,9)*(1 if lv else .8),5);acc.add(V,F,1,.95 if dry else .72)
            m=int(L*k);u=np.sort(q.random(m));T=_unit(d+2*bend*u[:,None]);C=p0+d*L*u[:,None]+bend*L*(u**2)[:,None]
            e1=_unit(np.cross(T,(.31,.77,.55)));e2=np.cross(T,e1);ph=np.arange(m)*2.4+q.uniform(-.5,.5,m);side=e1*np.cos(ph)[:,None]+e2*np.sin(ph)[:,None]
            keep=q.random(m)>(.42 if dry else .04);D_=_unit(side*q.uniform(.75,1.05,m)[:,None]+T*q.uniform(.55,.95,m)[:,None]+q.normal(0,.10,(m,3)));ln=q.uniform(.016,.026,m)*(1-.45*u**4)*(.85 if dry else 1);w=.00062
            s=_unit(np.cross(D_,T));up=np.cross(s,D_);tip=C+D_*ln[:,None]+T*(.16*ln)[:,None]*(q.random(m)-.2)[:,None]
            mid=C+D_*(ln*.55)[:,None];V=np.stack([C+s*w*.6,C-s*w*.6,mid+s*w,mid-s*w,mid+up*w*.8,tip],1)[keep]
            F=np.array(((0,2,4),(0,4,1),(1,4,3),(2,5,4),(4,5,3),(0,1,3),(0,3,2),(2,3,5)));N_=len(V)
            c=(.80+.16*q.random(N_)) if dry else np.clip(.10+.32*q.random()+q.normal(0,.07,N_),0,.58);c=np.repeat(np.asarray(c)[:,None],6,1);c[:,:2]+=.06
            acc.add(V.reshape(-1,3),(F[None]+np.arange(N_)[:,None,None]*6).reshape(-1,3),0,np.clip(c,0,1).ravel());tips.append(np.concatenate([tip[keep],mid[keep]]))
        stem(p0,d,L,1050,1)
        for s in(-1,1):
            if q.random()<.75:
                sd=_unit(np.cross(d,nrm))*s;stem(p0+d*L*q.uniform(.25,.5),_unit(d+sd*.9),L*q.uniform(.35,.6),1050,0)

    for i in range(6):
        a=(-2.35,-2.0,-1.05,-.72,1.1,2.4)[i];rad=np.array((math.cos(a),0,math.sin(a)));c=rad*(R+q.uniform(-.02,.02))+np.array((0,-r0-.012,0));ax=_unit(np.array((q.normal(0,.6),-1,q.normal(0,.6))));Q=DC._frame(ax);H=q.uniform(.045,.06)
        for k in range(74):
            v=k/73;th=k*2.39996;rr=.021*math.sin(math.pi*min(.97,.22+.75*v))**.8;op=1.15-.75*v;w=.0075*(1-.55*v)
            o=np.array((math.cos(th),math.sin(th),0));tn=np.array((-math.sin(th),math.cos(th),0));z=np.array((0,0,1.));b_=z*(H*(v-.4))+o*rr*.3;t_=b_+(o*op+z*.55)*rr*.95
            V=np.array([b_-tn*w*.4,b_+tn*w*.4,t_-tn*w-z*.002,t_+tn*w-z*.002,t_+o*.003+z*.001,b_+tn*0-z*.003,t_-z*.0035]);F=np.array(((0,1,3),(0,3,2),(2,3,4),(5,2,6),(5,6,3),(2,4,6),(3,6,4)))
            acc.add(V@Q.T+c,F,2,.35+.4*v+.15*q.random())

    for P in(((-.20,.045,.17),(-.255,.05,-.50)),((.20,.045,.17),(.255,.05,-.50)),((0,.05,.22),(0,.36,-.47)),((-.215,.045,.02),(.215,.045,.02))):
        V,F=DC._tube(np.linspace(P[0],P[1],12)+q.normal(0,.0012,(12,3)),.0032,7);acc.add(V,F,3,.2)

    def band(P,W,nrm,fold,ph):
        P=np.asarray(P,float);n=len(P);T=_unit(np.gradient(P,axis=0));S_=_unit(np.cross(T,nrm));U=np.linspace(-1,1,11);t=np.linspace(0,1,n)[:,None]
        Nn=np.cross(S_,T);off=fold*(np.sin(U*4.4+ph+t*5)*.6+np.sin(U*9+ph*2-t*3)*.25)*(1-.4*np.abs(np.sin(t*math.pi)));V=P[:,None]+S_[:,None]*(U[None,:,None]*W/2*(.42+.58*np.sin(np.clip(t*3.1,0,math.pi/2)))[:,:,None])+Nn[:,None]*off[:,:,None]
        acc.add(V.reshape(-1,3),DC._quads(11,n),4,(.25+.5*np.abs(U)[None]**6+0*t).ravel())
    c=np.array((.02,-r0-.030,-R-.005));th=np.linspace(0,1,34)
    for s,h_ in((-1,1.),(1,.86)):
        A=th*2*math.pi;P=c+np.stack([s*(.062*h_*(1-np.cos(A))),-.012-.024*np.sin(A)*1.,.030*np.sin(A)*h_+.022*(1-np.cos(A))*(.5 if s>0 else .2)],1);band(P,.050,np.array((0,-.35,.94)),.0035,1.+s)
        P=c+np.stack([s*(.018+.055*th+.012*np.sin(th*7)),-.010-.016*np.sin(th*6+s),-.205*th*h_+.0*th],1);band(P,.046,np.array((s*.15,-1.,.1)),.0048,2.+s)
    A=np.linspace(0,2*math.pi,18);band(c+np.stack([.004*np.sin(A),-.018-.017*np.cos(A),.019*np.sin(A)],1),.030,np.array((1.,0,0)),.002,0)
    fir=DC._tinted('冷杉针',[(0,(.010,.026,.013)),(.35,(.020,.050,.020)),(.60,(.052,.072,.026)),(.80,(.150,.078,.028)),(1,(.23,.125,.048))],.42,trans=.10,Specular_IOR_Level=.45)
    twig=DC._tinted('冷杉枝皮',[(0,(.04,.028,.018)),(1,(.13,.080,.045))],.8,bump=(700,.0004));cone=DC._tinted('松果鳞',[(0,(.035,.019,.010)),(1,(.17,.098,.052))],.7,bump=(900,.0004))
    wire=DC._tinted('花圈铁丝',[(0,(.018,.045,.026)),(1,(.10,.045,.02))],.5,bump=(500,.0004));rib=DC._tinted('花圈绒带',[(0,(.10,.004,.007)),(.5,(.155,.007,.010)),(1,(.23,.03,.03))],.72,trans=.05,bump=(1500,.00025),Sheen_Weight=.55)
    o=acc.ob('花圈_主',[fir,twig,cone,wire,rib]);o.location=(at[0],at[1],at[2]+.505);o.rotation_euler=(math.radians(-13),0,yaw);bpy.context.view_layer.update()

    T=np.concatenate(tips);T=T[q.random(len(T))<.22];g=np.array([noise.noise(Vector(p)*7) for p in T]);T=T[(g>-.12)&((T[:,2]>-.05)|(q.random(len(T))<.35))];f=DC._grains('花圈_霜',T,q.uniform(.0004,.0013,len(T)),q);f.parent=o
    return o

def rig_wear(seed=5,grains=True):
    """render script"""
    m=D.materials['不锈钢'];nt=m.node_tree;N=nt.nodes;L=nt.links;b=next(x for x in N if x.type=='BSDF_PRINCIPLED');tc=N.new('ShaderNodeTexCoord')
    def nz(sc,det=5,st=None):
        n=N.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value=sc;n.inputs['Detail'].default_value=det;v=tc.outputs['Object']
        if st:mp=N.new('ShaderNodeMapping');mp.inputs['Scale'].default_value=st;L.new(v,mp.inputs[0]);v=mp.outputs[0]
        L.new(v,n.inputs['Vector']);return n.outputs[0]
    def rg(x,a,b_,c=0,d=1):
        r=N.new('ShaderNodeMapRange');r.interpolation_type='SMOOTHSTEP';L.new(x,r.inputs[0])
        for i,v in enumerate((a,b_,c,d)):r.inputs[i+1].default_value=v
        return r.outputs[0]
    def mt(op,a,c):
        r=N.new('ShaderNodeMath');r.operation=op
        for i,v in enumerate((a,c)):
            if hasattr(v,'links'):L.new(v,r.inputs[i])
            else:r.inputs[i].default_value=v
        return r.outputs[0]
    def mx(f,a,c):
        r=N.new('ShaderNodeMix');r.data_type='RGBA';L.new(f,r.inputs[0])
        for i,v in((6,a),(7,c)):
            if hasattr(v,'links'):L.new(v,r.inputs[i])
            else:r.inputs[i].default_value=(*v,1)
        return r.outputs[2]
    geo=N.new('ShaderNodeNewGeometry');sp=N.new('ShaderNodeSeparateXYZ');L.new(geo.outputs['Normal'],sp.inputs[0])
    scr=rg(nz(60,2,(1,.05,1)),.56,.70);scr2=rg(nz(75,2,(.06,1,1)),.58,.70);sc=mt('MAXIMUM',scr,scr2)
    mud=mt('MULTIPLY',rg(nz(21,7),.55,.64),rg(nz(3.5,2),.40,.62));spot=rg(nz(95,2),.70,.74);mud=mt('MAXIMUM',mud,spot)
    fro=mt('MULTIPLY',rg(sp.outputs[2],.25,.85),rg(nz(34,8),.42,.60))
    c=mx(rg(nz(8,6),.35,.7),(.155,.155,.152),(.27,.265,.255));c=mx(sc,c,(.42,.42,.41));c=mx(mud,c,(.055,.036,.022));c=mx(fro,c,(.62,.67,.74));L.new(c,b.inputs['Base Color'])
    r=mt('ADD',mt('MULTIPLY',nz(8,6),.34),.20);r=mt('ADD',r,mt('MULTIPLY',mud,.5));r=mt('MINIMUM',mt('ADD',r,mt('MULTIPLY',fro,.45)),.95);L.new(r,b.inputs['Roughness']);L.new(mt('SUBTRACT',1.,mt('MAXIMUM',mud,fro)),b.inputs['Metallic'])
    bp=N.new('ShaderNodeBump');bp.inputs['Distance'].default_value=.0012;L.new(mt('ADD',mt('MULTIPLY',mud,.9),mt('MULTIPLY',fro,.6)),bp.inputs['Height']);L.new(bp.outputs[0],b.inputs['Normal'])
    m2=D.materials['尼龙带'];b2=next(x for x in m2.node_tree.nodes if x.type=='BSDF_PRINCIPLED')
    if not b2.inputs['Base Color'].is_linked:b2.inputs['Base Color'].default_value=(.045,.044,.040,1)
    if grains:
        q=np.random.default_rng(seed)
        for nm,mm,n,R0,R1,zmin in(('架_泥粒','泥土',420,.0009,.0042,-.2),('架_霜粒','雪',2600,.0005,.0016,.55)):
            P=[]
            for on in('架_管','架_套管','架_角箱'):
                o=D.objects[on];me=o.data;M=o.matrix_world;F=[(p.area,p.index) for p in me.polygons];A=np.array([a for a,_ in F]);pk=q.choice(len(F),int(n*(.6 if on=='架_管' else .2)*3),p=A/A.sum())
                for k in pk:
                    f=me.polygons[k];nn=(M.to_3x3()@f.normal).normalized()
                    if nn.z<zmin:continue
                    w=q.dirichlet(np.ones(len(f.vertices)));p=sum((me.vertices[v].co*float(x) for v,x in zip(f.vertices,w)),Vector());p=M@p
                    if noise.noise(p*(5 if mm=='泥土' else 11)+Vector((seed,2,0)))>.02:P.append(p[:])
            if P:P=np.array(P);DC._grains(nm,P,R0+(R1-R0)*q.random(len(P))**2.5,q,D.materials[mm])

def polish():
    """render script"""
    nt=D.materials['主碑面'].node_tree;ns=nt.nodes;K=nt.links;b=ns['Principled BSDF']
    tc=ns.new('ShaderNodeTexCoord');sx=ns.new('ShaderNodeSeparateXYZ');K.new(tc.outputs['Object'],sx.inputs[0])
    g=ns.new('ShaderNodeMath');g.operation='GREATER_THAN';g.inputs[1].default_value=0;K.new(sx.outputs[0],g.inputs[0])
    k=ns.new('ShaderNodeMath');k.operation='MULTIPLY';K.new(g.outputs[0],k.inputs[0]);K.new(ns['Separate Color.001'].outputs[1],k.inputs[1])
    nz=ns.new('ShaderNodeTexNoise');nz.inputs['Scale'].default_value=420;nz.inputs['Detail'].default_value=3;K.new(tc.outputs['Object'],nz.inputs['Vector'])
    cr=ns.new('ShaderNodeMapRange')
    for i,v in((1,.35),(2,.68),(3,.024),(4,.072)):cr.inputs[i].default_value=v
    K.new(nz.outputs[0],cr.inputs[0])
    def mix(sock,val,link=None):
        src=sock.links[0].from_socket;m=ns.new('ShaderNodeMix');m.data_type='RGBA';K.new(k.outputs[0],m.inputs[0]);K.new(src,m.inputs[6]);m.inputs[7].default_value=val
        if link:K.new(link,m.inputs[7])
        K.new(m.outputs[2],sock)
    mix(b.inputs['Base Color'],(0,0,0,1),cr.outputs[0]);mix(b.inputs['Roughness'],(.045,.045,.045,1));mix(ns['Bump'].inputs['Height'],(0,0,0,1))
    c=ns.new('ShaderNodeMath');c.operation='MULTIPLY';c.inputs[1].default_value=1.;K.new(k.outputs[0],c.inputs[0]);K.new(c.outputs[0],b.inputs['Coat Weight']);b.inputs['Coat Roughness'].default_value=.02
    e=ns.new('ShaderNodeMath');e.operation='MULTIPLY_ADD';e.inputs[1].default_value=.17;e.inputs[2].default_value=1.5;K.new(k.outputs[0],e.inputs[0]);K.new(e.outputs[0],b.inputs['Coat IOR'])

def flame(frames,hit=None,seed=3):
    """render script"""
    o=D.objects['红烛_主'];bpy.context.view_layer.update();bb=[o.matrix_world@Vector(c) for c in o.bound_box];x=sum(p.x for p in bb)/8;y=sum(p.y for p in bb)/8;zt=max(p.z for p in bb)
    n=14;V=[];th=np.arange(12)/12*2*math.pi
    for j in range(n):
        t=j/(n-1);r=.0052*math.sin(math.pi*t**.62)**.9*(1-.25*t)+.00005;V+=[(r*math.cos(a),r*math.sin(a),.030*t) for a in th]
    m=D.materials.new('烛火');m.use_nodes=True;nt=m.node_tree;nt.nodes.clear();e=nt.nodes.new('ShaderNodeEmission');e.inputs['Color'].default_value=(1,.42,.10,1);e.inputs['Strength'].default_value=14;out=nt.nodes.new('ShaderNodeOutputMaterial');nt.links.new(e.outputs[0],out.inputs['Surface'])
    f=DC._ob('烛火',V,DC._quads(12,n,True),[m]);f.location=(x,y,zt-.012);f.visible_shadow=False
    l=D.lights.new('烛光','POINT');l.color=(1,.40,.11);l.shadow_soft_size=.008;L=D.objects.new('烛光',l);bpy.context.scene.collection.objects.link(L);L.location=(x,y,zt+.012)
    for k in range(1,frames+1):
        t=k/30;w=.10*noise.noise((t*1.9,seed,0))+.05*noise.noise((t*5.1,seed,4));s=1+.16*noise.noise((t*3.3,seed,9))
        if hit and k>=hit:u=(k-hit)/30;w+=.75*math.exp(-u*3.4)*math.sin(u*21);s*=1-.55*math.exp(-u*5)*abs(math.cos(u*13))
        f.rotation_euler=(w*.5,w,0);f.scale=(1,1,s);l.energy=.10*s*s
        f.keyframe_insert('rotation_euler',frame=k);f.keyframe_insert('scale',frame=k);l.keyframe_insert('energy',frame=k)
    return f

def roses(n=6,seed=15,ys=(-1.0,-.02)):
    """render script"""
    r=random.Random(seed);cof=D.objects['COFFIN'];bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get();lid=D.objects['寿板_盖'].evaluated_get(dg);ML=cof.matrix_world.inverted()@lid.matrix_world;M=ML.inverted();dn=(M.to_3x3()@Vector((0,0,-1))).normalized()
    xs=np.arange(-.42,.421,.01);yy=np.arange(-1.12,1.05,.01);G=np.full((len(yy),len(xs)),-9.)
    for j,y in enumerate(yy):
        for i,x in enumerate(xs):
            h=lid.ray_cast(M@Vector((x,y,2)),dn)
            if h[0]:G[j,i]=(ML@h[1]).z
    ix=lambda x:np.clip(np.rint((np.asarray(x)+.42)/.01).astype(int),0,len(xs)-1);iy=lambda y:np.clip(np.rint((np.asarray(y)+1.12)/.01).astype(int),0,len(yy)-1);at=lambda x,y:float(G[iy(y),ix(x)])
    with bpy.data.libraries.load(os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../sets/roses21.blend'),link=False) as (a,b):b.collections=['HERO_rose_single','HERO_petals']
    cs,cp=b.collections;S=bpy.context.scene;S.collection.children.link(cs);S.collection.children.link(cp);bpy.context.view_layer.update();top=G.copy()
    for k,w in enumerate(('FULL','OPENING','HALF','SHORT','BUD','WILTED')[:n]):
        o=next(o for o in cs.all_objects if o.name.split('.')[0]=='ROSE_SINGLE_'+w);W=o.matrix_world.inverted();P=[]
        for c in o.children_recursive:
            if c.type=='MESH':
                v=np.empty(len(c.data.vertices)*3);c.data.vertices.foreach_get('co',v);m=np.array(W@c.matrix_world);P.append(v.reshape(-1,3)@m[:3,:3].T+m[:3,3])
        P=np.concatenate(P);L=float(P[:,1].max());Q=P[::3];best=None
        for i in range(260):
            hy=ys[0]+(ys[1]-ys[0])*(k+r.uniform(-.25,1.05))/n;hx=r.uniform(-.17,.17);a=math.pi+r.gauss(0,.42);d=np.array((-math.sin(a),math.cos(a)));t=np.array((hx,hy))-d*L
            if abs(t[0])>.27 or t[1]>.95:continue
            pt=math.atan2(at(hx,hy)-at(t[0],t[1]),L);R=np.array(Matrix.Rotation(a,3,'Z')@Matrix.Rotation(pt,3,'X')@Matrix.Rotation(r.uniform(-.3,.3) if i%2 else 0,3,'Y'));V=Q@R.T;V[:,:2]+=t
            g=G[iy(V[:,1]),ix(V[:,0])]
            if g.min()<0:continue
            up=float((top[iy(V[:,1]),ix(V[:,0])]-V[:,2]).max());gap=up-float((g-V[:,2]).max());sc=gap+.12*abs(hx-(-.10,.08,-.03,.14,-.13,.04)[k%6])
            if best is None or sc<best[0]:best=(sc,up+.0004,R,t,V,gap,hx,hy)
        sc,z,R,t,V,gap,hx,hy=best;m=Matrix(R.tolist()).to_4x4();m.translation=(t[0],t[1],z);o.parent=cof;o.matrix_parent_inverse=Matrix();o.matrix_basis=m
        V[:,2]+=z;np.maximum.at(top,(iy(V[:,1]),ix(V[:,0])),V[:,2]);print('玫瑰',o.name,'长 %.2f 花头 %.2f %.2f 架空 %.3f'%(L,hx,hy,gap))
    spot=[(-.38,-2.75),(-.30,-3.05),(-.52,-2.30)]
    for i,o in enumerate(sorted((o for o in cp.all_objects if o.type=='MESH'),key=lambda o:o.name)):
        o.matrix_parent_inverse=Matrix()
        if i<3:x,y=spot[i];o.matrix_basis=Matrix.Translation((x,y,float(DC.snow_z(x,y))+.001))@Matrix.Rotation(r.uniform(0,6),4,'Z')
        elif i<5:x,y=((.21,-.86),(-.20,-.55))[i-3];o.parent=cof;o.matrix_basis=Matrix.Translation((x,y,at(x,y)+.001))@Matrix.Rotation(-math.atan((at(x+.03,y)-at(x-.03,y))/.06),4,'Y')@Matrix.Rotation(r.uniform(0,6),4,'Z')
        else:o.hide_render=o.hide_viewport=True

def petal(name='花瓣'):
    """render script"""
    nu,nv=17,15;V=[];c=[]
    for j in range(nv):
        for i in range(nu):
            u=-1+2*i/(nu-1);v=j/(nv-1);w=.0172*math.sin(math.pi*min(1,.05+.80*v))**.80*(1+.10*v)
            ed=abs(u)**4*.0025*math.sin(v*19)+v**8*.0022*math.sin(u*11);V.append((u*w,.036*v-.018-.002*u*u*v,.0085*u*u*(.4+.6*v)+.0065*(v-.35)**2*4+ed));c.append(.45+.5*v)
    return DC._ob(name,V,DC._quads(nu,nv),[DC._rose_mats()[0]],col=c)
