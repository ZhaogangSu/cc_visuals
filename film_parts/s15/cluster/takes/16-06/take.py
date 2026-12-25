
import sys,os; ROOT=os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))); sys.path.insert(0,ROOT+'/cluster/lib')
import bpy,math,random
from mathutils import Vector as V, Matrix, noise
import s16 as K, text3d as T, look, water16 as W
K.setup(750, stage='后'); K.mood()
import swap_casket as CK, scans16 as SC; CK.swap(); bpy.data.collections['CASKET_THROW'].hide_render=True
for o in bpy.context.scene.objects:
    if o.name.startswith(('标签纸','湿纸片')): o.hide_render=True

import hats16 as H; HATS=H.place_all(ymin=-8,ymax=46,clear=[(-3.2,8.7,1.4),(-4.4,8.7,1.1),(-4.8,9.9,1.0),(-2.5,7.0,.8),(-.4,9.5,1.1),(-.5,13,1.1)])
SC.replace()
D=bpy.data; S=bpy.context.scene; LINK=S.collection.objects.link; R=random.Random(1606); f=K.f
XC=-.95
FILM=.010
for a in S.objects:
    if a.type in('MESH','EMPTY') and not a.parent and a.users_collection and a.users_collection[0].name in('码箱','摊位','地上东西','叉车') and (a.matrix_world.translation.y<-22 or a.matrix_world.translation.y>47): a.hide_render=True

T._advance=lambda ch,fname:1.0
def ob(name,data,loc=(0,0,0),rot=(0,0,0),par=None):
    o=D.objects.new(name,data); LINK(o); o.location=loc; o.rotation_euler=rot; o.parent=par; return o
def kv(o,path,frame,val,ip=None):
    setattr(o,path,val); o.keyframe_insert(path,frame=frame)
    if ip:
        for c in K.fcurves(o):
            if c.data_path==path:
                for k in c.keyframe_points:
                    if abs(k.co.x-frame)<.01: k.interpolation=ip
def vis(o,a,b=None):
    for x,h in((a-1,True),(a,False),(b,True)):
        if x is not None: o.hide_render=h; o.keyframe_insert('hide_render',frame=x)

import bmesh; RM={}
S_=lambda t:max(0,min(1,t)); ease=lambda t:S_(t)*S_(t)*(3-2*S_(t))
W.reset(); PUD=SEA=LANE=None
def wave(o,x,y,frame,h=.006,w=.10,**k): W.rings((x,y),frame,min(3,h/.006),'foot' if w>.08 else 'splash')
def splash(x,y,frame,n=26,up=1.6,out=.8,size=.007,wide=.05,deep=.05,dirx=0,diry=0,life=26):
    r=random.Random(f'{x:.2f}{frame}'); m=1 if max(wide,deep)<.14 else 3; q=math.hypot(dirx,diry); d=(dirx/max(1,q),diry/max(1,q)) if q>.05 else None
    for i in range(m): W.splash((x+(r.uniform(-wide,wide) if m>1 else 0),y+(r.uniform(-deep,deep) if m>1 else 0)),frame+(i*.7 if m>1 else 0),strength=max(.15,n/45*(up/1.3)/m**.6),dir=d,seed=i,crown=False)
def ring(x,y,frame,r=.5,**k): W.rings((x,y),frame,1.0,'foot')
def key_all(o,fr,loc,rot): o.location=loc; o.rotation_euler=rot; o.keyframe_insert('location',frame=fr); o.keyframe_insert('rotation_euler',frame=fr)

T.speak('Anthony','Benny！谢天谢地。','Benny! Thank God,',start=16,dur=54)
T.speak('Anthony','你们找到他了，太好了。','You found him. Beautiful.',start=80,dur=64)
T.speak('Anthony','剩下的交给我们，大家都回去干活吧。',"We'll take it from here. Everybody go back to work.",start=152,dur=84)
T.speak('Benny','先别急。','Not so fast,',start=246,dur=49)
T.speak('Benny','这位太太说，他女儿来之前，谁也不许碰他。','The lady says nobody touches him till his daughter comes.',start=300,dur=103)
T.speak('Anthony','这是我们家族自己的事。你是谁？','This is family business. Who are you?',start=408,dur=78)
T.speak('外婆','你又是谁？','Who are you?',start=492,dur=49)
T.speak('外婆','你连顶帽子都没有。',"You don't got no hat.",start=642,dur=58)

def mat_new(name,col,rough,metal=0,**k):
    m=D.materials.new(name); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value=(*col,1); b.inputs['Roughness'].default_value=rough; b.inputs['Metallic'].default_value=metal
    for q,v in k.items(): b.inputs[q].default_value=v
    return m
STEEL=mat_new('TROLLEY_STEEL',(.56,.57,.58),.24,1); N=STEEL.node_tree.nodes; L=STEEL.node_tree.links
tc=N.new('ShaderNodeTexCoord'); at=N.new('ShaderNodeAttribute'); at.attribute_name='rust'; PB=N['Principled BSDF']
def ns(sc,det=6,vec=None):
    n=N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=sc; n.inputs['Detail'].default_value=det; n.inputs['Roughness'].default_value=.65; L.new(vec or tc.outputs['Object'],n.inputs['Vector']); return n.outputs[0]
def mrg(x,a,b,c,d):
    m=N.new('ShaderNodeMapRange'); L.new(x,m.inputs[0]); [setattr(m.inputs[i+1],'default_value',v) for i,v in enumerate((a,b,c,d))]; return m.outputs[0]
def mth(op,a,b):
    m=N.new('ShaderNodeMath'); m.operation=op; m.use_clamp=True
    for i,v in enumerate((a,b)):
        if hasattr(v,'links'): L.new(v,m.inputs[i])
        else: m.inputs[i].default_value=v
    return m.outputs[0]
rst=mth('MAXIMUM',mth('MULTIPLY',mrg(ns(70),.40,.62,0,1),at.outputs['Fac']),mrg(ns(23,8),.665,.72,0,.9)); mx=N.new('ShaderNodeMix'); mx.data_type='RGBA'; mx.inputs[6].default_value=(.56,.57,.58,1); mx.inputs[7].default_value=(.13,.045,.015,1); L.new(rst,mx.inputs[0]); L.new(mx.outputs[2],PB.inputs['Base Color'])
L.new(mth('SUBTRACT',1.0,rst),PB.inputs['Metallic']); L.new(mth('ADD',mrg(ns(9,7),.35,.72,.10,.40),mth('MULTIPLY',rst,.5)),PB.inputs['Roughness'])
bp_=N.new('ShaderNodeBump'); bp_.inputs['Strength'].default_value=.25; bp_.inputs['Distance'].default_value=.0006; L.new(ns(240,3),bp_.inputs['Height']); L.new(bp_.outputs[0],PB.inputs['Normal'])
def scuffed(name,a,b,rough):
    m=mat_new(name,a,rough); N=m.node_tree.nodes; L=m.node_tree.links; tc=N.new('ShaderNodeTexCoord'); n=N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=55; n.inputs['Detail'].default_value=9; n.inputs['Roughness'].default_value=.72; L.new(tc.outputs['Object'],n.inputs['Vector'])
    r=N.new('ShaderNodeMapRange'); r.inputs[1].default_value=.46; r.inputs[2].default_value=.68; L.new(n.outputs[0],r.inputs[0]); x=N.new('ShaderNodeMix'); x.data_type='RGBA'; x.inputs[6].default_value=(*a,1); x.inputs[7].default_value=(*b,1); L.new(r.outputs[0],x.inputs[0]); L.new(x.outputs[2],m.node_tree.nodes['Principled BSDF'].inputs['Base Color'])
    b_=N.new('ShaderNodeBump'); b_.inputs['Strength'].default_value=.6; b_.inputs['Distance'].default_value=.0008; L.new(n.outputs[0],b_.inputs['Height']); L.new(b_.outputs[0],m.node_tree.nodes['Principled BSDF'].inputs['Normal']); return m
RUB=scuffed('TROLLEY_RUBBER',(.010,.010,.011),(.045,.043,.040),.58); GREY=scuffed('TROLLEY_WHEEL',(.035,.034,.033),(.15,.14,.125),.62)
def sweep(vs,fs,mi,pts,r,m,n=12,closed=False):
    pts=[V(p) for p in pts]; k0=len(vs); N_=len(pts); up=None
    for i,p in enumerate(pts):
        d=(pts[min(i+1,N_-1)]-pts[max(i-1,0)]).normalized(); a=d.orthogonal().normalized() if up is None else (up-d*up.dot(d)).normalized(); up=a; b=d.cross(a)
        for q in range(n): t=2*math.pi*q/n; vs.append(p+(a*math.cos(t)+b*math.sin(t))*r)
    for i in range(N_-1):
        for q in range(n): fs.append((k0+i*n+q,k0+i*n+(q+1)%n,k0+(i+1)*n+(q+1)%n,k0+(i+1)*n+q)); mi.append(m)
    fs.append(tuple(k0+q for q in reversed(range(n)))); fs.append(tuple(k0+(N_-1)*n+q for q in range(n))); mi.extend([m,m])
def boxm(vs,fs,mi,c,s,m):
    k=len(vs); c=V(c); vs.extend([c+V((s[0]*(i&1 or -1)*.5 if i&1 else -s[0]*.5,(s[1]*.5 if i&2 else -s[1]*.5),(s[2]*.5 if i&4 else -s[2]*.5))) for i in range(8)]); fs.extend([[k+j for j in q] for q in((0,2,3,1),(4,5,7,6),(0,1,5,4),(1,3,7,5),(3,2,6,7),(2,0,4,6))]); mi.extend([m]*6)
def make(name,parts,par=None,smooth=True):
    vs,fs,mi=parts; me=D.meshes.new(name); me.from_pydata(vs,[],fs); [me.materials.append(m) for m in(STEEL,RUB,GREY)]; RU=me.attributes.new('rust','FLOAT','POINT'); RU.data.foreach_set('value',[max([0]+[1-(V(v)-w).length/.055 for w in WELD if (V(v)-w).length<.055]) for v in vs]); me.polygons.foreach_set('material_index',mi); me.polygons.foreach_set('use_smooth',[len(f_)==4 and smooth for f_ in fs]); return ob(name,me,par=par)
def arc(c,a,b,r,t0,t1,n=6): return [V(c)+(V(a)*math.cos(t0+(t1-t0)*i/n)+V(b)*math.sin(t0+(t1-t0)*i/n))*r for i in range(n+1)]
WELD=[]; X0,X1,W2,HT=-.70,.70,.245,.60; WX,WY,WR=.58,.225,.05
vs,fs,mi=[],[],[]; X,Y,Z=V((1,0,0)),V((0,1,0)),V((0,0,1)); c=.05
loop=arc((X1-c,W2-c,HT),X,Y,c,0,math.pi/2)+arc((X0+c,W2-c,HT),Y,-X,c,0,math.pi/2)+arc((X0+c,-W2+c,HT),-X,-Y,c,0,math.pi/2)+arc((X1-c,-W2+c,HT),-Y,X,c,0,math.pi/2); loop.append(loop[0]); sweep(vs,fs,mi,loop,.0135,0)
for x in(-.46,-.15,.15,.46): sweep(vs,fs,mi,[(x,-W2,HT-.004),(x,W2,HT-.004)],.009,0)
for x in(-.46,.46): sweep(vs,fs,mi,[(x,-W2+.05,HT+.008),(x,W2-.05,HT+.008)],.018,1)
for s in(-1,1):
    y=s*(W2-.022); sweep(vs,fs,mi,[(-.62,y,HT-.02),(WX,y,.155)],.0115,0); y2=s*(W2-.050); sweep(vs,fs,mi,[(.62,y2,HT-.02),(-WX,y2,.155)],.0115,0)
    sweep(vs,fs,mi,[(.012,s*(W2-.075),.378),(.012,s*(W2-.002),.378)],.013,0)
    for x in(-WX,WX): sweep(vs,fs,mi,[(x,s*WY,.105),(x,s*WY,.165)],.016,0)
for x in(-WX,WX): sweep(vs,fs,mi,[(x,-WY-.01,.155),(x,WY+.01,.155)],.0125,0)
for x in(-.62,.62): sweep(vs,fs,mi,[(x,-W2,HT-.02),(x,W2,HT-.02)],.010,0)
for s in(-1,1): sweep(vs,fs,mi,[(X0+.03,s*.17,HT)]+arc((X0-.13,s*.17,HT+.10),-Z,-X,.10,0,math.pi/2,5)+[(X0-.25,s*.17,HT+.27)],.0115,0)
sweep(vs,fs,mi,[(X0-.25,-.185,HT+.27),(X0-.25,.185,HT+.27)],.0115,0); sweep(vs,fs,mi,[(X0-.25,-.15,HT+.27),(X0-.25,.15,HT+.27)],.0185,1)
for x in(X0-.004,X1+.004):
    for s in(-1,1): sweep(vs,fs,mi,[(x-.02,s*(W2-.02),HT),(x+.02,s*(W2-.02),HT)],.026,1)
wr=random.Random(31)
def weld(c,ax,r,n=26):
    c=V(c); ax=V(ax).normalized(); a=ax.orthogonal().normalized(); b=ax.cross(a); WELD.append(c)
    for i in range(n):
        t=2*math.pi*i/n; p=c+(a*math.cos(t)+b*math.sin(t))*(r+.0006); k=len(vs); s=wr.uniform(.0026,.0040); T_=(b*math.cos(t)-a*math.sin(t)); O_=(a*math.cos(t)+b*math.sin(t)); m_=5
        for q in range(4):
            la=math.pi*(q/3-.5)
            for w in range(m_): lo=2*math.pi*w/m_; vs.append(p+T_*math.sin(la)*s*1.15+(O_*math.cos(lo)+ax*math.sin(lo))*math.cos(la)*s)
        for q in range(3):
            for w in range(m_): fs.append((k+q*m_+w,k+q*m_+(w+1)%m_,k+(q+1)*m_+(w+1)%m_,k+(q+1)*m_+w)); mi.append(0)
for x in(-.46,-.15,.15,.46,-.62,.62):
    for s in(-1,1): weld((x,s*(W2-.0125),HT-.004),(0,1,0),.0105)
for x in(-WX,WX):
    for s in(-1,1): weld((x,s*(WY-.014),.155),(0,1,0),.0135); weld((x,s*WY,.142),(0,0,1),.0168)
for s in(-1,1): weld((X0+.02,s*.17,HT),(1,0,0),.013); weld((X0-.25,s*.173,HT+.27),(0,1,0),.0125)
TR=ob('TROLLEY',None); TR.rotation_mode='QUATERNION'; make('TROLLEY_FRAME',(vs,fs,mi),TR)
CAST=[]
fork=([],[],[]); sweep(*fork,[(0,0,.106),(0,0,.109)],.0265,0,24); sweep(*fork,[(0,0,.1095),(0,0,.1135)],.0215,1,24); sweep(*fork,[(0,0,.114),(0,0,.118)],.0245,0,24); sweep(*fork,[(-.030,-.026,WR),(-.030,-.021,WR)],.0105,0,6); sweep(*fork,[(-.030,.021,WR),(-.030,.027,WR)],.0105,0,6)
for s in(-1,1): boxm(*fork,(-.016,s*.019,.072),(.036,.004,.066),0)
boxm(*fork,(-.004,0,.103),(.05,.044,.005),0); sweep(*fork,[(-.03,-.024,WR),(-.03,.024,WR)],.006,0)
wheel=([],[],[]); prof=[(-.011,.024),(-.0135,.028),(-.0145,.038),(-.0142,.0445),(-.0120,.0482),(-.0075,.0498),(0,WR),(.0075,.0498),(.0120,.0482),(.0142,.0445),(.0145,.038),(.0135,.028),(.011,.024)]; n_=48
for i,(y,r_) in enumerate(prof): wheel[0].extend([V((r_*math.cos(2*math.pi*q/n_),y,r_*math.sin(2*math.pi*q/n_))) for q in range(n_)])
for i in range(len(prof)-1):
    for q in range(n_): wheel[1].append((i*n_+q,i*n_+(q+1)%n_,(i+1)*n_+(q+1)%n_,(i+1)*n_+q)); wheel[2].append(2)
sweep(*wheel,[(0,-.012,0),(0,.012,0)],.016,0,14)
for q in range(5): a=2*math.pi*q/5; sweep(*wheel,[(.012*math.cos(a),0,.012*math.sin(a)),(.034*math.cos(a),0,.034*math.sin(a))],.0055,0,8)
fm=wm=None
for cx in(WX,-WX):
    for cy in(WY,-WY):
        sv=ob('SWIVEL',None,(cx,cy,0),par=TR)
        if not fm: fo_=make('FORK',fork,sv); wo=make('WHEEL',wheel,sv); fm,wm=fo_.data,wo.data
        else: fo_=ob('FORK',fm,par=sv); wo=ob('WHEEL',wm,par=sv)
        wo.location=(-.03,0,WR); CAST.append((sv,wo,V((cx,cy,0))))
for o in TR.children_recursive:
    if o.type=='MESH' and o.name.startswith('TROLLEY'): b=o.modifiers.new('n','WEIGHTED_NORMAL')

plate=ob('PLATE',None,(.30,-W2-.0145,HT-.002),(math.pi/2,0,0),TR); pv=[],[],[]; boxm(*pv,(0,0,0),(.115,.030,.0012),0); make('TROLLEY_PLATE',pv,plate,False); ink=mat_new('PLATE_INK',(.02,.02,.022),.5)
for y,sz,tx in((.0045,.0085,'CASKET TRUCK  MODEL 87-C'),(-.0085,.0068,'CAP. 1000 LB   SER. No. 04417')):
    cu=D.curves.new('PLATETXT','FONT'); cu.body=tx; cu.font=T.font('NotoSansSC-Bold.otf'); cu.size=sz; cu.align_x='CENTER'; cu.materials.append(ink); ob('PLATETXT',cu,(0,y,.0008),par=plate)
for x in(-.052,.052): rv=[],[],[]; sweep(*rv,[(x,0,0),(x,0,.0018)],.0025,0,10); make('TROLLEY_RIVET',rv,plate)
WEB=mat_new('STRAP_WEB',(.045,.040,.032),.92); N=WEB.node_tree.nodes; L=WEB.node_tree.links; tc=N.new('ShaderNodeTexCoord'); wv=N.new('ShaderNodeTexWave'); wv.inputs['Scale'].default_value=130; wv.inputs['Distortion'].default_value=.6; L.new(tc.outputs['Object'],wv.inputs['Vector']); b_=N.new('ShaderNodeBump'); b_.inputs['Strength'].default_value=.7; b_.inputs['Distance'].default_value=.001; L.new(wv.outputs[0],b_.inputs['Height']); L.new(b_.outputs[0],N['Principled BSDF'].inputs['Normal'])
def ribbon(name,pts,w,par,loc=(0,0,0),tw=0):
    vs_=[]; n=len(pts)
    for i,p in enumerate(pts):
        a=tw*i/(n-1); d=V((math.cos(a),math.sin(a),0))*w/2; vs_+=[V(p)-d,V(p)+d]
    me=D.meshes.new(name); me.from_pydata(vs_,[],[(2*i,2*i+1,2*i+3,2*i+2) for i in range(n-1)]); me.materials.append(WEB); me.polygons.foreach_set('use_smooth',[True]*(n-1)); o=ob(name,me,loc,par=par); m=o.modifiers.new('s','SOLIDIFY'); m.thickness=.0022; o2=o.modifiers.new('ss','SUBSURF'); o2.levels=1; o2.render_levels=1; return o
TAILS=[]
for x,sg_,ln,tw in((-.655,1,.13,.4),):
    ribbon('STRAP',[(x+.012*math.sin(i*1.9),sg_*(-W2+2*W2*i/9),HT+.0165+(.004 if i in(0,9) else -.010*math.sin(math.pi*i/9))) for i in range(10)],.044,TR)
    e=ob('STRAPTAIL',None,(x+.012*math.sin(9*1.9),sg_*(W2+.016),HT+.013),par=TR); ribbon('STRAP',[(0,sg_*.004*math.sin(i*.9),-ln*i/7) for i in range(8)],.044,e,tw=tw); bk=[],[],[]; boxm(*bk,(0,sg_*.003,-ln-.010),(.058,.006,.030),0); boxm(*bk,(0,sg_*.007,-ln-.010),(.040,.004,.012),1); q=make('TROLLEY_BUCKLE',bk,e,False); TAILS.append((e,sg_,ln))
HULL=[V((x,s*(W2+.014),HT+z)) for x in(X0-.015,X1+.015) for s in(-1,1) for z in(-.014,.026)]+[V((X0-.265,s*.187,HT+.27)) for s in(-1,1)]+[V((x*WX+dx,s*(WY+.014),z)) for x in(-1,1) for s in(-1,1) for dx,z in((0,0),(.045,.045),(-.075,.045),(-.03,0))]
def head(psi,phi=0,the=0):
    """render script"""
    return Matrix.Rotation(psi,3,'Z')@Matrix.Rotation(the,3,'Y')@Matrix.Rotation(phi,3,'X')

JAM=V((-1.27,8.10,0)); H2=math.radians(225.6); h2=V((math.cos(H2),math.sin(H2),0)); l2=V((-h2.y,h2.x,0))
F_JAM=526; F_REL=536; F_BUMP=238; F_BACK=288; F_B2=394; F_GO=486
WLOC=V((WX+.02,WY,0)); O_JAM=JAM-h2*.055-h2*WLOC.x-l2*WLOC.y; O_0=O_JAM-h2*1.9
P1=[(1,(-1.50,15.75,0)),(16,(-1.27,14.78,0)),(30,(-.84,13.95,0)),(72,(-.55,12.02,0)),(140,(-.50,9.40,0)),(200,(-.50,7.10,0)),(F_BUMP,(-.50,5.62,0))]
P2=[(F_BACK,(-.50,5.70,0)),(316,(-.485,6.45,0)),(345,(-.36,7.75,0)),(374,(.10,9.40,0)),(F_B2,tuple(O_0))]
def hold(x):
    return .035*math.sin((x-F_B2)*.16)*ease((x-F_B2-6)/14)*(1-ease((x-F_GO+12)/12))
POSE={}
def ground(R,o,extra=0): return V((o.x,o.y,extra-min((R@q).z for q in HULL)))
for x in range(0,752):
    if x<=F_BUMP:
        o=K._hermite(P1,max(1,x));
        if x>200: a=(x-200)/(F_BUMP-200); o=V((-.50,7.10-1.48*(1.06*a-.06*a*a*a),0))
        b=K._hermite(P1,min(F_BUMP,x+4)); c_=K._hermite(P1,max(1,x-4)); d=b-c_; R_=head(math.atan2(d.y,d.x),.004*math.sin(x*.9),.003*math.sin(x*1.3))
    elif x<F_BACK:
        t=x-F_BUMP; o=V((-.50,5.62+.08*(1-math.exp(-t/5))+.018*math.exp(-t/9)*math.sin(t*.55),0)); R_=head(math.radians(270),0,math.radians(3.6)*math.exp(-t/4.5)*abs(math.cos(t*.42)))
    elif x<=F_B2:
        o=K._hermite(P2,x); R_=head(math.radians(270)+(H2-math.radians(270))*ease((x-335)/56),.004*math.sin(x*.9),0)
    elif x<F_GO: o=O_0+h2*hold(x); R_=head(H2)
    elif x<=F_JAM: t=(x-F_GO)/(F_JAM-F_GO); o=O_0+(O_JAM-O_0)*t*t; R_=head(H2,.006*math.sin(x*1.9),-math.radians(1.2)*math.sin(math.pi*min(1,t*1.6)))
    elif x<=F_REL:
        t=(x-F_JAM)/(F_REL-F_JAM); q=t+.35*t*(1-t); R_=head(H2+math.radians(36)*q,math.radians(15)*t*t,math.radians(23)*q); w=JAM-h2*.055; r=R_@V((WLOC.x,WLOC.y,0)); o=V((w.x-r.x,w.y-r.y,0))
    else: break
    POSE[x]=(ground(R_,o),R_)
CG=V((0,0,.42)); cg=lambda x: POSE[x][0]+POSE[x][1]@CG
c1=cg(F_REL); v0=((c1-cg(F_REL-3))/3).xy; sp=max(.055,min(.080,v0.length)); u=V((-.992,-.05,0)).normalized(); DIST=1.5; TS=2*DIST/sp
FALL=F_REL+15; ps1=H2+math.radians(36); w0=math.radians(5.2); TW=46
def rollphi(x):
    t=x-F_REL
    if x<=FALL: q=t/(FALL-F_REL); return 15+75*(.55*q+.45*q*q*q)
    t=x-FALL
    for a,b,h in((0,11,11),(11,18,4.5),(18,23,1.4)):
        if t<b: q=(t-a)/(b-a); return 90-h*4*q*(1-q)
    return 90
for x in range(F_REL+1,752):
    t=min(x-F_REL,TS); s=sp*t-sp*t*t/(2*TS); tw=min(x-F_REL,TW); ps=ps1+w0*tw-w0*tw*tw/(2*TW); th=23*(1-ease((x-F_REL)/12)); R_=head(ps,math.radians(rollphi(x)),math.radians(th))
    bend=V((v0.x,v0.y,0)).normalized()*sp; blend=6*(1-math.exp(-t/6)); p=V((c1.x,c1.y,0))+u*s+(bend-u*sp)*blend
    r=R_@CG; o=V((p.x-r.x,p.y-r.y,0)); hop=.045*math.sin(math.pi*S_((x-F_REL)/(FALL-F_REL))); POSE[x]=(ground(R_,o,hop),R_)
T_STOP=int(F_REL+TS)
qp=None
for x in range(0,752):
    p,R_=POSE[x]; q=R_.to_quaternion()
    if qp and q.dot(qp)<0: q.negate()
    qp=q; TR.location=p; TR.rotation_quaternion=q; TR.keyframe_insert('location',frame=x); TR.keyframe_insert('rotation_quaternion',frame=x)

for i,(sv,wo,c_) in enumerate(CAST):
    yaw=0; ang=i*1.1; vv=0
    for x in range(0,752):
        if x>0:
            a=POSE[x-1]; b=POSE[x]; d=(b[0]+b[1]@c_)-(a[0]+a[1]@c_)
            if x<=F_JAM or (x<=F_REL and i):
                loc=b[1].inverted()@d
                if d.length>.0016:
                    tgt=math.atan2(loc.y,loc.x); e=(tgt-yaw+math.pi)%(2*math.pi)-math.pi
                    if abs(abs(e)-math.pi)<.25: e=abs(e)*(1 if i%2 else -1)
                    yaw+=e*min(1,d.length*9)
                ds=loc.x*math.cos(yaw)+loc.y*math.sin(yaw); ang+=ds/WR; vv=ds/WR
            elif i==0 and x<=F_REL: vv=0
            else:
                if x==F_REL+1: vv=max(vv,.75) if i else .25
                vv*=.985 if i%2 else .978; ang+=vv; yaw+=.02*math.sin(x*.5+i)*math.exp(-(x-F_REL)/25)
        sv.rotation_euler=(0,0,yaw); sv.keyframe_insert('rotation_euler',frame=x); wo.rotation_euler=(0,ang,0); wo.keyframe_insert('rotation_euler',frame=x)
def world(x,q): return POSE[x][0]+POSE[x][1]@q
for e,sg_,ln in TAILS:
    a=va=0.0; pv_=None; L0=e.location.copy()
    for x in range(0,752):
        w=world(x,L0); vel=(w-pv_) if pv_ else V((0,0,0)); acc=(vel-pvel)*900 if x>1 else V((0,0,0)); pv_=w; pvel=vel; Ri=POSE[x][1].inverted(); g=Ri@(V((0,0,-9.81))-acc*.6); want=math.atan2(g.y*1.0,-g.z)
        if x>F_REL+40: g=Ri@V((0,0,-9.81)); want=math.atan2(g.y,-g.z)
        lim=.10; want=max(-lim,want) if sg_>0 else min(lim,want); e_=want-a; va=(va+e_*.16)*.86; a+=va
        a=max(-.12,min(2.6,a)) if sg_>0 else min(.12,max(-2.6,a)); e.rotation_euler=(a,0,0); e.keyframe_insert('rotation_euler',frame=x)
def _world(x,q): return POSE[x][0]+POSE[x][1]@q
def lowest(x): return min((world(x,q) for q in HULL),key=lambda p:p.z)

PC=V((-.50,13.12)); clock=V((-4.39,-4.55)); du=(PC-clock).normalized(); slope=2.88/(PC-clock).length; CAM0=PC+du*1.55
W.puddle(center=(PC.x+.02,PC.y+.02),size=(1.75,1.5),seed=11,depth=.007,rough=.22,murk=.5)
W.film(-4.2,1.3,4.2,11.95,cover=.42,seed=6,depth=.0028,scales=26,ice=14)
W.puddle(center=(-.85,8.85),size=(1.55,1.05),seed=4,depth=.005,scales=9,ice=5)
W.puddle(center=(-.55,5.05),size=(1.3,.9),seed=9,depth=.005,scales=6)
W.puddle(center=(-2.95,8.95),size=(1.6,.9),seed=5,depth=.004,ice=8)
for o in D.collections['市场圆钟'].objects:
    if '针' in o.name:
        m0,m1,per=(20,30,30) if '分针' in o.name else(140,150,360)
        for i in range(11):
            fr=1+i*2.6; o.rotation_euler[1]=(m0+(m1-m0)*i/10)*math.pi/per; o.keyframe_insert('rotation_euler',index=1,frame=fr)
            if i<10: o.keyframe_insert('rotation_euler',index=1,frame=fr+1)
WF=next(x for x in range(5,60) if world(x,V((WX,0,0))).y<PC.y+.02)
for s in(1,-1): wave(PUD,PC.x+s*WY,PC.y+.05,WF,h=.006,w=.06,speed=.018,life=20,damp=20)

def step(x,y,frame,side,yaw=0,k=1.0,puff=True,back=False):
    n=V((-math.sin(yaw),math.cos(yaw))); p=V((x,y))+n*side*.085; W.footprint('oxford',p.x,p.y,yaw-math.pi/2,-side,frame,force=min(1.35,(1.35 if not back else .8)*k),spray=1.15 if not back else .6); return p,yaw,side
BEHIND=1.22; side=1; trav=0; LASTP=None
def foot(x): p,R_=POSE[x]; f_=R_@X; return p-f_*BEHIND,math.atan2(f_.y,f_.x)
plan=[]; ref=None
stomp=next(x for x in range(40,110) if foot(x)[0].y<PC.y+.10)
for x in range(stomp,F_BUMP-2):
    p,a=foot(x)
    if ref is None or (p-ref).length>.74: plan.append((x,p,a,1.0,False)); ref=p
for x in range(stomp-1,2,-1):
    p,a=foot(x)
    if (p-plan[0][1]).length>.74: plan.insert(0,(x,p,a,.9,False))
p,a=foot(F_BUMP-1); plan.append((F_BUMP+3,p+V((.02,.10,0)),a,.7,False)); ref=p
for x in range(F_BACK+8,F_B2):
    p,a=foot(x)
    if (p-ref).length>.60: plan.append((x,p,a,.65,True)); ref=p
p,a=foot(F_B2); plan.append((F_B2+2,p,a,.6,True)); ref=p
for x in range(F_GO+2,F_JAM):
    p,a=foot(x)
    if (p-ref).length>(.42 if x<504 else .66): plan.append((x,p,a,1.25,False)); ref=p
pj,aj=foot(F_JAM); plan+=[(F_JAM+4,pj+h2*.42,aj,1.3,False),(F_JAM+11,pj+h2*.60,aj,1.0,False)]
side=1
for i,(x,p,a,k,b) in enumerate(plan):
    if x==stomp: break
sg=1 if i%2==0 else -1; last=[]
for i,(x,p,a,k,b) in enumerate(plan):
    if x>1: last.append(step(p.x,p.y,x,sg*(1 if i%2==0 else -1),a,k*(1.0),True,b))
wave(PUD,PC.x+.05,PC.y,stomp,h=.024,w=.07,speed=.020,life=30,damp=40); wave(PUD,PC.x-.05,PC.y+.12,stomp+2,h=.012,w=.045,speed=.026,life=30,damp=30)
W.splash((PC.x-.04,PC.y),stomp,strength=1.6,dir=(.1,-.5),crown=False); W.splash((PC.x-.15,PC.y-.12),stomp+1,strength=1.0,dir=(-.4,-.4),crown=False)
F_SLIP=668
for j,(p0,yw,sd) in enumerate(last[-2:]):
    fr=F_SLIP+j*7
    for q in range(8):
        t=1-(1-q/7)**2; p=p0-h2.xy*(.46+.12*j)*t; W.footprint('oxford',p.x,p.y,yw-math.pi/2,-sd,fr+q*1.3,force=.7,stance=2 if q<7 else 60,spray=.35)
        if q%2: W.rings((p.x-h2.x*.16,p.y-h2.y*.16),fr+q*1.3,1.1,'foot')
    W.splash((p0.x-h2.x*.34,p0.y-h2.y*.34),fr+3,strength=.5,dir=(-h2.x,-h2.y),crown=False)

def tint(src,hue,sat,val,name):
    m=D.materials[src].copy(); m.name=name; nt=m.node_tree; b=nt.nodes['Principled BSDF']; l=b.inputs['Base Color'].links[0]; h=nt.nodes.new('ShaderNodeHueSaturation'); h.inputs['Hue'].default_value=hue; h.inputs['Saturation'].default_value=sat; h.inputs['Value'].default_value=val; nt.links.new(l.from_socket,h.inputs['Color']); nt.links.new(h.outputs[0],b.inputs['Base Color']); return m
ORG=tint('黄塑料箱',.445,.95,.55,'BOX_ORANGE'); WHT=tint('灰塑料箱',.5,.1,1.6,'BOX_WHITE'); src=D.objects['空箱0'].data
def boxmesh(m,seed=0):
    me=src.copy(); me.materials[0]=m; r=random.Random(seed); bm=bmesh.new(); bm.from_mesh(me);
    for _ in range(3):
        a=r.choice(((r.uniform(-.3,.3),r.choice((-.265,.265)),.30),(r.choice((-.415,.415)),r.uniform(-.2,.2),.30))); c=V(a); q=[v for v in bm.verts if (v.co-c).length<r.uniform(.035,.06)]; bmesh.ops.delete(bm,geom=q,context='VERTS')
    for v in bm.verts: v.co+=noise.noise_vector(v.co*5+V((seed*3.1,0,0)))*.0045
    bm.to_mesh(me); bm.free(); return me
TAPE=mat_new('TAPE',(.30,.19,.07),.28)
def tape(par,y,z,x0,x1,r):
    vs_=[]; n=14
    for i in range(n+1):
        x=x0+(x1-x0)*i/n; j=r.uniform(-.0012,.0012); e=r.uniform(-.004,.004) if i in(0,n) else 0; vs_+=[(x+e,y-.0045-abs(j),z-.024+j),(x-e,y-.0045-abs(j),z+.024+j)]
    me=D.meshes.new('TAPE'); me.from_pydata(vs_,[],[(2*i,2*i+2,2*i+3,2*i+1) for i in range(n)]); me.materials.append(TAPE); ob('TAPE',me,par=par)
BO,BW,BO2=boxmesh(ORG,1),boxmesh(WHT,2),None; PILE=ob('PILE',None); boxes=[]; br=random.Random(9); F_IN=F_BUMP-34; F_ST=F_BUMP-3
for i,(me,dx,dy,rz) in enumerate(((BO,0,0,0),(BW,.015,-.012,.03))):
    o=ob('FISHBOX',me,(dx,dy,.012+i*.306),(0,0,rz),PILE); boxes.append(o)
    for x in range(F_IN-8,F_BUMP+26):
        lag=.012*i*ease((x-F_ST+6)/7)*math.exp(-max(0,x-F_ST)/5); t=x-F_BUMP; j=(.010+.006*i)*math.exp(-t/4)*math.cos(t*1.1) if t>=0 else 0
        o.location=(dx+lag,dy-j,.012+i*.306+(abs(j)*.35 if t>=0 else 0)); o.rotation_euler=(j*.5,0,rz+.3*lag); o.keyframe_insert('location',frame=x); o.keyframe_insert('rotation_euler',frame=x)
tape(boxes[1],.272+.009,.17,-.30,.34,br); tape(boxes[0],.272+.009,.20,-.40,-.05,br)
SP=[V((-4.75,3.55,0)),V((-3.4,3.70,0)),V((-2.2,3.98,0)),V((-1.1,4.36,0)),V((-.36,4.55,0))]
def spath(s):
    s=S_(s)*(len(SP)-1); i=min(int(s),len(SP)-2); t=s-i; g=lambda k: SP[max(0,min(len(SP)-1,k))]; a,b,c2,d=g(i-1),g(i),g(i+1),g(i+2); return .5*((2*b)+(c2-a)*t+(2*a-5*b+4*c2-d)*t*t+(3*b-a-3*c2+d)*t**3)
for x in range(F_IN-1,F_BUMP+20):
    t=(x-F_IN)/(F_ST-F_IN); s=1-(1-S_(t))**1.7; p=spath(s); a=(spath(s+.02)-spath(s-.02)); yaw=(math.atan2(a.y,a.x) if a.length>1e-4 else .2)*(1-ease((t-.6)/.4))+.03*ease((t-.6)/.4)
    k=x-F_BUMP; p=p+V((0,-.035*(1-math.exp(-max(0,k)/2.5)),0)); key_all(PILE,x,p,(.02*math.exp(-abs(x-F_ST)/4)*(x>=F_ST-2),.03*ease(t*3)*(1-ease((t-.8)/.2)),yaw))
for x in range(F_IN+4,F_ST,4): t=(x-F_IN)/(F_ST-F_IN); p=spath(1-(1-t)**1.7); splash(p.x+.42,p.y,x,n=26,up=.9,out=.5,size=.006,wide=.05,deep=.25,dirx=1.1,life=18)
for x,yy in((F_ST,4.3),(F_BUMP,4.85)): splash(-.36,yy,x,n=46,up=1.3,out=.9,size=.007,wide=.4,deep=.05,life=22); wave(LANE,-.36,yy,x,h=.010,w=.10,speed=.022,life=26,damp=30)
ice=D.objects['空箱0'] and []; IM=D.materials['冰粒']; bm=bmesh.new(); bmesh.ops.create_cube(bm,size=1); [setattr(v,'co',v.co+V((br.uniform(-.22,.22),br.uniform(-.22,.22),br.uniform(-.22,.22)))) for v in bm.verts]; IC=D.meshes.new('ICE'); bm.to_mesh(IC); bm.free(); IC.materials.append(D.materials['碎冰'])
vs,fs=[],[]
gx,gy=30,19
for j in range(gy):
    for i in range(gx): a,b=i/(gx-1)*2-1,j/(gy-1)*2-1; vs.append((a*.375,b*.225,.235+.055*(1-a*a)*(1-b*b)+br.uniform(-.013,.013)))
for j in range(gy-1):
    for i in range(gx-1): fs.append((j*gx+i,j*gx+i+1,(j+1)*gx+i+1,(j+1)*gx+i))
me=D.meshes.new('ICEHEAP'); me.from_pydata(vs,[],fs); me.materials.append(D.materials['碎冰']); ob('ICEHEAP',me,par=boxes[1])
for i in range(110):
    a,b=br.uniform(-.9,.9),br.uniform(-.85,.85); z=.243+.055*(1-a*a)*(1-b*b); s=br.uniform(.014,.034); o=ob('ICE',IC,(a*.36,b*.21,z),[br.uniform(0,6) for _ in range(3)],boxes[1]); o.scale=(s,s*br.uniform(.6,1),s*br.uniform(.5,.9))
    if i%2==0:
        L0=o.location.copy(); R0=V(o.rotation_euler); vz=br.uniform(.5,1.75); out=br.random()<.22; vx,vy=br.uniform(-.25,.25),br.uniform(-.25,.35);
        if out: vy=br.choice((-1,1))*br.uniform(.7,1.0); vz=br.uniform(1.3,1.8)
        f0=F_BUMP+1; o.keyframe_insert('location',frame=f0); o.keyframe_insert('rotation_euler',frame=f0); fl=0
        for q in range(1,40):
            t=q/30; zz=L0.z+vz*t-4.905*t*t; yy=L0.y+vy*t; xx=L0.x+vx*t; lim=L0.z if abs(yy)<.25 else -.60
            o.location=(xx,yy,max(lim,zz)); o.rotation_euler=R0+V((vz*9*t,vx*20*t,vy*9*t)); o.keyframe_insert('location',frame=f0+q); o.keyframe_insert('rotation_euler',frame=f0+q)
            if zz<=lim and q>2: break

K.append('props_curler.blend',['CURLER']); CU=D.objects['CURLER']; CU.animation_data_clear(); CU.rotation_mode='QUATERNION'; CR=.0201
for m_ in CU.data.materials:
    q=m_.node_tree.nodes.get('Principled BSDF') if 'PINK' in m_.name else None
    if q:
        q.inputs['Subsurface Weight'].default_value=.55; q.inputs['Subsurface Radius'].default_value=(.008,.003,.004)
        for n in m_.node_tree.nodes:
            if n.type=='MIX' and n.data_type=='RGBA': n.inputs[6].default_value=(.95,.22,.46,1); n.inputs[7].default_value=(.62,.16,.29,1)
CP=[V((-.45,4.9,0)),V((-.60,6.05,0)),V((-.74,7.05,0)),V((-.93,7.72,0)),JAM.copy()]
F_K=next((x for x in range(F_IN,F_ST) if spath(1-(1-S_((x-F_IN)/(F_ST-F_IN)))**1.7).x+.42>-.47),F_ST-8); F_RS=304
tab=[]; tot=0; SP_,SP=SP,CP; q0=spath(0)
for i in range(401): q=spath(i/400); tot+=(q-q0).length; tab.append((tot,q)); q0=q
SP=SP_
def on(s):
    for i in range(1,len(tab)):
        if tab[i][0]>=s: a,b=tab[i-1],tab[i]; t=(s-a[0])/max(1e-6,b[0]-a[0]); return a[1]+(b[1]-a[1])*t
    return tab[-1][1]
yaw_end=0
for x in range(1,752):
    if x<F_K: p=CP[0]; roll=0; yaw=0; z=0
    elif x<=F_RS+16:
        t=S_((x-F_K)/(F_RS-F_K)); s=tot*(1-(1-t)**1.8); p=on(s); d=on(min(tot,s+.03))-on(max(0,s-.03)); yaw=math.atan2(-d.x,d.y); roll=-s/CR; yaw+=math.radians(64)*ease((x-F_RS+34)/50); z=.012*abs(math.sin((x-F_K)*.7))*math.exp(-(x-F_K)/7)
        if x>F_RS: roll+=.35*math.sin((x-F_RS)*.45)*math.exp(-(x-F_RS)/6)
        yaw_end=yaw; roll_end=roll
    else:
        p=JAM; yaw=yaw_end; roll=roll_end; z=0
        if x>=F_JAM: g=1-(1-S_((x-F_REL+2)/36))**2.6; yaw+=math.pi*g; z=.018*math.sin(math.pi*S_((x-F_REL)/7)) if x>F_REL else 0; p=JAM+h2*.012*S_((x-F_JAM)/2)
    CU.location=(p.x,p.y,CR+z+.002); CU.rotation_quaternion=(Matrix.Rotation(yaw,3,'Z')@Matrix.Rotation(roll,3,'X')).to_quaternion(); CU.keyframe_insert('location',frame=x); CU.keyframe_insert('rotation_quaternion',frame=x)
for x in(F_RS-30,F_RS-6): p=CU.location; wave(SEA,JAM.x,JAM.y,x,h=.002,w=.05,speed=.012,life=20,damp=24)
wave(SEA,JAM.x,JAM.y,F_JAM,h=.012,w=.08,speed=.022,life=26,damp=30); splash(JAM.x,JAM.y,F_JAM,n=46,up=1.1,out=.9,size=.005,wide=.03,deep=.03,dirx=h2.x*.7,diry=h2.y*.7,life=18)

p=lowest(FALL); hitp=world(FALL,V((0,-W2,.45)))
splash(hitp.x,hitp.y,FALL,n=130,up=2.0,out=1.6,size=.009,wide=.6,deep=.18,dirx=-.8,life=30); wave(SEA,hitp.x,hitp.y,FALL,h=.022,w=.14,speed=.026,life=30,damp=36)
for x in range(FALL+3,T_STOP-12,4):
    k=1-(x-FALL)/(T_STOP-FALL)
    for q in(V((X0,-W2,HT)),V((X1,-W2,HT)),V((WX,-WY,0))): w=world(x,q); splash(w.x,w.y,x,n=int(5+20*k),up=.35+.9*k,out=.3+.5*k,size=.006,wide=.06,deep=.06,dirx=-1.6*k,life=16)
BK=FALL+17
lead=min((world(BK,q) for q in HULL if world(BK,q).z<.35 and world(BK,q).y>8.5),key=lambda p:p.x); BR=.15; B0=V((lead.x-BR-.005,lead.y,0)); bdat=D.objects['白桶'].data; BU=ob('BUCKET',bdat); BU.rotation_mode='QUATERNION'
BH=[V((r_*math.cos(a*math.pi/8),r_*math.sin(a*math.pi/8),z)) for a in range(16) for r_,z in((.125,.0),(.15,.35))]
bd=V((-.93,.37,0)).normalized(); bn=V((-bd.y,bd.x,0))
for x in range(BK-1,752):
    t=max(0,x-BK); s=.62*(1-math.exp(-t/11)); q=S_(t/10); a=math.radians(90)*(q*q*(1.6-.6*q));
    if t>10: a-=math.radians(9)*math.exp(-(t-10)/4)*abs(math.sin((t-10)*.5))
    ro=(.9*(1-math.exp(-max(0,t-7)/13)))+.10*math.exp(-t/28)*math.sin(t*.16)*(t>7); R_=Matrix.Rotation(a,3,bn)@Matrix.Rotation(math.atan2(bd.y,bd.x)+ro,3,'Z'); o=B0+bd*s+bn*ro*.14*(t>7); BU.location=(o.x,o.y,-min((R_@k).z for k in BH)+.02*math.sin(math.pi*S_(t/9))); BU.rotation_quaternion=R_.to_quaternion(); BU.keyframe_insert('location',frame=x); BU.keyframe_insert('rotation_quaternion',frame=x)
    if x==BK-1: BU.keyframe_insert('location',frame=1); BU.keyframe_insert('rotation_quaternion',frame=1)
splash(B0.x,B0.y,BK,n=60,up=1.5,out=1.0,size=.008,wide=.15,deep=.15,dirx=-.6,life=24)
LR=.158; vs,fs=[],[]; na=56; pr=[(0,.012),(.06,.012),(.075,.016),(.13,.016),(.138,.022),(.152,.022),(.158,.016),(.158,-.004),(.150,-.004),(.146,.010),(.0,.006)]
for r_,z in pr: vs+=[(max(r_,.0005)*math.cos(2*math.pi*a/na),max(r_,.0005)*math.sin(2*math.pi*a/na),z-.004) for a in range(na)]
fs=[(j*na+a,j*na+(a+1)%na,(j+1)*na+(a+1)%na,(j+1)*na+a) for j in range(len(pr)-1) for a in range(na)]; me=D.meshes.new('LID'); me.from_pydata(vs,[],fs); me.materials.append(mat_new('LID_DULL',(.075,.115,.13),.42)); me.polygons.foreach_set('use_smooth',[True]*len(fs)); LI=ob('LID',me); LI.rotation_mode='QUATERNION'
lab=mat_new('LID_LABEL',(.02,.10,.32),.45); vs=[(.020,-.045,.0127),(.056,-.045,.0127),(.056,.045,.0127),(.020,.045,.0127)]; me=D.meshes.new('LIDLABEL'); me.from_pydata(vs,[],[(0,1,2,3)]); me.materials.append(lab); ob('LIDLABEL',me,par=LI)
LEND=V((-1.93,9.02,0)); A=B0+V((.10,.30,0)); LP=[A,A+V((.35,.62,0)),V((-2.75,B0.y+1.0,0)),V((-2.05,9.75,0)),LEND]
LP[2].y=max(LP[2].y,9.95); SP=LP; tl=[]; tot=0; q0=spath(0)
for i in range(401): q=spath(i/400); tot+=(q-q0).length; tl.append((tot,q)); q0=q
tab=tl; LU=BK+13; LR0=LU+25; LS=628; al=None; ga=0; lift=B0+V((0,0,.365))
def dirat(s): d=on(min(tot,s+.05))-on(max(0,s-.05)); return math.atan2(d.y,d.x)
for x in range(1,752):
    if x<BK: p=V((B0.x,B0.y,.372)); R_=Matrix.Identity(3); th=0; al=0
    elif x<=LU:
        t=(x-BK)/(LU-BK); a1=dirat(0)-math.pi/2; th=math.radians(80)*t; al=a1; ga=-1.5*t; p=lift.lerp(V((A.x,A.y,0)),t); p.z=.372+(LR*math.sin(math.radians(80))-.372)*t+1.0*t*(1-t)*.9
    elif x<=LR0:
        t=(x-LU)/(LR0-LU); s=tot*(1.5*t-.5*t*t); s=min(tot,s); p=on(s); a1=dirat(s)-math.pi/2; e=(a1-al+math.pi)%(2*math.pi)-math.pi; al+=e; ga-=(tot*(1.5-t)/(LR0-LU))/LR; th=math.radians(80-14*t); p=V((p.x,p.y,LR*math.sin(th)))
    else:
        t=S_((x-LR0)/(LS-LR0)); th=math.radians(66)*(1-t)**.62;
        if x<LS: om=min(1.45,math.sqrt(4*9.81/(LR*max(.02,math.sin(th))))/30)*(.55+.45*ease((x-LR0)/8)); al+=om; ga-=om*math.cos(th)*.985
        else: th=0
        p=V((LEND.x,LEND.y,LR*math.sin(th)))-V((math.cos(al),math.sin(al),0))*LR*math.cos(th)*.05*(1-t)
    R_=Matrix.Rotation(al,3,'Z')@Matrix.Rotation(th,3,'Y')@Matrix.Rotation(ga,3,'Z'); LI.location=(p.x,p.y,p.z+.004); LI.rotation_quaternion=R_.to_quaternion(); LI.keyframe_insert('location',frame=x); LI.keyframe_insert('rotation_quaternion',frame=x)
for c in K.fcurves(LI):
    for k in c.keyframe_points: k.interpolation='LINEAR'
for x in(LR0,LR0+9,LS-4): wave(SEA,LEND.x,LEND.y,x,h=.0035,w=.06,speed=.016,life=20,damp=20)

HA=682

o=D.objects['弹簧台秤']; r0=V(o.rotation_euler)
for x in range(HA-1,751): t=x-HA; k=.02*math.exp(-max(0,t)/16)*(t>=0); o.rotation_euler=r0+V((k*math.sin(t*1.7),k*math.sin(t*2.1+1),0)); o.keyframe_insert('rotation_euler',frame=x)
for n_,dl in(('挂秤_Benny',4),('挂秤.007',12)):
    o=D.objects.get(n_)
    if o:
        w=o.matrix_world.copy(); e=ob('HANG',None,(w.translation.x,w.translation.y,6.6)); o.parent=e; o.matrix_parent_inverse=Matrix.Translation((-w.translation.x,-w.translation.y,-6.6))
        for x in range(HA+dl-1,751): t=x-HA-dl; k=.0085*(1-math.exp(-max(0,t)/2))*math.exp(-max(0,t)/22); e.rotation_euler=(k*math.sin(t*1.25),k*.7*math.sin(t*1.45+1),0); e.keyframe_insert('rotation_euler',frame=x)

CEN=V((-2.05,9.05)); hr=random.Random(12); spots=[(p.x,p.y) for o,p in HATS]
hid=[o for o in S.objects if o.name.startswith(('RING','SPLASH','WET_','PUDDLE','PRINT')) and not o.hide_viewport]
for o in hid: o.hide_viewport=True
S.frame_set(750); bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get(); path=[POSE[x][0].xy for x in range(1,752,12)]
def top(x,y):
    h=S.ray_cast(dg,V((x,y,1.75)),V((0,0,-1))); return h[1].z if h[0] else 9
hats=0; KN=[k for k in H.KINDS if 'benny' not in k]
for i in range(160):
    if hats>=13: break
    an=2.39996*i+hr.uniform(-.05,.05); rad=hr.uniform(2.6,4.3); x=CEN.x+rad*math.cos(an)*1.05; y=CEN.y+rad*math.sin(an)
    if y<7.95 or x<-4.75 or any((V((x,y))-q).length<.95 for q in path) or (V((x,y))-CAM0).length<1.0 or (abs(x-.3)<.8 and 9.5<y<15.5): continue
    if any((x-a)**2+(y-b)**2<.36 for a,b in spots) or any(top(x+a,y+b)>.03 for a in(-.4,0,.4) for b in(-.4,0,.4)): continue
    ob('RINGBOX',(BO,src,BW)[hr.randrange(3)],(x,y,.31),(math.pi,0,an+hr.uniform(-.4,.4))); H.put(KN[hr.randrange(len(KN))],(x,y,.312),(hr.uniform(-.05,.05),hr.uniform(-.05,.05),hr.uniform(0,6.28)),name='RINGHAT'); hats+=1; spots.append((x,y))
for n_,(x0,x1,y0,y1) in enumerate(((-4.25,-2.95,6.95,7.42),(-1.95,-1.15,7.30,7.48),(.60,1.20,6.6,7.35))):
    for q in range(8 if n_==0 else 3):
        x,y=hr.uniform(x0,x1),hr.uniform(y0,y1); h=S.ray_cast(dg,V((x,y,1.7)),V((0,0,-1)))
        if not h[0] or not .5<h[1].z<1.05 or h[2].z<.97 or any((x-a)**2+(y-b)**2<.062 for a,b in spots): continue
        H.put(KN[hr.randrange(len(KN))],(x,y,h[1].z),(0,0,hr.uniform(0,6.28)),name='RINGHAT'); spots.append((x,y)); hats+=1
for o in hid: o.hide_viewport=False
def hookmesh():
    """render script"""
    P_=[V((.021*math.cos(a),0,.021*math.sin(a))) for a in [math.radians(d) for d in range(-150,91,15)]]; P_=[V((-p.x,0,p.z)) for p in P_]; e=P_[0]
    P_=P_[::-1]
    P_+=[V((-.010+.010*S_(i/3),0,-.024-.020*i)) for i in range(1,8)]; b=P_[-1]; r_=.040
    P_+=[b+V((r_-r_*math.cos(a),0,-r_*math.sin(a))) for a in [math.radians(d) for d in range(12,205,12)]]; k=(P_[-1]-P_[-2]).normalized(); P_+=[P_[-1]+(k*.8+V((.25,0,.45))).normalized()*.012*i for i in(1,2,3)]
    n=14; vs=[];fs=[];pl=[]; N_=len(P_); L_=[0]
    for a,b in zip(P_,P_[1:]): L_.append(L_[-1]+(b-a).length)
    for i,p in enumerate(P_):
        d=(P_[min(N_-1,i+1)]-P_[max(0,i-1)]).normalized(); a=V((0,1,0)); c=d.cross(a).normalized(); left=L_[-1]-L_[i]; rr=.0058*(1-.18*noise.noise(p*30))*min(1,(left/.060))**.75+.00012
        for q in range(n): t=2*math.pi*q/n; vs.append(p+(a*math.cos(t)*1.0+c*math.sin(t))*rr); pl.append(max(S_(1-abs(left-.085)/.075),S_(1-left/.05)))
    for i in range(N_-1):
        for q in range(n): fs.append((i*n+q,i*n+(q+1)%n,(i+1)*n+(q+1)%n,(i+1)*n+q))
    fs.append(tuple(range(n))[::-1]); me=D.meshes.new('HOOKIRON'); me.from_pydata(vs,[],fs); me.polygons.foreach_set('use_smooth',[len(p.vertices)==4 for p in me.polygons]); me.attributes.new('polish','FLOAT','POINT').data.foreach_set('value',pl)
    m=mat_new('HOOK_IRON',(.10,.05,.03),.7); N=m.node_tree.nodes; L=m.node_tree.links; b=N['Principled BSDF']; tc=N.new('ShaderNodeTexCoord'); oi=N.new('ShaderNodeObjectInfo'); ad=N.new('ShaderNodeVectorMath'); L.new(tc.outputs['Object'],ad.inputs[0]); L.new(oi.outputs['Random'],ad.inputs[1]); at=N.new('ShaderNodeAttribute'); at.attribute_name='polish'
    n1=N.new('ShaderNodeTexNoise'); n1.inputs['Scale'].default_value=95; n1.inputs['Detail'].default_value=9; n1.inputs['Roughness'].default_value=.7; L.new(ad.outputs[0],n1.inputs['Vector'])
    su=N.new('ShaderNodeMath'); su.operation='MULTIPLY_ADD'; su.use_clamp=True; L.new(at.outputs['Fac'],su.inputs[0]); su.inputs[1].default_value=1.9; bi=N.new('ShaderNodeMath'); bi.operation='MULTIPLY_ADD'; L.new(n1.outputs[0],bi.inputs[0]); bi.inputs[1].default_value=-2.6; bi.inputs[2].default_value=.95; L.new(bi.outputs[0],su.inputs[2])
    cr=N.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].position=.33; cr.color_ramp.elements[0].color=(.022,.010,.007,1); cr.color_ramp.elements[1].position=.68; cr.color_ramp.elements[1].color=(.19,.062,.020,1); L.new(n1.outputs[0],cr.inputs[0])
    x=N.new('ShaderNodeMix'); x.data_type='RGBA'; L.new(su.outputs[0],x.inputs[0]); L.new(cr.outputs[0],x.inputs[6]); x.inputs[7].default_value=(.60,.58,.55,1); L.new(x.outputs[2],b.inputs['Base Color']); L.new(su.outputs[0],b.inputs['Metallic'])
    r=N.new('ShaderNodeMapRange'); r.inputs[3].default_value=.78; r.inputs[4].default_value=.20; L.new(su.outputs[0],r.inputs[0]); L.new(r.outputs[0],b.inputs['Roughness']); bu=N.new('ShaderNodeBump'); bu.inputs['Strength'].default_value=.7; bu.inputs['Distance'].default_value=.0009; L.new(n1.outputs[0],bu.inputs['Height']); L.new(bu.outputs[0],b.inputs['Normal'])
    me.materials.append(m); return me
hook=hookmesh(); galv=D.materials['镀锌']
def tube(a,b,r=.017):
    a,b=V(a),V(b); me=RM.get('tube')
    if not me:
        bm=bmesh.new(); bmesh.ops.create_cone(bm,cap_ends=True,segments=72,radius1=1,radius2=1,depth=1); me=D.meshes.new('TUBE'); bm.to_mesh(me); bm.free(); me.materials.append(galv); me.polygons.foreach_set('use_smooth',[len(p.vertices)==4 for p in me.polygons]); RM['tube']=me
    o=ob('RAIL',me,(a+b)/2); o.rotation_euler=(b-a).to_track_quat('Z','Y').to_euler(); o.scale=(r,r,(b-a).length)
def rail(a,b,h=1.12,every=.23,seed=0):
    """render script"""
    a,b=V((*a,h)),V((*b,h)); tube(a,b); d=(b-a).normalized(); nrm=V((-d.y,d.x,0)); r=random.Random(seed)
    for e in(a+d*.06,b-d*.06):
        tube(e,(e.x,e.y,.02)); tube(e+nrm*.26+V((0,0,.02-h)),e-nrm*.26+V((0,0,.02-h)),.015)
    s=.22
    while s<(b-a).length-.2:
        q=a+d*s; s+=every*r.uniform(.75,1.3); yaw=math.atan2(CEN.y-q.y,CEN.x-q.x)+r.uniform(-.12,.12); k=1.12
        e=ob('HOOKSWING',None,(q.x,q.y,h+.012),(0,0,yaw)); o=ob('HOOK',hook,(0,0,.004),(0,0,0),par=e); o.scale=(k,k,k)
        ph=r.uniform(0,6.28); w=r.uniform(.19,.23); am=r.uniform(.08,.15)
        for x in range(1,752,4):
            g=.25+.75*ease((x-620)/60); e.rotation_euler=(am*.35*g*math.sin(w*.83*x+ph),am*g*math.sin(w*x+ph),yaw); e.keyframe_insert('rotation_euler',frame=x)
for i,(p,q) in enumerate((((-4.47,8.76),(-4.47,11.2)),((-4.9,14.6),(-4.9,17.2)),((4.45,9.9),(4.45,12.5)),((2.35,8.05),(2.35,9.9)),((-3.9,3.0),(-4.5,.9)))): rail(p,q,seed=i)

c0=(CAM0.x,CAM0.y,1.55*slope+.012); tp=(PC.x,PC.y,.012)
J3=(JAM.x,JAM.y,.025)
def tg(x,q): w=world(x,V(q)); return tuple(w)
keys=[(1,c0,tp,190),(WF+6,(c0[0]+.004,c0[1]-.02,c0[2]),tp,175),(stomp-8,(c0[0]+.01,c0[1]+.02,c0[2]),(PC.x-.02,PC.y-.10,.04),100),(stomp+10,(-.13,14.62,.26),(-.50,12.4,.15),72),
 (stomp+50,(-.06,13.55,.24),(-.54,10.1,.30),62),(170,(.02,11.85,.25),(-.52,6.9,.38),60),(F_IN+4,(.03,10.75,.27),(-.52,5.4,.40),60),(F_BUMP+4,(-.02,9.95,.27),(-.50,4.8,.44),62),
 (F_BUMP+26,(-.30,9.55,.19),(-.58,5.8,.26),62),(F_BUMP+46,(-.95,9.25,.11),(-.86,7.3,.07),62),(F_RS-2,(-1.70,8.78,.080),(J3[0]+.02,J3[1]+.02,.05),60),(332,(-2.02,8.36,.070),(J3[0]+.12,J3[1]+.08,.08),58),
 (370,(-2.06,7.95,.066),(-1.05,8.32,.10),56),(F_B2+10,(-1.99,7.78,.064),(-1.02,8.40,.060),55),(F_GO-4,(-1.80,7.60,.062),(-1.06,8.36,.060),55),(F_JAM-4,(-1.80,7.59,.062),(-1.17,8.22,.050),54),
 (F_JAM+7,(-1.98,7.72,.063),(-1.17,8.20,.085),54),(F_REL+7,(-2.29,7.24,.080),(-1.85,8.70,.27),50),(FALL,(-2.34,6.84,.11),(-2.55,8.90,.34),52),(FALL+8,(-2.27,6.79,.16),(-3.02,8.85,.42),66),(BK-1,(-2.25,6.74,.17),(-3.36,8.70,.38),72),(LU-1,(-2.27,6.72,.16),(-3.34,8.80,.30),64),(LU+4,(-2.41,6.72,.13),(-3.18,9.2,.24),50),(LR0,(-2.40,6.72,.13),(-2.10,9.2,.16),52),
 (LS-3,(-2.34,7.10,.12),(-1.92,8.95,.09),56),(F_SLIP-3,(-2.17,7.62,.075),(-1.10,8.38,.070),55),(F_SLIP+9,(-2.24,7.68,.13),(-1.12,8.50,.05),52),(692,(-3.10,7.86,.92),(-1.55,8.80,.10),50),(708,(-4.15,8.26,1.36),(-2.45,8.85,.28),50),(722,(-4.74,9.02,1.30),(-2.85,8.86,.44),50),(736,(-4.90,9.92,1.14),(-2.92,8.50,.50),50),(750,(-4.93,10.55,1.10),(-2.72,8.12,.56),50)]
def far(k,d): p=V(k[1]); q=V(k[2]); return tuple(p+(q-p).normalized()*d)
foc=[(1,far(keys[0],19.2)),(WF+4,far(keys[1],19.2)),(stomp-6,tg(stomp-6,(-WX,-WY,.06))),(stomp+4,tg(stomp+4,(-WX,-WY,.06))),(100,tg(100,(-WX,-WY,.06))),(130,tg(130,(-WX,-WY,.06))),(170,(-.5,7.9,.3)),(F_BUMP,(-.45,5.4,.5)),(F_BUMP+26,(-.55,5.9,.2)),(F_BUMP+46,(-.86,7.45,.02)),(F_RS,J3),(404,J3),(420,(-.45,9.3,.3)),(F_GO-4,(-.45,9.3,.3)),(F_GO+18,J3),(F_JAM,J3),(F_REL,J3),(F_REL+7,(-1.6,8.6,.3)),(FALL,tg(FALL,(-WX,WY,.05))),(FALL+8,tg(FALL+8,(-WX,WY,.05))),(BK,tg(BK,(-WX,WY,.05))),(LU-1,tg(LU-1,(-WX,WY,.05))),(LU+4,(-3.0,9.0,.2)),(LR0,(LEND.x,LEND.y,.1)),(LS-3,(LEND.x,LEND.y,.05)),(LS+10,J3),(F_SLIP+10,(-.75,9.0,.02)),(692,(-1.55,8.8,.1)),(706,(-2.8,8.9,.3)),(720,(-4.47,9.2,.92)),(735,(-4.47,9.5,.92)),(750,(-4.47,10.05,.92))]
CAM=K.camera(keys,shake=.55,fstop=4.0,focus=foc,seed=6); c=CAM.data; c.sensor_width=36; c.dof.aperture_ratio=1.33
fd=next(q for q in K.fcurves(c) if q.data_path=='dof.focus_distance'); fl=next(q for q in K.fcurves(c) if q.data_path=='lens')
for fr in range(1,751,3):
    z=max(.05,fd.evaluate(fr)); dep=.30 if z>4 else .13+.17*ease((z-.6)/3.4); c.dof.aperture_fstop=max(2.8,min(18,dep*fl.evaluate(fr)**2/(50*z)*(1.9 if 45<fr<215 else 1.25))); c.dof.keyframe_insert('aperture_fstop',frame=fr)
for fr,am in((stomp,.007),(F_BUMP,.009),(F_JAM,.008),(FALL,.014),(BK,.005)): T.shake_camera(CAM,fr,am,12)

SC.dress((2.7,5.2,0),1.1,9,cam=CAM,kinds=('plastic','carton')); SC.dress((-3.1,2.4,0),1.0,7,cam=CAM,kinds=('plastic','tubs'))

def area(n,loc,tgt,e,sx,sy,col):
    l=D.lights.new(n,'AREA'); l.shape='RECTANGLE'; l.energy=e; l.size=sx; l.size_y=sy; l.color=col; o=ob(n,l,loc); o.rotation_euler=(V(tgt)-V(loc)).to_track_quat('-Z','Y').to_euler(); o.visible_camera=False; return l

WARM=(1,.60,.27)
def lamp(n,loc,tgt,ks_,size=.16,col=WARM):
    l=area('KEY_'+n,loc,tgt,ks_[0][1],size,size,col)
    for fr,v in ks_: l.energy=v; l.keyframe_insert('energy',frame=fr)
lamp('PUDDLE',(-1.95,11.35,.75),(-.5,13.0,.05),((1,7),(100,12),(165,0)))
lamp('CLOCK',(-4.0,-2.6,3.7),(-4.39,-4.55,2.88),((1,30),(60,30),(120,4)),size=.35)
lamp('CURLER',(-.86,8.86,.42),tuple(JAM),((286,0),(306,1.8),(536,2.6),(546,0),(640,0),(656,2.6),(684,2.6),(700,.3)),size=.07,col=(1,.86,.76))
lamp('BRONZE',(-.62,3.95,1.62),(.1,2.7,1.12),((1,4),(750,4)),size=.045,col=(1,.52,.22))
lamp('HEARSE',(.62,3.95,1.05),(-.5,6.4,.25),((1,5),(90,14),(270,30),(318,0),(690,0),(712,9)))
lamp('FLOOR',(-.05,10.35,.80),(-1.35,8.3,.05),((262,0),(312,12),(524,15),(556,3),(612,3),(645,13),(684,13),(712,2)))
lamp('CRASH',(-4.15,10.75,.95),(-2.7,8.7,.2),((520,0),(548,30),(640,30),(690,8),(712,0)))
lamp('CASTER',(-3.95,9.35,.95),(-3.4,8.7,.45),((545,0),(554,5),(580,5),(600,0)),size=.08)
lamp('HOOKS',(-3.95,9.15,1.42),(-4.47,10.0,.92),((700,0),(720,6)),size=.08)
lamp('END',(-1.35,7.95,1.05),(-3.3,8.8,.3),((676,0),(716,24)))
area('KEY_COLD',(-.6,16.5,3.2),(-1.2,7.5,0),7,1.2,.10,(.62,.80,1)) ; area('KEY_COLD2',(-1.5,1.8,3.0),(-1,9,0),7,1.2,.10,(.62,.80,1))
W.finish()
for m in {m for o in S.objects if o.name.startswith('地面') and o.type=='MESH' for m in o.data.materials if m and m.node_tree}:
    N=m.node_tree.nodes; L=m.node_tree.links
    for b in [n for n in N if n.type=='BSDF_PRINCIPLED']:
        g=N.new('ShaderNodeNewGeometry'); a1=N.new('ShaderNodeTexNoise'); a1.inputs['Scale'].default_value=420; a1.inputs['Detail'].default_value=5; a1.inputs['Roughness'].default_value=.7; L.new(g.outputs['Position'],a1.inputs['Vector'])
        a2=N.new('ShaderNodeTexVoronoi'); a2.inputs['Scale'].default_value=260; L.new(g.outputs['Position'],a2.inputs['Vector'])
        r=N.new('ShaderNodeMapRange'); L.new(a1.outputs[0],r.inputs[0]); [setattr(r.inputs[i+1],'default_value',v) for i,v in enumerate((.3,.7,.62,1.28))]
        x=N.new('ShaderNodeVectorMath'); x.operation='SCALE'; L.new(r.outputs[0],x.inputs['Scale']); c_=b.inputs['Base Color']
        if c_.is_linked: L.new(c_.links[0].from_socket,x.inputs[0])
        else: x.inputs[0].default_value=c_.default_value[:3]
        L.new(x.outputs[0],c_); h=N.new('ShaderNodeMath'); h.operation='MULTIPLY_ADD'; L.new(a1.outputs[0],h.inputs[0]); h.inputs[1].default_value=.7; L.new(a2.outputs['Distance'],h.inputs[2])
        bu=N.new('ShaderNodeBump'); bu.inputs['Strength'].default_value=.35; bu.inputs['Distance'].default_value=.0006; L.new(h.outputs[0],bu.inputs['Height']); n_=b.inputs['Normal']
        if n_.is_linked: L.new(n_.links[0].from_socket,bu.inputs['Normal'])
        L.new(bu.outputs[0],n_)
look.lowkey(key=['KEY_'],fill=.03); look.wear(1.0)
for m in D.materials:
    if not m.node_tree or '钟' in m.name or 'TXT' in m.name: continue
    for n in m.node_tree.nodes:
        p=n.inputs.get('Emission Strength') or (n.inputs.get('Strength') if n.type=='EMISSION' else None)
        if p is not None and not p.is_linked and p.default_value>.01: p.default_value*=.05
for n in S.world.node_tree.nodes:
    if n.type=='BACKGROUND': n.inputs[1].default_value*=.10
S.view_settings.exposure=2.35
S.frame_set(1)
print('#TAKE WF',WF,'stomp',stomp,'kick',F_K,'fall',FALL,'bucket',BK,'lid',LU,LR0,'stop',T_STOP,'hats',hats,'end',[round(v,2) for v in POSE[751][0]],'sp',round(sp,3),[round(v,3) for v in v0],'bucket at',[round(v,2) for v in B0])
T.finish(CAM)
