
import sys,os; ROOT=os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../..')); sys.path.insert(0,ROOT+'/cluster/lib')
import bpy,bmesh,math,random; import text3d as T, s20, look; from mathutils import Vector,Matrix,Euler,Quaternion
import numpy as np
N=300; S=s20.begin(N,exposure=.45); D=bpy.data; pi=math.pi
COL=D.collections.new('TAKE_2004'); S.collection.children.link(COL)
def V(*a): return Vector(a)
def smf(a,b,x): t=max(0,min(1,(x-a)/(b-a))); return t*t*(3-2*t)

def _h(ix,iy,sd):
    n=(ix.astype('i8')*374761393+iy.astype('i8')*668265263+sd*982451653)&0xffffffff; n=((n^(n>>13))*1274126177)&0xffffffff; return ((n^(n>>16))&0xffff)/65535.
def fbm(x,y,sc,sd=0,oc=4,ga=.5):
    x,y=np.asarray(x,'f8')/sc,np.asarray(y,'f8')/sc; o=0;a=1;t=0
    for i in range(oc):
        ix,iy=np.floor(x),np.floor(y); u,v=x-ix,y-iy; u=u*u*(3-2*u); v=v*v*(3-2*v)
        o=o+a*((_h(ix,iy,sd+i)*(1-u)+_h(ix+1,iy,sd+i)*u)*(1-v)+(_h(ix,iy+1,sd+i)*(1-u)+_h(ix+1,iy+1,sd+i)*u)*v); t+=a;a*=ga;x=x*2.03+7.1;y=y*2.03+3.7
    return o/t
def sm(a,b,x): t=np.clip((np.asarray(x,'f8')-a)/(b-a),0,1); return t*t*(3-2*t)
def npmesh(name,v,f,attrs=None,mats=(),col=COL,smooth=True):
    me=D.meshes.new(name); v=np.asarray(v,'f'); f=np.asarray(f,'i4'); k=f.shape[1]; me.vertices.add(len(v)); me.vertices.foreach_set('co',v.ravel()); me.loops.add(f.size); me.loops.foreach_set('vertex_index',f.ravel())
    me.polygons.add(len(f)); me.polygons.foreach_set('loop_start',np.arange(0,f.size,k,dtype='i4')); me.update(calc_edges=True); me.polygons.foreach_set('use_smooth',[smooth]*len(f))
    for n,a in (attrs or {}).items(): at=me.attributes.new(n,'FLOAT','POINT'); at.data.foreach_set('value',np.asarray(a,'f'))
    for m in mats: me.materials.append(m)
    o=D.objects.new(name,me); col.objects.link(o); return o

class Mt:
    def __init__(s,name): s.m=D.materials.new(name); s.m.use_nodes=True; s.t=s.m.node_tree; s.t.nodes.clear(); s.o=s.n('OutputMaterial')
    def n(s,t,*ins,out=0,**kw):
        x=s.t.nodes.new('ShaderNode'+t)
        for k,v in kw.items():
            if k[0].isupper(): s.set(x.inputs[k.replace('_',' ')],v)
            else: setattr(x,k,v)
        for i,v in enumerate(ins):
            if v is not None: s.set(x.inputs[i],v)
        return x
    def set(s,sock,v):
        if hasattr(v,'outputs'): v=v.outputs[0]
        if hasattr(v,'is_output'): s.t.links.new(v,sock)
        else: sock.default_value=(*v,1) if isinstance(v,tuple) and len(v)==3 and sock.type=='RGBA' else v
    def math(s,op,a,b=None,c=None,clamp=False): return s.n('Math',a,b,c,operation=op,use_clamp=clamp).outputs[0]
    def noise(s,vec,scale,det=4,rough=.55,**k): return s.n('TexNoise',Vector=vec,Scale=scale,Detail=det,Roughness=rough,**k).outputs[0]
    def attr(s,a): return s.n('Attribute',attribute_name=a).outputs['Fac']
    def ramp(s,f,*st):
        x=s.n('ValToRGB',f); e=x.color_ramp.elements
        while len(e)<len(st): e.new(.5)
        for q,(p,c) in zip(e,st): q.position=p; q.color=(*c,1) if len(c)==3 else c
        return x.outputs[0]
    def mix(s,f,a,b):
        x=s.n('Mix',data_type='RGBA'); s.set(x.inputs[0],f); s.set(x.inputs[6],a); s.set(x.inputs[7],b); return x.outputs[2]
    def bump(s,h,dist,st=1,nrm=None):
        x=s.n('Bump',Strength=st,Distance=dist,Height=h)
        if nrm: s.set(x.inputs['Normal'],nrm)
        return x.outputs[0]
    def time(s,per=1.):
        """render script"""
        x=s.n('Value'); q=x.outputs[0]
        for f in (1,N): q.default_value=f/30*per; q.keyframe_insert('default_value',frame=f)
        for fc in T._fc(s.t):
            for k in fc.keyframe_points: k.interpolation='LINEAR'
        return q
    def end(s,x): s.t.links.new(x.outputs[0] if hasattr(x,'outputs') else x,s.o.inputs[0]); return s.m
def lamp(name,typ,loc,W,col,aim=None,par=None,**k):
    l=D.lights.new(name,typ); l.energy=W; l.color=col; o=D.objects.new(name,l); COL.objects.link(o); o.location=loc
    if aim is not None: o.rotation_euler=(Vector(aim)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
    for a,v in k.items(): setattr(l,a,v)
    if par: o.parent=par
    return o
def linkeys(o,path=None): T._interp(o,'LINEAR',path=path)

def hide(c,v=True):
    c=D.collections.get(c)
    if c: c.hide_render=v
for c in ('店内_里间','店内_春天','灯_里间日光灯','灯_春天','灯_手电','寿板','寿板_蓝布'): hide(c)
D.objects['灯_寿品店_漏光'].hide_render=True
for o in D.objects:
    p=o.matrix_world.translation
    if o.name.startswith(('垃圾袋','纸箱')) and 2<p.x<8 and -4.2<p.y<-2: o.hide_render=True
    if o.name.startswith('热气'): o.hide_render=True
    if o.name.startswith('雪块') and 3<p.x<14 and -5<p.y<-2.8: o.hide_render=True

FL=[(1,0),(271,0),(272,.55),(274,.0),(281,.0),(282,.8),(283,.12),(285,.0),(290,0),(291,1.),(293,.25),(295,.9),(N,1.)]
for k_ in ('前1','前2'):
    l_=D.lights['日光灯_'+k_]; e0=l_.energy; b_=next(n for n in D.materials[f'日光灯_{k_}_管'].node_tree.nodes if n.type in('BSDF_PRINCIPLED','EMISSION')); q_=b_.inputs['Emission Strength' if b_.type=='BSDF_PRINCIPLED' else 'Strength']; e1=q_.default_value
    if q_.links: print('LOG tube linked',k_); D.materials[f'日光灯_{k_}_管'].node_tree.links.remove(q_.links[0]); e1=max(e1,8)
    for f,v in FL:
        v=v if k_=='前1' else 0
        l_.energy=e0*v*.8; l_.keyframe_insert('energy',frame=f); q_.default_value=e1*v; q_.keyframe_insert('default_value',frame=f)
    for d_ in (l_,D.materials[f'日光灯_{k_}_管'].node_tree):
        for fc in T._fc(d_):
            for kp in fc.keyframe_points: kp.interpolation='CONSTANT'

w=S.world.node_tree; bg=next(n for n in w.nodes if n.type=='BACKGROUND'); bg.inputs['Strength'].default_value=1.
for l_ in list(bg.inputs['Color'].links): w.links.remove(l_)
g_=w.nodes.new('ShaderNodeTexCoord'); z_=w.nodes.new('ShaderNodeSeparateXYZ'); r_=w.nodes.new('ShaderNodeValToRGB'); w.links.new(g_.outputs['Generated'],z_.inputs[0]); w.links.new(z_.outputs[2],r_.inputs[0]); w.links.new(r_.outputs[0],bg.inputs['Color'])
r_.color_ramp.elements[0].position=0.; r_.color_ramp.elements[0].color=(.0105,.0085,.0078,1); r_.color_ramp.elements[1].position=.5; r_.color_ramp.elements[1].color=(.0036,.0038,.0052,1)
for i,k in enumerate((.0,.0,.06,.0,1.)): D.lights[f'灯_路灯_{i}'].energy=2100*k; D.lights[f'灯_路灯_{i}'].color=(.70,.84,1.)
for n_ in ('路灯杆4','灯_路灯_4'): D.objects[n_].location.x-=8.5
D.lights['灯_路灯_2'].energy=420; D.lights['灯_路灯_2'].color=(1.,.52,.18)
for n_ in ('灯_远处_右','灯_远处_左'): D.lights[n_].energy=90
D.lights['灯_面包店_顶'].energy=12; D.lights['灯_面包店_顶'].color=(1.,.30,.09); D.lights['灯_面包店_窗'].energy=10; D.lights['灯_面包店_溢光'].energy=4; D.lights['灯_面包店_溢光'].color=(1.,.36,.12)

def crom(P,n):
    P=np.array(P); k=len(P); u=np.linspace(0,k,n,endpoint=False); i=u.astype(int); t=(u-i)[:,None]; a,b,c,d=P[(i-1)%k],P[i%k],P[(i+1)%k],P[(i+2)%k]
    return .5*((2*b)+(-a+c)*t+(2*a-5*b+4*c-d)*t*t+(-a+3*b-3*c+d)*t**3)
PROF=[(.0080,.0004),(.0071,.0018),(.0067,.0040),(.0066,.0064),(.0069,.0086),(.0078,.0104),(.0096,.0122),(.0125,.0142),(.0165,.0163),(.0215,.0182),(.0280,.0192),(.0345,.0184),(.0402,.0158),(.0442,.0122),(.0457,.0084),(.0438,.0042),(.0385,.0012),(.029,.0003),(.0195,.0),(.0120,.0)]
def crust_mat():
    m=Mt('GB_crust'); o=m.n('TexCoord').outputs['Object']; b=m.attr('bake'); cr=m.attr('crumb'); fl=m.attr('flour')
    def pic(fn,sc):
        im=D.images.load(os.path.join(os.path.dirname(os.path.abspath(__file__)),fn)); mp=m.n('Mapping',Vector=o); mp.inputs['Scale'].default_value=(sc,sc,sc); mp.inputs['Location'].default_value=(.37,.21,.1); x=m.n('TexImage',Vector=mp.outputs[0]); x.image=im; x.projection='BOX'; x.projection_blend=.35; return x.outputs[0]
    ph=pic('crust.jpg',10.5); cp=pic('crumb.jpg',95.); lum=m.n('RGBToBW',ph).outputs[0]
    k=m.math('ADD',b,m.math('ADD',m.math('MULTIPLY',m.math('SUBTRACT',m.noise(o,420,6,.65),.5),.30),m.math('MULTIPLY',m.math('SUBTRACT',.30,lum),.7))); c=m.ramp(k,(.06,(.80,.65,.43)),(.28,(.72,.50,.255)),(.50,(.54,.29,.105)),(.70,(.31,.125,.038)),(.95,(.085,.032,.014)))
    c=m.mix(.42,c,m.n('Mix',data_type='RGBA',blend_type='MULTIPLY').outputs[2]); mm=c.node.inputs[7].links[0].from_node; mm.inputs[0].default_value=1; m.set(mm.inputs[6],m.ramp(k,(.06,(1.75,1.85,1.95)),(.5,(1.2,1.1,1.)),(.95,(.25,.18,.13)))); m.set(mm.inputs[7],ph)
    cc=m.ramp(m.math('ADD',m.math('MULTIPLY',m.noise(o,700,5,.6),.6),m.math('MULTIPLY',m.attr('pit'),.9)),(.2,(.80,.62,.38)),(.55,(.66,.45,.23)),(1.,(.33,.16,.06)))
    cc=m.mix(.5,cc,cp); c=m.mix(cr,c,cc); c=m.mix(m.math('MULTIPLY',fl,m.ramp(m.noise(o,900,5,.7),(.42,(0,0,0)),(.62,(1,1,1)))),c,(.82,.76,.66))
    h=m.math('ADD',m.math('MULTIPLY',m.noise(o,2600,4,.6),.35),m.noise(o,650,5,.62)); n=m.bump(lum,.0011,.8,m.bump(h,.00035,.7))
    rg=m.math('ADD',.50,m.math('ADD',m.math('MULTIPLY',cr,.35),m.math('MULTIPLY',m.noise(o,300,3),.25)))
    p=m.n('BsdfPrincipled',Base_Color=c,Roughness=rg,Normal=n,IOR=1.45);
    p.inputs['Coat Weight'].default_value=.06; p.inputs['Coat Roughness'].default_value=.38; return m.end(p)
def seed_mat():
    m=Mt('GB_seed'); o=m.n('TexCoord').outputs['Object']; c=m.ramp(m.math('ADD',m.attr('bake'),m.math('MULTIPLY',m.math('SUBTRACT',m.noise(o,900,3),.5),.3)),(.0,(.90,.80,.60)),(.45,(.84,.67,.42)),(.8,(.62,.38,.17)),(1.,(.30,.13,.045)))
    p=m.n('BsdfPrincipled',Base_Color=c,Roughness=.36,Normal=m.bump(m.noise(o,1800,3),.0002,.5)); return m.end(p)
CRUST,SEED=crust_mat(),seed_mat()
def bread(sd,nu=330,nv=300,seeds=330):
    R=np.random.default_rng(sd); pr=crom(PROF,nv); nxt=np.roll(pr,-1,0)-np.roll(pr,1,0); nr=np.stack([-nxt[:,1],nxt[:,0]],1); nr/=np.linalg.norm(nr,axis=1)[:,None]
    if nr[np.argmax(pr[:,1]),1]<0: nr=-nr
    a=np.linspace(0,2*pi,nu,endpoint=False); A,I=np.meshgrid(a,np.arange(nv)); r,z=pr[I,0],pr[I,1]; big=sm(.012,.03,r)
    k=1+(big*.075+(1-big)*.16)*(fbm(np.cos(A)*1.6+sd*7,np.sin(A)*1.6,1.,31,3)-.5)*2; r=r*k; x,y=r*np.cos(A),r*np.sin(A); z=z*(1+.5*(fbm(x+sd,y,.02,33+sd,2)-.5)*big)
    P=np.stack([x,y,z],-1).reshape(-1,3); Nn=np.stack([nr[I,0]*np.cos(A),nr[I,0]*np.sin(A),nr[I,1]],-1).reshape(-1,3); r0=pr[I,0].ravel(); z0=pr[I,1].ravel(); A=A.ravel()
    wall=(1-sm(.0082,.0105,r0))*sm(.0002,.0020,z0)*(1-sm(.0085,.0118,z0)); top=sm(.2,.6,Nn[:,2])*sm(.0085,.0115,r0); side=sm(.036,.045,r0)
    dsp=.0007*(fbm(A*8*0+P[:,0]+P[:,2]*.7,P[:,1]+P[:,2]*.4,.007,50+sd,4)-.5)*(1-wall)+.0011*(fbm(P[:,0],P[:,1],.016,60+sd,3)-.5)*top; bake=np.zeros(len(P)); pit=np.zeros(len(P))

    for i in range(54):
        q=.0125+.031*R.random()**.75; t=R.random()*6.283; c=np.array([q*math.cos(t),q*math.sin(t),np.interp(q,[.0096,.0125,.0215,.028,.0345,.0402,.0442],[.0122,.0142,.0182,.0192,.0184,.0158,.0122])]); rad=R.uniform(.0011,.0030) if i>16 else R.uniform(.0032,.0068); h=rad*R.uniform(.12,.30)
        d=np.linalg.norm((P-c)*(1,1,.8),axis=1)*(1+.25*(fbm(A*3,A*0+i,1.,70+i,2)-.5)+.5*(fbm(P[:,0]+i,P[:,1],.0035,170+i,2)-.5)); u=np.clip(1-(d/rad)**2,0,1); dsp+=h*u**.8*(1-wall); bake+=(.36*R.uniform(.1,1.2))*u*(1-wall)-.10*np.exp(-((d-rad*1.15)/(rad*.22))**2)

    for i in range(420):
        t=R.random()*6.283; zz=R.uniform(.0008,.0105); c=np.array([.0073*math.cos(t),.0073*math.sin(t),zz]); rad=R.uniform(.00035,.0010) if i>60 else R.uniform(.0010,.0019)
        d=np.linalg.norm((P-c)*(1,1,R.uniform(.7,1.3)),axis=1); u=np.clip(1-(d/rad)**2,0,1)*wall; dsp-=.42*rad*np.sqrt(u); pit=np.maximum(pit,u)
    dsp+=wall*.0008*(fbm(A*.0072*1.,z0,.0016,90+sd,4)-.5)
    nz=fbm(P[:,0]+.3,P[:,1],.013,80+sd,4)-.5; bake+=top*(.07+.55*nz+.62*np.clip(fbm(P[:,0]+sd,P[:,1],.021,82+sd,4)-.50,0,1)*2)+.22*side*(1-sm(.004,.016,z0))*0+(1-top)*(1-wall)*(.10+.4*nz)+.34*sm(-.2,-.8,Nn[:,2])*(.6+1.4*nz)+top*.12*sm(.014,.019,z0)-top*.10*side
    ring=np.exp(-((r0-.0102)/.0016)**2)*top; bake+=ring*.05
    flour=np.clip(side*(1-sm(.009,.015,z0))*.8+.25*(fbm(P[:,0],P[:,1],.01,95+sd,3)>.62)*top,0,1); P=P+Nn*dsp[:,None]
    idx=np.arange(nv*nu).reshape(nv,nu); j=np.roll(idx,-1,1); f=np.stack([idx,j,np.roll(j,-1,0),np.roll(idx,-1,0)],-1).reshape(-1,4); nvtx=len(P)
    if nr[np.argmax(pr[:,1]),1]>0:
        q=P[f[:, :3]]; g=np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]);
        if (g*Nn[f[:,0]]).sum()<0: f=f[:,::-1]

    sv,sf=[],[]; na,nb=10,9
    for i in range(nb):
        u=i/(nb-1); wd=math.sin(pi*u)**.62*(1-.45*u)
        for q in range(na): b=2*pi*q/na; sv.append((.00165*(2*u-1),.00108*wd*math.cos(b),.00056*wd*math.sin(b)))
    for i in range(nb-1):
        for q in range(na): sf.append((i*na+q,i*na+(q+1)%na,(i+1)*na+(q+1)%na,(i+1)*na+q))
    sv,sf=np.array(sv),np.array(sf); tz=np.where((Nn[:,2]>.35)&(r0>.0105))[0]; pts=P[tz]; allv,allf,sb=[P],[f],[]; kept=[]; tries=0
    clump=[pts[R.integers(len(pts))] for _ in range(22)]
    while len(kept)<seeds and tries<7000:
        tries+=1
        if R.random()<.45: g=clump[R.integers(22)][:2]+R.normal(0,.0042,2)
        else: t=R.random()*6.283; q=.0425*math.sqrt(R.uniform(.075,1)); g=np.array([q*math.cos(t),q*math.sin(t)])
        i=np.argmin(((pts[:,:2]-g)**2).sum(1)); p=pts[i]; n=Nn[tz[i]]
        if ((pts[i,:2]-g)**2).sum()>1e-6 or any(((p-k_)**2).sum()<(.0021)**2 for k_ in kept): continue
        if abs(math.atan2(p[1],p[0])-pi/2)<.12: continue
        kept.append(p); e=np.cross(n,R.normal(size=3)); e/=np.linalg.norm(e); n=n+.22*R.normal(size=3); n/=np.linalg.norm(n); e-=n*(e@n); e/=np.linalg.norm(e); g=np.cross(n,e); s=R.uniform(.82,1.12)
        k0=nvtx+len(sv)*(len(kept)-1); allv.append(p+n*.00022+s*(sv[:,:1]*e+sv[:,1:2]*g+sv[:,2:3]*n)); allf.append(sf+k0); sb+=[float(np.clip(R.normal(.33,.2),0,1))]*len(sv)
    ns=len(sb); O=npmesh(f'光饼_{sd}',np.concatenate(allv),np.concatenate(allf),{'bake':np.concatenate([np.clip(bake,0,1),sb]),'crumb':np.concatenate([wall,np.zeros(ns)]),'pit':np.concatenate([pit,np.zeros(ns)]),'flour':np.concatenate([flour,np.zeros(ns)])},(CRUST,SEED))
    mi=np.zeros(len(O.data.polygons),'i4'); mi[len(f):]=1; O.data.polygons.foreach_set('material_index',mi); return O
BR=[bread(3),bread(5,200,170,250),bread(8,200,170,390)]
for o in BR: COL.objects.unlink(o)

def cord_mat():
    m=Mt('GB_cord'); o=m.n('TexCoord').outputs['Object']; p=m.n('BsdfPrincipled',Base_Color=m.ramp(m.noise(o,500,4),(.3,(.34,.22,.11)),(.7,(.62,.46,.27))),Roughness=.85,Normal=m.bump(m.noise(o,2200,3),.0003,.8)); return m.end(p)
CORD=cord_mat()
def cord(pts,par,r=.00062,pitch=.0075,name='绳'):
    P=[Vector(p) for p in pts]; F=[(i,tuple(p)) for i,p in enumerate(P)]; L=sum((a-b).length for a,b in zip(P,P[1:])); n=max(8,int(L/.0011)); q=[Vector(s20._cr(F,i*(len(P)-1)/n)) for i in range(n+1)]
    cu=D.curves.new(name,'CURVE'); cu.dimensions='3D'; cu.bevel_depth=r; cu.bevel_resolution=2; cu.use_fill_caps=True; cu.materials.append(CORD); s=0; u=(q[1]-q[0]).orthogonal().normalized(); fr=[]
    for i,p in enumerate(q):
        t=(q[min(i+1,n)]-q[max(i-1,0)]).normalized(); u=(u-t*u.dot(t)).normalized(); fr.append((p,u.copy(),t.cross(u),s)); s+=(q[min(i+1,n)]-p).length
    for k in range(3):
        sp=cu.splines.new('POLY'); sp.points.add(n)
        for i,(p,a,b,s) in enumerate(fr): g=2*pi*(s/pitch+k/3); sp.points[i].co=(*(p+r*1.05*(a*math.cos(g)+b*math.sin(g))),1)
    o=D.objects.new(name,cu); COL.objects.link(o); o.parent=par; return o

AX=V(4.75,-7.06,-.45).normalized()
def frame_of(ax): z=-ax; y=(V(0,0,1)-z*z.z).normalized(); x=y.cross(z); return Matrix((x,y,z)).transposed()
R0=frame_of(AX); HERO_T=.0062
def strand(hook,n,sd,ax=AX,hero=None,gap=.112,first=.092,tail=True):
    r=random.Random(sd); e=D.objects.new(f'串{sd}',None); COL.objects.link(e); e.location=hook; M0=frame_of(ax); prev=V(0,0,0); d=first
    for i in range(n):
        ish=i==hero; tw=Euler((0 if ish else r.uniform(-.22,.12),0 if ish else (1.15 if (sd,i)==(21,1) else r.uniform(-.38,.38)),0 if ish else r.uniform(-.1,.1))); M=M0@tw.to_matrix(); c=V(0,0,-d)
        o=D.objects.new('光饼',(BR[0] if ish else BR[r.choice((1,2))]).data); COL.objects.link(o); o.parent=e; spin=0 if ish else 0; mm=M.to_4x4(); mm.translation=c-M@V(0,0,HERO_T*.68); mm=mm@Matrix.Diagonal((.82,.82,.68,1.))
        if not ish: mm=mm@Matrix.Rotation(r.choice((0,.0)),4,'Z')
        o.matrix_local=mm; W=lambda y,z,x=0.: mm@V(x,y,z); k=W(.0555,.004)
        cord([k,W(.0525,.0100,.0012),W(.0462,.0152,.0014),W(.036,.0202,.0006),W(.0235,.0208),W(.0125,.0168),W(.0062,.0118),W(.0050,.0070),W(.0054,.0020),W(.0110,-.0024),W(.026,-.0030),W(.044,-.0012),k],e)
        cord([prev,(prev+k)/2+V(r.uniform(-.0015,.0015),0,0),k+V(0,0,.003)],e)
        cord([k+V(-.0026,0,.0012),k+V(0,-.0026,.0028),k+V(.0026,0,.0012),k+V(0,.0026,-.0012),k+V(-.0024,0,.0036)],e,pitch=.005); prev=k; d+=gap
    if tail: cord([prev,prev+V(.004,-.004,-.03),prev+V(.002,-.012,-.055)],e)
    else: cord([prev,prev+V(.006,.001,.006),prev+V(.016,.002,.001),prev+V(.021,.003,-.012),prev+V(.0225,.004,-.026)],e)
    return e
HOOK=V(8.25,.16,1.238); HZ=.092+.112
def swing(f,a0,dec,per,ph,a1=0.): return (a0*math.exp(-f/dec)+a1)*math.sin(2*pi*f/per+ph)
def heroR(f): return Euler((math.radians(swing(f,2.0,34,33,1.1,.10)),math.radians(swing(f,6.5,30,31,2.2,.16)),math.radians(swing(f,5,26,47,.5,.2))))
hero=strand(HOOK,2,11,hero=1,tail=False)
SX=R0@V(1,0,0)
others=[strand(HOOK+SX*x+V(0,y,z),n,sd,ax=(AX+V(j,0,0)).normalized(),first=ft) for x,y,z,n,sd,j,ft in ((.101,-.030,.006,3,21,.1,.066),(-.112,-.028,0,3,22,-.12,.118),(.225,.020,0,2,23,.2,.13),(-.215,-.045,0,3,24,-.2,.071),(-.33,.01,0,2,25,.05,.10))]
for f in range(1,N+1,2):
    hero.rotation_euler=heroR(f); hero.keyframe_insert('rotation_euler',frame=f)
    if f<130:
        for i,o in enumerate(others): o.rotation_euler=[math.radians(q) for q in (swing(f,1.6,60,33+i,i*1.7,.5),swing(f,4.2-i*.4,70,30+2*i,2.2+i*1.3,.8),swing(f,6,60,45+i*3,i,2))]; o.keyframe_insert('rotation_euler',frame=f)

E_F=11
BC=HOOK+V(0,0,-HZ); FIRE=lamp('炉火','AREA',BC-SX*1.15-AX*.10+V(0,0,.12),E_F,(1.,.70,.42),aim=BC,shape='RECTANGLE',size=.55,size_y=.30); KEY=lamp('炉火补','AREA',(7.6,3.0,1.1),1.4,(1.,.34,.10),aim=BC,shape='RECTANGLE',size=1.1,size_y=.5); RIM=lamp('街上的蓝','AREA',BC+SX*.75+AX*.55+V(0,0,.35),.25,(.72,.84,1.),aim=BC,shape='RECTANGLE',size=.5,size_y=.8)
rr=random.Random(4)
s20.key(RIM.data,'energy',[(1,.25),(34,.35),(76,1.5),(100,1.5)])
for f in range(1,140,3): FIRE.data.energy=E_F*(1+.16*math.sin(f*.31)+rr.uniform(-.14,.14)); FIRE.data.keyframe_insert('energy',frame=f)
s20.key(D.lights['灯_面包店_溢光'],'energy',[(1,0),(94,0),(122,34),(N,34)])

def steam_mat(name,scale,rise,dens,seed,glow=0.):
    m=Mt(name); uv=m.n('TexCoord').outputs['UV']; t=m.time(rise); s=m.n('SeparateXYZ',uv); v=m.n('CombineXYZ',m.math('MULTIPLY',s.outputs[0],scale[0]),m.math('SUBTRACT',m.math('MULTIPLY',s.outputs[1],scale[1]),t),m.math('ADD',seed,m.math('MULTIPLY',t,.35))).outputs[0]
    n=m.noise(v,1.,6,.58,Distortion=.9); a=m.ramp(n,(.44,(0,0,0)),(.72,(1,1,1)))
    ex=m.math('MULTIPLY',s.outputs[0],m.math('SUBTRACT',1,s.outputs[0])); ey=m.math('MULTIPLY',s.outputs[1],m.math('SUBTRACT',1,s.outputs[1])); e=m.math('MULTIPLY',m.math('MULTIPLY',ex,4),m.math('MULTIPLY',ey,4)); e=m.math('POWER',e,1.3)
    oi=m.n('ObjectInfo'); al=m.math('MULTIPLY',m.math('MULTIPLY',a,e),m.math('MULTIPLY',oi.outputs['Alpha'],dens),clamp=True)
    sh=m.n('MixShader',.5,m.n('BsdfTranslucent',(.92,.92,.92)),m.n('BsdfDiffuse',(.92,.92,.92))); return m.end(m.n('MixShader',al,m.n('BsdfTransparent'),sh))
def card(name,loc,w,h,mat,rot=(0,0,0),par=None):
    o=npmesh(name,[(-w/2,0,0),(w/2,0,0),(w/2,0,h),(-w/2,0,h)],[(0,1,2,3)],mats=(mat,)); uv=o.data.uv_layers.new();
    for l,c in zip(uv.data,((0,0),(1,0),(1,1),(0,1))): l.uv=c
    o.location=loc; o.rotation_euler=rot; o.visible_shadow=False; o.parent=par; return o
SM=[steam_mat(f'汽{i}',s,r,d,i*3.7) for i,(s,r,d) in enumerate((((3,3.4),.55,.26),((2.2,2.6),.42,.22),((4,4),.7,.22)))]
RZT=math.atan2(AX.x,-AX.y)
card('热汽后',HOOK+AX*.16+V(0,0,-.62),.75,.80,SM[0],(0,0,RZT)); card('热汽远',HOOK+AX*.55+V(0,0,-.9),1.6,1.5,SM[1],(0,0,RZT)); card('热汽左',HOOK-SX*.22-AX*.05+V(0,0,-.55),.34,.60,SM[2],(0,0,RZT)); card('热汽右',HOOK+SX*.25+AX*.05+V(0,0,-.60),.36,.62,SM[2],(0,0,RZT))
for o in D.objects:
    p=o.matrix_world.translation
    if o.name=='路灯杆0' or o.name.startswith('消火栓') or (o.name.startswith('雪条') and 9.8<p.x<11 and -3.4<p.y<-3): o.hide_render=True

import hero as HEROLIB; HEROLIB.fetch(ROOT+'/cluster/sets/props_2004.blend'); s20.append('props_2004.blend',['HERO_hearse']); print('LOG hero meshes',HEROLIB.local()); HP={o['hero_part']:o for o in D.collections['HERO_hearse'].all_objects if o.get('hero_part')}; HR=HP['HEARSE_ROOT']; HB=HP['HEARSE_BODY']
for n in ('MIRROR_FL','MIRROR_FR','MIRROR_FL_glass','MIRROR_FR_glass'): HP[n].hide_render=True
F0,F1,XF,V0=158,204,-.03,.160
def hx(f):
    b=F1-F0
    if f>=F1: return XF
    if f>=F0: t=F1-f; return XF+V0*t*t/(2*b)
    return XF+V0*b/2+V0*(F0-f)
def hy(x): return -5.86-2.55*smf(11.2,20.7,x)
RZ=-.13
def pose(f):
    x=hx(f); e=.05; a=math.atan2(hy(x+e)-hy(x-e),2*e); return x,hy(x),a
WH={'FL':(-.815,2.1),'FR':(.815,2.1),'RL':(-.815,-1.6),'RR':(.815,-1.6)}
s=0; px=None; TRK=[]
for f in range(1,N+1):
    x,y,a=pose(f); s+=math.hypot(x-px[0],y-px[1]) if px else 0; px=(x,y); q=pi/2+a; c_,s_=math.cos(q),math.sin(q); TRK.append([(x+c_*u-s_*v,y+s_*u+c_*v) for u,v in WH.values()])
    if f%2==1 or f>F1-6 or f==N:
        dive=math.radians(.55)*smf(F0,F0+22,f)*(1 if f<F1 else math.exp(-(f-F1)/9)*math.cos((f-F1)*.42))+math.radians(.035)*math.sin(f*2.3)*(1 if f<F1 else .5)
        HR.location=(x,y,RZ+.012+.0012*math.sin(f*1.7)); HR.rotation_euler=(0,0,q); HR.keyframe_insert('location',frame=f); HR.keyframe_insert('rotation_euler',frame=f)
        HB.rotation_euler=(-dive*1.6,0,0); HB.keyframe_insert('rotation_euler',frame=f); cv=(pose(min(N,f+4))[2]-pose(f)[2])
        for n in WH:
            w_=HP['WHEEL_'+n]; w_.rotation_euler=(-s/.3815,0,0); w_.keyframe_insert('rotation_euler',frame=f)
            if n[0]=='F': w_=HP['STEER_'+n]; w_.rotation_euler=(0,0,cv*5.5); w_.keyframe_insert('rotation_euler',frame=f)
for o in [HR,HB]+[HP['WHEEL_'+n] for n in WH]+[HP['STEER_FL'],HP['STEER_FR']]: linkeys(o)

def scratches(name):
    m=D.materials[name]; t=m.node_tree; N_=t.nodes; L=t.links; b=next(n for n in N_ if n.type=='BSDF_PRINCIPLED'); M=Mt.__new__(Mt); M.t=t; M.m=m
    tc=M.n('TexCoord'); tc.object=HB; o=tc.outputs['Object']; sp=M.n('SeparateXYZ',o); y,z=M.math('ADD',sp.outputs[1],-1.6),M.math('ADD',sp.outputs[2],.5); ax=M.math('ABSOLUTE',sp.outputs[0])
    wob=M.math('MULTIPLY',M.math('SUBTRACT',M.noise(M.n('CombineXYZ',0.,y,0.).outputs[0],1.6,3),.5),.07); tot=None
    lo=M.n('CombineXYZ',0.,M.math('MULTIPLY',y,3.),M.math('MULTIPLY',z,260.)).outputs[0]; st=M.noise(lo,1.,4,.7)
    for z0,w_,y0,y1 in ((.79,.0085,-2.9,1.5),(.805,.0035,-2.4,1.1),(.90,.0045,-2.2,.9),(.70,.006,-2.7,-.3),(.683,.003,-1.9,-.6)):
        d=M.math('ABSOLUTE',M.math('SUBTRACT',M.math('ADD',z,wob),z0)); k=M.math('SUBTRACT',1,M.math('DIVIDE',d,w_),clamp=True); k=M.math('MULTIPLY',k,M.math('MULTIPLY',M.math('GREATER_THAN',y,y0),M.math('LESS_THAN',y,y1))); tot=k if tot is None else M.math('MAXIMUM',tot,k)
    pr=M.ramp(M.noise(M.n('CombineXYZ',0.,M.math('MULTIPLY',y,1.),M.math('MULTIPLY',z,9.)).outputs[0],3.1,4,.6),(.40,(0,0,0)),(.60,(1,1,1)))
    f=M.ramp(M.math('MULTIPLY',M.math('MULTIPLY',tot,pr),M.math('ADD',.35,st)),(.30,(0,0,0)),(.40,(1,1,1))); f=M.math('MULTIPLY',f,M.math('GREATER_THAN',ax,.70))
    bc=b.inputs['Base Color']; old=bc.links[0].from_socket if bc.links else tuple(bc.default_value)
    c=M.mix(f,old,M.ramp(st,(.45,(.10,.098,.095)),(.64,(.34,.335,.33)))); L.new(c,bc); L.new(M.math('ADD',b.inputs['Roughness'].links[0].from_socket if b.inputs['Roughness'].links else b.inputs['Roughness'].default_value,M.math('MULTIPLY',f,.25)),b.inputs['Roughness'])
    cw=b.inputs['Coat Weight']; ow=cw.links[0].from_socket if cw.links else cw.default_value; L.new(M.math('MULTIPLY',ow,M.math('SUBTRACT',1,f)),cw); M.set(b.inputs['Normal'],M.bump(M.math('MULTIPLY',f,-1.),.002,.6,b.inputs['Normal'].links[0].from_socket if b.inputs['Normal'].links else None))
scratches('H_paint')

BRK=[(1,.0),(F0-1,.0),(F0+2,1.),(217,1.),(220,.0),(N,.0)]
def prop(n,vals):
    for f,v in vals: HR[n]=float(v); HR.keyframe_insert(f'["{n}"]',frame=f)
prop('head',[(1,1),(N,1)]); prop('drl',[(1,1),(N,1)]); prop('tail',[(1,1),(N,1)]); prop('plate',[(1,1),(N,1)]); prop('brake',BRK)
for k_,v_ in dict(salt=.55,wet=.35,wear=.9,dust=.2,frost=.35,tint=.25).items(): HR[k_]=v_

SG=lamp('招牌蓝光','AREA',(3.2,-.9,3.0),1,(.34,.56,1.),aim=V(7.6,-5.0,.75),shape='RECTANGLE',size=1.6,size_y=.5); SG.data.spread=math.radians(70)
s20.key(SG.data,'energy',[(1,0),(94,0),(114,220),(168,220),(200,40),(N,20)])
for sd_ in (1,-1):
    for j_,(dy,dz) in enumerate(((.012,-.085),(-.016,-.055))):
        cu=D.curves.new('镜线','CURVE'); cu.dimensions='3D'; cu.bevel_depth=.0022; sp=cu.splines.new('BEZIER'); sp.bezier_points.add(2)
        for bp_,c_ in zip(sp.bezier_points,((.955,1.345,1.125),(1.0,1.345+dy*.6,1.115),(1.004+.01*j_,1.345+dy,1.12+dz))): bp_.co=(c_[0]*sd_,c_[1],c_[2]); bp_.handle_left_type=bp_.handle_right_type='AUTO'
        wm=Mt('镜线皮'+str(sd_)+str(j_)); cu.materials.append(wm.end(wm.n('BsdfPrincipled',Base_Color=((.35,.03,.02) if j_ else (.02,.02,.022)),Roughness=.45)))
        o=D.objects.new('镜线',cu); COL.objects.link(o); o.parent=HB; o.matrix_parent_inverse=Matrix.Translation(HB.location).inverted()

m_=D.materials['外_主招牌']; b_=next(n for n in m_.node_tree.nodes if n.type=='BSDF_PRINCIPLED'); M=Mt.__new__(Mt); M.t=m_.node_tree; M.m=m_
x_=M.n('SeparateXYZ',M.n('NewGeometry').outputs['Position']).outputs[0]; v_=M.n('Value'); vo=v_.outputs[0]
for f,q in ((1,.16),(238,.16),(239,.5),(241,.12),(249,.16),(250,.42),(251,.2),(253,.38),(255,.16),(N,.16)): vo.default_value=q; vo.keyframe_insert('default_value',frame=f)
linkeys(m_.node_tree)
k_=M.ramp(x_,(.0,(1,1,1)),(1.,(0,0,0))); k_.node.color_ramp.elements[0].position=.72; k_.node.color_ramp.elements[1].position=.98
M.t.links.new(M.math('MULTIPLY',1.9,M.math('ADD',vo,M.math('MULTIPLY',k_,M.math('SUBTRACT',1.,vo)))),b_.inputs['Emission Strength'])
nx_,ny_=260,18; X,Y=np.meshgrid(np.linspace(-1.95,1.97,nx_),np.linspace(0,1,ny_)); hh=.030+.05*fbm(X.ravel(),0*X.ravel(),.34,71,4); pr_=np.sin(np.pi*Y.ravel())**.55
Pz=3.515+hh*pr_+.006*(fbm(X.ravel(),Y.ravel()*.25,.03,72,3)-.5)*pr_; Py=-.292+.29*Y.ravel()+.012*(fbm(X.ravel(),0*X.ravel(),.12,73,3)-.5); k=np.arange(nx_*ny_).reshape(ny_,nx_)
npmesh('招牌积雪',np.stack([X.ravel(),Py,Pz],1),np.stack([k[:-1,:-1],k[:-1,1:],k[1:,1:],k[1:,:-1]],-1).reshape(-1,4),{},(D.objects['雪_人行道近'].data.materials[0],))

lamp('神龛暖光','AREA',(-1.1,3.5,1.55),9,(1.,.30,.09),aim=V(-.4,2.4,1.2),size=.25)

TR=np.array(TRK)
def slot(x): return sm(-3.9,-3.3,x)*(1-sm(3.3,3.9,x))
def h_road(x,y):
    n1=fbm(x,y,1.1,11); n2=fbm(x,y,.14,12,3); h=.085+.034*(n1-.5)+.014*(n2-.5)+.02*(fbm(x,y,.35,13,3)-.5); d=.16+.45*np.clip(fbm(x,y,.8,14,5)-.36,0,1)*1.6
    for i,(yc,am,wl) in enumerate(((-8.75,.30,9),(-11.6,.34,10),(-9.3,.6,12))):
        c0=yc+am*2*(fbm(x,0*x+3*i,wl,130+i,2)-.5)
        for s_ in (-.76,.76): ru=np.exp(-((y-c0-s_+.05*(n2-.5))/.17)**2); h=h-.050*ru; d=np.maximum(d,ru*(.45+.35*n2))
    for yc in (-4.42,-15.98):
        b=np.exp(-((y-yc-.5*(fbm(x,y,.5,23)-.5))/.26)**2)*np.clip(.36*(fbm(x,y,.7,21)-.22),.01,.6)*(.4+1.2*fbm(x,y,.13,24,4))*(1-(slot(x) if yc>-5 else 0)); h=h+b; d=np.maximum(d,np.clip(b*1.6*fbm(x,y,.2,22),0,.5))
    g=.5+.5*(fbm(x,0*x,1.7,50)>.5); h=np.maximum(h,(.13+.05)*(1-slot(x))*np.exp(-np.maximum(-4.2-y,0)/.25)*g); return h,np.clip(d,0,1)
def road(name,xs,ys,tracks):
    X,Y=np.meshgrid(xs,ys); x,y=X.ravel(),Y.ravel(); h,d=h_road(x,y); nx=len(xs); k=np.arange(len(x)).reshape(len(ys),nx); f=np.stack([k[:-1,:-1],k[:-1,1:],k[1:,1:],k[1:,:-1]],-1).reshape(-1,4); at={'脏':d,'薄':1-sm(-.004,.026,h)}
    tf=np.full(len(x),9999.); tm=np.zeros(len(x)); tl=np.zeros(len(x))
    if tracks:
        for w_ in range(4):
            P=TR[:,w_]; o=np.argsort(P[:,0],kind='stable'); yy=np.interp(x,P[o,0],P[o,1]); q=y-yy; ff=np.interp(x,P[o,0],np.arange(1,N+1)[o]); ok=(x>=P[:,0].min()-.02)&(x<=P[:,0].max())
            q=q+.018*(fbm(x,y,.12,200+w_,3)-.5); m_=(1-sm(.105,.150,np.abs(q)))*ok; lip=np.exp(-((np.abs(q)-.165)/.030)**2)*ok*fbm(x,y,.09,210+w_,3)
            tm=np.where(m_>.02,np.maximum(tm,m_),tm); tl=np.maximum(tl,lip*(m_<.5)); tf=np.where((m_>.02)|(lip>.02),np.minimum(tf,ff),tf)
            if w_==0 or w_==1: at.setdefault('q',np.zeros(len(x))); at['q']=np.where(m_>.02,q,at['q'])

    tread=.006*(np.sin(at.get('q',0*x)*2*pi/.055)>.2)+.005*(np.sin((x+np.abs(at.get('q',0*x))*.9)*2*pi/.085)>.35)
    at.update({'辙':tm,'沿':tl*(tm<.3),'帧':tf,'压':np.minimum(h,.010+tread+.012*fbm(x,y,.3,220,4))});
    o=npmesh(name,np.stack([x,y,h+RZ],1),f,at,(D.materials['外_雪'],),D.collections['外景_街面']); return o
def track_nodes():
    g=D.node_groups.new('车辙','GeometryNodeTree'); g.interface.new_socket('Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry'); g.interface.new_socket('Geometry',in_out='INPUT',socket_type='NodeSocketGeometry')
    nd,lk=g.nodes,g.links; gi,go=nd.new('NodeGroupInput'),nd.new('NodeGroupOutput')
    def A(n): x=nd.new('GeometryNodeInputNamedAttribute'); x.data_type='FLOAT'; x.inputs['Name'].default_value=n; return x.outputs[0]
    def Mx(op,a,b=None,c=None,cl=False):
        x=nd.new('ShaderNodeMath'); x.operation=op; x.use_clamp=cl
        for i,v in enumerate((a,b,c)):
            if v is None: continue
            if isinstance(v,(int,float)): x.inputs[i].default_value=v
            else: lk.new(v,x.inputs[i])
        return x.outputs[0]
    on=Mx('SUBTRACT',nd.new('GeometryNodeInputSceneTime').outputs['Frame'],A('帧')); on=Mx('MULTIPLY',on,1.,cl=True); m=Mx('MULTIPLY',on,A('辙')); pz=nd.new('ShaderNodeSeparateXYZ'); lk.new(nd.new('GeometryNodeInputPosition').outputs[0],pz.inputs[0])
    dz=Mx('MULTIPLY',m,Mx('SUBTRACT',Mx('ADD',A('压'),RZ),pz.outputs[2])); dz=Mx('ADD',dz,Mx('MULTIPLY',Mx('MULTIPLY',on,A('沿')),.045)); cv=nd.new('ShaderNodeCombineXYZ'); lk.new(dz,cv.inputs[2])
    sp=nd.new('GeometryNodeSetPosition'); lk.new(gi.outputs[0],sp.inputs[0]); lk.new(cv.outputs[0],sp.inputs['Offset'])
    st=nd.new('GeometryNodeStoreNamedAttribute'); st.data_type='FLOAT'; st.domain='POINT'; st.inputs['Name'].default_value='脏'; lk.new(sp.outputs[0],st.inputs[0]); lk.new(Mx('MAXIMUM',A('脏'),Mx('MULTIPLY',m,.72)),st.inputs['Value']); lk.new(st.outputs[0],go.inputs[0]); return g
for n in ('雪_路面近','雪_路面右','雪_路面左'): D.objects[n].hide_render=True
GN=track_nodes()
R1=road('新雪_车道',np.arange(-6,32.001,.036),np.arange(-9.9,-4.199,.022),True); mo=R1.modifiers.new('车辙','NODES'); mo.node_group=GN
road('新雪_对面',np.arange(-14,34.01,.09),np.arange(-16.2,-9.89,.07),False); road('新雪_左',np.arange(-60,-5.95,.16),np.arange(-16.2,-4.199,.08),False); road('新雪_右',np.arange(31.95,60,.16),np.arange(-16.2,-4.199,.08),False)

EX=steam_mat('尾气',(1.4,1.4),.25,.85,9.1); re=random.Random(9)
for i in range(26):
    f0=70+i*9; x,y,a=pose(f0); tail=V(x,y,0)+Matrix.Rotation(pi/2+a,3,'Z')@V(.45,-3.1,0); o=card(f'尾气{i}',tail+V(0,0,.02),1,1,EX); o.rotation_euler=(0,0,re.uniform(.9,1.9))
    dr=V(re.uniform(.25,.6) if f0<F0+60 else re.uniform(.5,.95),re.uniform(-.1,.35),re.uniform(.25,.55));
    for k,(sz,al) in enumerate(((.12,0),(.30,1),(.75,.7),(1.25,.32),(1.7,0))):
        fr=f0+k*13; o.scale=(sz,1,sz); o.location=tail+V(0,0,.12-sz*.35)+dr*(k/4)*1.6; o.color=(1,1,1,al)
        for p in ('scale','location','color'): o.keyframe_insert(p,frame=fr)
    for f,v in ((0,True),(f0,False),(f0+52,True)): o.hide_render=v; o.keyframe_insert('hide_render',frame=f)

UP=R0@V(0,1,0); C0=HOOK+V(0,0,-HZ); HC=C0-UP*.0016
def ax(t,sx=0,u=0): return HC+AX*t+SX*sx+UP*u
K=[(1,ax(-.50,.085,.050),ax(.02,.012,.012),70,.505),(22,ax(-.405,.060,.034),ax(.02,.009,.006),74,.405),(42,ax(-.245,.022,.012),ax(.03,.002,.001),80,.240),(56,ax(-.125,.004,.003),ax(.10,0,0),85,.110),(66,ax(-.066,.0004,.0004),ax(.4,0,0),85,.050),
   (74,ax(-.040),ax(1.5,0,0),85,.09),(80,ax(-.024),ax(4.,0,.0),85,9.),(86,ax(-.004),ax(7.,0,0),85,9.5),(92,ax(.045),ax(8.,0,-.05),85,9.4),(100,ax(.24,0,-.01),V(11.3,-6.6,.50),85,8.8),
   (112,V(8.70,-.85,.86),V(9.15,-5.7,.68),85,5.4),(124,V(8.72,-1.70,.66),V(8.0,-5.0,.80),85,3.65),(138,V(8.55,-2.25,.55),V(7.45,-4.95,.70),85,2.72),(152,V(8.25,-2.48,.50),V(6.85,-4.95,.62),85,2.72),(166,V(7.85,-2.62,.46),V(5.65,-5.1,.42),86,3.0),(182,V(7.45,-2.72,.45),V(4.35,-5.35,.38),90,3.9),
   (200,V(7.08,-2.80,.50),V(3.35,-5.20,.36),92,4.4),(214,V(6.75,-2.86,.58),V(2.75,-4.55,.50),90,4.3),(230,V(6.28,-2.92,.70),V(1.25,-2.45,1.15),84,5.0),(246,V(5.70,-2.97,.84),V(.35,-.55,2.45),78,5.9),(260,V(5.12,-3.0,.95),V(.40,-.20,2.55),76,5.6),(276,V(4.42,-3.0,1.05),V(.82,.04,1.80),78,4.7),(290,V(3.80,-2.98,1.12),V(1.0,.08,1.52),84,4.15),(300,V(3.42,-2.95,1.15),V(1.03,.08,1.47),88,3.86)]
FST=[(1,(5.6,)),(46,(11.,)),(58,(36.,)),(74,(36.,)),(84,(16.,)),(98,(2.8,)),(N,(2.2,))]
cam=s20.camera('CAM',24,9.,near=.0006); cam.data.clip_end=300; s20.key(cam.data,'clip_start',[(1,.0006),(92,.0006),(100,.02),(N,.03)]); cam.rotation_mode='QUATERNION'
KK=[(k[0],(*k[1],*k[2],k[3],math.log(k[4]))) for k in K]; rn=random.Random(20); PH=[[rn.uniform(0,6.28) for _ in range(3)] for _ in range(6)]
def nz(i,f): return sum(a*math.sin(6.283*w_*f/30+p) for a,w_,p in zip((1,.45,.16),(.55,1.3,2.9),PH[i]))
q0=None
for f in range(1,N+1):
    v=s20._cr(KK,f); p,l=Vector(v[:3]),Vector(v[3:6]); shp=.0007*(1-smf(40,66,f))+.003*smf(96,125,f); shr=.10*(1-smf(40,66,f))+.02+.05*smf(92,120,f)
    ww=smf(14,58,f)*(1-smf(89,104,f)); m4=Matrix.Translation(HOOK)@heroR(f).to_matrix().to_4x4()@Matrix.Translation(-HOOK); p=p.lerp(m4@p,ww); l=l.lerp(m4@l,ww*(1-smf(70,86,f)))
    p+=Vector([shp*nz(i,f) for i in range(3)]); q=(l-p).to_track_quat('-Z','Y'); roll=.8*math.sin((f-20)*.03)*(1-smf(150,200,f))
    q=q@Euler([math.radians(shr*nz(3+i,f)+(roll if i==2 else 0)) for i in range(3)]).to_quaternion()
    if q0 and q0.dot(q)<0: q.negate()
    q0=q; cam.location=p; cam.rotation_quaternion=q; cam.data.lens=v[6]; fd=math.exp(v[7])
    if 80<f<222:
        x_,y_,a_=pose(f); Q=Matrix.Rotation(pi/2+a_,3,'Z'); o3=Q.transposed()@(p-V(x_,y_,0)); d3=Q.transposed()@(q@V(0,0,-1)); yl=o3.y+d3.y*(.94-o3.x)/d3.x if abs(d3.x)>1e-3 else -9; yl=max(-2.95,min(2.7,yl)); g=Q@V(.94,yl,.6)+V(x_,y_,RZ); tz=(g-p).dot(q@V(0,0,-1)); wf=smf(80,90,f)*(1-smf(210,222,f)); fd=fd*(1-wf)+max(1.5,tz)*wf
    cam.data.dof.focus_distance=max(.004,fd); cam.data.dof.aperture_fstop=float(np.interp(f,[k[0] for k in FST],[k[1][0] for k in FST]))
    cam.keyframe_insert('location',frame=f); cam.keyframe_insert('rotation_quaternion',frame=f)
    if f%2 or f==N: cam.data.keyframe_insert('lens',frame=f); cam.data.dof.keyframe_insert('focus_distance',frame=f); cam.data.dof.keyframe_insert('aperture_fstop',frame=f)
linkeys(cam)
look.wear(.6,only=[m.name for c in ('外景_门脸',) for o in D.collections[c].objects if o.type=='MESH' for m in o.data.materials if m])
def alive(o,a,b):
    """render script"""
    for f,v in ((0,True),(a,False),(b,True)):
        if f>=a or a>1: o.hide_render=v; o.keyframe_insert('hide_render',frame=f)
for o in COL.objects:
    if o.name.startswith(('光饼','绳')): alive(o,0,104)
    if o.name.startswith('热汽'): alive(o,0,112)
o=D.objects['雪_人行道近']; me=o.data; X_=np.empty(len(me.vertices)*3,'f'); me.vertices.foreach_get('co',X_); X_=X_.reshape(-1,3); mw=np.array(o.matrix_world); W_=X_@mw[:3,:3].T+mw[:3,3]
k_=sm(4.2,4.8,W_[:,0])*(1-sm(12.5,13.2,W_[:,0]))*(1-sm(-3.4,-3.1,W_[:,1])); W_[:,2]-=k_*np.clip(W_[:,2]-.09,0,None)*.8
me.vertices.foreach_set('co',((W_-mw[:3,3])@np.linalg.inv(mw[:3,:3]).T).astype('f').ravel()); me.update()
for o in D.collections['外景_鱼档'].objects: o.hide_render=True
S.frame_set(1)
if os.environ.get('DBG'): exec(os.environ['DBG'])
T.finish(cam)
