"""render script"""
import sys,os;HERE=os.path.dirname(os.path.abspath(__file__));sys.path[:0]=[os.path.dirname(HERE),os.path.join(HERE,'..','..','lib')]
import bpy,math,random,bmesh
from mathutils import Vector,Matrix,Euler,noise
import s15kit as K,text3d as T,s15_look as LOOK,s15_dress as DR,s15_props as P_,s15_gap as G,s15_roses as RO,s15_yukonx as YX,s15_hearsex as HX,look as FL
D=bpy.data;rad=math.radians;N=390;S=K.start(N);C=S.collection;R=random.Random(1506);pi=math.pi

for o in [o for o in D.objects if any(c.name=='火花' for c in o.users_collection)]:o.hide_render=o.hide_viewport=True
K.snow_near(1.3)
nz=lambda a,b=0,c=0:noise.noise(Vector((a,b,c)))
SNAP=17
ML,MR=36,43
IN2,J=186,207

def vh(f):
    return K.smooth([(0,1.5),(9,1.9),(13,7),(SNAP,17),(26,17.5),(34,15.5),(44,12.2),(58,11.6),(70,13.5),(84,18),(110,21),(150,22)],f)
YH=[-41.0]
for f in range(1,N+3):YH.append(YH[-1]-vh(f-.5)/30)
yh=lambda f:YH[max(0,int(f))]+(YH[min(N+1,int(f)+1)]-YH[max(0,int(f))])*(f-int(f))
def hpath(f):
    y=yh(f);e=K.ease((-52-y)/3)*K.ease((y+73)/3)
    a=K.ease((-74-y)/14)
    return ((.028*math.sin(f*.55)*e+.05*math.sin(f*.13)*(1-e)*(1-a)+3.6*a*a,y,.007*math.sin(f*1.9)*e),
            (.35*nz(f*.4,3)-(.9 if ML<=f<ML+2 or MR<=f<MR+2 else 0),.7*nz(f*.5,9)*(1+e)+1.6*a*(1-a)*4*.5,.32*math.sin(f*.55+1)*e+17*a*(1-.55*a)))
h=K.hearse();HC=HX.swap(h,salt=.5,wet=.6);K.path(h,N,hpath);K.wheels(h,N,lambda f:-41-yh(f),.38)
def yy(f):return K.smooth([(0,9),(60,-3),(112,-13.5),(150,-32.4),(IN2,-51.3),(194,-55.0),(201,-57.5),(J-2,-58.6),(J,-58.98),(J+3,-59.06),(J+8,-58.96),(400,-58.96)],f)
YK=K.yukon();Y=YX.apply(YK,dirt=.7)
def ypath(f):
    e=1-K.ease((f-160)/24);t=f-J;j=math.exp(-t/6)*math.sin(t*.75) if t>=0 else 0;g=1 if IN2<f<J else 0
    return ((.35*math.sin(f*.085)*e+.012*math.sin(f*2.3)*g,yy(f),.03*max(0,j)),(2.6*max(0,j)+.5*min(0,j)+.25*nz(f*.7,5)*(1 if f<J else 0),.6*nz(f*.6,1)*(1 if f<J else 0),1.6*math.cos(f*.085)*e+(.5*math.sin(f*1.7) if g else (-.7 if f>=J else 0))))
K.path(YK,N,ypath);K.wheels(YK,N,lambda f:9-yy(f),.41)
for a_,f in((0,0),(0,IN2+4),(.18,J-3),(.85,J),(1.08,J+2),(1,J+6),(1,N)):Y.wreck(a_,f)
b=next(o for o in D.objects if o.name.startswith('yukon_ROOT'));sx=b.scale.x
for f,v in((0,1),(IN2-1,1),(IN2+5,.978),(J,.970)):b.scale.x=sx*v;b.keyframe_insert('scale',frame=f)

def camP(f):
    lead=K.smooth([(0,3.6),(10,3.8),(SNAP,4.3),(28,3.5),(46,2.95),(58,3.0)],f)
    rel=Vector((K.smooth([(0,-.5),(20,-.32),(34,.22),(46,-.26),(56,.25),(62,.35)],f),yh(f)-2.37-lead,K.smooth([(0,.62),(24,.50),(38,.72),(48,.95),(58,.62)],f)))
    fre=K.smooth([(58,(.30,-66.4,.62)),(63,(.75,-68.9,.62)),(70,(1.72,-71.6,.72)),(80,(2.1,-73.2,.9)),(96,(1.75,-74.3,1.02)),(112,(1.0,-74.1,1.0)),(130,(.30,-72.0,.92)),(160,(-.12,-68.2,.92)),(188,(.10,-64.9,.80)),(J-1,(.08,-63.75,.74)),(J+5,(.02,-64.65,.86)),(J+16,(-.10,-64.55,.74)),(262,(-.18,-65.1,.70)),(292,(-.10,-66.8,1.22)),(318,(-.16,-68.7,1.72)),(338,(-.34,-70.05,2.02)),(352,(-.47,-70.10,2.06)),(362,PH(0,0,.42)),(376,PH(DOT[0]*.8,DOT[1]*.8,.12)),(384,PH(DOT[0],DOT[1],.017)),(N+1,PH(DOT[0],DOT[1],.0054))],f)
    w=K.ease((f-52)/15);return rel.lerp(fre,w)
PHO=Vector((-.60,-69.55,2.06));PHQ=Euler((rad(-4),0,rad(-4.2)),'XYZ').to_matrix()
DOT=(-.0535,.0255)
def PH(x,z,d):return PHO+PHQ@Vector((x,-d,z))
def ang(v):return Vector((math.atan2(-v.x,v.y),math.asin(max(-1,min(1,v.normalized().z)))))
def hunt(f):
    y=K.smooth([(0,-1.2),(60,-1.0),(72,-.3),(82,2.6),(96,3.6)],f);l,r=hpath(f);return Vector((l[0],l[1]+y,K.smooth([(0,1.0),(30,1.02),(60,.98),(80,1.0),(95,1.3)],f)))
A=[]
for f in range(0,N+2):
    p=camP(f);a=ang(hunt(f)-p)
    if A:
        while a.x<A[-1].x-pi:a.x+=2*pi
        while a.x>A[-1].x+pi:a.x-=2*pi
    if f>102:
        q=Vector(A[102]);tp=2*pi
        g=K.smooth([(100,Vector((q.x-.05,q.y))),(102,Vector((q.x,q.y))),(110,Vector((q.x+.42,.03))),(121,Vector((q.x+(tp-q.x)*.56,.02))),(131,Vector((tp-.30,.02))),(139,Vector((tp-.02,.03))),(145,Vector((tp+.012,.03)))],f)
        w=K.ease((f-135)/14)
        look=K.smooth([(120,(.0,-52,1.25)),(170,(.0,-55,1.35)),(IN2,(0,-57,1.22)),(J,(0,-60.6,1.16)),(228,(0,-60.8,1.18)),(248,(.05,-61.6,.98)),(276,(.05,-61.0,1.15)),(300,(-.02,-61,1.45)),(322,(-.22,-62,1.80)),(340,(-.44,-66,2.05)),(352,PH(0,0,0)),(364,PH(-.012,.004,0)),(376,PH(DOT[0]*.9,DOT[1]*.9,0)),(388,PH(DOT[0],DOT[1],-.02)),(N+1,PH(DOT[0],DOT[1],-.02))],f)
        b2=ang(look-p);b2.x+=tp;a=g.lerp(b2,w)
    A.append(a)
def camT(f):
    a=A[max(0,min(N+1,int(f)))];return camP(f)+Vector((-math.sin(a.x)*math.cos(a.y),math.cos(a.x)*math.cos(a.y),math.sin(a.y)))*3
shk=lambda f:K.smooth([(0,.004),(12,.008),(SNAP,.015),(32,.016),(48,.019),(66,.013),(90,.012),(120,.010),(170,.012),(200,.012),(J+3,.014),(J+22,.008),(260,.005),(330,.0045),(352,.0022),(370,.0007),(384,.00004),(N+1,.00002)],f)
def focus(f):
    c=camP(f);l=Vector(hpath(f)[0]);a=(Vector((l.x,l.y+(-2.1 if f<70 else -2.1+4.6*K.ease((f-70)/16)),.9))-c).length;a_=A[max(0,min(N+1,int(f)))];b=(Vector((.93,yy(f)-(2.20 if f<J else 2.20-.25*K.ease((f-J)/4)),.93))-c).dot(Vector((-math.sin(a_.x)*math.cos(a_.y),math.cos(a_.x)*math.cos(a_.y),math.sin(a_.y)))) if f>=150 else (yy(f)-2.2-c.y);b=max(1.2,abs(b));e=K.ease((f-326)/20);ph=b*(1-e)+(PHO-c).length*e
    if f>=364:ph=K.smooth([(364,.36),(376,.12),(384,.017),(N+1,.0054)],f)
    w=K.ease((f-104)/30);v=min(a,20)*(1-w)+b*w;return v if f<330 else ph
cam=K.camera(N,camP,camT,mm=lambda f:K.smooth([(0,30),(14,31),(20,26),(46,28),(64,27),(90,32),(130,40),(J,30),(262,33),(330,38),(N,42)],f),
    roll=lambda f:K.smooth([(0,-1),(18,-4),(34,4.5),(46,-4.5),(60,3),(76,-6),(92,-1.5),(114,5),(132,0),(IN2,1.0),(J+1,-1.8),(J+14,.6),(N,0)],f),
    shake=shk,shake_hz=2.6,dof=focus,fstop=4,clip=(.002,2500))
for f in range(364,N+2):cam.data.dof.focus_distance=focus(f)*1.0;cam.data.dof.keyframe_insert('focus_distance',frame=f)
K.linear(cam.data)
for f,v in((0,True),(382,False)):cam.data.dof.use_dof=v;cam.data.dof.keyframe_insert('use_dof',frame=f)
for f,v in((0,2.8),(150,2.8),(182,4.5),(250,4.5),(290,2.4),(330,2.2),(350,2.8),(376,9),(390,16)):cam.data.dof.aperture_fstop=v;cam.data.dof.keyframe_insert('aperture_fstop',frame=f)
for f,v in((0,.5),(150,.5),(182,.24),(232,.24),(262,.5),(372,.5),(382,.08),(N,.08)):S.render.motion_blur_shutter=v;S.render.keyframe_insert('motion_blur_shutter',frame=f)
T.shake_camera(cam,ML,.02,8,1);T.shake_camera(cam,MR,.02,8,2);T.shake_camera(cam,J-1,.065,16,3)

for f,v in((0,1),(58,1),(70,1.05),(84,1.2),(97,1.35),(116,1.2),(140,1.05),(J-2,.9),(J+30,1.05),(300,1.25),(350,1.2),(376,1.0),(N,1)):S.cycles.film_exposure=v;S.cycles.keyframe_insert('film_exposure',frame=f)

for l in D.lights:
    if l.name.startswith('灯_灵车_近光'):
        b=l.energy
        for f,v in((0,.10),(20,.09),(60,.07),(74,.5),(90,1)):K.key(l,'energy',f,b*v)
def fly(o,f0,p0,v0,spin,frames,floor=.05,wall=None,rot0=(0,0,0),bounce=.38,fric=.72,step=1,g=9.8):
    """render script"""
    p=Vector(p0);v=Vector(v0);r=Vector(rot0);w=Vector(spin);o.rotation_mode='XYZ'
    for f in range(f0,f0+frames+1):
        if (f-f0)%step==0 or f==f0+frames:o.location=p;o.rotation_euler=r;o.keyframe_insert('location',frame=f);o.keyframe_insert('rotation_euler',frame=f)
        for _ in range(4):
            dt=1/120;v.z-=g*dt;p=p+v*dt;r=r+w*dt
            if p.z<floor:
                p.z=floor;v.z=abs(v.z)*bounce if abs(v.z)>.5 else 0;v.x*=fric;v.y*=fric;w=w*(.62 if v.z else .8)
            if wall and abs(p.x)>wall:p.x=math.copysign(wall,p.x);v.x*=-.5
    K.linear(o)
def mirror(which,side,f0,seed):
    m=HC.mirror_off(which,f0);M=HC.mirror_at(which,f0);c=M.translation.copy();m.parent=None;v=vh(f0);rr=random.Random(seed);m.scale=M.to_scale()
    fly(m,f0-1,c+Vector((-side*.12,0,0)),(-side*(1.5 if side>0 else 1.15),-v*1.17,2.5 if side>0 else 3.0),(rr.uniform(9,15),side*rr.uniform(8,13),rr.uniform(-12,12)),70,.09,.84,rot0=M.to_euler())
    G1=K.mat('碎镜',(.8,.85,.9),.05,1);G2=K.mat('镜壳碎',(.012,.012,.013),.35)
    for i in range(26):
        s=rr.uniform(.008,.035);sm=D.meshes.new('镜渣');sm.from_pydata([(rr.uniform(-s,s),rr.uniform(-s,s),0) for _ in range(3)],[],[(0,1,2)]);sm.materials.append(G1 if i%3 else G2)
        q=D.objects.new('镜渣',sm);C.objects.link(q);fly(q,f0-1,c+Vector((-side*rr.uniform(.1,.25),rr.uniform(-.1,.1),rr.uniform(-.1,.1))),(-side*rr.uniform(.3,3.5),-v*rr.uniform(.75,1.3),rr.uniform(.2,4.2)),[rr.uniform(-25,25) for _ in range(3)],40,.012,.97);K.show([q],f0,f0+42)
mirror('L',1,ML,1);mirror('R',-1,MR,2)
HC.scrape([(28,0),(62,1)],('L','R'),z=(.55,.98));HC.lamp('brake',0,1);HC.lamp('brake',0,90);HC.lamp('brake',1,92);HC.lamp('brake',.15,112)

TL=46;P0=[];V0=[]
def gap(y,s):return (-66.1<y<-53.9) if s>0 else (-65.5<y<-53.2)
def spray(f,p,s,v,n,big=1,nose=None):
    m=max(1,int(n*2.6));k=0
    while k<m:
        j=R.randint(5,18);q0=Vector(p)+Vector((0,R.uniform(-.30,.30),R.uniform(-.10,.10)));b=Vector((-s*abs(R.gauss(.12,.42))*big,-v*R.uniform(.45,1.12),R.gauss(1.6,1.5)*big));sp=R.uniform(.10,.30)
        for _ in range(min(j,m-k)):
            g=R.uniform(.55,1.25);P0.append((f+R.random(),q0+Vector((0,R.uniform(-.03,.03),R.uniform(-.015,.015))),b*g+Vector((R.gauss(0,sp*1.3),R.gauss(0,sp*3),R.gauss(0,sp*3))),R.choice((4,6,8,11,15,20,28,38))))
        k+=j
for f in range(24,76):
    (x,y,z),_=hpath(f);v=vh(f)
    for s in(1,-1):
        st=.55+.45*nz(f*.6,s*7)+.45*(math.sin(f*.55)*s>0)
        for ry,zz,n in((-1.95,.80,34),(-1.2,.95,26),(-.3,1.0,18),(1.2,.95,8),(2.9,.90,9)):
            if gap(y+ry,s):spray(f,(s*.975,y+ry,zz),s,v,int(n*max(.25,st)*1.35))
for s,f in((1,ML),(-1,MR)):spray(f,(s*.96,yh(f)-.6,1.18),s,vh(f),150,1.5)
for f in range(IN2-1,J+2):
    v=max(1,(yy(f)-yy(f+1))*30)
    for s in(1,-1):
        for ry,zz,n in((-2.2,.75,9),(-1.7,.95,8),(-.3,.95,5)):
            if gap(yy(f)+ry,s):spray(f,(s*.96,yy(f)+ry-.2,zz),s,v,int(n*(1.5 if f>J-3 else 1)),1.15)
spray(J,(.93,yy(J)-2.15,.9),1,8,110,1.5);spray(J,(-.93,yy(J)-2.15,.9),-1,8,110,1.5)
def build_sparks():
    pts=[];rel=[];vs=[];fs=[];idx=[];off=[];tail=[];birth=[];life=[]
    CP=[camP(f) for f in range(0,N+3)]
    for i,(t0,p,v,lf) in enumerate(P0):
        p=p.copy();v=v.copy();g=[]
        for k in range(TL):
            fc=min(N,int(t0+k));vc=(CP[fc+1]-CP[fc])
            if (p-CP[fc]).length<.95 or (abs(p.x)<.55 and IN2-2<t0<J-1):lf=min(lf,max(1,k-1))
            pts.append(tuple(p));rel.append(tuple(v/30-vc))
            for _ in range(2):
                dt=1/60;v.z-=9.8*dt;v*=.988;p=p+v*dt
                if p.z<.05 :
                    lf=min(lf,k+R.randint(3,7)) if v.z<0 and lf>k else lf
                    p.z=.05;v.z=abs(v.z)*R.uniform(.25,.55);v.x=v.x*.7+R.gauss(0,.35);v.y*=.7
                if abs(p.x)>.985 and gap(p.y,1 if p.x>0 else -1):p.x=math.copysign(.985,p.x);v.x*=-.28
        r=R.choice((.00035,.0004,.00045,.0006,.0008));tl=.04+.42*R.random()**2.2;n=len(vs)
        for t in(0,1):
            for a in range(3):vs.append((0,0,0));idx.append(i);tail.append(t*tl);off.append((r*math.cos(a*2.094)*(1-.6*t),0,r*math.sin(a*2.094)*(1-.6*t)));birth.append(t0);life.append(float(lf))
        fs+=[(n,n+1,n+4,n+3),(n+1,n+2,n+5,n+4),(n+2,n,n+3,n+5),(n,n+2,n+1),(n+3,n+4,n+5)]
    tm=D.meshes.new('火花轨');tm.from_pydata(pts,[],[]);a=tm.attributes.new('rel','FLOAT_VECTOR','POINT');a.data.foreach_set('vector',[c for v in rel for c in v]);to=D.objects.new('火花轨',tm);C.objects.link(to);to.hide_render=True
    me=D.meshes.new('火花件');me.from_pydata(vs,[],fs)
    for nme,ty,data in(('idx','INT',idx),('tail','FLOAT',tail),('birth','FLOAT',birth),('life','FLOAT',life)):me.attributes.new(nme,ty,'POINT').data.foreach_set('value',data)
    me.attributes.new('off','FLOAT_VECTOR','POINT').data.foreach_set('vector',[c for v in off for c in v])
    m=D.materials.new('火花_06');m.use_nodes=True;nt=m.node_tree;nt.nodes.clear();n=nt.nodes.new;L=nt.links.new
    at=n('ShaderNodeAttribute');at.attribute_name='heat';rp=n('ShaderNodeValToRGB');e=rp.color_ramp.elements;e[0].position=0;e[0].color=(.75,.025,.002,1);e[1].position=1;e[1].color=(1,.86,.55,1);x=e.new(.40);x.color=(1,.17,.018,1);x=e.new(.80);x.color=(1,.50,.12,1)
    pw=n('ShaderNodeMapRange');pw.inputs[3].default_value=2;pw.inputs[4].default_value=260;em=n('ShaderNodeEmission');o=n('ShaderNodeOutputMaterial');L(at.outputs['Fac'],rp.inputs[0]);L(at.outputs['Fac'],pw.inputs[0]);L(rp.outputs[0],em.inputs[0]);L(pw.outputs[0],em.inputs[1]);L(em.outputs[0],o.inputs[0]);me.materials.append(m)
    try:m.cycles.emission_sampling='NONE'
    except Exception:pass
    ob=D.objects.new('火花_06',me);C.objects.link(ob);g=D.node_groups.new('火花_06','GeometryNodeTree');g.interface.new_socket('Geometry',in_out='INPUT',socket_type='NodeSocketGeometry');g.interface.new_socket('Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
    n=g.nodes.new;L=g.links.new;gi=n('NodeGroupInput');go=n('NodeGroupOutput');oi=n('GeometryNodeObjectInfo');oi.inputs[0].default_value=to;st=n('GeometryNodeInputSceneTime')
    def at(nm,ty):q=n('GeometryNodeInputNamedAttribute');q.data_type=ty;q.inputs[0].default_value=nm;return q.outputs[0]
    def ma(op,*a):
        q=n('ShaderNodeMath');q.operation=op
        for k,z in enumerate(a):
            if isinstance(z,(int,float)):q.inputs[k].default_value=z
            else:L(z,q.inputs[k])
        return q.outputs[0]
    def vm(op,a,b=None,sc=None):
        q=n('ShaderNodeVectorMath');q.operation=op;L(a,q.inputs[0])
        if b is not None:L(b,q.inputs[1])
        if sc is not None:L(sc,q.inputs['Scale'])
        return q.outputs[0]
    age=ma('SUBTRACT',st.outputs['Frame'],at('birth','FLOAT'));lf=at('life','FLOAT');ac=ma('MINIMUM',ma('MAXIMUM',age,0),TL-1.01);fl=ma('FLOOR',ac);fr=ma('SUBTRACT',ac,fl);i0=ma('ADD',ma('MULTIPLY',at('idx','INT'),TL),fl);i1=ma('ADD',i0,1)
    def samp(field):
        o=[]
        for ix in(i0,i1):
            q=n('GeometryNodeSampleIndex');q.data_type='FLOAT_VECTOR';q.domain='POINT';L(oi.outputs['Geometry'],q.inputs[0]);L(field,[s for s in q.inputs if s.name=='Value' and s.enabled][0] if any(s.name=='Value' and s.enabled for s in q.inputs) else q.inputs[1]);L(ix,q.inputs['Index']);o.append(q.outputs[0])
        mx=n('ShaderNodeMix');mx.data_type='VECTOR';ins=[s for s in mx.inputs if s.enabled];L(fr,ins[0]);L(o[0],ins[1]);L(o[1],ins[2]);return [s for s in mx.outputs if s.enabled][0]
    pp=samp(n('GeometryNodeInputPosition').outputs[0]);rl=samp(at('rel','FLOAT_VECTOR'))
    al=ma('MULTIPLY',ma('GREATER_THAN',age,0),ma('LESS_THAN',age,lf));heat=ma('MAXIMUM',ma('SUBTRACT',1,ma('DIVIDE',age,lf)),0)
    pos=vm('ADD',vm('SUBTRACT',pp,vm('SCALE',rl,sc=ma('MULTIPLY',at('tail','FLOAT'),al))),vm('SCALE',at('off','FLOAT_VECTOR'),sc=al))
    dn=n('ShaderNodeCombineXYZ');dn.inputs[2].default_value=-9;L(ma('SUBTRACT',al,1),dn.inputs[0]);far=vm('SCALE',dn.outputs[0],sc=ma('MULTIPLY',ma('SUBTRACT',1,al),1))
    sp=n('GeometryNodeSetPosition');L(gi.outputs[0],sp.inputs['Geometry']);L(vm('ADD',pos,far),sp.inputs['Position']);sa=n('GeometryNodeStoreNamedAttribute');sa.data_type='FLOAT';sa.domain='POINT';L(sp.outputs[0],sa.inputs[0]);sa.inputs['Name'].default_value='heat';L(heat,[s for s in sa.inputs if s.name=='Value' and s.enabled][0]);L(sa.outputs[0],go.inputs[0])
    md=ob.modifiers.new('g','NODES');md.node_group=g;ob.visible_shadow=False;return ob
SPK=build_sparks();print('火花',len(P0));K.show([SPK],24,262)
def env(f,par):
    if par is h:
        y=yh(f);a=K.ease((-52.0-y)/1.2)*K.ease((y+69.6)/2.0)
    else:a=K.ease((f-IN2)/3)*(1-K.ease((f-J-1)/6))
    return a
def glow(par,ry,z,x,e,sd,f0,f1,size=.09):
    for s in(1,-1):
        l=K.light('火光','POINT',(s*x,ry,z),0,(1,.46,.13),size,parent=par)
        for f in range(f0,f1+1):
            k=env(f,par)*(.75+.75*nz(f*1.37,sd+s*5)+.5*nz(f*.4,sd,s*3)+.3*(math.sin(f*.55)*s>0));k+=1.8*math.exp(-abs(f-(ML if s>0 else MR))*.6) if par is h else 0
            l.data.energy=max(0,e*k);l.data.keyframe_insert('energy',frame=f)
        K.linear(l.data)
glow(h,-2.5,.98,.76,11,3,24,80);glow(h,-.75,1.30,.90,13,11,24,80);glow(h,1.6,1.30,.88,16,23,24,80);glow(YK,-2.12,.80,1.0,9,31,184,214,.05);glow(YK,-1.2,1.35,.97,7,41,184,214,.05)

r0=D.objects['冷藏车_右'];cb=D.collections.new('牵引车头')
for n in('牵引车_白B','牵引车_附件_白B'):cb.objects.link(D.objects[n])
tr=D.objects.new('牵引车_右头',None);C.objects.link(tr);tr.instance_type='COLLECTION';tr.instance_collection=cb;tr.location=r0.location

for x,y,a,n in((13.5,-70,.12,'冷藏车_白A'),(17.4,-70.6,.10,'冷藏车_线C')):
    o=D.objects.new('等货车',None);C.objects.link(o);o.instance_type='COLLECTION';o.instance_collection=D.collections[n];o.location=(x,y,0);o.rotation_euler.z=pi+a
K.light('等货车灯','SPOT',(8.6,-79,7.2),2600,(1,.62,.28),.12,rot=(38,0,-52),spot_size=rad(95),spot_blend=.6)

def glowmat(name,col,st):
    m=D.materials.new(name);m.use_nodes=True;nt=m.node_tree;nt.nodes.clear();n=nt.nodes.new;e=n('ShaderNodeEmission');e.inputs[0].default_value=(*col,1);o=n('ShaderNodeOutputMaterial');oi=n('ShaderNodeObjectInfo');sp=n('ShaderNodeSeparateColor');mu=n('ShaderNodeMath');mu.operation='MULTIPLY';mu.inputs[1].default_value=st
    L=nt.links.new;L(oi.outputs['Color'],sp.inputs[0]);L(sp.outputs[0],mu.inputs[0]);L(mu.outputs[0],e.inputs[1]);L(e.outputs[0],o.inputs[0]);return m

for o in D.objects:
    if o.type=='LIGHT' and o.name.startswith('灯_育空') and '尾' not in o.name:
        l=o.data;b=l.energy;right=o.location.x<0
        for f,v in((0,.16),(150,.12),(IN2-6,.03),(IN2,.012),(J-1,.007)):K.key(l,'energy',f,b*v)
        for f,v in(((J,0),) if not right else ((J,.0),(J+2,.010),(J+4,.001),(J+6,.009),(J+40,.008),(J+41,.001),(J+43,.007),(N,.005))):K.key(l,'energy',f,b*v,'CONSTANT')
for o in D.collections['育空_气囊'].objects:
    sc=o.scale.copy()
    for f,v in((J,.02),(J+2,.75),(J+4,1.08),(J+9,1),(J+90,.82),(N,.78)):o.scale=sc*v;o.keyframe_insert('scale',frame=f)
    K.show([o],J,None)
vm=D.objects['育空_白汽'];K.show([vm],J+2,None);g=D.materials['育空_白汽'].node_tree;m12=g.nodes['Math.012'].inputs[1]
for f,v in((J+2,0),(J+7,16),(J+24,11),(260,8),(N,5)):m12.default_value=v;m12.keyframe_insert('default_value',frame=f)
sl=K.light('汽里的光','AREA',(.35,1.9,3.3),0,(1,.52,.20),(.7,.5),rot=(-62,0,0),parent=YK,spread=rad(75))
for f,v in((0,0),(150,0),(J,40),(240,85),(N,85)):K.key(sl.data,'energy',f,v)
for n,s in(('L',1),('R',-1)):
    o=D.objects['育空_后视镜_'+n];f0=IN2+(6 if s>0 else 9);K.show([o],None,f0);me=o.data.copy();c=sum((v.co for v in me.vertices),Vector())/len(me.vertices)
    for v in me.vertices:v.co-=c
    q=D.objects.new('育镜_'+n,me);C.objects.link(q);fly(q,f0-1,Vector((c.x*.86,yy(f0)+c.y,c.z)),(-s*1.0,-14,2.0),(13,s*9,6),60,.1,.84);K.show([q],f0,300)

RO.use()
BODY=D.objects['育空_车身'];hood=RO.scatter_on_surface([BODY],7,seed=6,parent=YK,region=(-.70,.70,-2.30,-1.45),smashed=.55,spacing=.13,stem=.14,scale=(.75,1.5));glass=RO.scatter_on_surface([BODY],20,seed=9,parent=YK,region=(-.72,.72,-1.42,-.66),smashed=.6,spacing=.085,stem=.12,scale=(.8,1.45))
print('花 机盖',len(hood),'风挡',len(glass));S.frame_set(1)
RO.tremble(glass,(90,J),wind=14)
for i,o in enumerate(hood):
    rr=random.Random(500+i);p=o.location.copy();ro=(o.rotation_quaternion.to_euler() if o.rotation_mode=='QUATERNION' else o.rotation_euler.copy());K.show([o],None,J)
    q=RO.rose(i,'飞花',stem=.14);q.scale=o.scale;fly(q,J-1,Vector((p.x,p.y+yy(J),p.z+.05)),(rr.uniform(-1.3,1.3),-abs(rr.gauss(3.6,2.0)),rr.uniform(.8,3.6)),[rr.uniform(-9,9) for _ in range(3)],56,.05,.9,rot0=ro,bounce=.2,fric=.5);K.show([q],J,None)
def curled(k):
    rr=random.Random(66+k);cup=rr.uniform(.35,1.);roll=rr.uniform(.5,1.7);tw=rr.uniform(-.5,.5);wd=rr.uniform(.017,.025);ln=rr.uniform(.040,.052);nu,nv=9,11;V=[];F=[]
    for j in range(nv):
        v=j/(nv-1);w=wd*(math.sin(pi*min(1,v*.80+.10))**.62)*(1-.16*max(0,v-.85)/.15);a=-.5+v*(.7+roll*max(0,v-.45));y=ln*(v-.5-.10*roll*max(0,v-.6));zz=.012*cup*(v-.4)**2*4-.016*roll*max(0,v-.62)**1.5*4
        for i in range(nu):
            u=i/(nu-1)*2-1;e=abs(u)**3;V.append((u*w*(1-.12*cup*u*u)+tw*.006*(v-.5),y+.002*nz(u*2,v*3,k),zz+cup*.011*u*u-roll*.006*e*v+tw*u*(v-.5)*.016+.0022*nz(u*5,v*6,k+9)*(.3+abs(u)+v)))
        if j:F+=[((j-1)*nu+i,(j-1)*nu+i+1,j*nu+i+1,j*nu+i) for i in range(nu-1)]
    me=D.meshes.new('卷瓣');me.from_pydata(V,[],F)
    for f in me.polygons:f.use_smooth=True
    me.materials.append(PM);return me
PM=K.petal_mesh().materials[0];PET=[curled(k) for k in range(6)]
def petal(i,p,v,f0,f1,k=1.0,vt=.75,step=2,land=.03):
    rr=random.Random(7000+i);o=D.objects.new('花瓣',PET[i%6]);C.objects.link(o);o.scale=(k,)*3;p=Vector(p);v=Vector(v);a=[rr.uniform(0,6.28) for _ in range(3)];w=[rr.uniform(-6,6) for _ in range(3)];ph=rr.uniform(0,6);o.rotation_mode='XYZ'
    for f in range(f0,f1+1):
        if (f-f0)%step==0:o.location=p;o.rotation_euler=a;o.keyframe_insert('location',frame=f);o.keyframe_insert('rotation_euler',frame=f)
        if p.z<=land:p.z=land;o.location=p;o.rotation_euler=(.12,.1,a[2]);o.keyframe_insert('location',frame=f);o.keyframe_insert('rotation_euler',frame=f);break
        t=(f-f0)/30;tgt=Vector((.45*math.sin(t*3.1+ph),.35*math.cos(t*2.3+ph)-.1,-vt*(1+.35*math.sin(t*5+ph))));v+=(tgt-v)*(.12 if t<.5 else .10);p=p+v/30
        if abs(p.x)>.95:p.x=math.copysign(.95,p.x);v.x*=-.4
        a=[a[j]+w[j]/30*(1 if t<.7 else .55) for j in range(3)]
    K.linear(o);K.show([o],f0,None);return o
for i in range(80):
    rr=random.Random(800+i);p=Vector((rr.uniform(-.72,.72),rr.uniform(-2.2,-.8),1.3));petal(i,(p.x,p.y+yy(J),p.z+.06),(rr.gauss(0,2.4),-abs(rr.gauss(5,3.4)),rr.uniform(.5,6.5)),J,min(N,J+130),rr.uniform(.55,1.35))
for i in range(26):
    rr=random.Random(1800+i);f0=66+rr.randint(0,14);petal(900+i,(rr.uniform(-.7,.7),rr.uniform(-66,-55),rr.uniform(.3,2.2)),(rr.gauss(0,.8),-rr.uniform(1,7),rr.uniform(-.5,2)),f0,f0+120,1,.5)
LAST=RO.drop([256],(-.22,-61.45,1.16),(-.10,-.75,.2),floor=.03,seed=7,parent=None,stem=.2,spin=3.,bounce=.08,mu=.4,sink=.008,name='最后一朵')
HERO=petal(5555,(-.20,-64.35,2.35),(.1,0,-.3),244,340,1.15,.62,1)
for i in range(7):
    f0=236+i*17+(i%3)*3;o=D.objects.new('水滴',D.meshes.get('滴') or None) if D.meshes.get('滴') else None
    if o is None:
        bm=bmesh.new();bmesh.ops.create_icosphere(bm,subdivisions=2,radius=.007);me=D.meshes.new('滴');bm.to_mesh(me);bm.free();me.materials.append(K.mat('水',(.75,.85,.9),.03,0,**{'Transmission Weight':.6}));o=D.objects.new('水滴',me)
    C.objects.link(o);x=(-.18,.22,-.18,.05)[i%4]
    for k in range(9):o.location=(x,yy(300)-2.42,.40-.5*9.8*(k/30)**2);o.keyframe_insert('location',frame=f0+k)
    K.linear(o);K.show([o],f0,f0+9)
pud=D.meshes.new('水洼');n=40;pud.from_pydata([(0,0,0)]+[((.34+.12*nz(math.cos(i/n*6.283)*2,math.sin(i/n*6.283)*2))*math.cos(i/n*6.283)*1.5,(.34+.12*nz(math.cos(i/n*6.283)*2,math.sin(i/n*6.283)*2,4))*math.sin(i/n*6.283),0) for i in range(n)],[],[(0,1+i,1+(i+1)%n) for i in range(n)]);pud.materials.append(K.mat('水洼',(.012,.014,.013),.03))
po=D.objects.new('水洼',pud);C.objects.link(po);po.location=(0,-61.5,.062)
for f,v in((J+6,.02),(260,.75),(N,1.05)):po.scale=(v,v,1);po.keyframe_insert('scale',frame=f)
K.show([po],J+6,None)

PR=D.objects.new('手机',None);C.objects.link(PR);PR.location=PHO;PR.rotation_euler=PHQ.to_euler();ph=[]
BK=K.mat('手机壳',(.012,.012,.014),.28,.3);ph.append(K.box('手机身',(.156,.0085,.075),BK,(0,.0048,0),.0035,PR))
def flat(name,pts,m,y=0,par=PR):me=D.meshes.new(name);me.from_pydata([(x,y,z) for x,z in pts],[],[tuple(range(len(pts)))]);me.materials.append(m);o=D.objects.new(name,me);C.objects.link(o);o.parent=par;o.visible_shadow=False;return o
SW,SH_=.074,.034
sc=D.materials.new('手机屏_实时');sc.use_nodes=True;nt=sc.node_tree;nt.nodes.clear();n=nt.nodes.new;L=nt.links.new
tc=n('ShaderNodeTexCoord');sx_=n('ShaderNodeSeparateXYZ');L(tc.outputs['Object'],sx_.inputs[0]);O=PHO+PHQ@Vector((.045,.03,.02));aim=(Vector((0,-61.2,1.22))-O).to_track_quat('-Z','Y').to_matrix();FX=.30/SW*1.0
def vadd(a,b_):q=n('ShaderNodeVectorMath');q.operation='ADD';L(a,q.inputs[0]);L(b_,q.inputs[1]);return q.outputs[0]
def vscl(vec,s):q=n('ShaderNodeVectorMath');q.operation='SCALE';q.inputs[0].default_value=vec;L(s,q.inputs['Scale']);return q.outputs[0]
fw=n('ShaderNodeCombineXYZ')
for i in range(3):fw.inputs[i].default_value=(aim@Vector((0,0,-1)))[i]
di=vadd(vadd(vscl(aim@Vector((FX,0,0)),sx_.outputs[0]),vscl(aim@Vector((0,FX,0)),sx_.outputs[2])),fw.outputs[0]);nr=n('ShaderNodeVectorMath');nr.operation='NORMALIZE';L(di,nr.inputs[0])
rp=n('ShaderNodeBsdfRayPortal');rp.inputs['Color'].default_value=(1,1,1,1);cp=n('ShaderNodeCombineXYZ')
for i in range(3):cp.inputs[i].default_value=O[i]
L(cp.outputs[0],rp.inputs['Position']);L(nr.outputs[0],rp.inputs['Direction']);em=n('ShaderNodeEmission');em.inputs[0].default_value=(.5,.62,.75,1);em.inputs[1].default_value=.035;ad=n('ShaderNodeAddShader');ou=n('ShaderNodeOutputMaterial');L(rp.outputs[0],ad.inputs[0]);L(em.outputs[0],ad.inputs[1]);L(ad.outputs[0],ou.inputs[0])
ph.append(flat('屏',[(-SW,-SH_),(SW,-SH_),(SW,SH_),(-SW,SH_)],sc,-.0002))
UI=glowmat('屏白字',(.9,.95,1),2.2);RD=glowmat('录像红',(1,.004,.003),.85);circ=lambda x,z,r,k=48:[(x+r*math.cos(i/k*6.2832),z+r*math.sin(i/k*6.2832)) for i in range(k)]
def oled():
    m=D.materials.new('录像红_像素');m.use_nodes=True;nt=m.node_tree;nt.nodes.clear();n=nt.nodes.new;L=nt.links.new
    def ma(op,a,b=0.,c=0.):
        q=n('ShaderNodeMath');q.operation=op
        for i,v in enumerate((a,b,c)):
            if hasattr(v,'node'):L(v,q.inputs[i])
            else:q.inputs[i].default_value=v
        return q.outputs[0]
    sp=n('ShaderNodeSeparateXYZ');L(n('ShaderNodeTexCoord').outputs['Object'],sp.inputs[0]);x,z=sp.outputs[0],sp.outputs[2];pt=.00017
    u=ma('SUBTRACT',ma('FRACT',ma('DIVIDE',ma('ADD',x,1.),pt)),.5);w=ma('SUBTRACT',ma('FRACT',ma('DIVIDE',ma('ADD',z,1.),pt)),.5);d=ma('ADD',ma('ABSOLUTE',u),ma('ABSOLUTE',w));px=n('ShaderNodeMapRange');px.interpolation_type='SMOOTHSTEP';L(d,px.inputs[0])
    for i,v in enumerate((.30,.52,1.,.16)):px.inputs[i+1].default_value=v
    dx=ma('SUBTRACT',x,DOT[0]);dz=ma('SUBTRACT',z,DOT[1]);rr=ma('SQRT',ma('ADD',ma('MULTIPLY',dx,dx),ma('MULTIPLY',dz,dz)));fall=ma('SUBTRACT',1.,ma('MULTIPLY',ma('POWER',ma('DIVIDE',rr,.0036),2.6),.86))
    cy=ma('FLOOR',ma('DIVIDE',ma('ADD',z,1.),pt));cx=ma('FLOOR',ma('DIVIDE',ma('ADD',x,1.),pt));cc=n('ShaderNodeCombineXYZ');L(cx,cc.inputs[0]);L(cy,cc.inputs[1]);wn=n('ShaderNodeTexWhiteNoise');L(cc.outputs[0],wn.inputs['Vector']);var=ma('ADD',.86,ma('MULTIPLY',wn.outputs[0],.22))
    oi=n('ShaderNodeObjectInfo');sc=n('ShaderNodeSeparateColor');L(oi.outputs['Color'],sc.inputs[0]);e=n('ShaderNodeEmission');e.inputs[0].default_value=(1,.006,.004,1);L(ma('MULTIPLY',ma('MULTIPLY',ma('MULTIPLY',px.outputs[0],fall),var),ma('MULTIPLY',sc.outputs[0],1.7)),e.inputs[1]);o=n('ShaderNodeOutputMaterial');L(e.outputs[0],o.inputs[0]);return m
def halo(R0):
    m=D.materials.new('录像红_晕');m.use_nodes=True;nt=m.node_tree;nt.nodes.clear();n=nt.nodes.new;L=nt.links.new;a=n('ShaderNodeAttribute');a.attribute_name='w';oi=n('ShaderNodeObjectInfo');sc=n('ShaderNodeSeparateColor');L(oi.outputs['Color'],sc.inputs[0]);q=n('ShaderNodeMath');q.operation='MULTIPLY';L(a.outputs['Fac'],q.inputs[0]);L(sc.outputs[0],q.inputs[1]);e=n('ShaderNodeEmission');e.inputs[0].default_value=(1,.02,.01,1);L(q.outputs[0],e.inputs[1]);t=n('ShaderNodeBsdfTransparent');ad=n('ShaderNodeAddShader');L(e.outputs[0],ad.inputs[0]);L(t.outputs[0],ad.inputs[1]);o=n('ShaderNodeOutputMaterial');L(ad.outputs[0],o.inputs[0])
    vs=[];fs=[];ws=[];k=40;J_=8
    for j in range(J_+1):
        r=.0034+(R0-.0034)*j/J_
        for i in range(k):vs.append((DOT[0]+r*math.cos(i/k*6.2832),-.00095,DOT[1]+r*math.sin(i/k*6.2832)));ws.append(.16*(1-j/J_)**2.2)
        if j:fs+=[((j-1)*k+i,(j-1)*k+(i+1)%k,j*k+(i+1)%k,j*k+i) for i in range(k)]
    me=D.meshes.new('红晕');me.from_pydata(vs,[],fs);me.attributes.new('w','FLOAT','POINT').data.foreach_set('value',ws);me.materials.append(m);o=D.objects.new('红晕',me);C.objects.link(o);o.parent=PR;o.visible_shadow=False;return o
dot=flat('红点',circ(DOT[0],DOT[1],.0036),oled(),-.0009);hal=halo(.0092);ph+=[dot,hal]
for f in range(300,N+2):
    t=(f-318)%26;v=1.0 if t<15 else .06
    if f>=366:v=K.smooth([(366,1),(374,.35),(382,1.15),(N+1,1.0)],f)
    dot.color=(v,1,1,1);dot.keyframe_insert('color',frame=f);hal.color=(v,1,1,1);hal.keyframe_insert('color',frame=f)
def ring(x,z,r0,r1,m,y):
    k=48;me=D.meshes.new('圈');me.from_pydata([(x+r*math.cos(i/k*6.2832),y,z+r*math.sin(i/k*6.2832)) for r in(r0,r1) for i in range(k)],[],[(i,(i+1)%k,k+(i+1)%k,k+i) for i in range(k)]);me.materials.append(m);o=D.objects.new('圈',me);C.objects.link(o);o.parent=PR;o.color=(1,1,1,1);o.visible_shadow=False;return o
ph+=[ring(.0635,0,.0062,.0070,UI,-.0009)];q=flat('停',[(.0608,-.0027),(.0662,-.0027),(.0662,.0027),(.0608,.0027)],RD,-.0009);q.color=(1,1,1,1);ph.append(q)
for a,b_ in((-1,-1),(1,-1),(-1,1),(1,1)):
    for w,hh in((.007,.0004),(.0004,.007)):
        x=a*.050 if a<0 else .050;z=b_*.0185;q=flat('框',[(x-a*0,z),(x-a*w,z),(x-a*w,z-b_*hh),(x,z-b_*hh)],UI,-.0008);q.color=(.5,1,1,1);ph.append(q)
def ptxt(s,x,z,size,m,f0=None,f1=None):
    cu=D.curves.new('屏字','FONT');cu.body=s;cu.font=T.font('NotoSansSC-Bold.otf');cu.size=size;cu.align_x='LEFT';cu.align_y='CENTER';cu.materials.append(m);o=D.objects.new('屏字',cu);C.objects.link(o);o.parent=PR;o.location=(x,-.0009,z);o.rotation_euler=(pi/2,0,0);o.color=(1,1,1,1);o.visible_shadow=False
    if f0 is not None:K.show([o],f0,f1)
    else:ph.append(o)
ptxt('REC',DOT[0]+.0065,DOT[1],.0075,UI)
for i in range(4):ptxt('00:0%d'%(i+1),.034,DOT[1],.0075,UI,280+i*30,310+i*30 if i<3 else None)
GN=K.mat('软管',(.02,.02,.022),.5);cu=D.curves.new('手机架','CURVE');cu.dimensions='3D';cu.bevel_depth=.0065;cu.materials.append(GN);sp=cu.splines.new('BEZIER');sp.bezier_points.add(3)
for bp,co in zip(sp.bezier_points,((-1.22,-69.35,1.74),(-1.02,-69.36,1.72),(-.70,-69.42,1.86),(-.612,-69.52,2.03))):bp.co=co;bp.handle_left_type=bp.handle_right_type='AUTO'
o=D.objects.new('手机架',cu);C.objects.link(o);ph.append(o);ph.append(K.box('夹',(.05,.022,.085),GN,(-.0,.017,-.004),.004,PR))
K.show([o for o in ph],236,None);
pl=K.light('手机屏光','AREA',(0,-.03,0),.12,(.75,.88,1),(.14,.06),rot=(-90,0,0),parent=PR);K.show([pl],300,None)

fl=K.light('卸货口反光','AREA',(0,-78,3.0),0,(.92,1,.97),(5,2.4),rot=(82,0,0))
for f,v in((0,60),(40,110),(56,340),(66,240),(112,60),(150,34),(IN2,9),(J,6),(240,9),(290,12),(330,30),(N,34)):K.key(fl.data,'energy',f,v)
D.collections['灯_市场漫光'].objects[0].hide_render=False

for o in D.objects:
    if o.type=='LIGHT' and o.name.startswith(('灯_雨棚','灯_卸货口')):
        o.hide_render=True
    if o.name=='路灯.053':o.instance_collection=D.collections['库_路灯钠']
    if o.name in('路灯.052',):o.hide_render=True
for n,v in(('里墙白',0.),('市场灯管',0.),('雨棚灯',0.)):
    m=D.materials.get(n)
    for q in(m.node_tree.nodes if m and m.node_tree else ()):
        i=q.inputs.get('Emission Strength') if q.type=='BSDF_PRINCIPLED' else q.inputs.get('Strength') if q.type=='EMISSION' else None
        if i and not i.links:i.default_value=v
D.collections['灯_市场漫光'].objects[0].data.energy=25
for s_ in(1,-1):
    l=K.light('尾灯照地','SPOT',(s_*.66,3.95,.95),0,(1,.035,.012),.05,rot=(52,0,0),parent=h,spot_size=rad(110),spot_blend=.9)
    for f,v in((0,0),(70,30),(88,260),(124,260),(126,0)):K.key(l.data,'energy',f,v)

def LINES():
    M1=K.mat('刮线_亮',(.40,.40,.41),.36,1);M2=K.mat('刮线_黑边',(.028,.020,.015),.85)
    def vis(m,hot):
        nt=m.node_tree;n=nt.nodes.new;L=nt.links.new;b=next(q for q in nt.nodes if q.type=='BSDF_PRINCIPLED');out=next(q for q in nt.nodes if q.type=='OUTPUT_MATERIAL');at=n('ShaderNodeAttribute');at.attribute_name='t';v=n('ShaderNodeValue')
        for f in(0,N+1):v.outputs[0].default_value=f;v.outputs[0].keyframe_insert('default_value',frame=f)
        for l in nt.animation_data.action.layers:
            for st in l.strips:
                for cb in st.channelbags:
                    for fc in cb.fcurves:
                        for kp in fc.keyframe_points:kp.interpolation='LINEAR'
        def ma(op,a,c):
            q=n('ShaderNodeMath');q.operation=op
            for i,z in enumerate((a,c)):
                if hasattr(z,'node'):L(z,q.inputs[i])
                else:q.inputs[i].default_value=z
            return q.outputs[0]
        d=ma('SUBTRACT',v.outputs[0],at.outputs['Fac']);on=ma('GREATER_THAN',d,0.);tr=n('ShaderNodeBsdfTransparent');mx=n('ShaderNodeMixShader');L(on,mx.inputs[0]);L(tr.outputs[0],mx.inputs[1]);L(b.outputs[0],mx.inputs[2]);L(mx.outputs[0],out.inputs[0])
        if hot:b.inputs['Emission Color'].default_value=(1,.22,.03,1);L(ma('MULTIPLY',ma('MULTIPLY',ma('EXPONENT',ma('MULTIPLY',d,-.35),0.),hot),on),b.inputs['Emission Strength'])
    vis(M1,7.);vis(M2,0.);rr=random.Random(77);vs=[];fs=[];ts=[];mi=[]
    def run(s,y0,y1,when,zc,spread,n,sd):
        wob=lambda y:.022*nz(y*.55,sd)+.006*nz(y*3.1,sd+4)
        for i in range(n):
            z=zc+rr.gauss(0,spread);y=y0-rr.uniform(0,(y0-y1)*.75);end=max(y1,y-rr.uniform(.4,5.5));w=rr.choice((.0006,.0008,.0011,.0015,.0024));pv=None;ph=rr.uniform(0,99)
            while y>end:
                g=nz(y*2.7,ph,sd);on=g>-.12;ww=w*(.5+max(0,g));zz=z+wob(y);x=s*.9975;t=when(y)+rr.uniform(0,.4);n0=len(vs);vs.extend([(x,y,zz-ww),(x,y,zz+ww),(x+s*.0004,y,zz-ww-w*1.4),(x+s*.0004,y,zz-ww*.9)]);ts.extend([t]*4)
                if pv is not None and on and pv[1]:fs.extend([(pv[0],pv[0]+1,n0+1,n0),(pv[0]+2,pv[0]+3,n0+3,n0+2)]);mi.extend([0,1])
                pv=(n0,on);y-=.06
    for s,y0,y1 in((1,-53.95,-66.0),(-1,-53.25,-65.4)):
        c1={};c2={}
        def w1(y):k=round(y*8);c1.setdefault(k,next((f for f in range(20,100) if yh(f)-1.75<=y),99));return c1[k]
        def w2(y):k=round(y*8);c2.setdefault(k,next((f for f in range(IN2-2,J+1) if yy(f)-2.05<=y),999));return c2[k]
        run(s,y0,y1,w1,.80,.055,34,s*3+1);run(s,y0,y1,w1,.62,.02,7,s*3+2);run(s,y0,y1,w1,.93,.02,9,s*3+5);run(s,y0-.1,-61.0,w2,.90,.07,30,s*3+7);run(s,y0-.1,-61.0,w2,.70,.03,12,s*3+8)
    me=D.meshes.new('刮线');me.from_pydata(vs,[],fs);me.attributes.new('t','FLOAT','POINT').data.foreach_set('value',ts);me.materials.append(M1);me.materials.append(M2);me.polygons.foreach_set('material_index',mi);o=D.objects.new('刮线',me);C.objects.link(o);o.visible_shadow=False

DR.tyre_spray(h,N,f1=112);DR.tyre_spray(YK,N,f0=130,f1=J+1,seed=4,mist=.5)
DR.drag_wake([h],100,cam=cam,n=22,near=14)
P_.road('hunts',-36,-102,snow=.5,cam=cam,cars=[h,YK],budget=1.1e6);pass;P_.dirty_trucks()
if os.path.exists(G.BLEND):
    G.apply()
    fr=lambda y,off:next(f for f in range(1,130) if yh(f)+off<=y)
    for s_,y0,y1 in(('L',-53.9,-66.1),('R',-53.2,-65.4)):
        G.scrape(s_,y0,y1,fr(y0,-1.8),fr(y1,-1.8),z=(.66,.98),depth=.003,strength=.26);G.scrape(s_,y0,y1,fr(y0,2.9),fr(y1,2.9),z=(.78,.90),depth=.002,strength=.18)
    G.scrape('LR',-53.9,-61.6,IN2,J,depth=.012,z=(.62,1.0),strength=.28)
    LINES()
    G.shake(J,1.0,car=YK,also=[tr]);print('净宽',G.width())
FL.wear(.6,skip=('H_','HR_','HF_','yukon_','育空X','缝_','火花','录像','手机','雪','刮亮','气囊','S16','KIT_PETAL','白汽'))
for m in list(D.materials):
    if m.name.startswith('牌照_') and m.node_tree:
        for b in [q for q in m.node_tree.nodes if q.type=='BSDF_PRINCIPLED']:
            nt=m.node_tree;L=nt.links.new;i=b.inputs['Base Color'];n=nt.nodes.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value=13;n.inputs['Detail'].default_value=9;n.inputs['Roughness'].default_value=.7;L(nt.nodes.new('ShaderNodeNewGeometry').outputs['Position'] if 0 else nt.nodes.new('ShaderNodeTexCoord').outputs['Object'],n.inputs['Vector']);k=nt.nodes.new('ShaderNodeMapRange');L(n.outputs[0],k.inputs[0])
            for a,v in enumerate((.36,.52,.55,.97)):k.inputs[a+1].default_value=v
            x=nt.nodes.new('ShaderNodeMix');x.data_type='RGBA';L(k.outputs[0],x.inputs[0]);x.inputs[7].default_value=(.060,.050,.040,1)
            if i.links:L(i.links[0].from_socket,x.inputs[6])
            else:x.inputs[6].default_value=i.default_value
            L(x.outputs[2],i)
LOOK.apply('hunts',cam,cones=.12)
st_=K.light('漆上冷光','AREA',(-.35,-3.3,3.1),0,(.70,.86,1),(.10,1.9),rot=(38,0,0),parent=YK)
for f,v in((0,0),(150,0),(IN2,10),(J,8),(J+30,4),(330,2)):K.key(st_.data,'energy',f,v)
rc=D.collections.get('LOOK_只照育空')
if rc:st_.light_linking.receiver_collection=rc
else:st_.hide_render=True
for o in D.objects:
    if o.name.startswith('字_NEW FULTON'):o.hide_render=True
S.frame_set(1)
T.finish(cam)
