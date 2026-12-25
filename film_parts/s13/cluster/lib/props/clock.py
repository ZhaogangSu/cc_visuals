"""render script"""
import bpy,os,sys,math,random
from mathutils import Vector,Matrix
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[p for p in(HERE,) if p not in sys.path]
import pk13 as K
D=bpy.data; mm=.001; ZD=17.0
def _mats(color):
    m=K.once; c={'red':(.17,.012,.012),'cream':(.50,.43,.29)}[color]; ec={'red':(.34,.07,.05),'cream':(.62,.57,.45)}[color]
    def dial():
        s=K.N('钟_面纸'); s.l(s.mix(s.R(s.noise(20,4),.3,.7,0,.12),s.tex('clock_dial.jpg'),(.42,.33,.18)),s.b.inputs['Base Color']); s.l(s.R(s.noise(70,4),.3,.7,.42,.62),s.b.inputs['Roughness'])
        h=s.n('Bump'); h.inputs['Distance'].default_value=.0022; h.inputs['Strength'].default_value=.55; s.l(s.tex('clock_dial_h.jpg',True),h.inputs['Height']); g=s.n('Bump'); g.inputs['Distance'].default_value=.00008; g.inputs['Strength'].default_value=.5; s.l(s.noise(2600,3),g.inputs['Height']); s.l(h.outputs[0],g.inputs['Normal']); s.l(g.outputs[0],s.b.inputs['Normal']); s.b.inputs['Specular IOR Level'].default_value=.35; return s.m
    return dict(case=m('钟_壳'+color,lambda:K.worn('钟_壳'+color,c,.24,grain=(420,.10),edge=(.5,ec),dirt=.7,finger=.30,dust=.75,scratch=.3,gsize=.16,var=.22,edger=.7,ao=6)),
     back=m('钟_背壳',lambda:K.worn('钟_背壳',(.045,.042,.040),.5,grain=(1800,.2),dirt=.4,dust=.6)), dial=m('钟_面',dial),
     lens=m('钟_面罩',lambda:K.clear('钟_面罩',(.97,.955,.90),.035,.42,.30,.30,.15,rim=(112,139,(.80,.60,.28)),bump=.35)),
     hand=m('钟_黑针',lambda:K.worn('钟_黑针',(.012,.012,.013),.30,grain=(900,.03),edge=(.55,(.45,.44,.42)),dirt=.1,dust=.45,edger=.25,finger=.1)), red=m('钟_红针',lambda:K.worn('钟_红针',(.42,.022,.014),.32,grain=(900,.03),edge=(.3,(.5,.3,.25)),dirt=.1,dust=.3,edger=.2,finger=.1)),
     brass=m('钟_铜',lambda:K.worn('钟_铜',(.55,.36,.13),.32,metal=1,grain=(700,.05),dirt=.7,dirtc=(.05,.05,.02),dust=.2,var=.3)), mov=m('钟_机芯',lambda:K.worn('钟_机芯',(.016,.016,.017),.42,grain=(2200,.2),dirt=.3,dust=.6)),
     met=m('钟_铁',lambda:K.worn('钟_铁',(.40,.38,.35),.38,metal=1,grain=(700,.05),dirt=.8,dirtc=(.09,.035,.012),dust=.2,var=.35)), cell=m('计_电池皮',lambda:K.worn('计_电池皮',(.1,.1,.1),.33,'calc_cell.jpg',None,facing=False,grain=(500,.03),edge=(.2,(.5,.5,.45)),dirt=.3,dust=.1)))
def _hand(name,L,w0,w1,tail,z,m,par,rib=.35,t=.35,taper=.93,hub=5.2):
    """render script"""
    b=K.B(); P=[(-tail,w0*.8),(-tail+1,w0),(0,w0*1.05),(L*taper,w1),(L,.25 if w1>.8 else w1*.8)]; R=[]
    for s in(1,-1): R.append([(s*w/2,y) for y,w in(P if s>0 else P[::-1])])
    out=R[0]+R[1]; b.loft([[(x,y,z-t) for x,y in out],[(x,y,z) for x,y in out]],0,(1,0)); n=len(P)
    V=[];F=[]
    for y,w in P: V+=[(-w/2,y,z),(0,y,z+rib*min(1,w/2)),(w/2,y,z)]
    for i in range(n-1): F+=[(3*i,3*i+1,3*i+4,3*i+3),(3*i+1,3*i+2,3*i+5,3*i+4)]
    F+=[(0,2,1),(3*n-3,3*n-2,3*n-1)]; b.add(V,F); b.lathe([(0,z-t),(hub,z-t),(hub+.25,z-.05),(hub,z+.15),(hub*.6,z+.15),(hub*.55,z+.7),(0,z+.7)],32,caps=(0,0)); return b.obj(name,m,par,ang=.5,weld=.002)
def _build(par,color='red'):
    m=_mats(color); e=par

    b=K.B(); A=[(146,2),(148.5,2.4),(149.6,4),(150,8),(150,20),(149.6,27),(148.2,33),(145.6,37.6),(142.6,40.2),(140.2,41),(138.6,40.4),(137.9,38.8),(137.6,36.4),(137.2,36),(135.2,35.4),(134.6,34.8),(134.4,33.6)]; b.lathe(A,192,caps=(0,0)); b.lathe([(134.4,33.6),(136.6,31),(137.4,16),(143.5,14),(143.8,2.4),(146,2)],192,caps=(0,0))
    o=b.obj('外圈',m['case'],e,ang=.7,weld=.002);
    b=K.B(); b.lathe([(143.4,3.2),(45,3.2),(43.5,4.2),(43.5,15.5),(0,15.5)],96,caps=(0,0),flip=True); b.lathe([(143.4,14),(143.4,3.2)],96,caps=(0,0))
    for i in range(12): a=i*K.TAU/12+.13; M=Matrix.Rotation(a,4,'Z'); b.box((50,-.8,1.2),(142,.8,3.4),0,.2,M)
    b.obj('背壳',m['back'],e)

    n=96; V=[(0,0,ZD)];F=[]; Rr=[4,20,45,70,95,115,130,138]; r=random.Random(5)
    for j,q in enumerate(Rr): V+=[(q*math.cos(K.TAU*i/n),q*math.sin(K.TAU*i/n),ZD+(.18*math.sin(3*K.TAU*i/n+q*.05)+.10*math.sin(7*K.TAU*i/n))*(q/138)**2) for i in range(n)]
    F+=[(0,1+i,1+(i+1)%n) for i in range(n)]+[(1+(j)*n+i,1+(j+1)*n+i,1+(j+1)*n+(i+1)%n,1+j*n+(i+1)%n) for j in range(len(Rr)-1) for i in range(n)]
    b=K.B(); b.add(V,F); b.obj('钟面',m['dial'],e,uv=(276,276,0,0),ang=3,wn=False)

    b=K.B(); P=[]
    for i in range(15): q=137.0*(1-i/14); P.append((max(q,0),34.6+4.6*(1-(q/137)**2) if i else 34.2))
    b.lathe([(137.2,33.2)]+P[:-1]+[(.01,39.2)],160,caps=(0,0)); b.obj('面罩',m['lens'],e,ang=3,wn=False,weld=.03)
    h=_hand('钟_时针',70,9.5,6.0,16,ZD+4.0,m['hand'],e); mi=_hand('钟_分针',100,7.4,4.0,20,ZD+6.4,m['hand'],e); s=_hand('钟_秒针',112,1.7,1.0,30,ZD+8.8,m['red'],e,.12,.3,.97,3.4)
    b=K.B(); b.box((-3.2,-34,ZD+8.5),(3.2,-17,ZD+8.85),0,.5); w=b.obj('秒针尾',m['red'],s)
    b=K.B(); b.lathe([(8.4,ZD-.2),(8.6,ZD+.5),(8.6,ZD+.9),(6.4,ZD+1.0),(6.2,ZD+2.4),(4,ZD+2.7),(4,ZD+3.6),(2.6,ZD+3.7),(2.6,ZD+6.2),(1.1,ZD+6.3),(1.1,ZD+8.5)],6,caps=(1,1)); b.obj('轴螺母',m['brass'],e,ang=.4)
    b=K.B(); b.lathe([(2.6,ZD+9.4),(2.7,ZD+10.4),(2.2,ZD+11.1),(1.2,ZD+11.5),(0,ZD+11.6)],28,caps=(1,0)); b.obj('轴帽',m['red'],s)

    b=K.B(); b.box((-28,-28,-12+3),(28,28,4),0,1.4); b.box((-26,-26.5,-9.9),(26,-9,-8.6),0,.5); b.box((-4,28,-2),(4,33,0),0,.4); b.lathe([(7,-11.8),(7.2,-11.4),(7.2,-9)],24,(12,12,0),caps=(1,0),flip=True)
    for i in range(24): a=i*K.TAU/24; b.box((6.9,-.35,-11.6),(7.6,.35,-9.2),0,.1,Matrix.Translation((12,12,0))@Matrix.Rotation(a,4,'Z'))
    b.obj('机芯',m['mov'],e); M=Matrix.Rotation(math.pi/2,4,'Y'); b=K.B(); b.lathe([(0,-25),(5.5,-25),(7.0,-24.6),(7.2,-24.2),(7.2,23.4),(6.2,23.8),(2.75,24),(2.75,25.1),(0,25.2)],28,M=M,caps=(0,0)); b.obj('钟电池',m['cell'],e,loc=(0,-17.5,-4.4),uv=lambda x,y,z:(math.atan2(y,z)/K.TAU+.5,x/48.6+.5))
    b=K.B(); b.pipe([(0,31,-1),(0,40,-1.2),(0,47,-1.5)],1.1,8); b.pipe([(4*math.cos(a),51+4*math.sin(a),-1.5) for a in[K.TAU*i/16 for i in range(16)]],1.0,8,cyc=True); b.obj('挂钩',m['met'],e)
    for o in e.children_recursive:
        if o.name.split('.')[0] in('机芯','钟电池','挂钩'): o.location.z+=.0118
    return e
def build(loc=(0,0,0),rz=0,color='red'):
    e=K.empty('挂钟',None,loc,0); e.rotation_euler=(math.pi/2,0,rz); return _build(e,color)
def dress(color='red'):
    old=D.objects['塑料钟'];
    for o in old.children_recursive: o.name='旧'+o.name; o.hide_render=o.hide_viewport=True; o.animation_data_clear()
    old['旧钟']=1; e=K.empty('挂钟_新',old); return _build(e,color)
def hand(e,n): return next(o for o in e.children_recursive if o.name.split('.')[0]==n)
def run(e,h=1,m=56,s=0,frames=300,start=1,fps=30,loose=1.0,stop=None,seed=7):
    H,M,S_=[hand(e,n) for n in('钟_时针','钟_分针','钟_秒针')]; r=random.Random(seed); six=-K.TAU/60; T0=h%12*3600+m*60+s; fr=[];sv=[];mv=[];hv=[];ev=[]

    amp=[1]*(frames//fps+3); sg=[r.uniform(.75,1.3) for _ in amp]
    for f in range(start,start+frames+1):
        t=(f-start)/fps; k=int(t+1e-6); u=t-k; T=T0+k
        dead=stop is not None and f>=stop
        if dead: k=int((stop-start)/fps); T=T0+k
        a0=T; w=math.exp(-u*11/loose)*math.cos(u*2*math.pi*7.3); d=-w*sg[k%len(sg)] if not dead else (.55*math.exp(-u*9)*math.cos(u*2*math.pi*7.3) if u*fps>.5 else 0)
        if not dead and u*fps<.5: d=-1.0
        q=(a0%60)/60*K.TAU; slack=.16*loose*math.sin(q)
        x=(a0+d+slack); fr.append(f); sv.append(x*six); shake=.012*math.exp(-u*14)*math.cos(u*52)*loose*(u*fps>.5); mv.append((T/60+shake)*six); hv.append(-T/43200*K.TAU)
        if u*fps<.5 and f>start: ev.append(('钟咔嗒' if not dead else '钟针原地一抽',round((f+0-1)/fps+1/fps,3)))
    for o,v in((S_,sv),(M,mv),(H,hv)):
        o.rotation_euler=(0,0,v[0])
        if o.animation_data: o.animation_data_clear()
        ad=o.animation_data_create(); ad.action=D.actions.new(o.name); c=ad.action.fcurve_ensure_for_datablock(o,'rotation_euler',index=2); c.keyframe_points.add(len(fr)); c.keyframe_points.foreach_set('co',[x for p in zip(fr,v) for x in p]); c.keyframe_points.foreach_set('interpolation',[1]*len(fr)); c.update()
    return ev
def glint(e,cam):
    """render script"""
    bpy.context.view_layer.update(); p=e.matrix_world@Vector((0,0,.05)); n=(e.matrix_world.to_3x3()@Vector((0,0,1))).normalized(); d=(p-Vector(cam)).normalized(); return p,(d-2*d.dot(n)*n).normalized()
