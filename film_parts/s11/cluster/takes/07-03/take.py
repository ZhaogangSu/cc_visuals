"""render script"""
import sys,os; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','lib')); from kit07 import *
import text3d as TX, numpy as np
N=330; S=begin(N); T=N/FPS; SC=S.collection
clamp=lambda x,a=0.,b=1.: min(b,max(a,x))
nz3=lambda a,b,c: noise.noise(Vector((a,b,c)))

KICK,CLACK=3.15,3.70
STAND=6.50
STOMP=(9.00,9.33,9.72)
STOP=10.05
DRIPS=(.55,1.75,2.80,3.95,5.05,6.72,7.75,8.75,9.95)
def bake(o,path_,fn,idx=-1,t0=0,t1=T):
    for f in range(max(1,int(F(t0))),int(F(t1))+2):
        v=fn((f-1)/FPS)
        if idx>=0: getattr(o,path_)[idx]=v
        else: setattr(o,path_,v)
        o.keyframe_insert(path_,index=idx,frame=f)

for o in D.objects:
    if o.name.startswith('外套_水池'): o.hide_render=False
    if o.name.split('.')[0] in('橡皮筋','扎钞纸带','旧报纸','8TH AVE','手印带','灶圈缝','灶盖','灶盖槽','弹簧把'): o.hide_render=True
bpy.context.view_layer.update()
with D.libraries.load(os.path.join(ROOT,'sets','props_nailing.blend'),link=False) as (a,b): b.collections=['道具_钉板']
PC=b.collections[0]; SC.children.link(PC); P_={o.name.split('.')[0]:o for o in PC.all_objects}
CHIP=P_['锯末_颗粒'].data.materials[0]; CURL=[o.data for n,o in sorted(P_.items()) if n.startswith('锯末_卷屑')]; NAILS=[P_[f'长钉{i}'].data for i in(0,1,3,2,5,4,7,6,8)]
for g in('锯末','长钉'):
    for o in [P_[g],*P_[g].children_recursive]: o.hide_render=True

RX0,RX1,RY0,RY1=2.76,3.325,1.15,3.10
FX0,FX1,FY0,FY1=1.75,4.05,.75,4.20; RES=.002
def dust_floor():
    rg=np.random.default_rng(703); nx,ny=int((FX1-FX0)/RES),int((FY1-FY0)/RES); X,Y=np.meshgrid(FX0+(np.arange(nx)+.5)*RES,FY0+(np.arange(ny)+.5)*RES)
    def nse(sc,seed):
        r=np.random.default_rng(seed); g=r.random((int((FY1-FY0)/sc)+3,int((FX1-FX0)/sc)+3)); u=(X-FX0)/sc; v=(Y-FY0)/sc; i=u.astype(int); j=v.astype(int); a=u-i; b=v-j; a=a*a*(3-2*a); b=b*b*(3-2*b)
        return (g[j,i]*(1-a)+g[j,i+1]*a)*(1-b)+(g[j+1,i]*(1-a)+g[j+1,i+1]*a)*b
    n1=.5*nse(.16,1)+.3*nse(.06,2)+.2*nse(.02,3); n2=nse(.008,4)
    dx=np.maximum(np.maximum(RX0-X,X-RX1),0); dy=np.maximum(np.maximum(RY0-Y,Y-RY1),0); ds=np.hypot(dx,dy); out=ds>0; wst=X<RX0
    d=np.where(out,(np.where(wst,1.35,.80)*np.exp(-ds/np.where(wst,.125,.075))+.45*np.exp(-ds/.018))*(.35+1.25*n1),0)
    d+=np.exp(-((X-(RX0-.085))/.022)**2)*(Y>1.25)*(Y<2.95)*(.55+.7*n1)
    up=Y>RY1; ins=up&(X>RX0)&(X<RX1); fade=np.clip(1-(Y-RY1)/1.25,0,1)**.6
    d=np.where(ins,.16*fade*(nse(.012,7)>.60)*(.6+.8*np.sin(X*410+5*nse(.3,9))**2),d)
    for xe in(RX0,RX1): d+=up*1.05*fade*np.exp(-((X-xe-.006*np.sin(Y*13))/.011)**2)*(.5+n1)
    d*=np.clip((X-FX0)/.25,0,1)*np.clip((FX1-X)/.25,0,1)*np.clip((Y-FY0)/.1,0,1); d=np.clip(d,0,1.7)
    im=np.ones((ny,nx,4),'f'); im[...,:3]=(.82+.36*n2)[...,None]*np.array([.58,.45,.31]); im[...,3]=np.clip((d*1.35+(n2-.5)*.75-.30)/.35,0,1)*np.clip(d*4,0,1)
    I=D.images.new('锯末_07-03',nx,ny,alpha=True); I.alpha_mode='CHANNEL_PACKED'; I.pixels.foreach_set(im.ravel()); I.pack()
    m=D.materials.new('锯末'); nt=m.node_tree; b_=bsdf(m); ti=nt.nodes.new('ShaderNodeTexImage'); ti.image=I; nt.links.new(ti.outputs[0],b_['Base Color']); nt.links.new(ti.outputs[1],b_['Alpha']); b_['Roughness'].default_value=.95
    nn=nt.nodes.new('ShaderNodeTexNoise'); nn.inputs['Scale'].default_value=900; tc=nt.nodes.new('ShaderNodeTexCoord'); nt.links.new(tc.outputs['Object'],nn.inputs['Vector']); bp=nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=.8; bp.inputs['Distance'].default_value=.002; nt.links.new(nn.outputs[0],bp.inputs['Height']); nt.links.new(bp.outputs[0],b_['Normal'])
    st=5; gy,gx=ny//st,nx//st; sub=lambda q: q[::st,::st][:gy,:gx]; D_=sub(d); V=np.stack([sub(X),sub(Y),.0008+np.minimum(D_,1.3)**1.5*.0042*(.6+.8*sub(n1))],-1).reshape(-1,3); ix=np.arange(gy*gx).reshape(gy,gx)
    q=np.stack([ix[:-1,:-1],ix[:-1,1:],ix[1:,1:],ix[1:,:-1]],-1).reshape(-1,4)[(np.maximum(D_[:-1,:-1],D_[1:,1:])>.01).ravel()]; o=meshobj('锯末',V.tolist(),q.tolist(),m,True); lv=np.empty(len(o.data.loops),'i'); o.data.loops.foreach_get('vertex_index',lv); p=V[lv]; o.data.uv_layers.new().data.foreach_set('uv',np.stack([(p[:,0]-FX0)/(nx*RES),(p[:,1]-FY0)/(ny*RES)],-1).astype('f').ravel())
    w=(d**1.2).ravel()+.004; n=60000; k=rg.choice(nx*ny,n,p=w/w.sum()); x=X.ravel()[k]+rg.uniform(-1,1,n)*RES; y=Y.ravel()[k]+rg.uniform(-1,1,n)*RES; z=.0008+np.minimum(d.ravel()[k],1.3)**1.5*.0042
    sz=np.exp(rg.normal(-7.35,.45,n))[:,None]; a=rg.uniform(0,6.28,n); L=np.array([(1.6,0,-.2),(-1.2,.8,-.2),(-1.0,-.9,-.1),(.1,.1,.9)])[None]*sz[...,None]*rg.uniform(.6,1.4,(n,4,3)); c,s_=np.cos(a)[:,None],np.sin(a)[:,None]
    V=np.stack([L[...,0]*c-L[...,1]*s_+x[:,None],L[...,0]*s_+L[...,1]*c+y[:,None],L[...,2]+z[:,None]+sz*.2],-1).reshape(-1,3); meshobj('木屑粒',V.tolist(),(np.arange(n)[:,None,None]*4+np.array([(0,1,3),(1,2,3),(2,0,3),(0,2,1)])[None]).reshape(-1,3).tolist(),CHIP)
    r2=random.Random(5)
    for i in range(110):
        q=D.objects.new('木屑卷',CURL[i%len(CURL)]); SC.objects.link(q); q.location=(RX0-abs(r2.gauss(.06,.07)),r2.uniform(1.2,3.0),.0045) if i%5 else (r2.uniform(2.0,2.7),r2.uniform(1.9,2.7),.0008); q.rotation_euler=[r2.uniform(0,6) for _ in range(3)]; q.scale=(r2.uniform(.6,1.3),)*3
dust_floor()

OC=empty('边角_轴'); q=P_['胶合板边角']; q.parent=OC; q.location=(0,0,.019); q.rotation_euler=(0,0,0)
A_=Vector((2.560,1.985,0)); B_=Vector((2.188,2.592,0)); YA,YB=radians(-164),radians(-135)
def ocpos(t):
    u=clamp((t-KICK)/(CLACK-KICK)); k=1-(1-u)**1.55; p=A_.lerp(B_,k); p.x+=.03*sin(pi*k); y=lerp(YA,YB-radians(26),k)
    if t>CLACK: e=t-CLACK; p+=Vector((.022,-.020,0))*(1-exp(-e*9)); y+=radians(26)*(1-exp(-e*11)*cos(e*19))
    return p,y,.0022+.0035*abs(sin(u*pi*3))*(0<u<1)*(1-u)
for f in range(1,N+2):
    t=(f-1)/FPS; p,y,h=ocpos(t); OC.location=(p.x,p.y,h); OC.rotation_euler=(radians(2.2)*sin(clamp((t-KICK)/(CLACK-KICK))*pi*3)*(KICK<t<CLACK),0,y); OC.keyframe_insert('location',frame=f); OC.keyframe_insert('rotation_euler',frame=f)

q=P_['锤子']; q.location=(2.545,2.235,0); q.rotation_euler=(0,0,2.3)
q=P_['手锯']; q.location=(2.60,1.62,.004); q.rotation_euler=(0,0,.15)

def nailpose(x,y,yaw,roll,h=0,pitch=0.):
    """render script"""
    tl=math.atan2(.0031,.050)-pitch; ax=Vector((cos(yaw)*cos(tl),sin(yaw)*cos(tl),-sin(tl))); return Vector((x,y,.0028+h))-ax*.026,(-ax).to_track_quat('Z','X')@Euler((0,0,roll)).to_quaternion()
def keyq(o,f,l,q,q0):
    if q0 and q0.dot(q)<0: q.negate()
    o.location=l; o.rotation_quaternion=q; o.keyframe_insert('location',frame=f); o.keyframe_insert('rotation_quaternion',frame=f); return q.copy()
def newnail(n,k=0): o=D.objects.new(n,NAILS[k%9]); SC.objects.link(o); o.rotation_mode='QUATERNION'; return o
r=random.Random(77); NP=[]
for x,y in [(2.36,2.36),(2.41,2.42),(2.33,2.42),(2.38,2.47),(2.45,2.38),(2.30,2.33),(2.43,2.33),(2.27,2.45),(2.47,2.47),(2.35,2.30),(2.40,2.28),(2.24,2.37),(2.20,2.31),(2.31,2.24),(2.50,2.41),(2.14,2.38),(2.42,2.20),(2.09,2.28),(2.22,2.20),(2.36,2.15),(2.02,2.42),(2.55,2.36),(2.13,2.17),(1.98,2.25),(2.62,2.12),(2.70,1.78),(2.66,2.62),(2.05,2.12)]: NP.append((x+r.uniform(-.012,.012),y+r.uniform(-.012,.012),r.uniform(0,2*pi),r.uniform(0,6)))
def hop(t,i):
    """render script"""
    h=p=sx=sy=w=0
    for k,(ts,amp) in enumerate(zip(STOMP,(.024,.011,.006))):
        R_=random.Random(i*31+k*7); a=amp*R_.uniform(.55,1.25); d=t-ts-R_.uniform(0,.018); T1=2*math.sqrt(2*a/9.8); T2=T1*.42; p1,p2,an,w1=R_.uniform(-.55,.55),R_.uniform(-.16,.16),R_.uniform(0,6.28),R_.uniform(-.7,.7)
        if d<0: continue
        if d<T1: h+=4*a*(d/T1)*(1-d/T1); p+=p1*sin(pi*d/T1)
        elif d<T1+T2: e=(d-T1)/T2; h+=4*a*.17*e*(1-e); p+=p2*sin(pi*e)
        u=clamp(d/(T1+T2)); sx+=.55*a*u*cos(an); sy+=.55*a*u*sin(an); w+=w1*(a/.02)*u
    return h,p,sx,sy,w
for i,(x,y,yaw,ro) in enumerate(NP):
    o=newnail('长钉',i); q0=None
    for f in [1]+list(range(int(F(STOMP[0]))-1,N+2)): h,p,dx,dy,w=hop((f-1)/FPS,i); q0=keyq(o,f,*nailpose(x+dx,y+dy,yaw+w,ro+w*3,h+abs(p)*.012,p),q0)

HN=newnail('长钉_主角'); END=Vector((2.185,2.078)); ST=Vector((2.262,2.262))
def hero(t):
    d=t-STOMP[0]; yaw=radians(62)
    if d<=0: return ST.copy(),yaw,0,0
    s=1-(1-clamp(d/(STOP-STOMP[0])))**2.1; p=ST.lerp(END,s); p.x+=.030*sin(pi*s); h=pt=0
    for a,b,H in((0,.150,.030),(.150,.265,.013),(.265,.335,.004)):
        if a<d<b: e=(d-a)/(b-a); h=4*H*e*(1-e); pt=.5*(H/.030)*sin(pi*e)*(1 if H<.02 else -1)
    return p,yaw-radians(74)*s,h,pt
q0=None; ro=0; pv=ST.copy()
for f in range(1,N+2):
    t=(f-1)/FPS; p,yaw,h,pt=hero(t); ro+=(p-pv).length/.0032; pv=p; q0=keyq(HN,f,*nailpose(p.x,p.y,yaw,-ro+(.35*exp(-(t-STOP)*6)*sin((t-STOP)*20) if t>STOP else 0),h+abs(pt)*.012,pt),q0)

tank=D.objects['依云水箱_Sal坐']; TW=tank.matrix_world.copy(); D.objects['水箱塑料膜'].hide_render=True; KD=.04
def sag(t):
    s=.030+.0008*nz3(t*1.3,2.,0)
    for h,a in((.95,.003),(CLACK+.05,.0085),(4.95,.003)):
        if t>=h: e=t-h; s+=a*(1-exp(-e*22))*exp(-e*2.2)*(1+.3*sin(e*17))
    e=t-STAND
    if e>-.25: s+=.006*smooth((e+.25)/.25) if e<0 else .006-.030*(1-exp(-e*15)*cos(e*21))
    return max(.002,s)
def crushkey(o,sub=0):
    me=o.data
    if sub:
        bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.subdivide_edges(bm,edges=bm.edges[:],cuts=sub,use_grid_fill=True); bm.to_mesh(me); bm.free()
    o.shape_key_add(name='基'); W1=TW.inverted()@o.matrix_world; Mi=W1.inverted(); k=o.shape_key_add(name='瘪'); k.value=0
    for i,v in enumerate(me.vertices):
        p=W1@v.co; h=clamp(p.z/.33); q=p.copy(); out=sin(pi*min(1,h*1.02))**1.3*(.55+.45*nz3(p.x*9,p.y*9,3.))+.12*sin(h*21+2*nz3(p.x*6,p.y*6,8.))*sin(pi*h)
        if abs(p.x)/.21>.93: q.x+=math.copysign(.015*out,p.x)
        if abs(p.y)/.16>.93: q.y+=math.copysign(.018*out,p.y)
        q.z-=KD*h**1.5*(.45+.95*exp(-(p.x/.13)**2-(p.y/.10)**2)); k.data[i].co=Mi@q
    bake(k,'value',lambda t: sag(t)/KD)
crushkey(tank,3)
for c in tank.children: crushkey(c,2)
def hanky():
    n=70; V=[]; Fc=[]; L=.29; low=(9,None)
    for j in range(n+1):
        for i in range(n+1):
            a,b=(i/n-.5)*L,(j/n-.5)*L; ca,sa=cos(.70),sin(.70); x=.055+a*ca-b*sa; s=.128+(a*sa+b*ca); s*=1+.04*nz3(x*9,1.,1.); x+=.012*nz3(x*12,s*12,4.); wr=.0035*abs(nz3(x*26,s*17,2.))+.007*max(0,nz3(x*13+s*9,s*6,7.))**1.2; e=.163; r=.008
            if s<e: p=(x,-s,.339+wr)
            else: u=s-e; an=min(pi/2,u/r); dn=max(0,u-r*pi/2); p=(x*(1-1.4*dn)+.055*1.4*dn,-(e+r*sin(an)+wr*.6+.0075*(1+sin(x*75+2*nz3(x*10,0,0)))*min(1,dn/.05)),.339-r*(1-cos(an))-dn+wr*cos(an))
            V.append(TW@Vector(p)); low=min(low,(V[-1].z,len(V)-1))
            if i<n and j<n: k=j*(n+1)+i; Fc.append((k,k+1,k+n+2,k+n+1))
    o=meshobj('湿手帕',V,Fc,mat('湿手帕',(.70,.70,.67),.34,bump=.3,bscale=900,wear=.18),True); sm=o.modifiers.new('厚','SOLIDIFY'); sm.thickness=.0011; crushkey(o); return V[low[1]]
TIP=hanky()
def lathe(name,P,m,n=40,parent=None):
    return meshobj(name,[(r*cos(2*pi*i/n),r*sin(2*pi*i/n),z) for r,z in P for i in range(n)],[(a*n+i,a*n+(i+1)%n,(a+1)*n+(i+1)%n,(a+1)*n+i) for a in range(len(P)-1) for i in range(n)],m,True,parent)
def bottle(loc,rz=0,lvl=.105):
    g=empty('水瓶',loc,(0,0,rz)); m=D.materials.new('瓶塑料'); nt=m.node_tree; ou=next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL'); tr=nt.nodes.new('ShaderNodeBsdfTransparent'); tr.inputs[0].default_value=(.95,.97,.98,1); lw=nt.nodes.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value=.32; gl=nt.nodes.new('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value=.06; mx=nt.nodes.new('ShaderNodeMixShader'); nt.links.new(lw.outputs['Facing'],mx.inputs[0]); nt.links.new(tr.outputs[0],mx.inputs[1]); nt.links.new(gl.outputs[0],mx.inputs[2]); nt.links.new(mx.outputs[0],ou.inputs[0])
    lathe('瓶身',[(.004,.006),(.018,.003),(.029,.001),(.032,.006)]+[(.032-.0016*(i%2),.012+i*.0068) for i in range(20)]+[(.032,.150),(.029,.166),(.021,.184),(.0135,.196),(.0125,.200),(.0148,.202),(.0148,.206),(.0125,.208),(.0125,.216)],m,48,g); lathe('瓶标',[(.0324,.058),(.0324,.092)],mat('瓶标',(.62,.70,.78),.5),48,g)
    n,R=48,9; r0=.0300; wm=mat('瓶中水',(.93,.97,1),.0,trans=1); bsdf(wm)['IOR'].default_value=1.33; rings=[(.017,.004),(.0290,.007)]+[(r0,.012+(lvl-.012)*i/6) for i in range(7)]+[(r0*(1-i/R),lvl) for i in range(1,R)]
    V=[(r*cos(2*pi*i/n),r*sin(2*pi*i/n),z) for r,z in rings for i in range(n)]; Fc=[(a*n+i,a*n+(i+1)%n,(a+1)*n+(i+1)%n,(a+1)*n+i) for a in range(len(rings)-1) for i in range(n)]
    Fc+=[tuple(range(n))[::-1],tuple((len(rings)-1)*n+i for i in range(n))]; w=meshobj('瓶中水',V,Fc,wm,True,g); w.shape_key_add(name='基'); K=[]; J=lambda x: cos(x)*exp(-x*.05)
    for nm,fn in(('圈A',lambda x,y: .0028*J(math.hypot(x,y)*520)),('圈B',lambda x,y: .0028*J(math.hypot(x,y)*520-pi/2)),('晃X',lambda x,y: .10*x),('晃Y',lambda x,y: .10*y)):
        k=w.shape_key_add(name=nm); k.slider_min=-3; k.slider_max=3; K.append(k)
        for i,v in enumerate(w.data.vertices):
            if abs(v.co.z-lvl)<1e-5: k.data[i].co.z+=fn(v.co.x,v.co.y)
    ev=[(CLACK,1.),(STAND,.9)]+[(h,1.25) for h in STOMP]; E=lambda t,q: sum(a*exp(-(t-h)*q) for h,a in ev if t>=h)
    for k,f_ in zip(K,(lambda t: E(t,3.6)*cos(t*47),lambda t: E(t,3.6)*sin(t*47),lambda t: .9*E(t,2.1)*sin(t*21),lambda t: .7*E(t,2.1)*sin(t*19+1))): bake(k,'value',lambda t,f_=f_: clamp(f_(t),-3,3))
bottle((2.60,2.60,0),.4)

wat=mat('水',(.95,.98,1),0,trans=1); bsdf(wat)['IOR'].default_value=1.33; fall=math.sqrt(2*(TIP.z-.012)/9.8)
for k,td in enumerate(DRIPS):
    o=lathe('手帕滴水',[(.0001,.0062),(.0011,.0045),(.0024,.0018),(.0029,-.0004),(.0024,-.0021),(.0012,-.0030),(.0001,-.0032)],wat,20)
    for f in range(max(1,int(F(td-.45))),int(F(td+fall))+2): t=(f-1)/FPS; e=max(0,t-td); s=max(.01,clamp((t-td+.45)/.42)**.5); o.location=(TIP.x,TIP.y,TIP.z-sag(min(t,td))*.12-.003-4.9*e*e); o.scale=(s*.95,s*.95,s*(1.15 if e<=0 else 1.)); o.keyframe_insert('location',frame=f); o.keyframe_insert('scale',frame=f)
    vis(o,max(.04,td-.42),td+fall)
    for j in range(7):
        q=lathe('溅点',[(.0001,.0008),(.0007,.0003),(.0007,-.0003),(.0001,-.0008)],wat,8); a=j*.9+k; v=.16+.05*(j%3); vz=.45+.13*(j%4); tt=2*vz/9.8
        for f in range(int(F(td+fall)),int(F(td+fall+tt))+2): e=clamp((f-1)/FPS-td-fall,0,tt); q.location=(TIP.x+cos(a)*v*e,TIP.y+sin(a)*v*e,.0015+vz*e-4.9*e*e); q.keyframe_insert('location',frame=f)
        vis(q,td+fall,td+fall+tt)
pw=lathe('滴出来的一摊',[(.0001,.0021),(.80,.0021),(.95,.0016),(1,.0004)],mat('水摊',(.030,.025,.020),.04),64); pw.location=(TIP.x,TIP.y,.0004)
for v in pw.data.vertices: a=math.atan2(v.co.y,v.co.x); k=.058*(1+.35*nz3(cos(a)*1.2,sin(a)*1.2,4.)+.12*nz3(cos(a)*4,sin(a)*4,1.)); v.co.x*=k; v.co.y*=k
for i in(0,1): bake(pw,'scale',lambda t: 1+.028*t,i)

def phone():
    g=empty('Sal的手机',(2.085,2.70,.342),(radians(9),0,radians(-4))); box('机身',(.148,.072,.0078),(0,.036,.0039),mat('手机壳',(.015,.015,.017),.3,.4),bev=.003,parent=g); meshobj('屏',[(-.069,.0035,.0081),(.069,.0035,.0081),(.069,.0685,.0081),(-.069,.0685,.0081)],[(0,1,2,3)],mat('手机屏',(.01,.01,.012),.12,emit=2.5,ecol=(.10,.26,.42)),parent=g)
    l=lamp('灯_手机光','AREA',(0,.036,.012),.4,(.50,.72,1.),.12,(pi,0,0)); l.parent=g; l.visible_camera=False; bake(g,'location',lambda t: .345-sag(t)*.75+sum(.004*exp(-(t-h)*16)*abs(sin((t-h)*30)) for h in STOMP if t>=h),2)
phone()

def dust():
    r=np.random.default_rng(73); C=[]
    def ceil(n,t,xy,sp,big,vt=(.45,1.5)):
        for _ in range(n): b=r.random()<big; C.append((xy[0]+r.normal(0,sp[0]),xy[1]+r.normal(0,sp[1]),r.uniform(2.0,2.14),r.normal(0,.10),r.normal(0,.10),0,t+abs(r.normal(0,.10 if b else .30)),r.uniform(2.2,4.5) if b else r.uniform(*vt),r.uniform(.0016,.0042) if b else r.uniform(.0007,.0018),r.uniform(-9,9),r.uniform(0,6.28)))
    for h,n in zip(STOMP,(1500,900,600)):
        for x in(1.53,2.03,2.53,3.03,3.53): ceil(n//5,h,(x,2.4),(.035,.60),.13)
    ceil(120,-1.6,(2.6,2.2),(.6,.6),0,(.25,.5)); dr=(B_-A_).normalized()
    for i in range(520):
        t0=KICK+r.uniform(0,.22); p=ocpos(t0)[0]; s=r.uniform(.3,1.5); an=r.normal(0,.55); C.append((p.x+r.normal(0,.07),p.y+r.normal(0,.05),.004,(dr.x*cos(an)-dr.y*sin(an))*s*.8,(dr.x*sin(an)+dr.y*cos(an))*s*.8,r.uniform(.2,1.5)*s**.5,t0,r.uniform(1.2,3.5),r.uniform(.0005,.0014),r.uniform(-20,20),r.uniform(0,6.28)))
    for i in range(700): C.append((r.uniform(1.95,2.72),r.uniform(1.98,2.7),.003,r.normal(0,.08),r.normal(0,.08),r.uniform(.15,.62),STOMP[i%7//5],r.uniform(1.5,3.5),r.uniform(.0004,.0011),r.uniform(-20,20),r.uniform(0,6.28)))
    base=np.array([(1,0,-.7),(-1,0,-.7),(0,1,.7),(0,-1,.7)])*.8; V=[];Fc=[];A={k:[] for k in('c','v','t0','vt','spin','ph','tf')}
    for c in C:
        k=len(V); V+=[tuple(q) for q in base*c[8]*r.uniform(.5,1.4,(4,3))]; Fc+=[(k,k+1,k+2),(k,k+3,k+1),(k,k+2,k+3),(k+1,k+3,k+2)]; K=9.8/c[7]; z=lambda t: c[2]+(c[5]+c[7])/K*(1-exp(-K*t))-c[7]*t; a,b=.03,12.
        for _ in range(40):
            m=(a+b)/2
            if z(m)>.0015: a=m
            else: b=m
        for k_,v in zip(A,(c[:3],c[3:6],c[6],c[7],c[9],c[10],b)): A[k_]+=[v]*4
    o=meshobj('梁上掉的灰',V,Fc,mat('灰',(.62,.54,.42),.95)); me=o.data
    for k,a in A.items(): ve=k in('c','v'); at=me.attributes.new(k,'FLOAT_VECTOR' if ve else 'FLOAT','POINT'); at.data.foreach_set('vector' if ve else 'value',np.array(a,'f').ravel())
    ng=D.node_groups.new('灰_公式','GeometryNodeTree'); ng.interface.new_socket('Geometry',in_out='INPUT',socket_type='NodeSocketGeometry'); ng.interface.new_socket('Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry'); nn=ng.nodes; L=ng.links.new
    gi=nn.new('NodeGroupInput'); go=nn.new('NodeGroupOutput'); tm=nn.new('GeometryNodeInputSceneTime')
    def put(n,a):
        for s,v in zip(n.inputs,a):
            if isinstance(v,(int,float)): s.default_value=v
            else: L(v,s)
        return n.outputs[0]
    def attr(n,vec=False): a=nn.new('GeometryNodeInputNamedAttribute'); a.data_type='FLOAT_VECTOR' if vec else 'FLOAT'; a.inputs[0].default_value=n; return next(s for s in a.outputs if s.enabled)
    def M(op,*a): n=nn.new('ShaderNodeMath'); n.operation=op; return put(n,a)
    XYZ=lambda *a: put(nn.new('ShaderNodeCombineXYZ'),a)
    def sep(v): n=nn.new('ShaderNodeSeparateXYZ'); L(v,n.inputs[0]); return n.outputs
    raw=M('SUBTRACT',M('SUBTRACT',tm.outputs['Seconds'],1/FPS),attr('t0')); tau=M('MINIMUM',M('MAXIMUM',raw,0.),attr('tf')); vt=attr('vt'); kk=M('DIVIDE',9.8,vt); ex=M('EXPONENT',M('MULTIPLY',M('MULTIPLY',kk,tau),-1.)); c=sep(attr('c',True)); v=sep(attr('v',True)); ph=attr('ph')
    zz=M('SUBTRACT',M('ADD',c[2],M('MULTIPLY',M('DIVIDE',M('ADD',v[2],vt),kk),M('SUBTRACT',1.,ex))),M('MULTIPLY',vt,tau)); amp=M('MULTIPLY',M('DIVIDE',.016,vt),M('MINIMUM',tau,1.))
    X_=M('ADD',M('ADD',c[0],M('MULTIPLY',v[0],tau)),M('MULTIPLY',amp,M('SINE',M('ADD',M('MULTIPLY',tau,2.6),ph)))); Y_=M('ADD',M('ADD',c[1],M('MULTIPLY',v[1],tau)),M('MULTIPLY',amp,M('COSINE',M('ADD',M('MULTIPLY',tau,2.1),ph))))
    ctr=XYZ(X_,Y_,M('MAXIMUM',zz,.0012)); vr=nn.new('ShaderNodeVectorRotate'); vr.rotation_type='EULER_XYZ'; pos=nn.new('GeometryNodeInputPosition'); L(pos.outputs[0],vr.inputs['Vector']); sp=M('MULTIPLY',tau,attr('spin')); L(XYZ(sp,ph,sp),vr.inputs['Rotation'])
    sc=nn.new('ShaderNodeVectorMath'); sc.operation='SCALE'; L(vr.outputs[0],sc.inputs[0]); L(M('GREATER_THAN',raw,0.),sc.inputs['Scale']); ad=nn.new('ShaderNodeVectorMath'); L(sc.outputs[0],ad.inputs[0]); L(ctr,ad.inputs[1])
    fly=M('MULTIPLY',M('LESS_THAN',raw,attr('tf')),M('GREATER_THAN',raw,0.)); vz=M('SUBTRACT',M('MULTIPLY',M('ADD',v[2],vt),ex),vt); sv=nn.new('GeometryNodeStoreNamedAttribute'); sv.data_type='FLOAT_VECTOR'; sv.domain='POINT'; sv.inputs['Name'].default_value='velocity'; L(gi.outputs[0],sv.inputs['Geometry']); L(XYZ(M('MULTIPLY',v[0],fly),M('MULTIPLY',v[1],fly),M('MULTIPLY',vz,fly)),next(s for s in sv.inputs if s.name=='Value' and s.enabled))
    sp_=nn.new('GeometryNodeSetPosition'); L(sv.outputs[0],sp_.inputs['Geometry']); L(ad.outputs[0],sp_.inputs['Position']); L(sp_.outputs[0],go.inputs[0]); o.modifiers.new('灰','NODES').node_group=ng
dust()

piv=D.objects['灯泡_摆轴']; bulb=D.objects['灯_裸灯泡']; E0=bulb.data.energy; z_=piv.location.z
jolt=lambda t,k=5,w=33: sum(exp(-(t-h)*k)*sin((t-h)*w) for h in STOMP if t>=h)
bake(piv,'rotation_euler',lambda t: radians(4.6*sin(t*2.62+.4)*exp(-t*.03)+3.6*jolt(t,2.0,8.)),0); bake(piv,'rotation_euler',lambda t: radians(3.2*sin(t*2.55+1.9)+2.8*jolt(t,1.9,7.3)),1); bake(piv,'location',lambda t: z_+.014*jolt(t,7,38),2)
def flick(t):
    v=1+.02*nz3(t*9,0,0)
    for h,d in zip(STOMP,(.82,.45,.30)):
        if t>=h: v*=1-d*exp(-(t-h)*15)*(.6+.4*cos((t-h)*70))
    return max(.1,v)
bake(bulb.data,'energy',lambda t: E0*flick(t)); be=bsdf(D.materials['裸灯泡'])['Emission Strength']; b0=be.default_value; bake(be,'default_value',lambda t: b0*flick(t))
l1=lamp('灯_门缝','AREA',(3.0,4.14,.07),7,(.60,.76,1.),.1); l1.data.shape='RECTANGLE'; l1.data.size=.72; l1.data.size_y=.05; l1.rotation_euler=(radians(-84),0,0); l1.visible_camera=False

POS=[(0,(3.62,.80,.46)),(1.3,(3.46,.88,.36)),(2.3,(3.06,.92,.17)),(3.1,(2.92,1.05,.10)),(3.75,(2.86,1.10,.085)),(5.2,(2.80,1.20,.080)),(6.6,(2.70,1.30,.075)),(7.6,(2.56,1.40,.062)),(8.5,(2.40,1.50,.050)),(9.2,(2.29,1.59,.042)),(10.0,(2.22,1.68,.034)),(11.0,(2.205,1.715,.030))]
LOOK=[(0,(3.02,2.15,0)),(1.3,(2.98,2.15,0)),(2.3,(2.68,2.05,0)),(3.1,(2.55,2.0,.012)),(3.72,(2.22,2.57,.040)),(5.2,(2.28,2.72,.185)),(6.7,(2.27,2.70,.20)),(7.7,(2.50,2.26,.028)),(8.5,(2.35,2.36,.014)),(9.1,(2.27,2.28,.016)),(9.9,(2.19,2.09,.012)),(11.0,(2.187,2.078,.010))]
FOC=[(0,(2.95,1.9,0)),(1.3,(2.9,1.85,0)),(2.4,(2.60,1.98,.02)),(3.15,(2.56,1.98,.02)),(3.68,(2.22,2.55,.02)),(4.5,(2.31,2.76,.20)),(6.8,(2.31,2.76,.22)),(7.6,(2.53,2.24,.02)),(8.5,(2.36,2.36,.005)),(9.0,(2.262,2.262,.01)),(9.5,(2.21,2.13,.005)),(9.95,(2.185,2.078,.004)),(11.0,(2.185,2.078,.004))]
LENS=[(0,42),(1.3,43),(2.3,52),(3.1,62),(3.75,62),(5.2,78),(7.6,84),(9.0,86),(11,92)]
def stop(t): return max(2.8,min(22,.13*path(LENS,t)**2/(50*(path(FOC,t)-path(POS,t)).length)))
camera(N,POS,LOOK,lens=LENS,fstop=[(i/2,stop(i/2)) for i in range(23)],focus=FOC,roll=[(0,-.8),(3.6,.7),(7,-.4),(11,.4)],hand=.6,seed=3,sway=(.0028,.10),bumps=[(CLACK,.03)]+[(h,.07*k) for h,k in zip(STOMP,(1,.55,.35))])

def say(who,zh,en,a,b): TX.speak(who,zh,en=en,start=F(a),dur=(b-a)*FPS)
say('Anthony','这件事怪你。','This is your fault.',.7,2.2)
say('Anthony','是你跟我说的，不会再有人打开那口棺材。','You told me nobody would ever open that box again.',2.5,5.95)
say('Sal','我怎么会知道他们半路上要停下来喝酒？',"How was I supposed to know they'd stop for a drink?",6.4,10.0)
S.cycles.sample_clamp_indirect=6; S.cycles.caustics_reflective=False; S.cycles.caustics_refractive=False
import look
look.wear(1.0,skip=('锯末','胶合板','木屑','灰'))
look.lowkey(key=['灯_裸灯泡','灯_门缝','灯_手机光'],fill=.08)
look.haze(.012,box=((0,0,0),(4.7,4.2,2.15)))
TX.finish(S.camera)
