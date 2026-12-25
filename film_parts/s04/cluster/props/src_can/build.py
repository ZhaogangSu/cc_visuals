"""render script"""
import bpy,sys,os,math,random
from mathutils import Vector,noise
G,OUT=sys.argv[sys.argv.index('--')+1:][:2];pi=math.pi;D=bpy.data;KX,KZ=.795e-3,.86e-3;rd=random.Random(7)
bpy.ops.wm.read_factory_settings(use_empty=True);S=bpy.context.scene;C=D.collections.new('coffee_can');S.collection.children.link(C)
nz=lambda *a:noise.noise(Vector((*a,.37,.71)[:3]))
sm=lambda x,a,b:(lambda t:t*t*(3-2*t))(max(0,min(1,(x-a)/(b-a))))

def img(n,nc=False):
    i=D.images.load(os.path.join(G,n),check_existing=True);i.colorspace_settings.name='Non-Color' if nc else 'sRGB';i.name='cc_'+n;return i
class M:
    def __init__(s,n,col=(.5,.5,.5),rough=.5,metal=0,**k):
        s.m=D.materials.new('cc_'+n);s.m.use_nodes=True;s.N=s.m.node_tree.nodes;s.l=s.m.node_tree.links.new;s.P=s.N['Principled BSDF'].inputs
        s.P['Base Color'].default_value=(*col,1);s.P['Roughness'].default_value=rough;s.P['Metallic'].default_value=metal
        for a,v in k.items():s.P[a.replace('_',' ')].default_value=v
    def n(s,t,**k):
        x=s.N.new('ShaderNode'+t)
        for a,v in k.items():
            if a in x.inputs:x.inputs[a].default_value=v
            else:setattr(x,a,v)
        return x
    def tex(s,n,nc=False):t=s.n('TexImage');t.image=img(n,nc);t.interpolation='Cubic';return t.outputs[0]
    def ns(s,scale,det=4,lo=.4,hi=.6,a=0.,b=1.,st=(1,1,1),co='Object',rough=.55):
        c=s.n('TexCoord');mp=s.n('Mapping');mp.inputs['Scale'].default_value=st;s.l(c.outputs[co],mp.inputs[0]);n=s.n('TexNoise',Scale=scale,Detail=det,Roughness=rough);s.l(mp.outputs[0],n.inputs['Vector']);r=s.n('MapRange');s.l(n.outputs[0],r.inputs[0])
        for i,v in enumerate((lo,hi,a,b)):r.inputs[i+1].default_value=v
        return r.outputs[0]
    def mix(s,f,a,b,mode='MIX'):
        x=s.n('Mix',data_type='RGBA',blend_type=mode)
        for i,v in((0,f),(6,a),(7,b)):
            if hasattr(v,'node'):s.l(v,x.inputs[i])
            else:x.inputs[i].default_value=v if i==0 else (*v[:3],1)
        return x.outputs[2]
    def math(s,op,a,b):
        x=s.n('Math',operation=op)
        for i,v in enumerate((a,b)):
            if hasattr(v,'node'):s.l(v,x.inputs[i])
            else:x.inputs[i].default_value=v
        return x.outputs[0]
    def bump(s,h,st,d):
        b=s.n('Bump',Strength=st,Distance=d);s.l(h,b.inputs['Height'])
        if s.P['Normal'].links:s.l(s.P['Normal'].links[0].from_socket,b.inputs['Normal'])
        s.l(b.outputs[0],s.P['Normal'])
def mapped(n,p):
    m=M(n);m.l(m.tex(p+'_c.jpg'),m.P['Base Color']);q=m.n('SeparateColor');m.l(m.tex(p+'_r.jpg',True),q.inputs[0]);m.l(q.outputs[0],m.P['Roughness']);m.l(q.outputs[1],m.P['Metallic'])
    k=m.n('NormalMap',Strength=.8);m.l(m.tex(p+'_n.jpg',True),k.inputs['Color']);m.l(k.outputs[0],m.P['Normal']);m.bump(m.ns(900,3,.3,.7),.05,.0002);return m
mb,ml=mapped('罐漆','body'),mapped('盖漆','lid')
mi=M('罐里',(.40,.29,.13),.38,.75);mi.l(mi.mix(mi.ns(55,7,.53,.68),mi.mix(mi.ns(20,5,.4,.7),(.42,.31,.15),(.20,.13,.06)),(.13,.045,.018)),mi.P['Base Color']);mi.l(mi.ns(40,6,.35,.68,.28,.8),mi.P['Roughness'])
mt=M('胶带',rough=.72);mt.l(mt.tex('tape_c.jpg'),mt.P['Base Color']);mt.bump(mt.tex('tape_h.jpg',True),.55,.0005);mt.P['Subsurface Weight'].default_value=.0

def paper(n,a,b,dirt):
    m=M(n,rough=.86);c=m.mix(m.ns(240,5,.35,.68,st=(1,1,.35)),a,b);c=m.mix(m.ns(45,6,.46,.74),c,dirt)
    uv=m.n('TexCoord');sp=m.n('SeparateXYZ');m.l(uv.outputs['UV'],sp.inputs[0]);e=m.n('MapRange');m.l(m.math('ABSOLUTE',m.math('SUBTRACT',sp.outputs[1],.5),0),e.inputs[0]);e.inputs[1].default_value=.425;e.inputs[2].default_value=.455
    c=m.mix(m.math('MULTIPLY',e.outputs[0],.75),c,(.50,.49,.40));m.l(c,m.P['Base Color']);m.bump(m.ns(700,4,.3,.7),.35,.0003);m.bump(m.ns(120,4,.35,.65,st=(1,1,.12)),.4,.0008);return m
mp=paper('钱纸',(.235,.270,.190),(.33,.355,.265),(.15,.145,.095))
me=M('钱边',rough=.92);at=me.n('Attribute',attribute_name='tone');me.l(me.mix(me.ns(420,4,.35,.7),me.mix(at.outputs['Fac'],(.17,.19,.135),(.47,.475,.37)),(.23,.215,.145)),me.P['Base Color'])
mr=M('橡皮筋',(.36,.115,.045),.62);mr.l(mr.mix(mr.ns(260,5,.42,.68),(.38,.125,.05),(.20,.075,.04)),mr.P['Base Color']);mr.bump(mr.ns(500,4,.4,.62,st=(1,1,3)),.5,.0004)

def emp(n,parent=None,loc=(0,0,0),**k):
    e=D.objects.new(n,None);C.objects.link(e);e.parent=parent;e.location=loc;e.empty_display_size=.02
    for a,v in k.items():e[a]=v
    return e
def ob(n,v,f,m,uvl,parent):
    x=D.meshes.new('cc_'+n);x.from_pydata(v,[],f);u=x.uv_layers.new(name='UVMap');u.data.foreach_set('uv',[c for t in uvl for c in t]);x.shade_smooth()
    for q in(m if isinstance(m,list) else [m]):x.materials.append(q.m)
    o=D.objects.new('cc_'+n,x);C.objects.link(o);o.parent=parent;return o
BODY,LID,MON=emp('罐身',can='body'),emp('盖子',can='lid'),emp('钱卷',can='money')
DN=[(42,38,13,9,2.5),(-38,113,9,6,1.3),(14,17,6,4,.8),(-120,60,14,12,2.2),(150,90,10,14,1.5)]
def dent(s,z):
    d=0
    for a,c,w,h,p in DN:
        q=math.hypot(((s-a+198.5)%397-198.5)/w,(z-c)/h);d+=p*(1-sm(q,0,1.25)**.8)-p*.10*math.exp(-((q-1.3)/.18)**2)
    return d
def wob(s,z):a=s/63.2;return .35*nz(math.cos(a)*1.3,math.sin(a)*1.3,z*.02)+.10*nz(math.cos(a)*5,math.sin(a)*5,z*.09)
SEAM=-86.
def Rb(s,z):
    r=63.2+1.05*math.exp(-((z-74)/1.15)**2)-.35*math.exp(-((z-70.8)/1.0)**2)-.35*math.exp(-((z-77.2)/1.0)**2)
    k=abs(s-SEAM);r+=.42*(1-sm(k,2.2,3.0))+.18*math.exp(-((s-SEAM-1.1)/.35)**2);return r-dent(s,z)*sm(z,3.5,9)*(1-sm(z,130,136.5))+wob(s,z)
PZ=[4.2+(136.4-4.2)*i/118 for i in range(119)]
def th(a,z):
    h=0;f=(a+pi)/(2*pi)
    for k in range(-1,3):
        t=f+k
        if .1<t<2.0:h=max(h,1.15*math.exp(-((z-(142.0+4.9*t))/.85)**2)*sm(t,.1,.25)*(1-sm(t,1.85,2.0)))
    return h
low=[(58.8,1.4),(60.2,.25),(62.4,0),(64.4,.15),(65.05,1.0),(65.1,2.2),(64.8,3.1),(63.9,3.6)]
hi=[(63.0,137.2),(62.3,138.2),(61.1,139.0),(60.1,139.7)]+[(59.7,140.4+i*.55) for i in range(25)]+[(60.0,154.6),(60.7,155.4),(61.0,156.3),(60.75,157.2),(60.1,157.8),(59.3,157.95),(58.6,157.5),(58.35,156.7),(58.6,155.9)]
NA=256
def body():
    P=[('l',r,z) for r,z in low]+[('b',0,z) for z in PZ]+[('h',r,z) for r,z in hi];v=[];f=[];uv=[];n=NA+1
    for i in range(n):
        a=-pi+2*pi*i/NA;s=a*63.2
        for t,r,z in P:
            if t=='b':r=Rb(s,z)
            elif t=='l':r+=wob(s,0)*.6-.5*math.exp(-((s-14)/7)**2)+.25*math.exp(-((s-SEAM)/3.)**4)
            else:r+=(th(a,z) if r==59.7 else 0)+.25*nz(math.cos(a)*1.5,math.sin(a)*1.5,9)
            v.append((r*KX*math.sin(a),-r*KX*math.cos(a),z*KZ))
    m=len(P)
    for i in range(NA):
        for j in range(m-1):
            f.append((i*m+j,(i+1)*m+j,(i+1)*m+j+1,i*m+j+1));uv+=[(q/NA,min(.999,max(.002,P[k][2]/158))) for q,k in((i,j),(i+1,j),(i+1,j+1),(i,j+1))]
    return ob('罐皮',v,f,mb,uv,BODY)
body()
def inner():
    P=[(58.6,155.9),(58.9,154),(58.9,141),(61.0,139)]+[(None,z) for z in PZ[::-3]]+[(62.0,4.0),(59,3.0),(40,2.6),(1,2.6)];v=[];f=[];uv=[];n=128;m=len(P)
    for i in range(n+1):
        a=-pi+2*pi*i/n;s=a*63.2
        for r,z in P:r=Rb(s,z)-.7 if r is None else r;v.append((r*KX*math.sin(a),-r*KX*math.cos(a),z*KZ))
    for i in range(n):
        for j in range(m-1):f.append((i*m+j,(i+1)*m+j,(i+1)*m+j+1,i*m+j+1));uv+=[(i/n,j/m)]*4
    ob('罐里皮',v,f,mi,uv,BODY)
inner()

LP=[(.5,16.6),(12,16.65),(24,16.6),(35.5,16.6),(36.8,16.7),(37.8,17.3),(39,17.45),(46,17.45),(54,17.4),(55.6,17.1),(56.4,16.6),(57.3,16.7),(58.6,17.6),(60.2,18.2),(61.8,18.2),(63.0,17.7),(63.75,16.9),(64.0,15.9)]+[(64.05,15-i*1.05) for i in range(12)]+[(64.3,2.4),(65.0,1.9),(65.35,1.2),(65.2,.45),(64.6,0),(63.8,.2),(63.4,1.0),(63.2,2.4),(63.2,14.8),(62.4,15.6),(30,15.6),(.5,15.6)]
def lid():
    n=720;m=len(LP);v=[];f=[];uv=[];Q=2048;K=1640/2/65.5
    for i in range(n):
        a=2*pi*i/n
        for j,(r,z) in enumerate(LP):
            if 17<=j<=29:r+=.42*math.cos(a*60)*sm(z,2.6,4.6)*(1-sm(z,14,15.9))
            if j<16:z+=-.55*math.exp(-(((r*math.cos(a)-21)/9)**2+((r*math.sin(a)+24)/7)**2))+.18*nz(r*math.cos(a)*.04,r*math.sin(a)*.04,3)
            if 28<j<37:r+=.35*nz(math.cos(a)*2,math.sin(a)*2,5)
            if 13<=j<=20:r-=.9*math.exp(-((a-3.9)/.09)**2);z-=.5*math.exp(-((a-3.9)/.09)**2)
            v.append((r*KX*math.cos(a),r*KX*math.sin(a),z*KZ))
    for i in range(n):
        k=(i+1)%n
        for j in range(m-1):
            f.append((i*m+j+1,k*m+j+1,k*m+j,i*m+j))
            for q,p in((i,j+1),(i+1,j+1),(i+1,j),(i,j)):
                r,z=LP[p];a=2*pi*q/n
                if j>=16:h=int(i>=n//2);w=1-min(18,max(0,z))/18;uv.append(((a-pi*h)/pi,1-(200*h+3+194*w)/Q))
                else:uv.append(((Q/2+r*math.cos(a)*K)/Q,1-(Q-820-r*math.sin(a)*K)/Q))
    ob('盖皮',v,f,ml,uv,LID)
lid()

def tape(n,w,h,uv0,uv1,parent,at,seed):
    nx,ny=190,30;v=[];f=[];uv=[]
    e0=[.0011*nz(j*.45,seed)+.0007*nz(j*1.9,seed+3) for j in range(ny+1)];e1=[.0012*nz(j*.4,seed+7)+.0007*nz(j*1.7,seed+9) for j in range(ny+1)]
    for i in range(nx+1):
        for j in range(ny+1):
            t=i/nx;x=(t-.5)*w+e0[j]*(1-t)*2+e1[j]*t*2;y=(j/ny-.5)*h
            wr=.00016*max(0,nz(x*95,y*22,seed))+.00035*max(0,nz(x*48+3,y*60,seed)-.28)*3;c=1-sm(w/2-abs(x),0,.007);d=1-sm(h/2-abs(y),0,.004)
            lf=wr+.0016*c*max(0,nz(y*70+seed,t*2,8)+.25)+.0005*c*d+.00025*d*max(0,nz(x*60,seed,2));v.append(at(x,y,.00013+lf))
    for i in range(nx):
        for j in range(ny):
            q=i*(ny+1)+j;f.append((q,q+ny+1,q+ny+2,q+1));uv+=[(p/nx,uv0+(uv1-uv0)*r/ny) for p,r in((i,j),(i+1,j),(i+1,j+1),(i,j+1))]
    o=ob(n,v,f,mt,uv,parent);k=o.modifiers.new('厚','SOLIDIFY');k.thickness=.00013;k.offset=1
def onbody(x,y,l):
    c,s=math.cos(.045),math.sin(.045);x,y=x*c-y*s,x*s+y*c;a=x/(63.4*KX)-.05;z=.0585+y;R=max(Rb((a+d)*63.2,(z+e)/KZ) for d in(-.02,0,.02) for e in(-.0008,0,.0008))*KX+l;return(R*math.sin(a),-R*math.cos(a),z)
H=1024;tape('胶带_罐',.074,.0225,1-610/H,1,BODY,onbody,3)
LPt=[(r*KX,z*KZ) for r,z in LP[:17]]
def onlid(x,y,l):
    c,s=math.cos(.32),math.sin(.32);x,y=x*c-y*s+.002,x*s+y*c-.003;r=math.hypot(x,y);z=max(z+(z2-z)*(r-q)/(q2-q) for (q,z),(q2,z2) in zip(LPt,LPt[1:]) if q<=r<=q2) if r>LPt[0][0] else LPt[0][1];return(x,y,z+.0001+l)
tape('胶带_盖',.071,.0150,0,1-610/H,LID,onlid,17)

def rollmesh(n,R,h,seed,gap=.00040,zb=.60):
    r=random.Random(seed);PER=48;r0=.0032;v=[];f=[];uv=[];tone=[];zs=[0,.05,.30,zb-.07,zb,zb+.07,.82,.94,.985,1];m=len(zs)
    turns=int((R*.985-r0)/gap);N=turns*PER;gs=[max(.3,1+.55*nz(k*.21,seed)+.5*(nz(k*.9,seed+5)>.33)) for k in range(turns+1)];sc=(R*.985-r0)/sum(gs[:turns]);acc=[0]
    for g in gs:acc.append(acc[-1]+g*sc)
    ph,ph2=r.uniform(0,6),r.uniform(0,6);arc=0;last=None;off={};tn={}
    J=lambda b:off.setdefault(b,(r.gauss(0,.00055),r.gauss(0,.00045)));TN=lambda b:tn.setdefault(b,r.random())
    def rad(i,z):
        a=i/PER*2*pi;k=i//PER;t=i/N;rr=r0+acc[min(k,turns)]+(acc[min(k+1,turns+1)]-acc[min(k,turns)])*(i%PER)/PER
        rr*=1+t*(.045*math.cos(2*a+ph)+.018*math.cos(3*a+ph2))/1.03
        return rr*(1-.085*t*math.exp(-((z-zb)/.13)**2)+.030*max(0,z-.8)/.2*t*(.4+.6*nz(a*.7,seed)))
    for i in range(N+1):
        a=i/PER*2*pi;rr=rad(i,.3);p=(rr*math.cos(a),rr*math.sin(a))
        if last:arc+=math.dist(p,last)
        last=p;b=int(arc/.156);u=arc/.156-b;j0,j1=J(b),J(b+1);w=sm(u,.97,1);bot,top=(j0[q]*(1-w)+j1[q]*w for q in(0,1))
        cor=max(0,1-min(u,1-u)*156/7);T=TN(b)*(1-w)+TN(b+1)*w
        for zz in zs:
            q=rad(i,zz)
            if zz>.9:q+=.00022*nz(arc*260,zz*9,seed)+.0009*cor*(zz-.9)*10*(r0+.4*R<rr)*(1 if i>N-PER else .15)
            if i>N-9:q+=.0022*((i-N+9)/9)**2*(1-.7*math.exp(-((zz-zb)/.15)**2))
            z=h*zz+(top if zz>.5 else bot)*(abs(zz-.5)*2)**3
            if zz>=.985:z+=.00030*nz(arc*420,seed,1)+.00018*nz(arc*1500,seed,2)-.0011*cor*(nz(b*3.1,seed)>0)
            v.append((q*math.cos(a),q*math.sin(a),z));tone.append(max(0,min(1,.15+.8*T+.25*nz(arc*90,seed,4))))
        uv.append(arc)
    uvl=[]
    for i in range(N):
        for j in range(m-1):f.append((i*m+j,(i+1)*m+j,(i+1)*m+j+1,i*m+j+1));uvl+=[(uv[q],zs[k]) for q,k in((i,j),(i+1,j),(i+1,j+1),(i,j+1))]

    bv=[];bf=[];bu=[];nb=150
    for i in range(nb+1):
        t=i/nb;a=t*4*pi;w=math.sin(t*2*pi);zc=zb*h+.0021*w+.0004*nz(a,seed);R2=max(rad(N-PER+int(a/(2*pi)*PER)%PER,zb),rad(max(0,N-2*PER+int(a/(2*pi)*PER)%PER),zb))+.0006+.0009*math.exp(-((t-.5)/.03)**2)
        tw=pi*sm(t,.70,.76)+.12*nz(a*2,seed,5)
        for k,(x,y) in enumerate(((-.0004,-.0011),(.0004,-.0011),(.0004,.0011),(-.0004,.0011))):X=x*math.cos(tw)-y*math.sin(tw);Y=x*math.sin(tw)+y*math.cos(tw);bv.append(((R2+X)*math.cos(a),(R2+X)*math.sin(a),zc+Y))
    for i in range(nb):
        for k in range(4):q=i*4+k;p=i*4+(k+1)%4;bf.append((p,q,q+4,p+4));bu+=[(0,0)]*4
    return (v,f,uvl,tone),(bv,bf,bu)
def roll(i,n,mesh,x,y,z,h,tx,ty,rz):
    e=emp(f'钱卷{i}',MON,(x,y,z),can_roll=i,base=(x,y,z),top=h+.0006);e.rotation_euler=(tx,ty,rz)
    if mesh in RM:
        a,b=RM[mesh]
        for q in(a,b):o=D.objects.new(q.name+f'_{i}',q.data);C.objects.link(o);o.parent=e;_sol(o) if q is a else None
    else:
        (v,f,uvl,tone),(bv,bf,bu)=rollmesh(n,*mesh);a=ob(f'钱纸{i}',v,f,[mp,me],uvl,e);t=a.data.attributes.new('tone','FLOAT','POINT');t.data.foreach_set('value',tone);_sol(a);b=ob(f'皮筋{i}',bv,bf,mr,bu,e);RM[mesh]=(a,b)
def _sol(o):k=o.modifiers.new('纸厚','SOLIDIFY');k.thickness=.00017;k.offset=0;k.material_offset_rim=1;k.use_quality_normals=False
def tops():
    bpy.context.view_layer.update()
    for e in C.objects:
        if 'can_roll' in e:e['top']=max((e.matrix_basis@v.co).z for o in e.children for v in o.data.vertices)-e['base'][2]+.0002
RM={};A,B,Cc=(.0172,.066,1),(.0152,.066,2),(.0105,.066,3)
roll(1,1,A,-.0190,-.0130,.0722,.066,.03,-.05,.4);roll(2,2,B,.0195,-.0150,.0660,.066,.05,-.02,2.);roll(3,3,A,.0015,.0215,.0645,.066,-.05,.02,3.6);roll(4,4,Cc,-.0270,.0195,.0625,.066,-.04,-.05,1.);roll(5,5,Cc,.0318,.0165,.0600,.066,.0,.06,4.2)
tops()

v=[(0,0,.052)];f=[];n=40
for k in(1,2,3):
    for i in range(n):a=i/n*2*pi;v.append((.0152*k*math.cos(a),.0152*k*math.sin(a),.050+.009*nz(math.cos(a)*k*1.6,math.sin(a)*k*1.6,k)))
for i in range(n):
    f.append((0,1+i,1+(i+1)%n))
    for k in(0,1):f.append((1+k*n+i,1+(k+1)*n+i,1+(k+1)*n+(i+1)%n,1+k*n+(i+1)%n))
ob('底下的钱',v,f,mp,[(0,.3)]*sum(map(len,f)),MON)
for k,x in dict(pitch=4.9*KZ,shut=142.75*KZ,under=15.6*KZ,under_r=62*KX,foot=62*KX).items():LID[k]=x
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','lib'));import can_fx
class Rt:children_recursive=list(C.objects)
can_fx.pose(Rt,'rest')
for i in D.images:i.pack()
D.orphans_purge(do_recursive=True);bpy.ops.wm.save_as_mainfile(filepath=OUT,compress=True)
print('存好',os.path.getsize(OUT)/1e6,'MB 面',sum(len(o.data.polygons) for o in C.objects if o.type=='MESH'))
