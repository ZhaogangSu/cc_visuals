"""render script"""
import sys;sys.path.insert(0,'/root/w/shell')
import bpy,math,json,numpy as np
from mathutils import Matrix,Vector
from nodes import Sh,img
from geo import *
import nodes
O=bpy.data.objects;bpy.context.view_layer.update();OUT={};R=np.random.default_rng(13)
GRAY=(.150,.158,.152);pi=math.pi
def minv(o):return np.array(o.matrix_world.inverted())
def give(names,me):
    me['for']=json.dumps(names if isinstance(names,list) else [names],ensure_ascii=False);OUT[me.name]=me
def readpx(n):
    i=img(n);w,h=i.size;a=np.empty(w*h*4,'f4');i.pixels.foreach_get(a);return a.reshape(h,w,4)
def samp(I,u,v,wrap=False):
    h,w=I.shape[:2];x=np.asarray(u)*w-.5;y=np.asarray(v)*h-.5
    if wrap:x,y=x%w,y%h
    i,j=np.floor(x).astype(int),np.floor(y).astype(int);t,q=(x-i)[...,None],(y-j)[...,None];f=(lambda a,n:a%n) if wrap else (lambda a,n:np.clip(a,0,n-1));g=lambda b,a:I[f(b,h),f(a,w)]
    return (g(j,i)*(1-t)+g(j,i+1)*t)*(1-q)+(g(j+1,i)*(1-t)+g(j+1,i+1)*t)*q

def m_floor():
    S=Sh('壳_水泥地');uv=S.uv('S');M=S.uv('M');x,y,_=S.xyz(uv)
    va=S.map(uv,1/2.2);a=S.mix(1.,S.tex('floor_a_c',va,False),(.55,.53,.5),'MULTIPLY');ah,ar,_=S.rgb(S.tex('floor_a_h',va))
    vb=S.map(uv,1/1.35,(.2,.7,0),.4);bd,bo,_=S.rgb(S.tex('floor_b_d',vb));bn=S.tex('floor_b_n',vb);bd2,_,_=S.rgb(S.tex('floor_b_d',S.map(uv,1/.42,(.1,.3,0),1.1)))
    g,cd,wt=S.rgb(S.tex('floor_m1',M,cubic=True));to,gr,mp=S.rgb(S.tex('floor_m2',M,cubic=True));gm,dr,ft=S.rgb(S.tex('floor_m3',M,cubic=True))
    f1=S.noise(uv,55,3,.6);f2=S.noise(uv,260,2,.6);f3=S.noise(uv,9,4,.6)
    lum=S.mul(S.r(to,.15,.85,.66,1.42,False),S.r(bd,.32,.68,.80,1.20,False),S.r(bd2,.3,.7,.90,1.10,False));c=S.scale(a,lum)
    c=S.scale(c,S.r(mp,.05,.9,.86,1.38,False))
    gg=S.mul(S.r(S.add(g,S.mul(S.sub(f3,.5),.5),S.mul(S.sub(bd,.5),.5)),.18,.95),.74);c=S.mix(gg,c,(.030,.027,.023))
    c=S.mix(S.mul(S.r(S.add(gr,S.mul(S.sub(f1,.5),.35)),.12,.85),.72),c,(.040,.043,.017))
    c=S.mix(S.mul(S.r(S.add(ft,S.mul(S.sub(f1,.5),.7)),.25,.9),.62),c,(.115,.102,.082))
    c=S.mix(S.mul(S.r(S.add(dr,S.mul(S.sub(f2,.5),.5)),.25,.7),.42),c,(.25,.24,.22))
    gu=S.r(gm,.35,.6);c=S.mix(S.mul(gu,.9),c,(.012,.011,.010))

    dx,dy=S.sub(x,2.5),S.sub(y,.022);rr=S.M('SQRT',S.add(S.mul(dx,dx),S.mul(dy,dy)));an_=S.M('ARCTAN2',dy,S.mul(dx,-1));w1=S.noise(None,1,4,.7,dim='1D',w=S.mul(rr,240));w2=S.noise(None,1,1,.5,dim='1D',w=S.add(S.mul(rr,60),S.mul(an_,1.2)))
    zone=S.mul(S.mx(S.mul(S.r(rr,.70,.86),S.r(rr,.905,.893)),S.mul(S.r(rr,.36,.40),S.r(rr,.47,.43),.55)),S.mul(S.r(an_,-.02,.12),S.r(an_,1.52,1.18)));arc=S.mul(zone,S.r(S.add(S.mul(w1,.65),S.mul(w2,.35),S.mul(S.sub(f1,.5),.10)),.47,.60));c=S.mix(S.mul(arc,.62),c,(.27,.26,.235));c=S.mix(S.mul(zone,.30),c,(.05,.046,.040))

    mm=S.mul(cd,30);wd=S.r(f3,.34,.66,.25,1.9,False);cr=S.r(S.add(mm,S.mul(S.sub(f1,.5),1.6)),wd,S.add(wd,-.75));cru=S.mul(S.r(S.add(mm,S.mul(S.sub(f1,.5),9)),5.5,2.),S.r(f3,.45,.62));c=S.mix(S.mul(cru,.32),c,(.19,.18,.16));c=S.mix(S.mul(cr,.93),c,(.010,.009,.008))

    ww=S.add(wt,S.mul(S.sub(bd,.5),.10),S.mul(S.sub(f1,.5),.05));dmp=S.r(ww,.10,.46);wet=S.r(ww,.745,.775);c=S.scale(c,S.sub(1.,S.mul(dmp,.52)))
    r=S.add(S.r(ar,0,1,.25,.9,False),S.mul(S.sub(bo,.5),.22));r=S.mixf(S.mul(S.r(g,.35,.95),.55),r,.44);r=S.add(r,S.mul(S.sub(mp,.35),.22));r=S.mixf(S.mul(dmp,.75),r,S.r(bo,.2,.8,.20,.42,False));r=S.mixf(gu,r,.5);r=S.mixf(S.r(ft,.2,.8),r,.95);r=S.mixf(S.r(S.sub(gr,.0),.2,.8),r,.38);r=S.mixf(S.mul(arc,.8),r,.36);r=S.mixf(cr,r,1.)
    h=S.add(S.mul(cr,-1.6),S.mul(cru,-.35),S.mul(gu,.55),S.mul(arc,-.30),S.mul(bd,.22),S.mul(f2,.10),S.mul(dr,-.05),S.mul(S.r(gr,.5,1),.05));nn=S.bump(h,.0011,1.,S.bump(ah,.004,1.,S.nmap(bn,.45)))
    S.set(c=c,r=r,n=nn,spec=.42)
    q=S.n('ShaderNodeBsdfPrincipled');S.put(q.inputs['Base Color'],S.scale(c,.55));q.inputs['Roughness'].default_value=.025;q.inputs['IOR'].default_value=1.333;S.put(q.inputs['Normal'],S.bump(S.noise(uv,16,2,.5),.0004,.5,S.comb(0,0,1)))
    mx=S.n('ShaderNodeMixShader');S.put(mx.inputs[0],wet);S.L.new(S.P.outputs[0],mx.inputs[1]);S.L.new(q.outputs[0],mx.inputs[2]);S.L.new(mx.outputs[0],S.out.inputs[0]);return S.m
def m_brick():
    S=Sh('壳_漆砖墙');uv=S.uv('S');M=S.uv('M');vb=S.map(uv,1/1.8);lu,bh,br=S.rgb(S.tex('brick_d',vb));bn=S.tex('brick_n',vb);fk,fc,fn=S.rgb(S.tex('flake',S.map(uv,1/1.2,(.3,.1,0))));fk2,fc2,fn2=S.rgb(S.tex('flake',S.map(uv,1/.47,(.7,.2,0),.7)))
    pe,dm,lk=S.rgb(S.tex('wall_m1',M,cubic=True));gr,nw,to=S.rgb(S.tex('wall_m2',M,cubic=True));f1=S.noise(uv,42,4,.62);f2=S.noise(uv,300,2,.6);f3=S.noise(uv,3.2,4,.55)
    new=S.r(nw,.10,.30);sal=S.mul(S.r(nw,.55,.95),S.r(f1,.35,.62))
    p=S.add(pe,S.mul(S.sub(fk,.52),1.05),S.mul(S.sub(fk2,.52),.42),S.mul(S.sub(bh,.5),-.10),S.mul(new,-.11))
    l1=S.r(p,.500,.512);l2=S.r(p,.605,.620);near=S.r(p,.30,.50)
    top=S.scale(S.mix(new,(.400,.375,.315),(.455,.450,.415)),S.mul(S.r(lu,.15,.62,.62,1.12,False),S.r(to,.1,.9,.60,1.35,False),S.r(f3,.3,.7,.88,1.1,False)))
    top=S.mix(S.mul(S.r(fc,.75,.15),near,.75),top,(.075,.062,.045));under=S.scale((.20,.255,.205),S.r(lu,.15,.62,.6,1.15,False))
    raw=S.mix(S.r(bh,.42,.56),S.scale((.235,.215,.185),S.r(f1,.3,.7,.7,1.2,False)),S.scale(S.mix(S.r(f3,.4,.6),(.225,.080,.048),(.155,.062,.042)),S.r(f1,.3,.7,.6,1.3,False)))
    c=S.mix(l1,top,under);c=S.mix(l2,c,raw)
    c=S.scale(c,S.sub(1.,S.mul(S.r(dm,.05,.5),.36)));c=S.mix(S.mul(S.r(S.add(dm,S.mul(S.sub(f1,.5),1.3),S.mul(S.sub(fn,.5),.35)),.42,.95),.86),c,(.020,.022,.014))
    lk2=S.mul(lk,S.r(f1,.25,.6,.55,1.));c=S.mix(S.mul(S.r(lk2,.04,.75),.80),c,S.mix(S.r(lk2,.35,1),(.185,.082,.026),(.060,.022,.010)),);c=S.mix(S.mul(sal,.55),c,(.55,.53,.48))
    c=S.mix(S.mul(S.r(S.add(gr,S.mul(S.sub(f1,.5),.5)),.15,1.),.72),c,(.026,.022,.017))
    mor=S.mul(S.r(bh,.48,.30),S.r(f3,.35,.65,.2,.6));c=S.mix(mor,c,(.050,.042,.031))
    r=S.add(S.r(br,.1,.9,.42,.70,False),S.mul(S.sub(f3,.5),.15));r=S.mixf(l1,r,.68);r=S.mixf(l2,r,.92);r=S.mixf(S.mul(S.r(lk,.1,.8),.6),r,.36);r=S.mixf(S.r(dm,.1,.6),r,.55);r=S.mixf(sal,r,.95)
    h=S.add(S.mul(l1,-.55),S.mul(l2,-.75),S.mul(S.r(p,.40,.50),S.sub(1.,l1),.45),S.mul(S.r(fc,.3,.0),near,-.25),S.mul(f2,.06),S.mul(sal,.22),S.mul(new,.05),S.mul(fn2,.05));nn=S.bump(h,.0016,1.,S.nmap(bn,1.05))
    return S.set(c=c,r=r,n=nn,spec=.40)
def m_plaster(name,mask,dado=False,tint=(.36,.325,.25)):
    S=Sh(name);uv=S.uv('S');M=S.uv('M');v=S.map(uv,1/1.45,(.2,.4,0),.0 if dado else .9);pc=S.tex('plaster_c',v,False);pn=S.tex('plaster_n',v);ph,pr,_=S.rgb(S.tex('plaster_h',v));_,_,bd=S.rgb(S.tex('plaster_h',S.map(uv,1/2.16)))
    fk,fc,fn=S.rgb(S.tex('flake',S.map(uv,1/1.05,(.13,.6,0))));fk2,_,_=S.rgb(S.tex('flake',S.map(uv,1/.40,(.4,.9,0),.5)));f1=S.noise(uv,42,4,.62);f2=S.noise(uv,280,2,.6);f3=S.noise(uv,2.6,4,.55)
    pl=S.xyz(pc)[1];paint=S.r(pl,.22,.42)
    if dado:pe,gr,da=S.rgb(S.tex(mask+'1',M,cubic=True));lk,dm,to=S.rgb(S.tex(mask+'2',M,cubic=True))
    else:pe,lk,dm=S.rgb(S.tex(mask,M,cubic=True));to=.5;da=None;gr=None
    p=S.add(pe,S.mul(S.sub(fk,.52),1.05),S.mul(S.sub(fk2,.52),.45),S.mul(S.sub(1.,paint),.10));l1=S.r(p,.500,.512);l2=S.r(p,.600,.615);near=S.r(p,.30,.50)
    lum=S.mul(S.r(pl,.1,.75,.72,1.12,False),S.r(f3,.3,.7,.85,1.12,False)) if not dado else S.mul(S.r(pl,.1,.75,.75,1.10,False),S.r(to,.1,.9,.62,1.32,False))
    up=S.scale(tint,lum);raw=S.scale((.225,.205,.172),S.mul(S.r(bd,.15,.55,.7,1.25,False),S.r(f1,.3,.7,.75,1.2,False)))
    if dado:up=S.mix(S.r(da,.46,.54),up,S.scale((.060,.092,.078),lum));under=S.mix(S.r(da,.46,.54),S.scale((.215,.265,.215),lum),S.scale((.30,.27,.20),lum))
    else:under=S.scale((.30,.29,.26),lum)
    up=S.mix(S.mul(S.r(fc,.75,.15),near,.7),up,(.05,.042,.032));c=S.mix(l1,up,under);c=S.mix(l2,c,raw)
    c=S.scale(c,S.sub(1.,S.mul(S.r(dm,.1,.7),.42)))
    c=S.mix(S.mul(S.r(S.add(dm,S.mul(S.sub(f1,.5),1.2),S.mul(S.sub(fn,.5),.4)),.55,1.05),.85),c,(.018,.019,.013))
    if dado:c=S.mix(S.mul(S.r(S.mul(lk,S.r(f1,.25,.6,.55,1.)),.05,.8),.72),c,(.095,.052,.024))
    else:c=S.mix(S.mul(S.r(lk,.10,1.),.62),c,(.150,.078,.028),'MULTIPLY');c=S.mix(S.mul(S.r(lk,.55,1.),.55),c,(.115,.058,.022))
    if dado:c=S.mix(S.mul(S.r(S.add(gr,S.mul(S.sub(f1,.5),.55),S.mul(S.sub(f3,.5),.25)),.18,1.),.86),c,(.016,.014,.012))
    r=S.add(S.r(pr,.2,.9,.52,.80,False),S.mul(S.sub(f3,.5),.12))
    if dado:r=S.mixf(S.mul(S.r(da,.46,.54),S.sub(1.,l1)),r,S.r(f1,.3,.7,.30,.46,False));r=S.mixf(S.mul(S.r(gr,.4,1.),.5),r,.42)
    r=S.mixf(l2,r,.93);r=S.mixf(S.mul(S.r(lk,.1,.8),.5),r,.40)
    h=S.add(S.mul(l1,-.5),S.mul(l2,-.7),S.mul(S.r(p,.40,.50),S.sub(1.,l1),.45),S.mul(S.r(fc,.3,.0),near,-.25),S.mul(f2,.07),S.mul(ph,.5));nn=S.bump(h,.0016,1.,S.nmap(pn,.55 if dado else .7))
    return S.set(c=c,r=r,n=nn,spec=.40)
def m_steel(name='壳_漆铁',paint=None,A=None,obj=False,lon=False):
    """render script"""
    S=Sh(name);uv=S.obj() if obj else S.uv('S');box=.25 if obj else 0
    if paint is None:C,_=S.attr('C');a,al=S.attr('A');we,gr,ru=S.rgb(a)
    else:C=paint;we,gr,ru,al=A
    rd,rr,rh=S.rgb(S.tex('rust_d',S.map(uv,1/.62,(.3,.2,0),.0),box=box));rc=S.tex('rust_c',S.map(uv,1/.45,(.1,.55,0)),False,box=box);fk,fc,fn=S.rgb(S.tex('flake',S.map(uv,1/.27,(.3,.8,0)),box=box));f1=S.noise(uv,60,4,.62);f2=S.noise(uv,420,2,.6);f3=S.noise(uv,6,4,.55);ed,bv=S.edge(.0022);ao=S.ao(.03)
    p=S.add(S.mul(we,.62),S.mul(ed,.36),S.mul(S.sub(fk,.52),1.25),S.mul(S.sub(1.,rd),.16),S.mul(S.sub(f1,.5),.22),S.mul(ru,.14));l1=S.r(p,.40,.415);l2=S.r(p,.455,.47);l3=S.r(p,.53,.56)
    top=S.scale(C,S.mul(S.r(f3,.3,.7,.78,1.18,False),S.r(f1,.3,.7,.92,1.08,False)));pri=S.scale((.17,.050,.024),S.r(f1,.3,.7,.8,1.2,False));rst=S.mix(S.r(f3,.4,.65),S.scale(rc,1.25),(.105,.036,.013));bare=S.scale((.30,.29,.27),S.r(f2,.3,.7,.85,1.12,False));shine=S.r(S.add(al,S.mul(S.sub(f1,.5),.5)),.38,.62)
    c=S.mix(l1,top,S.scale((.075,.105,.085),S.r(f1,.3,.7,.85,1.15,False)));c=S.mix(l2,c,pri);c=S.mix(l3,c,S.mix(shine,rst,bare))
    halo=S.mul(S.r(p,.24,.42),S.sub(1.,l1),S.r(f3,.35,.6,.25,.9));c=S.mix(S.mul(halo,S.add(.30,S.mul(ru,.5))),c,(.110,.042,.016))
    crev=S.r(ao,.85,.35);c=S.mix(S.mul(S.mx(S.mul(crev,.85),S.r(S.add(gr,S.mul(S.sub(f1,.5),.6)),.15,1.,0,.85)),.88),c,(.020,.017,.013))
    r=S.add(S.r(f3,.3,.7,.40,.60,False),S.mul(S.sub(f1,.5),.15));r=S.mixf(l1,r,.62);r=S.mixf(l3,r,S.mixf(shine,.90,S.r(f1,.3,.7,.24,.42,False)));r=S.mixf(S.mul(gr,.4),r,.42);r=S.mixf(crev,r,.85)
    h=S.add(S.mul(l1,-.16),S.mul(l2,-.14),S.mul(l3,-.14),S.mul(l3,S.sub(1.,shine),S.add(S.mul(f2,.35),S.mul(fn,.25))),S.mul(f3,.5),S.mul(f1,.10),S.mul(halo,.12));nn=S.bump(h,.0011,1.,bv)
    return S.set(c=c,r=r,n=nn,m=S.mul(l3,shine),spec=.45)
def m_bare(name='壳_磨亮的铁',tint=(.40,.39,.37),obj=False):
    S=Sh(name);uv=S.obj() if obj else S.uv('S');a,al=S.attr('A');we,gr,ru=S.rgb(a);f1=S.noise(uv,70,4,.62);f3=S.noise(uv,9,4,.6);sc=S.noise(S.map(uv,(1100,34,34)),1,3,.6);sc2=S.noise(S.map(uv,(34,900,34)),1,3,.6);ao=S.ao(.02);ed,bv=S.edge(.0014)
    crev=S.r(ao,.88,.40);q=S.r(S.add(S.mul(ru,.9),S.mul(crev,.55),S.mul(S.sub(f3,.5),1.1),S.mul(S.sub(f1,.5),.7),S.mul(ed,-.4)),.42,.66)
    c=S.scale(tint,S.mul(S.r(f3,.3,.7,.62,1.1,False),S.r(sc,.3,.7,.86,1.08,False)));c=S.mix(S.mul(ed,.6),c,(.62,.61,.58));c=S.mix(q,c,S.mix(f1,(.045,.020,.011),(.150,.060,.020)));c=S.mix(S.mul(S.mx(crev,gr),.6),c,(.018,.015,.012))
    r=S.add(S.r(f3,.3,.7,.24,.50,False),S.mul(S.sub(sc,.5),.25),S.mul(S.sub(sc2,.5),.20));r=S.mixf(q,r,.88);r=S.mixf(S.mul(crev,.7),r,.7);h=S.add(S.mul(sc,.10),S.mul(sc2,.10),S.mul(q,f1,.6),S.mul(f3,.3))
    return S.set(c=c,r=r,m=S.sub(1.,S.mul(q,.95)),n=S.bump(h,.0006,.8,bv))
def m_door(side):
    S=Sh(f'壳_门_{side}');M=S.uv('M');uv=S.uv('S');n=f'door_{side}_';c=S.tex(n+'c',M,False);r,me,gu=S.rgb(S.tex(n+'r',M));f1=S.noise(uv,900,2,.6);f2=S.noise(uv,30,4,.6);ao=S.ao(.035);cr=S.r(ao,.80,.35);ed,bv=S.edge(.003)
    c=S.scale(c,S.mul(1.12,S.r(f2,.3,.7,.93,1.06,False)));c=S.mix(S.mul(cr,.75),c,(.018,.014,.010));r=S.add(r,S.mul(S.sub(f1,.5),.10),S.mul(S.sub(f2,.5),.08))
    return S.set(c=c,r=r,m=me,n=S.bump(f1,.00012,.5,S.nmap(S.tex(n+'n',M),1.15,'M')),spec=.45)
def m_tread():
    S=Sh('壳_踏板');uv=S.uv('S');a,al=S.attr('A');we,gr,ru=S.rgb(a);vb=S.map(uv,1/.9,(.3,.2,0),.3);bd,bo,ar=S.rgb(S.tex('floor_b_d',vb));c=S.tex('floor_a_c',S.map(uv,1/3.1,(.2,.6,0)),False);bn=S.nmap(S.tex('floor_b_n',vb),1.1);f1=S.noise(uv,60,4,.62);f2=S.noise(uv,330,2,.6);f3=S.noise(uv,7,4,.6)
    vo=S.n('ShaderNodeTexVoronoi');S.put(vo.inputs['Vector'],uv);vo.inputs['Scale'].default_value=170;ag=S.mul(S.r(vo.outputs['Distance'],.42,.30),S.r(S.add(we,S.mul(S.sub(f1,.5),.4)),.35,.8))
    c=S.scale(c,S.mul(S.r(bd,.3,.7,.68,1.3,False),S.r(f3,.3,.7,.8,1.15,False)));c=S.mix(S.mul(S.r(we,.2,1),.60),c,S.scale((.255,.24,.21),S.r(bd,.3,.7,.8,1.15,False)));c=S.mix(S.mul(ag,.55),c,S.mix(S.r(S.rgb(vo.outputs['Color'])[0],.2,.8),(.09,.08,.07),(.36,.33,.29)))
    c=S.mix(S.mul(S.r(S.add(gr,S.mul(S.sub(f1,.5),.6),S.mul(S.sub(f3,.5),.3)),.15,1.),.88),c,(.020,.018,.015));wet=S.r(S.add(al,S.mul(S.sub(bd,.5),.6),S.mul(S.sub(f3,.5),.5)),.45,.62);c=S.scale(c,S.sub(1.,S.mul(wet,.5)))
    r=S.r(bo,.2,.8,.62,.95,False);r=S.mixf(S.mul(we,.7),r,.46);r=S.mixf(wet,r,.13);h=S.add(S.mul(bd,.35),S.mul(f2,.12),S.mul(ag,.10),S.mul(f1,.12));return S.set(c=c,r=r,n=S.bump(h,.0012,1.,bn),spec=.42)
def m_simple(name,col,rough=.6,nsc=80,amp=.0006,attr=False,trans=0,**k):
    S=Sh(name);uv=S.obj();f1=S.noise(uv,nsc,4,.62);f3=S.noise(uv,nsc/9,4,.6)
    C=S.attr('C')[0] if attr else col;c=S.scale(C,S.mul(S.r(f3,.3,.7,.7,1.2,False),S.r(f1,.3,.7,.78,1.18,False)));return S.set(c=c,r=S.add(S.mul(S.sub(f3,.5),.25),rough),n=S.bump(S.add(f1,f3),amp,.9),**k)
def m_copper():
    S=Sh('壳_旧铜管');uv=S.uv('S');a,al=S.attr('A');we,gr,ru=S.rgb(a);f1=S.noise(uv,55,4,.65);f3=S.noise(S.map(uv,(9,3,3)),1,5,.62);v=S.r(S.add(S.mul(ru,.9),S.mul(S.sub(f3,.5),1.6),S.mul(S.sub(f1,.5),.6)),.52,.74);c=S.mix(S.r(f3,.3,.7),(.23,.105,.052),(.085,.044,.026));c=S.mix(v,c,S.scale((.085,.195,.150),S.r(f1,.3,.7,.7,1.3,False)));c=S.mix(S.mul(gr,.7),c,(.020,.017,.013))
    r=S.mixf(v,S.r(f3,.3,.7,.30,.55,False),.88);return S.set(c=c,r=r,m=S.sub(1.,S.mx(v,S.mul(gr,.6))),n=S.bump(S.add(S.mul(v,f1),S.mul(f3,.2)),.0006,1.))
def m_lag():
    S=Sh('壳_保温棉');uv=S.uv('S');a,al=S.attr('A');we,gr,ru=S.rgb(a);u,v,_=S.xyz(uv);cl=S.mul(S.add(S.M('SINE',S.mul(u,4200)),S.M('SINE',S.mul(v,4200))),.25);f1=S.noise(uv,40,4,.62);f3=S.noise(uv,5,4,.6);st=S.r(S.add(ru,S.mul(S.sub(f3,.5),1.2)),.35,.85);c=S.scale((.34,.315,.25),S.mul(S.r(f3,.3,.7,.72,1.15,False),S.r(f1,.3,.7,.85,1.12,False)));c=S.mix(S.mul(st,.75),c,(.115,.066,.028));c=S.mix(S.mul(S.r(S.add(gr,S.mul(S.sub(f1,.5),.6)),.2,1.),.8),c,(.026,.022,.018));return S.set(c=c,r=.88,n=S.bump(S.add(S.mul(cl,.25),S.mul(f3,.8),S.mul(f1,.3)),.0022,1.),spec=.25)
def m_rubber():
    S=Sh('壳_防滑条');uv=S.uv('S');a,al=S.attr('A');we,gr,ru=S.rgb(a);f1=S.noise(uv,90,4,.62);f3=S.noise(uv,12,4,.6);d=S.r(S.add(S.mul(S.sub(f3,.5),1.),S.mul(S.sub(f1,.5),.6),S.mul(gr,.6)),.1,.8);c=S.mix(S.mul(d,.7),(.012,.012,.012),(.085,.076,.062));c=S.mix(S.mul(we,.5),c,(.045,.043,.040));return S.set(c=c,r=S.mixf(we,.82,.42),n=S.bump(S.add(f1,f3),.0006,1.))
def m_debris():
    S=Sh('壳_碎屑');uv=S.uv('S');C,_=S.attr('C');f1=S.noise(uv,300,3,.6);c=S.scale(C,S.r(f1,.3,.7,.65,1.3,False));return S.set(c=c,r=.8,n=S.bump(f1,.0004,1.),spec=.3)
def m_drop():
    S=Sh('壳_水珠');S.P.inputs['Transmission Weight'].default_value=1;S.P.inputs['IOR'].default_value=1.33;S.P.inputs['Roughness'].default_value=.0;S.P.inputs['Base Color'].default_value=(1,1,1,1);return S.m
FL,BR,ST,CE=m_floor(),m_brick(),m_plaster('壳_楼梯墙','stair_m',True),m_plaster('壳_天花板','ceil_m',False,(.40,.385,.335))
IRON,BARE,DI,DO,TR,CU,LA,RU,DE,DP=m_steel(),m_bare(),m_door('in'),m_door('out'),m_tread(),m_copper(),m_lag(),m_rubber(),m_debris(),m_drop()
RAIL=m_steel('壳_扶手',(.060,.034,.020),(.52,.35,.2,1.),True);HAND=m_bare('壳_拉手',(.42,.41,.39),True);CRUST=m_simple('壳_焊疤灰',(.13,.12,.105),.85)
BRASS=m_bare('壳_旧黄铜',(.34,.235,.095));LENS=m_simple('壳_猫眼玻璃',(.006,.007,.008),.05);SOOT=m_simple('壳_积灰',(.060,.052,.042),.95,60,.0015);SOOT.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value=.2
OUT['地面料']=FL

def wallrow(k,s,z):return np.stack((np.asarray(s)/13.,1-(k*484+np.clip((2.42-np.asarray(z))/.005,1.5,482.5))/1936),-1)
def stairuv(side,y,z):return np.stack(((np.clip(np.asarray(y)+5.5,.01,5.39))/5.4*.5+side*.5,np.clip((np.asarray(z)+.05)/4.25,.002,.998)),-1)
def wall(name,k,axis,plane,out,s0,s1,z0,z1,sfun,back=None,extra=None):
    """render script"""
    o=O[name];me=Me();nu,nv=max(2,int(abs(s1-s0)/.05)),max(2,int((z1-z0)/.05));a,b=(np.array((0,1.,0)),np.array((1.,0,0))) if axis=='x' else (np.array((1.,0,0)),np.array((0,1.,0)));P,f,S_,T=grid(a*s0+np.array((0,0,z0)),a*(s1-s0),(0,0,z1-z0),nu,nv);w=P[...,1] if axis=='x' else P[...,0];z=P[...,2]
    P[...,0 if axis=='x' else 1]=plane-out*(.0022+.0016*np.clip(n2(w*1.1,z*1.3,60+k),-1.3,1.3));n=np.cross(f_vec(P,f,1),f_vec(P,f,3));ok=(n[0 if axis=='x' else 1]*out)>0;s=sfun(w);me.add(P,f if ok else f[:,::-1],np.stack((s,z),-1),wallrow(k,s,z))
    bb=[Vector(c) for c in o.bound_box];lo,hi=np.array(bb[0]),np.array(bb[6]);c=np.array(o.matrix_world.translation);lo,hi=lo+c,hi+c;V,F=rbox(lo+.0045,hi-.0045,.001,1);V=np.asarray(V);side=1.
    U=stairuv(1,np.where(np.abs(V[:,1])<.3,np.clip(V[:,1],-.25,-.12),-.2),V[:,2]);me.add(V,F,None,U,mat=1)
    give(name,me.build('壳|'+name,[BR,ST],minv(o)))
def f_vec(P,f,j):
    Q=P.reshape(-1,3);return Q[f[0][j]]-Q[f[0][0]]
wall('左墙',0,'x',-4.,1,-.2,12.7,0,2.42,lambda y:y+.2);wall('右墙',1,'x',4.,-1,-.2,12.7,0,2.42,lambda y:12.7-y);wall('后墙',2,'y',12.5,-1,-4.2,4.2,0,2.42,lambda x:x+4.2)
wall('前墙左',3,'y',0.,1,-4.,1.55,0,2.42,lambda x:4.2-x);wall('前墙右',3,'y',0.,1,2.55,4.,0,2.42,lambda x:4.2-x);wall('前墙上',3,'y',0.,1,1.55,2.55,2.08,2.42,lambda x:4.2-x)

o=O['天花板'];me=Me();P,f,_,_=grid((-4.2,-.2,2.42),(8.4,0,0),(0,12.9,0),130,200,True);P[...,2]+=.003+.0025*np.clip(n2(P[...,0]*.9,P[...,1]*.9,71),-1.1,1.6);me.add(P,f,P[...,:2],np.stack(((P[...,0]+4.2)/8.4,(P[...,1]+.2)/12.9),-1));V,F=rbox((-4.2,-.2,2.435),(4.2,12.7,2.62),.001,1);me.add(V,F,None,np.full((len(V),2),.5));give('天花板',me.build('壳|天花板',[CE],minv(o)))

def stairwall(side,name,y0,y1,z0,z1,M):
    me=Me();x=1.51 if side==0 else 2.59;P,f,_,_=grid((x,y0,z0),(0,y1-y0,0),(0,0,z1-z0),int((y1-y0)/.05),int((z1-z0)/.05),side==1);P[...,0]+=(-1 if side==0 else 1)*(.002+.0016*np.clip(n2(P[...,1]*1.2,P[...,2]*1.2,80+side),-1.2,1.2));y,z=P[...,1],P[...,2];me.add(P,f,np.stack((y if side==0 else -y+3.3,z),-1),stairuv(side,y,z))
    a=(1.41,y0,z0) if side==0 else (2.594,y0,z0);b=(1.506,y1,z1) if side==0 else (2.69,y1,z1);V,F=rbox(a,b,.0008,1);me.add(V,F,None,stairuv(side,V[:,1],V[:,2]));return me.build(name,[ST],M)
give('楼梯左墙',stairwall(0,'壳|楼梯左墙',-5.475,-.1,-.025,4.175,minv(O['楼梯左墙'])));give('楼梯右墙',stairwall(1,'壳|楼梯右墙',-5.475,-.1,-.025,4.175,minv(O['楼梯右墙'])))
for k in(0,1):me=stairwall(k,f'街|梯墙{k}',-5.33,-.0,-.03,2.945,None);OUT[me.name]=me
me=Me();V,F=rbox((1.5,-1.3,2.37),(2.6,-.2,2.43),.004,2,(20,20,1));V[:,2]+=.0015*n2(V[:,0]*3,V[:,1]*3,5);me.add(V,F,None,np.stack(((V[:,0]-1.2)/8.4+.60,(V[:,1]+2.)/12.9),-1));give('楼梯口顶',me.build('壳|楼梯口顶',[CE],minv(O['楼梯口顶'])))

def tread_z(x,b,i):
    """render script"""
    c=2.05+.05*math.sin(i*1.7);m=.0075*(.75+.5*((i*37)%10)/10)*np.exp(-np.abs((x-c)/.30)**2.6);return m*np.exp(-(b/.045)**1.5)+.0012*np.clip(n2(x*7,b*9,200+i),0,2)+.0010
def chips(x,i):
    r=np.random.default_rng(500+i);d=np.zeros_like(x)
    for _ in range(r.integers(4,9)):d=np.maximum(d,r.uniform(.003,.013)*np.clip(1-((x-r.uniform(1.53,2.57))/r.uniform(.01,.045))**2,0,1))
    return d*(1+.5*vnoise(x*90,i))
for i in range(15):
    s='' if i==0 else f'.{i:03d}';o=O['踏板'+s];cx=np.array(o.matrix_world.translation);y1=cx[1]+.1425;y0=y1-.285;zt=cx[2]+.018;zb=zt-.036;nx=106;x=np.linspace(1.52,2.58,nx+1)

    prof=[(.285,0,0),(.24,0,0),(.19,0,0),(.14,0,0),(.10,0,0),(.07,0,0),(.045,0,0),(.030,0,0),(.020,0,0),(.012,0,0),(.006,-.0007,.2),(.002,-.0028,.6),(0,-.006,1),(0,-.012,1),(0,-.022,1),(0,-.032,1),(.003,-.036,1),(.05,-.036,0),(.285,-.036,0)];V=[];A=[];U=[];ch=chips(x,i);L=0
    for j,(b,dz,fr) in enumerate(prof):
        wz=tread_z(x,b,i)*(1 if dz>-.03 else 0);tip=np.exp(-((b)/.012)**2)*(1 if dz>-.02 else .4 if dz>-.03 else 0);back=tread_z(x,0,i)*.8*tip+ch*tip;yy=y1-b-back;zz=zt+dz-wz*(1 if dz>-.004 else .5)-ch*.55*(dz>-.008)*tip
        V.append(np.stack((x,yy,zz),1));L+=0 if j==0 else math.hypot(b-prof[j-1][0],dz-prof[j-1][1]);U.append(np.stack((x+i*.37,np.full_like(x,L+i*.41)),1))
        mid=np.exp(-np.abs((x-2.05)/.36)**2.5);we=np.clip(mid*np.exp(-(b/.05))*(1.15 if dz>-.02 else .3)+.35*mid*(dz>-.004)+ch*60*tip,0,1);cor=np.exp(-np.minimum(x-1.51,2.59-x)/.05);gr=np.clip(cor+.95*np.exp(-(.262-b)/.022)*(dz>-.004)+.30+.18*n2(x*6,np.full_like(x,b*8),300+i)-.35*we,0,1);wt=np.clip(.35+.35*n2(x*4,np.full_like(x,b*6+i*3),900)+(.30 if i<4 else 0)-(i*.02),0,1)*(dz>-.003);A.append(np.stack((we,gr,0*x,wt),1))
    k=len(prof);w=nx+1;q=(np.arange(k-1)[:,None]*w+np.arange(nx)[None]).ravel();F=np.stack((q,q+1,q+w+1,q+w),1)[:,::-1];me=Me();me.add(np.concatenate(V),F,np.concatenate(U),A=np.concatenate(A));give('踏板'+s,me.build('壳|踏板'+s,[TR],minv(o),40))
    o=O['踢板'+s];c=np.array(o.matrix_world.translation);P,f,_,_=grid((1.52,c[1]+.009,c[2]-.0985),(1.06,0,0),(0,0,.197),60,14,True);P[...,1]+=.0010*n2(P[...,0]*8,P[...,2]*12,600+i)-.001;h=(P[...,2]-c[2]+.0985)/.197;cor=np.exp(-np.minimum(P[...,0]-1.51,2.59-P[...,0])/.05);kick=np.exp(-((h-.62)/.2)**2)*np.exp(-np.abs((P[...,0]-2.05)/.36)**2);A=np.stack((.25*kick,np.clip(.85*np.exp(-h/.16)+cor+.55*kick*(n2(P[...,0]*14,h*3,700+i)>0)+.25,0,1),0*h,.45*np.exp(-h/.2)),-1).reshape(-1,4);me=Me();me.add(P,f,np.stack((P[...,0]+i*.3,P[...,2]+i*.7),-1),A=A);V,F=rbox((1.52,c[1]-.009,c[2]-.0985),(2.58,c[1]+.0065,c[2]+.0985),.0005,1);me.add(V,F,A=(0,.5,0,0));give('踢板'+s,me.build('壳|踢板'+s,[TR],minv(o)))

    o=O['防滑条'+s];nx=150;x=np.linspace(1.60,2.50,nx+1);sec=[(.036,.0),(.0355,.0024),(.030,.0032),(.027,.0022),(.022,.0032),(.019,.0022),(.014,.0032),(.011,.0022),(.006,.0030),(.0005,.0020)]+[(-.0026,-.003),(-.0030,-.010),(-.0012,-.0125)];V=[];A=[];hole=n2(x*9,x*0+i,40+i)+1.5*np.exp(-np.abs((x-2.05)/.17)**3)*(((i*7)%5)/4+.35);cu=np.clip(1-np.minimum(x-1.6,2.5-x)/.04,0,1)**2*(.006 if i%3==0 else .001)
    for b,dz in sec:V.append(np.stack((x,y1-b-tread_z(x,0,i)*.7*(b<.012),zt+dz-tread_z(x,max(b,0),i)+cu*(b/.036)),1));A.append(np.stack((np.clip(hole*.5,0,1),np.full_like(x,.4),0*x,0*x),1))
    k=len(sec);w=nx+1;F=[]
    for a in range(k-1):
        for q in range(nx):
            if hole[q]+.35*math.sin(q*.9+a)<1.28:j=a*w+q;F.append((j+w,j+w+1,j+1,j))
    V=np.concatenate(V);me=Me();me.add(V,F,np.stack((V[:,0],V[:,1]*1.+V[:,2]),1),A=np.concatenate(A));give('防滑条'+s,me.build('壳|防滑条'+s,[RU],minv(o)))

def fuv(P,inner):
    u=(2.5-P[...,0])/.9;return np.stack((u if inner else 1-u,(P[...,2]-.02)/2.02),-1)
r=np.random.default_rng(4);DN=[(r.uniform(1.68,2.42),r.choice((r.uniform(.1,.6),r.uniform(.6,1.9))),r.uniform(.02,.075),r.uniform(.0008,.0032)) for _ in range(24)]
def dent(x,z,sd,inner):
    q=sum(a*np.exp(-((x-u)**2+((z-v)*.8)**2)/s**2) for u,v,s,a in(DN[:11] if inner else DN[9:]));e=np.clip(np.minimum(np.minimum(x-1.6,2.5-x),np.minimum(z-.02,2.04-z))/.03,0,1);return e*(q+.0007*(1.+n2(x*3.2,z*2.6,sd,2)).clip(-1,3))
def bead(me,path,rad=.0036,seed=0,C=GRAY,A=(.30,.45,.35,.0),mat=0):
    """render script"""
    P=np.asarray(path,'f8');d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))];n=max(6,int(d[-1]/.0011));t=np.linspace(0,d[-1],n);P=np.stack([np.interp(t,d,P[:,k]) for k in range(3)],1);w=vnoise(t*160,seed);P+=np.stack((w,vnoise(t*150,seed+3),vnoise(t*140,seed+5)),1)*.00045
    ph=(t/.0030)%1;rd=rad*(.80+.24*ph+.12*w)*np.clip(np.minimum(t,d[-1]-t)/.003+.35,0,1);V,F,U=tube(P,rd,8);me.add(V,F,U,A=A,C=C,mat=mat)
def screw(me,x,y,z,s=1,rad=.0052,mat=0,A=(.2,.7,.5,.3)):
    V,F=lathe([(rad*1.0,0),(rad*.98,.0008),(rad*.72,.0022),(rad*.25,.0028),(1e-5,.0028)],14,(0,0,0),'y' if s>0 else '-y');me.add(V+np.array((x,y,z)),F if True else F,A=A,mat=mat);a=R.uniform(0,3.1);c,q=math.cos(a),math.sin(a);V,F=rbox((-rad*.85,-.0002,-.0006),(rad*.85,.0003,.0006),.0001,1);V=np.stack((V[:,0]*c-V[:,2]*q,V[:,1]+s*.0028,V[:,0]*q+V[:,2]*c),1);me.add(V+np.array((x,y,z)),F,A=(0,1,1,0),mat=mat)
o=O['门扇'];me=Me()
P,f,_,_=grid((1.603,.047,.023),(.894,0,0),(0,0,2.014),90,200,True);P[...,1]-=dent(P[...,0],P[...,2],21,True);me.add(P,f,np.stack((2.5-P[...,0],P[...,2]),-1),fuv(P,True),mat=0)
P,f,_,_=grid((1.603,-.003,.023),(.894,0,0),(0,0,2.014),90,200);P[...,1]+=dent(P[...,0],P[...,2],31,False);me.add(P,f,P[...,(0,2)],fuv(P,False),mat=1)

def rim(p0,p1,out,sd):
    p0,p1,out=map(np.asarray,(p0,p1,out));n=int(np.linalg.norm(p1-p0)/.006);t=np.linspace(0,1,n+1);sec=[(-.003,-.003),(-.0022,-.0012),(-.0008,-.0002),(.002,0),(.012,0),(.022,0),(.032,0),(.042,0),(.0448,-.0002),(.0462,-.0012),(.047,-.003)];V=[];A=[];s=t*np.linalg.norm(p1-p0);nk=np.clip(vnoise(s*34,sd)-1.05,0,1.5)*.0022
    for y,e in sec:V.append(p0+t[:,None]*(p1-p0)+out*(e-nk*(1 if abs(y-.022)>.022 else .25))[:,None]+np.array((0,1,0))*y);A.append(np.stack((np.clip(.55+.3*vnoise(s*12,sd+2)+(.3 if abs(y-.022)>.021 else 0),0,1),np.full(n+1,.35),np.full(n+1,.55),np.clip(.35+.4*vnoise(s*7,sd+7),0,1)),1))
    k=len(sec);w=n+1;q=(np.arange(k-1)[:,None]*w+np.arange(n)[None]).ravel();F=np.stack((q,q+1,q+w+1,q+w),1);V=np.concatenate(V);nn=np.cross(V[F[0][1]]-V[F[0][0]],V[F[0][3]]-V[F[0][0]]);F=F if nn@out>0 or True else F
    c=np.cross(V[F[5*n][1]]-V[F[5*n][0]],V[F[5*n][3]]-V[F[5*n][0]]);F=F if c@out>0 else F[:,::-1];me.add(V,F,np.stack((np.tile(s,k),np.repeat([y for y,_ in sec],w)),1),A=np.concatenate(A),C=GRAY,mat=2)
rim((1.6,0,.02),(1.6,0,2.04),(-1,0,0),1);rim((2.5,0,.02),(2.5,0,2.04),(1,0,0),2);rim((1.6,0,.02),(2.5,0,.02),(0,0,-1),3);rim((1.6,0,2.04),(2.5,0,2.04),(0,0,1),4)

V,F=rbox((1.5985,.010,.96),(1.602,.034,1.16),.001,2);me.add(V,F,A=(.2,.4,.35,1),mat=3);V,F=rbox((1.592,.014,1.035),(1.602,.030,1.075),.0025,2);me.add(V,F,A=(0,.2,.1,1),mat=3)
def patch(x0,x1,z0,z1,y,s,sd):
    rr=np.random.default_rng(sd);V,F=rbox((x0,min(y,y+s*.0035),z0),(x1,max(y,y+s*.0035),z1),.0012,2,(10,1,10));sk=rr.normal(0,.02);V=V.copy();cx,cz=(x0+x1)/2,(z0+z1)/2;d=V[:,0]-cx,V[:,2]-cz;V[:,0]=cx+d[0]-sk*d[1];V[:,2]=cz+d[1]+sk*d[0];V[:,1]+=s*.0012*n2(V[:,0]*14,V[:,2]*14,sd)*.6;me.add(V,F,A=(.33,.4,.4,.1),C=(.118,.128,.126),mat=2)
    c=[(cx+a-sk*b,y+s*.0025,cz+b+sk*a) for a,b in((x0-cx,z0-cz),(x1-cx,z0-cz),(x1-cx,z1-cz),(x0-cx,z1-cz))];bead(me,c+[c[0]],.0045,sd,(.120,.126,.122),(.40,.5,.55,0),2)
patch(1.800,1.925,.700,.865,-.003,-1,3);patch(1.985,2.085,.70,.80,.057,1,6)
give('门扇',me.build('壳|门扇',[DI,DO,IRON,BARE],minv(o)))
o=O['加强板'];me=Me();P,f,_,_=grid((1.6612,.057,.1012),(.7776,0,0),(0,0,1.8576),78,186,True);P[...,1]-=.6*dent(P[...,0],P[...,2],44,True)*np.clip(np.minimum(np.minimum(P[...,0]-1.66,2.44-P[...,0]),np.minimum(P[...,2]-.1,1.96-P[...,2]))/.04,0,1);me.add(P,f,np.stack((2.5-P[...,0],P[...,2]),-1),fuv(P,True),mat=0)
for a,b,n in(((1.66,.1),(2.44,.1),(0,-1)),((2.44,.1),(2.44,1.96),(1,0)),((2.44,1.96),(1.66,1.96),(0,1)),((1.66,1.96),(1.66,.1),(-1,0))):
    d=np.array(b)-a;L=np.linalg.norm(d);u=d/L;k=int(L/.012);t=np.linspace(0,1,k+1);V=[]
    for y,e in((.0568,-.0014),(.0564,-.0004),(.0555,0),(.0466,0)):V.append(np.stack((a[0]+d[0]*t+n[0]*e,np.full(k+1,y),a[1]+d[1]*t+n[1]*e),1))
    w=k+1;q=(np.arange(3)[:,None]*w+np.arange(k)[None]).ravel();F=np.stack((q,q+1,q+w+1,q+w),1);V=np.concatenate(V);c=np.cross(V[1]-V[0],V[w]-V[0]);F=F if c[1]>0 else F[:,::-1];me.add(V,F,A=(.5,.5,.5,.2),C=GRAY,mat=1)
    p=.05
    while p<L-.03:
        l=R.uniform(.03,.06);q0=np.array(a)+u*p;q1=np.array(a)+u*min(L,p+l);bead(me,[(q0[0]+n[0]*.0012,.0495,q0[1]+n[1]*.0012),(q1[0]+n[0]*.0012,.0495,q1[1]+n[1]*.0012)],.0046,int(p*999),A=(.28,.7,.5,0),mat=1);p+=l+R.uniform(.09,.15)
give('加强板',me.build('壳|加强板',[DI,IRON],minv(o)))
for n,z in(('门闩条',.35),('门闩条.001',1.03),('门闩条.002',1.72)):
    me=Me();V,F=rbox((1.62,.0555,z-.025),(2.48,.070,z+.025),.0022,2,(90,2,6));V=V.copy();V[:,1]+=np.where(V[:,1]>.06,.0006*n2(V[:,0]*9,V[:,2]*20,int(z*100)),0);e=np.exp(-(V[:,0]-1.62)/.12);me.add(V,F,A=np.stack((np.clip(.16+.45*e+.10*n2(V[:,0]*5,V[:,2]*9,7),0,1),np.clip(.15+.5*np.exp(-((V[:,0]-1.72)/.1)**2),0,1),np.full(len(V),.35),e*.8),1),C=(.142,.150,.145))
    for sg in(-1,1):
        x=1.66
        while x<2.42:l=R.uniform(.03,.07);bead(me,[(x,.0585,z+sg*.0262),(x+l,.0585,z+sg*.0262)],.0040,int(x*999+z*10),A=(.25,.75,.5,0));x+=l+R.uniform(.05,.14)
    give(n,me.build('壳|'+n,[IRON],minv(O[n])))
for k in range(2):
    s='' if k==0 else '.001';z=.55+k;o=O['插销'+s];me=Me();x=np.r_[1.57,1.5712,1.574,1.579,np.linspace(1.60,1.798,24),1.7992,1.80];rd=np.interp(x,[1.57,1.5712,1.579,1.7985,1.80],[.0065,.0078,.0108,.0108,.0098]);V,F,U=tube(np.stack((x,0*x+.080,0*x+z),1),rd,28);me.add(V,F,U,A=np.stack((0*V[:,0],np.clip(.55*np.exp(-np.abs(V[:,0]-1.70)/.02),0,1),np.clip(.35*(V[:,0]>1.64)+.12,0,1),np.ones(len(V))),1));give('插销'+s,me.build('壳|插销'+s,[BARE],minv(o),30))
    o=O['插销座'+s];me=Me();V,F=rbox((1.628,.0565,z-.030),(1.775,.0598,z+.030),.0012,2,(12,1,6));me.add(V,F,A=(.45,.6,.5,.35),C=(.135,.142,.138))
    for x in(1.655,1.745):
        th=np.linspace(-.15,pi+.15,18);pa=[(x,.0590,z-.0165)]+[(x,.080+.0128*math.sin(q),z-.0128*math.cos(q)) for q in np.linspace(0,pi,16)]+[(x,.0590,z+.0165)];pa=np.array(pa);nn=len(pa);V=[]
        dd=np.gradient(pa,axis=0);dd/=np.linalg.norm(dd,axis=1)[:,None];nrm=np.stack((0*dd[:,0],dd[:,2],-dd[:,1]),1);nrm*=np.sign((nrm*(pa-np.array((x,.076,z)))).sum(1)+1e-9)[:,None]
        for hx,e in((-.0085,0),(-.0085,.0024),(-.0078,.0030),(.0078,.0030),(.0085,.0024),(.0085,0)):V.append(pa+nrm*e+np.array((hx,0,0)))
        w=nn;q=(np.arange(5)[:,None]*w+np.arange(nn-1)[None]).ravel();F=np.stack((q,q+1,q+w+1,q+w),1);V=np.concatenate(V);c=np.cross(V[F[2*(nn-1)+7][1]]-V[F[2*(nn-1)+7][0]],V[F[2*(nn-1)+7][3]]-V[F[2*(nn-1)+7][0]]);F=F if c@nrm[7]>0 else F[:,::-1];me.add(V,F,A=(.55,.5,.4,.8),C=(.135,.142,.138))
    for x in(1.637,1.700,1.766):
        for dz in(-.022,.022):screw(me,x,.0598,z+dz,1,.0042,0,(.5,.8,.7,.2))
    give('插销座'+s,me.build('壳|插销座'+s,[IRON],minv(o)))
    o=O['插销把'+s];me=Me();V,F,U=tube([(1.70,.084,z),(1.70,.092,z-.0005),(1.700,.101,z-.002),(1.700,.109,z-.0045)],[.0052,.0048,.0047,.0050],16);me.add(V,F,U,A=(0,.35,.1,1));V,F=lathe([(1e-5,-.0090),(.0045,-.0082),(.0082,-.0045),(.0092,0),(.0082,.0045),(.0045,.0082),(1e-5,.0090)],20,(1.70,.114,z-.006),'y');me.add(V,F,A=(0,.2,.05,1));give('插销把'+s,me.build('壳|插销把'+s,[BARE],minv(o),40))
o=O['锁盒'];me=Me();V,F=rbox((1.635,.0565,.960),(1.765,.0915,1.160),.0045,3,(10,3,14));V=V.copy();V[:,1]-=np.where(V[:,1]>.09,.0009*(1+n2(V[:,0]*22,V[:,2]*18,9)),0);cz=np.exp(-((V[:,0]-1.70)**2+(V[:,2]-1.10)**2)/.045**2);me.add(V,F,A=np.stack((np.clip(.22+.45*cz,0,1),.25+.4*cz,0*cz+.3,np.clip(cz*1.2,0,1)),1),C=(.080,.088,.086));[screw(me,x,.0912,z,1,.0048,0,(.6,.8,.5,.6)) for x in(1.648,1.752) for z in(.974,1.146)];V,F=lathe([(.030,-.0005),(.030,.0016),(.027,.0030),(.021,.0034)],36,(1.70,.0905,1.10),'y');me.add(V,F,A=(0,.5,.2,1),mat=1);V,F=rbox((1.612,.066,1.048),(1.640,.084,1.084),.0025,2);me.add(V,F,A=(0,.3,.15,1),mat=1);give('锁盒',me.build('壳|锁盒',[IRON,BARE],minv(o)))
o=O['旋钮'];me=Me();V,F=lathe([(.0175,0),(.0190,.0015),(.0190,.0065),(.0170,.0085),(.0100,.0092),(1e-5,.0094)],32,(1.70,.0925,1.10),'y');me.add(V,F,A=(0,.35,.1,1));V,F=rbox((1.6965,.098,1.083),(1.7035,.1165,1.117),.0022,2);a=.5;d=V-np.array((1.70,0,1.10));V=np.stack((1.70+d[:,0]*math.cos(a)-d[:,2]*math.sin(a),V[:,1],1.10+d[:,0]*math.sin(a)+d[:,2]*math.cos(a)),1);me.add(V,F,A=(0,.1,.0,1));give('旋钮',me.build('壳|旋钮',[BRASS],minv(o)))
for n,y,s in(('猫眼',.0565,1),('门外猫眼',-.0025,-1)):
    me=Me();V,F=lathe([(.0150,0),(.0152,.0015),(.0138,.0042),(.0105,.0056),(.0088,.0052),(.0082,.0030)],36,(2.05,y,1.52),'y' if s>0 else '-y');me.add(V,F,A=(0,.5,.25,1));V,F=lathe([(.0083,.0028),(.0070,.0040),(.0040,.0049),(1e-5,.0052)],24,(2.05,y,1.52),'y' if s>0 else '-y');me.add(V,F,mat=1);give(n,me.build('壳|'+n,[BRASS,LENS],minv(O[n])))
rv=[o for o in O if o.name.startswith('铆钉')];ps=np.array([o.matrix_world.translation for o in rv]);print('铆钉',len(rv),len({o.data.name for o in rv}))
for j,o in enumerate(rv):
    c=ps[j];V,F=lathe([(.0088,-.0012),(.0087,.0006),(.0074,.0029),(.0048,.0044),(1e-5,.0050)],16,(0,0,0),'y');me=Me();h=(j*37)%17/17;me.add(V+np.array((c[0],.0565,c[2])),F,A=(.15+.45*h**2,.35,.35+.4*h,.1),C=GRAY);give(o.name,me.build('壳|'+o.name,[IRON],minv(o)))
for n,z in(('合页',.25),('合页.001',1.0),('合页.002',1.80)):
    me=Me()
    for j in range(3):V,F=lathe([(.0050,z+j*.0467+.0002),(.0118,z+j*.0467+.0006),(.0130,z+j*.0467+.0020),(.0130,z+j*.0467+.0445),(.0118,z+j*.0467+.0460),(.0050,z+j*.0467+.0464)],26,(2.515,.035,0));me.add(V,F,A=(.40,.7,.7,.35),C=(.135,.142,.138))
    V,F=lathe([(1e-5,z-.0060),(.0050,z-.0058),(.0070,z-.0030),(.0070,z),(.0055,z+.002),(.0055,z+.138),(.0072,z+.140),(.0072,z+.1435),(.0052,z+.1465),(1e-5,z+.147)],18,(2.515,.035,0));me.add(V,F,A=(.5,.9,.8,.3),C=(.135,.142,.138))
    V,F=rbox((2.519,.0195,z+.002),(2.549,.0235,z+.138),.001,2);me.add(V,F,A=(.3,.4,.4,0),C=GRAY);bead(me,[(2.549,.0205,z+.004),(2.549,.0205,z+.136)],.0040,int(z*50),A=(.3,.6,.6,0));give(n,me.build('壳|'+n,[IRON],minv(O[n])))
o=O['踢脚钢板'];me=Me();P,f,_,_=grid((1.6305,-.031,.0305),(.839,0,0),(0,0,.259),100,34);x,z=P[...,0],P[...,2];e=np.clip(np.minimum(np.minimum(x-1.63,2.47-x),np.minimum(z-.03,.29-z))/.02,0,1);dd=e*(.0012*np.clip(n2(x*8,z*9,91),-1,2)+sum(a*np.exp(-((x-u)**2+(z-v)**2)/s**2) for u,v,s,a in((1.78,.12,.05,.0035),(1.98,.10,.07,.003),(2.13,.17,.03,.004),(2.32,.11,.05,.003),(1.70,.20,.025,.003))));cu=np.clip((1.70-x)/.07,0,1)**2*np.clip((z-.23)/.06,0,1)**2*.013;P[...,1]+=np.minimum(dd,.0022*0+dd)-cu;me.add(P,f,P[...,(0,2)],A=np.stack((0*x,np.clip(.25+.5*np.exp(-(z-.03)/.03)+.2*n2(x*6,z*6,92),0,1),np.clip(.30+.6*np.exp(-(z-.03)/.035)+.25*(1-e),0,1),0*x+1),-1).reshape(-1,4));P2=P.copy();P2[...,1]+=.0016;me.add(P2,f[:,::-1],P[...,(0,2)],A=(0,.6,.6,1))
V,F=rbox((1.6305,-.0292,.0305),(2.4695,-.0040,.2895),.0008,1);me.add(V,F,A=(.4,.8,.6,0),C=(.05,.05,.05),mat=1);[screw(me,x,-.0312,z,-1,.0050,0,(0,.7,.55,1)) for x in(1.655,1.85,2.05,2.25,2.447) for z in(.048,.272) if not(x<1.7 and z>.2)];give('踢脚钢板',me.build('壳|踢脚钢板',[BARE,IRON],minv(o)))
o=O['门外锁'];me=Me();V,F=rbox((1.6825,-.0105,1.2645),(1.7585,-.0030,1.3755),.0030,3,(8,1,10));me.add(V,F,A=np.stack((np.clip(.35+.4*np.exp(-((V[:,0]-1.72)**2+(V[:,2]-1.33)**2)/.03**2),0,1),0*V[:,0]+.4,0*V[:,0]+.3,np.exp(-((V[:,0]-1.72)**2+(V[:,2]-1.33)**2)/.03**2)),1),C=(.090,.094,.090));[screw(me,x,-.0105,z,-1,.0044,0,(.6,.8,.5,.6)) for x in(1.692,1.749) for z in(1.274,1.366)];give('门外锁',me.build('壳|门外锁',[IRON],minv(o)))
o=O['锁芯'];me=Me();V,F=lathe([(.0165,-.0355),(.0165,.0),(.0150,.0016),(.0128,.0018),(.0126,.0010),(1e-5,.0010)],36,(1.72,-.0452+.0,1.33),'-y');me.add(V,F,A=(0,.35,.15,1));V,F=rbox((1.7188,-.0466,1.3235),(1.7212,-.0460,1.3365),.0002,1);me.add(V,F,A=(0,1,1,0),mat=1);give('锁芯',me.build('壳|锁芯',[BRASS,LENS],minv(o)))

def frame(n,a,b,strike=False):
    o=O[n];me=Me();sub=[max(1,int(q/.03)) for q in np.subtract(b,a)];V,F=rbox(a,b,.0035,3,sub);V=V.copy();z=V[:,2];w=.24+.16*n2(V[:,0]*6+V[:,2]*4,V[:,1]*6,17)+.35*np.exp(-z/.12);g=.25+.5*np.exp(-((z-1.1)/.35)**2)*(1 if strike else .3);sh=0*z
    if strike:
        for q in(.55,1.05,1.55):e=np.exp(-((z-q)/.05)**2);w=w+.6*e;sh=sh+e
    me.add(V,F,A=np.stack((np.clip(w,0,1),np.clip(g,0,1),0*z+.45,np.clip(sh,0,1)),1),C=(.125,.135,.130))
    if strike:
        for q in(.55,1.55):V,F=rbox((1.5985,.001-.012,q-.030),(1.6015,.0185,q+.030),.0008,1);me.add(V,F,A=(0,.4,.3,1),mat=1);V,F=rbox((1.6010,-.003,q-.013),(1.6020,.016,q+.013),.0004,1);me.add(V,F,mat=2)
        for q in(.55,1.55):V,F=rbox((1.556,.0185,q-.034),(1.601,.0215,q+.034),.001,2);me.add(V,F,A=(0,.4,.4,1),mat=1);[screw(me,1.567,.0215,q+d,1,.0040,1,(0,.7,.5,1)) for d in(-.024,.024)];V,F,U=tube([(1.562,.030,q-.019),(1.562,.070,q-.019)],.0001,4)
    give(n,me.build('壳|'+n,[IRON,BARE,LENS],minv(o)))
frame('门框',(1.55,-.219,0),(1.60,.019,2.03),True);frame('门框.001',(2.50,-.219,0),(2.55,.019,2.03));frame('门框.002',(1.55,-.219,2.03),(2.55,.019,2.08))
o=O['门槛'];me=Me();V,F=rbox((1.55,-.22,0),(2.55,.02,.016),.004,3,(80,14,1));V=V.copy();m=np.exp(-np.abs((V[:,0]-2.05)/.30)**2.4);V[:,2]-=np.where(V[:,2]>.012,.0035*m+.0008*n2(V[:,0]*12,V[:,1]*14,3),0);me.add(V,F,A=np.stack((0*m,np.clip(.75-.6*m+.2*n2(V[:,0]*8,V[:,1]*12,4),0,1),np.clip(.85-.75*m,0,1),0*m+1),1));give('门槛',me.build('壳|门槛',[BARE],minv(o)))

RP=(.145,.150,.140)
for n in('梁','梁.001','梁.002','梁.003','梁.004','梁.005'):
    o=O[n];c=np.array(o.matrix_world.translation);h=np.array(o.bound_box[6]);V,F=rbox(c-h,c+h,.0022,2,(160,4,1) if h[1]>.02 else (160,1,6));V=V.copy();x=V[:,0];V[:,1]+=.0012*vnoise(x*1.3,33);A=np.stack((np.clip(.26+.17*n2(x*2.2,V[:,1]*9+V[:,2]*9,61)+.25*np.exp(-(4-np.abs(x))/.25),0,1),0*x+.35,np.clip(.45+.3*n2(x*1.1,0*x,62),0,1),0*x),1);me=Me();me.add(V,F,A=A,C=RP)
    if n in('梁','梁.003'):
        for q in np.arange(-3.85,3.9,.15):
            for d in(-.045,.045):V,F=lathe([(.0115,0),(.0112,.003),(.008,.0075),(1e-5,.0095)],12);me.add(V*(1,1,-1)+np.array((q,c[1]+d,c[2]-.0058)),F[:,::-1],A=(.35,.5,.6,0),C=RP)
    if n in('梁.001','梁.004'):
        for q in np.arange(-3.85,3.9,.15):
            for d in(-.045,.045):V,F=lathe([(.0115,0),(.0112,.003),(.008,.0075),(1e-5,.0095)],12);me.add(V*(1,1,-1)+np.array((q,c[1]+d,c[2]-.0058)),F[:,::-1],A=(.35,.5,.6,0),C=RP)
    give(n,me.build('壳|'+n,[IRON],minv(o)))
for k in range(3):
    s='' if k==0 else f'.{k:03d}';o=O['铁柱'+s];c=np.array(o.matrix_world.translation);me=Me();z=np.linspace(0,2.24,190);r=np.random.default_rng(k+3);dn=[(r.uniform(0,2*pi),r.uniform(.15,1.6),r.uniform(.015,.05),r.uniform(.001,.004)) for _ in range(9)]
    def rf(th,s_):
        q=1+.004*np.sin(3*th+s_*2+k)+.0035*n2(th*3,0*th+s_*6,70+k)
        for a,h,w,d in dn:q=q-d/.052*np.exp(-((np.angle(np.exp(1j*(th-a)))*.052)**2+(s_-h)**2)/w**2)
        return q
    V,F,U=tube(np.stack((0*z+c[0],0*z+c[1],z),1),.0515,48,False,rf);h=V[:,2];A=np.stack((np.clip(.13+.60*np.exp(-h/.09)+.17*np.exp(-((h-.42)/.16)**2)+.10*n2(U[:,0]*20,h*3,75+k)+.15*np.exp(-(2.24-h)/.08),0,1),np.clip(.18+.62*np.exp(-((h-1.15)/.35)**2)*(n2(U[:,0]*12,h*5,85+k)*.5+.6)+.5*np.exp(-h/.08),0,1),np.clip(.25+.7*np.exp(-h/.2),0,1),.0*h),1);me.add(V,F,U,A=A,C=(.165,.172,.158))
    V,F=lathe([(.0530,.0),(.0585,.0005),(.0570,.004),(.0520,.0075)],40,(c[0],c[1],.0095));me.add(V,F,A=(.5,.8,.7,0),C=RP);give('铁柱'+s,me.build('壳|铁柱'+s,[IRON],minv(o),60))
    o=O['柱脚'+s];q=o.matrix_world.translation;V,F=rbox((q.x-.11,q.y-.11,0),(q.x+.11,q.y+.11,.0098),.0025,2,(10,10,1));me=Me();me.add(V,F,A=(.55,.75,.8,0),C=RP)
    for a in(-.082,.082):
        for b in(-.082,.082):V,F=lathe([(.0150,.0098),(.0150,.0115),(.0118,.0118),(.0115,.0195),(.0105,.0208),(.0070,.0208),(.0070,.0290),(.0055,.0305),(1e-5,.0305)],6,(q.x+a,q.y+b,0));me.add(V,F,A=(.7,.8,1,0),C=RP)
    n=28;th=np.linspace(0,2*pi,4*n+1);V=[];sq=lambda t:np.stack((np.clip(np.cos(t)*1.5,-1,1),np.clip(np.sin(t)*1.5,-1,1)),1)
    for e,hh in((.108,.0075),(.122,.006),(.142,.0015),(.150,-.004)):V.append(np.c_[sq(th)*(e+.007*vnoise(th*3,k+int(e*900)))[:,None]+np.array((q.x,q.y)),hh+.0015*vnoise(th*5,k)])
    w=len(th);i=(np.arange(3)[:,None]*w+np.arange(w-1)[None]).ravel();me.add(np.concatenate(V),np.stack((i,i+1,i+w+1,i+w),1)[:,::-1],mat=1);give('柱脚'+s,me.build('壳|柱脚'+s,[IRON,CRUST],minv(o)))
    o=O['柱帽'+s];q=o.matrix_world.translation;V,F=rbox((q.x-.10,q.y-.10,2.2285),(q.x+.10,q.y+.10,2.2395),.002,2,(8,8,1));me=Me();me.add(V,F,A=(.3,.4,.6,0),C=RP)
    for a in(-.075,.075):
        for b in(-.045,.045):V,F=lathe([(.0125,0),(.0125,.009),(.0112,.0105),(1e-5,.0105)],6);me.add(V*(1,1,-1)+np.array((q.x+a,q.y+b,2.2285)),F[:,::-1],A=(.5,.6,.9,0),C=RP)
    give('柱帽'+s,me.build('壳|柱帽'+s,[IRON],minv(o)))
WET=[]
def axisof(n):
    o=O[n];L=o.bound_box[6][2];a=np.array(o.matrix_world@Vector((0,0,0)));b=np.array(o.matrix_world@Vector((0,0,L)));return o,a,b,L
def pipe(n,rad,mat,C,hub=None,every=1.5,off=.7,A0=(.12,.35,.35,0),sd=0,wob=.002,wet=0,N_=28):
    o,a,b,L=axisof(n);u=(b-a)/L;k=max(12,int(L/.05));s=np.linspace(0,L,k);d1=np.cross(u,(0,0,1.)) if abs(u[2])<.9 else np.array((1.,0,0));d1/=np.linalg.norm(d1);d2=np.cross(u,d1);P=a+np.outer(s,u)+np.outer(wob*vnoise(s*.8,sd),d1)+np.outer(wob*vnoise(s*.7,sd+9),d2);V,F,U=tube(P,rad,N_,True,lambda th,q:1+.006*n2(th*2,0*th+q*7,sd));me=Me();q=U[:,1];jo=np.arange(off,L,every) if hub else np.array([]);j=np.exp(-(np.abs(q[:,None]-jo[None]).min(1)/.10)) if len(jo) else 0*q
    up=np.clip((V-(a+np.outer(q,u)))[:,2]/rad,-1,1);X=np.stack((np.clip(A0[0]+.35*j+.12*n2(U[:,0]*9,q*3,sd+3),0,1),np.clip(A0[1]+.55*np.clip(up,0,1),0,1),np.clip(A0[2]+.5*j+.25*np.clip(-up,0,1),0,1),0*q+A0[3]),1);me.add(V,F,U,A=X,C=C)
    for z in jo:
        c=a+u*z;pr=hub(rad);V,F,U=tube(np.array([c+u*h for _,h in pr]),[w for w,_ in pr],N_);me.add(V,F,U,A=(.35,.5,.7,A0[3]),C=C)
    give(n,me.build('壳|'+n,[mat],minv(o),45))
    if wet:WET.append((a,b,rad,wet,jo*0+jo if len(jo) else []))
castiron=lambda r:[(r,-.060),(r*1.10,-.058),(r*1.16,-.050),(r*1.17,-.012),(r*1.32,-.006),(r*1.35,.004),(r*1.33,.016),(r*1.18,.022),(r*1.10,.024),(r*1.03,.020)]
coup=lambda r:[(r,-.034),(r*1.20,-.032),(r*1.27,-.028),(r*1.24,-.020),(r*1.24,.020),(r*1.27,.028),(r*1.20,.032),(r,.034)]
sold=lambda r:[(r,-.017),(r*1.06,-.0155),(r*1.12,-.013),(r*1.12,.013),(r*1.06,.0155),(r,.017)]
CI=(.085,.086,.080)
pipe('排水管',.055,IRON,CI,castiron,1.52,.62,(.17,.35,.5,0),11,.004,.5);pipe('排水管.001',.055,IRON,CI,castiron,1.52,.9,(.17,.35,.5,0),12,.004,.5);pipe('立管',.053,IRON,CI,castiron,1.52,.46,(.20,.45,.5,0),13,.002)
pipe('消防管',.029,IRON,(.155,.030,.022),coup,3.05,1.3,(.10,.35,.4,0),14,.002,1.);pipe('消防管.001',.023,IRON,(.155,.030,.022),coup,2.4,.05,(.10,.35,.4,0),15,.002,1.)
for i,n in enumerate(('铜管','铜管.001','铜管.002','铜管.003','立管.001','立管.002')):pipe(n,.0138,CU,(.2,.1,.05),sold,2.6,1.1+.3*i,(0,.15,.22,1),20+i,.005,1.4 if i<2 else (.5 if i<4 else 0),20)
o,a,b,L=axisof('暖气管');s=np.linspace(0,L,520);P=a+np.outer(s,(b-a)/L);P[:,2]+=.004*vnoise(s*1.1,3)-.003;V,F,U=tube(P,.060,36,True,lambda th,q:1+.020*n2(th*1.6,0*th+q*5,31)+.012*n2(th*5,0*th+q*22,32)-.05*np.exp(-(((q+.3)%.92-.46)/.008)**2));q=U[:,1];up=(V[:,2]-2.2)/.06;X=np.stack((0*q,np.clip(.25+.7*np.clip(up,0,1)+.25*n2(q*2,up,33),0,1),np.clip(.15+.5*(n2(q*1.3,0*q,34)>.8)+.35*np.clip(-up,0,1)*(n2(q*1.7,0*q,35)>.3),0,1),0*q),1);me=Me();me.add(V,F,U,A=X)
for z in np.arange(.16,L,.92):V,F,U=tube([a+(b-a)/L*(z+d) for d in(-.0085,-.0075,.0075,.0085)],[.0585,.0600,.0600,.0585],36);me.add(V,F,U,A=(0,.5,.5,1),mat=1)
give('暖气管',me.build('壳|暖气管',[LA,BARE],minv(o),50))

small=m_bare('壳_镀锌',(.30,.305,.31),True);small['swap']=json.dumps(['镀锌']);OUT['镀锌']=small
bp=m_bare('壳_旧铜件',(.26,.16,.075),True);bp['swap']=json.dumps(['旧铜管']);OUT['铜件']=bp

me=Me();r=np.random.default_rng(8);cnt=0
def drop(c,rad,long):
    V,F=lathe([(1e-5,-1.),(.42,-.93),(.76,-.70),(.97,-.30),(1.,.0),(.90,.42),(.78,.62)],10);V=V*np.array((rad,rad,rad*long));me.add(V+c,F)
for a,b,rad,wet,jo in WET:
    L=np.linalg.norm(b-a);u=(b-a)/L;side=np.cross(u,(0,0,1.));side/=np.linalg.norm(side)
    for _ in range(int(L*26*wet)):
        s=r.uniform(0,L);
        if vnoise(np.array([s*1.7]),int(rad*9999))[0]<-.15:continue
        cl=int(r.integers(1,4))
        for _ in range(cl):
            t=r.normal(0,.30);w=min(.0036,r.lognormal(-6.55,.38));c=a+u*np.clip(s+r.normal(0,.012),0,L)+side*math.sin(t)*rad+np.array((0,0,-math.cos(t)*rad));drop(c+np.array((0,0,w*.25)),w,1.0+.45*(w>.0022));cnt+=1
for k in range(3):
    c=np.array(O['铁柱'+('' if k==0 else f'.{k:03d}')].matrix_world.translation)
WATER=me.build('壳_冷凝水珠',[DP],None,180);print('水珠',cnt)

EN=(.44,.415,.325)
def fixture(tubes,L=.63,W=.0575,zt=.025,sock=False):
    me=Me();sec=[(-.62*W,zt),(-.98*W,zt-.002),(-W,zt-.006),(-W,-zt*.10),(-.90*W,-zt*.62),(-.52*W,-zt*.98),(-.40*W,-zt),(-.12*W,-zt),(-.10*W,-zt+.0022),(.10*W,-zt+.0022),(.12*W,-zt),(.40*W,-zt),(.52*W,-zt*.98),(.90*W,-zt*.62),(W,-zt*.10),(W,zt-.006),(.98*W,zt-.002),(.62*W,zt)];x=np.linspace(-L,L,90);k=len(sec);V=np.concatenate([np.stack((x,0*x+y+.0006*vnoise(x*5,3),0*x+z+.0008*vnoise(x*3,5)),1) for y,z in sec]);w=len(x);i=(np.arange(k-1)[:,None]*w+np.arange(w-1)[None]).ravel();F=np.stack((i,i+1,i+w+1,i+w),1)[:,::-1];e=np.exp(-(L-np.abs(V[:,0]))/.05);me.add(V,F,A=np.stack((np.clip(.10+.42*e+.12*n2(V[:,0]*6,V[:,1]*40,8),0,1),np.clip(.18+.45*(V[:,2]>0)+.2*n2(V[:,0]*4,V[:,1]*30,9),0,1),np.clip(.3+.6*e,0,1),0*e),1),C=EN)
    for sg in(-1,1):V,F=rbox((min(sg*L,sg*(L-.004)),-W*1.015,-zt*1.03),(max(sg*L,sg*(L-.004)),W*1.015,zt),.0015,2);me.add(V,F,A=(.42,.5,.75,0),C=EN)
    for q in(-.42,.0,.42):V,F=lathe([(.0060,0),(.0058,.0014),(.0030,.0026),(1e-5,.0026)],14);me.add(V*(1,1,-1)+np.array((q*L*1.4,0,-zt+.0022)),F[:,::-1],A=(.5,.7,.8,.4),C=EN)
    for y,z in tubes if sock else ():
        for sg in(-1,1):me.add(*holder(np.array((sg*.606,y,z))),A=(.1,.5,.1,0),C=(.50,.47,.38))
    return me
def holder(c):
    V,F=rbox((-.0085,-.0135,-.0175),(.0085,.0135,.0290),.0045,3,(2,3,5));V=V.copy();V[:,1]*=np.where(V[:,2]<-.004,1.10,.92);return V+c,F
for o in O:
    if o.name.startswith('灯架') and o.parent:break
FX=fixture(()).build('壳灯架',[IRON],None,30);OUT[FX.name]=FX;fy=fixture([(0,-.04)],sock=True).build('壳灯架_单管',[IRON],None,30);fy.transform(Matrix.Rotation(pi/2,4,'Z'));OUT[fy.name]=fy
me=Me();V,F=holder(np.array((0,0,-.010)));me.add(V,F,A=(.12,.6,.15,0),C=(.50,.47,.38));q=me.build('壳灯脚',[IRON],None,40);OUT[q.name]=q
me=Me();V,F=lathe([(.0100,0),(.0131,.0004),(.0136,.002),(.0136,.0150),(.0130,.0156),(.0136,.0162),(.0136,.0190),(.0127,.0200),(.0127,.0232),(.0126,.0255)],28);me.add(V,F,A=(0,.35,.3,1));q=me.build('壳灯管端',[small],None,40);OUT[q.name]=q

EX=bpy.data.collections.new('壳_加的');bpy.context.scene.collection.children.link(EX)
def extra(name,me):o=O.new(name,me);EX.objects.link(o);return o
extra('壳_冷凝水珠',WATER).visible_shadow=False
H=readpx('floor_h')[...,0]
def fz(x,y):return (samp(H[...,None],(np.asarray(x)+4.2)/8.4,(np.asarray(y)+3.2)/16.4)[...,0]-1)*.0075

me=Me()
def ramp(p0,p1,inn,sd):
    p0,p1,inn=map(np.array,(p0,p1,inn));L=np.linalg.norm(p1-p0);n=int(L/.012);s=np.linspace(0,L,n+1);b=p0+np.outer(s/L,p1-p0);w=np.clip(.010+.011*vnoise(s*2.2,sd)+.005*vnoise(s*19,sd+1),0,.05);h=w*np.clip(.42+.12*vnoise(s*9,sd+2),.2,.7);V=[]
    for q,k in((-.12,1.),(.10,.92),(.35,.50),(.65,.20),(1.0,-.02)):xy=b+inn*(w*q*(1+.15*vnoise(s*60,sd+int(q*50))))[:,None];V.append(np.c_[xy,fz(xy[:,0],xy[:,1])+h*k*(1+.25*vnoise(s*55,sd+9+int(q*50)))-.0008])
    ww=n+1;i=(np.arange(4)[:,None]*ww+np.arange(n)[None]).ravel();F=np.stack((i,i+1,i+ww+1,i+ww),1);V=np.concatenate(V);c=np.cross(V[1]-V[0],V[ww]-V[0]);me.add(V,F if c[2]>0 else F[:,::-1])
for a in(((-4,0),(-4,12.5),(1,0),1),((4,0),(4,12.5),(-1,0),2),((-4,12.5),(4,12.5),(0,-1),3),((-4,0),(1.55,0),(0,1),4),((2.55,0),(4,0),(0,1),5),((1.51,-1.34),(1.51,-.22),(1,0),6),((2.59,-1.34),(2.59,-.22),(-1,0),7),((1.51,-1.345),(2.59,-1.345),(0,1),8)):ramp(*a)
extra('壳_墙根灰',me.build('壳_墙根灰',[SOOT],None,180))

me=Me();r=np.random.default_rng(77)
def nearwall(spread):
    k=r.random();d=abs(r.normal(0,spread))+.006
    if k<.24:return np.array((-4+d,r.uniform(.1,12.4)))
    if k<.48:return np.array((4-d,r.uniform(.1,12.4)))
    if k<.60:return np.array((r.uniform(-3.9,3.9),12.5-d))
    if k<.86:x=r.uniform(-3.9,3.9);return np.array((x,(d if not 1.5<x<2.6 else d+.05)))
    return np.array((r.choice((1.51+d,2.59-d)),r.uniform(-1.3,-.25)))
def piece(xy,L,Wd,curl,col,sd,lift=.0006,nu=5,nv=4,rag=.25):
    P,f,S_,T=grid((-.5,-.5,0),(1,0,0),(0,1,0),nu,nv);x,y=P[...,0],P[...,1];prof=np.sqrt(np.clip(1-(2*y)**2*.92,0,1));x=x*Wd*prof*(1+rag*n2(y*5,0*y+sd,sd%999));y=y*L*(1+.15*n2(x*90,0*x,sd%777));z=curl*(np.abs(x)/Wd*2)**2*Wd*.45+curl*(np.abs(y)/L*2)**2*L*.18*(1+.5*n2(x*60,y*60,sd%555));z-=z.min();a=r.uniform(0,6.3);tl=r.normal(0,.10,2);X=x*math.cos(a)-y*math.sin(a)+xy[0];Y=x*math.sin(a)+y*math.cos(a)+xy[1];Z=z+lift+np.maximum(0,x*tl[0]+y*tl[1])+fz(xy[0],xy[1]);me.add(np.stack((X,Y,Z),-1),f,np.stack((x,y),-1),C=col)
G=[(.115,.135,.040),(.16,.165,.060),(.085,.095,.030),(.15,.115,.045),(.09,.062,.028),(.235,.235,.150)]
for i in range(330):piece(nearwall(.10),r.uniform(.012,.055),r.uniform(.006,.030),r.uniform(.1,.9),np.array(G[r.integers(6)])*r.uniform(.6,1.15),i)
for i in range(150):q=np.array((r.normal(2.05,.75),abs(r.normal(0,1.6))+.1));piece(q,r.uniform(.008,.032),r.uniform(.004,.016),r.uniform(.0,.35),np.array(G[r.integers(6)])*r.uniform(.4,.9),1000+i)
for i in range(420):piece(nearwall(.05),r.uniform(.004,.024),r.uniform(.003,.017),r.uniform(.1,.8),np.array(((.40,.375,.315),(.20,.255,.205),(.33,.31,.26))[r.integers(3)])*r.uniform(.7,1.1),2000+i,nu=3,nv=3,rag=.5)
for i in range(60):piece(nearwall(.16),r.uniform(.01,.04),r.uniform(.006,.022),r.uniform(.2,1.),np.array(((.45,.43,.38),(.36,.12,.08),(.30,.22,.12))[r.integers(3)]),3000+i,rag=.1)
for i in range(3600):
    u=r.random();q=nearwall(.09) if u<.62 else np.array((r.uniform(1.6,2.5),r.uniform(-.2,.5))) if u<.72 else np.array((r.uniform(-3.8,3.8),r.uniform(.1,12.3)));w=min(.0065,r.lognormal(-6.35,.5));V=np.array([(1,0,0),(-.5,.87,0),(-.5,-.87,0),(.25,.3,.8),(-.35,-.1,.65)])*w*r.uniform(.6,1.3,(5,3))+np.array((q[0],q[1],fz(*q)-.0002));me.add(V,[(0,1,3),(1,4,3),(1,2,4),(2,0,3,4)],C=np.array((.16,.15,.13))*r.uniform(.4,1.6))
extra('壳_碎屑',me.build('壳_碎屑',[DE],None,40))

me=Me();W1=readpx('wall_m1');FK=readpx('flake');CM=readpx('ceil_m');BD=readpx('brick_d')
def curl(o,u,v,n,L,Wd,cv,sd,col):
    P,f,S_,T=grid((-.5,0,0),(1,0,0),(0,1,0),5,6);x,y=P[...,0],P[...,1];w=Wd*(1-.55*y**2)*(1+.25*n2(y*4,0*y+sd,sd%997));a=y*cv;R_=L/cv;X=x*w+.12*L*n2(y*3,x*2,sd%991);Y=R_*np.sin(a);Z=R_*(1-np.cos(a))+.0004;Q=o+X[...,None]*u+Y[...,None]*v+Z[...,None]*n;me.add(Q,f,np.stack((X,Y),-1),C=col);me.add(Q-n*.0005,f[:,::-1],np.stack((X,Y),-1),C=np.array((.26,.245,.21)))
CR_=np.array((.40,.375,.315));got=0
for i in range(60000):
    if got>620:break
    k=r.choice(4,p=(.2,.2,.12,.48));L0=(12.9,12.9,8.4,8.4)[k];s=r.uniform(.25,L0-.25) if k<3 or r.random()<.35 else 4.2-r.uniform(.6,3.4);z=r.uniform(.03,2.38)
    if k==3 and 1.62<s<2.68 and z<2.1:continue
    uv=wallrow(k,np.array([s]),np.array([z]));m=samp(W1,uv[:,0],uv[:,1])[0];p=lambda S_,Z_:samp(W1,wallrow(k,S_,Z_)[:,0],wallrow(k,S_,Z_)[:,1])[:,0]+1.05*(samp(FK,S_/1.2+.3,Z_/1.2+.1,True)[:,0]-.52)
    d=.010;q=p(np.array([s,s+d,s-d,s,s]),np.array([z,z,z,z+d,z-d]))
    if not .47<q[0]<.53:continue
    g=np.array((q[1]-q[2],q[3]-q[4]));gn=np.linalg.norm(g)
    if gn<.02:continue
    g/=gn;S3={0:(np.array((-4.002,s-.2,z)),np.array((0,1.,0)),np.array((1.,0,0))),1:(np.array((4.002,12.7-s,z)),np.array((0,-1.,0)),np.array((-1.,0,0))),2:(np.array((s-4.2,12.502,z)),np.array((1.,0,0)),np.array((0,-1.,0))),3:(np.array((4.2-s,-.002,z)),np.array((-1.,0,0)),np.array((0,1.,0)))}[k];o_,h_,n_=S3;v=g[0]*h_+g[1]*np.array((0,0,1.));u=np.cross(v,n_);L=r.lognormal(-4.1,.42);curl(o_-v*L*.55,u,v,n_,L,L*r.uniform(.7,2.2),r.uniform(.5,1.5),i,CR_*r.uniform(.75,1.05));got+=1
print('墙上漆皮',got);got=0
for i in range(60000):
    if got>260:break
    x,y=r.uniform(-3.9,3.9),r.uniform(.05,12.4);p=lambda X,Y:samp(CM,(X+4.2)/8.4,(Y+.2)/12.9)[:,0]+1.05*(samp(FK,(X*math.cos(0)+0)/1.05+.13,Y/1.05+.6,True)[:,0]-.52);d=.012;q=p(np.array([x,x+d,x-d,x,x]),np.array([y,y,y,y+d,y-d]))
    if not .46<q[0]<.54:continue
    g=np.array((q[1]-q[2],q[3]-q[4]));gn=np.linalg.norm(g)
    if gn<.02:continue
    g/=gn;v=np.array((g[0],g[1],0));n_=np.array((0,0,-1.));u=np.cross(v,n_);L=r.lognormal(-3.75,.45);curl(np.array((x,y,2.4215))-v*L*.6,u,v,n_,L,L*r.uniform(.7,2.),r.uniform(.4,1.7),i,np.array((.40,.385,.335))*r.uniform(.8,1.05));got+=1
print('顶上漆皮',got);extra('壳_翘漆皮',me.build('壳_翘漆皮',[DE],None,60))

me=Me()
for y,s in((.0015,1),):
    for a,b in(((1.548,0),(1.548,2.082)),((2.552,2.082),(2.552,0)),((1.548,2.082),(2.552,2.082))):
        n=int(np.hypot(b[0]-a[0],b[1]-a[1])/.01);t=np.linspace(0,1,n);P=np.stack((a[0]+(b[0]-a[0])*t,0*t+y,a[1]+(b[1]-a[1])*t),1);V,F,U=tube(P,.0095*(1+.30*vnoise(t*n*.06,int(a[0]*9+b[1]*5))+.12*vnoise(t*n*.5,3)),8);me.add(V,F,U)
extra('壳_门框灰缝',me.build('壳_门框灰缝',[CRUST],None,180))

DS=bpy.data.collections.new('壳_门整套');bpy.context.scene.collection.children.link(DS);piv=O['钢板门_转轴'];byname={n:m for m in OUT.values() if m.get('for') for n in json.loads(m['for'])}
SHOW=['门框','门框.001','门框.002','门槛','合页','合页.001','合页.002']+[c.name for c in piv.children]
for n in SHOW:
    o=O[n]
    if n in byname:q=O.new('壳门_'+n,byname[n])
    elif o.type=='CURVE':d=o.data.copy();d.materials[0]=HAND;q=O.new('壳门_'+n,d)
    elif n=='告示':continue
    else:continue
    DS.objects.link(q);mv=o.parent is not None;m=(piv.matrix_world.inverted()@o.matrix_world) if mv else o.matrix_world;q['位']=[x for r_ in m for x in r_]
    if mv:q['动']=1
q=O.new('壳门_门框灰缝',bpy.data.meshes['壳_门框灰缝']);DS.objects.link(q);q['位']=[x for r_ in Matrix() for x in r_]

for m,names in((HAND,['拉手','门外拉手']),(RAIL,['扶手','梯扶手']),(small,['扶手架','扶手架.001','扶手架.002','扶手架.003'])):
    m['objs']=json.dumps(names,ensure_ascii=False);OUT[m.name]=m
OUT['水泥']=TR;OUT['顶']=CE;OUT['楼梯墙']=ST
ids=set(OUT.values())|set(EX.objects)|{EX}|set(DS.objects)|{DS}
hm=img('floor_h');hm.use_fake_user=True;ids.add(hm)
for i in ids:
    if hasattr(i,'use_fake_user') and not isinstance(i,(bpy.types.Object,bpy.types.Collection)):i.use_fake_user=True
out='/home/user/vrcg/cluster/sets/s13_a_shell.blend' if '--final' in sys.argv else '/root/w/shell/s13_a_shell.blend'
bpy.data.libraries.write(out,ids,compress=True);import os;print('写出',os.path.getsize(out)/1e6,'MB；网格',sum(len(m.vertices) for m in OUT.values() if hasattr(m,'vertices')))

bad=[m.name for m in OUT.values() if hasattr(m,'vertices') and m.validate(clean_customdata=False)];print('坏网格',bad)
for q in list(EX.objects):O.remove(q)
bpy.data.collections.remove(EX)
import importlib.util,time
before={o.name:(tuple(o.location),tuple(o.rotation_euler),o.parent and o.parent.name) for o in bpy.context.scene.objects if not o.name.startswith('壳')};sp=importlib.util.spec_from_file_location('sh','/root/w/shell/s13_dress_shell.py');sh=importlib.util.module_from_spec(sp);sp.loader.exec_module(sh);sh.FILE=out
bbs={o.name:np.array(o.bound_box) for o in bpy.context.scene.objects if o.type=='MESH'};t=time.time();sh.apply();sh.apply();bpy.context.view_layer.update();print('装上用',round(time.time()-t,1),'秒')
aft={o.name:(tuple(o.location),tuple(o.rotation_euler),o.parent and o.parent.name) for o in bpy.context.scene.objects};print('动了位置的',[n for n in before if before[n]!=aft.get(n)],'没换的',sorted({o.name.split('.')[0] for o in bpy.context.scene.objects if o.type=='MESH' and not o.get('壳')}))
for n,b in bbs.items():
    a=np.array(O[n].bound_box);d=max(np.abs(a.min(0)-b.min(0)).max(),np.abs(a.max(0)-b.max(0)).max())
    if d>.012:print('外形差',n,round(float(d),3),a.min(0).round(3),a.max(0).round(3),b.min(0).round(3),b.max(0).round(3))
print('Principled',[(n,sum(x.type=='BSDF_PRINCIPLED' for x in O[n].data.materials[0].node_tree.nodes)) for n in('地面','插销','插销把','门扇')])
