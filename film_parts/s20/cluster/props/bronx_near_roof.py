
RF=Place('roof_foreground',px=.6,seed=3); RF.fg='roof_foreground'; RF.mm=_real_mats(RF)
RFP={}; NRF=[0]
def piece(name):
    p=sub(name,RF,NRF[0]+7); p.ctrl.location=(300+40*NRF[0],0,0); NRF[0]+=1; RFP[name]=p; return p,Msh()
def close(p,m,weld=False): m.make(p.name+'_mesh',p.col,p.ctrl,weld=weld); p.finish()
R.seed(77)

p,m=piece('rf_water_tank'); m.merge(tank_mod(True),Matrix()); close(p,m)

p,m=piece('rf_parapet'); L=4.5; h=1.05; t=.32
m.q((L,0,-4.),(-L,0,-4.),(-L,0,h),(L,0,h),'brick0',[(0,0),(9,0),(9,5.05),(0,5.05)]); m.q((-L,-t,-.02),(L,-t,-.02),(L,-t,h),(-L,-t,h),'brick1',[(0,0),(9,0),(9,h),(0,h)])
for s in(-1,1): m.q((s*L,-t if s>0 else 0,-4.),(s*L,0 if s>0 else -t,-4.),(s*L,0 if s>0 else -t,h),(s*L,-t if s>0 else 0,h),'brick0')
for k in range(12):
    x0=-L+k*.75; dz=R.uniform(-.008,.008); dy=R.uniform(-.012,.012); m.box(x0+.006,x0+.744,-t-.06+dy,.07+dy,h+dz,h+.085+dz,'stone')
grid(-L,L,-6.,-t,.25,lambda x,y:.03*nz(x*.5,y*.5)+.10*max(0,1-(-t-y)/.28)**2,'roof',lambda x,y:.62) if False else None
_SM=SM; SM=m; grid(-L,L,-6.,-t,.25,lambda x,y:.03*nz(x*.5,y*.5)+.16*max(0,1-(-t-y)/.30)**2,'roof',lambda x,y:.58); SM=_SM
for a,b in((-L+.05,-1.3),(-1.1,.9),(1.35,L-.05)): m.snowline((a,-.13,h+.08),(b,-.13,h+.08),.40,.20,seed=a,step=.06,n=12)
for a,b,w,hh in((-L,-.4,.9,.36),(.1,L,.7,.30)): m.snowline((a,-t-.30,0),(b,-t-.25,0),w,hh,seed=b*3,step=.10,n=12)
m.tube([(2.6,-1.6,-.1),(2.6,-1.6,.9)],.055,'galv',14); m.tube([(2.6,-1.6,.12),(2.6,-1.6,-.02)],[.075,.17],'roof',14); m.snowline((2.54,-1.6,.9),(2.66,-1.6,.9),.10,.06,step=.02); m.tube([(-L,-t-.05,.42),(-1.2,-t-.05,.40),(-1.15,-t-.05,.36),(-1.15,-t-.1,.02),(-1.3,-2.2,.02),(-.4,-5.9,.03)],.012,'rubber',6)
for k in range(5): m.tube([(-4+k*1.1,-t-.055,.42),(-4+k*1.1,-t-.055,.425)],.02,'galv',5)
m.tube([(-3.6,.02,h+.1),(-3.55,.05,h-.9),(-3.5,.05,-4)],.010,'rubber',5);
for k in range(11):
    x=-L+.4+k*.8; m.box(x-.09,x+.09,.0,.42,-.62,-.18,'cornice'); m.tube([(x-.09,.42,-.52),(x+.09,.42,-.52)],.06,'cornice',10)
for (y0,z0),(y1,z1) in zip([(0,-1.05),(.09,-1.0),(.09,-.70),(.16,-.64),(.18,-.18),(.46,-.12),(.50,-.02),(.58,.06),(.60,.14)],[(.09,-1.0),(.09,-.70),(.16,-.64),(.18,-.18),(.46,-.12),(.50,-.02),(.58,.06),(.60,.14),(0,.22)]): m.q((L,y0,z0),(-L,y0,z0),(-L,y1,z1),(L,y1,z1),'cornice')
m.snowline((-L,.32,.16),(L,.32,.16),.5,.16,seed=4.4,step=.07,n=12); close(p,m)

p,m=piece('rf_chimney'); m.box(-.62,.62,-.42,.42,0,2.7,'brick4');
for k,(w,z) in enumerate(((.05,2.35),(.09,2.43),(.13,2.51))): m.box(-.62-w,.62+w,-.42-w,.42+w,z,z+.082,'brick4')
m.box(-.74,.74,-.54,.54,2.70,2.80,'stone')
for x in(-.32,.08,.42): h=R.uniform(.45,.75); m.tube([(x,0,2.80),(x,0,2.80+h),(x,0,2.80+h+.01),(x,0,2.80+h+.07)],[.155,.13,.165,.165],'cornice2',18); m.tube([(x,0,2.80+h+.075),(x,0,2.80+h+.08)],.125,'dark',14)
m.box(-.70,.70,-.50,.50,0,.18,'roof'); m.snowline((-.7,.38,2.80),(.7,.38,2.80),.26,.13,seed=1.,step=.05,n=10); m.snowline((-.7,-.38,2.80),(.5,-.38,2.80),.28,.15,seed=2.,step=.05,n=10); m.snowline((-.9,.75,0),(.8,.7,0),.7,.32,seed=3.,step=.08,n=10); m.tube([(.70,.3,.1),(.68,.3,2.2),(.60,.2,3.6)],.012,'galv',5); p.steam((-.32,0,3.45),14,1.5,4.5,(.75,.2,1.0),(.05,.042,.045),.06); p.steam((.42,0,3.45),9,1.1,3.8,(.75,.2,1.0),(.045,.04,.043),.05); close(p,m)

p,m=piece('rf_antennas'); A=MODS['antenna']; m.merge(A,Matrix.Rotation(.5,4,'Z')); m.merge(A,Matrix.Translation((2.1,.8,0))@Matrix.Rotation(2.,4,'Z')@Matrix.Rotation(.09,4,'X')@Matrix.Scale(.82,4))
for x,y,a,k in((.9,-.7,2.8,1.25),(1.7,-.9,2.6,1.1),(-1.4,.3,3.3,1.3)): m.merge(MODS['dish'],Matrix.Translation((x,y,0))@Matrix.Rotation(a,4,'Z')@Matrix.Scale(k,4)); m.box(x-.35,x+.35,y-.35,y+.35,0,.09,'stone','snow')
m.tube([(-.9,-.9,0),(-.9,-.9,5.2)],[.035,.02],'galv',8); [m.tube([(-.9,-.9,4.9-k*.45),(-.9+.5*math.cos(a),-.9+.5*math.sin(a),4.9-k*.45)],.012,'galv',5) for k in range(3) for a in(.4,3.54)]; [m.tube([(-.9+.5*math.cos(a),-.9+.5*math.sin(a),4.35),(-.9+.5*math.cos(a),-.9+.5*math.sin(a),5.45)],.03,'white',8) for a in(.4,3.54)]
for a,b in(((0,0,2.),(2.1,.8,1.4)),((.9,-.7,.3),(0,0,1.)),((-1.4,.3,.3),(-.9,-.9,2.)),((0,0,1.2),(-.9,-.9,1.4))): a,b=V(a),V(b); m.tube([a.lerp(b,k/10)-Z1*1.6*(k/10)*(1-k/10) for k in range(11)],.006,'rubber',5)
close(p,m)

p,m=piece('rf_skylight'); _SM=SM; SM=m; grid(-3.5,3.5,-3,3,.22,lambda x,y:.05*nz(x*.6,y*.6),'roof',lambda x,y:.60); SM=_SM; m.merge(MODS['skylight'],Matrix.Scale(1.25,4))
for s2 in(-1,1):
    for j in range(5):
        q4=[V(v)*1.25 for v in((-1.2*s2,s2*.72,.33),(1.2*s2,s2*.72,.33),(1.2*s2,0,.91),(-1.2*s2,0,.91))]
        for r in range(2):
            vs=[q4[0].lerp(q4[1],(j+u_)/5).lerp(q4[3].lerp(q4[2],(j+u_)/5),v_) for u_,v_ in((.03,r/2+.01),(.97,r/2+.01),(.97,r/2+.49),(.03,r/2+.49))]; p.pane(*vs,(1,.60,.27),70*R.choice((.35,.7,.8,1.,1.1)),kind=2,ton=.1)
light(p,'skylight_glow','POINT',(0,0,1.75),70,(1,.60,.27),.1,2,size=.7); m.snowline((-2.2,1.35,0),(2.0,1.3,0),.9,.34,seed=5.,step=.09,n=12); m.snowline((-1.7,-1.25,0),(1.8,-1.35,0),.7,.26,seed=6.,step=.09,n=12); m.merge(MODS['vent'],Matrix.Translation((2.6,-1.6,0))); m.merge(MODS['bags'],Matrix.Translation((-2.7,-1.9,0))@Matrix.Scale(.7,4)) if False else None; close(p,m)

def rivets(m,pts,n,mat,r=.022):
    """render script"""
    n=V(n); x=n.cross(Z1 if abs(n.z)<.9 else X1).normalized(); y=n.cross(x)
    for q in pts:
        q=V(q); a=[q+(x*math.cos(k*math.pi/3)+y*math.sin(k*math.pi/3))*r for k in range(6)]; b=[q+n*r*.7+(x*math.cos(k*math.pi/3)+y*math.sin(k*math.pi/3))*r*.55 for k in range(6)]
        for k in range(6): m.q(a[k],a[(k+1)%6],b[(k+1)%6],b[k],mat,None,True)
        m.q(b[0],b[1],b[2],b[3],mat); m.q(b[3],b[4],b[5],b[0],mat)
def member(m,a,b,w,d,mat,lace=True):
    """render script"""
    a,b=V(a),V(b); L=(b-a).length; t=(b-a).normalized(); s=V((0,1,0)); u=s.cross(t); F=Matrix((( t.x,s.x,u.x,a.x),(t.y,s.y,u.y,a.y),(t.z,s.z,u.z,a.z),(0,0,0,1))); B=lambda *k:m.box(*k,mat,M4=F)
    for y in(-1,1): B(0,L,y*w/2-.012,y*w/2+.012,-d/2,d/2); [B(0,L,min(y*w/2,y*(w/2-.09)),max(y*w/2,y*(w/2-.09)),z*d/2-.012,z*d/2+.012) for z in(-1,1)]
    if lace:
        n=max(2,int(L/(w*1.0)));
        for k in range(n):
            for z in(-1,1): e=1 if k%2 else -1; m.box(-.5,.5,-.03,.03,-.006,.006,mat,M4=F@Matrix.Translation((L*(k+.5)/n,0,z*(d/2+.016)))@Matrix.Rotation(e*math.atan2(w-.08,L/n),4,'Z')@Matrix.Scale(math.hypot(w-.08,L/n),4,(1,0,0)))
    N=int(L/.22)
    for y in(-1,1): rivets(m,[F@V((.11+k*.22,y*(w/2+.012),z*(d/2-.05))) for k in range(N) for z in(-1,1)],(0,y,0),mat,.018)
p,m=piece('rf_bridge_truss'); H_=9.; bay=6.5
member(m,(-13,0,0),(13,0,0),.5,.55,'green'); member(m,(-13,0,H_),(13,0,H_),.5,.55,'green')
for k in range(5):
    x=-13+k*bay; member(m,(x,0,.2),(x,0,H_-.2),.42,.32,'green')
    if k<4: a,b=((x,0,.2),(x+bay,0,H_-.2)) if k<2 else((x,0,H_-.2),(x+bay,0,.2)); member(m,a,b,.40,.30,'green'); (a,b)=((x,0,H_-.2),(x+bay,0,.2)) if k<2 else((x,0,.2),(x+bay,0,H_-.2)); [m.box(-.5,.5,-.04,.04,-.008,.008,'green',M4=Matrix.Translation((V(a)+V(b))/2+V((0,s*.12,0)))@Matrix.Rotation(-math.atan2(b[2]-a[2],b[0]-a[0]),4,'Y')@Matrix.Scale((V(b)-V(a)).length,4,(1,0,0))) for s in(-1,1)]
    for z in(0,H_):
        for s in(-1,1):
            y=s*.275; g=[(x-.95,z),(x+.95,z)] ; e=1 if z==0 else -1; pg=[(x-1.,z-e*.27),(x+1.,z-e*.27),(x+.95,z+e*.45),(x+.35,z+e*1.0),(x-.35,z+e*1.0),(x-.95,z+e*.45)]
            for q_ in((0,1,2,5),(5,2,3,4)): m.q(*[(pg[i][0],y,pg[i][1]) for i in q_],'green')
            rivets(m,[(x-.85+i*.17,y,z+e*(-.18+j*.17)) for i in range(11) for j in range(6) if abs(-.85+i*.17)<.95-.1*max(0,j-3)*1.7],(0,s,0),'green',.022)
    m.box(x-.16,x+.16,-7.,0,-.35,.35,'green','snow'); m.box(x-.12,x+.12,-7,0,H_-.2,H_+.2,'green','snow')
for y in(-1.6,-3.2,-4.8,-6.4): m.box(-13,13,y-.07,y+.07,.30,.55,'green')
m.box(-13,13,-7.,-.9,.55,.72,'walk','bank'); m.box(-13,13,-1.05,-.9,.72,1.05,'stone','snow'); [m.tube([(-13,-.55,z),(13,-.55,z)],.03,'galv',7) for z in(1.1,1.5)]
m.snowline((-13,0,H_+.29),(-3,0,H_+.29),.46,.14,seed=3.,step=.12,n=10); m.snowline((-2.2,0,H_+.29),(13,0,H_+.29),.46,.17,seed=9.,step=.12,n=10); m.snowline((-13,.02,.29),(13,.02,.29),.44,.16,seed=12.,step=.12,n=10); close(p,m)

p,m=piece('rf_elevated_rail'); zt=8.6
for x in(-7.5,7.5):
    for y in(-3.4,3.4):
        for s in(-1,1): m.box(x-.20,x+.20,y+s*.19-.012,y+s*.19+.012,.4,zt-1.1,'green'); [m.box(x+q*.20-.012,x+q*.20+.012,y+min(s*.19,s*.10),y+max(s*.19,s*.10),.4,zt-1.1,'green') for q in(-1,1)]
        n=16
        for k in range(n): z=.5+(zt-1.7)*(k+.5)/n; [m.box(-.5,.5,-.006,.006,-.03,.03,'green',M4=Matrix.Translation((x+q*.21,y,z))@Matrix.Rotation(math.pi/2,4,'Z')@Matrix.Rotation((1 if k%2 else -1)*.85,4,'Y')@Matrix.Scale(.50,4,(1,0,0))) for q in(-1,1)]
        m.box(x-.38,x+.38,y-.38,y+.38,0,.42,'stone','bank'); m.box(x-.3,x+.3,y-.3,y+.3,.42,.47,'green')
        for s in(-1,1): m.box(-.5,.5,-.05,.05,-.05,.05,'green',M4=Matrix.Translation((x,y-s*0+(.62 if y<0 else -.62),zt-1.65))@Matrix.Rotation(math.pi/2,4,'Z')@Matrix.Rotation((-.8 if y<0 else .8),4,'Y')@Matrix.Scale(1.5,4,(1,0,0))) if s>0 else None
    m.box(x-.011,x+.011,-4.1,4.1,zt-1.15,zt-.15,'green'); [m.box(x-.17,x+.17,-4.1,4.1,z,z+.03,'green','snow') for z in(zt-1.17,zt-.16)]; [m.box(x-.15,x+.15,y-.01,y+.01,zt-1.14,zt-.16,'green') for y in np.arange(-3.9,4.,.65)]
    for s in(-1,1): rivets(m,[(x+s*.171 if False else x+s*.011,y,z) for y in np.arange(-4,4.05,.13) for z in(zt-1.06,zt-.24)],(s,0,0),'green',.018)
for y in(-3.55,-1.9,1.9,3.55):
    m.box(-7.5,7.5,y-.01,y+.01,zt-1.2,zt,'green'); [m.box(-7.5,7.5,y-.17,y+.17,z,z+.028,'green','snow') for z in(zt-1.22,zt-.012)]
    for x in np.arange(-7.1,7.2,1.18): m.box(x-.01,x+.01,y-.14,y+.14,zt-1.2,zt,'green')
    for s in(-1,1): rivets(m,[(x,y+s*.01,z) for x in np.arange(-7.4,7.45,.16) for z in(zt-1.10,zt-.10)],(0,s,0),'green',.018)
for k in range(28):
    x=-7.5+(k+.5)*15/28
    for c in(-2.7,2.7): j=R.uniform(-.05,.05); m.box(x-.11,x+.11,c-1.25+j,c+1.25+j,zt+.02,zt+.21,'wood')
for c in(-2.7,2.7):
    for r in(-.72,.72): m.box(-7.5,7.5,c+r-.036,c+r+.036,zt+.33,zt+.37,'galv'); m.box(-7.5,7.5,c+r-.009,c+r+.009,zt+.23,zt+.33,'rusty'); m.box(-7.5,7.5,c+r-.07,c+r+.07,zt+.21,zt+.23,'rusty')
    m.box(-7.5,7.5,c+1.12,c+1.26,zt+.22,zt+.34,'wood'); m.box(-7.5,7.5,c-1.26,c-1.12,zt+.22,zt+.34,'wood'); m.box(-7.5,7.5,c*1.0+(1.45 if c>0 else -1.45)-.04,c+(1.45 if c>0 else -1.45)+.04,zt+.40,zt+.52,'rusty'); m.snowline((-7.5,c,zt+.19),(7.5,c,zt+.19),1.0,.12,seed=c,step=.15,n=10)
for s in(-1,1):
    m.box(-7.5,7.5,s*4.45-.40,s*4.45+.40,zt+.12,zt+.17,'wood'); m.snowline((-7.5,s*4.45,zt+.17),(7.5,s*4.45,zt+.17),.7,.14,seed=s*9.,step=.13,n=10); [m.tube([(-7.5,s*4.82,z),(7.5,s*4.82,z)],.024,'green',6) for z in(zt+.68,zt+1.2)]; [m.tube([(x,s*4.82,zt),(x,s*4.82,zt+1.2)],.028,'green',6) for x in np.arange(-6.6,7.,1.88)]; m.snowline((-7.5,s*4.82,zt+1.22),(7.5,s*4.82,zt+1.22),.055,.045,seed=s,step=.08,n=5)
close(p,m)

p,m=piece('rf_tree_crown')
for pts,rs,k in branches(13.,424,5,.0035):
    m.tube(pts,rs,'bark',12 if k==0 else 7 if k<3 else 4 if k<4 else 3,False)
    if k in(1,2,3):
        for a,b,ra in zip(pts,pts[1:],rs):
            d=(b-a);
            if abs(d.normalized().z)<.62 and nz(a.x,a.y,a.z)>-.25: m.snowline(a+Z1*ra*.8,b+Z1*ra*.8,ra*1.7+.012,ra*.9+.018,seed=a.x*5,step=.07,n=5)
close(p,m); print('tree',len(m.f))

p,m=piece('rf_street_lamp'); m.merge(MODS['lamp'],Matrix()); light(p,'street_lamp','SPOT',(0,2.6,8.96),1500,SOD,.2,1,(0,2.6,0),.16,angle=158,blend=.55); p.lamp((0,2.6,9.0),SOD,1500,.13,1,.2,.9,bake=False); close(p,m)

p,m=piece('rf_fire_escape'); m.q((3.2,0,0),(-3.2,0,0),(-3.2,0,9.3),(3.2,0,9.3),'brick0',[(0,0),(6.4,0),(6.4,9.3),(0,9.3)]) if False else None
hs=[(x-WW_/2+3.2,x+WW_/2+3.2,f*FH+.72,f*FH+.72+WH) for f in range(3) for x in(-1.05,1.05)]; wall(m,(3.2,0),(-1,0,0),6.4,0,9.3,'brick0',hs)
for f in range(3):
    m.merge(MODS['esc' if f<2 else 'esc_top'],Matrix.Translation((0,0,f*FH)))
    for x in(-1.05,1.05): m.merge(MODS['win_plain'],Matrix.Translation((x,0,f*FH+.72))); lit=(f,x)in((1,-1.05),(2,1.05)); p.pane((x+.43,-.15,f*FH+.77),(x-.43,-.15,f*FH+.77),(x-.43,-.15,f*FH+.72+WH-.05),(x+.43,-.15,f*FH+.72+WH-.05),(1,.56,.22),34 if lit else .05,kind=2,ton=.2); (light(p,'window','AREA',(x,.03,f*FH+1.5),26,(1,.56,.22),.2,2,(x,2,f*FH+.9),.8,1.4) if lit else None)
close(p,m)
RF.finish()

src_=RFP['rf_elevated_rail']; ec=D.collections.new('bronx_elevated'); MAIN.col.children.link(ec); ee=D.objects.new('bronx_elevated',None); ec.objects.link(ee); ee.parent=MAIN.ctrl; ee.location=(0,20+CL*5-7,0)
for k in range(-6,7):
    for o in src_.col.objects:
        if o is src_.ctrl: continue
        c=o.copy(); ec.objects.link(c); c.parent=ee; c.location=(k*15,0,0)
print('roof pieces',NRF[0],round(time.time()-T0,1),'s',flush=True)

TR=D.collections.new('test_rig'); S.collection.children.link(TR)
cd=D.cameras.new('test_camera'); cam=D.objects.new('test_camera',cd); TR.objects.link(cam); S.camera=cam; cd.clip_start=.2; cd.clip_end=20000; cd.sensor_width=36; cam.rotation_mode='QUATERNION'
def az(p,a,e,l): a=math.radians(a); e=math.radians(e); return (p,tuple(V(p)+V((math.sin(a)*math.cos(e),math.cos(a)*math.cos(e),math.sin(e)))*100),l)
VW=[az((2,628,46),184.5,1,60),az((-1,505,41),183.7,1,51.5),az((-8.5,356,37),182.7,1,48.3),az((-38,126,39),180,1,47.5),((14,130,24),(0,0,3),70),((-52,170,34),(-28,95,12),50),((5,30,2.2),(-.3,0,2.6),30),((-40,60,26),(-22,8,6),45),((2,420,46),(0,0,4),60)]
RV=[('rf_water_tank',(-9,12,5.5),(0,0,5.6),42),('rf_parapet',(-5.5,-5.,2.2),(.5,.2,.8),40),('rf_chimney',(-4,6.,3.4),(0,0,2.6),42),('rf_antennas',(-3,8,2.6),(.3,0,2.5),45),('rf_skylight',(-4.2,6.,3.2),(0,0,.4),42),('rf_bridge_truss',(-15,13,6),(-1,0,5),32),('rf_elevated_rail',(-14,14,11.),(0,0,8),35),('rf_tree_crown',(-10,12,9.),(0,0,8),35),('rf_street_lamp',(-4,9,10.5),(0,1.5,8.6),50),('rf_fire_escape',(-7,8,6),(0,0,5),40)]
for n,a,b,l in RV: o=RFP[n].ctrl.location; VW.append((tuple(V(a)+o),tuple(V(b)+o),l))
for f,(a,b,l) in enumerate(VW,1):
    cam.location=a; cam.rotation_quaternion=(V(b)-V(a)).to_track_quat('-Z','Y'); cd.lens=l; cam.keyframe_insert('location',frame=f); cam.keyframe_insert('rotation_quaternion',frame=f); cd.keyframe_insert('lens',frame=f)
for n in RFP:
    o=RFP[n].ctrl.location
    if n in('rf_street_lamp',): continue
    for loc,I,c in(((7,6,1.),500,SOD),((-9,-9,9),260,(.55,.72,1.))): d=D.lights.new('test',"POINT"); d.energy=I*4*math.pi/UNIT; d.color=c; d.shadow_soft_size=.15; x=D.objects.new('test_'+n,d); TR.objects.link(x); x.location=V(loc)+o
for a in D.actions:
    for l in a.layers:
        for st in l.strips:
            for cb in st.channelbags:
                for fc in cb.fcurves:
                    for kp in fc.keyframe_points: kp.interpolation='CONSTANT'
wd=D.worlds.new('test_night'); wd.use_nodes=True; S.world=wd; q=NT(wd.node_tree); b=[n for n in q.N if n.type=='BACKGROUND'][0]; e=q.xyz(q.n('ShaderNodeTexCoord').outputs['Generated'])[2]; q.put(b.inputs[0],q.mix(q.ss(e,-.02,.22),(.0105,.0070,.0078),(.0022,.0028,.0052))); b.inputs[1].default_value=1.
S.render.engine='CYCLES'; S.cycles.samples=64; S.cycles.use_denoising=True; S.cycles.transparent_max_bounces=48; S.cycles.max_bounces=3; S.cycles.diffuse_bounces=1; S.cycles.sample_clamp_indirect=3.; S.cycles.caustics_reflective=S.cycles.caustics_refractive=False; S.view_settings.view_transform='AgX'; S.view_settings.exposure=1.45; S.render.fps=30; S.frame_start=1; S.frame_end=len(VW); S.render.resolution_x=1920; S.render.resolution_y=1080
S.frame_set(1); D.scenes.remove(TS)
for c in LC.values(): D.collections.remove(c)
for _ in range(4): D.orphans_purge(do_recursive=True)
bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=OUT,compress=True); print('saved',OUT,round(os.path.getsize(OUT)/1e6,1),'MB lights',LCOUNT[0],round(time.time()-T0,1),'s')
