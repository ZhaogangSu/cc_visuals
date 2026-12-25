
import sys,os; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','lib17')); from s17lib import *
import numpy as np, look
AS=os.path.join(os.path.dirname(os.path.abspath(__file__)),'assets')
N=450
start(N,lid=1.0,mattress=False)
ROOT=ob('CASKET_ROOT');BR=ob('PINE_BOARD_ROOT');R=random.Random(1705)
def W(x,y,z): return (TABLE.x+x,TABLE.y+y,TABLE.z+z)
COOL=(.58,.79,1.0)
dim([(0,.27),(5.5,.20),(8.5,.09),(15,.07)])
for m in D.materials:
    if m.node_tree and not m.name.startswith('S17_'):
        for fc in curves(m.node_tree):
            if 'inputs' in fc.data_path:
                for k_ in fc.keyframe_points: k_.co.y*=.13
hide([ob('BOARD_CLEATS'),ob('PINE_BOARD'),ob('BOARD_NAILS'),ob('BOARD_SPLINTERS'),ob('VELVET_SHEET'),ob('CASKET_KEYHOLE')])
for n in('HEARSE','叉车','CASKET_WATERDROPS'):
    if n in D.collections: D.collections[n].hide_render=True

PH0=.6
def pulses():
    k=[(1,.03)];t=PH0
    while t<N/FPS+.1:
        for d,v in((-.02,.03),(.07,1),(.5,.86),(.86,1),(1.06,.03)): k.append((1+(t+d)*FPS,v))
        t+=1.6
    return k
PK=[p for p in pulses() if p[0]>=1]
def pulse(idb,path,full,gain=((0,1),)):
    """render script"""
    def g(f):
        s=(f-1)/FPS
        for (a,x),(b,y) in zip(gain,gain[1:]):
            if s<=b: return x+(y-x)*max(0,(s-a)/(b-a))
        return gain[-1][1]
    for f,v in PK: setattr(idb,path,full*v*g(f));idb.keyframe_insert(path,frame=f)
def shader(name):
    m=D.materials.new('S17_'+name);t=m.node_tree;t.nodes.clear();return m,t,t.nodes.new,t.links.new
def math_(t,op,a,b=None,c=None):
    n=t.nodes.new('ShaderNodeMath');n.operation=op
    for i,v in enumerate((a,b,c)):
        if v is None: continue
        if hasattr(v,'links') or hasattr(v,'is_output'): t.links.new(v,n.inputs[i])
        else: n.inputs[i].default_value=v
    return n.outputs[0]

SL=[-.194,-.0588,.0828,.1926];EDGE=.2600
wood=D.materials.new('S17_pine_raw');t=wood.node_tree;t.nodes.clear();Nn,L_=t.nodes.new,t.links.new
def tex(t,fn,col=False):
    n=t.nodes.new('ShaderNodeTexImage');n.image=D.images.load(os.path.join(AS,fn),check_existing=True);n.image.colorspace_settings.name='sRGB' if col else 'Non-Color';return n
p=Nn('ShaderNodeBsdfPrincipled');ou=Nn('ShaderNodeOutputMaterial');L_(p.outputs[0],ou.inputs[0]);co=Nn('ShaderNodeTexCoord')
ic=tex(t,'pine_col.jpg',True);hs=Nn('ShaderNodeHueSaturation');hs.inputs['Saturation'].default_value=1.18;hs.inputs['Value'].default_value=1.35;L_(ic.outputs[0],hs.inputs['Color']);mx=Nn('ShaderNodeMix');mx.data_type='RGBA';mx.blend_type='MULTIPLY';mx.inputs[0].default_value=1;mx.inputs[7].default_value=(1.0,.93,.74,1);L_(hs.outputs[0],mx.inputs[6]);L_(mx.outputs[2],p.inputs['Base Color'])
ir=tex(t,'pine_rgh.jpg');mr=Nn('ShaderNodeMapRange');mr.inputs[3].default_value=.42;mr.inputs[4].default_value=.95;L_(ir.outputs[0],mr.inputs[0]);L_(mr.outputs[0],p.inputs['Roughness']);p.inputs['Subsurface Weight'].default_value=.06;p.inputs['Subsurface Radius'].default_value=(.004,.002,.001);p.inputs['Subsurface Scale'].default_value=1
im=tex(t,'pine_nor.jpg');nm=Nn('ShaderNodeNormalMap');nm.inputs['Strength'].default_value=1.5;L_(im.outputs[0],nm.inputs['Color'])
mp2=Nn('ShaderNodeMapping');mp2.inputs['Scale'].default_value=(14,420,60);mp2.inputs['Rotation'].default_value=(0,0,.12);L_(co.outputs['Object'],mp2.inputs[0]);saw=Nn('ShaderNodeTexNoise');saw.inputs['Scale'].default_value=1;saw.inputs['Detail'].default_value=2;L_(mp2.outputs[0],saw.inputs['Vector']);b2=Nn('ShaderNodeBump');b2.inputs['Strength'].default_value=.3;b2.inputs['Distance'].default_value=.0006;L_(saw.outputs[0],b2.inputs['Height']);L_(nm.outputs[0],b2.inputs['Normal']);L_(b2.outputs[0],p.inputs['Normal'])
UV0={0:(.22,.10),1:(.02,.47),2:(.42,.83),3:(.56,.30),4:(.05,.66),9:(.87,.2)};VS=.68
def wob(y,s,a): return a*(math.sin(y*7.3+s)+.6*math.sin(y*19+s*2.3)+.4*math.sin(y*47+s*3.1))/2
def plank(x0,x1,seed,parent,under0=.016,under1=.016,zt=.009,zb=-.009,name='PLANK',notch=0,idx=9):
    """render script"""
    V,Fc=[],[];ys=sorted([-.974+1.948*i/90 for i in range(91)]+([-.105+.0016*i for i in range(-9,10)] if notch else []));n=len(ys)-1
    for i,y in enumerate(ys):
        a=x0+wob(y,seed,.0007);b=x1+wob(y,seed+5,.0007)-notch*math.exp(-((y+.105)/.0075)**4)*(.8+.35*math.sin(y*2100));j=.0006*R.random()
        V+=[(a+.0007+j,y,zt),(b-.0007-j,y,zt),(b,y,zt-.0008),(b,y,zt-.0035),(b-under1,y,zb),(a+under0,y,zb),(a,y,zt-.0035),(a,y,zt-.0008)]
    for i in range(n):
        for k in range(8): q=i*8;Fc.append((q+k,q+(k+1)%8,q+8+(k+1)%8,q+8+k))
    Fc+=[tuple(range(7,-1,-1)),tuple(n*8+k for k in range(8))]
    o=mesh(name,V,[f[::-1] for f in Fc],wood,smooth=False,parent=parent);me=o.data;uv=me.uv_layers.new(name='UVMap').data
    for l in me.loops: v=me.vertices[l.vertex_index].co;uv[l.index].uv=(UV0[idx][0]+(v.x-x0-(v.z-zt)*(1 if v.x<(x0+x1)/2 else -1))/.5,UV0[idx][1]+v.y/VS)
    me.validate();return o
g=.0013;xs=[-.264]+SL+[EDGE]
for i in range(5): plank(xs[i]+(g if i else 0),xs[i+1]-g,i*3.7,BR,under1=.016 if i<4 else .0015,notch=.0085 if i==4 else 0,idx=i)
led=plank(EDGE+g,.2865,31,ROOT,under0=.004,zt=.2965,zb=.262,name='LEDGER')
ob('LINING_SIDES').scale.x=1.022

def blob(P,name,m,parent,segs=14):
    import bmesh
    bm=bmesh.new()
    for(x,y,z,rx,ry,rz) in P: bmesh.ops.create_uvsphere(bm,u_segments=segs,v_segments=8,radius=1,matrix=Matrix.Translation((x,y,z))@Matrix.Diagonal((rx,ry,rz,1)))
    me=D.meshes.new(name);bm.to_mesh(me);bm.free();me.shade_smooth();me.materials.append(m);o=link(D.objects.new(name,me));o.parent=parent;return o
resin=mat('resin',(.95,.50,.10),.06,trans=.75,coat=1)
P=[]
KN=[]
for i,(ku,kv) in((0,(.34,.785)),(1,(.10,.68)),(2,(.66,.61)),(3,(.71,.58)),(3,(.66,.61)),(4,(.10,.68)),(2,(.51,.85))):
    for q_ in range(-2,3):
        y=(kv-UV0[i][1]+q_)*VS
        if abs(y)<.93: KN.append((xs[i]+(ku-UV0[i][0])*.5,y))
for kx,ky in KN:
    for i in range(7): s=R.uniform(.0008,.0026);P.append((kx+R.gauss(0,.004),ky+R.gauss(0,.006),.009,s,s*R.uniform(1,2.4),s*.55))
blob(P,'RESIN',resin,BR)
V,Fc=[],[]
def chip(x,y,z,s,rs):
    a=rs.uniform(0,6.28);l=s*rs.uniform(.7,3);w=s*.6;c,d=math.cos(a),math.sin(a);n=len(V);lift=s*rs.uniform(.1,1.1)
    for u,v,zz in((-l,-w,0),(l,-w,lift),(l,w,lift*rs.random()),(-l,w,lift*.4)): V.append((x+u*c-v*d,y+u*d+v*c,z+.0003+zz))
    Fc.append((n,n+1,n+2,n+3))
for i in range(6500):
    near=R.random()
    if near<.45: x=R.choice(SL+[EDGE]);x+=R.choice((-1,1))*(.002+abs(R.gauss(0,.006)))
    else: x=R.uniform(-.26,.257)
    y=R.gauss(-.05,.33) if near<.8 else R.uniform(-.96,.96)
    if any(abs(x-s)<.0018 for s in SL) or abs(x)>.257 or abs(y)>.97: continue
    chip(x,y,.009,R.choice((.0003,.0004,.0005,.0007,.0011)),R)
sd=mat('sawdust',(.80,.56,.27),.95);mesh('SAWDUST',V,Fc,sd,smooth=False,parent=BR)
gm,t,Nn,L_=shader('graphite');pb=Nn('ShaderNodeBsdfPrincipled');pb.inputs['Base Color'].default_value=(.035,.035,.042,1);pb.inputs['Roughness'].default_value=.4;pb.inputs['Metallic'].default_value=.3;tr=Nn('ShaderNodeBsdfTransparent');mi=Nn('ShaderNodeMixShader');nz=Nn('ShaderNodeTexNoise');nz.inputs['Scale'].default_value=1400;cc=Nn('ShaderNodeTexCoord');ou=Nn('ShaderNodeOutputMaterial');L_(cc.outputs['Object'],nz.inputs['Vector']);mr=Nn('ShaderNodeMapRange');mr.inputs['From Min'].default_value=.36;mr.inputs['From Max'].default_value=.56;mr.inputs['To Max'].default_value=.85;L_(nz.outputs[0],mr.inputs[0]);L_(mr.outputs[0],mi.inputs[0]);L_(tr.outputs[0],mi.inputs[1]);L_(pb.outputs[0],mi.inputs[2]);L_(mi.outputs[0],ou.inputs[0])
V,Fc=[],[]
def stroke(a,b,w=.0007,n=30):
    a,b=Vector((*a,.0093)),Vector((*b,.0093));d=(b-a).normalized();s=Vector((-d.y,d.x,0));q=len(V);ph=R.uniform(0,6)
    for i in range(n+1):
        c=a.lerp(b,i/n)+s*.0006*math.sin(ph+i*.35);ww=w*(.6+.5*R.random());V.extend([tuple(c-s*ww),tuple(c+s*ww)])
    for i in range(n): Fc.append((q+2*i,q+2*i+1,q+2*i+3,q+2*i+2))
stroke((-.250,.052),(.254,.046),n=110);stroke((-.05,.049),(.25,.0485),.0005,70)
stroke((.118,.052),(.133,.030));stroke((.147,.053),(.133,.030));stroke((.03,-.115),(.066,-.150));stroke((.066,-.113),(.031,-.149))
mesh('PENCIL',V,Fc,gm,parent=BR,smooth=False)
steel=D.materials['S16_nail'];dent=mat('dent',(.42,.27,.12),.8)
def tube(P,rad,m,name,parent,segs=12,close=True):
    P=[Vector(q) for q in P];V,Fc=[],[]
    up=None
    for i,q in enumerate(P):
        d=(P[min(i+1,len(P)-1)]-P[max(i-1,0)]).normalized()
        if up is None: up=d.orthogonal().normalized()
        up=(up-d*up.dot(d)).normalized();s=d.cross(up);r=rad[i] if hasattr(rad,'__len__') else rad
        V+=[tuple(q+(up*math.cos(a)+s*math.sin(a))*r) for a in [2*math.pi*k/segs for k in range(segs)]]
    for i in range(len(P)-1):
        for k in range(segs): Fc.append((i*segs+k,i*segs+(k+1)%segs,(i+1)*segs+(k+1)%segs,(i+1)*segs+k))
    if close: Fc+=[tuple(range(segs-1,-1,-1)),tuple((len(P)-1)*segs+k for k in range(segs))]
    return mesh(name,V,Fc,m,parent=parent)
def head(c,ax,rad=.0037):
    c,ax=Vector(c),Vector(ax).normalized();tube([c-ax*.0002,c,c+ax*.0008,c+ax*.0011],[rad*.9,rad,rad,rad*.8],steel,'NAILHEAD',BR,16)
NA=[(x+R.gauss(0,.007),y+R.gauss(0,.012)) for y in(-.86,-.43,-.12,.155,.44,.85) for x in(-.228,-.1265,-.03,.055,.112,.168,.222)]
P=[]
for i,(x,y) in enumerate(NA):
    if i%7 in(1,4) and i%3: continue
    P.append((x,y,.0089,.006,.007,.0004));ax=(R.gauss(0,.22),R.gauss(0,.22),1)
    if i%5==2:
        a=R.uniform(0,6.28);c,s=math.cos(a),math.sin(a);l=R.uniform(.014,.024);tube([(x,y,.007),(x+c*.001,y+s*.001,.0105),(x+c*.004,y+s*.004,.0118),(x+c*l*.6,y+s*l*.6,.0112),(x+c*l,y+s*l,.0108)],.0013,steel,'NAILBENT',BR,10);head((x+c*l,y+s*l,.0108),(c,s,.15))
    else: z=.009+R.choice((0,.0003,.0025));tube([(x,y,.005),(x+ax[0]*.003,y+ax[1]*.003,z)],.0013,steel,'NAILSHAFT',BR,8);head((x+ax[0]*.003,y+ax[1]*.003,z),ax)
blob(P,'DENTS',dent,BR)

l=D.lights.new('under','AREA');l.shape='RECTANGLE';l.size=.012;l.size_y=1.9;l.color=COOL;u=link(D.objects.new('under',l));u.parent=ROOT;u.location=(0,0,.02);u.rotation_euler=(math.pi,0,0);u.visible_camera=False
pulse(l,'energy',9.0)
def glowplane(name,x0,x1,y0,y1,z,strength,gain=((0,1),),focus=(0,-.3),sig=.6):
    m,t,Nn,L_=shader(name);tc=Nn('ShaderNodeTexCoord');sp=Nn('ShaderNodeSeparateXYZ');L_(tc.outputs['Object'],sp.inputs[0]);dx=math_(t,'SUBTRACT',sp.outputs[0],focus[0]);dy=math_(t,'SUBTRACT',sp.outputs[1],focus[1])
    r2=math_(t,'ADD',math_(t,'MULTIPLY',dx,dx),math_(t,'MULTIPLY',dy,dy));fa=math_(t,'ADD',math_(t,'EXPONENT',math_(t,'MULTIPLY',r2,-1/sig**2)),.25)
    vv=Nn('ShaderNodeValue');e=Nn('ShaderNodeEmission');e.inputs[0].default_value=(*COOL,1);L_(math_(t,'MULTIPLY',fa,vv.outputs[0]),e.inputs[1]);ou=Nn('ShaderNodeOutputMaterial');L_(e.outputs[0],ou.inputs[0]);pulse(vv.outputs[0],'default_value',strength,gain)
    o=mesh(name,[(x0,y0,z),(x1,y0,z),(x1,y1,z),(x0,y1,z)],[(0,1,2,3)],m,parent=ROOT);o.visible_diffuse=o.visible_glossy=o.visible_shadow=False;return o
glowplane('GLOWFLOOR',-.27,.27,-.97,.97,.016,4.5)

WD=.80;V0=.40;T0=1.0
def front(s): return -.97+V0*(s-T0)
def cc_(p): return .56*np.clip(p,0,1)**1.3
def lift(s): return max(0,(s-6.65)/1.05)
nx,ny=61,271;X,Y=np.meshgrid(np.linspace(-.28,.28,nx),np.linspace(-.979,.979,ny));X=X.ravel();Y=Y.ravel()
def sheet(s):
    p=(front(s)-Y)/WD;pc=np.clip(p,0,1);c=cc_(p);sd=.28-X;a=np.maximum(0,c-sd);r=.013+.05*pc
    k=np.clip((pc-.40)/.6,0,1);k=k*k*(3-2*k);tm=np.radians(158-60*k);ar=r*tm;th=np.minimum(a,ar)/r;ex=np.maximum(0,a-ar)
    x0=.28-c;x=np.where(a>0,x0+r*np.sin(th)+ex*np.cos(tm),X);z=np.where(a>0,r*(1-np.cos(th))+ex*np.sin(tm),0)
    fd=lambda q:1-2*np.abs(np.sin(q))**.75
    am=np.minimum(a/.05,1)*(.0105+.012*pc);w=am*(np.sin(Y*15+s*5+a*13)+.55*fd(Y*21-s*3+a*16+1.2*np.sin(Y*9))+.55*fd(Y*37+s*2-a*24+np.sin(Y*13+a*9))+.12*np.sin(Y*118+a*50))
    x=x+w*np.sin(th);z=z-w*np.cos(th)*.6*(a>0)+np.where(a>0,am*.4,0)

    e=np.clip((p+.16)/.16,0,1)*(p<0)*np.exp(-sd/.014);z=z+e*.006*np.abs(np.sin((Y+.96)*math.pi/.06))
    z=z+.0008*np.sin(Y*30)*np.sin(X*25)+.0021
    u=lift(s)
    if u>0: z=z+1.55*u*u+.10*u*np.sin(Y*6+s*3);x=x+(-.05*u+.05*u*np.sin(Y*9+z*6-s*9))
    return np.stack([x,Y+(.10*u*(z)),.2985+z],1).astype(np.float32)
FA,FB=28,int(F(7.75));q=np.arange(nx*ny).reshape(ny,nx)
faces=np.stack([q[:-1,:-1],q[:-1,1:],q[1:,1:],q[1:,:-1]],-1).reshape(-1,4).tolist();v0=sheet(0)
vm=D.materials['S16_velvet_flat'].copy();vm.name='S17_velvet';t=vm.node_tree;Nn,L_=t.nodes.new,t.links.new;p=t.nodes['Principled BSDF'];out=t.nodes['Material Output']
at=Nn('ShaderNodeAttribute');at.attribute_name='glow';tc=Nn('ShaderNodeTexCoord');sp=Nn('ShaderNodeSeparateXYZ');L_(tc.outputs['Object'],sp.inputs[0]);mr=Nn('ShaderNodeMapRange');mr.inputs['From Min'].default_value=.303;mr.inputs['From Max'].default_value=.318;mr.inputs['To Min'].default_value=1;mr.inputs['To Max'].default_value=0;L_(sp.outputs[2],mr.inputs[0]);vv=Nn('ShaderNodeValue');nn=Nn('ShaderNodeTexNoise');nn.inputs['Scale'].default_value=750;L_(tc.outputs['Object'],nn.inputs['Vector'])
L_(math_(t,'MULTIPLY',math_(t,'MULTIPLY',at.outputs['Fac'],mr.outputs[0]),math_(t,'MULTIPLY',vv.outputs[0],math_(t,'ADD',nn.outputs[0],.5))),p.inputs['Emission Strength']);p.inputs['Emission Color'].default_value=(.50,.75,1,1);pulse(vv.outputs[0],'default_value',.95)
bk=Nn('ShaderNodeBsdfPrincipled');bk.inputs['Base Color'].default_value=(.60,.52,.38,1);bk.inputs['Roughness'].default_value=.95;cl_=tex(t,'cloth_l.jpg');cm=Nn('ShaderNodeMapRange');cm.inputs[1].default_value=.15;cm.inputs[2].default_value=.75;cm.inputs[3].default_value=.45;cm.inputs[4].default_value=1.15;L_(cl_.outputs[0],cm.inputs[0]);st_=Nn('ShaderNodeTexNoise');st_.inputs['Scale'].default_value=7;st_.inputs['Detail'].default_value=6;hs=Nn('ShaderNodeHueSaturation');hs.inputs['Color'].default_value=(.60,.53,.42,1);L_(math_(t,'MULTIPLY',cm.outputs[0],math_(t,'ADD',math_(t,'MULTIPLY',st_.outputs[0],.7),.65)),hs.inputs['Value']);L_(hs.outputs[0],bk.inputs['Base Color'])
nm=Nn('ShaderNodeNormalMap');nm.inputs['Strength'].default_value=1.3;L_(tex(t,'cloth_nor.jpg').outputs[0],nm.inputs['Color']);L_(nm.outputs[0],bk.inputs['Normal'])
tl=Nn('ShaderNodeBsdfTranslucent');tl.inputs[0].default_value=(.8,.72,.58,1);m1=Nn('ShaderNodeMixShader');geo=Nn('ShaderNodeNewGeometry');L_(geo.outputs['Backfacing'],m1.inputs[0]);L_(p.outputs[0],m1.inputs[1]);L_(bk.outputs[0],m1.inputs[2]);m2=Nn('ShaderNodeMixShader');m2.inputs[0].default_value=.38;L_(m1.outputs[0],m2.inputs[1]);L_(tl.outputs[0],m2.inputs[2]);L_(m2.outputs[0],out.inputs[0])
v=mesh('VELVET17',v0.tolist(),faces,vm,parent=ROOT);uvl=v.data.uv_layers.new(name='UVMap').data;uvl.foreach_set('uv',np.stack([X,Y],1)[np.array(faces).ravel()].ravel()/.24);gl=sum(np.exp(-((X-s)/.010)**2)*(.75+.35*np.sin(Y*23+s*90)) for s in SL+[EDGE])*(.35+.65*np.exp(-((Y+.3)/.75)**2))+.55*np.exp(-(X/.20)**2-((Y+.3)/.42)**2)+.05
v.data.attributes.new('glow','FLOAT','POINT').data.foreach_set('value',gl.astype(np.float32))
v.shape_key_add(name='rest')
for f in range(FA,FB+1):
    kb=v.shape_key_add(name=f'w{f}');kb.data.foreach_set('co',sheet((f-1)/FPS).ravel())
    for d,val in((-1,0),(0,1),(1,0)):
        if f==FB and d==1: continue
        kb.value=val;kb.keyframe_insert('value',frame=f+d)
for fc in curves(v.data.shape_keys):
    for k in fc.keyframe_points: k.interpolation='LINEAR'
vis([v],1,True);vis([v],FB,False)

zs=.30;src=.02
def blade(xs,parent,strength,H=.24,name='BLADE',gain=((0,1),)):
    m,t,Nn,L_=shader(name);uv=Nn('ShaderNodeUVMap');sp=Nn('ShaderNodeSeparateXYZ');L_(uv.outputs[0],sp.inputs[0]);y,hh=sp.outputs[0],sp.outputs[1]
    n1=Nn('ShaderNodeTexNoise');n1.noise_dimensions='2D';n1.inputs['Detail'].default_value=3;n1.inputs['Scale'].default_value=1;c1=Nn('ShaderNodeCombineXYZ');L_(math_(t,'MULTIPLY',y,26),c1.inputs[0]);L_(math_(t,'MULTIPLY',hh,.8),c1.inputs[1]);L_(c1.outputs[0],n1.inputs['Vector'])
    dr=Nn('ShaderNodeValue');dr.outputs[0].default_value=0;dr.outputs[0].keyframe_insert('default_value',frame=1);dr.outputs[0].default_value=1.6;dr.outputs[0].keyframe_insert('default_value',frame=N)
    for k in curves(t):
        for kp in k.keyframe_points: kp.interpolation='LINEAR'
    n2=Nn('ShaderNodeTexNoise');n2.noise_dimensions='3D';n2.inputs['Detail'].default_value=5;n2.inputs['Scale'].default_value=1;c2=Nn('ShaderNodeCombineXYZ');L_(math_(t,'MULTIPLY',y,16),c2.inputs[0]);L_(math_(t,'SUBTRACT',math_(t,'MULTIPLY',hh,3.2),dr.outputs[0]),c2.inputs[1]);L_(math_(t,'MULTIPLY',dr.outputs[0],.8),c2.inputs[2]);L_(c2.outputs[0],n2.inputs['Vector'])
    def rng(x,a,b): q=Nn('ShaderNodeMapRange');q.interpolation_type='SMOOTHSTEP';q.inputs[1].default_value=a;q.inputs[2].default_value=b;L_(x,q.inputs[0]);return q.outputs[0]
    st=math_(t,'MULTIPLY',math_(t,'ADD',rng(n1.outputs[0],.36,.66),.12),math_(t,'ADD',math_(t,'MULTIPLY',rng(n2.outputs[0],.3,.72),1.1),.25))
    fall=math_(t,'MULTIPLY',math_(t,'POWER',math_(t,'SUBTRACT',1,hh),2.6),math_(t,'ADD',.3,math_(t,'EXPONENT',math_(t,'MULTIPLY',math_(t,'POWER',math_(t,'ABSOLUTE',math_(t,'ADD',y,.22)),2),-3.2))))
    ps=((.28-xs)/.56)**(1/1.3);yw=Nn('ShaderNodeValue')
    for s in(0,20): yw.outputs[0].default_value=front(s)-WD*min(1,ps)-.03;yw.outputs[0].keyframe_insert('default_value',frame=1+s*FPS)
    for k in curves(t):
        for kp in k.keyframe_points: kp.interpolation='LINEAR'
    mask=rng(math_(t,'SUBTRACT',yw.outputs[0],y),0,.06);pu=Nn('ShaderNodeValue');gg=Nn('ShaderNodeNewGeometry');dt=Nn('ShaderNodeVectorMath');dt.operation='DOT_PRODUCT';L_(gg.outputs['Normal'],dt.inputs[0]);L_(gg.outputs['Incoming'],dt.inputs[1]);ed=math_(t,'ADD',math_(t,'POWER',math_(t,'SUBTRACT',1,math_(t,'ABSOLUTE',dt.outputs['Value'])),11),.012);s=math_(t,'MULTIPLY',ed,math_(t,'MULTIPLY',math_(t,'MULTIPLY',st,fall),math_(t,'MULTIPLY',mask,pu.outputs[0])));pulse(pu.outputs[0],'default_value',strength,gain)
    e=Nn('ShaderNodeEmission');e.inputs[0].default_value=(*COOL,1);L_(s,e.inputs[1]);tr=Nn('ShaderNodeBsdfTransparent');ad=Nn('ShaderNodeAddShader');L_(e.outputs[0],ad.inputs[0]);L_(tr.outputs[0],ad.inputs[1]);ou=Nn('ShaderNodeOutputMaterial');L_(ad.outputs[0],ou.inputs[0])
    d=Vector((xs,0,zs-src)).normalized();off=Vector((0,0,.289)) if parent==BR else Vector();a=Vector((xs,0,zs-.002))-off;b=a+d*H;ym=.965
    o=mesh(name,[(a.x,-ym,a.z),(a.x,ym,a.z),(b.x,ym,b.z),(b.x,-ym,b.z)],[(0,1,2,3)],m,parent=parent);uvl=o.data.uv_layers.new().data
    for lo in o.data.loops: uvl[lo.index].uv=[(-ym,0),(ym,0),(ym,1),(-ym,1)][lo.vertex_index]
    o.visible_shadow=o.visible_diffuse=o.visible_glossy=False;return o
for i,x in enumerate(SL): blade(x,BR,1.25,name=f'BLADE{i}')
blade(EDGE,ROOT,1.1,H=.05,name='BLADE_E')
blade(EDGE-.004,ROOT,3.2,H=.20,name='SPILL',gain=((0,0),(12.55,0),(12.7,.7),(14,1)))

dm,t,Nn,L_=shader('dust');e=Nn('ShaderNodeEmission');e.inputs[0].default_value=(.85,.90,1,1);ou=Nn('ShaderNodeOutputMaterial');L_(e.outputs[0],ou.inputs[0]);pulse(e.inputs[1],'default_value',2.6)
me=D.meshes.new('dustm');import bmesh;bm=bmesh.new();bmesh.ops.create_icosphere(bm,subdivisions=1,radius=1);bm.to_mesh(me);bm.free();me.materials.append(dm)
for i in range(190):
    xs_=R.choice(SL+SL[1:3]);hgt=.012+abs(R.gauss(0,.07));y=R.uniform(-.75,.62);d=Vector((xs_,0,zs-src)).normalized();o=link(D.objects.new('dust',me),'DUST17');s=R.choice((.00022,.0003,.0003,.00045,.0006));o.scale=(s,s,s*.6);o.visible_shadow=o.visible_diffuse=o.visible_glossy=False
    vy,vz=R.gauss(.006,.012),R.gauss(.003,.006)
    for f in range(130,N+31,40): tt=(f-300)/FPS;a=Vector((xs_,0,zs))+d*max(.004,hgt+vz*tt+.006*math.sin(tt+i));o.location=W(a.x+.0012*math.sin(tt*1.3+i),y+vy*tt+.008*math.sin(tt*.7+i*2),a.z);o.keyframe_insert('location',frame=f)
    vis([o],1,False);vis([o],int(1+FPS*(T0+(y+.97+WD*min(1,((.28-xs_)/.56)**(1/1.3)))/V0))+6,True)

SND=[]
def ground(x): return .2995 if abs(x)<.283 else (.436 if abs(x)<.35 else .001)
TB=[o.matrix_world@Vector(c)-TABLE for o in D.collections['棺材台'].objects if o.type=='MESH' for c in o.bound_box];TX=max(p.x for p in TB)-.01;print('#table half width',round(TX,3))
def throw(o,f0,v,spin,over=False):
    p=Vector(o.location);e=list(o.rotation_euler);f=f0-1;o.keyframe_insert('location',frame=f);o.keyframe_insert('rotation_euler',frame=f);v=Vector(v);n=0;hits=[]
    while f<f0+75:
        f+=1
        for _ in range(6):
            dt=1/180;v.z-=9.81*dt;q=p+v*dt
            if over and p.z>.452 and v.x<.2: v.x=over
            if not over and p.z<.43 and abs(q.x)>.262 and abs(p.x)<=.274 and abs(q.x)>abs(p.x): v.x*=-.3;q.x=p.x
            if abs(q.y)>.99 and q.z<.43: v.y*=-.3;q.y=p.y
            z0=ground(q.x)+.0035
            if abs(q.x)>TX: z0=-.655
            if q.z<z0 and v.z<0:
                if p.z>=z0-.03: q.z=z0;hits.append(((f-1)/FPS,abs(v.z),q.x,q.y));v.z*=-.42;v.x*=.6;v.y*=.6;spin=[s*.55 for s in spin];n+=1
                else: q.x=p.x;v.x*=-.3
                if abs(v.z)<.12: v.z=0;v.x*=.7;v.y*=.7
            p=q
        e=[e[i]+spin[i]/FPS for i in range(3)]
        if n>=4: e[0]+=(1.35-e[0]%6.283)*.4;e[1]*=1;spin=[0,0,spin[2]*.7]
        o.location=p;o.rotation_euler=e;o.keyframe_insert('location',frame=f);o.keyframe_insert('rotation_euler',frame=f)
        if n>=4 and v.length<.15: break
    for i,h in enumerate(hits[:3]):
        s_=h[0];cy=min(.55,max(-.86,front(s_)-.36)) if s_<6.2 else .5;fw=1 if s_<7 else -1
        SND.append((s_,f"brass tack {'lands' if i==0 else 'bounces, %d'%(i+1)} on {'steel table / casket rim' if abs(h[2])>.35 else 'raw pine board'}, {h[1]:.1f} m/s, {'right' if (h[2]-.1)*fw>0 else 'left'}, {abs(h[3]-cy):.1f} m {'ahead' if (h[3]-cy)*fw>0 else 'behind'}"))
    return f
for n in range(82):
    o=ob(f'TACK_{n:02d}');p=o.location.copy()
    if n<33: s=T0+(p.y+.97)/V0-.03+R.uniform(-.03,.03)
    else: s=T0+(p.y+.97+WD*(((.28-p.x)/.56)**(1/1.3)))/V0-.04+R.uniform(-.05,.05)
    f0=max(3,int(round(s*FPS))+1)
    if n<33:
        k=n%6
        if n in(8,14,19,25,30): vel=(-.13-.06*R.random(),-.42,1.25)
        elif k in(1,4): vel=(.03,R.uniform(-.1,.45),R.uniform(1.95,2.3))
        else: vel=(R.uniform(-.42,-.08),R.uniform(-.1,.5),R.uniform(1.3,2.25))
        SND.append((s,'brass tack springs out of the wood through stretched velvet, small metal tick + thread snap, right, .35 m ahead'))
    else: vel=(R.uniform(.05,.6)*(-1 if p.x<-.26 and n%2 else 1),R.uniform(-.4,.4),R.uniform(1.0,2.0))
    throw(o,f0,vel,[R.uniform(12,30)*R.choice((-1,1)) for _ in range(3)],over=R.uniform(.35,.6) if n<33 and vel[0]==.03 else False)

BITE=(EDGE+.001,-.105)
hk,t,Nn,L_=shader('hook');pb=Nn('ShaderNodeBsdfPrincipled');pb.inputs['Metallic'].default_value=1;nz=Nn('ShaderNodeTexNoise');nz.inputs['Scale'].default_value=95;nz.inputs['Detail'].default_value=8;tc=Nn('ShaderNodeTexCoord');L_(tc.outputs['Object'],nz.inputs['Vector']);ra=Nn('ShaderNodeValToRGB');ra.color_ramp.elements[0].position=.42;ra.color_ramp.elements[0].color=(.10,.045,.02,1);ra.color_ramp.elements[1].position=.56;ra.color_ramp.elements[1].color=(.42,.42,.43,1);L_(nz.outputs[0],ra.inputs[0]);L_(ra.outputs[0],pb.inputs['Base Color']);rr=Nn('ShaderNodeMapRange');rr.inputs[1].default_value=.35;rr.inputs[2].default_value=.65;rr.inputs[3].default_value=.7;rr.inputs[4].default_value=.24;L_(nz.outputs[0],rr.inputs[0]);L_(rr.outputs[0],pb.inputs['Roughness']);bp=Nn('ShaderNodeBump');bp.inputs['Strength'].default_value=.5;bp.inputs['Distance'].default_value=.0006;L_(nz.outputs[0],bp.inputs['Height']);L_(bp.outputs[0],pb.inputs['Normal']);ou=Nn('ShaderNodeOutputMaterial');L_(pb.outputs[0],ou.inputs[0])
HP=link(D.objects.new('HOOK',None));HP.parent=ROOT
P=[];rad=[];rb=.021
for i in range(29): a=math.pi*(1-.06+1.06*i/28);P.append((rb*math.cos(a)+rb,0,rb*math.sin(a)));rad.append(.0036*min(1,.06+i/15))
for i in range(1,36): P.append((2*rb+.05*(i/35)**2,.004*math.sin(i*.2),i*.016));rad.append(.0036)
hook=tube(P,rad,hk,'HOOKROD',HP,20)
w0=.524;Bx,Bz=0,.289
def pry(s,deg,slide):
    a=math.radians(deg);BR.rotation_euler.y=-a;BR.location=(-.264+.264*math.cos(a)-slide,0,.289+.264*math.sin(a))
    BR.keyframe_insert('location',frame=1+s*FPS);BR.keyframe_insert('rotation_euler',frame=1+s*FPS);return w0*math.sin(a)
def hookk(s,x,y,z,ry=0,rz=0,rx=0): HP.location=(x,y,z);HP.rotation_euler=(rx,ry,rz);HP.keyframe_insert('location',frame=1+s*FPS);HP.keyframe_insert('rotation_euler',frame=1+s*FPS)
bx,by=BITE;bx=EDGE-.0035;dg=math.radians
hookk(10.6,bx-.10,by-.05,.60,dg(-60),.45);hookk(11.0,bx-.022,by-.012,.350,dg(-84),.25,.08);hookk(11.2,bx-.014,by+.004,.3045,dg(-80),.12);hookk(11.36,bx-.007,by+.002,.3052,dg(-78),.05);hookk(11.5,bx,by,.2835,dg(-72),0);hookk(11.58,bx,by,.2845,dg(-73),0)
for s,d,sl,ry,dz in((11.5,0,0,-72,0),(11.58,.12,.0004,-73,.001),(11.8,.05,0,-72,0),(12.40,.10,0,-70,-.001),(12.5,.22,.0006,-67,-.003),(12.66,1.15,.006,-54,-.0085),(12.78,.95,.0055,-56,-.0085),(12.95,1.4,.009,-49,-.011),(13.5,1.8,.0115,-43,-.013),(13.62,1.72,.0113,-44,-.013),(14.3,2.15,.014,-38,-.0145),(15.1,2.45,.0155,-34,-.0155)):
    up=pry(s,d,sl);hookk(s,bx-sl*1.35,by+.0008*math.sin(s*9),.2835+dz+up*.8,dg(ry))
hide([hook],True);vis([hook],1,False);vis([hook],F(10.6),True)

gr=D.meshes.new('grain');gr.from_pydata([(-1,-.5,0),(1,-.4,.3),(.8,.5,.1),(-.9,.4,.5)],[],[(0,1,2,3)]);gr.materials.append(sd)
for i in range(110):
    o=link(D.objects.new('grain',gr),'GRAIN17');s=R.uniform(.0003,.0010);o.scale=(s*1.4,s,s);p=Vector((EDGE-R.uniform(.003,.05),by+R.gauss(0,.07),.300));o.location=W(*p);f=F(12.5+R.choice((0,0,.02,.45,1.0))+R.uniform(0,.12));vis([o],1,False);vis([o],f,True);vv_=Vector((R.gauss(.03,.10),R.gauss(.02,.10),R.uniform(.25,.95)))
    for q_ in range(0,16):
        T_=q_/FPS;o.location=W(p.x+vv_.x*T_,p.y+vv_.y*T_,max(.2,p.z+vv_.z*T_-4.9*T_*T_));o.rotation_euler=(q_*R.random(),q_*.6,q_*.3);o.keyframe_insert('location',frame=f+q_);o.keyframe_insert('rotation_euler',frame=f+q_)
    vis([o],f+15,False)

spot(W(.02,1.95,1.0),W(.16,.1,.30),44,34,(1,.86,.66),'rake',.7,.03)
k=area(W(1.3,-.6,1.6),W(0,0,.3),.5,3,(.78,.88,1),'side')
for li,ks in((D.lights['rake'],((0,1),(6,1),(8.5,.35),(12,.22))),(D.lights['side'],((0,1),(6,.8),(9,.45),(12,.35)))):
    e0=li.energy
    for s,a in ks: li.energy=e0*a;li.keyframe_insert('energy',frame=F(s))

w_=area(W(.2,0,.31),W(-.1,.12,.42),.10,1.5,COOL,'wave');w_.visible_camera=False;w_.data.shape='RECTANGLE';w_.data.size=.03;w_.data.size_y=.5
w_.rotation_euler=(Vector((-.62,.05,.55))).to_track_quat('-Z','Y').to_euler()
for a in(1.0,5.9,7.7): w_.location=W(.215-.0*a,min(front(a)-.20,.62)-(.35 if a>7 else 0),.312);w_.keyframe_insert('location',frame=F(a))
for fc in curves(w_):
    for q_ in fc.keyframe_points: q_.interpolation='LINEAR'
pulse(w_.data,'energy',1.5,((0,0),(1.2,0),(1.9,1),(7.4,1),(7.8,0)))

C=lambda t,p,at,fo=None,**k: dict(t=t,p=W(*p),at=W(*at),focus=W(*(fo or at)),**k)
camera([C(0,(.02,-.93,.392),(.15,-.40,.300),(.12,-.60,.30),mm=27,f=6.3,roll=-2),
 C(1.0,(.10,-.88,.378),(.19,-.38,.302),(.22,-.62,.30)),
 C(2.0,(.185,-.76,.372),(.17,-.24,.304),(.22,-.45,.30),roll=-4),
 C(3.4,(.195,-.37,.366),(.15,.20,.306),(.22,-.02,.30),roll=-5),
 C(4.6,(.190,.10,.366),(.13,.64,.308),(.22,.44,.30),roll=-4),
 C(5.6,(.165,.47,.372),(.04,.93,.335),(.13,.82,.32),roll=1),
 C(6.3,(.13,.61,.394),(-.14,.93,.39),(-.10,.80,.36),roll=4),
 C(7.0,(.10,.65,.418),(-.27,.71,.39),(-.18,.66,.34),mm=26,roll=6),
 C(7.7,(.075,.58,.418),(-.27,.29,.345),(-.12,.38,.31),roll=5),
 C(8.3,(.06,.45,.398),(-.09,-.02,.312),(.0,.17,.30),roll=2),
 C(8.8,(.05,.31,.372),(.045,-.24,.302),(.06,.03,.30),mm=30,f=8,roll=0),
 C(10.0,(.13,.13,.358),(.14,-.24,.300),(.16,-.07,.30),mm=35,f=13,roll=-3),
 C(11.1,(.206,.085,.385),(.248,-.12,.300),(.258,-.10,.30),mm=40,f=18,roll=-2),
 C(12.4,(.222,.065,.380),(.257,-.10,.298),(.260,-.10,.30),mm=42),
 C(13.6,(.241,.040,.358),(.260,-.105,.294),(.258,-.10,.30),mm=42,f=18,roll=1),
 C(15.0,(.251,-.010,.330),(.258,-.105,.282),(.256,-.095,.295),mm=36,f=14,roll=3)],hand=.55,seed=5)
SND+=[(10.95,'hook touches lining, slides down'),(11.22,'hook scrapes on wood'),(11.5,'hook bites into the joint (hard click)'),(12.5,'wood groans, first give'),(12.66,'crack: nail lets go, gap opens'),(12.95,'light spills out; second creak'),(13.6,'long slow creak until 15.0'),(6.65,'velvet torn away upward, whoosh until 7.7')]
if os.environ.get('SND17') or os.path.isdir('/opt/s17/work/17-05'):
    for a,b in sorted(SND): print(f'#snd {a:.2f} {b}')
look.lowkey(key=['rake','under','wave'],fill=.55)
look.wear(.7,skip=('S17_','S16_tack'))
T.finish(sc().camera)
