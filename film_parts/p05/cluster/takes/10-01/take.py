
import sys,os;R=os.path.abspath(__file__).split('/cluster/')[0];sys.path.insert(0,R+'/cluster/takes');from lib10 import *
import bmesh,look,time;sys.path.insert(0,R+'/cluster/parts');import air,road,street,duck,carskin;from lib10 import _ip
TT=time.time();FAST=os.environ.get('FAST');TK=lambda n:print('用时',n,round(time.time()-TT),'cpu',round(time.process_time()),flush=True);N=360;begin(N,1.1);L,A,B,VAN=cars(lin_int=True,sprinters=False,van=True,van_in=False)
carskin.apply(lincoln=True,sprinters=False,van=True,snow=.8);TK('车壳')
for n in('停1','停2','停3','停8','停13','停14','停17'):hide_tree(n)
rnd=random.Random(1001);S.frame_set(1)
def child(o,p):o.parent=p;return o

POS=[(1,(-10.15,-56.6,.62)),(34,(-10.45,-58.5,.86)),(68,(-10.95,-60.15,1.08)),(86,(-10.65,-61.05,.98)),(106,(-10.05,-61.95,.70)),(124,(-9.78,-62.2,.58)),(150,(-9.6,-61.9,.54)),(172,(-9.65,-61.0,.54)),(194,(-9.75,-59.0,.54)),
     (250,(-9.95,-53.0,.60)),(264,(-10.1,-51.6,.74)),(280,(-10.25,-50.2,.98)),(304,(-10.3,-48.5,1.24)),(334,(-10.3,-47.2,1.36)),(360,(-10.22,-46.55,1.40))]
CY=lambda f:_ip(POS,f)[1]
def rel(f,x,y,z):p=_ip(POS,f);return(f,(p[0]+x,p[1]+y,z))
def az(f,deg,z,d=6.):a=rad(deg);return rel(f,d*math.sin(a),-d*math.cos(a),z)
LOOK=[(1,(-13.2,-62.2,1.50)),(34,(-13.25,-62.45,1.72)),(68,(-13.3,-62.75,1.90)),(86,(-12.8,-63.1,1.45)),(106,(-10.95,-63.34,.24)),(124,(-10.78,-63.45,.24)),az(150,-4,.60),az(170,17,.80),az(194,20,.82),
      az(250,21,.86),az(264,30,.98),az(276,53,1.14),az(286,76,1.30),az(298,88,1.42),az(334,89,1.42),az(360,84.8,1.42)]
LENS=[(1,68),(68,68),(104,56),(122,56),(172,50),(262,50),(304,48),(360,50)]
FOC=[(1,6.4),(34,4.9),(68,3.5),(86,3.0),(106,1.85),(124,1.75),(150,5.),(170,9.),(250,8.5),(264,7.),(276,6.),(288,4.9),(300,4.55),(360,4.32)]
c=cam(POS,LOOK,LENS,shake=.28,focus=FOC,fstop=2.8,seed=4)
c.data.dof.aperture_ratio=1.33
for f in range(0,N+2,2):z_=_ip(FOC,f);c.data.dof.aperture_fstop=max(1.4,min(8,.38*_ip(LENS,f)**2/(50*z_)));c.data.dof.keyframe_insert('aperture_fstop',frame=f)
ease(c.data,'LINEAR')

def puff(n,col_=(.8,.8,.82),emit=.12,scale=3.,rise=.5,dens=1.,edge='ball',contrast=(.42,.72)):
    m=D.materials.new(n);m.use_nodes=True;t=m.node_tree;X=t.nodes;K=t.links.new;X.clear();o=X.new('ShaderNodeOutputMaterial');mx=X.new('ShaderNodeMixShader');tr=X.new('ShaderNodeBsdfTransparent');ad=X.new('ShaderNodeAddShader');di=X.new('ShaderNodeBsdfDiffuse');tl=X.new('ShaderNodeBsdfTranslucent');em=X.new('ShaderNodeEmission');a2=X.new('ShaderNodeAddShader')
    for q in(di,tl):q.inputs[0].default_value=(*[v*.5 for v in col_],1)
    em.inputs[0].default_value=(*col_,1);em.inputs[1].default_value=emit;K(di.outputs[0],ad.inputs[0]);K(tl.outputs[0],ad.inputs[1]);K(ad.outputs[0],a2.inputs[0]);K(em.outputs[0],a2.inputs[1])
    uv=X.new('ShaderNodeUVMap');ge=X.new('ShaderNodeTexCoord');nz=X.new('ShaderNodeTexNoise');nz.noise_dimensions='4D';nz.inputs['Scale'].default_value=scale;nz.inputs['Detail'].default_value=5;nz.inputs['Distortion'].default_value=.6
    mp=X.new('ShaderNodeMapping');K(ge.outputs['Object'],mp.inputs[0]);K(mp.outputs[0],nz.inputs['Vector'])
    for f in(0,N+1):
        mp.inputs[1].default_value=(0,-rise*f/30,0);mp.inputs[1].keyframe_insert('default_value',frame=f);nz.inputs['W'].default_value=f/30*.35;nz.inputs['W'].keyframe_insert('default_value',frame=f)
    ease(t,'LINEAR')
    r=X.new('ShaderNodeMapRange');K(nz.outputs[0],r.inputs[0]);r.inputs[1].default_value,r.inputs[2].default_value=contrast
    s=X.new('ShaderNodeSeparateXYZ');K(uv.outputs[0],s.inputs[0])
    def M(op,a,b=None):
        q=X.new('ShaderNodeMath');q.operation=op
        for i,v in enumerate((a,b)):
            if v is None:continue
            if isinstance(v,(int,float)):q.inputs[i].default_value=v
            else:K(v,q.inputs[i])
        return q.outputs[0]
    bx=M('MULTIPLY',M('MULTIPLY',s.outputs[0],M('SUBTRACT',1.,s.outputs[0])),4.);by=M('MULTIPLY',M('MULTIPLY',s.outputs[1],M('SUBTRACT',1.,s.outputs[1])),4.)
    if edge=='rise':by=M('MULTIPLY',M('POWER',M('SUBTRACT',1.,s.outputs[1]),1.3),M('MINIMUM',M('MULTIPLY',s.outputs[1],9.),1.))
    fall=M('POWER',M('MULTIPLY',bx,by),1.35 if edge=='ball' else 1.);oi=X.new('ShaderNodeObjectInfo')
    a=M('MINIMUM',M('MULTIPLY',M('MULTIPLY',M('MULTIPLY',r.outputs[0],fall),dens),oi.outputs['Alpha']),.92);K(a,mx.inputs[0]);K(tr.outputs[0],mx.inputs[1]);K(a2.outputs[0],mx.inputs[2]);K(mx.outputs[0],o.inputs[0]);return m
def card(n,w,h,m,loc,rot=(0,0,0),parent=None):
    o=mesh(n,[(-w/2,-h/2,0),(w/2,-h/2,0),(w/2,h/2,0),(-w/2,h/2,0)],[(0,1,2,3)],m);u=o.data.uv_layers.new();[setattr(u.data[i],'uv',q) for i,q in enumerate(((0,0),(1,0),(1,1),(0,1)))]
    o.location=loc;o.rotation_euler=rot;o.parent=parent;o.visible_shadow=False;return o
FX_=Matrix(((0,0,1),(1,0,0),(0,1,0))).to_euler()
FL=Matrix(((0,0,-1),(-1,0,0),(0,1,0))).to_euler()

SX=-63.3
duck.fit('烧腊店.002');duck.window((-13.0,SX,0),(0,0,rad(90)),power=1.);TK('烧腊')
out=puff('门头热气',(1,.9,.76),.10,2.4,.55,.7,'rise',(.45,.8));card('门头汽1',1.7,2.1,out,(-12.72,-61.2,3.3),FX_);card('门头汽2',1.3,1.9,out,(-12.5,-61.0,3.35),(FX_.x,FX_.y,FX_.z-.5))

sh1=light('门头射灯1','SPOT',(-12.3,-57.4,3.3),260,(1,.72,.44),.06,look=(-13.0,-58.8,1.0),spot=80)
nr=light('霓虹红','AREA',(-11.9,-58.4,3.1),46,(1,.10,.08),.8,look=(-12.6,-59,.2));nr.visible_camera=False
K=[(1,46)];f=1
while f<N:f+=rnd.choice((3,4,18,33,47));K.append((f,rnd.choice((46,46,9,38))))
energy(nr,K)

m=mat('白床单',(.60,.60,.585),.75);n1=m.node_tree;b=n1.nodes['Principled BSDF'];tn=n1.nodes.new('ShaderNodeTexNoise');tn.inputs['Scale'].default_value=4;tn.inputs['Detail'].default_value=8;ra=n1.nodes.new('ShaderNodeValToRGB');ra.color_ramp.elements[0].position=.36;ra.color_ramp.elements[0].color=(.055,.047,.038,1);ra.color_ramp.elements[1].position=.60;ra.color_ramp.elements[1].color=(.36,.35,.325,1)
tc=n1.nodes.new('ShaderNodeTexCoord');n1.links.new(tc.outputs['Object'],tn.inputs['Vector']);n1.links.new(tn.outputs[0],ra.inputs[0]);n1.links.new(ra.outputs[0],b.inputs['Base Color'])
NB=n1.nodes.new;at_=NB('ShaderNodeAttribute');at_.attribute_name='uvw';sx_=NB('ShaderNodeSeparateXYZ');n1.links.new(at_.outputs['Vector'],sx_.inputs[0])
def mm(op,a,b_=None):
    q=NB('ShaderNodeMath');q.operation=op
    for k_,v_ in enumerate((a,b_)):
        if v_ is None:continue
        if hasattr(v_,'node'):n1.links.new(v_,q.inputs[k_])
        else:q.inputs[k_].default_value=v_
    return q.outputs[0]
band=lambda x,c_,w_:mm('LESS_THAN',mm('ABSOLUTE',mm('SUBTRACT',x,c_)),w_)
ln_=mm('MAXIMUM',mm('MAXIMUM',band(sx_.outputs[0],.075,.004),band(sx_.outputs[1],.075,.004)),mm('MAXIMUM',band(sx_.outputs[0],.092,.0018),band(sx_.outputs[1],.092,.0018)))
hem=mm('MAXIMUM',band(sx_.outputs[0],.030,.0012),band(sx_.outputs[1],.030,.0012))
mx_=NB('ShaderNodeMix');mx_.data_type='RGBA';n1.links.new(mm('MULTIPLY',ln_,.8),mx_.inputs[0]);n1.links.new(ra.outputs[0],mx_.inputs[6]);mx_.inputs[7].default_value=(.05,.075,.17,1);m2_=NB('ShaderNodeMix');m2_.data_type='RGBA';n1.links.new(mm('MULTIPLY',hem,.55),m2_.inputs[0]);n1.links.new(mx_.outputs[2],m2_.inputs[6]);m2_.inputs[7].default_value=(.10,.09,.08,1);n1.links.new(m2_.outputs[2],b.inputs['Base Color'])
wr_=mm('MULTIPLY',mm('SINE',mm('MULTIPLY',sx_.outputs[0],5200.)),mm('SINE',mm('MULTIPLY',sx_.outputs[1],5200.)));cr=NB('ShaderNodeTexNoise');cr.inputs['Scale'].default_value=38;cr.inputs['Detail'].default_value=6;cr.inputs['Roughness'].default_value=.7;cr.inputs['Distortion'].default_value=1.2;n1.links.new(tc.outputs['Object'],cr.inputs['Vector'])
bp=NB('ShaderNodeBump');bp.inputs['Strength'].default_value=.55;bp.inputs['Distance'].default_value=.004;n1.links.new(mm('ADD',mm('MULTIPLY',wr_,.06),mm('ADD',cr.outputs[0],mm('MULTIPLY',hem,-.5))),bp.inputs['Height']);n1.links.new(bp.outputs[0],b.inputs['Normal']);b.inputs['Sheen Weight'].default_value=.35;b.inputs['Sheen Roughness'].default_value=.4;b.inputs['Subsurface Weight'].default_value=.12;b.inputs['Subsurface Radius'].default_value=(.02,.015,.01)
def grid_z(x0,x1,y0,y1,k=24):return sorted(road_z(x0+(x1-x0)*i/k,y0+(y1-y0)*j/k) for i in range(k+1) for j in range(k+1))
def pool(n,x0,x1,y0,y1,q,seed):
    """render script"""
    G=grid_z(x0,x1,y0,y1);z=G[int(len(G)*q)];m=D.materials.get('化雪水')
    if not m:
        m=mat('化雪水',(.030,.024,.018),.035);t=m.node_tree;b=t.nodes['Principled BSDF'];g_=t.nodes.new('ShaderNodeNewGeometry');n1=t.nodes.new('ShaderNodeTexNoise');n1.inputs['Scale'].default_value=2.2;n1.inputs['Detail'].default_value=7;t.links.new(g_.outputs['Position'],n1.inputs['Vector'])
        r=t.nodes.new('ShaderNodeMapRange');t.links.new(n1.outputs[0],r.inputs[0]);[setattr(r.inputs[i+1],'default_value',v) for i,v in enumerate((.40,.70,.02,.24))];t.links.new(r.outputs[0],b.inputs['Roughness'])
        w=t.nodes.new('ShaderNodeTexNoise');w.noise_dimensions='4D';w.inputs['Scale'].default_value=9;w.inputs['Detail'].default_value=2;t.links.new(g_.outputs['Position'],w.inputs['Vector'])
        for f in(0,N+1):w.inputs['W'].default_value=f/30*.55;w.inputs['W'].keyframe_insert('default_value',frame=f)
        ease(t,'LINEAR');bp=t.nodes.new('ShaderNodeBump');bp.inputs['Strength'].default_value=.10;bp.inputs['Distance'].default_value=.01;t.links.new(w.outputs[0],bp.inputs['Height']);t.links.new(bp.outputs[0],b.inputs['Normal'])
        at=t.nodes.new('ShaderNodeAttribute');at.attribute_name='dep';ar=t.nodes.new('ShaderNodeMapRange');t.links.new(at.outputs['Fac'],ar.inputs[0]);[setattr(ar.inputs[i+1],'default_value',v) for i,v in enumerate((0,.030,.0,.93))];t.links.new(ar.outputs[0],b.inputs['Alpha'])
    st=.06;nx,ny=int((x1-x0)/st),int((y1-y0)/st);v=[];d=[]
    for j in range(ny+1):
        for i in range(nx+1):
            x,y=x0+i*st,y0+j*st;e=min(x-x0,x1-x,y-y0,y1-y)+.35*noise.noise(V((x*1.3,y*1.3,seed)));h=z-max(0,.35-e)*.10;v.append((x,y,h));d.append(h-road_z(x,y))
    w=nx+1;f=[(j*w+i,j*w+i+1,(j+1)*w+i+1,(j+1)*w+i) for j in range(ny) for i in range(nx) if max(d[j*w+i],d[j*w+i+1],d[(j+1)*w+i],d[(j+1)*w+i+1])>0]
    o=mesh(n,v,f,m,True);o.data.attributes.new('dep','FLOAT','POINT').data.foreach_set('value',d);print('POOL',n,round(z,3),[round(G[int(len(G)*k)],3) for k in(.02,.25,.5,.75,.98)],len(f));return z
WZ=pool('水洼1',-12.75,-9.3,-65.2,-61.2,.40,1);pool('水洼2',-12.3,-9.4,-61.2,-56.6,.34,2)
GZ=lambda x,y:max(road_z(x,y),WZ-.004)
O0=V((-10.95,-63.30,0));an=rad(212);U=V((math.cos(an),math.sin(an),0));W_=V((-U.y,U.x,0));n=120;P=[];Q=[]
rg=lambda q:(1-abs(noise.noise(V(q)))*2)**3
for j in range(n):
    for i in range(n):
        u,v=i/(n-1)*1.75,j/(n-1)*1.55;wx=noise.noise(V((u*1.3,v*1.3,5)))*.5;p=O0+U*u*.80+W_*v*.80+V((noise.noise(V((u*2,v*2,1)))*.10,noise.noise(V((u*2,v*2,7)))*.10,0))
        fo=.034*max(0,rg((u*1.5+v*.9+wx,v*2.6-u*1.1,3)))+.007*max(0,rg((u*3.8-v*2.2+wx,v*4.9+u*2,9)))+.022*max(0,1-abs(noise.noise(V(((math.atan2(v+.05,u+.05)+wx*.3)*3.1,.4*math.hypot(u,v),4))))*4.5)**2+.009*noise.noise(V((u*13,v*13,2)));e=min(1,(u+v)*2.2+.12);fo+=sum(.0075*math.exp(-((((q_+.17)%.34)-.17)/.007)**2) for q_ in(u+.013*wx,v+.02*wx));z=GZ(p.x,p.y)+.006+max(0,fo)*e+.05*max(0,u-1.2)
        P.append((p.x-O0.x,p.y-O0.y,z));w=max(0,1-(u*1.2+v*.9)/.75);Q.append((p.x-O0.x+.30*w*U.x,p.y-O0.y+.30*w*U.y,z+.24*w*(1.2-w*.4)))
sheet=mesh('床单角',P,[(j*n+i,j*n+i+1,(j+1)*n+i+1,(j+1)*n+i) for j in range(n-1) for i in range(n-1)],m,True);sheet.location=(O0.x,O0.y,0);so=sheet.modifiers.new('厚','SOLIDIFY');so.thickness=.004
sheet.data.attributes.new('uvw','FLOAT_VECTOR','POINT').data.foreach_set('vector',[q_ for j in range(n) for i in range(n) for q_ in(i/(n-1)*1.75,j/(n-1)*1.55,0)]);sheet.shape_key_add(name='B');sk=sheet.shape_key_add(name='风');[setattr(sk.data[i],'co',q) for i,q in enumerate(Q)]
for f in range(1,300,3):sk.value=max(0,min(1,.10+.10*noise.noise(V((f*.09,2,0)))+.6*math.exp(-((f-166)/13)**2)));sk.keyframe_insert('value',frame=f)
card_m=mat('价签纸',(.50,.36,.20),.75);ink=mat('记号笔',(.02,.02,.025),.5)
def heap(src,L_,seed):
    r1=random.Random(seed)
    for (x,y,dz,rz,k) in L_:
        a=D.objects[src];o=a.copy();col().objects.link(o);o.animation_data_clear();o.parent=None;o.matrix_world=Matrix.Translation((0,0,0));o.rotation_euler=(r1.uniform(-.05,.05),r1.uniform(-.05,.05),rz);sc=a.matrix_world.to_scale();o.scale=[q*k for q in sc];bpy.context.view_layer.update()
        lo=min((o.matrix_world@V(q)).z for q in o.bound_box);o.location=(x,y,road_z(x,y)-lo-.012+dz);o.hide_render=False
heap('plastic_crate_02.012',[(-12.35,-59.15,0,.12,1),(-12.33,-59.13,.25,-.08,1),(-12.38,-59.17,.50,.22,1),(-11.9,-58.35,0,.9,1)],3)
heap('cardboard_box_01.035',[(-12.0,-59.75,0,-.3,1),(-11.35,-56.6,0,1.1,1.1)],4)
heap('trashbag.060',[(-9.55,-57.6,0,.4,.9),(-9.35,-58.2,0,2.1,1.0)],5)
GLY={'$':(.60,[[(.58,.80),(.32,.94),(.05,.76),(.16,.55),(.46,.44),(.58,.24),(.34,.06),(.02,.18)],[(.33,1.14),(.29,-.12)]]),'8':(.56,[[(.50,.84),(.28,1.),(.07,.80),(.26,.54),(.52,.28),(.30,.0),(.04,.22),(.26,.52),(.48,.76),(.40,.95)]]),
 '0':(.56,[[(.32,1.),(.06,.82),(.0,.42),(.16,.02),(.40,.04),(.56,.42),(.48,.86),(.26,1.01)]]),'2':(.56,[[(.03,.76),(.24,1.),(.50,.80),(.38,.46),(.0,.02)],[(.0,.03),(.58,.05)]]),
 '名':(.86,[[(.45,1),(.30,.78),(.05,.55)],[(.32,.84),(.75,.84)],[(.75,.84),(.55,.52),(.08,.18)],[(.36,.68),(.50,.56)],[(.34,.36),(.34,0)],[(.34,.36),(.82,.36)],[(.82,.36),(.80,.0)],[(.34,.05),(.80,.05)]]),
 '錶':(1.16,[[(.25,1),(.02,.66)],[(.25,1),(.50,.70)],[(.14,.66),(.37,.66)],[(.06,.46),(.46,.46)],[(.26,.66),(.26,.04)],[(.11,.34),(.17,.16)],[(.42,.36),(.34,.16)],[(.0,.0),(.50,.06)],[(.62,.88),(1.08,.88)],[(.66,.72),(1.04,.72)],[(.85,1.02),(.85,.55)],[(.56,.54),(1.14,.56)],[(.84,.54),(.72,.32),(.54,.18)],[(.72,.34),(.72,.02)],[(.72,.02),(.88,.14)],[(1.04,.44),(.90,.30)],[(.84,.46),(.94,.22),(1.16,.0)]]),
 '手':(.88,[[(.68,.98),(.40,.90),(.18,.88)],[(.16,.66),(.72,.68)],[(.02,.42),(.88,.46)],[(.46,.90),(.48,.08)],[(.48,.08),(.30,.10)]]),
 '袋':(1.,[[(.24,1),(.02,.72)],[(.15,.82),(.15,.52)],[(.34,.80),(.92,.86)],[(.54,1.0),(.66,.68),(.92,.54)],[(.92,.54),(.96,.68)],[(.76,1.),(.86,.92)],[(.48,.54),(.52,.44)],[(.06,.42),(.94,.44)],[(.48,.42),(.30,.24),(.04,.10)],[(.32,.26),(.32,.0)],[(.32,.0),(.50,.08)],[(.78,.34),(.62,.24)],[(.50,.40),(.66,.16),(.96,.0)]])}
def tag(x,y,rz,txt,seed):
    w,h=.150,.100;z=max(GZ(x+a,y+b_) for a in(-.15,-.07,0,.07,.15) for b_ in(-.1,0,.1))+.022;n0,n1_=15,10;pv=[];fc=[]
    q=lambda i,j:(-w+2*w*i/n0,-h+2*h*j/n1_);r1=random.Random(seed)
    zf=lambda u,v:.012*(u/w)**2+.007*(v/h)*(u/w)+.022*max(0,(u/w+v/h)/2-.62)**2*7+.0025*noise.noise(V((u*20,v*20,seed)))
    for t_ in(0,.0035):pv+=[(q(i,j)[0]+r1.uniform(-.002,.002),q(i,j)[1]+r1.uniform(-.002,.002),zf(*q(i,j))+t_) for j in range(n1_+1) for i in range(n0+1)]
    W=n0+1;B0=W*(n1_+1);fc=[(B0+j*W+i,B0+j*W+i+1,B0+(j+1)*W+i+1,B0+(j+1)*W+i) for j in range(n1_) for i in range(n0)]+[(j*W+i,(j+1)*W+i,(j+1)*W+i+1,j*W+i+1) for j in range(n1_) for i in range(n0)]
    ed=[(i,0) for i in range(n0)]+[(n0,j) for j in range(n1_)]+[(i,n1_) for i in range(n0,0,-1)]+[(0,j) for j in range(n1_,0,-1)];ed=[j*W+i for i,j in ed];fc+=[(ed[k],ed[(k+1)%len(ed)],B0+ed[(k+1)%len(ed)],B0+ed[k]) for k in range(len(ed))]
    o=mesh('价签',pv,fc,card_m,True);o.location=(x,y,z);o.rotation_euler=(rad(4),rad(-2),rz)
    v=[];fc=[]
    for ln,(tx,sz,yy) in enumerate(((txt[0],.074,.042),(txt[1],.080,-.048))):
        wd=sum(GLY[c_][0]+.20 for c_ in tx)-.20;k=min(sz,.250/wd);x_=-wd*k/2+r1.uniform(-.012,.012);tilt=r1.uniform(-.06,.05)
        for c_ in tx:
            gw,ST=GLY[c_];dy=r1.uniform(-.05,.05);sk_=r1.uniform(-.06,.10)
            for st_ in ST:
                Q_=[]
                for a,b_ in zip(st_,st_[1:]):Q_+=[(a[0]+(b_[0]-a[0])*u/6,a[1]+(b_[1]-a[1])*u/6) for u in range(6)]
                Q_.append(st_[-1])
                for _ in range(3):Q_=[Q_[0]]+[((Q_[m_-1][0]+2*Q_[m_][0]+Q_[m_+1][0])/4,(Q_[m_-1][1]+2*Q_[m_][1]+Q_[m_+1][1])/4) for m_ in range(1,len(Q_)-1)]+[Q_[-1]]
                n_=len(Q_);b0=len(v);se=r1.uniform(0,99)
                for m_,(a,b_) in enumerate(Q_):
                    a+=.030*noise.noise(V((m_*.25,se,0)))+sk_*b_;b_+=.030*noise.noise(V((m_*.25,se,5)))+dy
                    p0,p1=Q_[max(0,m_-1)],Q_[min(n_-1,m_+1)];dx_,dy_=p1[0]-p0[0],p1[1]-p0[1];l_=math.hypot(dx_,dy_) or 1;hw_=(.0030 if ln==0 else .0044)*(1+.35*noise.noise(V((m_*.35,se,9))))*(1. if 0<m_<n_-1 else .62)
                    X_,Y_=x_+a*k,yy+(b_-.5)*k
                    for sg in(-1,1):
                        X2,Y2=X_-dy_/l_*hw_*sg,Y_+dx_/l_*hw_*sg;Y2+=tilt*X2;v.append((X2,Y2,zf(X2,Y2)+.0043+.0000008*len(fc)))
                fc+=[(b0+2*m_,b0+2*m_+2,b0+2*m_+3,b0+2*m_+1) for m_ in range(n_-1)]
            x_+=(gw+.20)*k
    g_=mesh('手写',v,fc,ink);g_.parent=o;g_.visible_shadow=False
    for f in range(1,N+1,3):o.rotation_euler=(rad(4)+.02*noise.noise(V((f*.11,seed,0)))+.30*math.exp(-((f-166)/7)**2),rad(-2),rz);o.keyframe_insert('rotation_euler',frame=f)
tag(-10.60,-63.42,math.pi-.52,('名錶','$80'),1);tag(-10.90,-63.12,math.pi-.95,('手袋','$200'),2)
def cloth_z(x,y):
    h_=[q[2] for q in P if abs(q[0]+O0.x-x)<.05 and abs(q[1]+O0.y-y)<.05];return max(h_) if h_ else GZ(x,y)
def bag(x,y,rz,tilt):
    lea=mat('假皮',(.012,.010,.010),.34);lea.node_tree.nodes['Principled BSDF'].inputs['Coat Weight'].default_value=.35;t=lea.node_tree;vo=t.nodes.new('ShaderNodeTexVoronoi');vo.inputs['Scale'].default_value=420;tc_=t.nodes.new('ShaderNodeTexCoord');bp_=t.nodes.new('ShaderNodeBump');bp_.inputs['Strength'].default_value=.25;bp_.inputs['Distance'].default_value=.0006;t.links.new(tc_.outputs['Object'],vo.inputs['Vector']);t.links.new(vo.outputs[0],bp_.inputs['Height']);t.links.new(bp_.outputs[0],t.nodes['Principled BSDF'].inputs['Normal'])
    gold=mat('假金',(.55,.36,.12),.24,1);W2,H2,D2=.128,.082,.036
    def quilt(a,b_):
        u,v_=(a/.034+b_/.034),(a/.034-b_/.034);g=lambda q:abs(((q+.5)%1)-.5)*2;return .0065*(max(0,g(u)*g(v_)))**.42
    def panel(nm,z0,z1,y0,lift,side):
        nx_,nz_=110,int(110*(z1-z0)/(2*W2));v=[];
        for j_ in range(nz_+1):
            for i_ in range(nx_+1):
                a=-W2+2*W2*i_/nx_;b_=z0+(z1-z0)*j_/nz_;ex=max(0,1-(abs(a)/W2)**6)*max(0,1-(abs((b_)/H2))**6) if nm=='body' else max(0,1-(abs(a)/W2)**8)*min(1,(b_-z0)/.006);bul=D2*(.70+.30*math.cos(a/W2*1.3)*math.cos(b_/H2*1.2));sag=.010*math.sin(a*19+1)*(b_/H2+.4)
                v.append((a+.004*math.sin(b_*30),side*(-(bul*ex**.45+quilt(a,b_)*ex+lift)),b_+sag))
        w_=nx_+1;f_=[(j_*w_+i_,j_*w_+i_+1,(j_+1)*w_+i_+1,(j_+1)*w_+i_) for j_ in range(nz_) for i_ in range(nx_)];return mesh('假皮包',v,f_,lea,True)
    r_=D.objects.new('假皮包_根',None);col().objects.link(r_);A_=[panel('body',-H2,H2,0,0,1),panel('body',-H2,H2,0,0,-1),panel('flap',-.012,H2,0,.0045,1)]
    A_[2].modifiers.new('厚','SOLIDIFY').thickness=.003
    A_.append(mesh('包扣',[(sx*.017*q,-D2-.0125-.003*(1-q),-.004+sz*.012*q) for q in(1,.72) for sx,sz in((-1,-1),(1,-1),(1,1),(-1,1))]+[(sx*.017,-D2-.004,-.004+sz*.012) for sx,sz in((-1,-1),(1,-1),(1,1),(-1,1))],[(4,5,6,7)]+[(i_,(i_+1)%4,4+(i_+1)%4,4+i_) for i_ in range(4)]+[(8+i_,8+(i_+1)%4,(i_+1)%4,i_) for i_ in range(4)],gold))
    for o_ in A_:o_.parent=r_
    zb=cloth_z(x,y);r_.location=(x,y,zb+H2*math.cos(tilt)+D2*math.sin(tilt)*.55-.008);r_.rotation_euler=Euler((tilt,rad(7),rz));bpy.context.view_layer.update()
def watch_mesh():
    """render script"""
    st=mat('假钢',(.52,.51,.49),.20,1);go=mat('假金',(.55,.36,.12),.24,1);dl=mat('表盘',(.010,.022,.016),.22);wh=mat('表针',(.75,.72,.62),.3,.6);v=[];f=[];mi=[]
    def lathe(pr,m_,c=(0,0,0),n_=40):
        b0=len(v)
        for q in range(n_):th=6.2832*q/n_;v.extend((c[0]+r_*math.cos(th),c[1]+r_*math.sin(th),c[2]+z_) for r_,z_ in pr)
        k_=len(pr)
        for q in range(n_):
            for j_ in range(k_-1):f.append((b0+q*k_+j_,b0+((q+1)%n_)*k_+j_,b0+((q+1)%n_)*k_+j_+1,b0+q*k_+j_+1));mi.append(m_)
    def box(c,h,m_,R_=None):
        b0=len(v);R_=R_ or Matrix.Identity(3);bv=.0006
        P_=[(sx,sy,sz) for sx in(-1,1) for sy in(-1,1) for sz in(-1,1)]
        for lay in(0,1):
            for q in P_:p_=V((q[0]*(h[0]-(0 if lay else bv)),q[1]*(h[1]-(0 if lay else bv)),q[2]*(h[2]-(bv if lay else 0))));v.append(tuple(V(c)+R_@p_))
        F4=[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6)];
        for q in F4:f.append(tuple(b0+8+a for a in q));mi.append(m_)
        for q in((0,2,6,4),(1,5,7,3)):f.append(tuple(b0+a for a in q));mi.append(m_)
        for a,b_ in((0,2),(2,6),(6,4),(4,0),(1,5),(5,7),(7,3),(3,1)):f.append((b0+a,b0+b_,b0+8+b_,b0+8+a));mi.append(m_)
    lathe([(.0,-.004),(.017,-.004),(.0195,-.002),(.0200,.002),(.0195,.0045),(.0185,.0062),(.0162,.0066),(.0158,.0052)],0);lathe([(.0158,.0052),(.0,.0052)],1)
    for q in range(12):th=6.2832*q/12;box((.0132*math.cos(th),.0132*math.sin(th),.0055),(.0013,.0004 if q%3 else .0008,.0002),2,Matrix.Rotation(th,3,'Z'))
    for th,l_ in((1.1,.0075),(2.7,.0112)):box((l_/2*math.cos(th),l_/2*math.sin(th),.0058),(l_/2,.0005,.0001),2,Matrix.Rotation(th,3,'Z'))
    box((.0212,0,.001),(.0018,.0022,.0022),0)
    for q in range(34):
        th=math.pi/2+.36+(6.2832-.72)*(q+.5)/34;rx,rz_=.031,.026;c=(0,rx*math.cos(th),rz_*math.sin(th)-rz_);tg=V((0,-rx*math.sin(th),rz_*math.cos(th))).normalized();nm=V((1,0,0)).cross(tg);RM=Matrix((V((1,0,0)),tg,nm)).transposed()
        for dx_,wx_ in((-.0066,.0030),(0,.0032),(.0066,.0030)):box((dx_,c[1],c[2]),(wx_,.0023,.0011),3 if dx_==0 else 0,RM)
    o=mesh('假表',v,f,st);[o.data.materials.append(q) for q in(dl,wh,go)];o.data.polygons.foreach_set('material_index',mi);return o
bag(-11.32,-63.66,rad(112),rad(-26))
w0=watch_mesh()
for i,(x,y,ro) in enumerate(((-10.63,-63.62,(math.pi/2,0,.9)),(-10.78,-63.72,(.35,.2,2.2)),(-10.98,-63.52,(math.pi/2,.0,-.5)),(-11.06,-63.40,(-.3,.35,.4)),(-10.50,-63.52,(math.pi/2,0,2.6)))):
    o=w0 if i==0 else w0.copy()
    if i:col().objects.link(o)
    o.rotation_euler=ro;o.location=(0,0,0);bpy.context.view_layer.update();o.location=(x,y,cloth_z(x,y)-min((o.matrix_world@V(q)).z for q in o.bound_box)-.003)

for k,v in(('门_前右',0),('刹车灯',0),('近光',1),('示宽尾灯',1)):prop(L,k,[(1,v)])
LV=[(1,10.),(214,10.),(264,5.5),(315,2.),(360,1.3)];LY={};y=CY(166)
for f in range(-60,N+2):LY[f]=0
LY[166]=y
for f in range(167,N+2):LY[f]=LY[f-1]-_ip(LV,f)/30
for f in range(165,-61,-1):LY[f]=LY[f+1]+_ip(LV,f)/30
GAP=[0,(5,7.2),(5,6.0),(5,6.0),(5,6.0),(5,7.7)]
lag=[0];off=[0]
for t_,d_ in GAP[1:]:lag.append(lag[-1]+t_);off.append(off[-1]+d_)
def CARY(k,f):
    g=f-lag[k];return (LY[g] if g>=-60 else LY[-60]+(-60-g)*.3)+off[k]
def drive(o,x,k,z=CARZ):
    """render script"""
    o=D.objects[o] if isinstance(o,str) else o;o.animation_data_clear();o.rotation_euler=(0,0,0)
    for f in range(0,N+2):
        a_=CARY(k,f+4)-2*CARY(k,f)+CARY(k,f-4) if 6<f<N-6 else 0
        o.location=(x+.05*noise.noise(V((f*.01,k,0))),CARY(k,f),z);o.rotation_euler=(max(-.02,min(.02,a_*.10)),0,0);o.keyframe_insert('location',frame=f);o.keyframe_insert('rotation_euler',frame=f)
    ease(o,'LINEAR');hide_tree(o,False);print('CAR',o.name,'pass',next((f for f in range(1,N) if CARY(k,f)<CY(f)),None),'end',round(CARY(k,N),1));return o
def brakes(o,k,on):
    """render script"""
    for q in [q for q in o.children_recursive if q.name.split('.')[0].endswith('_灯')]:
        q.data=q.data.copy()
        for i,m in enumerate(q.data.materials):
            if m.name.startswith('尾灯'):
                m=m.copy();q.data.materials[i]=m;s_=next(n for n in m.node_tree.nodes if n.type=='EMISSION').inputs['Strength']
                for f,v in on:s_.default_value=3+v*30;s_.keyframe_insert('default_value',frame=f)
                w=[p for p in q.data.polygons if p.material_index==i];b_=[q.data.vertices[j].co for p in w for j in p.vertices];y1=max(v.y for v in b_);z1=sum(v.z for v in b_)/len(b_);xx=max(v.x for v in b_)-.12
    for sx in(-1,1):
        l=light('刹车光','AREA',(sx*xx,y1+.06,z1),1,(1,.03,.012),.22,parent=o);l.rotation_euler=V((0,1,-.25)).to_track_quat('-Z','Y').to_euler();l.visible_camera=False
        energy(l,[(f,1.5+v*26) for f,v in on])
BK=lambda f0:[(1,0),(f0-1,0),(f0+2,1),(f0+34,1),(f0+36,0),(f0+47,0),(f0+49,1),(N,1)]
drive(L,-4.6,0);dist=0
for f in range(1,N+1,3):L['行驶_米']=float(LY[1]-LY[f]);L.keyframe_insert('["行驶_米"]',frame=f)
prop(L,'刹车灯',[(1,0),(213,0),(216,1),(248,1),(250,0),(262,0),(264,1),(N,1)]);pass
FL_=[('出租车',1.08,(-1.5,1.5),221),('对向1',1.15,(-1.45,1.4),226),('前车',1.12,(-1.5,1.5),231),('对向3',1.08,(-1.5,1.5),236),('对向2',1.2,(-2.2,1.6),241)]
for i,(n,hw,wh,bf) in enumerate(FL_):o=drive(n,-4.65+.14*(i%2),i+1);brakes(o,i+1,BK(bf))
def clone(root,name):
    r=D.objects[root];M_={}
    for a in [r,*r.children_recursive]:
        if a.name.startswith('刹车光'):continue
        q=a.copy();col().objects.link(q);q.animation_data_clear();M_[a]=q
    for a,q in M_.items():
        if a is not r:q.parent=M_.get(a.parent);q.matrix_parent_inverse=a.matrix_parent_inverse.copy()
        q.hide_render=False
    M_[r].name=name;return M_[r]
for nm,src,x,y0,sp_ in(('来车1','前车',2.9,-104.,8.2),('来车2','对向1',3.1,-150.,8.8)):
    q=clone(src,nm);q.rotation_euler=(0,0,math.pi)
    for f in(0,N+1):q.location=(x,y0+sp_*(f-142)/30,CARZ);q.keyframe_insert('location',frame=f)
    ease(q,'LINEAR')

RV=[(230,22.5),(250,14.5),(264,8.9),(275,5.6),(286,3.0),(298,1.25),(310,.15),(326,-.80),(344,-1.48),(360,-1.85)];VX=-4.95
VAN.animation_data_clear();VAN.rotation_euler=(0,0,0)
for f in range(0,N+2):
    r_=_ip(RV,f) if f>=230 else 22.5+(230-f)*.40
    VAN.location=(VX+.012*noise.noise(V((f*.05,0,3))),CY(min(f,N))+r_,CARZ+.006*noise.noise(V((f*.16,1,0))));VAN.keyframe_insert('location',frame=f)
ease(VAN,'LINEAR')
em=mat('面包车灯珠',(1,.94,.82),.3,emit=90,ecolor=(1,.92,.78))
for s in(-1,1):
    bm=bmesh.new();bmesh.ops.create_uvsphere(bm,u_segments=16,v_segments=8,radius=.045);me=D.meshes.new('近光');bm.to_mesh(me);bm.free();me.materials.append(em);o=D.objects.new('近光',me);col().objects.link(o);o.parent=VAN;o.location=(s*.66,-2.83,.98);o.scale=(1,.35,1)
    q=light('面包车近光','SPOT',(s*.72,-3.02,.98),420,(1,.92,.78),.05,spot=70,parent=VAN);q.rotation_euler=V((0,-1,-.12)).to_track_quat('-Z','Y').to_euler()

for p,e,cc in(((.42,-1.62,1.62),9.,(1,.62,.25)),((0,-1.6,1.58),6.,(.35,.62,1)),((-.35,-1.6,1.52),4.,(1,.7,.36))):q=light('仪表光','AREA',p,e,cc,.22,look=(p[0]*.95,-.55,1.85),parent=VAN);q.visible_camera=False
def breath():
    """render script"""
    P=[]
    for f in range(245,N+2):
        L_=[];o=V((VX,CY(min(f,N))+_ip(RV,f),CARZ))
        for sd,(x,ph,T_) in enumerate(((-.42,252,56),(.40,272,60))):
            for k in range(3):
                f0=ph+k*T_
                for j in range(7):
                    q=(f-f0-j*3.2)/30
                    if not 0<q<2.3:continue
                    e=(1-math.exp(-2.9*q))/2.9;d=V((.10*math.sin(j+k*2.),-1.,-.30+.05*math.sin(j*2.1))).normalized();h=air._h(j,k,sd)
                    c_=o+V((x,-.92,1.71))+d*e*(1.15+.35*h)+V((.03*math.sin(j*2.3+q*2),.0,.055*q**1.3));r_=.026+.105*q**.72*(.8+.5*h);dn=5.5*(.05/(r_+.02))**1.1*air._sm(q,0,.12)*(1-air._sm(q,.7,2.3))
                    L_.append((c_,r_,r_*1.25,dn,sd*31+k*7+j+.5,q,d))
        P.append(L_)
    air._puffs('车里哈气',list(range(245,N+2)),P,'vol',.02,CARZ+.9,erode=1.7,churn=.8)
breath()

q=light('逆光','SPOT',(.6,-56.5,1.05),1500,(1,.90,.74),.07,look=(-6.0,-46.6,1.3),spot=48);q.visible_camera=False;energy(q,[(1,0),(262,0),(280,1500),(325,1300),(360,900)])
for i,(p_,l_,e_) in enumerate((((3.2,-68.,6.2),(-7.5,-53.5,.6),1500),((1.8,-60.,5.2),(-9.2,-49.5,.4),900))):
    q=light('逆光街%d'%i,'SPOT',p_,e_,(.80,.92,1.),.12,look=l_,spot=62);q.visible_camera=False
q=light('铺子招牌光','AREA',(-12.2,-41.6,3.1),150,(1,.78,.52),1.4,look=(-5.95,-46.2,1.5));q.visible_camera=False;q.visible_glossy=False;energy(q,[(1,6),(288,8),(304,60),(328,150),(360,150)])
q=light('逆光后车','SPOT',(-7.1,-35.5,.85),900,(1,.90,.74),.06,look=(-6.2,-48.,1.5),spot=26);q.visible_camera=False;move(q,[(1,(-6.6,-35.5,.85)),(284,(-6.6,-35.5,.85)),(330,(-8.3,-37.5,.85)),(360,(-8.6,-38.6,.85))]);energy(q,[(1,0),(280,0),(300,900),(360,900)])
q=light('铺子霓虹','AREA',(-8.6,-40.2,2.0),75,(1,.13,.07),1.0,look=(-5.95,-45.6,1.5));q.visible_camera=False;energy(q,[(1,75),(281,75),(283,12),(286,75),(330,75),(332,18),(335,66),(360,75)])

def pole(name='路灯.006'):
    o=D.objects[name];M=o.matrix_world;P=[M@v.co for v in o.data.vertices];P=[p for p in P if p.x<-8.3];low=[p for p in P if p.z<1.6];cx,cy=[(min(p[i] for p in P if p.z>.9 and p.z<9)+max(p[i] for p in P if p.z>.9 and p.z<9))/2 for i in(0,1)]
    cx,cy=-9.0,-52.;zs=sorted({round(p.z,2) for p in P});rad_=lambda z:(lambda a:a[0][1]+(a[1][1]-a[0][1])*(z-a[0][0])/max(1e-6,a[1][0]-a[0][0]))(sorted((min(RR.items(),key=lambda q:(q[0]>z)*99+abs(q[0]-z)),min(RR.items(),key=lambda q:(q[0]<=z)*99+abs(q[0]-z)))))
    RR={}
    for p in P:
        k=round(p.z,2);RR[k]=max(RR.get(k,0),math.hypot(p.x-cx,p.y-cy)) if k<8.5 else RR.get(k,.08)
    print('POLE',cx,cy,zs[:14],[(k,round(v,3)) for k,v in sorted(RR.items())][:12])
    m=D.materials.new('灯柱旧漆');m.use_nodes=True;t=m.node_tree;X=t.nodes;K_=t.links.new;b=X['Principled BSDF'];g_=X.new('ShaderNodeNewGeometry')
    def nz(sc,de,st=(1,1,1),dist=0):
        a=X.new('ShaderNodeMapping');a.inputs['Scale'].default_value=st;K_(g_.outputs['Position'],a.inputs[0]);q=X.new('ShaderNodeTexNoise');q.inputs['Scale'].default_value=sc;q.inputs['Detail'].default_value=de;q.inputs['Roughness'].default_value=.68;q.inputs['Distortion'].default_value=dist;K_(a.outputs[0],q.inputs['Vector']);return q.outputs[0]
    def rng(x,a,b_,c_=0.,d=1.):q=X.new('ShaderNodeMapRange');K_(x,q.inputs[0]);[setattr(q.inputs[i+1],'default_value',v) for i,v in enumerate((a,b_,c_,d))];return q.outputs[0]
    def mix(f,a,c_):
        q=X.new('ShaderNodeMix');q.data_type='RGBA';K_(f,q.inputs[0])
        for i,v in((6,a),(7,c_)):
            if hasattr(v,'node'):K_(v,q.inputs[i])
            else:q.inputs[i].default_value=(*v,1)
        return q.outputs[2]
    A=nz(9,10,(1,1,.7),.5);B_=nz(31,8);C_=nz(3.2,6,(6,6,.35));f1=rng(A,.555,.570);f2=rng(A,.60,.612);ru=rng(B_,.38,.62)
    base=mix(rng(C_,.42,.70),(.105,.115,.11),(.045,.045,.042));rust=mix(ru,(.050,.017,.007),(.17,.060,.018));q=mix(f1,base,(.085,.125,.095));q=mix(f2,q,rust);q=mix(rng(nz(2.6,7,(9,9,.22)),.60,.75,0,.7),q,(.060,.024,.011));K_(q,b.inputs['Base Color'])
    K_(rng(B_,.3,.7,.30,.62),b.inputs['Roughness']);hh=X.new('ShaderNodeMath');hh.operation='ADD';K_(rng(A,.555,.566,1.,.55),hh.inputs[0]);h2=X.new('ShaderNodeMath');h2.operation='MULTIPLY_ADD';K_(B_,h2.inputs[0]);h2.inputs[1].default_value=.35;K_(rng(A,.60,.61,.0,-.5),h2.inputs[2]);K_(h2.outputs[0],hh.inputs[1])
    bp=X.new('ShaderNodeBump');bp.inputs['Strength'].default_value=.9;bp.inputs['Distance'].default_value=.0022;K_(hh.outputs[0],bp.inputs['Height']);K_(bp.outputs[0],b.inputs['Normal'])
    for i in range(len(o.material_slots)):
        if o.material_slots[i].material and o.material_slots[i].material.name.startswith('灯杆灰'):o.data=o.data.copy() if o.data.users>1 else o.data;o.data.materials[i]=m
    def paper(n,c_,ink_,seed):
        m=D.materials.new(n);m.use_nodes=True;t=m.node_tree;b=t.nodes['Principled BSDF'];tc=t.nodes.new('ShaderNodeTexCoord');q=t.nodes.new('ShaderNodeTexNoise');q.inputs['Scale'].default_value=14+seed;q.inputs['Detail'].default_value=9;q.inputs['Roughness'].default_value=.7;t.links.new(tc.outputs['Object'],q.inputs['Vector'])
        r=t.nodes.new('ShaderNodeMapRange');t.links.new(q.outputs[0],r.inputs[0]);r.inputs[1].default_value=.47;r.inputs[2].default_value=.485;t.links.new(r.outputs[0],b.inputs['Alpha']);w=t.nodes.new('ShaderNodeTexNoise');w.inputs['Scale'].default_value=55;w.inputs['Detail'].default_value=3;t.links.new(tc.outputs['Object'],w.inputs['Vector']);x=t.nodes.new('ShaderNodeValToRGB');x.color_ramp.elements[0].position=.46;x.color_ramp.elements[0].color=(*ink_,1);x.color_ramp.elements[1].position=.52;x.color_ramp.elements[1].color=(*c_,1);t.links.new(w.outputs[0],x.inputs[0]);t.links.new(x.outputs[0],b.inputs['Base Color']);b.inputs['Roughness'].default_value=.7;return m
    PP=[paper('贴纸残1',(.34,.32,.27),(.20,.18,.15),1),paper('贴纸残2',(.30,.06,.035),(.16,.03,.02),4),paper('贴纸残3',(.05,.13,.20),(.22,.23,.22),7)];rr=random.Random(6)
    for i in range(16):
        z0=rr.uniform(.72,1.75);h=rr.uniform(.05,.20);a0=rr.uniform(0,6.28);w=rr.uniform(.05,.17);v=[];f=[];n1=10;n2=8;tl=rr.uniform(-.12,.12)
        for j in range(n2+1):
            for k in range(n1+1):
                z=z0+h*j/n2;rd=rad_(z)+.0012+.0004*(i%4)+(.012*max(0,j/n2-.75)*4*max(0,k/n1-.6) if i%3==0 else 0);a=a0+(w*(k/n1-.5)+tl*(z-z0))/rd;v.append((cx+rd*math.cos(a),cy+rd*math.sin(a),z))
        for j in range(n2):
            for k in range(n1):f.append((j*(n1+1)+k,j*(n1+1)+k+1,(j+1)*(n1+1)+k+1,(j+1)*(n1+1)+k))
        q=mesh('贴纸残片',v,f,PP[i%3],True)
    for z in(1.02,1.30,1.315):
        rd=rad_(z)+.003;v=[(cx+(rd+dr)*math.cos(a),cy+(rd+dr)*math.sin(a),z+dz) for a in[6.2832*k/40 for k in range(40)] for dr,dz in((0,-.0035),(.0016,-.003),(.0016,.003),(0,.0035))];f=[(4*k+j,4*((k+1)%40)+j,4*((k+1)%40)+j+1,4*k+j+1) for k in range(40) for j in range(3)];mesh('扎带',v,f,mat('扎带',(.02,.02,.022),.4),True)
pole()

TK('道具');road.apply_street(1.1,manholes=((-4.3,-57.6),));CP_=[(V(_ip(POS,f)),(V(_ip(LOOK,f))-V(_ip(POS,f))).normalized()) for f in(1,60,120,180,240,300,360)];street._campath=lambda:CP_
FAST or street.night(key='duck');TK('街')
if not FAST:street.street_details(-54.5,-45.5,-1,seed=3);TK('街边')
def dim(o,k):
    o.data.energy*=k
    for fc in T._fc(o.data):
        if fc.data_path=='energy':
            for q in fc.keyframe_points:q.co.y*=k;q.handle_left.y*=k;q.handle_right.y*=k
done=set()
for o in list(D.objects):
    if o.type=='LIGHT' and o.data not in done and (o.name.startswith(('门头射灯','霓虹红','铺子','逆光','刹车光','面包车近光','仪表光','L_LIGHT')) or '_光' in o.name):done.add(o.data);dim(o,.45)
S.view_settings.exposure=2.25
for o_ in D.objects:
    if o_.name.startswith('井盖汽'):o_.hide_render=True
air.manhole((-4.3,-66.5,.06),(140,N),kind='lid',mode='card')
air.exhaust(L,(152,257),mode='card',s=.7,life=1.8);[air.exhaust(D.objects[n_],(178+17*i,N),mode='card',seed=i,s=.9,life=1.9) for i,(n_,*_) in enumerate(FL_[:4])]
air.exhaust(D.objects['对向2'],(246,330),offset=(-.75,3.75,.42),mode='vol',s=1.5,seed=7,life=2.6,vox=.07);air.exhaust(VAN,(298,N),mode='vol',s=1.1,seed=9,vox=.06,life=2.2);TK('尾气')
for i,n_ in enumerate(('LINCOLN_ROOT','出租车','对向1','前车','对向3','对向2')):air.splash(D.objects[n_],(140,N),amount=.6,seed=i)
TK('泥水')
if not FAST:air.snow2(c,(1,N),box=[L,VAN,((-16.7,-66,-.2),(-12.95,-60,3.2))],wind=(.55,.3),far=24,amount=.85)
TK("雪")
T.narr('白色林肯后面，隔着五六辆车，一直跟着那辆疏通下水道的面包车。',196,345)
S.view_settings.look='AgX - Medium High Contrast'
FAST or look.wear(.6,skip=('床单','手写','价签','记号笔','化雪','近光','灯珠','车身字'))
def span(root,a,b=None):
    r=D.objects[root] if isinstance(root,str) else root
    for o in [r,*r.children_recursive]:
        if o.hide_render or o.type=='EMPTY':continue
        for f_,h_ in((1,True),(a,False),*(((b,True),) if b else ())):o.hide_render=h_;o.keyframe_insert('hide_render',frame=f_)
span('LINCOLN_ROOT',135)
for i,(n_,*_) in enumerate(FL_):span(n_,150+16*i)
span('VAN_ROOT',262);span('来车1',140);span('来车2',140);TK('做旧')
T.finish(c)
