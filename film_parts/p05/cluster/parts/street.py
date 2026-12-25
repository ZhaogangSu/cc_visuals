"""render script"""
import bpy,math,random,os,json,zlib
from mathutils import Vector as V,noise
D=bpy.data;HERE=os.path.dirname(os.path.abspath(__file__))
SODIUM=(1,.43,.115);LED=(.86,.95,1.)
NA={3,7,8,9,10,11,14,15}
Q=.45
P0=1500.

KEYS={
 'truck':dict(on={9:.30,11:.12},lamp=0.,sign=.40,neon=.7,win=.6,sky=1.7,mist=.0040,nn=4,ns=2),
 'duck': dict(on={7:.22},lamp=0.,sign=.35,neon=.7,win=.5,sky=1.7,mist=.0045,nn=3,ns=1),
 'dash': dict(on={10:.28,8:.16},lamp=0.,sign=.45,neon=.8,win=.6,sky=1.7,mist=.0040,nn=5,ns=2),
 'neon': dict(on={11:.10},lamp=0.,sign=.35,neon=1.2,win=.5,sky=1.7,mist=.0050,nn=6,ns=2),
 'aerial':dict(on={8:.34,9:.34,10:.20,7:.30,6:.26},lamp=.14,sign=.45,neon=.8,win=.8,sky=1.9,mist=.0022,nn=8,ns=3)}
h01=lambda *a:(zlib.crc32(repr(a).encode())%99991)/99991
smooth=lambda a,b,x:(lambda t:t*t*(3-2*t))(max(0,min(1,(x-a)/(b-a))))
def _col():
    c=D.collections.get('STREET')
    if not c:c=D.collections.new('STREET');bpy.context.scene.collection.children.link(c)
    return c
def _obj(n,v,f,mats=(),mi=None,flat=False):
    me=D.meshes.new(n);me.from_pydata(v,[],f);me.update()
    for m in mats:me.materials.append(m)
    if mi:me.polygons.foreach_set('material_index',mi)
    if not flat:me.polygons.foreach_set('use_smooth',[True]*len(f))
    o=D.objects.new(n,me);_col().objects.link(o);return o
class G:
    """render script"""
    def __init__(s,m):s.m=m;m.use_nodes=True;s.t=m.node_tree;s.N=s.t.nodes
    def new(s,k,**kw):
        n=s.N.new('ShaderNode'+k)
        for a,b in kw.items():setattr(n,a,b)
        return n
    def put(s,i,v):
        if hasattr(v,'links') and hasattr(v,'is_output'):s.t.links.new(v,i)
        else:i.default_value=v
    def op(s,o,a,b=None,c=None,clamp=False):
        n=s.new('Math',operation=o,use_clamp=clamp)
        for i,v in enumerate((a,b,c)):
            if v is not None:s.put(n.inputs[i],v)
        return n.outputs[0]
    def rng(s,x,a,b,c=0.,d=1.):
        n=s.new('MapRange',interpolation_type='SMOOTHSTEP')
        for i,v in enumerate((x,a,b,c,d)):s.put(n.inputs[i],v)
        return n.outputs[0]
    def pos(s):return s.new('NewGeometry').outputs['Position']
    def xyz(s,v):
        n=s.new('SeparateXYZ');s.t.links.new(v,n.inputs[0]);return n.outputs
    def noise(s,v,sc=1.,det=4,ro=.6,scale=None):
        if scale:mp=s.new('Mapping');mp.inputs['Scale'].default_value=scale;s.t.links.new(v,mp.inputs[0]);v=mp.outputs[0]
        n=s.new('TexNoise');s.t.links.new(v,n.inputs['Vector']);n.inputs['Scale'].default_value=sc;n.inputs['Detail'].default_value=det;n.inputs['Roughness'].default_value=ro;return n.outputs[0]
    def mix(s,f,a,b,mode='MIX'):
        n=s.new('Mix',data_type='RGBA',blend_type=mode);s.put(n.inputs[0],f);s.put(n.inputs[6],a if hasattr(a,'links') else (*a[:3],1));s.put(n.inputs[7],b if hasattr(b,'links') else (*b[:3],1));return n.outputs[2]
    def src(s,i):return i.links[0].from_socket if i.is_linked else i.default_value
    def bsdf(s):return next((n for n in s.N if n.type=='BSDF_PRINCIPLED'),None)
def _mat(n,c=(.5,.5,.5),r=.5,me=0.,**k):
    m=D.materials.get(n)
    if m:return m
    m=D.materials.new(n);g=G(m);b=g.bsdf();b.inputs['Base Color'].default_value=(*c,1);b.inputs['Roughness'].default_value=r;b.inputs['Metallic'].default_value=me
    for a,v in k.items():b.inputs[a.replace('_',' ')].default_value=v
    return m
def _nosample(m):
    try:m.cycles.emission_sampling='NONE'
    except Exception:pass
def _campath():
    s=bpy.context.scene;c=s.camera
    if not c:return [(V((0,8,2)),V((0,-1,0)))]
    now=s.frame_current;P=[];n=max(1,s.frame_end)
    for i in range(7):
        s.frame_set(1+round((n-1)*i/6));M=c.matrix_world;P.append((M.translation.copy(),(M.to_3x3()@V((0,0,-1))).normalized()))
    s.frame_set(now);return P

def _sky(k):
    w=bpy.context.scene.world;g=G(w);g.N.clear();out=g.new('OutputWorld');bg=g.new('Background');g.t.links.new(bg.outputs[0],out.inputs[0])
    d=g.new('TexCoord').outputs['Generated'];x=g.xyz(d);z=g.op('MAXIMUM',x[2],0.)

    lo=g.op('POWER',g.op('SUBTRACT',1.,z,clamp=True),5.);north=g.rng(x[1],-.6,1.,.75,1.35)
    zz=g.op('ADD',z,.16);cv=g.new('CombineXYZ');g.put(cv.inputs[0],g.op('DIVIDE',x[0],zz));g.put(cv.inputs[1],g.op('DIVIDE',x[1],zz))
    cl=g.rng(g.noise(cv.outputs[0],.55,7,.58,(1,.55,1)),.30,.74,.45,1.65);c=g.mix(lo,(.00085,.00080,.00098),(.0068,.0042,.0026))
    g.put(bg.inputs[0],c);g.put(bg.inputs[1],g.op('MULTIPLY',g.op('MULTIPLY',cl,north),k*Q/.45*.55))

def _heads():
    """render script"""
    if D.meshes.get('ST_HEAD0'):return [D.meshes['ST_HEAD%d'%i] for i in(0,1)]
    al=_mat('ST_铝',(.20,.205,.21),.52,.75);snow=_mat('ST_积雪',(.60,.63,.69),.65);out=[]
    for led in(0,1):
        em=D.materials.new('ST_灯口%d'%led);g=G(em);g.N.clear();o=g.new('OutputMaterial');e=g.new('Emission');g.t.links.new(e.outputs[0],o.inputs[0]);lp=g.new('LightPath')
        q=g.new('TexCoord').outputs['Object'];p=g.xyz(q);r=g.op('SQRT',g.op('ADD',g.op('POWER',g.op('DIVIDE',p[0],.17),2.),g.op('POWER',g.op('DIVIDE',p[1],.11),2.)))
        s=g.op('ADD',g.op('MULTIPLY',g.rng(r,.75,.05),75. if not led else 0.),9. if not led else 130.);s=g.op('MULTIPLY',s,Q)
        at=g.new('Attribute',attribute_type='OBJECT',attribute_name='st_on').outputs['Fac']
        g.put(e.inputs[0],(*(LED if led else SODIUM),1));g.put(e.inputs[1],g.op('MULTIPLY',g.op('MULTIPLY',s,at),g.op('SUBTRACT',1.,g.op('MAXIMUM',lp.outputs['Is Glossy Ray'],lp.outputs['Is Diffuse Ray']))));_nosample(em)
        v=[];f=[];mi=[]

        S_=[(-.42,.02,.02),(-.40,.12,.045),(-.30,.17,.075),(-.10,.185,.095),(.12,.18,.10),(.30,.12,.085),(.42,.055,.055),(.50,.042,.045)] if not led else [(-.40,.17,.030),(-.39,.18,.045),(-.1,.185,.055),(.16,.18,.06),(.22,.10,.06),(.40,.055,.05),(.50,.042,.045)]
        n=18
        for j,(x,w,h) in enumerate(S_):
            for i in range(n):
                a=2*math.pi*i/n;c,s_=math.cos(a),math.sin(a);e_=.75;zz=.10+math.copysign(abs(s_)**e_,s_)*h;v.append((x,math.copysign(abs(c)**e_,c)*w,max(zz,.028 if x<.24 else zz)))
            if j:f+=[((j-1)*n+i,(j-1)*n+(i+1)%n,j*n+(i+1)%n,j*n+i) for i in range(n)];mi+=[0]*n
        f+=[tuple(range(n))[::-1],tuple(range((len(S_)-1)*n,len(S_)*n))];mi+=[0,0]
        if not led:
            b=len(v);R=5
            for j in range(R+1):
                t=j/R*math.pi/2
                for i in range(n):a=2*math.pi*i/n;v.append((-.12+.20*math.cos(t)*math.cos(a),.135*math.cos(t)*math.sin(a),.03-.075*math.sin(t)))
                if j:f+=[(b+(j-1)*n+i,b+(j-1)*n+(i+1)%n,b+j*n+(i+1)%n,b+j*n+i) for i in range(n)];mi+=[1]*n
        else:
            for ix in range(9):
                for iy in range(4):
                    cx=-.35+ix*.055;cy=(iy-1.5)*.072;b=len(v);v+=[(cx+.013*math.cos(a*math.pi/3),cy+.013*math.sin(a*math.pi/3),.024) for a in range(6)];f.append(tuple(range(b,b+6))[::-1]);mi.append(1)
            for i in range(9):
                y=(i-4)*.036;b=len(v);v+=[(x,y+s_*.004,z) for x in(-.30,.12) for z in(.13,.185) for s_ in(-1,1)];f+=[(b,b+4,b+6,b+2),(b+1,b+3,b+7,b+5),(b+2,b+6,b+7,b+3)];mi+=[0]*3
        b=len(v);nx,ny=14,7
        for i in range(nx+1):
            for j in range(ny+1):
                x=-.37+.60*i/nx;y=(j/ny-.5)*.31;e_=min(1,4*(i/nx)*(1-i/nx)*2)*max(0,1-(2*j/ny-1)**4);v.append((x,y,.145+(.02 if led else .035)+e_*(.045+.03*noise.noise(V((x*7,y*7,led)))) -.05*(1-e_)))
        w=ny+1;f+=[(b+i*w+j,b+(i+1)*w+j,b+(i+1)*w+j+1,b+i*w+j+1) for i in range(nx) for j in range(ny)];mi+=[2]*(nx*ny)
        me=D.meshes.new('ST_HEAD%d'%led);me.from_pydata(v,[],f);me.update()
        for m in(al,em,snow):me.materials.append(m)
        me.polygons.foreach_set('material_index',mi);me.polygons.foreach_set('use_smooth',[True]*len(f));out.append(me)
    return out
def _lamps(K,fill,over,path):
    H=_heads();on={}
    for m in('街灯头','街钠灯头'):
        if m in D.materials:
            for n in D.materials[m].node_tree.nodes:
                if n.type=='EMISSION':n.inputs[1].default_value=0
    for i in range(18):
        sfx='' if i==0 else '.%03d'%i;o=D.objects.get('街灯'+sfx)
        if not o:continue
        na=i in NA;L=o.data;k=K['on'].get(i,K['lamp'] if fill is None else fill);k=over.get(o.name,k);on[o.name]=k
        L.color=SODIUM if na else LED;L.energy=P0*Q*k*(1.25 if na else 1.);L.shadow_soft_size=.11
        if hasattr(L,'use_soft_falloff'):L.use_soft_falloff=False

        g=G(L) if L.node_tree else None
        if g:
            em=next(n for n in g.N if n.type=='EMISSION');x=g.xyz(g.new('TexCoord').outputs['Normal']);c=g.op('ABSOLUTE',x[2]);bat=g.op('MINIMUM',g.op('POWER',g.op('MAXIMUM',c,.05),-1.7),3.4)
            cut=g.rng(c,.16,.40,.05,1.) if na else g.rng(c,.24,.42,0.,1.);side=g.rng(g.op('ABSOLUTE',x[0]),.45,.92,1.,.35)
            g.put(em.inputs[1],g.op('MULTIPLY',g.op('MULTIPLY',bat,cut),side))
        s=1 if o.location.x>0 else -1;h=D.objects.new('ST_灯头'+sfx,H[0 if na else 1]);_col().objects.link(h);h.location=(s*6.15,o.location.y,9.0);h.rotation_euler=(0,-.05*0,0 if s>0 else math.pi);h['st_on']=max(.35,min(1.4,k*1.3+.25))
        o.location.z=8.90
        far=min((o.matrix_world.translation-p).length for p,_ in path)
        front=max((o.matrix_world.translation-p).normalized().dot(d) for p,d in path)
        if k<=0 or(front<-.1 and far>38) or far>150:o.hide_render=True
        q=D.objects.get('街灯晕'+sfx)
        if q:q['st_on']=k
    for m,c in(('街灯晕',LED),('钠灯晕',SODIUM)):
        if m in D.materials:
            for n in D.materials[m].node_tree.nodes:
                if n.type=='EMISSION':
                    n.inputs[0].default_value=(*c,1);g=G(D.materials[m]);a=g.new('Attribute',attribute_type='OBJECT',attribute_name='st_on').outputs['Fac'];g.put(n.inputs[1],g.op('MULTIPLY',g.src(n.inputs[1]),g.op('MULTIPLY',g.op('ADD',a,.10),Q)))
    return max(on,key=on.get)

def _tubemat(n,c,s,white=.45):
    m=D.materials.new(n);g=G(m);b=g.bsdf();f=g.new('LayerWeight');f.inputs[0].default_value=.5;core=g.rng(f.outputs['Facing'],.72,.10)
    v=g.new('Value');v.name='亮';v.outputs[0].default_value=1.;hot=tuple(x+(1-x)*white*(.75 if i==2 else 1) for i,x in enumerate(c))
    wob=g.rng(g.noise(g.pos(),9.,2,.5),.3,.7,.78,1.12)
    b.inputs['Base Color'].default_value=(.10+.12*c[0],.10+.12*c[1],.10+.12*c[2],1);b.inputs['Roughness'].default_value=.06;b.inputs['IOR'].default_value=1.5
    g.put(b.inputs['Emission Color'],g.mix(g.op('POWER',core,2.2),c,hot));g.put(b.inputs['Emission Strength'],g.op('MULTIPLY',g.op('MULTIPLY',v.outputs[0],wob),g.op('MULTIPLY_ADD',core,s*.95,s*.10)));_nosample(m);return m
def _sweep(P,r,v,f,mi,m,n=6):
    """render script"""
    b=len(v);P=[V(p) for p in P];u=None
    for i,p in enumerate(P):
        t=(P[min(i+1,len(P)-1)]-P[max(i-1,0)]).normalized()
        if u is None:u=t.cross(V((0,1,0)) if abs(t.y)<.9 else V((1,0,0))).normalized()
        u=(u-t*u.dot(t)).normalized();w=t.cross(u);v+=[tuple(p+(u*math.cos(a)+w*math.sin(a))*r) for a in(2*math.pi*k/n for k in range(n))]
    for i in range(len(P)-1):f+=[(b+i*n+k,b+i*n+(k+1)%n,b+(i+1)*n+(k+1)%n,b+(i+1)*n+k) for k in range(n)];mi+=[m]*n
    f+=[tuple(range(b,b+n))[::-1],tuple(range(len(v)-n,len(v)))];mi+=[m,m]
def _box(v,f,mi,m,a,b):
    k=len(v);v+=[(x,y,z) for x in(a[0],b[0]) for y in(a[1],b[1]) for z in(a[2],b[2])];f+=[(k,k+1,k+3,k+2),(k+4,k+6,k+7,k+5),(k,k+4,k+5,k+1),(k+2,k+3,k+7,k+6),(k,k+2,k+6,k+4),(k+1,k+5,k+7,k+3)];mi+=[m]*6
def _flick(seed,F):
    """render script"""
    R=random.Random(seed);f=1-R.randint(0,40);k=[]
    while f<F+40:
        k.append((f,1.));f+=R.randint(26,95)
        for _ in range(R.randint(2,6)):k+=[(f,R.choice((.06,.12,.3)))];f+=R.randint(1,3);k+=[(f,R.choice((1.,.75,1.1)))];f+=R.randint(1,4)
        if R.random()<.4:k.append((f,.04));f+=R.randint(6,22)
    return k
def _steps(owner,path,keys,k=1.):
    from bpy_extras import anim_utils
    for f,v in keys:setattr(owner,path,v*k);owner.keyframe_insert(path,frame=f)
    idb=owner.id_data;ad=idb.animation_data
    for ly in ad.action.layers:
        for st in ly.strips:
            for bg in st.channelbags:
                for fc in bg.fcurves:
                    for q in fc.keyframe_points:q.interpolation='CONSTANT'
def _neon(K,path,near=75):
    S=bpy.context.scene;C=D.collections['霓虹'].objects;J=json.load(open(HERE+'/street_neon.json'));k=K['neon'];sg={}
    bb=lambda o:[o.matrix_world@V(p) for p in o.bound_box]
    dst=lambda y:min(abs(y-p.y) for p,_ in path)
    for o in list(C):
        if o.name.startswith('霓虹_'):
            b=bb(o);y=o.matrix_world.translation.y;x=o.matrix_world.translation.x;o.hide_render=True;em=next((n for n in o.material_slots[0].material.node_tree.nodes if n.type=='EMISSION'),None)
            if max(p.y for p in b)-min(p.y for p in b)<.006:continue
            sd=1 if abs((o.matrix_world.to_euler().z)%(2*math.pi)-math.pi)<.5 else -1
            sg.setdefault((round(x,1),round(y*4)/4,sd),[]).append((o.matrix_world.translation.z,o.name[3],tuple(em.inputs[0].default_value[:3]),o,y))
    LN=[];LT=[o for o in D.objects if o.type=='LIGHT' and o.name.startswith('霓虹光')];used=set();E=S.frame_end
    glass=_mat('ST_玻璃脚',(.5,.52,.55),.12);blk=_mat('ST_遮光漆',(.012,.012,.013),.55);wire=_mat('ST_高压线',(.03,.028,.026),.5);iron=_mat('ST_锈铁架',(.055,.035,.024),.75,.4);rub=_mat('ST_电极帽',(.02,.02,.02),.45)
    for q,((x,yk,sd),L) in enumerate(sorted(sg.items(),key=lambda t:t[0])):
        L.sort(key=lambda t:-t[0]);y=L[0][4];c=L[0][2];name='%.1f_%.1f'%(x,yk);key=h01(x,round(yk/1.0));pair=h01('p',round(x),round(yk/.6))

        fr=[o for o in C if o.name.startswith('招牌面') and not o.get('st') and o.material_slots and o.material_slots[0].name.startswith('霓虹') and (lambda b:min(p.x for p in b)-.1<x<max(p.x for p in b)+.1 and min(abs(y-min(p.y for p in b)),abs(y-max(p.y for p in b)))<.06)(bb(o))]
        if dst(y)>near:
            for o in fr:o.hide_render=dst(y)>150
            continue
        w=max([max(p.x for p in bb(o))-min(p.x for p in bb(o)) for o in fr] or [1.2])
        gap=min([L[i][0]-L[i+1][0] for i in range(len(L)-1)] or [w*.86]);size=min(w*.70,gap*.86)
        state='bad' if pair<.24 else 'off' if pair>.86 else 'on';st=9.*Q*k*(1.35 if sum(c)<1.3 and c[0]<.5 else 1.)
        tm=_tubemat('ST_管_'+name,c,st if state!='off' else 0.);fcol=(c[0]*.5+.5,c[1]*.35+.3*(c[1]<.3),c[2]*.4) if len(L)>1 else tuple(reversed(c)) if c[1]>.5 else (1,.42,.08)
        tf=_tubemat('ST_框_'+name,tuple(fcol),st*.7 if state!='off' else 0.);dead=_tubemat('ST_灭_'+name,c,0.)
        v=[];f=[];mi=[];out=sd
        W=lambda px,pz,dep,z0:(x-sd*px*size,y+out*dep,z0+pz*size)
        for z0,ch,_,_,_ in L:
            for si,l in enumerate(J.get(ch,())):
                m=0 if h01(name,ch,si)>.05 or state=='off' else 5
                P=[W(a,b,.018,z0) for a,b in l];r=.0062 if w<1.2 else .0072
                A,B=V(P[0]),V(P[-1]);d0=(V(P[1])-A).normalized()*.02;d1=(V(P[-2])-B).normalized()*.02;bk=V((0,-out*.045,0))

                _sweep([A+bk-d0*.2,A+bk*.45-d0*.6,A-d0*.15,*P,B-d1*.15,B+bk*.45-d1*.6,B+bk-d1*.2],r,v,f,mi,m)
                for e,dd in((A,d0),(B,d1)):_sweep([e+bk-dd*.2,e+bk*.5-dd*.6],r*1.35,v,f,mi,4)
                T=0
                for i in range(1,len(P)):
                    T+=(V(P[i])-V(P[i-1])).length
                    if T>.16:T=0;_sweep([V(P[i]),V(P[i])+bk*.9],.0035,v,f,mi,1,4)

        R=random.Random(q);z0=L[-1][0]-size*.62;xs=x-(1 if x>0 else -1)*0;wall=(1 if x>0 else -1)
        for a in range(3):
            p=[V((x+R.uniform(-.3,.3)*size,y-out*.018,R.uniform(z0,L[0][0]+size*.4)))]
            for _ in range(5):p.append(p[-1]+V((R.uniform(-.12,.12),0,-abs(R.gauss(.08,.06)))))
            p.append(V((x+wall*w*.42,y-out*.018,z0-.02)));_sweep(p,.0035,v,f,mi,2,4)
        if sd>0:
            bx=x+wall*(w*.5+.02);by=y-.135;_box(v,f,mi,3,(bx-.11,by-.07,z0-.34),(bx+.11,by+.07,z0-.13));zt=L[0][0]+size*.62
            for zz in(zt+.10,z0-.08):_sweep([(x-wall*w*.5,by,zz),(wall*13.0,by,zz)],.018,v,f,mi,3)
            _sweep([(x-wall*w*.35,by,zt+.1),(wall*13.0,by,zt+.95)],.006,v,f,mi,3,4)
        o=_obj('ST_霓虹_'+name,v,f,(tm,glass,wire,iron,rub,dead),mi);o['st']=1
        for t in fr:t['st']=1;t.data=t.data.copy();t.data.materials[0]=tf

        near_=[l for l in LT if l.name not in used and abs(l.matrix_world.translation.y-y)<.35 and abs(l.matrix_world.translation.x-x)<.6]
        near_.sort(key=lambda l:abs(l.matrix_world.translation.y-y));keys=_flick(int(pair*1e6),E) if state=='bad' else None
        for l in near_[:1]:
            LN.append((dst(y),l))
            used.add(l.name);l.data=l.data.copy();e=70*Q*k*(0 if state=='off' else 1);l.data.energy=e;l.data.color=c;l.visible_camera=False;l.visible_glossy=False;l.hide_render=state=='off' or dst(y)>45
            if keys:_steps(l.data,'energy',keys,e)
        if keys:
            for m in(tm,tf):_steps(m.node_tree.nodes['亮'].outputs[0],'default_value',keys)
    for l in LT:
        if l.name in used:continue
        l.visible_camera=False;l.visible_glossy=False;l.data=l.data.copy();l.data.energy*=.35*k*Q;LN.append((dst(l.matrix_world.translation.y)+8,l))
    LN=[t for t in LN if not t[1].hide_render];LN.sort(key=lambda t:(t[0],t[1].name));yy=[]
    for d,l in LN:
        p=l.matrix_world.translation
        if len(yy)>=K['nn'] or d>45 or any((p-a).length<.9 for a in yy):l.hide_render=True
        else:yy.append(p.copy())
    return used

def _signs(K,path):
    SN=[];k=K['sign'];dst=lambda y:min(abs(y-p.y) for p,_ in path);lit=[];at={}
    for c in('楼','霓虹'):
        for o in D.collections[c].objects:
            if o.type!='MESH':continue
            for i,s in enumerate(o.material_slots):
                if s.material and s.material.name.startswith(('招牌','竖灯箱')):
                    p=next((p for p in o.data.polygons if p.material_index==i),None)
                    if p:at.setdefault(s.material.name,o.matrix_world@p.center)
    for m in D.materials:
        if not m.name.startswith(('招牌','竖灯箱')) or not m.users:continue
        g=G(m);b=g.bsdf()
        if not b:continue
        e0=b.inputs['Emission Strength'].default_value;tall=m.name.startswith('竖');r=h01(m.name);on=e0>.5 and r<(.55 if tall else .62);_nosample(m)
        uv=g.new('TexCoord').outputs['UV'];u=g.xyz(uv);ps=g.pos()

        n=3 if tall else 5+int(r*4);x=g.op('ADD',g.op('MULTIPLY',u[0],float(n)),r*.3);cell=g.op('FLOOR',x);fr=g.op('ABSOLUTE',g.op('SUBTRACT',g.op('FRACT',x),.5))
        wn=g.new('TexWhiteNoise',noise_dimensions='1D');g.put(wn.inputs['W'],g.op('ADD',cell,round(r*97,2)));dead=g.rng(wn.outputs['Value'],.16,.24,.10,1.);tint=g.rng(wn.outputs['Value'],0,1,.72,1.08)
        tube=g.op('MULTIPLY',g.rng(fr,.5,.06,.34,1.12),g.op('MULTIPLY',dead,tint));ends=g.op('MULTIPLY',g.rng(u[1],0.,.16,.35,1.),g.rng(u[1],1.,.86,.40,1.))

        dirt=g.op('MULTIPLY',g.rng(g.noise(ps,1.,5,.62,(7,7,.5)),.34,.62,.55,1.),g.op('MULTIPLY',g.rng(g.op('ADD',u[1],g.op('MULTIPLY',g.noise(ps,3.,4),.25)),.10,.42,.42,1.),g.rng(g.noise(ps,55.,2,.5),.66,.72,1.,.45)))
        c=g.src(b.inputs['Base Color']);cc=g.new('CombineColor');[g.put(i,dirt) for i in cc.inputs[:3]];b2=g.mix(1.,c,cc.outputs[0],'MULTIPLY');g.put(b.inputs['Base Color'],g.mix(1.,b2,(.55,.52,.46) if not on else (.8,.78,.72),'MULTIPLY'));g.put(b.inputs['Roughness'],g.rng(dirt,.4,1.,.7,.28))
        g.put(b.inputs['Emission Color'],g.mix(1.,g.src(b.inputs['Emission Color']) if b.inputs['Emission Color'].is_linked else c,(1.,.90,.74) if r<.3 else (.86,1.,.93) if r<.5 else (.97,.97,1.),'MULTIPLY'))
        g.put(b.inputs['Emission Strength'],g.op('MULTIPLY',g.op('MULTIPLY',tube,ends),g.op('MULTIPLY',dirt,(2.6 if tall else 2.0)*k*Q if on else 0.)))
        if m.name in at and on:lit.append(at[m.name])
    for o in D.collections['灯_招牌'].objects:
        if o.type!='LIGHT':continue
        p=o.matrix_world.translation;q=[a for a in lit if abs(a.y-p.y)<2.6 and abs(a.x-p.x)<2.5];o.visible_camera=False;o.visible_glossy=False
        if o.data.users>1:o.data=o.data.copy()
        o.data.energy=28*k*Q;o.hide_render=not q or dst(p.y)>45
        if q:SN.append((dst(p.y),o.name,o))
    for _,_,o in sorted(SN)[K['ns']:]:o.hide_render=True
    for i in range(4):
        m=D.materials.get('灯箱%d'%i)
        if m:_grime(m,.5)

def _grime(m,dark=.6,base=True):
    g=G(m);b=g.bsdf()
    if not b or g.N.get('ST'):return
    p=g.pos();z=g.xyz(p)[2];run=g.rng(g.noise(p,1.,5,.65,(6,6,.16)),.36,.62,.35,1.);big=g.rng(g.noise(p,.42,5,.62),.30,.70,.55,1.1);k=g.op('MULTIPLY',g.op('MULTIPLY',run,big),dark)
    foot=g.rng(g.op('ADD',z,g.op('MULTIPLY',g.noise(p,2.1,5),.7)),.35,1.25,.45,1.) if base else 1.
    cc=g.new('CombineColor');cc.name='ST';[g.put(cc.inputs[i],g.op('MULTIPLY',g.op('MULTIPLY',k,foot),t)) for i,t in enumerate((1.,.96,.90))]
    s=g.src(b.inputs['Base Color']);c=g.mix(1.,s,cc.outputs[0],'MULTIPLY')
    if base:salt=g.op('MULTIPLY',g.rng(g.op('ADD',z,g.op('MULTIPLY',g.noise(p,3.,6,.7),.6)),.95,.55),g.rng(g.noise(p,14.,6,.7),.46,.66,0.,.30));c=g.mix(salt,c,(.30,.29,.28))
    g.put(b.inputs['Base Color'],c)
def _shutter(m):
    g=G(m);b=g.bsdf()
    if not b or g.N.get('ST'):return
    p=g.pos();z=g.xyz(p)[2];low=g.op('ADD',z,g.op('MULTIPLY',g.noise(p,2.6,5,.65),.9))
    rust=g.op('MULTIPLY',g.rng(g.noise(p,7.,7,.72,(1,1,.5)),.50,.62),g.rng(low,1.35,.45,.25,1.));run=g.rng(g.noise(p,1.,5,.6,(11,11,.35)),.38,.62,.38,1.)
    cc=g.new('CombineColor');cc.name='ST';[g.put(i,run) for i in cc.inputs[:3]];c=g.mix(1.,g.src(b.inputs['Base Color']),cc.outputs[0],'MULTIPLY');c=g.mix(rust,c,g.mix(g.noise(p,24.,4),(.028,.011,.005),(.17,.062,.020)))
    slat=g.op('FRACT',g.op('MULTIPLY',z,36.96/6.28318*1.));c=g.mix(g.rng(slat,.22,.04,0.,.65),c,(.012,.011,.010));c=g.mix(g.rng(low,.62,.40,0.,.55),c,(.20,.20,.20));g.put(b.inputs['Base Color'],c)
    g.put(b.inputs['Metallic'],g.op('SUBTRACT',.55,g.op('MULTIPLY',rust,.55)));g.put(b.inputs['Roughness'],g.op('ADD',g.rng(g.noise(p,5.,5,.7),.3,.7,.28,.52),g.op('MULTIPLY',rust,.35)))

    dent=g.op('ADD',g.rng(g.noise(p,1.5,2,.4),.60,.74),g.op('MULTIPLY',g.rng(g.noise(p,3.7,1,.4),.64,.72),.5));bp=g.new('Bump',invert=True);bp.inputs['Strength'].default_value=.8;bp.inputs['Distance'].default_value=.045;g.put(bp.inputs['Height'],dent)
    b0=g.src(b.inputs['Normal']) if b.inputs['Normal'].is_linked else None
    if b0:g.t.links.new(b0,bp.inputs['Normal'])
    g.t.links.new(bp.outputs[0],b.inputs['Normal'])
def _windows(K):
    for o in D.collections['楼'].objects:
        if o.type!='MESH' or o.name=='远楼':continue
        me=o.data;ids={i for i,s in enumerate(o.material_slots) if s.material and s.material.name.startswith('亮窗')}
        if not ids:continue
        a=me.attributes.get('st_r') or me.attributes.new('st_r','FLOAT','FACE');v=[0.]*len(me.polygons)
        for p in me.polygons:
            if p.material_index in ids:r=h01(o.name,p.index);v[p.index]=0. if r<.45 else .25+1.0*(r-.45)
        a.data.foreach_set('value',v)
    for i in range(5):
        m=D.materials.get('亮窗%d'%i)
        if not m:continue
        g=G(m);b=g.bsdf();_nosample(m);r=g.new('Attribute',attribute_name='st_r').outputs['Fac'];g.put(b.inputs['Emission Strength'],g.op('MULTIPLY',g.src(b.inputs['Emission Strength']),g.op('MULTIPLY',r,.95*K['win']*Q)))
        b.inputs['Emission Color'].default_value=[(1,.55,.22,1),(1,.62,.30,1),(1,.48,.16,1),(1,.72,.45,1),(.45,.62,1,1)][i]
    m=D.materials.get('窗玻璃黑')
    if m:
        g=G(m);b=g.bsdf();p=g.pos();bp=g.new('Bump');bp.inputs['Strength'].default_value=.25;bp.inputs['Distance'].default_value=.02;g.put(bp.inputs['Height'],g.noise(p,1.6,1,.4));g.t.links.new(bp.outputs[0],b.inputs['Normal']);g.put(b.inputs['Roughness'],g.rng(g.noise(p,2.2,6,.7),.40,.70,.05,.45));b.inputs['Base Color'].default_value=(.010,.011,.013,1)
    m=D.materials.get('远楼面')
    if m:
        g=G(m);b=g.bsdf();_nosample(m)
        if b:g.put(b.inputs['Emission Strength'],g.op('MULTIPLY',g.src(b.inputs['Emission Strength']),.45*K['win']*Q))
def _ledges(path,near=42):
    """render script"""
    dst=lambda y:min(abs(y-p.y) for p,_ in path);sv=[];sf=[];iv=[];fi=[];R=random.Random(5)
    for o in D.collections['楼'].objects:
        if o.type!='MESH' or o.name=='远楼':continue
        me=o.data;nm=[s.material.name if s.material else '' for s in o.material_slots]
        for p in me.polygons:
            if p.normal.z<.9 or p.center.z<4 or p.center.z>24 or dst(p.center.y)>near:continue
            n=nm[p.material_index];stone=n=='石线脚' or n.startswith('檐口');esc=n.startswith('铸铁')
            if not(stone or esc):continue
            q=[me.vertices[i].co for i in p.vertices];a=[min(c[j] for c in q) for j in range(3)];b=[max(c[j] for c in q) for j in range(3)];lx,ly=b[0]-a[0],b[1]-a[1]
            if max(lx,ly)<.25 or min(lx,ly)<.02 or min(lx,ly)>.6 or max(lx,ly)>20:continue
            along=ly>lx;L_=max(lx,ly);w=min(lx,ly);n_=max(4,min(90,int(L_/.11)));m=4 if stone else 2;hh=(.055 if stone else .022);k0=len(sv);z=b[2]
            for i in range(n_+1):
                t=a[1 if along else 0]+L_*i/n_
                g=noise.fractal(V((t*1.3,z*3.1,p.center.x)),1.,2.,4)*.5+.62;g=max(0,min(1.15,g))*(.0 if i in(0,n_) else 1)
                for j in range(m+1):
                    s=j/m;e=(1-(2*s-1)**4);c=(a[0] if along else a[1])+w*(s*1.10-.05);zz=z-.004+hh*g*(.25+.75*e)-(.012 if j in(0,m) else 0);sv.append((c,t,zz) if along else (t,c,zz))
            sf+=[(k0+i*(m+1)+j,k0+(i+1)*(m+1)+j,k0+(i+1)*(m+1)+j+1,k0+i*(m+1)+j+1) for i in range(n_) for j in range(m)]
            if along and L_>.8 and(esc or h01(o.name,p.index)<.55):
                if esc and h01(o.name,p.index)>.34:continue
                x=(min(q,key=lambda c:abs(c.x)).x);t=a[1];zb=z-(.05 if esc else .09)
                while t<b[1]:
                    d=noise.noise(V((t*.9,z,x)))*.5+.5;t+=R.uniform(.03,.16)/max(.15,d)
                    if t>=b[1]:break
                    l=min(.55,(.05+R.expovariate(9))*(.4+1.6*d));r=.005+l*.030;k0=len(iv);c=V((x-math.copysign(.004,x),t,zb));bend=R.uniform(-.02,.02)
                    for j,(u,rr) in enumerate(((0,1.25),(.25,.8),(.5,.62),(.78,.33),(1,.04))):
                        for i in range(6):an=i*math.pi/3;iv.append((c.x+r*rr*math.cos(an)*(1+.15*(j%2)),c.y+r*rr*math.sin(an)+bend*u*u,zb-l*u+(.05 if j==0 else 0)))
                        if j:fi+=[(k0+(j-1)*6+i,k0+(j-1)*6+(i+1)%6,k0+j*6+(i+1)%6,k0+j*6+i) for i in range(6)]
    if sv:_obj('ST_窗台雪',sv,sf,(_mat('ST_积雪',(.60,.63,.69),.65),))
    if iv:_obj('ST_冰挂',iv,fi,(_mat('ST_冰',(.86,.92,.96),.07,Transmission_Weight=.85,IOR=1.31),))
    return len(sf),len(fi)
def _wires(path):
    v=[];f=[];mi=[];R=random.Random(9);y0=min(p.y for p,_ in path)-70;y1=max(p.y for p,_ in path)+20;y=y0
    while y<y1:
        z=R.uniform(7.6,10.5);d=R.uniform(-7,7);sag=R.uniform(.4,1.1);n=R.choice((1,2,3))
        if abs(y)>9:
            for j in range(n):P=[(-13+26*t,y+d*t+.05*j,z+.06*j-4*sag*(1+.1*j)*t*(1-t)) for t in(i/20 for i in range(21))];_sweep(P,.007+.003*(j==0),v,f,mi,0,4)
        y+=R.uniform(9,19)
    if v:_obj('ST_电线',v,f,(_mat('ST_高压线',(.03,.028,.026),.5),),mi)

def night(key='truck',fill=None,lamps=None,mist=None,detail=True,exposure=2.25):
    global Q
    S=bpy.context.scene;Q=.45*2**(2.25-exposure);S.view_settings.view_transform='AgX';S.view_settings.look='AgX - Medium High Contrast' if exposure>1.5 else 'None';S.view_settings.exposure=exposure;K=KEYS[key];path=_campath();_sky(K['sky']);main=_lamps(K,fill,lamps or {},path);_neon(K,path);_signs(K,path);_windows(K)
    for n in('砖红','砖旧','砖深','砖漆','砖褐'):
        if n in D.materials:_grime(D.materials[n],.62)
    for n in('石线脚','檐口灰','檐口绿','檐口褐','塑料白','卷帘盒','铸铁绿','门灰','门红','门绿','篷红','篷绿','篷蓝','铸铁黑','灯杆灰'):
        if n in D.materials:_grime(D.materials[n],.72,n in('石线脚','铸铁绿','门灰','门红','门绿','卷帘盒','灯杆灰'))
    for i in range(12):
        if '卷帘%d'%i in D.materials:_shutter(D.materials['卷帘%d'%i])
    if detail:_ledges(path);_wires(path)

    for o in S.objects:
        if o.type!='LIGHT':continue
        if o.name.startswith('拱门光'):o.data.energy=900*Q
        elif o.name.startswith('绿灯光'):o.data.energy=6*Q
        elif o.name.startswith('蒸汽光'):o.data.energy=300*Q
        elif o.name.startswith('烧腊'):
            o.hide_render=min((o.matrix_world.translation-p).length for p,_ in path)>60
            o.data.energy*=Q*(1. if key=='duck' else .3)
    d=K['mist'] if mist is None else mist
    if d and 'LOOK_HAZE' not in D.objects:
        import sys;sys.path.insert(0,HERE+'/../lib');import look
        ys=[p.y for p,_ in path];look.haze(d,box=((-13.6,min(ys)-95,-.3),(13.6,max(ys)+8,max(15.,max(p.z for p,_ in path)+2))),color=(.95,.96,1),aniso=.62)
    n=[o.name for o in S.objects if o.type=='LIGHT' and not o.hide_render];print('夜街',key,'开着的灯',len(n),'主光',main);return dict(main=main,lights=n)

def _lib():
    if D.meshes.get('SP_trashbag'):return
    with D.libraries.load(HERE+'/street.blend') as (a,b):b.meshes=[m for m in a.meshes if m.startswith('SP_')]
    for n in('trashbag','fire_hydrant','cardboard_box_01','metal_trash_can','plastic_crate_01','plastic_crate_02','wooden_crate_02'):
        for me in D.meshes:
            if me.name.startswith('SP_'+n):
                for m in me.materials:
                    if m:_snowcap(m,.55 if n=='trashbag' else .75,wet=n.startswith('cardboard'))
def _snowcap(m,amt=.7,wet=False):
    """render script"""
    g=G(m);b=g.bsdf()
    if not b or g.N.get('ST_S'):return
    ge=g.new('NewGeometry');p=ge.outputs['Position'];nz=g.xyz(ge.outputs['Normal'])[2];k=g.op('ADD',g.op('MULTIPLY',g.noise(p,9.,7,.7),.75),g.op('MULTIPLY',nz,.62));f=g.rng(k,1.02-.30*amt,1.10-.30*amt)
    out=next(n for n in g.N if n.type=='OUTPUT_MATERIAL');sh=out.inputs['Surface'].links[0].from_socket;s=g.new('BsdfPrincipled');s.name='ST_S';s.inputs['Base Color'].default_value=(.58,.61,.67,1);s.inputs['Roughness'].default_value=.62
    bp=g.new('Bump');bp.inputs['Strength'].default_value=.6;bp.inputs['Distance'].default_value=.012;g.put(bp.inputs['Height'],g.noise(p,46.,5,.7));g.t.links.new(bp.outputs[0],s.inputs['Normal'])
    if wet:
        o=g.xyz(g.new('TexCoord').outputs['Object'])[2];w=g.rng(g.op('ADD',o,g.op('MULTIPLY',g.noise(p,8.,5),.12)),.17,.07,0.,.72);g.put(b.inputs['Base Color'],g.mix(w,g.src(b.inputs['Base Color']),(.030,.019,.011)));g.put(b.inputs['Roughness'],g.op('SUBTRACT',.85,g.op('MULTIPLY',w,.5)))
    x=g.new('MixShader');g.put(x.inputs[0],f);g.t.links.new(sh,x.inputs[1]);g.t.links.new(s.outputs[0],x.inputs[2]);g.t.links.new(x.outputs[0],out.inputs['Surface'])
def _ground():
    from mathutils.bvhtree import BVHTree
    v=[];f=[]
    for o in D.collections['路面'].objects:
        if o.type=='MESH' and o.name.startswith(('坚尼街路面','近段','横街','人行道','路缘','雪堆')):k=len(v);v+=[o.matrix_world@a.co for a in o.data.vertices];f+=[[k+i for i in p.vertices] for p in o.data.polygons]
    b=BVHTree.FromPolygons(v,f)
    def z(x,y):h=b.ray_cast(V((x,y,1.2)),V((0,0,-1)))[0];return h.z if h else .15
    return z
def _bm(n,parts,mats,bevel=.012):
    """render script"""
    import bmesh
    bm=bmesh.new()
    for q in parts:
        c,s,m=q[:3];r=bmesh.ops.create_cube(bm,size=1);bmesh.ops.scale(bm,vec=s,verts=r['verts']);e=list({e for v in r['verts'] for e in v.link_edges});fs={f for v in r['verts'] for f in v.link_faces}
        for f in fs:f.material_index=m
        w=min(bevel,min(s)*.3);r2=bmesh.ops.bevel(bm,geom=e,offset=w,segments=3,profile=.6,affect='EDGES');vs={v for f in r2['faces'] for v in f.verts}|{v for v in r['verts'] if v.is_valid}
        for f in {f for v in vs for f in v.link_faces}:f.material_index=m;f.smooth=True
        bmesh.ops.translate(bm,vec=c,verts=list(vs))
    me=D.meshes.new(n);bm.to_mesh(me);bm.free()
    for m in mats:me.materials.append(m)
    return me
def _paint(n,c,rust=.5):
    """render script"""
    m=D.materials.get(n)
    if m:return m
    m=D.materials.new(n);g=G(m);b=g.bsdf();q=g.new('TexCoord').outputs['Object'];ge=g.new('NewGeometry');pt=g.rng(ge.outputs['Pointiness'],.505,.56);k=g.rng(g.op('ADD',g.noise(q,11.,8,.72),g.op('MULTIPLY',pt,.28)),.60,.66);z=g.xyz(q)[2]
    a=g.mix(g.rng(g.noise(q,3.,6,.7),.35,.7,0.,.6),c,tuple(x*.32 for x in c));run=g.rng(g.noise(q,1.,5,.6,(16,16,1.4)),.52,.66,0.,.6*rust);a=g.mix(run,a,(.07,.028,.011));a=g.mix(g.op('MULTIPLY',k,rust+.3,clamp=True),a,g.mix(g.noise(q,40.,3),(.035,.014,.006),(.14,.055,.02)));a=g.mix(g.rng(g.op('ADD',z,g.op('MULTIPLY',g.noise(q,6.,5),.25)),.34,.10,0.,.6),a,(.17,.165,.155))
    g.put(b.inputs['Base Color'],a);g.put(b.inputs['Roughness'],g.op('ADD',g.rng(g.noise(q,7.,6,.7),.3,.7,.22,.55),g.op('MULTIPLY',k,.35)));bp=g.new('Bump',invert=True);bp.inputs['Strength'].default_value=.5;bp.inputs['Distance'].default_value=.0015;g.put(bp.inputs['Height'],k);g.t.links.new(bp.outputs[0],b.inputs['Normal']);_snowcap(m,.8);return m
def _newsbox(i):
    me=D.meshes.get('SP_newsbox%d'%i)
    if me:return me
    p=_paint('ST_报箱漆%d'%i,((.025,.055,.21),(.30,.022,.018),(.36,.23,.02))[i%3]);k=_mat('ST_黑胶',(.012,.012,.013),.5);gl=_mat('ST_报箱窗',(.02,.022,.024),.16);st=_paint('ST_旧钢',(.23,.235,.24),.35);w,d=.50,.44
    P=[((0,0,.68),(w,d,.62),0),((0,0,1.02),(w+.03,d+.03,.07),0),((0,d*.5+.006,.76),(w*.80,.018,.40),3),((0,d*.5+.014,.77),(w*.66,.012,.30),2),((0,d*.5+.030,.995-.05),(w*.40,.035,.028),3),((0,d*.5+.02,.50),(w*.84,.014,.10),1),((w*.32,d*.5-.01,1.10),(.13,.12,.14),3),((w*.32,d*.5+.053,1.115),(.05,.012,.006),1),((w*.32,d*.5+.053,1.075),(.045,.01,.03),1)]
    P+=[((sx*w*.42,sy*d*.40,.19),(.035,.035,.38),1) for sx in(-1,1) for sy in(-1,1)]+[((sx*w*.42,0,.02),(.05,d,.03),1) for sx in(-1,1)]
    return _bm('SP_newsbox%d'%i,P,(p,k,gl,st),.010)
def _hatch():
    """render script"""
    me=D.meshes.get('SP_hatch')
    if me:return me
    m=D.materials.new('ST_花纹钢板');g=G(m);b=g.bsdf();q=g.new('TexCoord').outputs['Object'];x=g.xyz(q);s=34.
    def dia(a,o):
        u=g.op('ADD',g.op('MULTIPLY',g.op('ADD',x[0],g.op('MULTIPLY',x[1],a)),s*.7),o);v=g.op('ADD',g.op('MULTIPLY',g.op('SUBTRACT',x[1],g.op('MULTIPLY',x[0],a)),s*.7),o);f=lambda t:g.op('ABSOLUTE',g.op('SUBTRACT',g.op('FRACT',t),.5));return g.rng(g.op('ADD',g.op('POWER',g.op('MULTIPLY',f(u),2.6),2.),g.op('POWER',g.op('MULTIPLY',f(v),8.),2.)),1.,.5)
    h=g.op('MAXIMUM',dia(1.,0.),dia(-1.,.5));r=g.rng(g.noise(q,5.,8,.7),.46,.62);g.put(b.inputs['Base Color'],g.mix(g.op('MULTIPLY',r,g.op('SUBTRACT',1.,g.op('MULTIPLY',h,.7))),(.11,.112,.115),(.060,.026,.012)));b.inputs['Metallic'].default_value=.7;g.put(b.inputs['Roughness'],g.op('ADD',g.op('MULTIPLY',r,.35),g.op('SUBTRACT',.42,g.op('MULTIPLY',h,.16))));bp=g.new('Bump');bp.inputs['Strength'].default_value=1.;bp.inputs['Distance'].default_value=.004;g.put(bp.inputs['Height'],h);g.t.links.new(bp.outputs[0],b.inputs['Normal']);_snowcap(m,.12)
    st=_paint('ST_旧钢',(.23,.235,.24),.35);P=[((s_*.42,0,.02),(.82,1.36,.03),0) for s_ in(-1,1)]+[((s_*.87,0,.014),(.06,1.5,.05),1) for s_ in(-1,1)]+[((0,s_*.72,.014),(1.76,.06,.05),1) for s_ in(-1,1)]+[((s_*.80,y,.045),(.09,.11,.022),1) for s_ in(-1,1) for y in(-.45,0,.45)]+[((s_*.10,0,.042),(.03,.14,.014),1) for s_ in(-1,1)]
    return _bm('SP_hatch',P,(m,st),.005)
def _grate():
    """render script"""
    me=D.meshes.get('SP_grate')
    if me:return me
    st=_paint('ST_铸铁箅',(.05,.05,.052),.8);k=_mat('ST_黑洞',(.002,.002,.002),.9);P=[((0,0,-.05),(.52,.80,.02),1)]+[((s*.27,0,0),(.05,.86,.05),0) for s in(-1,1)]+[((0,s*.41,0),(.56,.05,.05),0) for s in(-1,1)]+[((0,-.35+i*.07,-.004),(.50,.030,.040),0) for i in range(11)]+[((0,0,-.012),(.03,.80,.035),0)]
    return _bm('SP_grate',P,(st,k),.005)
def _gutter(y0,y1,s,z):
    """render script"""
    m=D.materials.get('ST_沟冰')
    if not m:
        m=D.materials.new('ST_沟冰');g=G(m);b=g.bsdf();p=g.pos();a=g.new('Attribute',attribute_name='e').outputs['Fac'];n=g.noise(p,6.,8,.68);f=g.rng(g.noise(p,3.,7,.72,(1,.45,1)),.46,.66);bub=g.rng(g.noise(p,85.,2,.5),.63,.70,0.,.5)
        g.put(b.inputs['Base Color'],g.mix(g.op('MAXIMUM',f,bub),(.012,.013,.014),(.34,.36,.39)));g.put(b.inputs['Roughness'],g.op('MULTIPLY_ADD',f,.42,.05));b.inputs['Coat Weight'].default_value=.4;g.put(b.inputs['Alpha'],g.rng(g.op('ADD',a,g.op('MULTIPLY',g.op('SUBTRACT',n,.5),.9)),.30,.42));bp=g.new('Bump');bp.inputs['Strength'].default_value=.35;bp.inputs['Distance'].default_value=.02;g.put(bp.inputs['Height'],g.op('ADD',g.noise(p,2.2,3),g.op('MULTIPLY',f,.3)));g.t.links.new(bp.outputs[0],b.inputs['Normal'])
    n=max(4,int((y1-y0)/.12));w=9;v=[];e=[]
    for i in range(n+1):
        y=y0+(y1-y0)*i/n;W=.62+.30*noise.noise(V((y*.7,s,3)))
        for j in range(w+1):x=s*(8.40-W*j/w);v.append((x,y,z(x,y)+.012+.006*noise.noise(V((x*3,y*2,0)))));e.append(min(1,3*(1-j/w))*min(1,(n-i)/6,i/6))
    f=[(i*(w+1)+j,(i+1)*(w+1)+j,(i+1)*(w+1)+j+1,i*(w+1)+j+1) for i in range(n) for j in range(w)];o=_obj('ST_沟冰',v,f,(m,));o.data.attributes.new('e','FLOAT','POINT').data.foreach_set('value',e);return o
def street_details(y0,y1,side=-1,seed=1,keep=(),clear=.75):
    """render script"""
    _lib();s=1 if side>0 else -1;R=random.Random(seed*101+int(y0*10));z=_ground();S=bpy.context.scene;made=[]
    cp=[p for p,_ in _campath()];cp=[a.lerp(b,t/8) for a,b in zip(cp,cp[1:]+cp[-1:]) for t in range(8)] if S.camera else []
    solid=[(o.matrix_world.translation.x,o.matrix_world.translation.y,.35) for o in D.objects if o.name.startswith('咪表') and not o.hide_render]+[(s*8.95,o.location.y,.4) for o in D.objects if o.name.startswith('街灯') and o.type=='LIGHT' and o.location.x*s>0]
    for o in D.collections['街上杂物'].objects:
        p=o.matrix_world.translation
        if o.name.startswith(('trashbag','cardboard','plastic_crate','fire_hydrant','metal_trash')) and p.x*s>7.5 and y0-.3<p.y<y1+.3:o.hide_render=o.hide_viewport=True
    def free(x,y,r):return all((p.x-x)**2+(p.y-y)**2>(clear+r)**2 or p.z>3.2 for p in cp) and all((a-x)**2+(b-y)**2>(c+r)**2 for a,b,c in(*solid,*keep)) and y0<=y<=y1 and abs(y)>7
    def put(me,x,y,dz=0.,rot=None,sc=1.,tilt=0.,r=None):
        m=D.meshes[me] if isinstance(me,str) else me;o=D.objects.new('ST_件_'+m.name[3:],m);_col().objects.link(o);o.location=(x,y,z(x,y)+dz);o.scale=(sc,)*3 if not isinstance(sc,tuple) else sc;o.rotation_euler=(R.uniform(-tilt,tilt),R.uniform(-tilt,tilt),R.uniform(0,6.28) if rot is None else rot);made.append(o)
        if r:solid.append((x,y,r))
        return o
    def spot(x0,x1,r,n=60):
        for _ in range(n):
            x,y=s*R.uniform(x0,x1),R.uniform(y0+r,max(y0+r,y1-r))
            if free(x,y,r):return x,y
    def heap(x,y,n,rad_):
        """render script"""
        P=[]
        for i in range(n):
            t=i/max(1,n);sc=R.uniform(1.05,1.55);a=R.uniform(0,6.28);d=rad_*math.sqrt(R.random())*(1-.55*t);px,py=x+d*math.cos(a)*.75,y+d*math.sin(a)*1.35;h=max([q[2]+.24*q[3]*max(0,1-math.hypot(px-q[0],py-q[1])/(.40*q[3])) for q in P] or [0.]);h=0. if h<.05 else h
            h=min(h,.62);P.append((px,py,h,sc));put('SP_trashbag',px,py,h-.03,sc=(sc*R.uniform(.9,1.1),sc*R.uniform(.9,1.15),sc*R.uniform(.72,1.0)),tilt=.32 if h else .12)
        solid.append((x,y,rad_+.25))
    boxes=[m.name for m in D.meshes if m.name.startswith('SP_cardboard')];L=y1-y0;by=lambda rot:rot
    p=spot(9.15,9.35,.3)
    if p:put('SP_fire_hydrant',*p,rot=R.uniform(-.2,.2)+(math.pi/2 if s<0 else -math.pi/2),r=.35)
    for k in range(max(1,round(L/7))):
        p=spot(9.3,9.8,.7)
        if p:
            heap(*p,R.randint(6,9),.72)
            for i in range(R.randint(3,6)):
                a=R.uniform(0,6.28);q=(p[0]+.70*math.cos(a),p[1]+.95*math.sin(a))
                if free(*q,.0) or True:
                    if all((c.x-q[0])**2+(c.y-q[1])**2>clear**2 or c.z>3.2 for c in cp):put(R.choice(boxes),*q,dz=0,sc=(R.uniform(1.0,1.7),R.uniform(1.0,1.5),R.uniform(.7,1.3)),tilt=.10)
    for k in range(max(1,round(L/8))):
        p=spot(12.0,12.45,.45)
        if p:
            h=0
            for i in range(R.randint(2,4)):sc=R.uniform(1.25,1.7)*(1-.1*i);put(R.choice(boxes),p[0]+R.uniform(-.05,.05),p[1]+R.uniform(-.08,.08),h,rot=R.gauss(0,.25),sc=(sc,sc,sc*.8));h+=.225*sc*.8
            solid.append((*p,.5));q=(p[0],p[1]+R.choice((-1,1))*.72);h=0
            if free(*q,.2):
                for i in range(R.randint(2,5)):o=put('SP_plastic_crate_02',*q,dz=h,rot=R.gauss(0,.12),sc=1.);h+=o.dimensions.z*.94 if o.dimensions.z else .24
    p=spot(9.2,9.45,.55)
    if p:
        for i in range(R.randint(2,3)):put(_newsbox(i+seed),p[0]+R.uniform(-.03,.03),p[1]+i*.56-.5,rot=(math.pi/2 if s<0 else -math.pi/2)*-1+R.gauss(0,.05),tilt=.02,r=.35)
    p=spot(9.3,9.7,.4)
    if p and D.meshes.get('SP_metal_trash_can'):put('SP_metal_trash_can',*p,r=.4,tilt=.03)
    p=spot(11.4,11.7,.9)
    if p:put(_hatch(),*p,dz=.0,rot=math.pi/2,r=.9)
    gy=R.uniform(y0+.6,max(y0+.6,y1-.6));put(_grate(),s*8.05,gy,dz=.02,rot=0.);_gutter(y0,y1,s,z)
    print('近景件',len(made),'件',(y0,y1,side));return made
