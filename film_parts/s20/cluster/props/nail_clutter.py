"""render script"""
import bpy,bmesh,math,random,sys,os
from mathutils import Vector,Matrix,Quaternion,noise
SRC=sys.argv[sys.argv.index('--')+1]; HERE=os.path.dirname(os.path.abspath(__file__))
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene; V=Vector; rad=math.radians; R=random.Random(77)
C=bpy.data.collections.new('nail_clutter'); sc.collection.children.link(C)
Dp=V((.06,-.05,0)); VD=V((3.11,-1.18,0)).normalized(); RT=V((VD.y,-VD.x,0))
def P(r,d,z=0): return Dp+RT*r+VD*d+V((0,0,z))
def link(o): C.objects.link(o); return o
def ob(n,me,m=None,loc=(0,0,0),rot=(0,0,0)):
    o=link(bpy.data.objects.new(n,me)); o.location=loc; o.rotation_euler=rot
    if m: me.materials.append(m)
    return o
def fin(b,n,smooth=True):
    bmesh.ops.recalc_face_normals(b,faces=b.faces); me=bpy.data.meshes.new(n); b.to_mesh(me); b.free()
    for p in me.polygons: p.use_smooth=smooth
    return me
class M:
    def __init__(s,n):
        s.m=bpy.data.materials.new(n); s.m.use_nodes=True; s.N=s.m.node_tree.nodes; s.L=s.m.node_tree.links; s.b=s.N['Principled BSDF'].inputs
    def set(s,**k):
        for a,v in k.items(): s.b[a.replace('_',' ')].default_value=(*v,1) if isinstance(v,tuple) and len(v)==3 and 'Radius' not in a else v
        return s
    def n(s,t,**k):
        x=s.N.new('ShaderNode'+t)
        for a,v in k.items():
            if a in x.inputs: x.inputs[a].default_value=v
            else: setattr(x,a,v)
        return x
    def obj(s): return s.n('TexCoord').outputs['Object']
    def noise(s,sc,det=6,vec=None,rough=.6):
        t=s.n('TexNoise'); t.inputs['Scale'].default_value=sc; t.inputs['Detail'].default_value=det; t.inputs['Roughness'].default_value=rough; s.L.new(vec or s.obj(),t.inputs['Vector']); return t.outputs[0]
    def ramp(s,x,a,b,c,d):
        q=s.n('MapRange'); s.L.new(x,q.inputs[0])
        for i,v in enumerate((a,b,c,d)): q.inputs[i+1].default_value=v
        return q.outputs[0]
    def mix(s,f,a,b):
        q=s.n('Mix',data_type='RGBA'); s.L.new(f,q.inputs[0])
        for i,v in((6,a),(7,b)):
            if hasattr(v,'node'): s.L.new(v,q.inputs[i])
            else: q.inputs[i].default_value=(*v,1)
        return q.outputs[2]
    def bump(s,h,st=.3,d=.0003):
        q=s.n('Bump'); q.inputs['Strength'].default_value=st; q.inputs['Distance'].default_value=d; s.L.new(h,q.inputs['Height']); s.L.new(q.outputs[0],s.b['Normal']); return s
    def tex(s,p,vec,cs='sRGB'):
        q=s.n('TexImage'); q.image=bpy.data.images.load(p,check_existing=True); q.image.colorspace_settings.name=cs; q.projection='BOX'; q.projection_blend=.1; s.L.new(vec,q.inputs[0]); return q.outputs[0]
def smoothbox(n,s,bev,seg=4,sub=0):
    b=bmesh.new(); bmesh.ops.create_cube(b,size=1); bmesh.ops.scale(b,vec=s,verts=b.verts); bmesh.ops.bevel(b,geom=b.edges[:],offset=bev,segments=seg,affect='EDGES'); return b
def lathe(prof,seg=72,sq=0,n='lathe'):
    """render script"""
    b=bmesh.new(); rows=[]
    for r,z in prof:
        row=[]
        for i in range(seg):
            a=2*math.pi*i/seg; k=1
            if sq and r>.009: q=2+sq; k=(abs(math.cos(a))**q+abs(math.sin(a))**q)**(-1/q)
            row.append(b.verts.new((r*k*math.cos(a),r*k*math.sin(a),z)))
        rows.append(row)
    for a,c in zip(rows,rows[1:]):
        for i in range(seg): b.faces.new((a[i],a[(i+1)%seg],c[(i+1)%seg],c[i]))
    for row in(rows[0],rows[-1]):
        if (row[0].co-row[seg//2].co).length<.0015: bmesh.ops.pointmerge(b,verts=row,merge_co=(0,0,row[0].co.z))
    return fin(b,n)

w=M('旧木桌面'); mp=w.n('Mapping'); mp.inputs['Scale'].default_value=(2.6,2.6,2.6); mp.inputs['Rotation'].default_value=(0,0,math.pi/2); w.L.new(w.obj(),mp.inputs[0]); v=mp.outputs[0]
wt=SRC+'/wood_table_worn/'; col=w.tex(wt+'Diffuse.jpg',v); hs=w.n('HueSaturation'); hs.inputs['Value'].default_value=.62; hs.inputs['Saturation'].default_value=.85; w.L.new(col,hs.inputs['Color'])
dirt=w.noise(9,8); fine=w.noise(420,3); c=w.mix(w.ramp(dirt,.42,.70,0,.42),hs.outputs[0],(.045,.035,.028)); w.L.new(c,w.b['Base Color'])
ro=w.tex(wt+'Rough.jpg',v,'Non-Color'); q=w.n('Math',operation='ADD'); w.L.new(w.ramp(ro,0,1,.12,.62),q.inputs[0]); w.L.new(w.ramp(w.noise(22,5),.4,.7,-.08,.16),q.inputs[1]); w.L.new(q.outputs[0],w.b['Roughness'])
sr=w.n('TexNoise'); sr.inputs['Scale'].default_value=30; ms=w.n('Mapping'); ms.inputs['Scale'].default_value=(1,40,1); ms.inputs['Rotation'].default_value=(0,0,.6); w.L.new(w.obj(),ms.inputs[0]); w.L.new(ms.outputs[0],sr.inputs['Vector'])
h=w.n('Math',operation='MULTIPLY_ADD'); w.L.new(w.ramp(sr.outputs[0],.60,.66,0,1),h.inputs[0]); h.inputs[1].default_value=-.35; w.L.new(w.tex(wt+'Displacement.jpg',v,'Non-Color'),h.inputs[2]); w.bump(h.outputs[0],.55,.0008)
ob('桌面',fin(smoothbox('t',(.48,1.04,.032),.0035),'桌面',False),w.m,(0,0,-.016))
d=M('桌腿木').set(Base_Color=(.035,.020,.013),Roughness=.45); d.bump(d.noise(60),.3,.001)
for x in(-.205,.205):
    for y in(-.47,.47): ob('桌腿',lathe([(.0005,-.752),(.014,-.752),(.015,-.70),(.021,-.45),(.0235,-.16),(.0235,-.032),(.0005,-.032)],32,3),d.m,(x,y,0))
for s,l in(((.018,.92,.10),(-.205,0,-.082)),((.018,.92,.10),(.205,0,-.082)),((.40,.018,.10),(0,-.47,-.082)),((.40,.018,.10),(0,.47,-.082))): ob('桌裙',fin(smoothbox('q',s,.002),'桌裙',False),d.m,l)

COLS=[(.55,.01,.03),(.75,.05,.18),(.85,.32,.36),(.30,.01,.05),(.72,.45,.36),(.02,.14,.52),(.80,.68,.60),(.10,.01,.05),(.62,.10,.01),(.40,.05,.30),(.012,.012,.014),(.85,.60,.10)]
LQ=[M('甲油色%d'%i).set(Base_Color=c,Roughness=.10,Coat_Weight=.6).m for i,c in enumerate(COLS)]
for i in range(46):
    b=bmesh.new(); bmesh.ops.create_uvsphere(b,u_segments=20,v_segments=10,radius=1); k=R.uniform(0,9)
    for x in b.verts: x.co*=1+.22*noise.noise(x.co*1.3+V((k,0,0)))
    r=R.choice([.0008,.0012,.0017,.0028,.004]); p=V((R.gauss(.03,.10),R.gauss(-.03,.2),0))
    if abs(p.x)>.22 or abs(p.y)>.49 or (p-Dp).length<.03: b.free(); continue
    o=ob('干点',fin(b,'干点'),R.choice(LQ),p,(0,0,R.uniform(0,6))); o.scale=(r,r*R.uniform(.7,1.3),r*.16)
pw=M('磨甲粉').set(Base_Color=(.80,.72,.68),Roughness=.9).m; b=bmesh.new()
for i in range(2600):
    q=R.random(); p=(P(-.02,.055) if q<.55 else P(.05,.03) if q<.8 else V((0,.1,0)))+V((R.gauss(0,.022),R.gauss(0,.03),0))
    if abs(p.x)>.235 or abs(p.y)>.51: continue
    s=R.uniform(.00006,.00026); vs=[b.verts.new(p+V((R.uniform(-s,s),R.uniform(-s,s),z))) for z in(.00002,.00002,s*1.2)]+[b.verts.new(p+V((R.uniform(-s,s),R.uniform(-s,s),.00002)))]
    for f in((0,1,2),(1,3,2),(3,0,2)): b.faces.new([vs[j] for j in f])
ob('粉',fin(b,'粉',False),pw)

GL=M('瓶玻璃').set(Base_Color=(1,1,1),Roughness=.0,Transmission_Weight=1.0,IOR=1.5); fg=GL.noise(38,5); GL.L.new(GL.ramp(fg,.52,.72,.0,.28),GL.b['Roughness'])
KP=M('瓶帽黑').set(Base_Color=(.012,.012,.013),Roughness=.24,Coat_Weight=.3); KP.L.new(KP.ramp(KP.noise(30,6),.35,.7,.16,.5),KP.b['Roughness']); KP.bump(KP.noise(160,3),.1,.0002)
KW=M('瓶帽白').set(Base_Color=(.62,.58,.52),Roughness=.35); KW.bump(KW.noise(120,3),.15,.0002); KG=M('瓶帽金').set(Base_Color=(.72,.50,.22),Metallic=1,Roughness=.26)
def bottle(i,loc,rot,kind,colr,cap,fill=.8):
    sq=(0,2.5,5)[kind]; W=(.0150,.0135,.0140)[kind]; H=(.044,.050,.036)[kind]; t=.0021
    g=lathe([(.0005,0),(W-.003,0),(W-.0008,.0008),(W,.0028),(W,H*.72),(W-.0012,H*.82),(W*.62,H*.93),(.0068,H*.97),(.0066,H+.006),(.0050,H+.006),(.0050,H*.965),(W*.55,H*.90),(W-t-.001,H*.78),(W-t,H*.70),(W-t,.0060),(W-t-.0018,.0042),(.0005,.0038)],56,sq,'瓶')
    e=bpy.data.objects.new('一瓶%d'%i,None); link(e); e.location=loc; e.rotation_euler=rot; e.empty_display_size=.01
    top=.0042+(H*.72-.0042)*fill
    ink=lathe([(.0005,.0036),(W-t-.0016,.0041),(W-t+.0001,.0060),(W-t+.0001,top),(.0005,top)],56,sq,'瓶中甲油')
    ch=(.030,.036,.026)[kind]; r1,r2=((.0078,.0062),(.0082,.0082),(.0088,.0070))[kind]
    kp=lathe([(.0060,H+.001),(r1,H+.0012),(r1+.0002,H+.004),(r2,H+ch-.002),(r2-.0012,H+ch),(.0004,H+ch+.0003)],40,0,'瓶帽')
    for me,m in((g,GL.m),(ink,colr),(kp,cap)): o=ob(me.name,me,m); o.parent=e
    return e
K=[KP.m,KP.m,KP.m,KW.m,KG.m]; n=0
SPOT=[(.030,.152),(.052,.128),(.056,.160),(.070,.085),(.104,.070),(.095,.112),(.128,.100),(.150,.066),(.122,.142),(.158,.128),(.186,.098),(.080,.155),(.215,.070),(.205,.030),(.178,.010),(.245,.110),(.240,.045),(-.165,.060),(-.150,.150),(-.185,.100),(.275,.080),(.28,.02),(.30,.06)]
for r_,d_ in SPOT:
    p=P(r_+R.uniform(-.003,.003),d_+R.uniform(-.003,.003)); k=R.randrange(3)
    lq=LQ[(1,2,0,1)[n]] if n<4 else R.choice(LQ)
    if abs(p.x)>.22 or abs(p.y)>.49: continue
    bottle(n,p,(0,0,R.uniform(0,6)),k,lq,R.choice(K),R.uniform(.35,.95)); n+=1
for r_,d_,a in((.112,.035,1.1),(.150,.028,2.6),(-.10,.165,.4)): bottle(n,P(r_,d_,.0152),(math.pi/2,rad(3),a),0,R.choice(LQ),KP.m,.6); n+=1

TG=M('茶杯玻璃').set(Base_Color=(1,1,1),Roughness=0.,Transmission_Weight=1.,IOR=1.5); TG.L.new(TG.ramp(TG.noise(26,5),.56,.75,0,.22),TG.b['Roughness'])
tp=P(-.057,.112); H=.082; pr=[(.0005,0),(.0225,0),(.0240,.0012),(.0250,.004),(.0315,H-.001),(.0312,H+.0003),(.0302,H+.0003),(.0297,H-.001),(.0236,.0105),(.0200,.0085),(.0005,.0080)]
ob('茶杯',lathe(pr,96,0,'茶杯'),TG.m,tp)
TE=M('茶').set(Base_Color=(.86,.34,.045),Roughness=0.,Transmission_Weight=1.,IOR=1.333)
Zt=.056; rt=lambda z:.0236+(.0297-.0236)*(z-.0105)/(H-.0115)+.00012
b=bmesh.new(); SEG=96; rows=[]
for r,z in [(.0004,.0081),(.0201,.0086),(.0237,.0106),(rt(.03),.03),(rt(Zt-.002),Zt-.002),(rt(Zt)+.0,Zt+.0008)]+[((rt(Zt)-.0004)*(1-i/40),Zt+.0008*math.exp(-i*.9)) for i in range(1,40)]+[(.0003,Zt)]: rows.append([b.verts.new((r*math.cos(2*math.pi*i/SEG),r*math.sin(2*math.pi*i/SEG),z)) for i in range(SEG)])
for a,c in zip(rows,rows[1:]):
    for i in range(SEG): b.faces.new((a[i],a[(i+1)%SEG],c[(i+1)%SEG],c[i]))
bmesh.ops.contextual_create(b,geom=rows[0]); bmesh.ops.contextual_create(b,geom=rows[-1])
tea=ob('茶水',fin(b,'茶水'),TE.m,tp); tea.shape_key_add(name='基');
def J0(x): return sum(math.cos(x*math.sin(math.pi*(k+.5)/24)) for k in range(24))/24
for nm,k_,ph in(('波A',14.93,0),('波B',21.2,0),('晃',0,0)):
    kb=tea.shape_key_add(name=nm)
    for i,p in enumerate(kb.data):
        r=math.hypot(p.co.x,p.co.y);
        if p.co.z>Zt-.0005: p.co.z+=.001*(J0(k_*r/.027) if k_ else p.co.x/.027*1.0)

CO=M('棉').set(Base_Color=(.86,.84,.80),Roughness=1.,Subsurface_Weight=.4); CO.b['Subsurface Radius'].default_value=(.004,.003,.002); CO.b['Subsurface Scale'].default_value=1.
def cotton(loc,r):
    b=bmesh.new(); bmesh.ops.create_icosphere(b,subdivisions=5,radius=1); k=R.uniform(0,50)
    for v_ in b.verts:
        n=v_.co.normalized(); v_.co=n*(1+.20*noise.noise(n*1.6+V((k,0,0)))+.10*noise.noise(n*4+V((k,0,0)))+.05*noise.noise(n*11+V((0,k,0)))); v_.co*=r
        if v_.co.z<-r*.72: v_.co.z=-r*.72
    pts=[(x.co.copy(),x.normal.copy()) for x in b.verts]; me=fin(b,'棉球'); loc=V(loc)+V((0,0,r*.72)); ob('棉球',me,CO.m,loc)
    cu=bpy.data.curves.new('棉丝','CURVE'); cu.dimensions='3D'; cu.bevel_depth=.000035; cu.bevel_resolution=0
    for i in range(900):
        p,n=R.choice(pts); s=cu.splines.new('NURBS'); s.points.add(4); t=V((R.gauss(0,1),R.gauss(0,1),R.gauss(0,1))); t=(t-n*t.dot(n)).normalized(); l=R.uniform(.25,.7)*r; h=R.uniform(.04,.22)*r
        for j in range(5): u=j/4-.5; s.points[j].co=(*(p*(1-1.0*u*u*(l/r)**2*.5)+t*l*u+n*h*(1-4*u*u)*R.uniform(.5,1)),1)
        s.order_u=4; s.use_endpoint_u=True
    ob('棉丝',cu,CO.m,loc)
cotton(P(.000,.160),.0110); cotton(P(-.105,.150),.0125); cotton(P(-.120,.118),.012)
TI=M('纸巾').set(Roughness=.95,Subsurface_Weight=.3); TI.b['Subsurface Radius'].default_value=(.002,.002,.002); TI.b['Subsurface Scale'].default_value=1.
st=TI.n('TexVoronoi'); st.inputs['Scale'].default_value=26; TI.L.new(TI.obj(),st.inputs['Vector']); s_=TI.ramp(st.outputs['Distance'],.10,.16,1,0); s2=TI.n('Math',operation='MULTIPLY'); TI.L.new(s_,s2.inputs[0]); TI.L.new(TI.ramp(TI.noise(11,2),.52,.58,0,1),s2.inputs[1])
TI.L.new(TI.mix(s2.outputs[0],(.80,.78,.75),(.02,.17,.60)),TI.b['Base Color']); TI.bump(TI.noise(900,2),.25,.0002)
def crumple(loc,size,h,seed,rot=0):
    g=130; b=bmesh.new(); rr=random.Random(seed); D_=[(V((math.cos(a),math.sin(a))),rr.uniform(0,9),rr.uniform(.5,1.6)) for a in [rr.uniform(0,6.28) for _ in range(9)]]
    def f(x,y):
        z=0
        for i,(d_,o_,s_) in enumerate(D_):
            t=(d_.x*x+d_.y*y)*s_*3.0+o_+.55*noise.noise(V((x*1.6+i*7,y*1.6,seed))); z+=abs((t%2)-1)/s_**1.1
        return z/9
    G=[[None]*g for _ in range(g)]
    for i in range(g):
        for j in range(g):
            x,y=2*i/(g-1)-1,2*j/(g-1)-1; z=f(x,y); e=max(abs(x),abs(y)); q=1-.34*(1-e*.4)*(1+.5*noise.noise(V((x*2,y*2,seed+5)))); X,Y=x*q,y*q
            G[i][j]=b.verts.new((X*size,Y*size,max(.0004,h*(.15+1.25*max(0,z-.18))*(1-.72*e**3)+.0006*noise.noise(V((x*14,y*14,3))))))
    for i in range(g-1):
        for j in range(g-1): b.faces.new((G[i][j],G[i+1][j],G[i+1][j+1],G[i][j+1]))
    ob('皱纸巾',fin(b,'皱纸巾'),TI.m,loc,(0,0,rot))
crumple(P(-.105,.060),.036,.030,3,.5); crumple(P(.205,.13),.045,.036,8,1.4); crumple(V((-.10,.40,0)),.050,.014,12,.3)

SA=M('砂面').set(Roughness=.95); SA.L.new(SA.mix(SA.ramp(SA.noise(2600,2),.4,.6,0,1),(.16,.14,.15),(.42,.38,.40)),SA.b['Base Color']); SA.bump(SA.noise(2200,2),.9,.0003)
FO=M('锉芯').set(Base_Color=(.75,.12,.25),Roughness=.6)
def file_(loc,rz,tilt=0,L=.178,W=.019,T=.0036,roll=0):
    b=bmesh.new(); pts=[]
    for i in range(40):
        a=2*math.pi*i/40; x=math.copysign((L-W)/2,math.cos(a))+W/2*math.cos(a); pts.append((x,W/2*math.sin(a)))
    def ring(z,k): return [b.verts.new((x-math.copysign(k,x),y*(1-2*k/W),z)) for x,y in pts]
    r=[ring(0,.0003),ring(.0003,0),ring(T-.0003,0),ring(T,.0003)]; fs=[]
    for a,c in zip(r,r[1:]):
        for i in range(40): fs.append(b.faces.new((a[i],a[(i+1)%40],c[(i+1)%40],c[i])))
    for f in fs: f.material_index=1
    b.faces.new(r[0]); b.faces.new(r[-1]); me=fin(b,'指甲锉',False); o=ob('指甲锉',me,SA.m,loc); me.materials.append(FO.m); o.rotation_euler=(roll,-tilt,rz)
aR=math.atan2(RT.y,RT.x)
file_(P(.055,.052,.0006),aR+.62); file_(P(.085,.045,.0046),aR-.15,.012); file_(P(-.05,.235,.001),aR+.2); file_(V((-.13,.20,.0008)),1.35)
NT=M('甲片').set(Base_Color=(.84,.78,.68),Roughness=.18,Transmission_Weight=.0,Subsurface_Weight=.5,Coat_Weight=.4); NT.b['Subsurface Radius'].default_value=(.003,.002,.001); NT.b['Subsurface Scale'].default_value=1.
def tip(loc,rz,colr,half,tl=.035):
    b=bmesh.new(); g=[]; nu,nv=44,16
    for i in range(nu):
        u=i/(nu-1); wd=.0052*min(1,(u*14)**.5 if u<.07 else 1)*(1-.12*u);
        if u>.86: wd*=max(.02,1-((u-.86)/.14)**2)**.5
        g.append([b.verts.new((u*tl,wd*math.sin(a:=(j/(nv-1)-.5)*2.1)/math.sin(1.05),.0024*(math.cos(a)-math.cos(1.05))/(1-math.cos(1.05))*(.5+.5*min(1,u*2))+.0006*math.sin(u*3.1))) for j in range(nv)])
    for i in range(nu-1):
        for j in range(nv-1): f=b.faces.new((g[i][j],g[i+1][j],g[i+1][j+1],g[i][j+1])); f.material_index=1 if i/(nu-1)>half+.03*math.sin(j*.9+i) else 0
    me=fin(b,'甲片'); o=ob('甲片',me,NT.m,loc,(0,0,rz)); me.materials.append(colr); s=o.modifiers.new('厚','SOLIDIFY'); s.thickness=.0005; s.offset=1
for i in range(13): tip(P(.036,.108,.0004+.0009*(i%2))+V((math.cos(1.2+i*.235),math.sin(1.2+i*.235),0))*.012,1.2+i*.235,LQ[(i*5)%len(LQ)],R.choice([.35,.42,.5,.38,1.2]))
for p,a,i in((P(.092,.012),2.2,5),(P(-.030,.055),.6,1),(P(-.075,.020),4,5)): tip(p,a,LQ[i],.45)
OW=M('橘木棒').set(Base_Color=(.62,.38,.17),Roughness=.6); OW.bump(OW.noise(90),.3,.0002)
for p,a in((P(.06,.066,.0065),aR+.95),(P(-.12,.045,.002),aR-1.0)): o=ob('橘木棒',lathe([(.0002,0),(.0009,.004),(.0019,.010),(.0020,.095),(.0016,.100),(.0003,.104)],16,0,'橘木棒'),OW.m,p); o.rotation_mode='QUATERNION'; o.rotation_quaternion=Quaternion((0,0,1),a)@Quaternion((0,1,0),rad(89.6))
PA=M('旧纸').set(Roughness=.8); PA.L.new(PA.mix(PA.ramp(PA.noise(14,6),.45,.75,0,1),(.74,.70,.62),(.52,.42,.30)),PA.b['Base Color']); PA.bump(PA.noise(700,2),.2,.0001)
def paper(loc,w,l,rz,curl,seed):
    b=bmesh.new(); g=[[b.verts.new((w*(i/24-.5),l*(j/30-.5),.0003+curl*(abs(j/15-1)**4)*(1+.4*noise.noise(V((i*.1,j*.1,seed))))+.0006*noise.noise(V((i*.16,j*.16,seed+9)))+.0006)) for j in range(31)] for i in range(25)]
    for i in range(24):
        for j in range(30): b.faces.new((g[i][j],g[i+1][j],g[i+1][j+1],g[i][j+1]))
    ob('纸',fin(b,'纸'),PA.m,loc,(0,0,rz))
paper(P(.17,.16),.078,.15,.7,.016,1); paper(P(.22,.0),.058,.12,2.1,.010,4); paper(V((-.15,-.28,0)),.148,.21,.2,.004,7)

def scan(name,pick=None):
    a=set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=f'{SRC}/{name}/{name}.gltf'); new=[o for o in bpy.data.objects if o not in a]; out={}
    bpy.context.view_layer.update()
    for o in new:
        if o.type!='MESH' or (pick and o.name.split('.')[0] not in pick): bpy.data.objects.remove(o); continue
        o.data=o.data.copy(); o.data.transform(o.matrix_world); o.parent=None; o.matrix_world=Matrix()
        lo=[min(v.co[i] for v in o.data.vertices) for i in range(3)]; hi=[max(v.co[i] for v in o.data.vertices) for i in range(3)]; o.data.transform(Matrix.Translation((-(lo[0]+hi[0])/2,-(lo[1]+hi[1])/2,-lo[2])))
        for c in list(o.users_collection): c.objects.unlink(o)
        link(o); out[o.name.split('.')[0]]=o
    return out
Q=scan('stationery_supplies'); pre='stationery_supplies_'; cp=V((-.06,-.30,0));
def put(o,l,r=(0,0,0)): o.location=l; o.rotation_euler=r
put(Q[pre+'pencilcup'],cp,(0,0,.6))
for i,k in enumerate(('pen_fancy','pen_blue','pencil_new_a','pencil_used')):
    a=i*1.7+.4; o=Q[pre+k]; o.rotation_mode='QUATERNION'; o.rotation_quaternion=Quaternion((math.sin(a),-math.cos(a),0),rad(13))@Quaternion((0,1,0),math.pi/2); o.location=cp+V((math.cos(a)*.012,math.sin(a)*.012,.085))
put(Q[pre+'pen_red'],V((-.08,-.185,.001)),(0,0,1.1)); put(Q[pre+'pencil_new_b'],V((.10,-.33,.024)),(0,0,2.0)); put(Q[pre+'pencil_old'],V((-.17,.30,.001)),(0,0,1.9)); put(Q[pre+'eraser'],V((.0,-.21,.0)),(0,0,.4))
B_=scan('binder_notebook',('binder_notebook_closed',)); put(B_['binder_notebook_closed'],V((.10,-.37,0)),(0,0,.22))
S_=scan('round_spectacles'); put(S_['round_spectacles'],V((.115,-.375,.025)),(0,0,2.5))
T_=scan('medical_tape'); put(T_['medical_tape'],P(.172,.045),(0,0,.4))

L_=scan('desk_lamp_arm_01')['desk_lamp_arm_01']; L_.name='台灯'
exec(open(os.path.join(HERE,'nail_clutter_lamp.py'),encoding='utf-8').read())
for im in bpy.data.images:
    if im.size[0]>2048 and 'wood_table_worn' not in im.filepath: im.scale(2048,2048)
bpy.ops.file.pack_all()
for o in list(sc.collection.objects): sc.collection.objects.unlink(o)
bpy.data.orphans_purge(do_recursive=True)
out=os.path.join(HERE,'nail_clutter.blend'); bpy.ops.wm.save_as_mainfile(filepath=out,compress=True); print('CLUTTER',len(C.objects),os.path.getsize(out)//1024//1024,'MB')
