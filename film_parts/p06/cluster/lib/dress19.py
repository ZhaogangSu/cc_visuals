"""render script"""
from h19 import *
import h19
pi=math.pi
_COL=None

def _col(name):
    global _COL
    assert name not in bpy.data.collections,f'{name} 已经搭过一次，一个 take 只调用一次'
    _COL=bpy.data.collections.new(name);bpy.context.scene.collection.children.link(_COL);return _COL
def _own(o):
    for c in list(o.users_collection):c.objects.unlink(o)
    _COL.objects.link(o);return o
def _lin(o,mode='LINEAR'):
    for fc in fcurves(o):
        for k in fc.keyframe_points:k.interpolation=mode
class _N:
    """render script"""
    def __init__(s,nt):s.nt=nt
    def n(s,t,**k):
        n=s.nt.nodes.new(t)
        for a,b in k.items():setattr(n,a,b)
        return n
    def put(s,sock,v):
        if isinstance(v,bpy.types.NodeSocket):s.nt.links.new(v,sock)
        else:sock.default_value=v
    def a(s,op,*v,clamp=False):
        n=s.n('ShaderNodeMath',operation=op,use_clamp=clamp)
        for i,x in enumerate(v):s.put(n.inputs[i],x)
        return n.outputs[0]
    def ramp(s,x,a,b,c=0.,d=1.,smooth=True):
        n=s.n('ShaderNodeMapRange',interpolation_type='SMOOTHSTEP' if smooth else 'LINEAR')
        for i,v in enumerate((x,a,b,c,d)):s.put(n.inputs[i],v)
        return n.outputs[0]
    def mix(s,f,a,b):
        n=s.n('ShaderNodeMix',data_type='RGBA');s.put(n.inputs[0],f);s.put(n.inputs[6],a);s.put(n.inputs[7],b);return n.outputs[2]
    def noise(s,vec,scale,detail=2.,rough=.55,w=None):
        n=s.n('ShaderNodeTexNoise',noise_dimensions='3D' if w is None else '4D');s.put(n.inputs['Vector'],vec);n.inputs['Scale'].default_value=scale;n.inputs['Detail'].default_value=detail;n.inputs['Roughness'].default_value=rough
        if w is not None:s.put(n.inputs['W'],w)
        return n.outputs[0]
    def clock(s,rate=1.):
        """render script"""
        n=s.n('ShaderNodeValue');o=n.outputs[0];e=bpy.context.scene.frame_end+2
        for f in(0,e):o.default_value=f/FPS*rate;o.keyframe_insert('default_value',frame=f)
        _lin(s.nt);return o
def _feed(nt,name,sock):
    """render script"""
    i=nt.nodes[name].inputs[sock];return i.links[0].from_socket if i.links else (i.default_value if not hasattr(i.default_value,'__len__') else tuple(i.default_value))
def _haze(name,color,power,facing=1.5,noise=None,flow=(0,0,0),lo=.3,hi=.7,absorb=0.,stretch=(1,1,1),detail=2.):
    """render script"""
    m=bpy.data.materials.new(name);m.use_nodes=True;nt=m.node_tree;nt.nodes.clear();N=_N(nt)
    at=N.n('ShaderNodeAttribute',attribute_name='fade').outputs['Factor']
    g=N.n('ShaderNodeNewGeometry');d=N.n('ShaderNodeVectorMath',operation='DOT_PRODUCT');nt.links.new(g.outputs['Normal'],d.inputs[0]);nt.links.new(g.outputs['Incoming'],d.inputs[1])
    k=N.a('MULTIPLY',at,N.a('POWER',N.a('ABSOLUTE',d.outputs['Value']),facing))
    if noise:
        tc=N.n('ShaderNodeTexCoord');mp=N.n('ShaderNodeMapping');mp.inputs['Scale'].default_value=stretch;nt.links.new(tc.outputs['Object'],mp.inputs[0])
        e=bpy.context.scene.frame_end+2;L=mp.inputs['Location']
        for f in(0,e):L.default_value=[-v*f/FPS for v in flow];L.keyframe_insert('default_value',frame=f)
        _lin(nt)
        ob=N.n('ShaderNodeObjectInfo');k=N.a('MULTIPLY',k,N.ramp(N.noise(mp.outputs[0],noise,detail,.6,N.a('MULTIPLY',ob.outputs['Random'],37.)),lo,hi))
    em=N.n('ShaderNodeEmission');em.inputs[0].default_value=(*color,1);N.put(em.inputs[1],N.a('MULTIPLY',k,power));tr=N.n('ShaderNodeBsdfTransparent')
    if absorb:N.put(tr.inputs[0],N.mix(N.a('MULTIPLY',k,absorb,clamp=True),(1,1,1,1),(0,0,0,1)))
    ad=N.n('ShaderNodeAddShader');nt.links.new(em.outputs[0],ad.inputs[0]);nt.links.new(tr.outputs[0],ad.inputs[1]);out=N.n('ShaderNodeOutputMaterial');nt.links.new(ad.outputs[0],out.inputs[0]);return m
def _ghost(o):
    o.visible_shadow=o.visible_diffuse=o.visible_glossy=o.visible_transmission=o.visible_volume_scatter=False;return o
def _fmesh(name,V,F,fade,m,loc=(0,0,0)):
    o=mesh(name,V,F,m,_COL,smooth=True,loc=loc);a=o.data.attributes.new('fade','FLOAT','POINT');a.data.foreach_set('value',fade);return _ghost(o)
def _copy(o,name,loc=None,rot=None,scale=None):
    c=o.copy();c.name=name;_COL.objects.link(c)
    if loc is not None:c.location=loc
    if rot is not None:c.rotation_euler=rot
    if scale is not None:c.scale=scale
    return c
def _grid(nu,nv):return [(j*(nu+1)+i,j*(nu+1)+i+1,(j+1)*(nu+1)+i+1,(j+1)*(nu+1)+i) for j in range(nv) for i in range(nu)]
_H={}
def _halo(loc,r,color,power,parent=None):
    """render script"""
    k=(color,power)
    if k not in _H or _H[k].name not in bpy.data.objects:
        V=[];F=[];nu,nv=20,10
        for j in range(nv+1):
            for i in range(nu+1):a=2*pi*i/nu;b=pi*j/nv;V.append((math.sin(b)*math.cos(a),math.sin(b)*math.sin(a),math.cos(b)))
        F=_grid(nu,nv);o=_fmesh('光晕',V,F,[1.]*len(V),_haze('光晕_%d'%len(_H),color,power*.38,9.));_H[k]=o
    else:o=_copy(_H[k],'光晕')
    o.location=loc;o.scale=(r,)*3
    if parent:o.parent=parent
    return o
def _steam(name,loc,h,w0,w1,lean,m,seed=0):
    """render script"""
    V=[];F=[];A=[];nu,nv=6,14
    for p in range(3):
        a=pi*p/3+.35;c,s=math.cos(a),math.sin(a);b=len(V)
        for j in range(nv+1):
            t=j/nv;w=w0+(w1-w0)*t**.8;q=t**1.6
            for i in range(nu+1):
                u=i/nu*2-1;V.append((c*u*w+lean[0]*q,s*u*w+lean[1]*q,h*t));A.append((1-u*u)**1.5*min(1,t*7)*(1-t)**1.3)
        F+=[tuple(b+k for k in f) for f in _grid(nu,nv)]
    return _fmesh(name,V,F,A,m,loc)
def _drops(name,loc,fall,period,phase,m,r=.006,hang=.55):
    """render script"""
    e=bpy.context.scene.frame_end+2;P=[(0,-1.7),(.45,-1.1),(.75,-.4),(.72,.25),(.4,.75),(.12,1.35),(0,2.1)]
    o=_own(lathe(name,[(a*r,b*r) for a,b in reversed(P)],m,loc,10));o.visible_shadow=False;T=math.sqrt(2*fall/9.8)*FPS;hits=[];f=-phase*period*FPS;P_=period*FPS
    x,y,z=loc
    while f<e:
        g=f+P_*hang
        for t,sc,dz in[(f,.05,0),(g,1,-.004)]+[(g+T*k/4,1,-fall*(k/4)**2) for k in(1,2,3,4)]+[(g+T+.6,.0,-fall),(f+P_-.6,.0,0)]:
            o.location=(x,y,z+dz);o.scale=(sc,)*3;o.keyframe_insert('location',frame=t);o.keyframe_insert('scale',frame=t)
        hits.append(g+T);f+=P_
    _lin(o);return hits
def _ripmat():
    m=bpy.data.materials.new('滴水圈');m.use_nodes=True;nt=m.node_tree;N=_N(nt);b=nt.nodes['Principled BSDF']
    tc=N.n('ShaderNodeTexCoord');ln=N.n('ShaderNodeVectorMath',operation='LENGTH');nt.links.new(tc.outputs['Object'],ln.inputs[0]);r=ln.outputs['Value']
    age=N.n('ShaderNodeSeparateColor');oi=N.n('ShaderNodeObjectInfo');nt.links.new(oi.outputs['Color'],age.inputs[0]);age=age.outputs[0]
    d=N.a('SUBTRACT',r,N.a('MULTIPLY',age,.42));env=N.a('EXPONENT',N.a('MULTIPLY',N.a('MULTIPLY',d,d),-160.))
    h=N.a('MULTIPLY',N.a('MULTIPLY',N.a('SINE',N.a('MULTIPLY',d,125.)),env),N.a('EXPONENT',N.a('MULTIPLY',age,-2.6)))
    bp=N.n('ShaderNodeBump');bp.inputs['Strength'].default_value=1;bp.inputs['Distance'].default_value=.006;N.put(bp.inputs['Height'],h);nt.links.new(bp.outputs[0],b.inputs['Normal'])
    ed=N.a('ADD',r,N.a('MULTIPLY',N.a('SUBTRACT',N.noise(tc.outputs['Object'],4.,3.),.5),.45))
    b.inputs['Base Color'].default_value=(.012,.013,.014,1);b.inputs['Roughness'].default_value=.03;N.put(b.inputs['Alpha'],N.ramp(ed,.34,.46,1.,0.));return m
def _ripple(loc,hits,m,s=1.):
    V=[(.6*s*math.cos(2*pi*i/40),.6*s*math.sin(2*pi*i/40),0) for i in range(40)];o=mesh('水洼',V,[tuple(range(40))],m,_COL,loc=loc);o.visible_shadow=False
    e=bpy.context.scene.frame_end+2;K=[(0,9.)]
    for a,b in zip(hits,hits[1:]+[1e9]):
        if a>e:break
        K+=[(max(0,a),max(0,-a)/FPS),(min(b,e+30)-.02,(min(b,e+30)-a)/FPS)]
    for f,v in K:o.color=(v,0,0,1);o.keyframe_insert('color',frame=f)
    _lin(o);return o

def torch(path,look,shake=1.,on=True,warm=.35,power=500,angle=.46,beam=.6,length=7.,seed=1,glare=0.,name='手电'):
    """render script"""
    global _COL
    S=bpy.context.scene;E=S.frame_end;one=lambda K:[(0,K)] if not isinstance(K[0],(list,tuple)) else K
    P,L=[[(1+t*FPS,Vector(v)) for t,v in one(K)] for K in(path,look)];num=lambda K:[(1+t*FPS,float(v)) for t,v in K] if isinstance(K,(list,tuple)) else [(1,float(K))]
    H=num(shake);col=[a+(b-a)*warm for a,b in zip((.86,.94,1.),(1.,.66,.36))];cr=lambda K,f:K[0][1] if len(K)==1 else h19._cr(K,f)
    c=_COL or S.collection;root=bpy.data.objects.new(name+'_根',None);c.objects.link(root);root.rotation_mode='QUATERNION';q0=None
    for f in range(S.frame_start-1,E+2):
        t=f/FPS;h=max(0,cr(H,f));n=lambda k,r:noise.noise(Vector((t*r,k*5.3+seed*11.1,.7)))
        slow=min(h,1.2);fast=max(0,h-.8);j=lambda k:n(k,.8)*.030*slow+n(k+9,3.1)*.011*h+n(k+20,8.5)*.017*fast
        p=cr(P,f)+Vector([n(k+30,1.1)*.02*h for k in range(3)]);q=(cr(L,f)-p).to_track_quat('-Z','Y')@Euler((j(1),j(2),n(5,.6)*.1*h)).to_quaternion()
        if q0 and q0.dot(q)<0:q.negate()
        q0=q;root.location=p;root.rotation_quaternion=q;root.keyframe_insert('location',frame=f);root.keyframe_insert('rotation_quaternion',frame=f)
    _lin(root)
    l=bpy.data.lights.new(name,'SPOT');o=bpy.data.objects.new(name,l);c.objects.link(o);o.parent=root;o.visible_camera=False;l.color=col;l.shadow_soft_size=.016;l.spot_size=angle*1.12;l.spot_blend=.12;l.energy=power;l.use_nodes=True
    nt=l.node_tree;N=_N(nt);sx=N.n('ShaderNodeSeparateXYZ');nt.links.new(N.n('ShaderNodeNewGeometry').outputs['Parametric'],sx.inputs[0]);k=2*math.tan(angle*.56)/math.tan(angle/2)
    x,y=[N.a('MULTIPLY',N.a('SUBTRACT',sx.outputs[i],.5),k) for i in(0,1)];cb=N.n('ShaderNodeCombineXYZ');N.put(cb.inputs[0],x);N.put(cb.inputs[1],y)
    dirt=N.noise(cb.outputs[0],2.6,3.,.6);r=N.a('ADD',N.a('SQRT',N.a('ADD',N.a('MULTIPLY',x,x),N.a('MULTIPLY',y,y))),N.a('MULTIPLY',N.a('SUBTRACT',dirt,.5),.10));G=lambda c0,w:N.a('EXPONENT',N.a('MULTIPLY',N.a('POWER',N.a('ABSOLUTE',N.a('SUBTRACT',r,c0)),2.),-1/w**2))
    pat=N.a('MULTIPLY',N.a('ADD',N.a('ADD',.34,N.a('MULTIPLY',G(0.,.30),2.5)),N.a('SUBTRACT',N.a('MULTIPLY',G(.80,.07),.42),N.a('MULTIPLY',G(.50,.09),.16))),N.a('MULTIPLY',N.ramp(r,.90,1.,1.,0.),N.ramp(dirt,.25,.6,.72,1.08)))
    N.put(next(n for n in nt.nodes if n.type=='EMISSION').inputs['Strength'],pat)
    hz=None
    if beam:
        hz=_haze(name+'_光柱',col,1.,2.2,.9,(.12,.05,.05),.15,.85);em=next(n for n in hz.node_tree.nodes if n.type=='EMISSION');mu=em.inputs[1].links[0].from_node;gain=mu.inputs[1];V=[];F=[];A=[];nu,nv=24,14
        for half,a0 in((angle*.17,1.),(angle*.46,.45)):
            b=len(V)
            for j_ in range(nv+1):
                t=(j_/nv)**1.5;rr=.018+t*length*math.tan(half)
                for i in range(nu+1):a=2*pi*i/nu;V.append((rr*math.cos(a),rr*math.sin(a),-t*length));A.append(a0*(1-t)**1.7*min(1,.35+t*9))
            F+=[tuple(b+k_ for k_ in f) for f in _grid(nu,nv)]
        me=mesh(name+'_光柱',V,F,hz,c,smooth=True);a=me.data.attributes.new('fade','FLOAT','POINT');a.data.foreach_set('value',A);_ghost(me);me.parent=root;B=.10*beam*(power/500)**.35;gain.default_value=B
    g=None
    if glare:
        old=_COL;_COL=c;g=_halo((0,0,.01),.16,tuple(col),2.5*glare,root);_COL=old
    if on is not True:
        last=None
        for t,v in on:
            f=round(1+t*FPS)
            for ff,vv in(((f-1,last),) if last is not None and last!=v else ())+((f,v),):
                l.energy=power*vv;l.keyframe_insert('energy',frame=ff)
                if hz:gain.default_value=B*vv;gain.keyframe_insert('default_value',frame=ff)
                if g:g.scale=(.16*max(.001,vv),)*3;g.keyframe_insert('scale',frame=ff)
            last=v
        _lin(l)
        if hz:_lin(hz.node_tree)
        if g:_lin(g)
    return o

def coat(loc=(.9,6.3,0),rot=0.):
    """render script"""
    c=bpy.data.collections.new('D19_COAT');bpy.context.scene.collection.children.link(c);n3=lambda *a:noise.noise(Vector((*a,0.)[:3]));RN=random.Random(1905)
    def sm(a,b,x):x=max(0,min(1,(x-a)/(b-a)));return x*x*(3-2*x)
    W=bpy.data.materials.new('黑羊毛D');W.use_nodes=True;nt=W.node_tree;b=nt.nodes['Principled BSDF'];Lk=nt.links.new
    for k,v in(('Base Color',(.011,.0105,.012,1)),('Roughness',.95),('Sheen Weight',.65),('Sheen Roughness',.45),('Sheen Tint',(.55,.57,.62,1))):b.inputs[k].default_value=v
    tc=nt.nodes.new('ShaderNodeTexCoord');wv=nt.nodes.new('ShaderNodeTexWave');wv.bands_direction='DIAGONAL';wv.inputs['Scale'].default_value=260;wv.inputs['Distortion'].default_value=2.5;wv.inputs['Detail'].default_value=3
    no=nt.nodes.new('ShaderNodeTexNoise');no.inputs['Scale'].default_value=420;no.inputs['Detail'].default_value=6;ad=nt.nodes.new('ShaderNodeMath');Lk(tc.outputs['Object'],wv.inputs['Vector']);Lk(tc.outputs['Object'],no.inputs['Vector']);Lk(wv.outputs[1],ad.inputs[0]);Lk(no.outputs[0],ad.inputs[1])
    bp=nt.nodes.new('ShaderNodeBump');bp.inputs['Strength'].default_value=.55;bp.inputs['Distance'].default_value=.0012;Lk(ad.outputs[0],bp.inputs['Height']);Lk(bp.outputs[0],b.inputs['Normal'])
    SILK=mat('衬里缎子D',(.10,.012,.022),.28,coat=.3);HORN=mat('牛角扣D',(.022,.013,.009),.22,coat=.6,bump=.1,scale=120);THR=mat('扣线D',(.02,.02,.022),.8)
    def side(u,v):
        y=5.66+1.62*u;s=v*1.17;xe=1.292
        if s<.60:x=xe-.60+s;z=.878+.006*n3(x*7,y*6,1)+.010*sm(.42,.60,s)*(1-sm(.56,.62,s));dn=0.
        else:
            t=s-.60;r=.03;a=min(pi/2,t/r);x=xe+r*math.sin(a);z=.878-r*(1-math.cos(a))-max(0,t-r*pi/2);dn=max(0,t-.03)
        w=dn/.5;fo=.030*w*math.sin(y*17+1.6*n3(y*3,.3,4)+.7*w)+.016*w*math.sin(y*37+2+1.3*w)+.020*n3(y*5,dn*5,7)*min(1,w*2)
        x+=fo+.020*w+(.004 if dn else 0);z+=(.022*n3(y*4,2.2)+.012*math.sin(y*17+.5))*w;return Vector((x,y+.012*w*math.cos(y*17),z))
    pth=[(6.86,.892),(7.10,.892),(7.27,.905),(7.36,.965),(7.415,1.022),(7.447,1.032),(7.478,1.015),(7.49,.96),(7.492,.80),(7.486,.62),(7.482,.50)];PK=[(k,Vector((p[0],p[1],0))) for k,p in enumerate(pth)]
    def over(u,v):
        i=v*(len(pth)-1);q=h19._cr(PK,i);x=.875+.44*u;w=max(0,(1.0-q.y)/.5) if i>5 else 0;fo=w*(.022*math.sin(x*31+.8)+.010*math.sin(x*67)+.018*n3(x*6,q.y*5,3));x+=.03*w*(u-.4)+.012*n3(q.y*6,1.1)*w
        return Vector((x,q.x+fo+.012*w,q.y+(.02*math.sin(x*9)*w if i>5 else .008*n3(x*8,q.x*8,5))))
    def cloth(name,fn,nu,nv,th=.0042):
        o=mesh(name,[fn(i/nu,j/nv) for j in range(nv+1) for i in range(nu+1)],_grid(nu,nv),W,c,smooth=True);o.data.materials.append(SILK);md=o.modifiers.new('厚','SOLIDIFY');md.thickness=th;md.offset=0;bv=o.modifiers.new('边','BEVEL');bv.width=.0015;bv.segments=2;bv.limit_method='ANGLE';bv.angle_limit=1;return o
    def nrm(fn,u,v,e=.004):a=fn(min(1,u+e),v)-fn(max(0,u-e),v);d=fn(u,min(1,v+e))-fn(u,max(0,v-e));return a.cross(d).normalized()
    def patch(fn,name,u0,u1,v0,v1,off,nu,nv,skew=lambda a,b:(a,b)):
        def f(a,b_):a,b_=skew(a,b_);u=u0+(u1-u0)*a;v=v0+(v1-v0)*b_;return fn(u,v)+nrm(fn,u,v)*off
        return cloth(name,f,nu,nv,.0035)
    sg=1 if nrm(side,.5,.8).x>0 else -1;so=1 if nrm(over,.5,.8).y>0 else -1
    cloth('大衣_身',side,260,150);cloth('大衣_领肩',over,90,130);patch(side,'前襟贴边',.01,.99,.905,.998,sg*.0045,160,14);patch(side,'口袋盖',.40,.52,.66,.79,sg*.006,40,24,lambda a,b:(a+.10*(b-.5),b))
    patch(over,'驳领',.02,.62,.52,.93,so*.007,50,44,lambda a,b:(a*(1-.72*max(0,b-.35)/.65)*(1 if not .30<b<.36 else .86),b));V=[];F=[]
    for k in range(300):
        u,v=.012+k*.0032,.914;a=side(u,v)+nrm(side,u,v)*.0078*sg;e=side(u+.0022,v)+nrm(side,u+.0022,v)*.0078*sg;d=(e-a).normalized();n=nrm(side,u,v)*sg;s=d.cross(n)*.0005;q=len(V);V+=[a-s,a+s,(a+e)/2+n*.0006+s,(a+e)/2+n*.0006-s,e+s,e-s];F+=[(q,q+1,q+2,q+3),(q+3,q+2,q+4,q+5)]
    mesh('车线',V,F,THR,c)
    for k in range(5):
        u=.13+.185*k;p=side(u,.952);n=nrm(side,u,.952)*sg;o=lathe('扣子',[(0,.0012),(.0075,.0012),(.0095,.0032),(.0118,.0036),(.0130,.0024),(.0131,.0008),(.012,-.0008),(0,-.0008)],HORN,n=40);bpy.context.scene.collection.objects.unlink(o);c.objects.link(o)
        o.location=p+n*.0105;o.rotation_mode='QUATERNION';o.rotation_quaternion=n.to_track_quat('Z','Y')@Euler((.10*RN.uniform(-1,1),.12*RN.uniform(-1,1),k)).to_quaternion()
    root=bpy.data.objects.new('大衣_根',None);c.objects.link(root);root.location=loc;root.rotation_euler=(0,0,rot)
    for o in list(c.objects):
        if o is not root:o.parent=root;o.matrix_parent_inverse=Matrix.Translation((-.9,-6.3,0))
    return root

def _berm(name,p,q,w,h,seed,m):
    """render script"""
    p,q=Vector((*p,0)),Vector((*q,0));L=(q-p).length;d=(q-p)/L;s=Vector((-d.y,d.x,0));nu,nv=max(8,int(L/.13)),18;V=[]
    nz=lambda x,y,k,o=0:noise.noise(Vector((x*k+seed*3.7,y*k+o,seed*1.3)))
    for j in range(nv+1):
        v=j/nv*2-1
        for i in range(nu+1):
            u=i/nu;x=u*L;ends=min(1,u*L/(w*.7),(1-u)*L/(w*.7))**.6 if 0<u<1 else 0
            y=v*w/2*(1+.35*nz(x,0,.7,5));P=max(0,1-v*v)**.75*ends
            z=P*h*(.72+.55*nz(x,0,.55)+.3*nz(x,y,1.3))+P**.4*(.11*abs(nz(x,y,2.6))+.055*nz(x,y,6.)+.028*abs(nz(x,y,14.)))-.05*(1-min(1,P*6))
            V.append(p+d*(x+.12*nz(x,y,2.,9)*P)+s*(y+.12*nz(x,y,2.,3)*P)+Vector((0,0,z)))
    return mesh(name,V,_grid(nu,nv),m,_COL,smooth=True)
def _wetruts():
    """render script"""
    m=bpy.data.materials.get('积雪沥青')
    if not m or 'D19水' in m.node_tree.nodes:return
    nt=m.node_tree;N=_N(nt);g=nt.nodes['Geometry'].outputs['Position'];x=nt.nodes['Math.008'].outputs[0]
    p=N.a('MULTIPLY',N.ramp(x,.40,.56),N.ramp(N.noise(g,.55,2.),.43,.53));p.node.name='D19水'
    b=nt.nodes['Principled BSDF'];N.put(b.inputs['Base Color'],N.mix(p,_feed(nt,'Principled BSDF','Base Color'),(.010,.011,.013,1)))
    r=N.n('ShaderNodeMix');N.put(r.inputs[0],p);N.put(r.inputs[2],_feed(nt,'Principled BSDF','Roughness'));r.inputs[3].default_value=.045;nt.links.new(r.outputs[0],b.inputs['Roughness'])
    N.put(nt.nodes['Bump'].inputs['Strength'],N.ramp(p,0,.8,1.,.03,False))
def lot(S,skip=()):
    """render script"""
    _col('D19_LOT');D=bpy.data;O=D.objects;R=random.Random(1919);E=S.frame_end+2;on=lambda k:k not in skip;SOD=(1.,.50,.16)
    for n in list(D.objects):
        if n.type=='LIGHT' and not (n.data.animation_data and n.data.animation_data.action):
            if n.name.startswith('钠灯'):n.data.energy=6200;n.data.color=(1.,.52,.17)
            elif n.name.startswith('壁灯'):n.data.energy=260;n.data.color=(1.,.80,.55)
            elif n.name.startswith('顶灯_'):n.data.energy*=.16
            elif n.name in('门里漏光','门里顶光'):n.data.energy*=.3
    if on('cones'):
        m1=_haze('钠灯光锥',SOD,.085,1.8,.35,(.25,.1,-.12),.2,.75);first=None
        for x in(-14,14,-36,36):
            if not first:
                V=[];F=[];A=[];nu,nv=28,12
                for half in(.26,.47):
                    b=len(V)
                    for j in range(nv+1):
                        t=j/nv;r=.10+9.*t*math.tan(half)
                        for i in range(nu+1):a=2*pi*i/nu;V.append((r*math.cos(a),r*math.sin(a),-9.1*t));A.append((1-t)**1.5*min(1,.25+t*8))
                    F+=[tuple(b+k for k in f) for f in _grid(nu,nv)]
                first=c=_fmesh('钠灯光锥',V,F,A,m1)
            else:c=_copy(first,'钠灯光锥')
            c.location=(x,75.95,9.2);c.rotation_euler=(-.12,0,0);_halo((x,75.95,9.15),.95,SOD,1.1)
        for x in(-9,9):_halo((x,48.75,6.35),.6,(1,.82,.6),.55)
    if on('door'):
        l=_own(light('SRC_DOOR','SPOT',(0,42.5,4.35),5200,(.80,.93,1.),.12,at=(0,62,-1.2),angle=1.15));l.data.spot_blend=.35;l.visible_glossy=False
        m=_haze('门口冷雾',(.72,.88,1.),.030,1.,.9,(.05,.45,.12),.25,.7);V=[];F=[];A=[];nu,nv=12,8
        for k,y in enumerate((48.5,49.1,49.8,50.6,51.5,52.5)):
            b=len(V);w=3.1+(y-48)*.32;top=4.3-(y-48)*.62
            for j in range(nv+1):
                for i in range(nu+1):u=i/nu*2-1;t=j/nv;V.append((u*w,y,.02+t*top));A.append((1-abs(u)**5)*min(1,t*5)*(1-t**3)*(1-k*.13))
            F+=[tuple(b+q for q in f) for f in _grid(nu,nv)]
        _fmesh('门口冷雾',V,F,A,m)
    if on('wet'):_wetruts()
    if on('ice'):
        m=mat('冰棱',(.80,.88,.93),.07,ior=1.31);b=m.node_tree.nodes['Principled BSDF'];b.inputs['Alpha'].default_value=.38;b.inputs['Specular IOR Level'].default_value=1.
        V=[];F=[];tips=[];x=-4.12
        while x<4.12:
            L=(.05+.42*R.random()**2.2)*(1+.5*noise.noise(Vector((x*.8,3,1))));r=.007+L*.034;b=len(V);y=50.565+R.uniform(-.02,.015);n=7;nv=6
            for j in range(nv+1):
                t=j/nv;q=r*(1-t)**.8*(1+.16*math.sin(t*19+x*7))+.0012
                V+=[(x+q*math.cos(2*pi*i/n)+.012*t*math.sin(x*5),y+q*math.sin(2*pi*i/n),4.885-L*t) for i in range(n)]
            F+=[(b+j*n+i,b+j*n+(i+1)%n,b+(j+1)*n+(i+1)%n,b+(j+1)*n+i) for j in range(nv) for i in range(n)];tips.append((L,x,y));x+=R.uniform(.035,.17)
        o=mesh('雨棚冰棱',V,F,m,_COL,smooth=True);o.visible_shadow=False
        w=mat('水滴',(.75,.85,.9),.03,ior=1.33);w.node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value=.55
        for i,(L,x,y) in enumerate(sorted(tips,reverse=True)[:4]):_drops('冰棱滴水',(x,y,4.885-L-.004),4.88-L,2.3+.7*i,.3*i,w,.007)
    if on('steam'):
        warm=_haze('白汽',(1.,.80,.60),.20,.8,2.1,(.10,.05,.95),.36,.72,.5,(1,1,.62),3.);cold=_haze('尾气',(.95,.86,.78),.13,.8,3.2,(.3,.5,.35),.36,.72,.4,detail=3.)
        dk=mat('格栅铁',(.05,.05,.052),.5,.8,bump=.2);z=.012
        lathe_=_own(lathe('井圈',[(.30,0),(.30,z),(.37,z),(.40,0)],dk,(-9.4,58.6,0),40))
        for i in range(9):_own(box('井篦',(-9.4+(i-4)*.064,58.6,.004),(.026,2*math.sqrt(max(.002,.3**2-((i-4)*.064)**2)),.012),dk,.002))
        _steam('井口白汽',(-9.4,58.6,.02),3.3,.22,1.0,(1.1,.4),warm)
        _own(box('墙上排气口',(-5.6,48.16,2.9),(.52,.22,.42),dk,.01));[_own(box('百叶',(-5.6,48.29,2.75+.075*i),(.46,.06,.008),dk,.001,(.6,0,0))) for i in range(5)]
        _steam('墙口白汽',(-5.6,48.5,2.75),2.6,.2,.75,(.7,.55),warm)
        _steam('尾气_面包车',(.35,69.25,.22),1.15,.10,.42,(.35,.75),cold);_steam('尾气_货车',(11.0,54.6,.3),1.5,.12,.55,(-.5,.7),cold)
    if on('windows'):
        G=[]
        for nm,c,pw,W in(('窗灯_暖',(1.,.60,.26),1.6,[(-24.25,5.7),(-12.25,9.0),(9.75,5.7),(27.75,2.4)]),('窗灯_冷',(.62,.85,1.),1.1,[(-18.25,2.4),(-3.25,5.7),(15.75,5.7)]),('窗灯_闪',(.72,.92,1.),1.8,[(-9.25,5.7)])):
            m=mat(nm,(0,0,0),.4);nt=m.node_tree;b=nt.nodes['Principled BSDF'];N=_N(nt);b.inputs['Emission Color'].default_value=(*c,1);tc=N.n('ShaderNodeTexCoord');sx=N.n('ShaderNodeSeparateXYZ');nt.links.new(tc.outputs['Object'],sx.inputs[0])
            v=N.n('ShaderNodeValue').outputs[0];v.default_value=pw;N.put(b.inputs['Emission Strength'],N.a('MULTIPLY',v,N.a('MULTIPLY',N.ramp(N.a('ABSOLUTE',N.a('SUBTRACT',N.a('FRACT',N.a('MULTIPLY',sx.outputs[0],.667)),.5)),.01,.03),N.ramp(N.noise(tc.outputs['Object'],1.1,3.),.3,.7,.35,1.1))))
            for x,z in W:o=mesh(nm,[(-.72,0,-.77),(.72,0,-.77),(.72,0,.77),(-.72,0,.77)],[(0,1,2,3)],m,_COL,loc=(x,102.90,z));o.visible_diffuse=False
            if nm=='窗灯_闪':
                f=8.
                K=[(0,pw)]
                while f<E:
                    for a in range(R.randint(2,5)):K+=[(f,pw*R.uniform(.02,.2)),(f+R.uniform(1,3),pw*R.uniform(.7,1.2))];f+=R.uniform(3,7)
                    K.append((f,pw));f+=R.uniform(70,130)
                for f,x in K:v.default_value=x;v.keyframe_insert('default_value',frame=f)
                _lin(nt,'CONSTANT')
    if on('cars'):
        dark=mat('路过的车',(.012,.013,.016),.25,coat=.6);wh=mat('车头灯亮',(1,.93,.8),.2,emit=30);rd=mat('车尾灯亮',(1,.03,.01),.2,emit=6)
        def car(name,y,sgn,period,start,lamp):
            root=T._empty(name,None,(0,y,0));_own(root);pr=[(-2.3,.35),(-2.3,.95),(-1.9,1.05),(-1.35,1.52),(.35,1.55),(1.05,1.05),(2.1,.92),(2.3,.62),(2.3,.35)];n=len(pr);V=[(x*sgn,s*.88*(1 if z<1.1 else .8),z) for s in(-1,1) for x,z in pr]
            o=mesh(name+'_身',V,[tuple(range(n)),tuple(range(2*n-1,n-1,-1))]+[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)],dark,_COL,bevel=.05);o.parent=root
            for a in(-1.45,1.45):
                for s in(-.86,.86):w=_own(lathe('轮',[(0,-.1),(.3,-.1),(.33,0),(.3,.1),(0,.1)],dark,(a*sgn,s,.33),20));w.rotation_euler=(pi/2,0,0);w.parent=root
            for s in(-.62,.62):
                h=_own(box('头灯',(2.31*sgn,s,.72),(.03,.34,.15),wh,.01));h.parent=root;t=_own(box('尾灯',(-2.31*sgn,s,.8),(.03,.3,.13),rd,.01));t.parent=root;_halo((2.4*sgn,s,.72),.55,(1,.86,.62),.8,root)
            l=None
            if lamp:l=_own(light('路过车灯','SPOT',(2.5*sgn,0,.85),5200,(1,.86,.66),.10,at=(2.5*sgn+10*sgn,-13,.55),angle=.95));l.parent=root;l.visible_glossy=False;l.data.spot_blend=.9
            t=start
            while t*FPS<E:
                a,b=t*FPS,(t+period)*FPS
                for k in range(7):
                    u=k/6;root.location=(sgn*(-66+132*(u+.035*math.sin(2*pi*u))),y,0);root.keyframe_insert('location',frame=a+(b-a)*u)
                t+=period+1.6
            _lin(root)
            for fc in fcurves(root):fc.extrapolation='CONSTANT'
        car('路过的车_近',90.4,1,10.,-3.2,True);car('路过的车_远',95.6,-1,13.,-8.,False)
    if on('trucks'):
        am=mat('示廓灯',(1,.36,.03),.3,emit=9)
        for n,x,y in(('装卸口货车0',-12.65,53.55),('装卸口货车4',12.45,53.48)):
            if n in O and not O[n].hide_render:
                for d in(-.75,-.17,0,.17,.75):o=_own(box('示廓灯',(x+d,y,2.62),(.07,.03,.028),am,.008));o.visible_diffuse=False
                _halo((x,y+.1,2.62),.42,(1,.36,.05),.28)
        for n,x,y in(('场内货车0',-7.5,88.2),('场内货车1',24.,88.3)):
            if n in O:
                s=O[n];c=[sum((s.matrix_world@Vector(b))[k] for b in s.bound_box)/8 for k in range(2)];o=_copy(s,'街边货车');o.matrix_world=Matrix.Translation((x-c[0],y-c[1],0))@s.matrix_world;o.hide_render=False
    if on('banks'):
        m=D.materials.get('雪堆') or mat('雪堆',(.7,.72,.76),.7,bump=.5)
        for i,(p,q,w,h) in enumerate((((9.9,51.6),(9.1,60.5),1.5,.50),((-9.9,51.2),(-10.4,56.8),1.7,.55),((-31,79.3),(-10.5,79.0),2.5,.95),((-4.6,79.4),(-1.6,80.2),2.0,.7),((5.2,79.7),(29,79.1),2.6,.90))):_berm(f'雪埂{i}',p,q,w,h,i+1,m)
        V=[];F=[]
        for i in range(240):
            if i%2:x,y=R.choice((9.4,-10.1))+R.gauss(0,1.0),R.uniform(50.5,61)
            else:x,y=R.uniform(-30,28),78+R.gauss(0,.7)
            if abs(x)<6.9 and y<74:continue
            s=.02+.09*R.random()**3;b=len(V);q=Euler([R.uniform(0,6.3) for _ in range(3)]).to_matrix()
            for v in((1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1)):V.append(Vector((x,y,s*.35))+q@(Vector(v)*s*R.uniform(.7,1.15)))
            F+=[tuple(b+k for k in f) for f in((0,2,4),(2,1,4),(1,3,4),(3,0,4),(2,0,5),(1,2,5),(3,1,5),(0,3,5))]
        mesh('雪块',V,F,m,_COL)
    return _COL
dress_lot=lot

LAMPS=[(-6.2,4.8),(6.0,9.5),(-6.0,19.6),(6.1,20.4),(-6.1,-9.4)]
TUBES={'coffin':((-6.,3.3),(0.,14.),(6.,-8.7),(0.,-26.)),
       'west':((0.,38.),(-6.,27.3),(6.,15.3),(0.,2.))}
def _tubes(m,T_,flick):
    """render script"""
    nt=m.node_tree;N=_N(nt);e=next(n for n in nt.nodes if n.type=='EMISSION');sp=N.n('ShaderNodeSeparateXYZ');nt.links.new(N.n('ShaderNodeNewGeometry').outputs['Position'],sp.inputs[0]);k=.0025
    v=N.n('ShaderNodeValue').outputs[0]
    for i,(x,y) in enumerate(T_):
        h=N.a('MULTIPLY',N.a('LESS_THAN',N.a('ABSOLUTE',N.a('SUBTRACT',sp.outputs[0],x)),1.),N.a('LESS_THAN',N.a('ABSOLUTE',N.a('SUBTRACT',sp.outputs[1],y)),1.))
        if i==flick:h=N.a('MULTIPLY',h,v)
        k=N.a('ADD',k,h)
    old=e.inputs['Strength'].links[0].from_socket if e.inputs['Strength'].links else e.inputs['Strength'].default_value
    N.put(e.inputs['Strength'],N.a('MULTIPLY',old,k));return v
def _tubes_warm(m,W):
    nt=m.node_tree;N=_N(nt);e=next((n for n in nt.nodes if n.type=='EMISSION'),None)
    if not e:return
    sp=N.n('ShaderNodeSeparateXYZ');nt.links.new(N.n('ShaderNodeNewGeometry').outputs['Position'],sp.inputs[0]);k=.004
    for x,y in W:k=N.a('ADD',k,N.a('MULTIPLY',N.a('LESS_THAN',N.a('ABSOLUTE',N.a('SUBTRACT',sp.outputs[0],x)),.7),N.a('LESS_THAN',N.a('ABSOLUTE',N.a('SUBTRACT',sp.outputs[1],y)),.7)))
    q=e.inputs['Strength'];N.put(q,N.a('MULTIPLY',q.links[0].from_socket if q.links else q.default_value,k))
def _flicker(E,seed=77):
    r=random.Random(seed);f=9.;K=[(0,1.)]
    while f<E:
        for a in range(r.randint(2,6)):K+=[(f,r.uniform(.04,.3)),(f+r.uniform(1,2.5),r.uniform(.6,1.1))];f+=r.uniform(2.5,6)
        K.append((f,1.));f+=r.uniform(50,130)
    return K
def _wetfloor():
    """render script"""
    m=bpy.data.materials.get('湿水泥地')
    if not m or 'D19膜' in m.node_tree.nodes:return
    nt=m.node_tree;N=_N(nt);w=nt.nodes['Map Range.001'];d=nt.nodes['Map Range.002'];pos=nt.nodes['Geometry'].outputs['Position']
    w.inputs[1].default_value,w.inputs[2].default_value=.505,.522;d.inputs[1].default_value,d.inputs[2].default_value=.43,.515
    b=nt.nodes['Principled BSDF'];W=w.outputs[0];mp=N.n('ShaderNodeMapping');nt.links.new(pos,mp.inputs[0]);mp.inputs['Scale'].default_value=(3.2,.16,1);mp.inputs['Rotation'].default_value=(0,0,.05)
    st=N.noise(mp.outputs[0],2.4,5.,.65);gr=N.noise(pos,.9,6.,.68);dry=N.a('SUBTRACT',1.,W)
    mu=N.n('ShaderNodeMix',data_type='RGBA',blend_type='MULTIPLY');mu.name='D19膜';mu.inputs[0].default_value=1;N.put(mu.inputs[6],_feed(nt,'Principled BSDF','Base Color'))
    c=N.mix(N.ramp(gr,.34,.64),(.24,.225,.205,1),(.80,.79,.77,1));c=N.mix(N.a('MULTIPLY',N.ramp(st,.52,.66),.6),c,(.17,.165,.16,1));N.put(mu.inputs[7],c);nt.links.new(mu.outputs[2],b.inputs['Base Color'])
    r0=_feed(nt,'Principled BSDF','Roughness');r=N.a('ADD',r0,N.a('MULTIPLY',dry,N.a('ADD',.16,N.a('ADD',N.a('MULTIPLY',N.a('SUBTRACT',st,.5),-.75),N.a('MULTIPLY',N.a('SUBTRACT',gr,.5),.5)))));N.put(b.inputs['Roughness'],N.a('MAXIMUM',N.a('MINIMUM',r,.92),.035))
    bp=N.n('ShaderNodeBump');bp.inputs['Strength'].default_value=.8;bp.inputs['Distance'].default_value=.02;old=b.inputs['Normal'].links[0].from_socket;N.put(bp.inputs['Height'],N.a('MULTIPLY',dry,N.a('ADD',N.a('MULTIPLY',gr,.8),N.a('MULTIPLY',st,.35))));nt.links.new(old,bp.inputs['Normal']);nt.links.new(bp.outputs[0],b.inputs['Normal'])
    n=nt.nodes['Noise Texture.004'];n.noise_dimensions='4D';n.inputs['Scale'].default_value=6.;N.put(n.inputs['W'],N.clock(.35))
def _aged():
    """render script"""
    for name,dk,run in(('白彩钢墙',.42,1.),('屋面板',.26,.5),('漆_白钢架',.38,.7)):
        m=bpy.data.materials.get(name)
        if not m or 'D19旧' in m.node_tree.nodes:continue
        nt=m.node_tree;N=_N(nt);b=next((n for n in nt.nodes if n.type=='BSDF_PRINCIPLED'),None)
        if not b:continue
        pos=N.n('ShaderNodeNewGeometry').outputs['Position'];mp=N.n('ShaderNodeMapping');nt.links.new(pos,mp.inputs[0]);mp.inputs['Scale'].default_value=(5.,5.,.22)
        sk=N.noise(mp.outputs[0],1.5,6.,.7);big=N.noise(pos,.35,5.,.65);sp=N.n('ShaderNodeSeparateXYZ');nt.links.new(pos,sp.inputs[0])
        i=b.inputs['Base Color'];base=i.links[0].from_socket if i.links else tuple(i.default_value)
        mu=N.n('ShaderNodeMix',data_type='RGBA',blend_type='MULTIPLY');mu.name='D19旧';mu.inputs[0].default_value=1;N.put(mu.inputs[6],base);N.put(mu.inputs[7],N.mix(N.ramp(big,.32,.66),(dk*.55,dk*.52,dk*.45,1),(dk*1.35,dk*1.33,dk*1.24,1)))
        c=N.mix(N.a('MULTIPLY',N.ramp(sk,.56,.72),.75*run),mu.outputs[2],(.075,.038,.016,1))
        c=N.mix(N.a('MULTIPLY',N.ramp(N.a('ADD',sp.outputs[2],N.a('MULTIPLY',N.a('SUBTRACT',big,.5),1.6)),.15,1.5,1.,0.),.72),c,(.035,.030,.024,1));nt.links.new(c,i)
        q=b.inputs['Roughness'];r=q.links[0].from_socket if q.links else q.default_value;N.put(q,N.a('MINIMUM',N.a('ADD',r,N.a('ADD',.06,N.a('MULTIPLY',N.ramp(sk,.5,.7),.3))),.95))
def _litter():
    """render script"""
    R=random.Random(1931);H=[(s*R.uniform(4.3,5.35),y+R.uniform(-2,2),R.uniform(.25,.8)) for s in(-1,1) for y in(-15,-9,-3,1,4.5,8.5,12,17,20,25,29,34,38,42)]
    def at():
        if R.random()<.72:x,y,q=R.choice(H);return x+R.gauss(0,q*.55),y+R.gauss(0,q)
        return R.uniform(-4.4,4.4),R.uniform(-15,44)
    ice=mat('地上碎冰D',(.78,.85,.90),.16,ior=1.31,coat=.3);ice.node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value=.62;sc=mat('掉的鱼鳞D',(.62,.66,.70),.18,.75,coat=1.);pp=mat('湿单据纸D',(.55,.52,.44),.6,bump=.4,scale=60);tw=mat('绳头D',(.33,.25,.13),.9,bump=.6,scale=300)
    V=[];F=[]
    for i in range(1500):
        x,y=at();s=.004+.020*R.random()**2.6;q=Euler([R.uniform(0,6.3) for _ in range(3)]).to_matrix();b=len(V);P=[(1,.9,.8),(-1,1,.7),(-.8,-1,.9),(.9,-1,.75),(.8,1,-.8),(-1,.9,-.9),(-.9,-.8,-.8),(1,-.9,-.9)]
        V+=[Vector((x,y,s*.8))+q@(Vector(p)*s*R.uniform(.55,1.)) for p in P];F+=[tuple(b+k for k in f) for f in((0,1,2,3),(7,6,5,4),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0))]
    mesh('地上碎冰',V,F,ice,_COL).visible_shadow=False
    V=[];F=[]
    for i in range(1500):
        x,y=at();s=R.uniform(.0025,.0065);b=len(V);a0=R.uniform(0,6);tx,ty=R.gauss(0,.18),R.gauss(0,.18)
        for k in range(7):a=a0+2*pi*k/7;dx,dy=s*math.cos(a),s*.85*math.sin(a);V.append((x+dx,y+dy,.0022+abs(dx*tx+dy*ty)))
        F.append(tuple(range(b,b+7)))
    mesh('掉的鱼鳞',V,F,sc,_COL)
    V=[];F=[];n=7
    for i in range(46):
        x,y=at();w,h=R.uniform(.05,.11),R.uniform(.07,.15);a=R.uniform(0,6.3);b=len(V);cu=R.uniform(.004,.035)*(1 if i%3 else 2);sd=R.uniform(0,99)
        for j in range(n+1):
            for k in range(n+1):
                u,v=k/n-.5,j/n-.5;z=.003+cu*max(0,noise.noise(Vector((u*2.2+sd,v*2.2,1)))+.55*max(0,abs(u)+abs(v)-.45));X=u*w*(1+.18*noise.noise(Vector((v*7,sd,3))));Y=v*h;V.append((x+X*math.cos(a)-Y*math.sin(a),y+X*math.sin(a)+Y*math.cos(a),z))
        F+=[tuple(b+k for k in f) for f in _grid(n,n)]
    mesh('湿单据纸',V,F,pp,_COL,smooth=True)
    V=[];F=[]
    for i in range(26):
        x,y=at();a=R.uniform(0,6.3);L=R.uniform(.05,.28);cv=R.uniform(-9,9);m_=12;P=[Vector((x,y,.005))]
        for k in range(m_):a+=cv*L/m_+R.uniform(-.12,.12);P.append(P[-1]+Vector((math.cos(a),math.sin(a),0))*L/m_+Vector((0,0,R.uniform(-.001,.0014))))
        b=len(V)
        for k,p_ in enumerate(P):
            t=(P[min(k+1,m_)]-P[max(k-1,0)]).normalized();s_=t.cross(Vector((0,0,1))).normalized()
            for g in range(6):an=2*pi*g/6+k*.9;V.append(p_+(s_*math.cos(an)+Vector((0,0,1))*math.sin(an))*.0035)
        F+=[(b+k*6+g,b+k*6+(g+1)%6,b+k*6+6+(g+1)%6,b+k*6+6+g) for k in range(m_) for g in range(6)]
    mesh('绳头',V,F,tw,_COL,smooth=True)
def hall(S,mood='bright',zone='coffin',skip=(),tubes=None,warm=None,flick=1,power=1.):
    """render script"""
    _col('D19_HALL');D=bpy.data;O=D.objects;E=S.frame_end+2;on=lambda k:k not in skip;dim=mood=='dim';R=random.Random(1920)
    if on('lights'):
        TT=[(x,y) for x,y in(tubes or TUBES[zone])];K=_flicker(E)
        for o in D.objects:
            if o.type=='LIGHT' and o.name.startswith(('顶灯_','灵车右暖灯','鱼台暖灯')):o.hide_render=True
        for i,(x,y) in enumerate(TT):
            l=_own(light(f'SRC_TUBE_{i+1}','AREA',(x,y,6.02),1050*power*(.22 if dim else 1),((.80,.95,1.),(.86,1.,.93),(.78,.92,1.),(.84,.98,.96))[i%4],1.2));l.data.shape='RECTANGLE';l.data.size_y=.22;l.data.spread=2.5;l.visible_glossy=True
            if i==flick:
                e=l.data.energy
                for f,v in K:l.data.energy=e*v;l.data.keyframe_insert('energy',frame=f)
                _lin(l.data,'CONSTANT')
        m=D.materials.get('灯管_冷白')
        if m:
            v=_tubes(m,TT,flick);v.default_value=1
            for f,x in K:v.default_value=x*(.45 if dim else 1);v.keyframe_insert('default_value',frame=f)
            _lin(m.node_tree,'CONSTANT')
        m=D.materials.get('灯箱')
        for m in(D.materials.get('灯箱'),D.materials.get('办公室窗亮')):
            for n in(m.node_tree.nodes if m and m.node_tree else ()):
                if n.type=='EMISSION':
                    N=_N(m.node_tree);q=n.inputs['Strength'];N.put(q,N.a('MULTIPLY',q.links[0].from_socket if q.links else q.default_value,.012 if m.name=='灯箱' else .3))
                elif n.type=='BSDF_PRINCIPLED' and not n.inputs['Emission Strength'].links:n.inputs['Emission Strength'].default_value*=.012
        src=O.get('吊线灯0');W=warm or {'coffin':((-6.2,4.8),(6.0,9.5),(6.05,1.)),'west':((-6.05,38.),(6.05,29.5),(-6.,19.6))}[zone]
        for i,(x,y) in enumerate(W):
            if src and not any(abs(x-a)+abs(y-b)<.3 for a,b in LAMPS):o=_copy(src,'吊线灯_添');o.location=(x+6.2,y-4.8,0)
            l=_own(light(f'SRC_WARM_{i+1}','SPOT',(x,y,2.13),150*power*(.6 if dim else 1),(1.,.60,.27),.05,at=(x,y,0),angle=2.35));l.data.spot_blend=.5
        m=D.materials.get('灯管_暖白')
        if m:_tubes_warm(m,W)
    if on('floor'):_wetfloor()
    if on('aged'):_aged()
    if on('litter'):_litter()
    if on('fog'):
        m=_haze('冰上冷雾',(.74,.87,1.),.018 if dim else .035,.7,1.5,(.5,.10,.0),.38,.74,.35,(1,.75,1),3.)
        P=[(6.35,1.10),(5.95,1.10),(5.55,1.08),(5.42,1.0),(5.36,.8),(5.28,.55),(5.12,.3),(4.85,.13),(4.4,.075),(3.85,.05),(3.3,.035)];FA=[0,.45,.8,1,.95,.9,.85,.7,.45,.2,0];nu=16;V=[];A=[]
        for j,(x,z) in enumerate(P):
            for i in range(nu+1):u=i/nu*2-1;V.append((6-x,u*2.35*(1+.10*max(0,j-6)),z+.03*math.sin(i*1.7+j)*(z<.4)*.6));A.append(FA[j]*(1-u**4))
        first=None
        for x,y in[(1,2),(1,11),(1,20),(1,29),(1,38),(1,-9),(-1,20),(-1,29),(-1,38),(-1,-14.6)]:
            o=_fmesh('冰上冷雾',V,_grid(nu,len(P)-1),A,m) if not first else _copy(first,'冰上冷雾');first=first or o;o.location=(6*x,y,0);o.rotation_euler=(0,0,0 if x<0 else pi)
        o=_copy(first,'冰上冷雾');o.location=(-6.35,3.4,0)
    if on('wind'):
        for i,o in enumerate(o for o in D.objects if o.name.startswith('价牌')):
            r=o.rotation_euler.copy()
            for f in range(0,E+4,4):t=f/FPS;w=.55+.45*math.sin(t*1.1+i);o.rotation_euler=(r.x+.07*w*math.sin(t*9.1+i*2.3),r.y+.05*w*math.sin(t*6.7+i*1.1),r.z+.03*math.sin(t*3.1+i));o.keyframe_insert('rotation_euler',frame=f)
        s=O.get('软帘2.014')
        if s and not s.data.shape_keys:
            Z=[v.co.z for v in s.data.vertices];z0,z1=min(Z),max(Z);s.shape_key_add(name='基')
            for n,ph in(('风a',0),('风b',1.9)):
                k=s.shape_key_add(name=n)
                for v in s.data.vertices:q=(z1-v.co.z)/(z1-z0);k.data[v.index].co=v.co+Vector((-(.16+.13*math.sin(round(v.co.y/.33)*2.1+ph))*q,.02*q,.012*q))
            for j,n in enumerate(('风a','风b')):
                k=s.data.shape_keys.key_blocks[n]
                for f in range(0,E+5,5):t=f/FPS;k.value=max(0,.5+.5*math.sin(t*(2.1+.8*j)+j*2)*(.7+.3*math.sin(t*.7)));k.keyframe_insert('value',frame=f)
        m=mat('冷风机飘带',(.85,.20,.10),.5);m2=mat('冷风机飘带蓝',(.35,.62,.85),.35);nv=9
        for c,(sgn,y) in enumerate(((-1,5.),(1,11.),(-1,23.),(1,29.),(1,-7.),(-1,-13.))):
            V=[];F=[];mi=[];Q=[[],[]]
            for q in range(9):
                y0=(q//3-1)*1.12+(q%3-1)*.2;b=len(V);L=.55+.4*R.random();ph=R.uniform(0,6)
                for j in range(nv+1):
                    t=j/nv
                    for s_ in(-1,1):
                        V.append((t*L*.93,y0+s_*.014,-.25*t*t*L))
                        for a in(0,1):Q[a].append(Vector((t*L*.93,y0+s_*.014+.05*t*math.sin(t*7+ph+a*pi/2),-.25*t*t*L+.13*t*math.sin(t*9+ph+a*pi/2))))
                F+=[(b+2*j,b+2*j+1,b+2*j+3,b+2*j+2) for j in range(nv)];mi+=[q%2]*nv
            o=mesh('飘带',V,F,m,_COL,smooth=True,loc=(-13.02*sgn*-1,y,5.72));o.data.materials.append(m2);o.data.polygons.foreach_set('material_index',mi);o.rotation_euler=(0,0,pi if sgn>0 else 0);o.shape_key_add(name='基')
            for a in(0,1):
                k=o.shape_key_add(name=f'浪{a}');k.slider_min=-1.5
                for i,v in enumerate(Q[a]):k.data[i].co=v
                for f in range(0,E+3,3):t=f/FPS;k.value=(math.cos if a==0 else math.sin)(-t*11.5+c)*(.8+.2*math.sin(t*1.7+c));k.keyframe_insert('value',frame=f)
    if on('beacon'):
        am=mat('叉车黄灯',(1.,.38,.02),.25,emit=7);bk=O.get('叉车0')
        for i,(n,h) in enumerate((('叉车0',2.36),('叉车1',2.12),('叉车5',2.36))):
            f=O.get(n)
            if not f or f.hide_render or any(c.hide_render for c in f.users_collection):continue
            bb=[Vector(b) for b in f.bound_box];top=max(b.z for b in bb);c=sum(bb,Vector())/8;P=f.matrix_world@Vector((c.x,c.y,top));p=T._empty('叉车黄灯座',None,P);_own(p);W=Matrix.Translation(P);p.parent=f;p.matrix_parent_inverse=f.matrix_world.inverted()
            d=_own(lathe('叉车黄灯',[(.055,0),(.055,.02),(.05,.03),(.047,.085),(.03,.11),(0,.115)],am,(0,0,0),20));d.parent=p;_halo((0,0,.06),.30,(1,.42,.05),.7,p)
            if i==0:
                l=_own(light('叉车黄灯光','SPOT',(0,0,.14),420,(1.,.40,.05),.03,angle=1.0));l.parent=p;l.visible_glossy=False
                key(l,'rotation_euler',[(0,(1.32,0,0)),(E,(1.32,0,-2*pi*1.15*E/FPS))],'LINEAR')
    if on('drip'):
        w=mat('水滴',(.75,.85,.9),.03,ior=1.33);w.node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value=.55;rm=_ripmat();br=mat('旧黄铜',(.55,.38,.16),.32,1.,bump=.25);zn=D.materials.get('镀锌') or mat('镀锌管',(.5,.5,.5),.4,1.)
        x,y=-4.62,9.35
        for q in(_own(lathe('立管',[(.055,0),(.055,.012),(.017,.013),(.017,.93),(.024,.93),(.024,.97),(0,.97)],zn,(x,y,0),20)),):pass
        a=_own(lathe('龙头身',[(0,0),(.017,0),(.021,.01),(.016,.03),(.016,.09),(.022,.1),(.022,.12),(0,.12)],br,(x,y,.90),18));a.rotation_euler=(0,pi/2,0)
        _own(lathe('龙头嘴',[(.009,-.062),(.0135,-.062),(.0135,-.02),(.016,0),(0,.012)],br,(x+.105,y,.90),18));_own(lathe('龙头杆',[(.007,0),(.007,.035),(0,.035)],br,(x+.075,y,.914),12));_own(box('龙头把',(x+.075,y,.952),(.014,.085,.010),D.materials.get('红塑料') or mat('红漆',(.42,.03,.02),.4),.004))
        _ripple((x+.105,y,.004),_drops('龙头滴水',(x+.105,y,.835),.83,1.15,.2,w,.0065),rm)
        for i,(x,y,z) in enumerate(((5.47,3.55,.70),(5.47,.62,.70),(5.47,10.2,.70),(5.47,19.0,.70),(-5.47,18.9,.70),(-5.82,3.1,.70),(5.47,37.,.70),(-5.47,30.3,.70))):
            s=-1 if x>0 else 1;_ripple((x+s*.03,y,.0045+.0002*i),_drops('化水',(x+s*.03,y,z),z,.8+.23*(i%4),.17*i,w,.0055),rm,.8)
    grade(S,'hall_dim' if dim else 'hall');return _COL

def grade(S,kind):
    """render script"""
    ex,look,fill,sky={'lot':(1.15,'AgX - Medium High Contrast',(.016,.018,.024),(.0035,.0036,.0045)),'hall':(.55,'AgX - Medium High Contrast',(.030,.037,.043),(.004,.005,.008)),'hall_dim':(.55,'AgX - Medium High Contrast',(.014,.018,.024),(.004,.005,.009))}[kind]
    S.view_settings.view_transform='AgX';S.view_settings.look=look;S.view_settings.exposure=ex
    for n in S.world.node_tree.nodes:
        if n.type=='MIX':n.inputs[6].default_value=(*fill,1);n.inputs[7].default_value=(*sky,1)
