"""render script"""
import bpy,bmesh,math,numpy as np
from nd import map_coordinates,g1,maximum_filter,gaussian_filter
import mats
D=bpy.data;O='/root/w/ext/crates/out/';A=np.load(O+'napa.npz');V0,F0,UV0=A['v'],A['f'],A['uv']*[1,-1]+[0,1];UN=np.load(O+'napa_unroll.npy');REL=UN[...,3]
RAD=.6597
def im(p,cs='sRGB'):
    i=D.images.load(O+p);i.pack();i.colorspace_settings.name=cs;return i
def materials():
    col,un=im('napa_col.jpg'),im('napa_unroll.jpg')
    def finish(g,c,uvv,leaf):
        n=g.noise(34,3,.65,.3);n2=g.noise(260,2,.65);big=g.noise(9,2,.55);r=g.rnd();hs=g.N('HueSaturation');g.L(c,hs.inputs['Color']);g.put(g.add(.488,g.mul(r,.022)),hs.inputs['Hue']);g.put(g.add(.78,g.mul(r,.22)),hs.inputs['Saturation']);g.put(g.add(.80,g.mul(g.M('FRACT',g.mul(r,7.7)),.24)),hs.inputs['Value']);q=hs.outputs[0]
        age=g.attr('age');sp=g.ramp(g.add(n,g.mul(age,.36),g.mul(r,.05)),.66,.84);q=g.mix(g.mul(g.ramp(g.add(big,g.mul(age,.55)),.50,.95),.75),q,g.mix(.55,q,(.52,.40,.10)));q=g.mix(g.mul(sp,.80),q,(.20,.115,.042));ed=g.ramp(age,.80,1.);q=g.mix(g.mul(ed,g.ramp(n,.38,.62)),q,(.10,.055,.022))
        dirt=g.ramp(g.noise(14,3,.7,.5),.60,.76,0,.40);q=g.mix(dirt,q,(.13,.10,.065))
        lum=g.N('RGBToBW');g.L(c,lum.inputs[0]);h=g.add(g.mul(lum.outputs[0],1.1),g.mul(n2,.12));nm=g.bump(h,.0011 if leaf else .0008,.85);wet=g.ramp(big,.52,.66,0,.17);rough=g.add(.40,g.mul(n,.18),g.mul(age,.22),g.mul(dirt,.5),g.mul(wet,-1.))
        g.set(Base_Color=q,Roughness=g.sat(rough),Normal=nm);g.p['Specular IOR Level'].default_value=.42
        return q,nm
    g=mats.G('大白菜_扫描');g.m['uv_ok']=1;i=g.img(col);finish(g,i.outputs[0],None,False);g.set(Subsurface_Weight=.30,Subsurface_Scale=1.);g.p['Subsurface Radius'].default_value=(.0045,.0055,.0015)
    g=mats.G('大白菜_外叶');i=g.img(un,g.uv());q,nm=finish(g,i.outputs[0],None,True);tr=g.N('BsdfTranslucent');g.L(g.mix(.35,q,(.62,.66,.12)),tr.inputs[0]);g.L(nm,tr.inputs['Normal']);mx=g.N('MixShader');mx.inputs[0].default_value=.36;g.L(g.P.outputs[0],mx.inputs[1]);g.L(tr.outputs[0],mx.inputs[2]);g.L(mx.outputs[0],g.out.inputs[0])
    for k in(0,1):
        g=mats.G(f'大白菜_切面{k}');i=g.img(im(f'cut{k}.jpg'),g.uv());n=g.noise(300,4,.6);g.set(Base_Color=i.outputs[0],Roughness=g.add(.22,g.mul(g.noise(40,4),.3)),Normal=g.bump(n,.0002),Subsurface_Weight=.4,Subsurface_Scale=1.);g.p['Subsurface Radius'].default_value=(.004,.0045,.0018)
MATS=['大白菜_扫描','大白菜_外叶','大白菜_切面0','大白菜_切面1','稻草','捆菜胶带','菜上水珠']
def thin(V,F,U,ratio):
    me=D.meshes.new('t');me.from_pydata(V.tolist(),[],F.tolist());l=me.uv_layers.new(name='UV');l.data.foreach_set('uv',U.astype('f4').ravel());o=D.objects.new('t',me);bpy.context.scene.collection.objects.link(o);m=o.modifiers.new('d','DECIMATE');m.ratio=ratio;dg=bpy.context.evaluated_depsgraph_get();q=o.evaluated_get(dg).to_mesh();v=np.empty(len(q.vertices)*3,'f4');q.vertices.foreach_get('co',v);f=np.empty(len(q.loops),'i4');q.loops.foreach_get('vertex_index',f);u=np.empty(len(q.loops)*2,'f4');q.uv_layers[0].data.foreach_get('uv',u);D.objects.remove(o);return v.reshape(-1,3).astype(float),f.reshape(-1,3).astype(int),u.reshape(-1,3,2)
class Me:
    def __init__(s):s.v=[];s.f=[];s.u=[];s.m=[];s.a=[];s.sh=[];s.n=0
    def put(s,v,f,uv,mat,age=0.,sheet=0.):
        s.v.append(v);s.f.append((f+s.n));s.u.append(uv);s.m.append(np.full(len(f),mat));s.a.append(np.broadcast_to(age,(len(v),)).copy());s.sh.append(np.broadcast_to(sheet,(len(v),)).copy());s.n+=len(v)
    def grid(s,P,UV,mat,age=0.,sheet=0.,close=False,flip=False):
        a,b=P.shape[:2];i,j=[x.ravel() for x in np.meshgrid(np.arange(a-1),np.arange(b if close else b-1),indexing='ij')];k=(j+1)%b;q=np.stack([i*b+j,(i+1)*b+j,(i+1)*b+k,i*b+k],1);q=q[:,::-1] if flip else q;s.put(P.reshape(-1,3),q,UV.reshape(-1,2)[q],mat,np.ravel(age) if np.ndim(age) else age,sheet)
    def done(s,name):
        me=D.meshes.new(name);v=np.concatenate(s.v);ls=np.concatenate([np.full(len(f),f.shape[1]) for f in s.f]);me.vertices.add(len(v));me.vertices.foreach_set('co',v.astype('f4').ravel());lp=np.concatenate([f.ravel() for f in s.f]);me.loops.add(len(lp));me.loops.foreach_set('vertex_index',lp.astype('i4'));me.polygons.add(len(ls));me.polygons.foreach_set('loop_start',np.r_[0,np.cumsum(ls)[:-1]].astype('i4'))
        mi=np.concatenate(s.m);us=sorted(set(mi.tolist()));mp={u:i for i,u in enumerate(us)}
        for u in us:me.materials.append(D.materials[MATS[u]])
        me.polygons.foreach_set('material_index',np.array([mp[x] for x in mi],'i4'));me.polygons.foreach_set('use_smooth',np.ones(len(ls),bool));me.uv_layers.new(name='UV').data.foreach_set('uv',np.concatenate([u.reshape(-1,2) for u in s.u]).astype('f4').ravel())
        for k,a in(('age',s.a),('sheet',s.sh)):me.attributes.new(k,'FLOAT','POINT').data.foreach_set('value',np.concatenate(a).astype('f4'))
        me.update();me.validate();me.use_fake_user=True;print(name,'面',len(me.polygons),v.min(0).round(3),v.max(0).round(3));return me
def deform(p,r,k):
    """render script"""
    p=p.copy();p*=np.array([k.get('w',1),k.get('l',1),k.get('h',1)]);a=k.get('roll',0);c,s=math.cos(a),math.sin(a);x,z=p[:,0]*c-p[:,2]*s,p[:,0]*s+p[:,2]*c;y=p[:,1]
    x=x+k.get('bend',0)*(y*y-.012);z=z+k.get('sag',0)*(y*y-.012)
    def sq(q,l,h=.35):return np.where(np.abs(q)>l,np.sign(q)*(l+(np.abs(q)-l)*h),q)
    x=np.where(x>0,sq(x,k.get('xr',.09)),sq(x,k.get('xl',.09)));z=np.where(z<0,sq(z,k.get('zb',.078),.25),sq(z,k.get('zt',.10)))
    for _ in range(3):
        d=r.normal(0,1,3)*[1,.2,1];d/=np.linalg.norm(d);y0=r.uniform(-.1,.12);h=x*d[0]+z*d[2];w=np.exp(-((y-y0)/.06)**2)*np.clip((h-.06)/.05,0,1);x-=d[0]*w*.012;z-=d[2]*w*.012
    if 'tie' in k:
        w=1-.085*np.exp(-((y-k['tie'])/.013)**2);x*=w;z*=w
    return np.stack([x,y,z],1)
def radius(P,nt=180,ny=110):
    """render script"""
    th=np.arctan2(P[:,0],P[:,2]);rr=np.hypot(P[:,0],P[:,2]);R=np.zeros((ny,nt));np.maximum.at(R,(np.clip(((P[:,1]+.19)/.38*ny).astype(int),0,ny-1),((th+np.pi)/(2*np.pi)*nt).astype(int)%nt),rr)
    R=gaussian_filter(maximum_filter(R,(3,5),mode=('nearest','wrap')),1.2,mode=('nearest','wrap'));return lambda t,y:map_coordinates(R,[np.clip((y+.19)/.38*ny,0,ny-1),((t+np.pi)/(2*np.pi)%1)*nt],order=1,mode='grid-wrap')
WIN=[(.385,.165),(.73,.17),(.085,.15)]
def sheet(r,win,L=.335,ns=36,nt=66,wide=1.,torn=.6):
    """render script"""
    s,t=np.meshgrid(np.linspace(-1,1,ns),np.linspace(0,1,nt),indexing='xy');x=np.linspace(0,1,nt);hw=np.interp(x,[0,.05,.2,.4,.62,.8,.92,.98,1],[.020,.030,.038,.052,.078,.080,.058,.028,.010])*wide
    def rag(sd):
        q=np.random.default_rng(sd);n=q.normal(0,1,nt);return 1+torn*(.055*g1(q.normal(0,1,nt),1.2)/.5+.13*g1(n,5)*2)*np.clip(x*2-.5,0,1)
    a=int(r.integers(1e6));hl,hr=g1(hw,2)*rag(a),g1(hw,2)*rag(a+1);h=np.where(s<0,hl[:,None],hr[:,None]);w=s*h;c,cw=WIN[win];u=c+np.clip(w/RAD,-cw,cw);v=.075+.87*t;H,W=REL.shape;rel=map_coordinates(REL,[v*H,(u%1)*W],order=1,mode='nearest');rel=np.clip(rel,-.006,.008)
    e=np.abs(s);ruf=np.zeros_like(w);ph=t*L
    for k in range(5):
        f=r.uniform(130,420);ruf+=np.sin(ph*f+r.uniform(0,7)+np.sign(s)*2)*(.0062/(1+f/230))
    ruf=ruf*np.clip(e-.42,0,1)**1.5*3.2*np.clip(t*2.2-.55,0,1);age=np.clip((e**7)*np.clip(t*2,0,1)+np.clip((t-.93)/.07,0,1)*.9,0,1);return s,t,w,t*L,rel*1.15+ruf,np.stack([u,v],-1),age
def wrap_leaf(M,r,Rf,th0,win,peel,y0=-.172,old=.4,wide=1.,curl=0.):
    """render script"""
    s,t,w,y,rel,uv,age=sheet(r,win,wide=wide);yy=y0+y;rb=Rf(th0+w/.105,yy);rb=np.maximum(rb,Rf(np.full_like(w,th0),np.minimum(yy,.10))*.9);off=.0035+peel*np.clip((t-.18)/.82,0,1)**2.1;cr=curl*np.clip((t-.62)/.38,0,1)**2;R=rb+off+rel*.9+np.abs(w)/.08*peel*.22*t;th=th0+w/np.maximum(R,.07)*(1-.12*t);yy=yy-cr*.055-peel*np.clip(t-.3,0,1)*.35;R=R+cr*.012;P=np.stack([np.sin(th)*R,yy,np.cos(th)*R],-1);M.grid(P,uv,1,np.clip(age*.9+old*(.35+.65*t),0,1),flip=False)
def free_leaf(M,r,win,shape,old=.6,wide=1.,L=.33):
    """render script"""
    s,t,w,y,rel,uv,age=sheet(r,win,L=L,wide=wide,torn=1.);T=t[:,0];dl=L/(len(T)-1)
    if shape=='drape':
        k=np.zeros(len(T));m=(T>.40)&(T<.52);k[m]=-1.45/m.sum();a=np.cumsum(k)+.10;a[T>.55]+=(T[T>.55]-.55)*.5
    else:a=.32-1.0*T+{'flat':.12,'cup':.0}[shape]*T+.55*np.clip(T-.72,0,1)*2*r.choice([-1,1])
    cy,cz=np.cumsum(np.cos(a))*dl,np.cumsum(np.sin(a))*dl;cu=(5.5 if shape=='cup' else 2.6)*(1-.55*t);an=np.arctan(w*cu);X=w*np.cos(an*.8);nz=np.abs(w)*np.sin(np.abs(an)*.9)+rel*1.4;sg=1 if shape!='drape' else -.35
    A=a[:,None];P=np.stack([X+.012*np.sin(t*3+1)*t,cy[:,None]-np.sin(A)*nz*sg,cz[:,None]+np.cos(A)*nz*sg],-1)
    if shape=='drape':P[...,1]-=np.interp(.45,T,cy);P[...,2]-=np.interp(.45,T,cz)-.002
    else:P[...,1]-=L*.45;P[...,2]-=np.quantile(P[...,2],.02);P[...,2]=np.maximum(P[...,2],.0006+.0015*np.abs(np.sin(w*160)))
    M.grid(P,uv,1,np.clip(age+old*(.45+.55*np.abs(s)),0,1),flip=False)
def tube(M,C,rad,mat,sheet_,flat=.55,n=5):
    T=np.gradient(C,axis=0);T/=np.linalg.norm(T,axis=1)[:,None]+1e-9;up=np.where(np.abs(T[:,2:3])>.9,[[1.,0,0]],[[0,0,1.]]);a=np.cross(T,up);a/=np.linalg.norm(a,axis=1)[:,None]+1e-9;b=np.cross(T,a);q=np.linspace(0,2*np.pi,n,endpoint=False);rr=np.broadcast_to(rad,(len(C),))[:,None,None];P=C[:,None]+rr*(np.cos(q)[None,:,None]*a[:,None]+flat*np.sin(q)[None,:,None]*b[:,None]);M.grid(P,np.zeros(P.shape[:2]+(2,)),mat,0.,sheet_,close=True)
def straw(M,r,Rf,y0,n=9):
    th=np.linspace(-np.pi,np.pi,100);base=np.maximum(g1(np.maximum(Rf(th,np.full_like(th,y0)),Rf(th,np.full_like(th,y0+.006))),2,mode='wrap'),.05)
    for i in range(n):
        ph=r.uniform(0,6.28);k=r.integers(3,6);d=.0030*np.cos(th*k+ph);z=.0022*np.sin(th*k+ph)+.0025;R=base+z+.0004;y=y0+d*1.4+r.normal(0,.0012)+.0015*np.sin(th*2+ph);C=np.stack([np.sin(th)*R,y,np.cos(th)*R],1);tube(M,C,r.uniform(.0009,.0016),4,float(r.random()))

    t0=.25;b=np.array([math.sin(t0),0,math.cos(t0)]);c=b*(np.interp(t0,th,base)+.004)+[0,y0,0]
    for i in range(12):
        a=r.uniform(-.9,.9)+(math.pi if i%2 else 0);L=r.uniform(.025,.085);q=np.linspace(0,1,12);e=np.array([math.cos(t0)*math.cos(a),math.sin(a),-math.sin(t0)*math.cos(a)]);C=c+q[:,None]*L*e+b*(.012*np.sin(q*2.4)[:,None]*r.uniform(.3,1.5)-.018*(q**2)[:,None]*r.uniform(0,1));tube(M,C,.0012*(1-.55*q),4,float(r.random()))
    q=np.linspace(0,2*np.pi,24);tube(M,c+np.stack([.006*np.cos(q)*math.cos(t0),.009*np.sin(q),-.006*np.cos(q)*math.sin(t0)],1)+b*.003,.0021,4,.4)
def tape(M,r,Rf,y0):
    th=np.linspace(-np.pi,np.pi*1.12,190);ys=np.linspace(-.007,.007,5);R=np.maximum.reduce([Rf(th,np.full_like(th,y0+a)) for a in(-.006,0,.006)]);R=g1(R,2.5)+.0009+np.clip(th-np.pi*.98,0,1)*.004;P=np.stack([np.stack([np.sin(th)*(R-.0012*(abs(a)/.007)**2+.0004*np.sin(th*23+a*300)),y0+a+.0016*np.sin(th*2)+.0*th,np.cos(th)*(R-.0012*(abs(a)/.007)**2+.0004*np.sin(th*23+a*300))],1) for a in ys]);M.grid(P,np.zeros(P.shape[:2]+(2,)),5,flip=True)
def drops(M,r,v,f,n,up=.15):
    """render script"""
    Sp=[]
    for sd in(1,2):bm=bmesh.new();bmesh.ops.create_icosphere(bm,subdivisions=sd,radius=1);Sp.append((np.array([x.co for x in bm.verts]),np.array([[x.index for x in q.verts] for q in bm.faces])));bm.free()
    a,b,c=v[f[:,0]],v[f[:,1]],v[f[:,2]];N=np.cross(b-a,c-a);Ar=np.linalg.norm(N,axis=1)+1e-12;N/=Ar[:,None];w=Ar*(N[:,2]>up);cl=[a[r.choice(len(f),p=w/w.sum())] for _ in range(7)];w=w*(.12+sum(np.exp(-(np.linalg.norm(a-q,axis=1)/.035)**2) for q in cl))
    for k in r.choice(len(f),n,p=w/w.sum()):
        d=N[k];x=np.cross(d,[.3,.9,.1]);x/=np.linalg.norm(x);y=np.cross(d,x);R=min(.0004+.0011*r.gamma(1.2,.6),.0034);h=R*r.uniform(.5,.72);sv,sf=Sp[R>.0011];q=sv*[R*r.uniform(.85,1.2),R,h];p=(a[k]+b[k]+c[k])/3+d*h*.35+q[:,:1]*x+q[:,1:2]*y+q[:,2:]*d;M.put(p,sf,np.zeros((len(sf),3,2)),6)
def base(M,p,z0=-.006):
    """render script"""
    v=np.concatenate(M.v);dz=z0-np.quantile(v[:,2],.002)
    for q in M.v:q[:,2]+=dz
SPEC=[dict(roll=0,w=.93,h=.86,xr=.080,xl=.084,leaves=[(1.9,0,.045,.55,.6),(-1.4,1,.030,.3,.2)],drops=150),
 dict(roll=1.3,w=.95,h=.90,l=1.02,bend=.6,xr=.086,tie=.02,straw=1,leaves=[(2.2,2,.02,.45,.3)],drops=110),
 dict(roll=2.5,w=.88,h=.82,l=.97,bend=-.5,xl=.078,leaves=[(-.9,0,.055,.75,.9),(1.2,2,.030,.4,.3),(2.8,1,.02,.6,0)],drops=90),
 dict(roll=-1.0,w=.94,h=.92,l=1.03,sag=-.5,tie=.035,tape=1,leaves=[(1.5,1,.018,.35,.2)],drops=130),
 dict(roll=-2.2,w=1.0,h=.90,l=1.05,bend=.4,xr=.088,xl=.082,tie=-.01,straw=1,leaves=[(-1.8,2,.035,.65,.7)],drops=120),
 dict(roll=3.1,w=1.03,h=.84,l=1.02,sag=.4,leaves=[(.8,1,.060,.5,.5),(-1.1,0,.045,.8,1.),(-2.4,2,.02,.5,0)],drops=140)]
def light(M,name,ratio):
    me=M.done(name+'_h');o=D.objects.new('x',me);bpy.context.scene.collection.objects.link(o);m=o.modifiers.new('d','DECIMATE');m.ratio=ratio;dg=bpy.context.evaluated_depsgraph_get();q=D.meshes.new_from_object(o.evaluated_get(dg),preserve_all_data_layers=True,depsgraph=dg);D.objects.remove(o);D.meshes.remove(me);q.name=name;q.use_fake_user=True;print(name,len(q.polygons))
def all():
    global V0,F0,UV0
    materials();V0,F0,UV0=thin(V0,F0,UV0,.36)
    for i,k in enumerate(SPEC):
        r=np.random.default_rng(700+i);p=deform(V0,r,k);Rf=radius(p);M=Me();M.put(p,F0,UV0,0,.10+.25*np.clip((p[:,1]-.12)/.06,0,1)+.25*np.clip((-.165-p[:,1])/.02,0,1))
        for th,win,pe,old,cu in k['leaves']:wrap_leaf(M,r,Rf,th,win,pe,old=old,curl=cu)
        if k.get('straw'):straw(M,r,Rf,k['tie'])
        if k.get('tape'):tape(M,r,Rf,k['tie'])
        base(M,p);light(M,f'菜筐_大白菜{i}_轻',.11)
        f=[q.copy() for q in M.f];drops(M,r,M.v[0],F0,k['drops']);M.done(f'菜筐_大白菜{i}')
    for c in(0,1):
        k=dict(roll=(.4,2.0)[c],w=(.95,.9)[c],h=.95,l=(1.,.96)[c]);r=np.random.default_rng(800+c);p=deform(V0,r,k);me=D.meshes.new('t');me.from_pydata(p.tolist(),[],F0.tolist());l=me.uv_layers.new(name='UV');l.data.foreach_set('uv',UV0.astype('f4').ravel());bm=bmesh.new();bm.from_mesh(me);g=bm.verts[:]+bm.edges[:]+bm.faces[:];bmesh.ops.bisect_plane(bm,geom=g,dist=1e-6,plane_co=(0,0,0),plane_no=(0,.0,1),clear_outer=True);bmesh.ops.triangulate(bm,faces=bm.faces[:]);bm.verts.index_update();v=np.array([x.co for x in bm.verts]);f=np.array([[x.index for x in q.verts] for q in bm.faces]);ul=bm.loops.layers.uv.active;uv=np.array([[l[ul].uv[:] for l in q.loops] for q in bm.faces]);bd=np.array([x.co for x in bm.verts if abs(x.co.z)<1e-4]);bm.free();M=Me();M.put(v,f,uv,0,.15)
        ny,nx=170,100;ys=np.linspace(bd[:,1].min()+.001,bd[:,1].max()-.001,ny);b=np.clip(((bd[:,1]-ys[0])/(ys[-1]-ys[0])*39).astype(int),0,39);lo=np.array([bd[b==j,0].min() if (b==j).any() else np.nan for j in range(40)]);hi=np.array([bd[b==j,0].max() if (b==j).any() else np.nan for j in range(40)])
        for q in(lo,hi):m=np.isnan(q);q[m]=np.interp(np.arange(40)[m],np.arange(40)[~m],q[~m])
        cl=lambda q:(lambda m:np.array([m[max(0,j-3):j+4].min() for j in range(40)]))(np.array([q[max(0,j-3):j+4].max() for j in range(40)]))
        hi=cl(hi);lo=-cl(-lo)
        yb=np.linspace(0,1,40);t=np.linspace(0,1,ny);lo=np.interp(t,yb,lo);hi=np.interp(t,yb,hi);en=np.clip(np.minimum(1,(t+.02)/.10)**.45*np.clip((1.03-t)/.16,0,1)**.42,.02,1);s=np.linspace(-1,1,nx);S,T=np.meshgrid(s,t);X=lo[:,None]+(hi-lo)[:,None]*(S+1)/2;u=S*en[:,None]*.5+.5;H=np.load(O+f'cut{c}.npy');h=map_coordinates(H,[T*1023,u*639],order=1);P=np.stack([X,np.broadcast_to(ys[:,None],X.shape),(h-1)*.0055*(1-np.abs(S)**12)+.0012*np.sin(T*5)],-1);M.grid(P,np.stack([u,T],-1),2+c,flip=True)
        Rf=radius(p);base(M,p,-.002);drops(M,r,M.v[1],np.concatenate([M.f[1][:,[0,1,2]],M.f[1][:,[0,2,3]]])-len(M.v[0]),50);M.done(f'菜筐_白菜切半{c}')
    for i,(sh,win,old) in enumerate((('flat',0,.55),('cup',1,.8),('flat',2,.95),('drape',0,.6),('drape',1,.85))):
        r=np.random.default_rng(900+i);M=Me();free_leaf(M,r,win,sh,old,wide=(1.05,.95,1.,.85,.9)[i],L=(.33,.30,.27,.32,.29)[i]);M.done(f'菜筐_掉叶{i}')
def scraps():
    """render script"""
    for i in range(4):
        r=np.random.default_rng(950+i);nr,na=14,56;q,a=np.meshgrid(np.linspace(0,1,nr),np.linspace(0,2*np.pi,na,endpoint=False),indexing='ij');o=1+.28*g1(r.normal(0,1,na),5,mode='wrap')*2.2+.10*g1(r.normal(0,1,na),1,mode='wrap');R=.034*o*q;x,y=R*np.cos(a)*(1.4,.9,1.1,1.6)[i],R*np.sin(a);c,w=WIN[i%3];u=c+(.05,-.07,.06,0)[i]+x/RAD;v=(.62,.7,.55,.3)[i]+y/.355;H,W=REL.shape;rel=np.clip(map_coordinates(REL,[v*H,(u%1)*W],order=1),-.004,.005);z=.002+rel*.8+.010*q**2*np.clip(np.sin(a+i)+np.sin(2*a+i*2)*.6,0,2)*(.3,1,.6,.2)[i];z=np.maximum(z,.0005)
        M=Me();M.grid(np.stack([x,y,z],-1),np.stack([u,v],-1),1,np.clip(q**6*.9+(.5,.75,.9,.35)[i],0,1),close=True,flip=False);M.done(f'菜筐_碎叶{i}')
    r=np.random.default_rng(970);M=Me()
    for k in range(60):
        L=r.uniform(.015,.11);q=np.linspace(0,1,9);a=r.uniform(0,6.28);c=r.normal(0,1,2)*[.14,.10];b=r.normal(0,.35);C=np.stack([c[0]+q*L*np.cos(a+b*q),c[1]+q*L*np.sin(a+b*q),.0012+.004*r.random()*np.sin(q*3.1)*r.random()],1);tube(M,C,r.uniform(.0006,.0013)*(1-.3*q),4,float(r.random()))
    M.done('菜筐_地上的草')
