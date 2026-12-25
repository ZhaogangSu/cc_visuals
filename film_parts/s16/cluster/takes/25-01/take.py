"""render script"""
import sys,os;sys.path.insert(0,os.path.dirname(os.path.dirname(os.path.abspath(__file__))));import s25lib as Z
s=Z.begin('25-01');T=Z.T
import bpy,math,random
from mathutils import Vector,noise
R=random.Random(2501);N=390;GONE=322;FLIP=208;TAU=2*math.pi
YS={'green':-.50,'silver':-1.13,'red':-1.76};FACE=(math.pi/2,0,-math.pi/2)
O=bpy.data.objects
sm=lambda x,a,b:(lambda t:t*t*(3-2*t))(max(0,min(1,(x-a)/(b-a))))
def lerp(keys,f):
    if f<=keys[0][0]:return keys[0][1]
    for (a,x),(b,y) in zip(keys,keys[1:]):
        if f<=b:t=sm(f,a,b);return x+(y-x)*t
    return keys[-1][1]
STAMP=((163,1.),(176,.8),(190,1.),(207,1.35),(266,.7),(279,.9))

cam=Z.camera([
 (1,(6.44,-.30,1.42),(6.88,-.44,1.49),50),
 (40,(6.42,-.42,1.60),(6.87,-.485,1.630),52),
 (68,(6.42,-.66,1.65),(6.87,-.73,1.645),52),
 (100,(6.42,-1.03,1.65),(6.86,-1.11,1.645),52),
 (134,(6.40,-1.20,1.66),(6.86,-1.225,1.645),52),
 (166,(6.36,-1.42,1.65),(6.86,-1.52,1.640),50),
 (200,(6.34,-1.60,1.645),(6.82,-1.70,1.640),52),
 (250,(6.38,-1.69,1.625),(6.82,-1.715,1.635),52),
 (290,(6.10,-1.80,1.62),(6.82,-1.76,1.66),46),
 (309,(5.64,-1.86,1.64),(6.82,-1.70,1.70),42),
 (322,(5.43,-1.385,1.72),(6.88,-1.30,1.82),46),
 (334,(5.45,-.93,1.80),(6.93,-1.10,1.93),52),
 (350,(5.52,-.66,1.84),(6.93,-1.07,1.965),57),
 (390,(5.62,-.52,1.86),(6.93,-1.09,1.975),62)],fstop=4,shake=.55,seed=5)
FOC=[(1,(6.88,-.42,1.42)),(34,(6.86,-.50,1.57)),(46,(6.82,-.455,1.63)),(66,(6.82,-.50,1.62)),(86,(6.86,-1.06,1.58)),(102,(6.86,-1.12,1.6)),(114,(6.81,-1.185,1.63)),(136,(6.81,-1.19,1.63)),(156,(6.86,-1.5,1.62)),(180,(6.815,-1.68,1.62)),(290,(6.815,-1.69,1.62)),(308,(6.83,-1.70,1.62)),(318,(6.3,-1.4,1.6)),(330,(6.90,-.80,1.93)),(348,(6.90,-.80,1.93)),(382,(6.92,-1.12,1.93)),(390,(6.92,-1.12,1.93))]
d=cam.data
for f in range(1,N+1):
    s.frame_set(f);p=Vector([lerp([(a,b[i]) for a,b in FOC],f) for i in range(3)]);M=cam.matrix_world;d.dof.focus_distance=max(.1,(p-M.translation).dot(M.to_quaternion()@Vector((0,0,-1))));d.dof.keyframe_insert('focus_distance',frame=f)
    d.dof.aperture_fstop=lerp([(1,4.),(300,4.),(325,2.4)],f);d.dof.keyframe_insert('aperture_fstop',frame=f)

def ring(t,a,per,tau,ph=0):return a*math.exp(-t/tau)*math.sin(TAU*t/per+ph) if t>0 else 0
def hits(f,a,per,tau,dl=0):return sum(ring(f-h-dl,a*g*(1 if i%2 else -1),per*(1+.06*(i%3)),tau) for i,(h,g) in enumerate(STAMP))
def shock(f,tau=5):return sum(g*math.exp(-(f-h)/tau) for h,g in STAMP if f>=h)

import numpy as np
for o in bpy.data.collections['礼服'].objects:
    if o.type!='MESH' or o.name=='亮片_原件' or o.data.shape_keys:continue
    a=np.empty(len(o.data.vertices)*3,'f');o.data.vertices.foreach_get('co',a);a=a.reshape(-1,3);z=np.maximum(0,-a[:,2]-.12);o.shape_key_add(name='Basis');b=a.copy();b[:,0]+=.12*(z/1.38)**1.7;o.shape_key_add(name='拖').data.foreach_set('co',b.ravel())
    for nm,ph in(('纹',0),('纹2',1.57)):
        b=a.copy();u=np.minimum(1,z/.35);b[:,0]+=.007*u*np.sin(a[:,2]*13+ph);b[:,1]+=.013*u*np.sin(a[:,2]*11+a[:,0]*9+ph);o.shape_key_add(name=nm).data.foreach_set('co',b.ravel())
    for q in o.data.shape_keys.key_blocks[1:]:q.slider_min=-3;q.slider_max=3;q.value=0

KS=('green','silver','red');YE=(-.80,-1.105,-1.41);GAP=.0125;ARM=.235
th=[.21,-.16,.24];om=[0.,.012,0.];W=[(TAU/p)**2 for p in(34.,36.,37.5)];SUB=12;SIM={};KNOCK=[]
for f in range(GONE-6,N+2):
    SIM[f]=list(th)
    for _ in range(SUB):
        for i in range(3):om[i]+=(-W[i]*th[i]-.030*om[i])/SUB;th[i]+=om[i]/SUB
        for i in(0,1):
            g=GAP+ARM*(th[i]-th[i+1])
            if g<0:
                rv=om[i+1]-om[i];fix=-g/ARM/2+1e-5;th[i]+=fix;th[i+1]-=fix
                if rv>0:
                    j=rv*(1+.72)/2;om[i]+=j;om[i+1]-=j
                    if rv>.004:KNOCK.append((f,i,round(rv,3)))
print('KNOCK',KNOCK)
for n,(k,ha,hd) in enumerate((('green',.016,3),('silver',.022,2),('red',.040,0))):
    h=O['HG_'+k];tg=O['TG_'+k];ks=[]
    for o in O:
        if o.name.startswith(('礼服_'+k,'领边_'+k)) or (k=='silver' and o.name=='亮片_银裙') or (o.name.startswith('吊牌') and o.name.split('.')[0].endswith('_'+k)):
            if o.type=='MESH' and o.data.shape_keys and o.data.shape_keys not in ks:ks.append(o.data.shape_keys)
            for f,v in((1,False),(GONE,True)):o.hide_render=v;o.keyframe_insert('hide_render',frame=f)
    sd=ord(k[0]);y0=h.location.y;z0=h.location.z
    sw=lambda f:.008*math.sin(TAU*f/82+sd)+.004*math.sin(TAU*f/37+sd*2)+hits(f,ha,36+n,26,hd)
    for f in range(1,N+1):
        if f==GONE:
            for q in('rotation_euler','location'):h.keyframe_insert(q,frame=f-.51)
        if f<GONE:
            a=sw(f);bz=shock(f-hd,3.2)*.0016*math.sin((f-hd)*2.6);tw=.03*math.sin(TAU*f/110+sd)+hits(f,ha*1.3,47,28,hd);h.rotation_euler=(a+shock(f-hd,4)*.006*math.sin(f*2.9),.012*math.sin(TAU*f/64+sd)+hits(f,ha*.5,24,16,hd),tw);h.location=(h.location.x,y0,z0+abs(bz))
        else:
            kn=sum(ring(f-q,.05*min(1,rv*14)*(1 if n==i else -1),9,8) for q,i,rv in KNOCK if n in(i,i+1));h.rotation_euler=(SIM[f][n],ring(f-GONE+8,.05,29,30,n),ring(f-GONE+8,.16*(1,-.8,1.1)[n],61,60,.7*n)+kn*.7+(-.62,-.55,-.66)[n]);h.location=(h.location.x,YE[n],z0)
        h.keyframe_insert('rotation_euler',frame=f);h.keyframe_insert('location',frame=f)
        if f==GONE:h.keyframe_insert('rotation_euler',frame=f-.5);h.keyframe_insert('location',frame=f-.5)
        if f<=GONE:
            lag=sw(max(1,f-7))-sw(f)
            for q in ks:
                for nm,v in(('拖',lag*9),('纹',.45*math.sin(TAU*f/70+sd)+hits(f,.34,15,16,hd+2)),('纹2',.45*math.cos(TAU*f/70+sd)+hits(f,.30,17,16,hd+3))):
                    b=q.key_blocks[nm];b.value=max(-3,min(3,v));b.keyframe_insert('value',frame=f)
            t2=.28*math.sin(TAU*f/104+{'green':-1.9,'silver':-.6,'red':1.6}[k])*(1 if k!='red' else 1-sm(f,185,205));t1=.05*math.sin(TAU*f/41+sd)+hits(f,.085,17,14,hd+1)-sw(f)
            if k=='red' and f>FLIP:u=f-FLIP;t2+=math.pi*(1-math.exp(-u/8.5)*math.cos(u*.20))*sm(u,0,5)+.07*math.sin(u*.075)
            tg.rotation_euler=(math.pi/2-.03-shock(f-hd-1,7)*.05*(1+math.sin(f*1.3)),t1,t2);tg.keyframe_insert('rotation_euler',frame=f)

def area(n,l,di,c,x,y,spread=180):
    L=bpy.data.lights.new(n,'AREA');L.shape='RECTANGLE';L.size=x;L.size_y=y;L.color=c;L.spread=math.radians(spread);o=O.new(n,L);s.collection.objects.link(o);o.location=l
    o.rotation_euler=Vector(di).to_track_quat('-Z','Y').to_euler();o.visible_camera=False;return o
WARM=(1,.60,.27);COLD=(.36,.58,1)
slit=area('光_门缝',(6.35,-.2,1.62),(1,-.80,-.04),WARM,.035,1.5,9)
cold=area('光_冷顶',(6.60,-1.1,2.72),(0,0,-1),COLD,.10,2.3,110);cold.rotation_euler=(0,math.radians(-6),0);cold.data.energy=1.5
rim=area('光_冷侧',(6.80,-2.33,1.5),(-.02,1,.02),COLD,.22,1.3,110);rim.data.energy=.8
rim2=area('光_冷侧北',(6.78,-.12,1.55),(-.02,-1,0),COLD,.22,1.3,110);rim2.data.energy=.35
coat=area('光_大衣',(4.7,-.9,1.75),(1,-.42,-.12),WARM,.06,.6,20);coat.data.energy=.9
door=area('光_门开',(6.30,-.30,1.72),(1,-.70,-.02),WARM,.05,1.5,9)
for f in range(1,N+1):
    y=.10+lerp([(1,-.09),(46,-.20),(74,-.40),(104,-.80),(138,-.94),(172,-1.30),(200,-1.40),(N,-1.40)],f)+.010*math.sin(TAU*f/67)+shock(f,5)*.012*math.sin(f*2.1)
    e=2.3*(1+.05*noise.noise((f*.11,1,2)))*(1+.35*shock(f,4)*math.sin(f*2.1))*(1-sm(f,312,320));slit.location.y=y;slit.data.energy=max(0,e);slit.keyframe_insert('location',frame=f);slit.data.keyframe_insert('energy',frame=f)

    w=lerp([(1,.06),(338,.06),(382,1.1)],f);on=sm(f,314,322);door.data.size=w;door.location.y=-.13-w*.47;door.data.energy=on*(1.6+17*(w/1.1)**.95)*(1+.04*noise.noise((f*.13,5,2)))
    door.data.keyframe_insert('size',frame=f);door.data.keyframe_insert('energy',frame=f);door.keyframe_insert('location',frame=f)
Z.narr('25-03_nar');Z.say('25-04_xy');Z.say('25-04_him')

def dust(n,cnt,x0,x1,y0,y1,z0,z1,sd):
    r=random.Random(sd);V=[];F=[]
    for _ in range(cnt):
        p=Vector((r.uniform(x0,x1),r.uniform(y0,y1),r.uniform(z0,z1)));q=.00022*r.uniform(.6,2.0);i=len(V);V+=[p+Vector(v)*q for v in((1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1))];F+=[(i+a,i+b,i+c) for a,b,c in((0,2,4),(2,1,4),(1,3,4),(3,0,4),(2,0,5),(1,2,5),(3,1,5),(0,3,5))]
    m=bpy.data.meshes.new(n);m.from_pydata(V,[],F);w=bpy.data.materials.get('浮灰') or bpy.data.materials.new('浮灰');w.use_nodes=True;m.materials.append(w);o=O.new(n,m);s.collection.objects.link(o);o.visible_shadow=False;return o
for i in range(4):
    o=dust(f'浮灰{i}',150,6.0,6.84,-2.2,0,1.2,2.0,i)
    for f in range(1,N+20,12):o.location=(.03*math.sin(f/50+i),.05*math.sin(f/70+i*2)+f*.00012*(i-1.5),.03*math.sin(f/60+i*3)-f*.00015*(i%2+.4));o.keyframe_insert('location',frame=f)
src=bpy.data.meshes.get('亮片')
for i in range(9):
    o=O.new(f'落片{i}',src);s.collection.objects.link(o);r=random.Random(90+i);o.scale=(1.7,)*3;y0=-1.13+r.uniform(-.24,.24);x0=6.86-r.uniform(0,.12);z0=1.92+r.uniform(-.25,.12);t0=GONE-6+r.uniform(0,40);v=r.uniform(.0052,.0085)
    for f in range(GONE,N+2,2):
        t=max(0,f-t0);o.location=(x0,y0+.035*math.sin(t*.16+i),z0-v*t+.012*math.sin(t*.32+i));o.rotation_euler=(t*.21+i,t*.13*(1 if i%2 else -1),t*.09);o.keyframe_insert('location',frame=f);o.keyframe_insert('rotation_euler',frame=f)
    for f,h in((1,True),(GONE,False)):o.hide_render=h;o.keyframe_insert('hide_render',frame=f)
s.view_settings.exposure=1.3;s.frame_set(1)
import look
look.wear(.9,skip=('真丝','丝绒','亮片','吊牌','衣架木','衣架缎面','里衬','浮灰','银裙','棉绳'))
look.haze(.018,box=((5.2,-2.3,.9),(7.0,-.1,2.6)))
Z.finish(cam)
