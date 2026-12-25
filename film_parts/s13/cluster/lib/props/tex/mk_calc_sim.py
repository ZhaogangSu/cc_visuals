"""render script"""
import sys,os,math,random
import numpy as np
H=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[H,H+'/..']; GEO=os.environ.get('CALC_GEO','/tmp/calc_geo.npz')
if '--' in sys.argv:
    import bpy; import calculator as CA
    e=CA.build(); bpy.context.view_layer.update(); o_={}
    for n in CA.PARTS:
        o=CA.kid(e,n); iv=o.matrix_world.inverted(); o_['R_'+n]=np.array(o.matrix_world); o_['V_'+n]=np.array([(iv@q.matrix_world@v.co)[:] for q in[o]+list(o.children_recursive) if q.type=='MESH' and '漏' not in q.name for v in q.data.vertices])
    np.savez(GEO,**o_); print('查 导出',len(CA.PARTS)); sys.exit()
import mujoco
import types; sys.modules.setdefault('bpy',types.ModuleType('bpy'))
from mk_calc import KEYS
PR=[(-200,16.6),(-97,17.2),(40,25.2),(45,25.9),(91,34.3),(96,34.7),(200,34.7)]
def zt(y):
    for (a,p),(b,q) in zip(PR,PR[1:]):
        if y<=b: return p+(q-p)*(y-a)/(b-a)
PARTS=['前壳','后壳','胶垫','线路板','液晶','电池','弹片_正','弹片_负',*[f'螺丝_{i}' for i in range(4)],*[f'键_{i}' for i in range(25)],*[f'碎片_{i}' for i in range(10)]]; IX={n:i for i,n in enumerate(PARTS)}
CFG={'floor':dict(rot=(-1.0311,.4221,-.9393),v=(.8089,.1195,-4.5),w=(5.829,2.6858,.8395),n=100,keep=6,seed=20,cr=(.0016,.35),ks=(.4,1.25)),
     'table':dict(rot=(.34,-.18,.1),v=(.25,.08,-2.2),w=(-1.6,1.5,.3),n=90,keep=15,seed=4,cr=(.0016,.5),ks=(.25,.75))}
def eul(r):
    (a,b,c)=r; ca,sa,cb,sb,cc,sc=math.cos(a),math.sin(a),math.cos(b),math.sin(b),math.cos(c),math.sin(c)
    return np.array([[cc,-sc,0],[sc,cc,0],[0,0,1]])@np.array([[cb,0,sb],[0,1,0],[-sb,0,cb]])@np.array([[1,0,0],[0,ca,-sa],[0,sa,ca]])
def m2q(R): q=np.zeros(4); mujoco.mju_mat2Quat(q,np.asarray(R,float).ravel()); return q
def q2m(q): R=np.zeros(9); mujoco.mju_quat2Mat(R,np.asarray(q,float)); return R.reshape(3,3)
B={}
zs=lambda y:8.95+(y+100)/200*5
b=[((-68,-100,zs(-99)),(68,-98,16)),((-68,98,zs(99)),(68,100,33))]+[((sx*74-1,y,zs(y+9)-.2),(sx*74+1,y+19.4,zt(y)-3)) for sx in(-1,1) for y in(-97,-77.6,-58.2,-38.8,-19.4,0,19.4,38.8,58.2,77.6)]
for i in range(6): x=-66.5+26.6*i; b+=[((x-1.6,-93+j*20.4,zt(-83+j*20.4)-2.6),(x+1.6,-72.6+j*20.4,zt(-83+j*20.4))) for j in range(6)]
for y in(-93,-68.75,-44.25,-19.75,4.75,30): b.append(((-70,y-1.9,zt(y)-2.8),(70,y+1.9,zt(y))))
b+=[((-73,88,31),(73,98,34.6)),((-73,47,24.2),(73,53,27)),((-73,53,26),(-60,88,31)),((60,53,26),(73,88,31))]; B['前壳']=(85,b)
B['后壳']=(75,[((-70,-95,.6),(70,60,3.6)),((-70,92.5,.6),(70,95,3.6)),((-70,60,.6),(-34,92,3.6)),((34,60,.6),(70,92,3.6)),((-31,61,.6),(31,91,3.2)),((-75,-94,5),(-73,94,8.6)),((73,-94,5),(75,94,8.6)),((-68,-100,5),(68,-98,8)),((-68,98,5),(68,100,13)),((-32,59.5,3.6),(32,61,12)),((-32,91,3.6),(32,92.5,12))])
s_=8/137; B['胶垫']=(24,[((-68,y,s_*(y+10)-1),(68,y+20,s_*(y+10))) for y in(-61,-41,-20,0,20,41)])
B['线路板']=(45,[((-70,y,s_*(y+10.8)-1.2),(70,y+21.6,s_*(y+10.8))) for y in(-65,-43.4,-21.8,0,21.6,43.2)]+[((47,47,-5),(53,53,1)),((-58,5,-6.8),(-52,11,-1))])
B['液晶']=(22,[((-59.5,-14,-2.1),(59.5,14,0))]); B['电池']=(18,None)
B['弹片_正']=(2.5,[((-1.7,-3.8,-6),(.4,3.8,9))]); B['弹片_负']=(2,[((-.2,-5.4,-6.4),(6,5.4,6))])
for i in range(4): B[f'螺丝_{i}']=(1.5,None)
for i,k in enumerate(KEYS): B[f'键_{i}']=(4.2,[((-k[3]/2+.25,-k[4]/2+.25,-3),(k[3]/2-.25,k[4]/2-.25,2.2)),((-k[3]/2+1.6,-k[4]/2+1.6,2.2),(k[3]/2-1.6,k[4]/2-1.6,4.9))])
def run(kind,**kw):
    C={**CFG[kind],**kw}; r=random.Random(C['seed']); G=np.load(GEO); rest={}; LV={}
    for n in PARTS: rest[n]=G['R_'+n]; LV[n]=G['V_'+n]
    for i in range(10): v=LV[f'碎片_{i}']; a,c=v.min(0)*1000,v.max(0)*1000; B[f'碎片_{i}']=(1.2 if i<4 else .4,[(a*.8,c*.8)])
    R=eul(C['rot']); A=np.concatenate([(LV[n]@rest[n][:3,:3].T+rest[n][:3,3])@R.T for n in('前壳','后壳')]); k=A[A[:,2].argmin()]; hit=np.eye(4); hit[:3,:3]=R; hit[:3,3]=-k
    for i in range(10): rest[f'碎片_{i}']=np.linalg.inv(hit)@np.array([[1,0,0,r.uniform(-.03,.03)],[0,1,0,r.uniform(-.03,.03)],[0,0,1,.012+.007*i],[0,0,0,1.]])
    X=[f'<mujoco><option timestep="0.00025" gravity="0 0 -9.81" integrator="implicitfast" cone="elliptic" impratio="5"/><size memory="200M"/><default><geom solref="{C["cr"][0]} {C["cr"][1]}" solimp=".95 .99 .0005" friction=".5 .003 .0006" condim="4"/></default><worldbody><geom name="g" type="plane" size="8 8 .1" friction=".62 .004 .0009" contype="3" conaffinity="3"/>']
    for n in PARTS:
        m=hit@rest[n]; q=m2q(m[:3,:3]); p=m[:3,3]; w,bx=B[n]; X.append(f'<body name="{n}" pos="{p[0]} {p[1]} {p[2]}" quat="{q[0]} {q[1]} {q[2]} {q[3]}"><freejoint/>')
        if bx is None:
            X.append(f'<geom type="cylinder" size=".00725 .0242" euler="0 90 0" mass="{w/1000}"/>' if n=='电池' else f'<geom type="cylinder" size=".0014 .0042" pos="0 0 .0055" mass="{w/2000}" contype="2" conaffinity="2"/><geom type="cylinder" size=".0027 .0005" pos="0 0 .0002" mass="{w/2000}" contype="2" conaffinity="2"/>')
        else:
            V=[np.prod(np.subtract(c,a)) for a,c in bx]
            for (a,c),v in zip(bx,V): s=np.subtract(c,a)/2000; o=np.add(a,c)/2000; X.append(f'<geom type="box" size="{max(s[0],.0003)} {max(s[1],.0003)} {max(s[2],.0003)}" pos="{o[0]} {o[1]} {o[2]}" mass="{w/1000*v/sum(V)}"/>')
        X.append('</body>')
    X.append('</worldbody><equality>'); ks=list(range(25)); r.shuffle(ks); keep=ks[:C['keep']]; W=[]
    def tie(a,b_,t): X.append(f'<weld body1="{a}" body2="{b_}" solref=".002 1"/>'); W.append(t)
    tie('后壳','前壳',.004); tie('胶垫','前壳',.012); tie('线路板','前壳',.030 if kind=='floor' else 9); tie('液晶','前壳',.022 if kind=='floor' else 9); tie('电池','后壳',.006); tie('弹片_正','后壳',.008); tie('弹片_负','后壳',.010)
    for i in range(4): tie(f'螺丝_{i}','后壳',.005+.004*i if (kind=='floor' or i<2) else 9)
    for i in range(25): tie(f'键_{i}','前壳',9 if i in keep else r.uniform(.002,.03) if r.random()<.55 else r.uniform(.05,.35)*C['ks'][1])
    dmp=np.array([.6 if n[0] in '键碎螺弹' else .15 for n in PARTS])
    X.append('</equality></mujoco>'); M=mujoco.MjModel.from_xml_string(''.join(X)); d=mujoco.MjData(M); v,w=np.array(C['v']),np.array(C['w'])
    for j,n in enumerate(PARTS):
        q=d.qpos[7*j:7*j+7]; d.qvel[6*j:6*j+3]=v+np.cross(w,q[:3]-hit[:3,3]); d.qvel[6*j+3:6*j+6]=q2m(q[3:]).T@w
        if n.startswith('碎片'): d.qvel[6*j:6*j+3]=[r.gauss(v[0]*.7,.9),r.gauss(0,1.0),r.uniform(.6,2.4)]; d.qvel[6*j+3:6*j+6]=[r.gauss(0,30) for _ in range(3)]
    mujoco.mj_forward(M,d); bad={}
    for c in d.contact[:d.ncon]:
        a,b_=[mujoco.mj_id2name(M,mujoco.mjtObj.mjOBJ_BODY,M.geom_bodyid[g]) or '地' for g in c.geom]
        if c.dist<-.00015: bad[(a[:2],b_[:2])]=min(bad.get((a[:2],b_[:2]),0),round(c.dist*1000,2))
    print('开头就挤在一起的',bad)
    N=C['n']; h=M.opt.timestep; NP=len(PARTS); pp=np.zeros((N,NP,3)); qq=np.zeros((N,NP,4)); low=0; LW={}; hits=[]; lastv=None; t=0; ev=[]; prev={}
    for f in range(N):
        while t<f/30-1e-9:
            mujoco.mj_step(M,d); t+=h
            d.qvel[:]*=1-np.repeat(dmp,6)*h*np.repeat((d.qpos[2::7]<.03),6)*4
            for i,x in enumerate(W):
                if t>x and d.eq_active[i]: d.eq_active[i]=0
            if int(t/h)%8==0:
                for k_ in range(d.ncon):
                    c=d.contact[k_]
                    if 0 in c.geom:
                        g=c.geom[1] if c.geom[0]==0 else c.geom[0]; j=M.geom_bodyid[g]-1
                        fo=np.zeros(6); mujoco.mj_contactForce(M,d,k_,fo);
                        if fo[0]>3*M.body_mass[j+1]*9.81*4 and t-prev.get(j,-1)>.05: ev.append((j,t,min(1,(fo[0]*.0025)**.5)))
                        if fo[0]>1e-3: prev[j]=t
        if t>1.6: d.qvel[:]*=.80
        for j,n in enumerate(PARTS):
            p,q=d.qpos[7*j:7*j+3].copy(),d.qpos[7*j+3:7*j+7]; z=(LV[n]@q2m(q)[2]).min()+p[2]
            if z<0: p[2]-=z; low=min(low,z); LW[n]=min(LW.get(n,0),round(z*1000,1))
            pp[f,j]=p; qq[f,j]=q
    sp=np.linalg.norm(np.diff(pp,axis=0),axis=2)*30; dq=1-np.abs((qq[1:]*qq[:-1]).sum(2)); mv=(sp>.01)|(dq>2e-6); end=0
    for j in range(NP):
        k=np.nonzero(mv[:,j])[0]; k=(k.max()+1) if len(k) else 0; pp[k:,j]=pp[k,j]; qq[k:,j]=qq[k,j]; end=max(end,k)
    al=[(LV[n]@q2m(qq[-1,j])[2]).min()+pp[-1,j,2] for j,n in enumerate(PARTS)]
    nm={'键':'按键蹦在地上，小塑料粒','螺':'螺丝落地，细脆','电':'电池落地，沉，滚','弹':'弹片叮的一声','前':'前壳落地','后':'后壳落地','线':'线路板拍下来','胶':'胶垫闷响','液':'液晶玻璃片落地，脆'}
    S=[('计算器一角砸在地上，塑料壳开裂' if kind=='floor' else '计算器砸在桌面，壳子一声空响',0,1.)]+sorted([(nm[PARTS[j][0]],round(t*30),float(a)) for j,t,a in ev if PARTS[j][0]!='碎' and t>.02],key=lambda x:x[1])

    a=-math.atan2(pp[-1,0,1],pp[-1,0,0]); Z=np.array([[math.cos(a),-math.sin(a),0],[math.sin(a),math.cos(a),0],[0,0,1]]); qz=np.array([math.cos(a/2),0,0,math.sin(a/2)]); pp=pp@Z.T; w0,x0,y0,z0=np.moveaxis(qq,2,0); c_,s_z=qz[0],qz[3]; qq=np.stack([c_*w0-s_z*z0,c_*x0-s_z*y0,c_*y0+s_z*x0,c_*z0+s_z*w0],2); v=Z@v; w=Z@w; hit=hit.copy(); hit[:3,:3]=Z@hit[:3,:3]; hit[:3,3]=Z@hit[:3,3]
    rad=np.hypot(pp[-1,:,0],pp[-1,:,1]); print(kind,'散开',rad.max().round(2),'中位',np.median(rad).round(2),'停在',end,'最高飞',pp[:,:,2].max().round(2),'压进地',round(low*1000,2),'毫米 响',len(S)); print(' 压地最深',dict(sorted(LW.items(),key=lambda x:x[1])[:6])); print(' 停下离地的',{n:round(a*1000,1) for n,a in zip(PARTS,al) if a>.0012})
    for n in('前壳','后壳','胶垫','线路板','液晶','电池'): j=IX[n]; print('  ',n,pp[-1,j].round(3),'朝上 %.2f'%q2m(qq[-1,j])[2,2])
    print('  键离原点',np.sort(rad[IX['键_0']:IX['键_0']+25]).round(2),'留在壳上',len(keep))
    return {kind+'_p':pp.astype('float32'),kind+'_q':(qq*32767).round().astype('int16'),kind+'_rest':np.array([rest[n] for n in PARTS]),kind+'_hit':hit,kind+'_v':v,kind+'_w':w,kind+'_end':end,kind+'_sn':np.array([x[0] for x in S]),kind+'_sf':np.array([x[1] for x in S]),kind+'_sa':np.array([x[2] for x in S])}
if __name__=='__main__':
    F=H+'/../calc_smash.npz'; o=dict(np.load(F)) if os.path.exists(F) else {}
    for k in sys.argv[1:] or CFG: o.update(run(k)); np.savez_compressed(F,**o)
