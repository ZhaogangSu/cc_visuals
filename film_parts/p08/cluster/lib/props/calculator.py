"""render script"""
import bpy,os,sys,math,random
import numpy as np
from mathutils import Vector,Matrix,Quaternion
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[p for p in(HERE,HERE+'/tex') if p not in sys.path]
import pk13 as K
from mk_calc import W,H,KEYS,LENS,WIN,COL,BODY
mm=.001; D=bpy.data
S_=lambda c:tuple((v/255/12.92 if v<10 else ((v/255+.055)/1.055)**2.4) for v in c)

PR=[(-200,16.6),(-97,17.2),(40,25.2),(45,25.9),(91,34.3),(96,34.7),(200,34.7)]
def zt(y):
    for (a,p),(b,q) in zip(PR,PR[1:]):
        if y<=b: return p+(q-p)*(y-a)/(b-a)
    return PR[-1][1]
zs=lambda y:8.6+(y+100)/200*5.0
CUT=[-97,40,45,91,96]; R0=9
def ring(i,z,n=6): return [(x,y,z(y) if callable(z) else z) for x,y in K.rr(W-2*i,H-2*i,max(1.2,R0-i),0,0,n,CUT)]
SL=math.atan2(34.3-25.9,46)
def seg(ch):
    return {'0':'abcdef','1':'bc','2':'abged','3':'abgcd','4':'fgbc','5':'afgcd','6':'afgedc','7':'abcf','8':'abcdefg','9':'abcfgd','E':'afged','-':'g','r':'eg','o':'cdeg','.':'p'}.get(ch,'')
def digits(txt,name,mat,par,ghost=False):
    """render script"""
    b=K.B(); w,h,t=6.0,7.0,1.55; p=9.05; s=txt.replace(' ','').rjust(12)[-12:] if not ghost else '8'*12
    for i,ch in enumerate(s):
        x0=(i-6)*p+1.2;
        for g in seg(ch):
            if g=='p': continue
            c,l,hz={'a':((w/2,2*h),w,1),'g':((w/2,h),w,1),'d':((w/2,0),w,1),'f':((0,1.5*h),h,0),'e':((0,.5*h),h,0),'b':((w,1.5*h),h,0),'c':((w,.5*h),h,0)}[g]; a=l/2-.28; k=t/2
            P=[(-a,0),(-a+k,-k),(a-k,-k),(a,0),(a-k,k),(-a+k,k)]; P=[(u,v) if hz else (-v,u) for u,v in P]; Q=[(x0+c[0]+u+.10*(c[1]+v),c[1]+v-h) for u,v in P]; b.add([(x,y,1.0) for x,y in Q],[tuple(range(6))],0,False)
        if not ghost and ch!=' ' and i==11: Q=[(x0+w+1.5+u,-h-.5+v) for u,v in((-.7,-.7),(.7,-.7),(.8,.7),(-.6,.7))]; b.add([(x,y,1.0) for x,y in Q],[(0,1,2,3)],0,False)
    if not b.V: b.add([(0,0,.2),(.01,0,.2),(0,.01,.2)],[(0,1,2)])
    o=b.obj(name,mat,par,wn=False,weld=0,ang=3); o.visible_shadow=not ghost; return o
def _mats():
    m=K.once; body=S_(BODY)
    return dict(body=m('计_壳',lambda:K.worn('计_壳',body,.52,'calc_top.jpg','calc_top_r.jpg',grain=(3200,.16),edge=(.45,(.56,.52,.42)),dirt=.8)),
     back=m('计_后壳',lambda:K.worn('计_后壳',S_((132,127,113)),.58,None,None,grain=(2400,.3),edge=(.4,(.5,.47,.39)),dirt=.8,seed=1)),
     bot=m('计_底',lambda:K.worn('计_底',S_((132,127,113)),.58,'calc_bot.jpg',None,facing=False,grain=(2400,.2),edge=(.3,(.5,.47,.39)),seed=1)),
     inn=m('计_壳里',lambda:K.worn('计_壳里',S_((150,146,132)),.42,grain=(900,.05),dirt=.35,dust=.15,edge=(.1,(.5,.5,.45)))),
     **{f'k{c}':m('计_键'+c,lambda c=c:K.worn('计_键'+c,S_(COL[c]),.46,'calc_top.jpg','calc_top_r.jpg',grain=(3000,.10),edge=(.55,tuple(min(1,v*2.2+.03) for v in S_(COL[c]))),dirt=.6,sss=.04)) for c in 'dgo'},
     lens=m('计_屏罩',lambda:K.clear('计_屏罩',(.96,.96,.92),.05,.16,.30,.35,.12,seed=2)),
     mask=m('计_屏黑框',lambda:K.worn('计_屏黑框',(.006,.006,.0065),.3,'calc_top.jpg',None,grain=(800,.0),edge=(0,(0,0,0)),dirt=0,dust=0,finger=0)),
     lcd=m('计_液晶底',lambda:K.worn('计_液晶底',(.205,.225,.165),.55,grain=(5200,.25),edge=(0,(0,0,0)),dirt=.25,dirtc=(.05,.05,.03),dust=.05,var=.10,finger=0,scratch=0,ao=2)),
     gls=m('计_液晶玻璃边',lambda:K.flat('计_液晶玻璃边',(.10,.13,.11),.12)),
     seg=m('计_液晶字',lambda:K.flat('计_液晶字',(.012,.014,.017),.35)), gho=m('计_液晶残影',lambda:_ghost()),
     pcb=m('计_线路板',lambda:K.worn('计_线路板',(.11,.055,.015),.4,'calc_pcb.jpg',None,edge=(.2,(.3,.2,.08)),grain=(600,.05),dirt=.2,dust=.1)),
     rub=m('计_胶垫',lambda:K.worn('计_胶垫',(.34,.34,.31),.62,grain=(900,.04),edge=(0,(0,0,0)),dirt=.3,sss=.25,var=.08)),
     met=m('计_弹片',lambda:K.worn('计_弹片',(.62,.60,.55),.3,metal=1,grain=(700,.05),edge=(.1,(.8,.78,.7)),dirt=.6,dirtc=(.10,.16,.10),dust=.05,var=.3)),
     scr=m('计_螺丝',lambda:K.worn('计_螺丝',(.33,.32,.30),.35,metal=1,grain=(700,.05),dirt=.7,dirtc=(.06,.025,.01),dust=.1)),
     cell=m('计_电池皮',lambda:K.worn('计_电池皮',(.1,.1,.1),.33,'calc_cell.jpg',None,facing=False,grain=(500,.03),edge=(.2,(.5,.5,.45)),dirt=.3,dust=.1)),
     foot=m('计_脚垫',lambda:K.worn('计_脚垫',(.03,.03,.03),.8,dirt=.3)), tape=m('计_胶带',_tape), wr=m('计_红线',lambda:K.flat('计_红线',(.35,.02,.015),.4)), wb=m('计_黑线',lambda:K.flat('计_黑线',(.012,.012,.012),.45)), ink=m('计_漏液',lambda:K.flat('计_漏液',(.004,.003,.008),.2)))
def _ghost():
    s=K.N('计_液晶残影'); s.t.nodes.remove(s.b); a=s.n('MixShader'); a.inputs[0].default_value=.085; t=s.n('BsdfTransparent'); d=s.n('BsdfDiffuse'); d.inputs[0].default_value=(.01,.012,.012,1); s.l(t.outputs[0],a.inputs[1]); s.l(d.outputs[0],a.inputs[2]); s.l(a.outputs[0],s.out.inputs['Surface']); return s.m
def _tape():
    """render script"""
    s=K.N('计_胶带'); G=s.sep(s.tex('pk_grime.jpg',True,False,.07,1.1)); n=s.noise(130,4,.6,1.2); b=s.R(n,.50,.60); u=s.n('SeparateXYZ'); s.l(s.tc.outputs['UV'],u.inputs[0]); e=s.R(s.M('ABSOLUTE',s.M('SUBTRACT',u.outputs[0],.5)),.40,.5)
    c=s.mix(s.M('MULTIPLY',b,.5),(.50,.33,.12),(.60,.46,.24)); c=s.mix(s.M('MULTIPLY',e,.85),c,(.045,.033,.02)); c=s.mix(s.M('MULTIPLY',G[2],.7),c,(.3,.27,.22)); s.l(c,s.b.inputs['Base Color'])
    s.l(s.M('ADD',.12,s.M('ADD',s.M('MULTIPLY',G[0],.3),s.M('MULTIPLY',s.noise(35,3),.12))),s.b.inputs['Roughness'])
    h=s.n('Bump'); h.inputs['Distance'].default_value=.0003; h.inputs['Strength'].default_value=1; s.l(s.M('ADD',s.M('MULTIPLY',b,.5),s.M('ADD',s.M('MULTIPLY',s.noise(28,3,.5,1.5),1.4),s.M('MULTIPLY',G[1],-.3))),h.inputs['Height']); s.l(h.outputs[0],s.b.inputs['Normal'])
    s.l(s.M('MAXIMUM',s.M('ADD',.30,s.M('ADD',s.M('MULTIPLY',b,.22),s.M('MULTIPLY',G[2],.5))),s.M('MULTIPLY',e,.92),clamp=True),s.b.inputs['Alpha']); return s.m
def _strip(par,name,P,w,m,seed,tear0=0,tear1=0,x0=0):
    """render script"""
    r=random.Random(seed); n=25; V=[];U=[]; L=[0]
    for a,b in zip(P,P[1:]): L.append(L[-1]+math.dist(a,b))
    jag=[(r.uniform(-1,1)*tear0,r.uniform(-1,1)*tear1) for _ in range(n)]; T=L[-1]
    q=[];
    for a,b,l0,l1 in zip(P,P[1:],L,L[1:]):
        k=max(1,int((l1-l0)/2.2)); q+=[l0+(l1-l0)*i/k for i in range(k)]
    q.append(T)
    def at(s):
        s=max(-3,min(T+3,s))
        for (a,b,l0,l1) in zip(P,P[1:],L,L[1:]):
            if s<=l1 or l1==T: t=(s-l0)/(l1-l0); return a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t
    for s in q:
        for i in range(n):
            u=i/(n-1); s2=s
            if s==0: s2=jag[i][0]
            if s==T: s2=T+jag[i][1]
            y,z=at(s2); V.append((x0+(u-.5)*w+.4*math.sin(s*.11+seed),y,z)); U.append((u,s/60))
    F=[(j*n+i,j*n+i+1,(j+1)*n+i+1,(j+1)*n+i) for j in range(len(q)-1) for i in range(n-1)]
    b=K.B(); b.V=V;b.F=F;b.M=[0]*len(F);b.S=[True]*len(F); o=b.obj(name,m,par,wn=False,weld=0,ang=3); l=o.data.uv_layers.new(name='UV')
    for k in o.data.loops: l.data[k.index].uv=U[k.vertex_index]
    return o
def _key(i,m,e):
    t,x,y,w,h,c,we=KEYS[i]; z0=zt(y); sl=(zt(y+5)-zt(y-5))/10; Z=lambda py,z:z+z0+(py-y)*sl; b=K.B()
    def rg(iw,z,dish=0,r=2.2): return [(a,q,Z(q,z)-dish) for a,q in K.rr(w-2*iw,h-2*iw,max(.6,r-iw*.2),x,y,5)]
    prof=[(0,-3.2),(0,.6),(.35,2.5),(.75,4.1),(1.05,4.75),(1.55,5.15),(2.2,5.28)]; R=[rg(a,z) for a,z in prof]
    A_,B_=w/2-2.2,h/2-2.2
    for k in range(1,12):
        f=k/11; iw=2.2+f*(min(w,h)/2-2.5); R.append([(a,q,Z(q,5.28-1.0*(1-((a-x)/A_)**2)*(1-((q-y)/B_)**2))) for a,q in K.rr(w-2*iw,h-2*iw,min(1.8+f*3,min(w,h)/2-iw),x,y,5)])
    b.loft(R,0,(0,1)); b.loft([rg(0,-3.2),rg(1.1,-3.2),rg(1.2,1.5),rg(2.2,3.2)],0,(0,1),True); b.lathe([(3.2,-4.2),(3.2,3.4)],16,(x,y,z0),0,None,(1,0))
    o=b.obj(f'键_{i}',m['k'+c],e,(x,y,z0),(W,H,0,0),ang=.9); o['字']=t; return o
def _shard(i,m,e,r):
    b=K.B(); n=r.randint(4,6); a0=r.random()*6; s=r.uniform(1.6,6.5)*(1 if i<4 else .5); P=[(s*r.uniform(.5,1.1)*math.cos(a0+K.TAU*k/n),s*r.uniform(.4,.9)*math.sin(a0+K.TAU*k/n)) for k in range(n)]; t=1.9 if i<6 else .9
    b.loft([[(x,y,-t/2) for x,y in P],[(x*r.uniform(.9,1.05),y*r.uniform(.9,1.05),t/2) for x,y in P]],0,(1,1),sm=False); return b.obj(f'碎片_{i}',m['body'] if i%3 else m['lens'],e,(0,0,0),loc=(-60+i*13,88,20),uv=(W,H,0,0))
def build(loc=(0,0,0),rz=0,number='1600000',tape=True,seed=1,glow=.03):
    e=K.empty('计算器',None,loc,rz); e['计算器']=1; m=_mats(); rn=random.Random(seed); UV=(W,H,0,0)
    q=m['lcd'].node_tree.nodes['Principled BSDF'].inputs; q['Emission Color'].default_value=(.42,.55,.36,1); q['Emission Strength'].default_value=glow

    b=K.B(); T=[(0,lambda y:zs(y)+.35),(0,lambda y:zt(y)-5),(.18,lambda y:zt(y)-3.4),(.75,lambda y:zt(y)-1.9),(1.7,lambda y:zt(y)-.75),(2.9,lambda y:zt(y)-.15),(4.0,zt)]
    b.loft([ring(i,z) for i,z in T]); G=.55; hs=[]; HL=[]
    for t,x,y,w,h,c,we in KEYS: HL.append((w+2*G,h+2*G,2.6,x,y,3.0))
    HL.append((LENS[2]+.5,LENS[3]+.5,2.4,LENS[0],LENS[1],1.75)); sw=[(-30,33.4,27,3.0),(30,33.4,15,3.0)]
    for x,y,w,h in sw: HL.append((w,h,1.2,x,y,2.2))
    for w,h,r,x,y,dep in HL:
        A=[(p,q,zt(q)) for p,q in K.rr(w+.7,h+.7,r+.35,x,y)]; B_=[(p,q,zt(q)-.35) for p,q in K.rr(w,h,r,x,y)]; C=[(p,q,zt(q)-dep) for p,q in K.rr(w,h,r,x,y)]; hs.append(A); b.loft([A,B_,C],flip=True)
    b.plate(ring(4,zt),hs,lambda x,y:zt(y),cuts=CUT)
    inh=[[(p,q) for p,q in K.rr(w,h,r,x,y)] for w,h,r,x,y,d in HL[:-3]]+[[(p,q) for p,q in K.rr(124,33,2,0,67)]]+[[(p,q) for p,q in K.rr(w,h,1.2,x,y)] for x,y,w,h in sw]
    b.loft([ring(0,lambda y:zs(y)+.35),ring(2.1,lambda y:zs(y)+.35),ring(2.1,lambda y:zt(y)-3.2)],1,flip=True); b.plate(ring(2.1,0),inh,lambda x,y:zt(y)-(3.0 if y<44 else 3.2),1,cuts=CUT,flip=True)
    b.loft([[(p,q,zt(q)-1.75) for p,q in K.rr(LENS[2]+.5,LENS[3]+.5,2.4,0,LENS[1])],[(p,q,zt(q)-1.75) for p,q in K.rr(WIN[2]+4,WIN[3]+4,1.5,0,WIN[1])],[(p,q,zt(q)-3.2) for p,q in K.rr(WIN[2]+4,WIN[3]+4,1.5,0,WIN[1])]],0,flip=True)
    for k in range(6): y=(29.2,4.75,-19.75,-44.25,-68.75,-93.4)[k]; b.box((-71,y-.6,zt(y)-7),(71,y+.6,zt(y)-2.9),1,.2)
    for x,y in((-66,33.4),(66,33.4),(-66,-93.2),(66,-93.2)): b.lathe([(1.3,zs(y)+1),(3.1,zs(y)+1),(3.1,zt(y)-2.9)],16,(x,y,0),1,None,(0,0))
    f=b.obj('前壳',[m['body'],m['inn']],e,uv=UV)

    b=K.B(); P=lambda i,d:[(p,q,zt(q)-d) for p,q in K.rr(LENS[2]-2*i,LENS[3]-2*i,2.2-i,0,LENS[1])]; b.loft([P(0,1.6),P(0,.45),P(.35,.12)],0,(1,1)); b.obj('屏罩',m['lens'],f)
    b=K.B(); b.plate(P(0,0),[K.rr(WIN[2],WIN[3],1.2,WIN[0],WIN[1])],lambda x,y:zt(y)-1.66); b.obj('屏黑框',m['mask'],f,uv=UV,wn=False).visible_shadow=False
    for k,(x,y) in enumerate(((-36.5,33.4),(30,33.4))):
        b=K.B(); z=zt(y); b.box((x-3.2,y-1.25,z-2.4),(x+3.2,y+1.25,z+1.5),0,.35)
        for j in range(5): b.box((x-2.4+j*1.05,y-1.2,z+1.3),(x-1.9+j*1.05,y+1.2,z+1.85),0,.1)
        b.obj(f'拨钮_{k}',m['foot'],f)

    b=K.B(); T=[(4.2,1.4),(3.0,1.55),(1.6,2.2),(.6,3.5),(.1,5.4),(.05,lambda y:zs(y)-.35)]; b.loft([ring(i,z) for i,z in T]); door=K.rr(62,30,2,0,76); sc=[(-62,30),(62,30),(-62,-88),(62,-88)]
    scr=[K.circ(3.3,18,x,y) for x,y in sc]; vent=[K.rr(1.6,16,.75,-14+k*4,38,3) for k in range(8)]
    b.plate(ring(4.2,0),[door,*scr],lambda x,y:1.4,2,flip=True)
    for q in scr: b.loft([[(x,y,1.4) for x,y in q],[(x,y,6) for x,y in q]],2,(0,1),flip=False)
    b.loft([[(x,y,1.4) for x,y in door],[(x,y,3.6) for x,y in door]],2)
    b.loft([ring(.05,lambda y:zs(y)-.35),ring(2.0,lambda y:zs(y)-.35),ring(2.2,5),ring(3.2,3.6)],1,flip=True); b.plate(ring(3.2,0),[door],lambda x,y:3.6,1)
    for x,y in sc: b.lathe([(3.9,3.6),(3.5,zs(y)+.6),(1.4,zs(y)+.6),(1.4,zs(y)-4)],18,(x,y,0),1,None,(0,0))
    for a,c in(((-32,59.5,3.6),(32,61,13)),((-32,91,3.6),(32,92.5,13.5)),((-33.2,60,3.6),(-32,92,13)),((32,60,3.6),(33.2,92,13))): b.box(a,c,1,.25)
    for x in(-45,-15,15,45): b.box((x-.6,-85,3.6),(x+.6,52,6.6),1,.2)
    for y in(-60,-20,20): b.box((-66,y-.6,3.6),(66,y+.6,6.2),1,.2)
    k=b.obj('后壳',[m['back'],m['inn'],m['bot']],e,uv=lambda x,y,z:(-x/W+.5,y/H+.5))
    b=K.B(); b.loft([[(x,y,z) for x,y in K.rr(61.2-2*i,29.2-2*i,1.8,0,76)] for i,z in((0,3.4),(0,1.7),(.4,1.3))],0,(1,1),True)
    for j in range(6): b.box((-9,66+j*1.6,.95),(9,66.7+j*1.6,1.5),0,.15)
    b.obj('电池盖',m['bot'],k,uv=lambda x,y,z:(-x/W+.5,y/H+.5))
    b=K.B(); [b.lathe([(5,0),(5.2,.3),(5.2,1.7)],24,(x,y,0),0,None,(1,1)) for x,y in((-60,-76),(60,-76),(-60,88),(60,88))]; b.obj('脚垫',m['foot'],k)
    if tape:
        zb=zs(100); A=[(58,1.02),(97,1.02),(99.2,2.2),(100.35,5),(100.4,zb+.2)]; C=[(100.4,zb-.2),(100.3,29.8),(99.6,32.6),(98,34.35),(95.5,34.95),(86,33.75)]
        o=_strip(k,'胶带_后',A,44,m['tape'],3,.5,1.0,-3); _strip(f,'胶带_前',C,44,m['tape'],3,1.0,.7,-3); _strip(f,'胶带_前2',[(100.65,zb+1),(100.6,29.8),(99.9,32.9),(98.2,34.7),(95.5,35.2),(89.5,34.6)],30,m['tape'],8,.8,.9,9)

    for i in range(len(KEYS)): _key(i,m,e)
    zr=lambda y:zt(y)-5.2; b=K.B(); q=K.rr(136,122,3,0,-32,4); dm=[K.circ(6.2,20,x[1],x[2]) for x in KEYS]; b.plate(q,dm,lambda x,y:zr(y)); b.plate(q,dm,lambda x,y:zr(y)-1,flip=True); b.loft([[(x,y,zr(y)-1) for x,y in q],[(x,y,zr(y)) for x,y in q]])
    for c in dm:
        y0=sum(p[1] for p in c)/20; x0=sum(p[0] for p in c)/20; rk=lambda s,h:[(x0+(x-x0)*s,y0+(y-y0)*s,zr(y0+(y-y0)*s)+h) for x,y in c]; b.loft([rk(1,0),rk(.72,1.2),rk(.55,1.3),rk(.5,.9)],0,(0,1)); b.loft([rk(1,-1),rk(.70,.3),rk(.5,.2)],0,(0,1),True)
    b.obj('胶垫',m['rub'],e,(0,-32,zr(-32)))
    zp=lambda y:zt(y)-8.2; b=K.B(); q=[(x,y) for x,y in K.rr(140,130,2,0,-28,3)]; b.plate(q,(),lambda x,y:zp(y)); b.plate(q,(),lambda x,y:zp(y)-1.2,flip=True); b.loft([[(x,y,zp(y)-1.2) for x,y in q],[(x,y,zp(y)) for x,y in q]]); T=Matrix.Rotation(math.atan2(8,137),4,'X')
    for x,y,a,c,h in((-30,-10,14,10,1.8),(20,10,9,9,1.5),(45,-50,4,3,2.4),(-50,20,3,7,2.6),(5,-60,5,3,2)): z=zp(y)-1.2; b.box((x-a/2,y-c/2,z-h),(x+a/2,y+c/2,z+.1),1,.3)
    for x,y in((50,22),(-55,-20)): b.lathe([(3.1,-6.0),(3.1,0)],20,(x,y,zp(y)-1),1,None,(1,0))
    for w,(x0,mt) in enumerate(((-31,2),(31,3))): b.pipe([(x0*.8,30,zp(30)-1.4),(x0*.9,38,11),(x0*1.0+3,48,9.5),(x0*1.04,56,8.5+w)],.55,6,mt)
    b.obj('线路板',[m['pcb'],m['foot'],m['wr'],m['wb']],e,(0,-28,zp(-28)),lambda x,y,z:(x/144+.5,(y+95)/170))

    c=K.empty('液晶',e,(0,WIN[1]*mm,(zt(WIN[1])-3.6)*mm)); c.rotation_euler=(SL,0,0)
    b=K.B(); b.plate(K.rr(119,28,.8,0,0,3),(),lambda x,y:0); b.obj('液晶底板',m['lcd'],c,wn=False); b=K.B(); b.loft([[(x,y,z) for x,y in K.rr(119,28,.8,0,0,3)] for z in(-2.1,-.02)],0,(1,0)); b.box((-56,-16.5,-1.9),(56,-13.9,-.1),1,.3); b.obj('液晶背',[m['gls'],m['rub']],c)
    digits('',"液晶残影",m['gho'],c,True); d=digits(number,'液晶字_0',m['seg'],c); d['字']=number

    b=K.B(); r=random.Random(9);
    for x0,y0,s in((34,5,13),(-47,-9,6)):
        n=60; w=[r.uniform(0,6) for _ in range(5)]; L=[(max(-58,min(58,x0+s*math.cos(a)*(1+.28*math.sin(3*a+w[0])+.16*math.sin(7*a+w[1])+.07*math.sin(17*a+w[2])))),max(-13,min(13,y0+s*.8*math.sin(a)*(1+.3*math.sin(2*a+w[3])+.12*math.sin(9*a+w[4]))))) for a in[K.TAU*k/n for k in range(n)]]; b.add([(x,y,1.05) for x,y in L],[tuple(range(n))],0,False)
    for k in range(7):
        a=r.uniform(0,6.28); p=Vector((34,5)); pts=[]
        for j in range(9): pts.append((max(-58,min(58,p.x)),max(-13,min(13,p.y)),1.08)); a+=r.gauss(0,.35); p+=Vector((math.cos(a),math.sin(a)))*r.uniform(2,7)
        b.pipe(pts,.09,3,0)
    o=b.obj('漏液',m['ink'],c,wn=False,weld=0); o.hide_render=o.hide_viewport=True

    b=K.B(); M=Matrix.Rotation(math.pi/2,4,'Y'); b.lathe([(0,-25.2),(5.5,-25.2),(5.6,-24.7),(6.6,-24.4),(7.2,-24.2)],36,m=1,M=M,caps=(0,0)); b.lathe([(6.4,-24.75),(7.05,-24.7),(7.25,-24.3),(7.25,23.2),(7.05,23.7),(6.2,23.75)],36,m=0,M=M,caps=(0,0)); b.lathe([(6.3,23.6),(3.1,23.9),(2.75,24.2),(2.75,25.1),(2.4,25.3),(0,25.3)],36,m=1,M=M,caps=(0,0))
    b.obj('电池',[m['cell'],m['met']],e,loc=(0,76,11.2),uv=lambda x,y,z:(math.atan2(y,z)/K.TAU+.5,x/48.6+.5),weld=.02)
    b=K.B(); P=[]
    for i in range(76): t=i/75; a=t*4.5*K.TAU; r_=5.4-2.6*t; P.append((.8+t*5.2,r_*math.cos(a),r_*math.sin(a)))
    b.pipe(P,.42,7); b.box((-.2,-6.5,-6.5),(.25,6.5,6),0,.1); b.box((-.2,-2,5.5),(.25,2,10),0,.1); b.obj('弹片_负',m['met'],e,loc=(-31.4,76,11.2))
    b=K.B(); P=[(0,-6),(0,-2.6),(-1.7,-1.2),(-1.7,1.2),(0,2.6),(0,9)]; [b.box((-.2,-5.5,-6.5),(.2,5.5,-2),0,.1)]; V=[];F=[]
    for y,z in P: V+=[(y,-3.8,z),(y,3.8,z),(y+.4,3.8,z),(y+.4,-3.8,z)]
    for j in range(5): F+=[(4*j+i,4*j+(i+1)%4,4*j+4+(i+1)%4,4*j+4+i) for i in range(4)]
    F+=[(3,2,1,0),(20,21,22,23)]; b.add(V,F,0,False); b.obj('弹片_正',m['met'],e,loc=(31.2,76,11.2))
    for i,(x,y) in enumerate(sc):
        b=K.B(); th=[]
        for j in range(14): z=.6*j; th+=[(1.15,z),(1.5,z+.3)]
        b.lathe([(0,9.4)]+[(max(.2,r_*(1 if z<7 else (9.4-z)/2.4)),z+.9) for r_,z in th[::-1]]+[(1.15,.9),(2.7,.75),(2.7,.2),(2.2,-.35),(0,-.35)],14,caps=(0,0),flip=True); b.box((-1.6,-.25,-.45),(1.6,.25,-.3),1,0); b.box((-.25,-1.6,-.46),(.25,1.6,-.3),1,0); b.obj(f'螺丝_{i}',[m['scr'],m['foot']],e,loc=(x,y,6.3),weld=.01)
    for i in range(10): o=_shard(i,m,e,rn); o.hide_render=o.hide_viewport=True
    return e
def kid(e,n):
    return next(o for o in e.children_recursive if o.name.split('.')[0]==n)
def show(e,seq):
    """render script"""
    c=kid(e,'液晶'); m=D.materials['LOOK计_液晶字']; old=[o for o in c.children if o.name.startswith('液晶字_')]
    for o in old: D.objects.remove(o)
    T=[]; [T.append(t) for _,t in seq if t not in T]
    for i,t in enumerate(T):
        if t: K.onkeys(digits(t,f'液晶字_{i}',m,c),[(0,seq[0][1]==t)]+[(f,s==t) for f,s in seq])
PARTS=['前壳','后壳','胶垫','线路板','液晶','电池','弹片_正','弹片_负',*[f'螺丝_{i}' for i in range(4)],*[f'键_{i}' for i in range(25)],*[f'碎片_{i}' for i in range(10)]]
def smash(e,frame,at=(0,0,0),rz=0,kind='floor',pre=20,blank=True):
    Z=np.load(HERE+'/calc_smash.npz'); p=Z[kind+'_p'].astype(float); q=Z[kind+'_q'].astype(float)/32767; info={}; n=len(p); R=Matrix.Rotation(rz,4,'Z'); A=Matrix.Translation(at)@R
    M0=[Matrix(m) for m in Z[kind+'_rest'].tolist()]; hit=A@Matrix(Z[kind+'_hit'].tolist()); v=R.to_3x3()@Vector(Z[kind+'_v']); w=R.to_3x3()@Vector(Z[kind+'_w'])
    if pre:
        fr=[];P=[];Q=[];lq=None
        for f in range(-pre,1):
            t=f/30; P.append(hit.translation+v*t-Vector((0,0,4.905))*t*t); a=Quaternion(w.normalized(),w.length*t)@hit.to_quaternion() if w.length else hit.to_quaternion()
            if lq and a.dot(lq)<0: a.negate()
            lq=a; fr.append(frame+f); Q.append(a)
        e.rotation_mode='QUATERNION'; K.keys(e,'location',fr,P); K.keys(e,'rotation_quaternion',fr,Q)

    inv=hit.inverted()
    for j,nm in enumerate(PARTS):
        o=kid(e,nm); o.rotation_mode='QUATERNION'; P=[];Q=[]; l=None; rest=o.matrix_basis.copy() if not nm.startswith('碎片') else None
        for f in range(n):
            m=inv@A@Matrix.LocRotScale(Vector(p[f,j]),Quaternion(q[f,j]),None); a=m.to_quaternion()
            if l and a.dot(l)<0: a.negate()
            l=a; P.append(m.translation); Q.append(a)
        fr=[frame+f for f in range(n)]
        if rest: fr=[frame-1]+fr; P=[rest.translation]+P; a=rest.to_quaternion(); a=-a if a.dot(Q[0])<0 else a; Q=[a]+Q;
        K.keys(o,'location',fr,P); K.keys(o,'rotation_quaternion',fr,Q)
        if nm.startswith('碎片'): K.onkeys(o,[(0,False),(frame+1,True)])
    K.onkeys(kid(e,'漏液'),[(0,False),(frame+1,True)])
    if blank:
        c=D.materials['LOOK计_液晶底'].node_tree.nodes['Principled BSDF'].inputs['Emission Strength']; g=c.default_value; c.keyframe_insert('default_value',frame=frame+4); c.default_value=0; c.keyframe_insert('default_value',frame=frame+6); c.default_value=g
        for o in kid(e,'液晶').children:
            if o.name.startswith('液晶字_'):
                ad=o.animation_data
                if ad and ad.action:
                    K.keys(o,'delta_scale',[0,frame+5,frame+6],[(1,1,1),(1,1,1),(0,0,0)],0)
                else: K.onkeys(o,[(0,True),(frame+5,False)])
    return dict(hit=(hit.translation.copy(),hit.to_quaternion()),radius=float(np.hypot(p[-1,:,0],p[-1,:,1]).max()),end=frame+int(Z[kind+'_end']),sounds=[(s,frame+int(f),float(a)) for s,f,a in zip(Z[kind+'_sn'].tolist(),Z[kind+'_sf'],Z[kind+'_sa'])])
