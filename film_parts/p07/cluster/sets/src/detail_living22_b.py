"""render script"""
PAP=[(o.matrix_world.translation.copy(),o.matrix_world.to_euler().z) for o in D.objects if o.name.startswith('pr_paper.') and o.matrix_world.translation.z<.1]
near_pap=lambda x,y,d=.17:any(abs(x-p.x)<d and abs(y-p.y)<d for p,_ in PAP)

def rug():
    rr=random.Random(3)
    for ob in list(D.collections['_绒簇'].objects):
        v=[];f=[]
        for y in range(7):
            a0=rr.uniform(0,6.28);r0=.0088*rr.random()**.5;cx,cy=r0*math.cos(a0),r0*math.sin(a0);H=rr.uniform(.0058,.0080);tw=rr.uniform(4,8)*rr.choice((-1,1));lx,ly=rr.gauss(0,.0016),rr.gauss(0,.0016)
            for i in range(11):
                a=rr.uniform(0,6.28);r1=.0015*rr.random()**.5;w=rr.uniform(.00022,.00040);n=len(v);h=H*rr.uniform(.82,1.02);fl=rr.uniform(.6,1.9)
                for k in range(5):
                    t=k/4;aa=a+tw*t*.55;rad=r1*(1+fl*t*t);x=cx+rad*math.cos(aa)+lx*t*t;q=cy+rad*math.sin(aa)+ly*t*t;z=-.001+(h+.001)*(t if k<4 else .965);ww=w*(1-.5*t*t);v+=[(x-ww*math.sin(aa),q+ww*math.cos(aa),z),(x+ww*math.sin(aa),q-ww*math.cos(aa),z)]
                    if k: f.append((n+2*k-2,n+2*k-1,n+2*k+1,n+2*k))
        old=ob.data;me=D.meshes.new('绒簇');me.from_pydata(v,[],f);me.materials.append(old.materials[0]);me.shade_smooth();ob.data=me
    o=D.objects['羊毛地毯'];me=o.data;mw=o.matrix_world;n=len(me.vertices);P=np.empty(n*3,np.float32);me.vertices.foreach_get('co',P);P=P.reshape(-1,3);X=P[:,0]+mw.translation.x;Y=P[:,1]+mw.translation.y
    f_=lambda s,z:np.array([N3.noise(V((x*s,y*s,z))) for x,y in zip(X.tolist(),Y.tolist())]);z0,z1,ax,ay=f_(3.1,4),f_(11,9),f_(1.6,20),f_(1.6,31);h=1.02+.20*z0+.16*z1;lean=np.stack([ax*.55+.12,ay*.55],1);ss=lambda t:np.clip(t,0,1)**2*(3-2*np.clip(t,0,1))
    d=np.maximum(np.abs(X-.22)-1.5,np.abs(Y+.33)-.72);k=ss(1-d/.35);h=h*(1-k)+np.minimum(h*.80,.82)*k
    st=dict(h=h)
    def press(px,py,a,hx,hy,lo,soft,ln=None,ell=False):
        c,s=math.cos(a),math.sin(a);u=(X-px)*c+(Y-py)*s;w=-(X-px)*s+(Y-py)*c;e=(np.sqrt((u/hx)**2+(w/hy)**2)-1)*min(hx,hy) if ell else np.maximum(np.abs(u)-hx,np.abs(w)-hy);m=ss(1-e/soft);st['h']=st['h']*(1-m*(1-lo))
        if ln: lean[:,0]=lean[:,0]*(1-m)+ln[0]*m;lean[:,1]=lean[:,1]*(1-m)+ln[1]*m
    for p,a in PAP: press(p.x,p.y,a,.080,.122,.60,.018)
    def steps(pts,sd):
        q=random.Random(sd);L=[V(p) for p in pts];side=1
        for a,b in zip(L,L[1:]):
            d=b-a;n_=max(1,int(d.length/.33));an=math.atan2(d.y,d.x)
            for j in range(n_):
                c=a+d*((j+.5)/n_)+V((-d.y,d.x)).normalized()*.085*side;side=-side;aa=an+q.uniform(-.2,.2)+.15*side;ld=(math.cos(an)*.75,math.sin(an)*.75);u=V((math.cos(aa),math.sin(aa)));press(*(c+u*.055),aa,.055,.043,.55,.030,ld,True);press(*(c-u*.075),aa,.036,.030,.5,.028,ld,True)
    steps([(.35,-2.05),(.1,-1.45),(-.6,-1.25),(-1.35,-.75),(-1.65,-.35)],1);steps([(1.05,-2.05),(1.35,-1.3),(1.55,-.1),(.9,.7),(-.5,.75),(-1.5,.55)],2);steps([(-.5,-2.0),(-1.2,-1.55),(-2.1,-1.5)],3);steps([(1.6,.35),(2.2,.75),(2.7,.45)],4)
    press(-.15,-1.15,.25,.33,.20,.66,.12,(.2,.6),True);press(-1.15,.30,.9,.24,.18,.66,.10,(-.5,.2),True)
    for q in D.objects:
        if q.name.startswith(('茶几腿','stool_foot')): t=q.matrix_world.translation;press(t.x,t.y,0,.022,.022,.25,.02,None,True)
    for dx in(-.625,.625):
        for dy in(-.34,.34): press(.35+dx,-1.32+dy,0,.020,.020,.22,.022,None,True)

    rx,ry=X+1.75,Y-.05;rr_=np.hypot(rx,ry)+1e-6;m=ss(1-(np.abs(rr_-.215)-.034)/.02);st['h']=st['h']*(1-m*.72);lean[:,0]=lean[:,0]*(1-m)-ry/rr_*.9*m;lean[:,1]=lean[:,1]*(1-m)+rx/rr_*.9*m
    for x,y,r in((.10,.28,.15),(1.12,-1.86,.14),(-.42,-1.84,.13)): press(x,y,0,r,r,.85,.05,None,True)
    me.attributes.new('pile','FLOAT','POINT').data.foreach_set('value',np.clip(st['h'],.18,1.45).astype(np.float32));L3=np.zeros((n,3),np.float32);L3[:,0]=-lean[:,1];L3[:,1]=lean[:,0];me.attributes.new('lean','FLOAT_VECTOR','POINT').data.foreach_set('vector',np.clip(L3,-.95,.95).ravel())
    g=o.modifiers['绒'].node_group;ns=g.nodes;K=g.links.new;dp=next(x for x in ns if x.bl_idname=='GeometryNodeDistributePointsOnFaces');ins=next(x for x in ns if x.bl_idname=='GeometryNodeInstanceOnPoints');dp.inputs['Density'].default_value=12500
    def at(nm,ty): q=ns.new('GeometryNodeInputNamedAttribute');q.data_type=ty;q.inputs[0].default_value=nm;return next(s for s in q.outputs if s.enabled and s.name=='Attribute')
    ps=ns.new('GeometryNodeInputPosition');tn=ns.new('ShaderNodeTexNoise');tn.inputs['Scale'].default_value=38;tn.inputs['Detail'].default_value=1;K(ps.outputs[0],tn.inputs['Vector'])
    def vm(op,a,b):
        q=ns.new('ShaderNodeVectorMath');q.operation=op
        for i,v in enumerate((a,b)):
            if isinstance(v,tuple): q.inputs[i].default_value=v
            else: K(v,q.inputs[i])
        return q.outputs[0]
    tilt=vm('ADD',at('lean','FLOAT_VECTOR'),vm('MULTIPLY',vm('SUBTRACT',tn.outputs[1],(.5,.5,.5)),(1.5,1.5,0)));rv=ns.new('FunctionNodeRandomValue');rv.data_type='FLOAT_VECTOR';[setattr(next(q for q in rv.inputs if q.enabled and q.name==nm),'default_value',v) for nm,v in(('Min',(0,0,0)),('Max',(0,0,6.283)))];rt=ns.new('FunctionNodeRotateRotation');rt.rotation_space='GLOBAL';K(next(q for q in rv.outputs if q.enabled),rt.inputs[0]);K(tilt,rt.inputs[1]);K(rt.outputs[0],ins.inputs['Rotation'])
    r2=ns.new('FunctionNodeRandomValue');r2.data_type='FLOAT';[setattr(next(q for q in r2.inputs if q.enabled and q.name==nm),'default_value',v) for nm,v in(('Min',.86),('Max',1.12))];r2.inputs['Seed'].default_value=5;mu=ns.new('ShaderNodeMath');mu.operation='MULTIPLY';K(at('pile','FLOAT'),mu.inputs[0]);K(next(q for q in r2.outputs if q.enabled),mu.inputs[1]);cb=ns.new('ShaderNodeCombineXYZ');cb.inputs[0].default_value=cb.inputs[1].default_value=1;K(mu.outputs[0],cb.inputs[2]);K(cb.outputs[0],ins.inputs['Scale'])
    t=NT(D.materials['rm_绒毛']);c=t.get('Base Color');pos=t.geo('Position');c=t.mix(t.map(t.xyz(t.crd())[2],.0,.0065),t.mix(1.,c,(.56,.49,.41),'MULTIPLY'),c);c=t.mix(t.map(t.noise(pos,1.7,5,.6),.52,.74,0,.55),c,t.mix(1.,c,(.80,.75,.68),'MULTIPLY'));t.put('Base Color',c)
    for q in t.t.nodes:
        if q.type=='BSDF_TRANSLUCENT': t.set(q,0,c)

def cloth():
    W,H=2800,1680;x0,x1,y0,y1=-.70,.70,-.42,.42;X,Y=np.meshgrid(np.linspace(x0,x1,W,dtype=np.float32),np.linspace(y0,y1,H,dtype=np.float32))
    def fbm(sc,sd,oc=4):
        o=np.zeros((H,W),np.float32);am=1;tot=0;g=np.random.default_rng(sd)
        for k in range(oc):
            n=int(1.4*sc*2**k)+3;t=g.random((int(n*.6)+3,n),dtype=np.float32);u=np.linspace(0,t.shape[1]-1.001,W);v=np.linspace(0,t.shape[0]-1.001,H);i=u.astype(int);j=v.astype(int);fu=u-i;fv=v-j;fu=fu*fu*(3-2*fu);fv=(fv*fv*(3-2*fv))[:,None];a=t[j][:,i]*(1-fu)+t[j][:,i+1]*fu;b=t[j+1][:,i]*(1-fu)+t[j+1][:,i+1]*fu;o+=am*(a*(1-fv)+b*fv).astype(np.float32);tot+=am;am*=.5
        return o/tot-.5
    F=fbm(14,1,5);Q=fbm(60,2,4);st=dict(c=np.zeros((H,W),np.float32));wet=np.zeros((H,W),np.float32);gr=wet.copy();ss=lambda a,b,v:(lambda t:t*t*(3-2*t))(np.clip((v-a)/(b-a),0,1))
    def ring(cx,cy,r,w,s,a0): d=np.hypot(X-cx,Y-cy)+Q*.0012;br=ss(-.75,.5,np.cos(np.arctan2(Y-cy,X-cx)-a0)+F*2.6);st['c']=np.maximum(st['c'],np.maximum(s*np.exp(-((d-r)/w)**2)*br,s*.16*ss(r+.001,r-.004,d)*(.6+F)))
    def blot(cx,cy,r,s,ir=.35,edge=.0011): d=np.hypot(X-cx,(Y-cy)*1.08)+F*r*ir*2+Q*r*.12;st['c']=np.maximum(st['c'],s*ss(r,r-edge*1.5,d)*(.40+.60*np.exp(-((r-d)/(edge*2.2))**2)+.25*F))
    for i,(x,y,a,s) in enumerate(((-.030,-.175,.4,.8),(.085,-.205,2.2,.62),(.092,-.188,3.9,.45),(.196,-.170,5.0,.7),(.300,-.185,1.2,.75),(.405,-.205,.2,.5),(-.170,-.275,2.8,.6),(-.02,.06,4.2,.38),(.44,-.06,3.4,.42),(-.26,-.05,1.,.5))): ring(x,y,.0222 if i%3 else .0425,.0010 if i%2 else .0014,s,a)
    blot(.205,-.300,.030,.62,.5);blot(.232,-.322,.009,.7);blot(-.015,-.225,.0065,.8);blot(-.052,-.205,.0032,.8);blot(.375,-.255,.012,.55);blot(.36,-.285,.0042,.7);blot(-.21,-.06,.011,.5);g=np.random.default_rng(8)
    for k in range(46): blot(g.uniform(-.35,.45),g.uniform(-.34,-.02),g.uniform(.0008,.0026),g.uniform(.4,.85),.2,.0005)
    d=np.hypot(X+.47,Y-.20);wet=np.maximum(ss(.115,.082,d+F*.05),.9*ss(.045,.030,np.hypot(X+.37,(Y-.07)*.8)+F*.05));st['c']=np.maximum(st['c'],.13*np.exp(-((d+F*.05-.112)/.0016)**2))
    for x,y,r,s in((.02,.24,.022,.7),(.33,.05,.014,.8),(-.12,.03,.020,.8),(-.235,-.12,.026,.9),(-.13,-.06,.010,.9),(.38,.28,.012,.6),(-.27,-.25,.008,.9),(.05,.03,.007,.8)): gr=np.maximum(gr,s*ss(r,r*.62,np.hypot(X-x,Y-y)+F*r*1.1))
    I=np.ones((H,W,4),np.float32);I[...,0]=np.clip(st['c'],0,1);I[...,1]=np.clip(wet,0,1);I[...,2]=np.clip(gr,0,1);im=D.images.new('d22_tmp',W,H);im.colorspace_settings.name='Non-Color';im.pixels.foreach_set(I.ravel());p=OUT+'_stain.jpg';im.filepath_raw=p;im.file_format='JPEG';im.save();im2=D.images.load(p);im2.name='d22_stain.jpg';im2.colorspace_settings.name='Non-Color';im2.pack();D.images.remove(im);os.remove(p)
    cl=D.objects['亚麻桌布'];m=D.materials['rm_白亚麻'].copy();m.name='d22_桌布'
    for i in range(len(cl.data.materials)): cl.data.materials[i]=m
    t=NT(m);u=t.xyz(t.crd('UV'));cb=t.n('ShaderNodeCombineXYZ');t.set(cb,0,t.m('DIVIDE',t.m('SUBTRACT',t.m('MULTIPLY_ADD',u[0],2.14,-2.14/2+.015),x0),x1-x0));t.set(cb,1,t.m('DIVIDE',t.m('SUBTRACT',t.m('MULTIPLY_ADD',u[1],1.58,-1.58/2-.01),y0),y1-y0));tx=t.n('ShaderNodeTexImage');tx.image=im2;tx.extension='CLIP';t.set(tx,0,cb.outputs[0]);s=t.n('ShaderNodeSeparateColor');t.set(s,0,tx.outputs[0]);ob=t.crd()
    c=t.get('Base Color');c=t.mix(t.map(t.noise(ob,3.2,5),.45,.75,0,.6),c,t.mix(1.,c,(.93,.90,.83),'MULTIPLY'));c=t.mix(s.outputs[0],c,t.mix(1.,c,(.36,.185,.070),'MULTIPLY'));c=t.mix(s.outputs[2],c,t.mix(1.,c,(.90,.80,.56),'MULTIPLY'));c=t.mix(s.outputs[1],c,t.mix(1.,c,(.62,.63,.63),'MULTIPLY'));t.put('Base Color',c)
    t.put('Roughness',t.m('MULTIPLY',t.get('Roughness'),t.m('SUBTRACT',1,t.m('ADD',t.m('MULTIPLY',s.outputs[1],.62),t.m('MULTIPLY',s.outputs[2],.3)))))
    off=t.n('ShaderNodeVectorMath',operation='MULTIPLY_ADD');t.set(off,0,t.noise(ob,4,out=1));off.inputs[1].default_value=(.10,.10,.10);t.set(off,2,ob);v=off.outputs[0]
    t.bump(t.m('ADD',t.m('MULTIPLY',t.map(t.edge(v,7.5),0,.10,1,0),t.map(t.noise(ob,5,2),.42,.62)),t.m('MULTIPLY',t.map(t.edge(v,21),0,.12,.35,0),t.map(t.noise(ob,8,2),.48,.65))),.0022,.65)

def lump(vs,fs,c,s,seed,flat=.6,n=1):
    b=bmesh.new();bmesh.ops.create_icosphere(b,subdivisions=max(1,n),radius=1);e=Euler((R.uniform(0,6),R.uniform(0,6),R.uniform(0,6))).to_matrix();i0=len(vs)
    for v in b.verts: q=v.co*(1+.45*N3.noise(v.co*1.7+V((seed*3.1,seed*.7,0))));vs.append(V(c)+e@V((q.x,q.y,q.z*flat))*s)
    fs+=[tuple(i0+v.index for v in f.verts) for f in b.faces];b.free()
def crumbmat():
    m=D.materials.get('d22_面包渣')
    if not m: m=M('d22_面包渣',(.62,.38,.16),.85);q=NT(m);q.put('Base Color',q.mix(q.map(q.noise(q.geo('Position'),180,1),.4,.62),(.74,.52,.27),(.34,.15,.05)))
    return m
def table():
    up();cl=bvh(D.objects['亚麻桌布']);wm=D.materials['pr_dew']
    def z(x,y): p=TB.matrix_world@V((x,y,0));h=cl.ray_cast(V((p.x,p.y,1)),V((0,0,-1)));return h[0].z if h[0] else .455
    def bead(vs,fs,c,u,s,el=1):
        t=u.orthogonal().normalized();w=u.cross(t);i0=len(vs);n=9
        for rr,h in((1,0),(.86,.34),(.48,.56)): vs+=[c+t*s*rr*math.cos(2*PI*i/n)+w*s*rr*el*math.sin(2*PI*i/n)+u*s*h for i in range(n)]
        vs.append(c+u*s*.62);fs+=[(i0+j*n+i,i0+j*n+(i+1)%n,i0+(j+1)*n+(i+1)%n,i0+(j+1)*n+i) for j in range(2) for i in range(n)]+[(i0+2*n+i,i0+2*n+(i+1)%n,i0+3*n) for i in range(n)]
    vs=[];fs=[]
    for k in range(230):
        a=R.uniform(0,6.28);r=abs(R.gauss(0,.085))+.10*(k%3==0);x,y=.17+r*math.cos(a)*1.4,.13+r*math.sin(a)
        if k%4==0: x,y=R.uniform(-.45,.5),R.uniform(-.33,.33)
        if abs(x)>.62 or abs(y)>.35: continue
        s=min(.0034,.0005+R.expovariate(1400));lump(vs,fs,(x,y,z(x,y)+s*.4),s,k)
    mesh('d22_桌上渣',vs,fs,crumbmat(),False,TB);vs=[];fs=[]
    for k in range(70):
        a=R.uniform(0,6.28);r=.070+abs(R.gauss(0,.035));x,y=-.47+r*math.cos(a),.20+r*math.sin(a)
        if y>.36 or x<-.63: continue
        bead(vs,fs,V((x,y,z(x,y))),V((0,0,1)),R.uniform(.0006,.0024))
    mesh('d22_桌布水珠',vs,fs,wm,True,TB);bk=D.objects['pr_ice_bucket'];prof=[(.036,.0855),(.06,.0885),(.10,.0925),(.15,.0965),(.186,.0992)];vs=[];fs=[]
    for k in range(1500):
        zz=.038+.140*R.random()**1.5;a=R.uniform(0,6.28);s=min(.0026,.0004+R.expovariate(1700));u=V((math.cos(a),math.sin(a),0));c=u*(float(np.interp(zz,[p[0] for p in prof],[p[1] for p in prof]))+.0001);c.z=zz;bead(vs,fs,c,u,s)
    mesh('d22_桶壁水珠',vs,fs,wm,True,bk)
    m=M('d22_咖啡印',(.11,.042,.013),.28);t=NT(m);t.put('Alpha',t.m('MULTIPLY',t.attr('a'),t.map(t.noise(t.crd(),260,3,.6),.30,.62,.25,1)));prof=[(.0412,.0520),(.0416,.0560),(.0419,.0590),(.0421,.0606),(.0412,.06135),(.0401,.0600),(.0397,.0560),(.0393,.0520)];fa=[0,.35,.8,1,1,.9,.45,0]
    for ci,e in enumerate([o for o in D.objects if o.type=='EMPTY' and o.name.startswith('pr_cup.')]):
        vs=[];fs=[];al=[]
        for a0,wd,st in((R.uniform(-2.4,-.9),R.uniform(.28,.42),R.uniform(.55,.85)),(R.uniform(1.2,2.2),.22,.35 if ci%2 else 0)):
            if not st: continue
            i0=len(vs);n=22;q=len(prof)
            for i in range(n+1):
                u=i/n*2-1;a=a0+u*wd
                for (r,zz),f in zip(prof,fa): rr=r+(.00012 if r>.0405 else -.00012);vs.append((rr*math.cos(a),rr*math.sin(a),zz+(.0001 if zz>.0605 else 0)));al.append(f*st*(1-abs(u)**2.5)*(.75+.5*N3.noise(V((u*3,zz*200,ci)))))
            fs+=[(i0+i*q+j,i0+(i+1)*q+j,i0+(i+1)*q+j+1,i0+i*q+j+1) for i in range(n) for j in range(q-1)];pr=[(.0421,.0603),(.0418,.058),(.0407,.049),(.0398,.040),(.0385,.031),(.0365,.022)];L=R.randint(3,6);i0=len(vs);ad=a0+R.uniform(-.5,.5)*wd
            for k in range(L*3):
                zz=.0600-(.0600-pr[L-1][1])*k/(L*3-1);r=float(np.interp(zz,[p[1] for p in pr][::-1],[p[0] for p in pr][::-1]))+.00016;w=.010+.020*(k/(L*3-1))**4
                for s,f in((-1,0),(-.4,.8),(.4,.8),(1,0)): a=ad+s*w+.006*math.sin(k*.9);vs.append((r*math.cos(a),r*math.sin(a),zz));al.append(f*(.55 if k<L*3-1 else 0))
            fs+=[(i0+k*4+j,i0+(k+1)*4+j,i0+(k+1)*4+j+1,i0+k*4+j+1) for k in range(L*3-1) for j in range(3)]
        o=mesh('d22_杯口印',vs,fs,m,True,e);vcol(o,'a',np.clip(al,0,1));o.visible_shadow=False

def curve(n,pts,r,m,par=None):
    c=D.curves.new(n,'CURVE');c.dimensions='3D';c.bevel_depth=r;c.bevel_resolution=3;c.resolution_u=8;sp=c.splines.new('NURBS');sp.points.add(len(pts)-1);sp.use_endpoint_u=True;sp.order_u=4
    for a,p in zip(sp.points,pts): a.co=(*p,1)
    c.materials.append(m);return link(D.objects.new(n,c),par)
def box(n,s,loc,m,bev=.002,rz=0,par=None):
    b=bmesh.new();bmesh.ops.create_cube(b,size=1);bmesh.ops.scale(b,vec=s,verts=b.verts);bmesh.ops.bevel(b,geom=b.edges[:],offset=min(bev,min(s)*.45),segments=3,profile=.5,affect='EDGES');me=D.meshes.new(n);b.to_mesh(me);b.free();me.materials.append(m);me.shade_smooth();me.set_sharp_from_angle(angle=.6);o=link(D.objects.new(n,me),par);o.location=loc;o.rotation_euler[2]=rz;return o
def floor():
    vs=[];fs=[]
    for k in range(380):
        x,y=(R.gauss(.45,.75),R.gauss(-1.45,.38)) if k%3 else (R.uniform(-1.9,2.6),R.uniform(-2.0,.7))
        if not(-2.3<x<2.8 and -2.6<y<.8) or near_pap(x,y): continue
        s=min(.0042,.0008+R.expovariate(1000));lump(vs,fs,(x,y,rug_h(x,y)+.0052),s,k)
    mesh('d22_毯上渣',vs,fs,crumbmat(),False);ln=M('d22_线头',(.80,.76,.68),.9);dk=M('d22_深线头',(.05,.05,.06),.8)
    for k in range(34):
        x,y=R.uniform(-1.7,2.3),R.uniform(-1.95,.6)
        if near_pap(x,y): continue
        a=R.uniform(0,6);P=[];p=V((x,y))
        for i in range(6): a+=R.uniform(-1.1,1.1);p=p+V((math.cos(a),math.sin(a)))*.006;P.append((p.x,p.y,rug_h(p.x,p.y)+.0068+R.uniform(0,.002)))
        curve('d22_线头',P,.00022,ln if k%3 else dk)
    pm=[D.materials[n] for n in('pr_paper_map2','pr_paper_map3','pr_paper_map1') if n in D.materials]
    for k,(x,y) in enumerate(((-1.12,-1.36),(1.98,-1.36),(-2.02,-.62),(1.72,.62))): crumple(11+k*3,pm[k%len(pm)],(x,y,rug_h(x,y)+.002),.030+.003*(k%2))
    yl=M('d22_铅笔漆',(.62,.30,.03),.33,Coat_Weight=.4);wd=M('d22_铅笔木',(.74,.52,.31),.7);gp=M('d22_石墨',(.045,.045,.05),.35);px,py=-1.36,-.46;L=.098;r=.0036;vs=[]
    for x,q in((-L/2,r),(L/2-.017,r),(L/2-.004,.0010),(L/2,.0002)): vs+=[(x,q*math.cos(PI*i/3),q*math.sin(PI*i/3)) for i in range(6)]
    o=mesh('d22_铅笔头',vs,[(j*6+i,j*6+(i+1)%6,(j+1)*6+(i+1)%6,(j+1)*6+i) for j in range(3) for i in range(6)]+[tuple(range(6))[::-1]],[yl,wd,gp],False)
    for i,p in enumerate(o.data.polygons): p.material_index=0 if i<6 else 1 if i<12 else 2 if i<18 else 1
    o.location=(px,py,rug_h(px,py)+.0085);o.rotation_euler=(.2,.02,2.3)
    for k in range(13):
        vs=[];n=26;tn=R.uniform(.45,.95)*2*PI;w=R.uniform(.004,.007);sc=R.uniform(.8,1.3)
        for i in range(n+1):
            a=tn*i/n;rf=.0004*abs(math.sin(a*5))
            for t_ in(0,.8,1): rr=(.0035+t_*w+rf*t_)*sc;vs.append((rr*math.cos(a),rr*math.sin(a),(t_*w*.55+a*.0004+.0006*math.sin(a*3)*t_)*sc))
        o=mesh('d22_铅笔屑',vs,srf(n+1,3),[wd,yl])
        for i,p in enumerate(o.data.polygons): p.material_index=i%2
        o.modifiers.new('s','SOLIDIFY').thickness=.00018;x,y=px+.05+R.gauss(0,.045),py-.05+R.gauss(0,.04);o.location=(x,y,rug_h(x,y)+.0065);o.rotation_euler=(R.uniform(-1.2,1.2),R.uniform(-1.2,1.2),R.uniform(0,6))

    fo=M('d22_零食袋',(.72,.10,.05),.24,Coat_Weight=.5,Coat_Roughness=.12);t=NT(fo);u=t.xyz(t.crd('UV'));c=t.mix(t.m('MULTIPLY',t.map(u[1],.30,.31),t.map(u[1],.62,.61)),(.70,.055,.030),(.88,.62,.16));c=t.mix(t.map(t.m('ABSOLUTE',t.m('SUBTRACT',u[1],.46)),.055,.050),c,(.93,.86,.68));c=t.mix(t.map(t.m('ABSOLUTE',t.m('SUBTRACT',u[1],.5)),.472,.476),c,(.75,.75,.76));f_=t.geo('Backfacing');t.put('Base Color',t.mix(f_,c,(.74,.74,.76)));t.put('Metallic',t.m('MULTIPLY_ADD',f_,.85,.1));t.bump(t.map(t.edge(t.crd('UV'),9),0,.12,1,0),.0016,.6);n1,n2=40,56;vs=[];fs=[];N_=(n1+1)*(n2+1)
    for sd in(0,1):
        for j in range(n2+1):
            for i in range(n1+1):
                a=(i/n1-.5)*2;b_=(j/n2-.5)*2;ed=max(0,1-a**4)*max(0,1-b_**8);z=(.026*ed**.7*(.75+.5*N3.noise(V((a*1.3,b_*1.6,3))))+ed*(.0065*abs(N3.noise(V((a*3+b_*2,b_*4,1))))+.0035*N3.noise(V((a*8,b_*9,0))))) if sd==0 else .0008+.002*ed*abs(N3.noise(V((a*3,b_*4,6))));op=max(0,b_-.72)/.28;z+=.020*op*max(0,1-a*a)*(sd==0);vs.append((a*.075*(1-.04*ed),b_*.105,z))
        fs+=[(q if sd==0 else q[::-1]) for q in [(sd*N_+j*(n1+1)+i,sd*N_+j*(n1+1)+i+1,sd*N_+(j+1)*(n1+1)+i+1,sd*N_+(j+1)*(n1+1)+i) for j in range(n2) for i in range(n1)]]
    o=mesh('d22_零食袋',vs,fs,fo);ul=o.data.uv_layers.new()
    for l in o.data.loops: k=l.vertex_index%N_;ul.data[l.index].uv=((k%(n1+1))/n1,(k//(n1+1))/n2)
    o.location=(-1.04,-1.74,rug_h(-1.04,-1.74)+.0062);o.rotation_euler=(0,0,.65)

    wt=M('d22_白线',(.74,.73,.69),.45);mt=M('d22_插头铁',(.72,.71,.69),.25,1);P=[(2.75,-3.452,.30),(2.75,-3.43,.27),(2.72,-3.40,.10),(2.66,-3.33,.004),(2.42,-3.22,.004),(2.02,-3.06,.004),(1.98,-2.70,.004),(2.10,-2.42,.004),(2.02,-2.28,.004),(1.90,-2.24,.006),(1.95,-2.16,.006),(2.06,-2.18,.007),(2.05,-2.06,.010)];P=[(x,y,z if y<-2.79 else rug_h(x,y)+.0065) for x,y,z in P];curve('d22_充电线',P,.0017,wt);box('d22_充电头',(.030,.034,.030),(2.75,-3.474,.300),wt,.004)
    a=math.atan2(P[-1][1]-P[-2][1],P[-1][0]-P[-2][0]);e=V(P[-1]);d=V((math.cos(a),math.sin(a),0));box('d22_线头壳',(.017,.0085,.0050),e+d*.007,wt,.0015,a);box('d22_线头铁',(.0068,.0082,.0024),e+d*.0185,mt,.0010,a)
def mags():
    for o in D.collections['杂志'].objects:
        if o.parent is None and 0<o.matrix_world.translation.x<1: o.delta_location=(0,0,-.148)

def crystal():
    t=NT(D.materials['rm_水晶']);g=next(n for n in t.t.nodes if n.type=='BSDF_GLASS');to=[l.to_socket for l in g.outputs[0].links];g.inputs['Color'].default_value=(1,.02,.02,1);g.inputs['IOR'].default_value=1.585;prev=g.outputs[0]
    for c,i in(((.02,1,.02,1),1.605),((.02,.02,1,1),1.632)): q=t.n('ShaderNodeBsdfGlass');q.inputs['Color'].default_value=c;q.inputs['IOR'].default_value=i;q.inputs['Roughness'].default_value=0;a=t.n('ShaderNodeAddShader');t.t.links.new(prev,a.inputs[0]);t.t.links.new(q.outputs[0],a.inputs[1]);prev=a.outputs[0]
    pos=t.geo('Position');du=t.m('MULTIPLY',t.map(t.xyz(t.geo('Normal'))[2],.15,.9),t.map(t.noise(pos,42,4,.65),.38,.68,.04,.30));df=t.n('ShaderNodeBsdfDiffuse');df.inputs[0].default_value=(.52,.47,.40,1);x=t.n('ShaderNodeMixShader');t.set(x,0,du);t.t.links.new(prev,x.inputs[1]);t.t.links.new(df.outputs[0],x.inputs[2])
    for s in to: t.t.links.new(x.outputs[0],s)
def wear():
    src=D.materials['rm_线脚漆']
    def swap(pre,new):
        for o in D.objects:
            if o.type=='MESH' and o.name.startswith(pre):
                for i,q in enumerate(o.data.materials):
                    if q==src: o.data.materials[i]=new
    a=src.copy();a.name='d22_踢脚旧漆';t=NT(a);p=t.geo('Position');s=t.xyz(p);c=t.get('Base Color');c=t.mix(1.,c,(.82,.82,.82),'MULTIPLY');kick=t.m('MULTIPLY',t.map(t.noise(t.scale(p,(3.2,3.2,46)),6,5,.65),.54,.66),t.map(t.noise(p,1.9,3),.40,.62));c=t.mix(t.m('MULTIPLY',kick,.55),c,(.12,.105,.09));c=t.mix(t.m('MULTIPLY',t.map(s[2],.12,.015),t.map(t.noise(p,7,5),.35,.7,.15,.62)),c,(.30,.26,.21));chip=t.m('MULTIPLY',t.map(t.noise(p,34,4,.7),.655,.67),t.map(s[2],.03,.10,1,0));c=t.mix(chip,c,(.34,.21,.11));c=t.mix(t.m('MULTIPLY',t.map(t.xyz(t.geo('Normal'))[2],.6,.95),.45),c,(.40,.37,.33));t.put('Base Color',c);t.bump(chip,-.0008,.8);swap('踢脚',a)
    b=src.copy();b.name='d22_门旧漆';t=NT(b);p=t.crd();s=t.xyz(p);c=t.get('Base Color');c=t.mix(1.,c,(.85,.85,.85),'MULTIPLY');cb=t.n('ShaderNodeCombineXYZ');t.set(cb,0,t.m('MULTIPLY',s[0],1.5));t.set(cb,2,s[2]);hd=t.n('ShaderNodeVectorMath',operation='DISTANCE');t.set(hd,0,cb.outputs[0]);hd.inputs[1].default_value=(.56,0,-.06);c=t.mix(t.m('MULTIPLY',t.map(hd.outputs['Value'],.26,.03),t.map(t.noise(p,16,5,.6),.32,.68,.08,.5)),c,(.36,.31,.25));kick=t.m('MULTIPLY',t.map(t.noise(t.scale(p,(4,1,40)),5,5,.65),.53,.67),t.map(s[2],-1.02,-.88,1,0));c=t.mix(t.m('MULTIPLY',kick,.6),c,(.10,.09,.08));c=t.mix(t.map(t.noise(p,2.3,5),.48,.75,0,.20),c,(.60,.54,.44));t.put('Base Color',c);swap(('卧室门扇','房门扇'),b)
    t=NT(D.materials['rm_旧黄铜'])
    if not t.p.inputs['Base Color'].is_linked:
        p=t.crd();n=t.noise(p,34,6,.65,.4);c=t.mix(t.map(n,.44,.68,0,.80),(.62,.42,.17),(.20,.115,.045));c=t.mix(t.m('MULTIPLY',t.map(n,.62,.74),t.map(t.noise(p,140,3),.45,.62)),c,(.16,.17,.10));t.put('Base Color',c);t.put('Roughness',t.m('ADD',t.get('Roughness'),t.map(n,.44,.68,0,.22),None,True))
    def shade(mn,vec,sc,lo,hi,dist=1.3):
        t=NT(D.materials[mn]);p=t.crd();k=t.map(t.noise(t.scale(p,vec),sc,4,.6,dist),.36,.64,lo,hi);cc=t.n('ShaderNodeCombineColor');[t.set(cc,i,k) for i in range(3)];t.put('Base Color',t.mix(1.,t.get('Base Color'),cc.outputs[0],'MULTIPLY'));return t,p
    t,p=shade('rm_浅灰丝绒',(1.5,3.4,2.4),2.1,.62,1.45);t.bump(t.noise(p,9,4,.6,.8),.006,.35);t.put('Sheen Weight',.6);t.bump(t.noise(p,1400,2),.0004,.5)
    t,p=shade('rm_羊绒毯',(1,2.2,1),5,.80,1.16);t.bump(t.noise(p,520,4,.75),.0011,.8);pl=t.map(t.noise(p,190,2,.5),.66,.72);t.bump(pl,.0016,.7);t.put('Base Color',t.mix(t.m('MULTIPLY',pl,.5),t.get('Base Color'),(.66,.56,.43)));t.put('Sheen Weight',1.);t.put('Sheen Roughness',.35)

    for mn,k in(('pr_ph_ivory',1.),('pr_phkey_ivory',.8)):
        t=NT(D.materials[mn]);p=t.crd();c=t.get('Base Color');c=t.mix(t.map(t.noise(p,14,4),.35,.7,.1,.6),c,t.mix(1.,c,(.93,.83,.62),'MULTIPLY'));c=t.mix(t.m('MULTIPLY',t.map(t.noise(p,55,5,.7),.52,.72),.4*k),c,(.20,.165,.12));c=t.mix(t.m('MULTIPLY',t.map(t.xyz(t.geo('Normal'))[2],.7,1),t.map(t.noise(p,300,3,.7),.5,.72,0,.35)),c,(.45,.42,.37));t.put('Base Color',c);t.put('Roughness',t.map(t.noise(p,34,5),.35,.7,.20,.48))

    t=NT(D.materials['stool_leather']);p=t.crd();s=t.xyz(p);rr=t.n('ShaderNodeVectorMath',operation='LENGTH');t.set(rr,0,t.scale(p,(1,1,0)));cen=t.map(rr.outputs['Value'],.15,.03);wn=t.m('MULTIPLY',cen,t.map(t.noise(p,22,5,.65),.30,.62));ck=t.map(t.edge(t.scale(p,(1,1,1)),170),.0,.05,1,0);ck=t.m('MULTIPLY',ck,t.map(t.noise(p,16,3),.44,.60));c=t.mix(wn,(.060,.013,.011),(.17,.062,.040));c=t.mix(t.m('MULTIPLY',ck,.8),c,(.26,.15,.10));t.put('Base Color',c);t.put('Roughness',t.m('SUBTRACT',.52,t.m('MULTIPLY',wn,.26)));t.bump(ck,-.0007,.8);t.bump(t.edge(p,560),.00025,.6)
    t=NT(D.materials['stool_ebony']);p=t.crd();sc=t.m('MAXIMUM',t.map(t.noise(t.scale(p,(1,1,40)),14,4),.64,.70),t.map(t.noise(p,46,5,.7),.63,.68));t.put('Base Color',t.mix(t.m('MULTIPLY',sc,.7),(.012,.010,.009),(.16,.085,.04)));t.put('Roughness',t.m('ADD',t.map(t.noise(p,12,4),.35,.7,.14,.34),t.m('MULTIPLY',sc,.3)))

def hall():
    t=NT(D.materials['rm_缝']);p=t.geo('Position');t.put('Base Color',t.mix(t.map(t.noise(p,9,6,.65),.35,.68),(.16,.14,.115),(.045,.038,.032)));sm=M('d22_盐渍',(.72,.71,.68),.75);t=NT(sm);t.put('Alpha',t.m('MULTIPLY',t.attr('a'),t.map(t.noise(t.geo('Position'),75,5,.7),.34,.66,.05,.75)));na=72
    for k,(x,y,r,asp,rt) in enumerate(((7.05,.62,.16,1.4,.3),(6.55,-.70,.11,1.2,1.1),(5.95,.62,.13,1.5,2.),(7.42,-.62,.12,1.,0),(5.35,-.55,.09,1.3,.7),(6.95,-.35,.07,1.2,2.4),(5.62,.86,.17,1.3,.2),(6.35,1.05,.10,1.,.4))):
        vs=[];al=[];pf=((1,0),(.975,1),(.94,.55),(.86,.16),(.6,.05),(.05,.02));sd=k*1.7+1
        for q,a_ in pf:
            for i in range(na): a=2*PI*i/na;rr=r*q*(1+.24*N3.noise(V((math.cos(a)*1.4+sd,math.sin(a)*1.4,sd*.37)))+.11*N3.noise(V((math.cos(a)*4+sd,math.sin(a)*4,3))));X_,Y_=rr*math.cos(a)*asp,rr*math.sin(a);vs.append((x+X_*math.cos(rt)-Y_*math.sin(rt),y+X_*math.sin(rt)+Y_*math.cos(rt),.0002+k*.00002));al.append(a_)
        o=mesh('d22_盐渍',vs,[(j*na+i,j*na+(i+1)%na,(j+1)*na+(i+1)%na,(j+1)*na+i) for j in range(5) for i in range(na)],sm);vcol(o,'a',al);o.visible_shadow=False
    w=water()
    for k,(x,y,r,asp,rt) in enumerate(((5.72,.84,.075,1.5,.35),(5.36,.80,.034,1.2,1.),(5.90,.74,.017,1.,0),(7.38,.78,.085,1.3,.9),(7.52,.62,.030,1.1,0),(7.22,.90,.016,1,0),(6.62,.92,.012,1,0))): puddle('d22_化雪水',x,y,r,k*2.3+5,w,.0004,asp,rt)
    vs=[];fs=[]
    for k in range(70):
        c=R.choice(((5.62,.80,.15),(7.35,.75,.16),(7.35,.75,.16),(4.16,2.32,.09)));x,y=R.gauss(c[0],c[2]),R.gauss(c[1],c[2]*.7);s=R.uniform(.0010,.0036)*(.6 if c[0]<5 else 1);i0=len(vs);n=12
        if y>1.5 and c[0]>5 or x>7.6: continue
        for rr,h in((1,0),(.95,.25),(.65,.46)): vs+=[(x+s*rr*math.cos(2*PI*i/n),y+s*rr*math.sin(2*PI*i/n),.0004+s*h) for i in range(n)]
        vs.append((x,y,.0004+s*.55));fs+=[(i0+j*n+i,i0+j*n+(i+1)%n,i0+(j+1)*n+(i+1)%n,i0+(j+1)*n+i) for j in range(2) for i in range(n)]+[(i0+2*n+i,i0+2*n+(i+1)%n,i0+3*n) for i in range(n)]
    mesh('d22_水点',vs,fs,w)
    for n in('rm_白大理石','rm_黑大理石'):
        t=NT(D.materials[n]);p=t.geo('Position');path=t.map(t.m('ABSOLUTE',t.xyz(p)[1]),.15,.75,1,0);sc=t.m('MAXIMUM',t.map(t.noise(t.scale(p,(1,60,1)),9,3),.66,.72),t.map(t.noise(t.scale(p,(55,1.5,1)),8,3),.67,.73));t.put('Roughness',t.m('ADD',t.get('Roughness'),t.m('ADD',t.m('MULTIPLY',path,t.map(t.noise(p,5,5),.35,.7,.02,.16)),t.m('MULTIPLY',sc,.16)),None,True));t.put('Base Color',t.mix(t.m('MULTIPLY',path,t.map(t.noise(p,3.3,6,.65),.46,.72,0,.35)),t.get('Base Color'),(.30,.27,.23)))

    box('d22_门槛石',(.115,.876,.010),(4.560,2.30,.0004),D.materials['rm_白大理石'],.004)
def window():
    sn=M('d22_雪',(.90,.93,.98),.65,Subsurface_Weight=.5,Subsurface_Radius=(.02,.028,.04));t=NT(sn);t.bump(t.noise(t.crd(),70,5,.7),.004,.6)
    for w,(y0,y1) in enumerate(((-2.50,-.80),(.80,2.50))):
        nu,nv=120,14;vs=[];fs=[]
        for i in range(nu+1):
            y=y0+(y1-y0)*i/nu;H=.165+.050*N3.noise(V((y*1.7,w*5,1)))+.028*N3.noise(V((y*6,w*5,2)))+.07*max(0,1-min(i,nu-i)/16)**2
            for j in range(nv+1): v=j/nv;vs.append((-4.667-.19*v,y,.055+max(.004,H)*max(0,1-v**2.2)**.6*(.94+.10*N3.noise(V((y*14,v*4,w))))))
        i0=len(vs);vs+=[(-4.667,y0+(y1-y0)*i/nu,.03) for i in range(nu+1)];fs=[(i*(nv+1)+j,(i+1)*(nv+1)+j,(i+1)*(nv+1)+j+1,i*(nv+1)+j+1) for i in range(nu) for j in range(nv)]+[(i0+i,i0+i+1,(i+1)*(nv+1),i*(nv+1)) for i in range(nu)];mesh('d22_窗外积雪',vs,fs,sn)
for f in(rug,cloth,table,floor,mags,crystal,wear,hall,window): try_(f)
