"""render script"""
from kit21 import *
import text3d as _T
from mathutils import Matrix
PI=math.pi
class _O:pass
def _col():
    c=D.collections.get('道具21')
    if not c:c=D.collections.new('道具21');S.collection.children.link(c)
    return c
def _put(n,data,loc=(0,0,0),rot=(0,0,0),parent=None):
    o=D.objects.new(n,data);_col().objects.link(o);o.location=loc;o.rotation_euler=rot;o.parent=parent;return o
def _mat(name,col,rough=.5,metal=0,sheen=0,coat=0,bump=0,scale=300,var=0,rvar=0):
    n='P21_'+name
    if n in D.materials:return D.materials[n]
    m=D.materials.new(n);m.use_nodes=True;t=m.node_tree;b=next(x for x in t.nodes if x.type=='BSDF_PRINCIPLED');I=b.inputs
    I['Base Color'].default_value=(*col,1);I['Roughness'].default_value=rough;I['Metallic'].default_value=metal;I['Sheen Weight'].default_value=sheen;I['Sheen Roughness'].default_value=.35;I['Coat Weight'].default_value=coat
    if bump or var or rvar:
        c=t.nodes.new('ShaderNodeTexCoord');z=t.nodes.new('ShaderNodeTexNoise');z.inputs['Scale'].default_value=scale;z.inputs['Detail'].default_value=6;t.links.new(c.outputs['Object'],z.inputs['Vector'])
        if bump:u=t.nodes.new('ShaderNodeBump');u.inputs['Strength'].default_value=bump;u.inputs['Distance'].default_value=.0015;t.links.new(z.outputs[0],u.inputs['Height']);t.links.new(u.outputs[0],I['Normal'])
        def mr(a,b_):
            q=t.nodes.new('ShaderNodeMapRange');q.inputs[1].default_value=.32;q.inputs[2].default_value=.68;q.inputs[3].default_value=a;q.inputs[4].default_value=b_;t.links.new(z.outputs[0],q.inputs[0]);return q.outputs[0]
        if var:h=t.nodes.new('ShaderNodeHueSaturation');h.inputs['Color'].default_value=(*col,1);t.links.new(mr(1-var,1+var),h.inputs['Value']);t.links.new(h.outputs[0],I['Base Color'])
        if rvar:t.links.new(mr(max(0,rough-rvar),rough+rvar),I['Roughness'])
    return m
def _glass():
    """render script"""
    if 'P21_表蒙' in D.materials:return D.materials['P21_表蒙']
    m=D.materials.new('P21_表蒙');m.use_nodes=True;t=m.node_tree;t.nodes.clear();N=t.nodes.new;o=N('ShaderNodeOutputMaterial');x=N('ShaderNodeMixShader');a=N('ShaderNodeBsdfTransparent');g=N('ShaderNodeBsdfGlossy');g.inputs['Roughness'].default_value=.03
    lw=N('ShaderNodeFresnel');lw.inputs[0].default_value=1.45;t.links.new(lw.outputs[0],x.inputs[0]);t.links.new(a.outputs[0],x.inputs[1]);t.links.new(g.outputs[0],x.inputs[2]);t.links.new(x.outputs[0],o.inputs[0]);return m
def _oldgold():
    """render script"""
    if 'P21_表金' in D.materials:return D.materials['P21_表金']
    m=_mat('表金',(.70,.44,.17),.24,1);t=m.node_tree;N=t.nodes.new;L=t.links.new;b=next(x for x in t.nodes if x.type=='BSDF_PRINCIPLED').inputs;c=N('ShaderNodeTexCoord');hs=[]
    for rot,sc in((.4,(900,28,300)),(1.9,(700,20,300)),(2.7,(1500,60,300))):
        mp=N('ShaderNodeMapping');mp.inputs['Rotation'].default_value=(0,0,rot);mp.inputs['Scale'].default_value=sc;L(c.outputs['Object'],mp.inputs[0]);z=N('ShaderNodeTexNoise');z.inputs['Scale'].default_value=1;z.inputs['Detail'].default_value=2;L(mp.outputs[0],z.inputs['Vector']);q=N('ShaderNodeMapRange');q.inputs[1].default_value=.60;q.inputs[2].default_value=.70;L(z.outputs[0],q.inputs[0]);hs.append(q.outputs[0])
    a=N('ShaderNodeMath');a.operation='MAXIMUM';L(hs[0],a.inputs[0]);L(hs[1],a.inputs[1]);d=N('ShaderNodeMath');d.operation='MAXIMUM';L(a.outputs[0],d.inputs[0]);L(hs[2],d.inputs[1])
    g=N('ShaderNodeTexNoise');g.inputs['Scale'].default_value=180;g.inputs['Detail'].default_value=5;L(c.outputs['Object'],g.inputs['Vector'])
    r=N('ShaderNodeMath');r.operation='MULTIPLY_ADD';L(d.outputs[0],r.inputs[0]);r.inputs[1].default_value=.16;rr=N('ShaderNodeMapRange');rr.inputs[1].default_value=.35;rr.inputs[2].default_value=.7;rr.inputs[3].default_value=.16;rr.inputs[4].default_value=.42;L(g.outputs[0],rr.inputs[0]);L(rr.outputs[0],r.inputs[2]);L(r.outputs[0],b['Roughness'])
    u=N('ShaderNodeBump');u.invert=True;u.inputs['Strength'].default_value=.35;u.inputs['Distance'].default_value=.00012;L(d.outputs[0],u.inputs['Height']);L(u.outputs[0],b['Normal'])
    ao=N('ShaderNodeAmbientOcclusion');ao.samples=4;ao.inputs['Distance'].default_value=.0022;ar=N('ShaderNodeMapRange');ar.inputs[1].default_value=.35;ar.inputs[2].default_value=.95;L(ao.outputs['AO'],ar.inputs[0]);mx=N('ShaderNodeMix');mx.data_type='RGBA';L(ar.outputs[0],mx.inputs[0]);mx.inputs[6].default_value=(.10,.05,.018,1);mx.inputs[7].default_value=(.70,.44,.17,1);L(mx.outputs[2],b['Base Color']);return m
def _enamel():
    """render script"""
    if 'P21_珐琅' in D.materials:return D.materials['P21_珐琅']
    m=_mat('珐琅',(.74,.70,.60),.12,coat=.5);t=m.node_tree;N=t.nodes.new;L=t.links.new;b=next(x for x in t.nodes if x.type=='BSDF_PRINCIPLED').inputs;c=N('ShaderNodeTexCoord')
    w=N('ShaderNodeTexNoise');w.inputs['Scale'].default_value=150;w.inputs['Detail'].default_value=3;L(c.outputs['Object'],w.inputs['Vector']);ad=N('ShaderNodeVectorMath');ad.operation='MULTIPLY_ADD';L(w.outputs[1],ad.inputs[0]);ad.inputs[1].default_value=(.0045,)*3;L(c.outputs['Object'],ad.inputs[2])
    v=N('ShaderNodeTexVoronoi');v.feature='DISTANCE_TO_EDGE';v.voronoi_dimensions='2D';v.inputs['Scale'].default_value=62;L(ad.outputs[0],v.inputs['Vector']);k=N('ShaderNodeMapRange');k.inputs[1].default_value=.004;k.inputs[2].default_value=.011;k.inputs[3].default_value=1;k.inputs[4].default_value=0;L(v.outputs[0],k.inputs[0])
    n2=N('ShaderNodeTexNoise');n2.inputs['Scale'].default_value=55;L(c.outputs['Object'],n2.inputs['Vector']);g=N('ShaderNodeMapRange');g.inputs[1].default_value=.50;g.inputs[2].default_value=.60;g.inputs[4].default_value=.55;L(n2.outputs[0],g.inputs[0]);mu=N('ShaderNodeMath');mu.operation='MULTIPLY';L(k.outputs[0],mu.inputs[0]);L(g.outputs[0],mu.inputs[1])
    ln=N('ShaderNodeVectorMath');ln.operation='LENGTH';L(c.outputs['Object'],ln.inputs[0]);e=N('ShaderNodeMapRange');e.inputs[1].default_value=.010;e.inputs[2].default_value=.0235;L(ln.outputs['Value'],e.inputs[0]);m1=N('ShaderNodeMix');m1.data_type='RGBA';L(e.outputs[0],m1.inputs[0]);m1.inputs[6].default_value=(.76,.72,.62,1);m1.inputs[7].default_value=(.60,.50,.34,1)
    m2=N('ShaderNodeMix');m2.data_type='RGBA';L(mu.outputs[0],m2.inputs[0]);L(m1.outputs[2],m2.inputs[6]);m2.inputs[7].default_value=(.10,.055,.025,1);L(m2.outputs[2],b['Base Color']);return m
class _G:
    def __init__(s):s.V=[];s.F=[];s.I=[]
    def add(s,V,F,i=0,M=None):
        b=len(s.V);s.V+=[(M@Vector(v) if M else Vector(v)) for v in V];s.F+=[tuple(b+k for k in f) for f in F];s.I+=[i]*len(F);return s
    def lathe(s,pr,n=32,i=0,M=None):
        return s.add([(r*math.cos(2*PI*k/n),r*math.sin(2*PI*k/n),z) for r,z in pr for k in range(n)],[(a*n+k,a*n+(k+1)%n,(a+1)*n+(k+1)%n,(a+1)*n+k) for a in range(len(pr)-1) for k in range(n)],i,M)
    def box(s,c,d,i=0,M=None):
        x,y,z=[v/2 for v in d];m=Matrix.Translation(c);return s.add([(a*x,b*y,e*z) for e in(-1,1) for a,b in((-1,-1),(1,-1),(1,1),(-1,1))],[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],i,(M@m) if M else m)
    def torus(s,R,r,i=0,M=None,n=20,k=8,sx=1.):
        return s.add([((R*sx+r*math.cos(b))*math.cos(a) if sx==1 else R*sx*math.cos(a)+r*math.cos(b)*math.cos(a),(R+r*math.cos(b))*math.sin(a),r*math.sin(b)) for a in[2*PI*q/n for q in range(n)] for b in[2*PI*q/k for q in range(k)]],[(a*k+b,((a+1)%n)*k+b,((a+1)%n)*k+(b+1)%k,a*k+(b+1)%k) for a in range(n) for b in range(k)],i,M)
    def poly(s,P,z,h,i=0,M=None):
        n=len(P);return s.add([(x,y,z) for x,y in P]+[(x,y,z+h) for x,y in P],[tuple(range(n))[::-1],tuple(range(n,2*n))]+[(k,(k+1)%n,n+(k+1)%n,n+k) for k in range(n)],i,M)
    def done(s,n,mats,smooth=True):
        m=D.meshes.new(n);m.from_pydata([tuple(v) for v in s.V],[],s.F);m.update()
        for x in mats:m.materials.append(x)
        m.polygons.foreach_set('material_index',s.I);m.polygons.foreach_set('use_smooth',[smooth]*len(m.polygons));return m

def _velvet():
    """render script"""
    if 'P21_黑绒' in D.materials:return D.materials['P21_黑绒']
    m=_mat('黑绒',(.0040,.0037,.0046),.92,sheen=.26,bump=.35,scale=900,var=.35);t=m.node_tree;b=next(x for x in t.nodes if x.type=='BSDF_PRINCIPLED');I=b.inputs;I['Sheen Roughness'].default_value=.24;I['Sheen Tint'].default_value=(.62,.55,.58,1)
    N=lambda k:t.nodes.new('ShaderNode'+k);K=t.links.new
    tc=N('TexCoord');mp=N('Mapping');mp.inputs['Scale'].default_value=(1,.38,.6);mp.inputs['Rotation'].default_value=(0,0,.35);K(tc.outputs['Object'],mp.inputs[0]);z=N('TexNoise');z.inputs['Scale'].default_value=11;z.inputs['Detail'].default_value=2.5;z.inputs['Distortion'].default_value=.9;K(mp.outputs[0],z.inputs['Vector'])
    big=N('Bump');big.inputs['Strength'].default_value=1;big.inputs['Distance'].default_value=.028;K(z.outputs[0],big.inputs['Height'])
    fine=next(x for x in t.nodes if x.type=='BUMP' and x!=big);K(big.outputs[0],fine.inputs['Normal'])
    a=N('Attribute');a.attribute_name='压';q=N('MapRange');q.inputs[3].default_value=.92;q.inputs[4].default_value=.60;K(a.outputs['Fac'],q.inputs[0]);K(q.outputs[0],I['Roughness']);return m
def bier(loc=(0,27.9,0),rot=0.,seed=5):
    r=random.Random(seed);b=_O();b.top=.5;b.half=(.32,1.01);root=b.root=_put('停棺架',None,loc,(0,0,rot));HX,HY=b.half;H=.4985;rc=.035
    velvet=_velvet();gold=_mat('流苏金',(.60,.36,.10),.42,.85,bump=.5,scale=500,var=.25);brass=_mat('黄铜',(.62,.42,.16),.27,1,bump=.1,scale=60,rvar=.1);oak=_mat('架木',(.07,.032,.014),.42,coat=.3,bump=.3,scale=40,var=.3);rub=_mat('脚轮胶',(.015,.015,.016),.6)

    P=[]
    def seg(a,c,n):
        for k in range(n):P.append((a[0]+(c[0]-a[0])*k/n,a[1]+(c[1]-a[1])*k/n,None))
    def arc(cx,cy,a0,n=10):
        for k in range(n):a=a0+PI/2*k/n;P.append((cx+rc*math.cos(a),cy+rc*math.sin(a),(cx,cy)))
    seg((HX,-HY+rc),(HX,HY-rc),200);arc(HX-rc,HY-rc,0);seg((HX-rc,HY),(-HX+rc,HY),64);arc(-HX+rc,HY-rc,PI/2);seg((-HX,HY-rc),(-HX,-HY+rc),200);arc(-HX+rc,-HY+rc,PI);seg((-HX+rc,-HY),(HX-rc,-HY),64);arc(HX-rc,-HY+rc,-PI/2)
    m=len(P);L=[0]
    for k in range(1,m+1):L.append(L[-1]+math.dist(P[k%m][:2],P[k-1][:2]))
    tot=L[-1];nr=[]
    for k in range(m):
        a,c=P[k-1],P[(k+1)%m];t=Vector((c[0]-a[0],c[1]-a[1],0)).normalized();nr.append(Vector((t.y,-t.x,0)))
    def corner(x,y):return math.exp(-((abs(x)-HX)**2+(abs(y)-HY)**2)/.018)
    rows=36;V=[];W=[]

    def folds(rr,n,wa,wb):
        L_=[];s_=0
        while s_<tot:
            w=rr.uniform(wa,wb);L_.append((s_+w*rr.uniform(.3,.7),w,rr.uniform(.45,1.),max(0,rr.gauss(.04,.05)),rr.uniform(-.10,.10),rr.uniform(.25,.75)));s_+=w*rr.uniform(.8,1.25)
        return L_
    FD=folds(random.Random(seed+1),0,.050,.125)
    def pleat(s,d,L_=FD):
        f=0.
        for c0,w,am,d0,dr,sk in L_:
            u=s-c0-dr*d;u-=tot*round(u/tot);u/=w*(.62+.5*d)
            if abs(u)<1:
                u=u/(1+sk-.5) if u>0 else u/(1.5-sk);
                if abs(u)<1:k=max(0,min(1,(d-d0)/.22));f+=am*k*k*(3-2*k)*(1-abs(u))**1.35*(1+.35*abs(u))
        return f-.33*min(1,d/.25)
    PR=[]
    def row(d,off=0.,mul=1.,prof=pleat):
        for k in range(m):
            x,y,_=P[k];n=nr[k];c=corner(x,y);f=prof(L[k],d);o=.006+.014*(d/.45)+.034*f*mul+c*(.055*(d/.45))+off+.0022*noise.noise((L[k]*26,d*17,seed))
            if d<.02:o*=d/.02;z=H-.012*(1-math.cos(min(1,d/.02)*PI/2))-(d if d>.004 else d*.5)
            else:z=H-d
            z+=.006*c*min(1,d/.3)+(.003*math.sin(L[k]*9+2)-.007*f)*(d/.45);p=Vector((x,y,z))+n*o;V.append(p)
            e=(d/.45)**1.6;fl=.6+.4*math.sin(L[k]*8+3)+.35*noise.noise((L[k]*3,d*4,7));W.append(p+Vector((.012*e*math.sin(L[k]*13),.17*e*(.75+.35*fl)*(1 if n.y>-.3 else .55),(.10 if n.y>-.5 else .02)*e*fl)))
    for j in range(rows+1):row((H-.03)*j/rows)
    F=[(j*m+(k+1)%m,j*m+k,(j+1)*m+k,(j+1)*m+(k+1)%m) for j in range(rows) for k in range(m)]

    FV_=folds(random.Random(seed+7),0,.035,.085);v0=len(V);VR=12
    for j in range(VR+1):
        d=.004+.118*j/VR;row(d,.0105*min(1,d/.02),1.,lambda s,d_:.75*pleat(s,d_)+.42*pleat(s,d_*2.2,FV_)*min(1,d_/.05)+.10)
    F+=[(v0+j*m+(k+1)%m,v0+j*m+k,v0+(j+1)*m+k,v0+(j+1)*m+(k+1)%m) for j in range(VR) for k in range(m)]

    base=len(V);rw=random.Random(seed+3);WR=[]
    for q in range(17):
        cx,cy=rw.uniform(-.30,.30),rw.uniform(-.98,.98);an=rw.choice((rw.gauss(0,.35),rw.gauss(PI/2,.3),math.atan2(cy,cx*3)));WR.append((cx,cy,math.cos(an),math.sin(an),rw.uniform(.10,.30),rw.uniform(.006,.014),rw.uniform(.0010,.0030)))
    sm=lambda v:max(0,min(1,v))**2*(3-2*max(0,min(1,v)))
    def press(x,y):return sm((.243+.006*noise.noise((y*5,1,seed))-abs(x))/.022)*sm((.845+.008*noise.noise((x*7,4,seed))-abs(y))/.03)
    def zt(x,y):
        h=0.
        for cx,cy,ca,sa,ln,w,am in WR:
            dx,dy=x-cx,y-cy;u=dx*ca+dy*sa;v=(-dx*sa+dy*ca+.05*u*u/ln)/w
            if abs(v)<3 and abs(u)<ln:h+=am*math.exp(-v*v)*(1-(u/ln)**2)**1.5
        pr=press(x,y);ed=min(HX-abs(x),HY-abs(y));return H+min(.0016,(h*(1-.55*pr)-.0032*pr+.0014*noise.noise((x*6,y*6,2.)))*min(1,ed/.03))
    ts=[.012,.03,.05]+[.05+.93*k/84 for k in range(1,85)];RV=[0.]*base
    for t in ts:
        for k in range(m):x,y=P[k][0]*(1-t),P[k][1]*(1-t);p=Vector((x,y,zt(x,y)));V.append(p);W.append(p);RV.append(press(x,y))
    prev=0
    for q in range(len(ts)):
        cur=base+q*m;F+=[(cur+(k+1)%m,cur+k,prev+k,prev+(k+1)%m) for k in range(m)];prev=cur
    V.append(Vector((0,0,zt(0,0))));W.append(V[-1]);RV.append(press(0,0));F+=[(len(V)-1,prev+k,prev+(k+1)%m) for k in range(m)]
    F=[f[::-1] for f in F]
    me=D.meshes.new('停棺绒布');me.from_pydata([tuple(v) for v in V],[],F);me.update();me.materials.append(velvet);me.polygons.foreach_set('use_smooth',[True]*len(me.polygons))
    me.attributes.new('压','FLOAT','POINT').data.foreach_set('value',RV);b.cloth=_put('停棺绒布',me,parent=root);_shape(b.cloth,W)

    FV=[];FW=[];FF=[];ns=int(tot/.0032)
    HE=[(V[rows*m+k],W[rows*m+k],V[(rows-1)*m+k],W[(rows-1)*m+k]) for k in range(m)];HV=[(V[v0+VR*m+k],W[v0+VR*m+k],V[v0+(VR-2)*m+k],W[v0+(VR-2)*m+k]) for k in range(m)]
    def band(hem,d0,d1,off):
        i0=len(FV)
        for k in range(m):
            a,aw,c,cw=hem[k]
            for q in(d0,d1):FV.append(a.lerp(c,q)+nr[k]*off);FW.append(aw.lerp(cw,q)+nr[k]*off)
        FF.extend((i0+2*k,i0+2*((k+1)%m),i0+2*((k+1)%m)+1,i0+2*k+1) for k in range(m))
    for h_ in(HE,HV):band(h_,.05,.55,.0022);band(h_,.64,.78,.0022)
    for hem,q in[(h_,q) for h_ in(HE,HV) for q in range(ns)]:
        s=q*tot/ns;k=next_k(L,s);t=(s-L[k])/max(1e-6,L[k+1]-L[k]);k2=(k+1)%m;a=hem[k][0].lerp(hem[k2][0],t);w=hem[k][1].lerp(hem[k2][1],t);n=nr[k];tg=Vector((-n.y,n.x,0));ln=r.uniform(.021,.026);dx=tg*r.gauss(0,.0022)+n*r.uniform(-.001,.003);i=len(FV)
        for O,Q in((a,FV),(w,FW)):
            e=O+n*.0015;Q+=[e-tg*.0011,e+tg*.0011,e+dx+tg*.0013-Vector((0,0,ln)),e+dx-tg*.0013-Vector((0,0,ln))]
        FF.append((i,i+1,i+2,i+3))
    fm=D.meshes.new('停棺流苏');fm.from_pydata([tuple(v) for v in FV],[],FF);fm.update();fm.materials.append(gold);b.fringe=_put('停棺流苏',fm,parent=root);_shape(b.fringe,FW)

    g=_G()
    for x in(-.24,.24):
        g.box((x,0,.46),(.05,1.86,.06),0);g.box((x,0,.12),(.035,1.7,.035),0)
        for y in(-.86,.86):g.box((x,y,.27),(.045,.045,.36),0);g.lathe([(.0001,-.010),(.030,-.010),(.033,-.006),(.033,.006),(.030,.010),(.0001,.010)],24,2,Matrix.Translation((x,y,.033))@Matrix.Rotation(PI/2,4,'Y'));g.box((x,y,.07),(.034,.02,.05),1)
    for y in(-.86,-.3,.3,.86):g.box((0,y,.46),(.44,.05,.05),0)
    b.frame=_put('停棺木架',g.done('停棺木架',[oak,brass,rub],False),parent=root);return b
def next_k(L,s):
    a,c=0,len(L)-2
    while a<c:
        q=(a+c+1)//2
        if L[q]<=s:a=q
        else:c=q-1
    return a
def _shape(o,W):
    o.shape_key_add(name='Basis');k=o.shape_key_add(name='风');k.data.foreach_set('co',[c for v in W for c in v]);k.value=0
def wind(b,keys,flutter=.10):
    """render script"""
    for o in(b.cloth,b.fringe):
        k=o.data.shape_keys.key_blocks['风'];k.slider_max=1.5;k.slider_min=-.3
        for f in range(int(keys[0][0]),int(keys[-1][0])+1):
            v=lerp(keys,f);k.value=v*(1+flutter*2*noise.noise((f*.16,3.1,0)))+.012*noise.noise((f*.05,8.,0));k.keyframe_insert('value',frame=f)

_ROM=['XII','I','II','III','IIII','V','VI','VII','VIII','IX','X','XI']
def pocket_watch(loc,rot=(0,0,0),h=9,m=28,s0=0.,sc=1.,chain=True,lid=112,frames=None):
    w=_O();N=frames or S.frame_end;root=w.root=_put('怀表',None,loc,rot);root.scale=(sc,)*3
    gold=_oldgold();en=_enamel();blk=_mat('表字',(.010,.010,.012),.35);blue=_mat('蓝钢',(.012,.030,.16),.20,.9);gl=_glass()
    R=.026;g=_G()

    g.lathe([(.0001,.0004),(.012,.0002),(.019,.0010),(.0235,.0028),(.0255,.0048),(.0262,.0056),(.0258,.0062),(.0262,.0068),(.0262,.0086),(.0258,.0092),(.0262,.0098),(.0256,.0108),(.0240,.0116),(.0228,.0114),(.0222,.0098)],96,0)
    for k in range(120):a=2*PI*k/120;g.box((0,0,0),(.0005,.0006,.0018),0,Matrix.Rotation(a,4,'Z')@Matrix.Translation((.0262,0,.0077)))

    M=Matrix.Translation((.0262,0,.0077))@Matrix.Rotation(PI/2,4,'Y');g.lathe([(.0030,0),(.0022,.0015),(.0022,.0034),(.0040,.0040),(.0044,.0048),(.0044,.0078),(.0038,.0088),(.0001,.0092)],28,0,M)
    for k in range(28):a=2*PI*k/28;g.box((.0044,0,.0063),(.0005,.0004,.0032),0,M@Matrix.Rotation(a,4,'Z'))
    g.torus(.0072,.00085,0,Matrix.Translation((.0262+.0070,0,.0077))@Matrix.Rotation(.10,4,'X'),36,10)
    g.lathe([(.0013,-.005),(.0013,.005)],12,0,Matrix.Translation((-.0264,0,.0100))@Matrix.Rotation(PI/2,4,'X'))
    _put('表壳',g.done('表壳',[gold]),parent=root)

    g=_G();n=96;g.lathe([(.0001,.0030),(.012,.0028),(.019,.0020),(.0235,.0008),(.0254,-.0002),(.0258,-.0010),(.0252,-.0012),(.0234,-.0000),(.019,.0012),(.012,.0020),(.0001,.0022)],n,0,Matrix.Translation((.0264,0,0)))
    for k,q in enumerate((.0205,.0175)):g.torus(q,.00016,0,Matrix.Translation((.0264,0,.0002+.0010*k)),96,6)
    w.lid=_put('表盖',g.done('表盖',[gold]),(-.0264,0,.0112),(0,-math.radians(lid),0),root)

    zd=.0088;sx,sy,sr=0,-.0105,.0062;g=_G();g.lathe([(.0001,zd),(.0224,zd)],96,0);_put('表盘',g.done('表盘',[en]),parent=root)
    g=_G();T_=lambda a,q:(q*math.sin(a),q*math.cos(a))
    for k in range(60):
        a=2*PI*k/60;big=k%5==0;g.box((0,.0211,zd+.00006),(.00050 if big else .00018,.0016 if big else .0010,.00006),0,Matrix.Rotation(-a,4,'Z'))
        if not(k in()):g.box((0,sr-.0005,0),(.00022 if k%5==0 else .00010,.0010 if k%5==0 else .0006,.00006),0,Matrix.Translation((sx,sy,zd+.00016))@Matrix.Rotation(-a,4,'Z'))
    for q in(.0204,.0218):g.torus(q,.00006,0,Matrix.Translation((0,0,zd+.00003)),96,4)
    g.torus(sr,.00007,0,Matrix.Translation((sx,sy,zd+.00016)),64,4);_put('表盘刻度',g.done('表盘刻度',[blk],False),parent=root)
    g=_G();g.lathe([(.0001,zd+.00010),(sr+.0003,zd+.00010),(sr+.0004,zd)],64,0,Matrix.Translation((sx,sy,0)));_put('小秒盘',g.done('小秒盘',[en]),parent=root)
    def txt(s,x,y,z,size,rz=0):
        c=D.curves.new('表字','FONT');c.body=s;c.font=_T.font('NotoSerifSC-Bold.otf');c.size=size;c.align_x='CENTER';c.align_y='CENTER';c.materials.append(blk);c.resolution_u=5;return _put('表字',c,(x,y,z),(0,0,rz),root)
    for k,s in enumerate(_ROM):
        if k==6:continue
        a=2*PI*k/12;x,y=T_(a,.0168);txt(s,x,y,zd+.00008,.0052 if len(s)<4 else .0044,-a)
    for s,a in(('60',0),('15',PI/2),('30',PI),('45',1.5*PI)):x,y=T_(a,.0041);txt(s,sx+x,sy+y,zd+.00020,.0013)

    def hand(L_,wd,z,ring,name):
        g=_G();y0=-.0022;r1=L_*ring;g.poly([(-wd*.35,y0),(wd*.35,y0),(wd*.42,r1-.0010),(-wd*.42,r1-.0010)],0,.00016);g.torus(.00115 if name=='时针' else .00095,.00026,0,Matrix.Translation((0,r1,.00008)),24,6);g.poly([(-wd*.5,r1+.0009),(wd*.5,r1+.0009),(wd*.16,L_),(-wd*.16,L_)],0,.00016);g.lathe([(.0001,.0004),(.0010,.0004),(.0012,0),(.0012,-.0001)],24,0);return _put(name,g.done(name,[blue]),(0,0,z),parent=root)
    H_=hand(.0118,.00105,zd+.00050,.72,'时针');M_=hand(.0186,.00080,zd+.00085,.80,'分针')
    g=_G();g.poly([(-.00020,-.0016),(.00020,-.0016),(.00005,.0050),(-.00005,.0050)],0,.00010);g.lathe([(.0001,.0002),(.0005,.0002),(.0006,0)],18,0);S_=_put('秒针',g.done('秒针',[blue]),(sx,sy,zd+.00036),parent=root);w.hands=(H_,M_,S_)
    t0=h*3600+m*60+s0
    for f in range(1,N+1):
        t=t0+math.floor((f-1)/6+1e-6)/5;S_.rotation_euler.z=-2*PI*(t-math.floor(t0/60)*60)/60;S_.keyframe_insert('rotation_euler',index=2,frame=f)
        if f%10==1 or f==N:
            t=t0+(f-1)/30;M_.rotation_euler.z=-2*PI*((t/3600)%12);H_.rotation_euler.z=-2*PI*((t/43200)%1);M_.keyframe_insert('rotation_euler',index=2,frame=f);H_.keyframe_insert('rotation_euler',index=2,frame=f)
    _T._interp(M_,'LINEAR');_T._interp(H_,'LINEAR');_T._interp(S_,'LINEAR')
    g=_G();g.lathe([(.0229,.0108),(.0215,.0119),(.017,.0128),(.010,.0133),(.0001,.0135)],96,0);c=_put('表蒙',g.done('表蒙',[gl]),parent=root);c.visible_shadow=False
    if chain:
        pts=[];a=.0;p=Vector((.0262+.0143,0,.0016));L_=.0046
        for k in range(38):pts.append((p.copy(),a));a+=.10*math.sin(k*.33+.4)-.045;p+=Vector((math.cos(a),math.sin(a),0))*L_
        g=_G()
        for k,(q,a) in enumerate(pts):g.torus(.0020,.00052,0,Matrix.Translation(q)@Matrix.Rotation(a,4,'Z')@Matrix.Scale(1.45,4,(1,0,0))@Matrix.Rotation(PI/4*(1 if k%2 else -1),4,'X'),14,6)
        q,a=pts[-1];g.box((.010,0,0),(.020,.0022,.0022),0,Matrix.Translation(q)@Matrix.Rotation(a+PI/2.3,4,'Z'));_put('表链',g.done('表链',[gold]),parent=root)
    return w
