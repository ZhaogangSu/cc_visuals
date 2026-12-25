"""render script"""
import bpy,math,os,json,random
import numpy as np
from mathutils import Vector,Matrix
D=bpy.data;rad=math.radians;pi=math.pi
BLEND=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','sets','s15p_gap.blend')
GAP=1.0
SIDE={'L':(1,'冷藏车_左','挂车单_左'),'R':(-1,'冷藏车_右','挂车单_右')}
_S={}
ATLAS=json.loads('{"tag1": [0.0, 0.80469, 0.5, 1.0], "tag2": [0.5, 0.80469, 1.0, 1.0], "wash": [0.0, 0.68262, 0.3418, 0.80469], "love": [0.3418, 0.68262, 0.68359, 0.80469], "nofish": [0.68359, 0.68262, 1.0, 0.80469], "co1": [0.0, 0.55762, 0.53711, 0.68262], "co2": [0.53711, 0.55762, 1.0, 0.68262], "num1": [0.0, 0.47461, 0.20508, 0.55762], "num2": [0.20508, 0.47461, 0.41016, 0.55762], "warn": [0.41016, 0.39648, 0.68359, 0.55762], "insp": [0.68359, 0.43555, 0.7959, 0.55762], "abs": [0.7959, 0.50879, 0.89355, 0.55762], "gvwr": [0.0, 0.32812, 0.20508, 0.47461], "frig": [0.20508, 0.39648, 0.41016, 0.47461], "tru": [0.41016, 0.30371, 0.75195, 0.39648], "flyer": [0.75195, 0.20117, 0.89844, 0.39648]}')

class X:
    t=None
    def __init__(s,k):s.k=k
    def _(s,op,b=None,c=None):
        n=X.t.nodes.new('ShaderNodeMath');n.operation=op;n.hide=True
        for i,v in enumerate((s,b,c)):
            if v is None:continue
            if isinstance(v,X):X.t.links.new(v.k,n.inputs[i])
            else:n.inputs[i].default_value=v
        return X(n.outputs[0])
    def __add__(s,o):return s._('ADD',o)
    def __sub__(s,o):return s._('SUBTRACT',o)
    def __mul__(s,o):return s._('MULTIPLY',o)
    def __truediv__(s,o):return s._('DIVIDE',o)
    def __rsub__(s,o):return s*-1+o
    __radd__=__add__;__rmul__=__mul__
    def max(s,o):return s._('MAXIMUM',o)
    def min(s,o):return s._('MINIMUM',o)
    def abs(s):return s._('ABSOLUTE')
    def frac(s):return s._('FRACT')
    def sat(s):return s.max(0).min(1)
    def step(s,a,b):q=((s-a)/(b-a)).sat();return q*q*(q*-2+3)
def _n(kind,ins=None,**kw):
    n=X.t.nodes.new(kind);n.hide=True
    for k,v in kw.items():setattr(n,k,v)
    for k,v in (ins or {}).items():
        s=n.inputs[k]
        if isinstance(v,X):X.t.links.new(v.k,s)
        elif isinstance(v,(int,float)) and s.type in('RGBA','VECTOR'):s.default_value=(v,)*len(s.default_value)
        else:s.default_value=v
    return n
def _xyz(v):n=_n('ShaderNodeSeparateXYZ',{0:v});return [X(o) for o in n.outputs]
def _vec(a,b,c=0.):return X(_n('ShaderNodeCombineXYZ',{0:a,1:b,2:c}).outputs[0])
def _noise(v,scale=1.,detail=3,rough=.55):return X(_n('ShaderNodeTexNoise',{'Vector':v,'Scale':scale,'Detail':detail,'Roughness':rough}).outputs[0])
def _mix(f,a,b):
    n=_n('ShaderNodeMix',data_type='RGBA');I=[i for i in n.inputs if i.type=='RGBA'];L=X.t.links.new
    if isinstance(f,X):L(f.k,n.inputs[0])
    else:n.inputs[0].default_value=f
    for s,v in zip(I,(a,b)):
        if isinstance(v,X):L(v.k,s)
        else:s.default_value=(*v,1) if len(v)==3 else v
    return X(next(o for o in n.outputs if o.type=='RGBA'))
def _at(n):return X(_n('ShaderNodeAttribute',attribute_name=n).outputs['Fac'])
def _img(n):
    i=D.images.get(n)
    if not i:
        with D.libraries.load(BLEND) as (a,b):b.images=[n]
        i=D.images[n]
    return i
def _tex(n,uv,**kw):return _n('ShaderNodeTexImage',{0:uv},image=_img(n),**kw)
def _mat(name):
    """render script"""
    m=D.materials.new('缝_'+name);m.use_nodes=True;X.t=t=m.node_tree;f=t.nodes.new('NodeFrame');f.name='LOOK';m['p_dirty']=1
    return m,next(n for n in t.nodes if n.type=='BSDF_PRINCIPLED').inputs
def _set(P,**kw):
    for k,v in kw.items():
        s=P[k.replace('_',' ')]
        if isinstance(v,X):X.t.links.new(v.k,s)
        else:s.default_value=(*v,1) if hasattr(v,'__len__') and len(v)==3 and s.type=='RGBA' else v
def _bump(h,strength=.5,dist=.002,normal=None):
    n=_n('ShaderNodeBump',{'Height':h});n.inputs['Strength'].default_value=strength;n.inputs['Distance'].default_value=dist
    if normal:X.t.links.new(normal.k,n.inputs['Normal'])
    return X(n.outputs[0])
DIRT=((.030,.024,.018),(.095,.080,.062));RUST=((.050,.015,.006),(.200,.068,.020))
def _coat(P,p,G,RU,SC,paint,rough,metal,frost,salt,grime=1.):
    """render script"""
    fine=_noise(p,46,4,.65);mic=_noise(p,260,2)
    g=(G*(.62+fine*.75)*grime).sat();c=_mix((SC*.85).sat(),paint,(.40,.40,.385));m=(SC*.9).sat()
    c=_mix((g*1.05).sat()*.93,c,_mix(fine.step(.3,.7),*DIRT));ru=(RU*(.55+fine*.9)).sat();c=_mix(ru,c,_mix(fine.step(.35,.68),*RUST))
    sa=(salt*(fine-.36)*2.2).sat()*.55;c=_mix(sa,c,(.33,.32,.30));fr=(frost*1.25+(_noise(p,17,6,.7)-.62)*1.5).sat()*frost.step(.02,.25);c=_mix(fr*.85,c,(.66,.71,.76))
    _set(P,Base_Color=c,Metallic=((m+metal)*(1-g)*(1-ru)*(1-fr)).sat(),Roughness=((rough+g*.38+ru*.45+sa*.3+(mic-.5)*.10)*(1-SC*.35)*(1-fr)+fr*.62).sat())
    h=fine*.10+mic*.05+SC*-.16+ru*(.25+mic*.3)+fr*(.5+mic*.6)+g*.10
    _set(P,Normal=_bump(h,.55,.0028));return g,fr
def _mats():
    if 'M' in _S:return _S['M']
    M={};obj=lambda:X(_n('ShaderNodeTexCoord').outputs['Object'])
    for k,flip,pa,pb in(('墙A',0,(.60,.585,.54),(.47,.43,.345)),('墙B',1,(.47,.49,.50),(.36,.36,.335))):
        m,P=_mat(k);p=obj();x,y,z=_xyz(p);u=(y+6.1)/12.2;u=(u*-1+1.37).frac() if flip else u;t=X(_tex('缝_墙.jpg',_vec(u,(z-1.)/3.05)).outputs[0]);r,g,b=_xyz(t)
        paint=_mix((_noise(p,.7,4)+_at('色')*.9-.45).step(.35,.7),pa,pb);_coat(P,p,r,g,b,paint,.36,0,_at('霜'),(1.9-z).step(0,.8));_set(P,Specular_IOR_Level=.45);M[k]=m
    for k,flip,pa in(('裙A',0,(.46,.455,.43)),('裙B',1,(.34,.35,.355))):
        m,P=_mat(k);p=obj();x,y,z=_xyz(p);u=(y+6.1)/12.2;u=(u*-1+1.61).frac() if flip else u;t=X(_tex('缝_裙.jpg',_vec(u,(z-.30)/.885)).outputs[0]);r,g,b=_xyz(t)
        g0,fr=_coat(P,p,r,g,b,_mix(_at('色'),pa,tuple(v*.72 for v in pa)),.40,0,_at('霜'),(1.15-z).step(0,.6),.92)

        s=_at('scr');l1=_noise(_vec(y*.9,z*170,3),1,5,.7);l2=_noise(_vec(y*2.6,z*46,7),1,3,.6);br=_noise(p,9,3)
        cut=(s*1.75-(1-l1)*.85-(1-l2)*.62+(br-.5)*.5).step(.02,.30);blk=(s*(_noise(_vec(y*1.2,z*60,11),1,4,.65).step(.56,.70))*(1-cut)).sat()
        def over(n,v,f):
            i=P[n];cur=X(i.links[0].from_socket);_set(P,**{n.replace(' ','_'):_mix(f,cur,v) if n=='Base Color' else cur*(1-f)+f*v})
        over('Base Color',(.012,.011,.011),blk*.85);over('Base Color',(.80,.80,.79),cut);over('Metallic',1.,cut);over('Roughness',l1*.22+.13,cut)
        _set(P,Normal=_bump(cut*(l1*-1.3-.3),.8,.0022,X(P['Normal'].links[0].from_socket)));M[k]=m
    def simple(k,col,rough,metal=0,g=.5,ru=0.,col2=None,sc=0.):
        m,P=_mat(k);p=obj();x,y,z=_xyz(p);n1=_noise(p,3.1,6,.65);run=_noise(_vec((y+x)*34,0,z*1.3),1,4,.6);G=((n1-.38)*1.8*g+run.step(.5,.75)*g*.6+(1.6-z).step(0,1.4)*.30*g).sat();RU=(_noise(p,6.5,7,.72)+ru-.5).step(.52,.62) if ru else X(_n('ShaderNodeValue').outputs[0])
        SC=(_noise(_vec(y*2.2+x,z*70,x*40),1,4,.7).step(.62,.68)*sc) if sc else X(_n('ShaderNodeValue').outputs[0])
        if not ru:RU.k.default_value=0
        if not sc:SC.k.default_value=0
        _coat(P,p,G,RU,SC,_mix(n1,col,col2 or tuple(v*.8 for v in col)),rough,metal,_at('霜'),(1.3-z).step(0,1.));M[k]=m;return m,P,p
    simple('铝',(.44,.44,.435),.40,.85,.80,0,None,.6);simple('钉',(.40,.40,.395),.42,.8,.75,.10);simple('不锈',(.50,.50,.49),.30,.95,.55,.02,None,.5);simple('大梁',(.030,.029,.028),.62,0,.7,.13)
    simple('机漆',(.55,.55,.53),.34,0,.62,.0,(.44,.43,.40),.3);simple('黑铁',(.018,.018,.018),.55,0,.55,.05);simple('胶皮',(.016,.016,.017),.68,0,.75,0);simple('电线',(.010,.010,.011),.6,0,.2)
    simple('红管',(.30,.018,.012),.45,0,.5);simple('蓝管',(.012,.045,.22),.45,0,.5);simple('纸杯',(.62,.60,.55),.7,0,.55,0,(.45,.40,.33));simple('杯盖',(.60,.60,.59),.35,0,.5);simple('纸板',(.27,.175,.095),.9,0,.6,0,(.17,.105,.055));simple('滤嘴',(.48,.24,.07),.85,0,.4);simple('烟纸',(.62,.60,.55),.85,0,.5)

    for k,c in(('反光红',(.42,.010,.008)),('反光白',(.62,.62,.60))):
        m,P=_mat(k);p=obj();x,y,z=_xyz(p);v=_n('ShaderNodeTexVoronoi',{'Vector':_vec(y,z,0),'Scale':210},feature='DISTANCE_TO_EDGE');e=X(v.outputs[0]).step(.02,.10);a=((y+z)*42).frac();b=((y-z)*42).frac();dia=(a.min(1-a).min(b.min(1-b))).step(.02,.07)
        n1=_noise(p,9,6,.7);sc=_noise(_vec(y*2.5,z*95,1),1,4,.7).step(.60,.67)*.8;d=((n1-.36)*1.5+_noise(_vec(y*40,0,z*3),1,3).step(.5,.75)*.45).sat();fr=_at('霜');lift=_at('翘')
        col=_mix(dia*e*.6+.4,tuple(q*.45 for q in c),c);col=_mix(sc,col,(.33,.31,.29));col=_mix((d*.85+lift*.3).sat(),col,DIRT[1]);col=_mix(fr*n1.step(.45,.6)*.7,col,(.62,.66,.70))
        _set(P,Base_Color=col,Roughness=(.22+d*.45+sc*.3).sat(),Metallic=(.45*(1-d)).sat(),Coat_Weight=.4*(1-d),Coat_Roughness=.12,Normal=_bump(dia*.25+e*.1+sc*-.4+d*.25,.4,.0012));M[k]=m
    m,P=_mat('胶印');p=obj();n1=_noise(p,38,5,.7);_set(P,Base_Color=_mix(n1.step(.4,.65),(.07,.062,.052),(.25,.235,.21)),Roughness=.85,Alpha=n1.step(.33,.42)*.8);M['胶印']=m
    for k,c,e in(('琥珀',(.75,.22,.008),0.),('红灯',(.50,.010,.006),0.)):
        m,P=_mat(k);p=obj();n1=_noise(p,16,5,.7);_set(P,Base_Color=_mix(((n1-.4)*2).sat()*.65,c,DIRT[1]),Roughness=.16+n1*.3,Coat_Weight=.6,Subsurface_Weight=.25,Subsurface_Scale=.01);M[k]=m
    m,P=_mat('状态灯');_set(P,Base_Color=(.8,.35,.02),Emission_Color=(1.,.36,.03),Emission_Strength=14.);M['状态灯']=m
    m,P=_mat('贴花');uv=X(_n('ShaderNodeUVMap',uv_map='UVMap').outputs[0]);t=_tex('缝_贴花.png',uv);p=obj();n1=_noise(p,21,6,.7);run=_noise(_vec(_xyz(p)[1]*60,0,_xyz(p)[2]*1.4),1,4,.6);d=((n1-.42)*1.7+run.step(.5,.72)*.4).sat()
    _set(P,Base_Color=_mix(d*.75,X(t.outputs[0]),DIRT[1]),Alpha=X(t.outputs[1])*(.93-n1.step(.55,.72)*.45),Roughness=.6,Specular_IOR_Level=.3);M['贴花']=m
    m,P=_mat('冰');p=obj();n1=_noise(p,55,4,.6);n2=_noise(p,8,3);_set(P,Base_Color=_mix(n2.step(.4,.7),(.93,.96,.98),(.80,.80,.76)),Roughness=(n1-.25)*.35+.05,IOR=1.31,Transmission_Weight=.93-n2.step(.48,.72)*.45,Normal=_bump(n1+_noise(p,160,2)*.3,.45,.003));M['冰']=m
    m,P=_mat('雪');p=X(_n('ShaderNodeNewGeometry').outputs['Position']);n1=_noise(p,5,7,.7);n2=_noise(p,120,3,.7);dy=_at('脏');d=(dy+(n1-.5)*1.3).sat();gr=_noise(p,85,2).step(.60,.70)*d
    _set(P,Base_Color=_mix(gr*.8,_mix(d,(.74,.77,.82),(.115,.098,.080)),(.028,.023,.018)),Roughness=.72-d*n1*.4,Subsurface_Weight=.12*(1-d),Subsurface_Scale=.02,Normal=_bump(n1*1.2+n2*.45,.75,.012));M['雪']=m
    m,P=_mat('烂木');p=X(_n('ShaderNodeUVMap',uv_map='UVMap').outputs[0]);u,v,_=_xyz(p);w=_noise(_vec(u*3,v*70,0),1,6,.7);kn=_noise(_vec(u*6,v*14,2),1,2);n1=_noise(p,5,5,.7)
    _set(P,Base_Color=_mix((n1-.35).sat()*1.3,_mix((w*.8+kn*.3).step(.35,.75),(.225,.150,.085),(.075,.047,.027)),(.026,.021,.016)),Roughness=.62+n1*.3,Normal=_bump(w+kn*.3,.9,.003));M['烂木']=m
    _S['M']=M;return M

_LAT=np.random.RandomState(151).rand(256,256)
def _fb(x,y,size=1.,seed=0,oc=4,gain=.55):
    """render script"""
    r=0.;a=1.;s=0.;x=np.asarray(x,float);y=np.asarray(y,float)
    for o in range(oc):
        u=x/size*2**o+seed*17.31+o*5.7;v=y/size*2**o+seed*9.17+o*3.3;i=np.floor(u).astype(int);j=np.floor(v).astype(int);fu=u-i;fv=v-j;fu=fu*fu*(3-2*fu);fv=fv*fv*(3-2*fv);A=lambda p,q:_LAT[q&255,p&255]
        r=r+a*((A(i,j)*(1-fu)+A(i+1,j)*fu)*(1-fv)+(A(i,j+1)*(1-fu)+A(i+1,j+1)*fu)*fv);s+=a;a*=gain
    return r/s
def _ss(a,b,t):q=np.clip((np.asarray(t,float)-a)/(b-a),0,1);return q*q*(3-2*q)
_BC=[(x,y,z) for x in(-1,1) for y in(-1,1) for z in(-1,1)]
def _boxtopo():
    V=[(c,a) for c in range(8) for a in range(3)];ix=lambda c,a:c*3+a;F=[]
    from itertools import product
    for a in range(3):
        b,c=[q for q in range(3) if q!=a]
        for s in(-1,1):
            q=[]
            for sb,sc in((-1,-1),(1,-1),(1,1),(-1,1)):
                k=[0,0,0];k[a]=s;k[b]=sb;k[c]=sc;q.append(ix(_BC.index(tuple(k)),a))
            F.append(q)
    for a in range(3):
        b,c=[q for q in range(3) if q!=a]
        for sb,sc in product((-1,1),(-1,1)):
            k0=[0]*3;k0[b]=sb;k0[c]=sc;k1=list(k0);k0[a]=-1;k1[a]=1;i,j=_BC.index(tuple(k0)),_BC.index(tuple(k1));F.append([ix(i,b),ix(j,b),ix(j,c),ix(i,c)])
    for c in range(8):F.append([ix(c,0),ix(c,1),ix(c,2)])
    return V,F
_BV,_BF=_boxtopo()
class MB:
    """render script"""
    def __init__(s):s.V=[];s.F=[];s.M=[];s.SM=[];s.U=[];s.n=0;s.mats=[];s.A={}
    def add(s,V,F,mat,smooth=False,uv=None,**at):
        V=np.asarray(V,float).reshape(-1,3)
        if mat not in s.mats:s.mats.append(mat)
        k=s.mats.index(mat)
        if isinstance(F,np.ndarray):F=(F+s.n).tolist()
        else:F=[[i+s.n for i in f] for f in F]
        s.F+=F;s.M+=[k]*len(F);s.SM+=[smooth]*len(F);s.V.append(V);s.U.append(np.zeros((len(V),2)) if uv is None else np.asarray(uv,float).reshape(-1,2))
        for a,v in at.items():s.A.setdefault(a,[]).append((s.n,len(V),np.broadcast_to(np.asarray(v,float).ravel() if hasattr(v,'__len__') else v,(len(V),))))
        s.n+=len(V)
    def box(s,c,size,mat,bev=.003,rot=None,**at):
        h=np.array(size,float)/2;b=min(bev,h.min()*.9);V=np.array([[sg[i]*(h[i]-(0 if i==a else b)) for i in range(3)] for sg,a in((_BC[ci],a) for ci,a in _BV)])
        if rot is not None:V=V@np.array(Matrix.Rotation(rot[0],3,'X')@Matrix.Rotation(rot[1],3,'Y')@Matrix.Rotation(rot[2],3,'Z') if hasattr(rot,'__len__') else rot).T
        s.add(V+np.array(c,float),_BF,mat,**at)
    def tube(s,P,r,mat,n=8,cap=True,smooth=True,**at):
        P=[Vector(p) for p in P];m=len(P);r=[r]*m if not hasattr(r,'__len__') else r;V=[];pr=None
        for i,p in enumerate(P):
            t=(P[min(i+1,m-1)]-P[max(i-1,0)]);t=t.normalized() if t.length>1e-9 else Vector((0,0,1))
            a=(pr-t*pr.dot(t)) if pr else t.orthogonal();a.normalize();pr=a;b=t.cross(a)
            V+=[p+(a*math.cos(2*pi*k/n)+b*math.sin(2*pi*k/n))*r[i] for k in range(n)]
        F=[[i*n+k,i*n+(k+1)%n,(i+1)*n+(k+1)%n,(i+1)*n+k] for i in range(m-1) for k in range(n)]
        s.add([v[:] for v in V],F,mat,smooth,**at)
        if cap:
            for i in(0,m-1):s.add([v[:] for v in V[i*n:(i+1)*n]],[list(range(n))],mat,**at)
    def grid(s,A,B,fn,mat,smooth=True,uv=None,**at):
        """render script"""
        a,b=np.meshgrid(np.asarray(A,float),np.asarray(B,float));d,y,z=fn(a,b);n=len(A);m=len(B);i,j=np.meshgrid(np.arange(n-1),np.arange(m-1));q=(j*n+i).ravel()
        U=None if uv is None else np.stack([c.ravel() for c in np.meshgrid(np.linspace(uv[0],uv[2],n),np.linspace(uv[1],uv[3],m))],1)
        at={k:(np.broadcast_to(v(a,b),a.shape).ravel() if callable(v) else v) for k,v in at.items()}
        s.add(np.stack([np.broadcast_to(c,a.shape).ravel() for c in(d,y,z)],1),np.stack([q,q+1,q+n+1,q+n],1),mat,smooth,U,**at)
    def rail(s,prof,Y,mat,off=None,smooth=False,**at):
        """render script"""
        prof=np.array(prof,float);Y=np.asarray(Y,float);o=off(Y) if off else np.zeros(len(Y));k=len(prof);V=np.empty((len(Y),k,3));V[...,0]=prof[None,:,0]+o[:,None];V[...,1]=Y[:,None];V[...,2]=prof[None,:,1];i,j=np.meshgrid(np.arange(k-1),np.arange(len(Y)-1));q=(j*k+i).ravel()
        s.add(V,np.stack([q,q+1,q+k+1,q+k],1),mat,smooth,**at)
    def domes(s,P,r,h,mat,n=8,**at):
        """render script"""
        P=np.asarray(P,float).reshape(-1,3);a=np.arange(n)*2*pi/n;ring=[(1.,0.),(.86,.55),(.5,.9)];V=np.concatenate([np.stack([np.full(n,-h*q),r*w*np.cos(a),r*w*np.sin(a)],1) for w,q in ring]+[np.array([[-h,0,0]])])
        F=[[i*n+k,i*n+(k+1)%n,(i+1)*n+(k+1)%n,(i+1)*n+k] for i in(0,1) for k in range(n)];T=[[2*n+k,2*n+(k+1)%n,3*n,3*n] for k in range(n)];F=np.array(F+T);m=len(V)
        A=(F[None]+np.arange(len(P))[:,None,None]*m).reshape(-1,4);s.add((V[None]+P[:,None]).reshape(-1,3),[f[:3] if f[2]==f[3] else f for f in A.tolist()],mat,True,**at)
    def icicles(s,P,mat='冰',R=None,drop=None):
        """render script"""
        for q in P:
            d,y,z,l=q[:4];n=8;w=.0042+l*R.uniform(.028,.052);k=9;lean=(R.uniform(-.03,.06)*l,R.uniform(-.05,.05)*l);pts=[];rr=[]
            for i in range(k):t=i/(k-1);pts.append((d+lean[0]*t*t,y+lean[1]*t*t,z-l*t));rr.append(max(.0009,w*(1-t)**.72*(1+.13*math.sin(t*l*95+q[1]*50))*(1.35 if i==0 else 1)))
            pts=[(max(p[0],GAP+.0004+q_*1.01),p[1],p[2]) for p,q_ in zip(pts,rr)];s.tube(pts,rr,mat,n,False,True,**({'drp':0. if drop is None or R.random()>drop else 1+R.randint(0,16)}))
    def obj(s,name,sg,coll,parent,off=(0,0,0)):
        V=np.concatenate(s.V);V[:,0]*=sg;V-=np.array(off);F=s.F if sg>0 else [f[::-1] for f in s.F];me=D.meshes.new('缝_'+name);co=np.fromiter((i for f in F for i in f),np.int32);ln=np.fromiter((len(f) for f in F),np.int32);st=np.concatenate([[0],np.cumsum(ln)[:-1]]).astype(np.int32)
        me.vertices.add(len(V));me.vertices.foreach_set('co',V.astype(np.float32).ravel());me.loops.add(len(co));me.loops.foreach_set('vertex_index',co);me.polygons.add(len(F));me.polygons.foreach_set('loop_start',st)
        me.polygons.foreach_set('material_index',np.array(s.M,np.int32));me.polygons.foreach_set('use_smooth',np.array(s.SM,bool));U=np.concatenate(s.U);uv=me.uv_layers.new(name='UVMap');uv.data.foreach_set('uv',U[co].astype(np.float32).ravel())
        for a,L in s.A.items():
            v=np.zeros(len(V),np.float32)
            for i,n,q in L:v[i:i+n]=q
            t=me.attributes.new(a,'FLOAT','POINT');t.data.foreach_set('value',v)
        me.update(calc_edges=True);M=_mats()
        for m in s.mats:me.materials.append(M[m] if isinstance(m,str) else m)
        o=D.objects.new('缝_'+name,me);coll.objects.link(o)
        if parent:o.parent=parent
        return o

L2=6.1
def _lines(a,b,h,extra=()):
    v=list(np.linspace(a,b,max(2,int(round((b-a)/h))+1)))+[q for q in extra if a<q<b];return np.unique(np.round(v,5))
def _skinA(R):
    dents=[(R.uniform(-5.6,5.6),R.uniform(1.5,3.4),R.uniform(.05,.30),R.uniform(.004,.024),R.uniform(-1,1)) for _ in range(26)]
    def f(y,z):
        """render script"""
        k=np.floor((y+6.1)/1.22+1e-6);fr=(y+6.1)/1.22-k;p=np.abs(np.sin(((y+6.1)/.61)*pi));d=1.0150+.0014*(1-fr)+.0030*p*(_fb(y,z,.55,3,3)-.30)+.0035*(_fb(y,z,1.7,5,2)-.5)
        for a,b,r,q,e in dents:u=(y-a)+e*(z-b)*.5;d=d+q*np.exp(-((u/r)**2+((z-b)/(r*.8))**2)**.8)
        return np.maximum(d,1.0085)
    return f
def _skinB(R):
    dents=[(R.uniform(-5.6,5.6),R.uniform(1.5,3.2),R.uniform(.08,.35),R.uniform(.006,.022)) for _ in range(18)]
    def f(y,z):
        """render script"""
        t=np.abs(((y+6.1)/.1016)%1-.5)*2;d=1.0115+.0070*_ss(.30,.62,t)+.004*(_fb(y,z,1.3,8,3)-.4)
        for a,b,r,q in dents:d=d+q*np.exp(-(((y-a)/r)**2+((z-b)/(r*1.3))**2))
        return np.maximum(d,1.0085)
    return f
def _zlow(y):return np.interp(y,(-6.1,-3.02,-2.46,2.72,2.84,2.95,3.03,5.36,5.45,6.1),(.93,.93,.415,.415,.45,.64,.775,.775,.80,.80))
def _frost(y,z):
    """render script"""
    return np.clip(.9*_ss(-4.6,-6.1,y)*_ss(3.9,1.2,z)+.45*_ss(5.5,6.1,y)+.42*_ss(1.55,1.22,z)*_ss(.45,.7,_fb(y,z,.9,21,3))+.30*_ss(3.55,3.86,z)*_ss(.4,.65,_fb(y,z,.6,22,3)),0,1)
def _decal(b,key,y,z,w,skin,sg,rot=0.,lift=.0006,h=None):
    """render script"""
    u0,v0,u1,v1=ATLAS[key];asp=(v1-v0)/(u1-u0);h=h or w*asp;c,s=math.cos(rot),math.sin(rot);r=-sg
    def fn(a,q):
        yy=y+r*(a*c-q*s);zz=z+(a*s+q*c);return skin(yy,zz)-lift,yy,zz
    b.grid(np.linspace(-w/2,w/2,max(4,int(w/.012))),np.linspace(-h/2,h/2,max(4,int(h/.012))),fn,'贴花',uv=(u0,v0,u1,v1))
def _tape(b,R,y0,y1,z,face,edge=lambda y:0*y):
    """render script"""
    y=y1;i=0
    while y>y0+.1:
        w=.28 if i%2==0 else .18;a,c=y-w+.0015,y-.0015;q=R.random();i+=1;y-=w
        if a<y0:break
        if q<.10:b.grid(np.linspace(a,c,8),(z-.025,z+.025),lambda u,v:(face(u)-.0003,u,v),'胶印');continue
        cut=R.uniform(.15,.8) if q<.24 else 1.
        lo,hi=(a,a+(c-a)*cut) if R.random()<.5 else (c-(c-a)*cut,c)
        if cut<1:b.grid(np.linspace(a,c,8),(z-.025,z+.025),lambda u,v:(face(u)-.0003,u,v),'胶印')
        up=R.uniform(.004,.006) if (cut<1 or q>.86) else 0.;e=lo if R.random()<.5 else hi;t=R.uniform(-.0015,.0015);jag=R.uniform(0,.018) if cut<1 else .002
        def fn(u,v,lo=lo,hi=hi,up=up,e=e,t=t,jag=jag):
            g=np.clip(1-np.abs(u-e)/.05,0,1)*np.clip((v-(z-.030))/.055,0,1);uu=u+(jag*np.sin(v*420+lo*90)*np.clip(1-np.abs(u-e)/.02,0,1) if jag else 0);return np.maximum(face(u)-.0007-up*g**2,GAP+.0002),uu,v+t-.007*g**2*(up>0)
        b.grid(np.linspace(lo,hi,18),np.linspace(z-.025,z+.025,6),fn,'反光红' if i%2 else '反光白',翘=lambda u,v,e=e,up=up:np.clip(1-np.abs(u-e)/.04,0,1)*(up>0),霜=lambda u,v:_frost(u,v)*.6)
def _lamp(b,R,y,z,d,mat,r=.032):
    """render script"""
    b.tube([(d+.004,y,z),(d-.0045,y,z)],[r*1.30,r*1.22],'胶皮',20)
    P=[(d-.0045,r),(d-.0075,r*.95),(d-.0100,r*.78),(d-.0112,r*.45),(d-.0116,.002)];b.tube([(max(p,GAP+.0003),y,z) for p,_ in P],[q for _,q in P],mat,20)
def _tyre(b,c,R,flat=True):
    """render script"""
    n=72;pr=[(.29,-.115),(.36,-.142),(.45,-.150),(.495,-.130),(.512,-.105),(.514,-.05),(.505,-.044),(.505,-.036),(.514,-.030),(.514,.030),(.505,.036),(.505,.044),(.514,.05),(.512,.105),(.495,.130),(.45,.150),(.36,.142),(.29,.115)];V=[];F=[];k=len(pr)
    for i in range(n):
        a=2*pi*i/n
        for r,h in pr:rr=r-(.008 if r>.50 and i%3==0 else 0);V.append((c[0]+rr*math.cos(a),c[1]+rr*math.sin(a),c[2]+h))
    for i in range(n):
        for j in range(k-1):F.append([i*k+j,((i+1)%n)*k+j,((i+1)%n)*k+j+1,i*k+j+1])
    b.add(V,F,'胶皮',False);b.tube([(c[0],c[1],c[2]-.11),(c[0],c[1],c[2]-.03),(c[0],c[1],c[2]+.02)],[.29,.27,.09],'大梁',32)
def _side(key,coll,root,R,skirt_coll=None):
    sg=SIDE[key][0];A=key=='L';out=[];skin=(_skinA if A else _skinB)(R)

    b=MB();seams=[-6.1+1.22*k for k in range(1,10)];posts=[-6.1+.61*k for k in range(1,20)]
    Y=_lines(-6.06,6.06,.026,[q+e for q in seams for e in(-.0006,.0006)]) if A else _lines(-6.06,6.06,.1016/9)
    b.grid(Y,_lines(1.29,3.885,.032 if A else .045),lambda y,z:(skin(y,z),y,z),'墙A' if A else '墙B',霜=_frost,色=lambda y,z:_LAT[7+(not A),(np.floor((y+6.1)/1.22+1e-6)).astype(int)%256])
    P=[]
    if A:
        for y in posts:
            for z in np.arange(1.36,3.84,.0762):P.append((float(skin(y+.016,z)),y+.016+R.gauss(0,.0006),z))
            if min(abs(y-q) for q in seams)<.01:
                for z in np.arange(1.39,3.84,.0762):P.append((float(skin(y+.040,z)),y+.040+R.gauss(0,.0006),z))
        P=[p for p in P if R.random()>.012];b.domes(P,.0062,.0024,'钉',霜=0.)
    else:
        for y in seams+[-5.95,5.93]:
            b.box((1.0135,y,2.59),(.0105,.064,2.57),'铝',.002)
            for z in np.arange(1.35,3.84,.0762):P+=[(1.0083,y-.020,z),(1.0083,y+.020,z+.03)]
        b.domes([p for p in P if R.random()>.015],.0060,.0024,'钉')
        for y in posts:
            if min(abs(y-q) for q in seams)>.1:b.domes([(1.0118,round((y+6.1)/.1016)*.1016-6.1+.0508,z) for z in np.arange(1.37,3.84,.152)],.0055,.0022,'钉')
    for args in ((('tag1',-.55,1.93,1.35,-.03),('co1',1.9,3.12,1.18,.0),('love',3.62,1.66,.52,.05),('num1',5.62,3.55,.36,.0),('warn',5.20,1.62,.34,.012),('insp',-5.2,1.62,.10,.0),('gvwr',-5.45,1.60,.17,.0),('flyer',-2.62,1.86,.22,-.05)) if A else (('tag2',1.0,1.86,1.25,.06),('co2',-1.3,3.02,1.10,.0),('nofish',-3.5,1.80,.62,-.03),('wash',3.35,2.02,.72,.04),('num2',5.55,3.55,.36,.0),('frig',5.15,1.70,.36,-.01),('insp',-5.3,1.75,.10,.02),('abs',2.75,1.45,.13,.0))):
        k,y,z,w,ro=args;_decal(b,k,y,z,w,skin if A else (lambda y,z:np.minimum(skin(y,z),1.0113) if k not in('tag2','wash','nofish','co2') else skin(y,z)),sg,ro,lift=.0008)
    out.append(b.obj('墙_'+key,sg,coll,root,(root.location.x*0,0,0)))

    b=MB();dent=lambda seed:(lambda y:.012*_ss(.70,.88,_fb(y,y*0,.55,seed,3))+.0009*_fb(y,y*0+3,.2,seed,2)*_ss(.45,.55,_fb(y,y*0,1.1,seed+1,2)));o1=dent(31+sg);Yr=_lines(-6.1,6.0,.035)
    BP=[(1.034,1.318),(1.0100,1.316),(1.0040,1.310),(1.0005,1.302),(1.0000,1.296),(1.0000,1.288),(1.0008,1.282),(1.0060,1.275),(1.0066,1.268),(1.0066,1.152),(1.0060,1.145),(1.0008,1.138),(1.0000,1.132),(1.0000,1.122),(1.0010,1.115),(1.0060,1.108),(1.0200,1.104),(1.060,1.104)]
    fr2=lambda y,z:_frost(y,z)
    b.rail(BP,Yr,'铝',o1,霜=np.repeat(_frost(Yr,1.25*np.ones(len(Yr))),len(BP)));face=lambda y:1.0066+o1(np.asarray(y,float))
    P=[(float(face(y))+.0003,y,z) for y in np.arange(-5.95,5.95,.1016) for z in(1.263,1.160)];b.domes([p for p in P if R.random()>.02],.0062,.0026,'钉')
    _tape(b,R,-5.9,5.86,1.212,face)
    TP=[(1.040,3.862),(1.0060,3.862),(1.0020,3.868),(1.0000,3.876),(1.0000,3.900),(1.0045,3.910),(1.0050,3.962),(1.0070,3.980),(1.0200,3.994),(1.080,4.000)];o2=dent(41+sg);b.rail(TP,Yr,'铝',o2)
    b.domes([(1.0052+float(o2(np.float64(y))),y,3.936) for y in np.arange(-5.98,5.95,.1016)],.0060,.0026,'钉')
    for y,z,m in((-5.72,1.345,'琥珀'),(.02,1.345,'琥珀'),(5.80,1.345,'红灯')):_lamp(b,R,y,z,1.0155,m,.030)
    for y in(-5.78,5.72):b.box((1.0065,y,3.825),(.012,.10,.034),'琥珀' if y<0 else '红灯',.006)

    for q,(m,r,z) in enumerate((('红管',.0065,1.07),('电线',.0055,1.05),('蓝管',.0065,1.085))):
        P=[(1.075+.02*q+.006*math.sin(y*3+q),y,z-.045*abs(math.sin((y+q*.37)*1.55))**2-(.10*math.exp(-((y+4.6+.3*q)/.35)**2))) for y in np.arange(-6.05,-2.2,.07)];b.tube(P,r,m,7)
    out.append(b.obj('梁_'+key,sg,coll,root))

    b=MB();E=[-6.06+1.2115*k for k in range(11)]
    for k in range(10):
        a,c=E[k]+.003,E[k+1]-.003;ti=R.uniform(-.002,.006);ph=R.uniform(0,9);dn=[(R.uniform(a,c),R.uniform(.5,1.05),R.uniform(.05,.2),R.uniform(.004,.022)) for _ in range(3)];tint=R.random()
        def f(y,z,ti=ti,ph=ph,dn=dn):
            d=1.0076+.0045*_fb(y,z,.5,60+int(ph),3)+np.maximum(0,ti)*_ss(1.1,.4,z)-.0028*np.exp(-((z-.955)/.011)**2)-.0028*np.exp(-((z-.70)/.011)**2)*_ss(.0,.06,z-_zlow(y)-.03)
            for p,q,r,h in dn:d=d+h*np.exp(-(((y-p)/r)**2+((z-q)/(r*.7))**2))
            return d
        def fn(y,t,f=f):lo=_zlow(y);z=lo+t*(1.100-lo);return f(y,z),y,z
        b.grid(_lines(a,c,.0135),np.linspace(0,1,54),fn,'裙A' if A else '裙B',色=tint*.7,霜=lambda y,t:_frost(y,1.25-.1*t)*.7+.35*(1-t)*_ss(.5,.7,_fb(y,t,.4,70,2)))
        ys=_lines(a,c,.03);lo=_zlow(ys);b.tube([(float(f(np.float64(y),np.float64(l)))+.0035,y,l) for y,l in zip(ys,lo)],.0045,'铝',6)
        P=[(float(f(np.float64(y),np.float64(1.078))),y,1.078) for y in np.arange(a+.05,c,.158)];ylo=float(_zlow(a+.02));yhi=float(_zlow(c-.02))
        P+=[(float(f(np.float64(a+.022),np.float64(z))),a+.022,z) for z in np.arange(ylo+.04,1.05,.145)]+[(float(f(np.float64(c-.022),np.float64(z))),c-.022,z) for z in np.arange(yhi+.04,1.05,.145)]
        for p in P:
            if R.random()>.05:b.tube([(p[0]+.001,p[1],p[2]),(p[0]-.0008,p[1],p[2])],.0135,'不锈',14);b.domes([(p[0]-.0006,p[1],p[2])],.0078,.0036,'钉')
        ya,yc=max(a,-2.40),min(c,2.70)
        if yc-ya>.2:
            tr=[R.uniform(ya,yc) for _ in range(2)]
            def g(y,t):z0=.352+.010*(_fb(y,y*0,.3,80,3)-.5)+sum(.05*np.exp(-((y-q)/.018)**2) for q in tr);z=z0+(.432-z0)*t;return 1.0045+.010*(1-t)*_fb(y,t,.35,81,2),y,z
            b.grid(_lines(ya,yc,.015),np.linspace(0,1,6),g,'胶皮');b.box((1.0045,(ya+yc)/2,.428),(.004,yc-ya-.01,.020),'铝',.001)
            b.domes([(1.0028,y,.428) for y in np.arange(ya+.06,yc,.2)],.005,.0022,'钉')
    sk=b.obj('裙_'+key,sg,coll,root);out.append(sk)

    b=MB();cx=2.30;y0=6.10
    for d in(1.05,3.55):b.box((d,6.075,2.49),(.10,.17,3.02),'不锈',.008)
    b.box((cx,6.075,3.86),(2.6,.17,.28),'不锈',.008);b.box((cx,6.08,1.14),(2.6,.16,.24),'不锈',.008)
    for q in(0,1):
        u=lambda t:1.105+t if q==0 else 3.495-t
        c0,c1=sorted((u(0),u(1.19)));dz=(1.268,3.712);b.box(((c0+c1)/2,6.105,2.49),(1.196,.05,2.448),'胶皮',.004)
        b.grid(np.linspace(c0+.012,c1-.012,46),np.linspace(dz[0]+.012,dz[1]-.012,70),lambda a,z,q=q:(a,6.1345+.0022*(_fb(a,z,.5,90+q,3)-.5)-.010*np.exp(-(((a-c0-.7)/.16)**2+((z-1.75)/.12)**2)),z),'墙A' if A else '墙B',霜=lambda a,z:.35*_ss(1.5,1.27,z)+.55*_ss(.06,.0,np.minimum(a-c0,c1-a)),色=.4+.3*q)
        for z in np.arange(1.32,3.70,.095):
            for t in(.045,1.145):b.tube([(u(t),6.133,z),(u(t),6.1375,z)],[.006,.004],'钉',8)
        for z in(1.42,1.98,2.50,3.02,3.56):
            b.box((u(.085),6.141,z),(.17,.007,.072),'不锈',.002);b.tube([(u(-.018),6.152,z-.050),(u(-.018),6.152,z+.050)],.0125,'不锈',12);b.box((u(-.050),6.160,z),(.056,.012,.090),'不锈',.003)
            for t in(.045,.085,.135):b.tube([(u(t),6.143,z+.015),(u(t),6.149,z+.015)],[.009,.007],'钉',6)
            b.tube([(u(-.018),6.152,z+.050),(u(-.018),6.152,z+.057)],[.016,.012],'大梁',10)
        for j,t in enumerate((.60,1.02)):
            x=u(t);b.tube([(x,6.172,1.19),(x,6.172,3.79)],.0135,'不锈',14)
            for z in(1.38,1.95,2.72,3.50):
                b.box((x,6.150,z),(.085,.030,.050),'不锈',.004);b.tube([(x,6.172,z-.026),(x,6.172,z+.026)],.021,'不锈',14)
                for e in(-.031,.031):b.tube([(x+e,6.164,z),(x+e,6.171,z)],[.008,.007],'钉',6)
            for z,w in((1.205,-1),(3.775,1)):b.box((x,6.180,z),(.060,.045,.060),'大梁',.010);b.box((x+.028,6.196,z+.012*w),(.050,.016,.026),'大梁',.005);b.box((x,6.165,z+.055*w),(.12,.030,.035),'不锈',.006)
            hz=2.02+.17*j;dr=-1 if q==0 else 1;dr*=1 if j else 1
            b.tube([(x,6.172,hz-.035),(x,6.172,hz+.035)],.020,'大梁',12);b.tube([(x,6.178,hz),(x+dr*.10,6.192,hz-.004),(x+dr*.34,6.190,hz-.018),(x+dr*.43,6.196,hz-.022)],[.013,.0115,.011,.009],'不锈',8)
            b.box((x+dr*.33,6.158,hz-.018),(.075,.045,.085),'大梁',.005);b.tube([(x+dr*.33,6.182,hz+.03),(x+dr*.33,6.205,hz+.035),(x+dr*.33,6.205,hz-.06),(x+dr*.33,6.182,hz-.055)],.0045,'不锈',7)
            if j:b.box((x+dr*.33,6.208,hz-.090),(.046,.024,.052),'大梁',.006);b.tube([(x+dr*.33-.015,6.208,hz-.066),(x+dr*.33-.014,6.208,hz-.038),(x+dr*.33,6.208,hz-.028),(x+dr*.33+.014,6.208,hz-.038),(x+dr*.33+.015,6.208,hz-.066)],.0042,'不锈',7)
        b.box((c0+.595,6.128,1.258),(1.18,.014,.03),'胶皮',.004)
    for i in range(9):b.box((1.17+.2825*i,6.1362,1.345),(.262,.0012,.050),'反光红' if i%2 else '反光白',.0004)
    for i in range(9):b.box((1.17+.2825*i,6.071,.50),(.262,.0012,.050),'反光白' if i%2 else '反光红',.0004)
    b.box((cx,6.02,.50),(2.36,.10,.10),'大梁',.012)
    for d in(1.75,2.85):b.box((d,6.0,.78),(.09,.09,.50),'大梁',.008)
    for d in(1.55,3.05):b.box((d,6.175,1.02),(.13,.09,.24),'胶皮',.025)
    for d in(1.16,1.31,1.46,3.14,3.29,3.44):b.tube([(d,6.150,1.14),(d,6.162,1.14)],.062,'胶皮',22);b.tube([(d,6.160,1.14),(d,6.168,1.14),(d,6.174,1.14),(d,6.176,1.14)],[.052,.050,.034,.002],'红灯',22)
    for d in(2.14,2.30,2.46,1.08,3.52):b.box((d,6.165,3.88),(.09,.022,.034),'红灯',.007)

    b.box((1.0055,5.86,2.05),(.010,.06,.10),'不锈',.003);b.tube([(1.0050,5.86,2.07),(1.0045,5.87,1.96),(1.0048,5.85,1.86),(1.0045,5.86,1.74)],.0035,'大梁',6)
    out.append(b.obj('尾_'+key,sg,coll,root))

    b=MB();b.box((cx,-6.10,2.55),(2.56,.06,2.86),'墙A' if A else '墙B',.02,霜=.35)
    for d in(1.045,3.555):b.tube([(d,-6.085,1.12),(d,-6.085,3.97)],.045,'铝',18)
    b.box((cx,-6.08,1.21),(2.6,.12,.22),'铝',.01)
    for d in np.arange(1.2,3.5,.1016):b.tube([(d,-6.139,1.27),(d,-6.1425,1.27)],[.006,.004],'钉',7)
    for i in range(4):b.box((1.24+.29*i,-6.1412,1.20),(.27,.0012,.05),'反光红' if i%2 else '反光白',.0004)
    uz0,uz1,yf,yb=1.80,3.90,-6.60,-6.13;ux0,ux1=1.32,3.28;rc=.13;sec=[(ux0,yb)]+[(ux0+rc-rc*math.cos(a),yf+rc-rc*math.sin(a)) for a in np.linspace(0,pi/2,9)]+[(ux1-rc+rc*math.sin(a),yf+rc-rc*math.cos(a)) for a in np.linspace(0,pi/2,9)]+[(ux1,yb)];ZS=[(uz0+.0,.94),(uz0+.02,.985),(uz0+.06,1.)]+[(z,1.) for z in np.linspace(uz0+.2,uz1-.2,14)]+[(uz1-.06,1.),(uz1-.02,.985),(uz1,.94)]
    V=[];n=len(sec)
    for z,k in ZS:V+=[(cx+(d-cx)*k,yb+(y-yb)*k,z) for d,y in sec]
    b.add(V,[[j*n+i,j*n+i+1,(j+1)*n+i+1,(j+1)*n+i] for j in range(len(ZS)-1) for i in range(n-1)]+[list(range(n)),list(range((len(ZS)-1)*n,len(ZS)*n))],'机漆',True,霜=np.repeat([.55 if z<2.0 else .10 for z,_ in ZS],n))
    def louvre(d0,d1,z0,z1,step,tilt,fy=yf):
        """render script"""
        c=(d0+d1)/2;b.box((c,fy-.003,(z0+z1)/2),(d1-d0,.008,z1-z0),'黑铁',.001)
        for d in(d0,d1):b.box((d,fy-.012,(z0+z1)/2),(.026,.034,z1-z0+.026),'黑铁',.006)
        for z in(z0,z1):b.box((c,fy-.012,z),(d1-d0,.034,.026),'黑铁',.006)
        for z in np.arange(z0+step*.8,z1-step*.3,step):b.box((c+0*R.random(),fy-.015,z),(d1-d0-.02,.030,.0035),'黑铁',.0012,rot=(tilt+R.gauss(0,.05),R.gauss(0,.0015),0),霜=.5*(R.random()<.3))
        for d in np.arange(d0+.2,d1-.1,.24):b.box((d,fy-.006,(z0+z1)/2),(.006,.022,z1-z0),'黑铁',.001)
    louvre(1.52,3.08,2.98,3.66,.036,.75);louvre(1.52,2.62,2.06,2.62,.036,.75)
    for d,z0,z1 in((2.30,1.86,2.90),(1.44,1.86,3.76),(3.16,1.86,3.76),(2.76,1.90,2.90)):b.box((d,yf-.0005,(z0+z1)/2),(.006,.004,z1-z0),'胶皮',.0005)
    for z in(2.80,2.90,1.93):b.box((cx,yf-.0005,z),(1.72,.004,.006),'胶皮',.0005)
    for d,z in((1.62,2.72),(2.14,2.72),(2.46,2.72),(2.98,2.72),(2.98,2.05)):b.box((d,yf-.012,z),(.034,.026,.085),'黑铁',.006);b.box((d,yf-.027,z-.01),(.018,.012,.050),'不锈',.003)
    b.box((2.89,yf-.006,2.42),(.21,.016,.29),'黑铁',.008);b.box((2.89,yf-.016,2.46),(.15,.004,.075),'胶皮',.002)
    for i in range(3):b.tube([(2.84+.05*i,yf-.014,2.35),(2.84+.05*i,yf-.021,2.35)],.012,'不锈',10)
    u0,v0,u1,v1=ATLAS['tru'];w=.62;ul,ur=(u0,u1) if sg>0 else (u1,u0);b.grid((cx-w/2,cx+w/2),(3.70,3.70+w*.27),lambda a,z:(a,yf-.0012+0*a,z),'贴花',uv=(ul,v0,ur,v1))
    b.box((ux0-.002,-6.33,2.36),(.004,.27,.50),'黑铁',.001)
    for z in np.arange(2.14,2.60,.034):b.box((ux0-.010,-6.33,z),(.022,.26,.003),'黑铁',.001,rot=(0,.6,0))
    for z in(2.10,2.62):b.box((ux0-.010,-6.33,z),(.022,.30,.022),'黑铁',.004)
    b.box((ux0-.004,-6.33,2.90),(.008,.30,.005),'胶皮',.0005);b.box((ux0-.004,-6.485,2.9),(.006,.005,1.7),'胶皮',.0005)
    b.tube([(1.55,-6.36,3.90),(1.55,-6.36,4.07),(1.55,-6.42,4.13),(1.55,-6.50,4.14)],.028,'大梁',12)
    b.box((1.115,-6.135,1.66),(.10,.05,.15),'黑铁',.01)
    _S.setdefault('lampz',[]).append((sg,1.115,-6.165,1.69));b.tube([(1.115,-6.160,1.69),(1.115,-6.172,1.69),(1.115,-6.178,1.69)],[.022,.020,.002],'状态灯',16)

    b.box((1.86,-6.150,1.36),(.42,.03,.17),'大梁',.005)
    for d,m in((1.72,'蓝管'),(2.00,'红管')):
        b.tube([(d,-6.16,1.37),(d,-6.20,1.37)],.020,'大梁',12);b.tube([(d-.018,-6.215,1.37),(d+.030,-6.215,1.37)],[.036,.030],'大梁',14);b.box((d+.045,-6.215,1.385),(.05,.022,.030),m,.006)
    b.tube([(1.86,-6.16,1.37),(1.86,-6.21,1.37)],.038,'黑铁',16);b.box((1.86,-6.218,1.385),(.082,.010,.080),'不锈',.004,rot=(.35,0,0))
    b.tube([(2.00+.09*math.sin(t*1.5),-6.24-.10*math.sin(t*3.0),1.37-.62*math.sin(t*1.57)-.05*t) for t in np.linspace(0,1.3,16)],.011,'红管',9)

    hose=[(1.50,-6.40,1.81),(1.50,-6.41,1.66),(1.485,-6.36,1.50),(1.47,-6.25,1.38),(1.47,-6.21,1.20),(1.475,-6.22,1.02)];b.tube(hose,.014,'胶皮',10)
    b.tube([(1.60,-6.38,1.81),(1.61,-6.37,1.70),(1.60,-6.28,1.52),(1.60,-6.20,1.30),(1.61,-6.20,1.12)],.010,'胶皮',9)
    for y in(-6.31,-6.45):b.tube([(ux0+.06,y,1.80),(ux0+.06,y,1.77)],.012,'不锈',8)
    out.append(b.obj('头_'+key,sg,coll,root))

    b=MB();ly=-3.62;ld=1.46
    b.box((ld,ly,.79),(.135,.135,.66),'大梁',.008);b.box((ld,ly,.34),(.105,.105,.50),'不锈',.006);b.box((ld,ly,.075),(.29,.25,.018),'大梁',.004);b.box((ld,ly,.115),(.15,.12,.07),'大梁',.010)
    for z in(.50,1.06):b.box((ld,ly,z),(.165,.165,.022),'大梁',.004)
    b.box((ld-.085,ly,.88),(.07,.16,.21),'大梁',.018);b.tube([(ld-.10,ly,.885),(1.13,ly,.885)],.0125,'大梁',10);b.tube([(1.13,ly,.885),(1.115,ly+.02,.885),(1.112,ly+.24,.90),(1.09,ly+.262,.90),(1.055,ly+.265,.90)],.0105,'大梁',9)
    for q in(-1,1):b.tube([(ld,ly,.56),(ld+.10,ly+q*.62,1.05)],.022,'大梁',8)
    b.tube([(ld,ly,.70),(3.14,ly,.70)],.026,'大梁',10);b.tube([(ld,ly,.52),(2.3,ly,1.04)],.018,'大梁',8)
    b.box((3.14,ly,.6),(.13,.13,1.0),'大梁',.008);b.box((3.14,ly,.075),(.27,.24,.018),'大梁',.004)
    for y in(-5.32,-4.42):b.box((1.95,y,.66),(1.35,.045,.045),'大梁',.004);[b.box((d,y,.87),(.04,.04,.42),'大梁',.004) for d in(1.30,2.58)]
    _tyre(b,(1.95,-4.87,.84),R);b.tube([(1.95+.02*math.sin(i*2.2),-4.87+.02*math.cos(i*2.2),.88+.013*i) for i in range(16)],.005,'不锈',6)
    for y in np.arange(-5.9,-2.3,.305):b.box((cx,y,1.055),(2.4,.045,.10),'大梁',.004)
    for d in(1.12,1.75):b.box((d,5.50,.93),(.03,.05,.30),'大梁',.004)
    def flap(a,t):z=.165+t*.70+.012*_fb(a,a*0,.05,95,2)*(t<.02);y=5.505-.055*(1-t)**2-.018*np.sin((a-1.1)*9)*(1-t);return a,y,z
    b.grid(np.linspace(1.115,1.735,26),np.linspace(0,1,24),flap,'胶皮',霜=lambda a,t:.55*_ss(.6,.0,t)*_ss(.42,.6,_fb(a,t,.12,96,3)));b.box((1.425,5.50,.875),(.64,.014,.045),'不锈',.003);b.box((1.425,5.442,.205),(.60,.008,.030),'不锈',.003,rot=(-.13,0,0))
    out.append(b.obj('底_'+key,sg,coll,root))

    b=MB();P=[]
    for y in np.arange(-6.0,6.0,.021):
        k=float(_ss(.42,.68,_fb(y,0.,.45,101+sg,3)));lo=float(_zlow(np.float64(y)))
        if R.random()<k*.95:P.append((1.0125+R.uniform(0,.004),y+R.uniform(-.01,.01),(.354 if -2.4<y<2.7 else lo-.002),R.uniform(.015,.045)+k*.17*R.random()**2.2))
    b.icicles(P,R=R,drop=.12);P=[]
    for y in np.arange(-6.05,6.0,.03):
        k=float(_ss(.50,.74,_fb(y,5.,.7,103+sg,3)))
        if R.random()<k:l=.03+k*.42*R.random()**2.;P.append((1.0085+.004+l*.05,y,3.866,l))
    b.icicles(P,R=R,drop=.7);P=[]
    for y in np.arange(-6.05,-3.0,.028):
        if R.random()<.55:P.append((1.030+R.uniform(0,.02),y,1.106,.02+.10*R.random()**2))
    for d in np.arange(1.40,3.2,.035):
        if R.random()<.8:P.append((d,-6.40+R.uniform(-.12,.12),1.802,.03+.34*R.random()**2.4))
    for d in np.arange(1.03,3.5,.05):
        if R.random()<.7:P.append((d,-6.125,1.10,.03+.22*R.random()**2))
    for d in np.arange(1.03,3.5,.045):
        if R.random()<.6:P.append((d,6.165,3.72,.02+.16*R.random()**2));P.append((d,6.150,1.02,.02+.18*R.random()**2))
    P+=[(1.475,-6.22,1.03,.62),(1.49,-6.215,1.03,.40),(1.46,-6.225,1.04,.30),(1.61,-6.20,1.12,.45),(1.62,-6.20,1.12,.26)];b.icicles(P,R=R,drop=.25)
    b.tube([(1.47,-6.22,0.),(1.47,-6.22,.10),(1.475,-6.22,.20),(1.475,-6.22,.34)],[.13,.085,.035,.004],'冰',12,False)
    b.tube([(1.60,-6.20,0.),(1.60,-6.20,.08),(1.605,-6.20,.17)],[.10,.055,.004],'冰',12,False)
    b.tube([hose[2],hose[3],hose[4],hose[5]],[.018,.024,.030,.024],'冰',10)
    out.append(b.obj('冰_'+key,sg,coll,root))

    b=MB();Ys=_lines(-6.05,6.05,.022);h=.15*_ss(.34,.62,_fb(Ys,Ys*0,.95,111+sg,4))+.03*_fb(Ys,Ys*0,.10,113,3)
    def sn(y,t):
        hh=np.interp(y,Ys,h);a=t*pi*.5;d=1.0015+.012*_fb(y,t,.13,115+sg,3)+.55*(1-np.cos(a))**1.15+.10*(1-_ss(.02,.06,hh));z=3.988+hh*np.sin(a)**.62+.030*(_fb(y*1.,t*.8,.11,117,4)-.5)*np.sin(a)-.02*(1-t);return np.maximum(d,1.001),y,z
    b.grid(Ys,np.linspace(0,1,20),sn,'雪',脏=lambda y,t:.10+.35*(1-t)**3);out.append(b.obj('顶雪_'+key,sg,coll,root))
    _S.setdefault('seg',{})[key]=(Ys,h);return out,sk

def _strip():
    import bmesh
    for key,(sg,inst,cn) in SIDE.items():
        for o in list(D.collections[cn].objects):
            if o.type!='MESH':continue
            q=[Vector(v)[:] for v in o.bound_box];mw=o.matrix_world
            if o.name.startswith('挂车字'):
                c=mw@(sum((Vector(v) for v in o.bound_box),Vector())/8)
                if c.x*sg<-1.2 or c.y>6.1:o.hide_render=o.hide_viewport=True
                continue
            if not o.name.startswith('挂车_'):continue
            o.data=o.data.copy();bm=bmesh.new();bm.from_mesh(o.data);bm.transform(mw);seen=set();kill=[]
            for f in bm.faces:
                c=f.calc_center_median();x=c.x*sg
                if (x<-1.235 and c.y>-6.6) or c.y>6.02 or c.y<-6.085 or (c.z<1.0 and (abs(c.y+3.2)<.22 or (5.48<c.y<5.62) or (c.y>5.85))) or (c.z>3.925 and x<-.72):kill.append(f)
            for v in bm.verts:
                if v in seen:continue
                st=[v];seen.add(v);g=[]
                while st:
                    a=st.pop();g.append(a)
                    for e in a.link_edges:
                        w=e.other_vert(a)
                        if w not in seen:seen.add(w);st.append(w)
                if len(g)<200 and all(-3.4<w.co.y<-2.2 and w.co.z<1.0 for w in g):kill+=[f for w in g for f in w.link_faces]
            bmesh.ops.delete(bm,geom=list(set(kill)),context='FACES');bm.transform(mw.inverted());bm.to_mesh(o.data);bm.free()
    o=D.objects.get('侧裙')
    if o:
        o.data=o.data.copy();bm=bmesh.new();bm.from_mesh(o.data);mw=o.matrix_world
        bmesh.ops.delete(bm,geom=[f for f in bm.faces if abs((mw@f.calc_center_median()).x)<1.12 or (mw@f.calc_center_median()).y<-65.33 or ((mw@f.calc_center_median()).y>-53.95 and abs((mw@f.calc_center_median()).x)<3.45)],context='FACES');bm.to_mesh(o.data);bm.free()

def _ground(cy):
    """render script"""
    src=[o for o in D.objects if o.name.startswith('P_近景路面') and o.type=='MESH' and not o.hide_render] or [o for o in D.objects if o.name.startswith('路面_市场前')]
    nx,ny=60,300;H=np.full((ny,nx),np.nan);x0,x1,y0,y1=-1.8,1.8,cy-8,cy+8
    for o in src:
        n=len(o.data.vertices);a=np.empty(n*3,np.float32);o.data.vertices.foreach_get('co',a);a=a.reshape(-1,3)@np.array(o.matrix_world.to_3x3()).T+np.array(o.matrix_world.translation);k=(a[:,0]>x0)&(a[:,0]<x1)&(a[:,1]>y0)&(a[:,1]<y1)&(a[:,2]>-.06);a=a[k]
        i=((a[:,0]-x0)/(x1-x0)*nx).astype(int).clip(0,nx-1);j=((a[:,1]-y0)/(y1-y0)*ny).astype(int).clip(0,ny-1);q=np.where(np.isnan(H),-9,H);np.maximum.at(q,(j,i),a[:,2]);H=np.where(q>-8,q,np.nan)
    med=np.nanmedian(H) if np.isfinite(H).any() else 0.
    for _ in range(4):
        q=np.isnan(H);r=np.nanmax(np.stack([np.where(np.isnan(s),-9,s) for s in(np.roll(H,1,0),np.roll(H,-1,0),np.roll(H,1,1),np.roll(H,-1,1))]),0);H=np.where(q&(r>-8),r,H)
    H=np.where(np.isnan(H),med,H)
    def h(x,y):x=np.asarray(x,float);y=np.asarray(y,float);return H[((y-y0)/(y1-y0)*ny).astype(int).clip(0,ny-1),((x-x0)/(x1-x0)*nx).astype(int).clip(0,nx-1)]
    return h
def _litter(coll,cy,R):
    h=_ground(cy);out=[];pm=D.materials.get('P_近景路面')
    b=MB()
    for sg in(1,-1):
        def f(a,y):
            k=_ss(.93,1.22,a+.16*(_fb(a,y,.6,130+sg,3)-.5));z=h(sg*np.minimum(a,1.75),y)-.012+k*(.055+.13*_fb(a,y,.8,133+sg,4)**1.5)+.030*(_fb(a,y,.085,135,3)-.5)*k;return a*sg,y,z
        dy=lambda a,y:np.clip(.95-.35*_ss(1.05,1.5,a)+.4*(_fb(a,y,.5,137,3)-.5),0,1);kw=dict(脏=dy)
        if pm:kw.update(雪=lambda a,y:np.clip(1.1-.7*_ss(.6,.4,_fb(a,y,.3,138,3)),0,1),湿=lambda a,y:.45*_fb(a,y,.4,139,2),洼=0.)
        A=np.unique(np.concatenate([np.linspace(.90,1.35,40),np.linspace(1.35,1.9,14)]));YY=_lines(cy-7.2,cy+7.2,.022);n0=b.n;b.grid(A,YY,f,pm or '雪',**kw);b.U[-1]=b.V[-1][:,:2].copy()
    out.append(b.obj('墙根雪',1,coll,None))
    b=MB()
    def plank(x,y,L,w,th,ro,lift=.0,tilt=0.,sn=.02):
        """render script"""
        n=26;c,s=math.cos(ro),math.sin(ro);m=9;V=[];U=[];sd=R.randint(0,200);e0,e1=R.uniform(.02,.12),R.uniform(.02,.12);bz=float(h(x,y))+.004+lift;bow=R.uniform(-.01,.012)
        for sideup in(1,0):
            for j in range(m):
                v=j/(m-1)-.5;je=_fb(np.array([v*9.]),np.array([0.]),1,sd,3,.8)[0];k0=-L/2+e0*je*1.6;k1=L/2-e1*_fb(np.array([v*9.]),np.array([4.]),1,sd,3,.8)[0]*1.6
                for i in range(n):t=i/(n-1);u=k0+(k1-k0)*t;q=v*w;X_,Y_=u*c-q*s,u*s+q*c;edge=.35 if j in(0,m-1) else 1;z=bz+u*math.sin(tilt)+bow*math.cos(u/L*pi)+(th*edge if sideup else 0)-(.006*math.exp(-((v-.12)/.05)**2) if sideup else 0)+.0015*_fb(np.array([u*9]),np.array([v*30]),1,sd,2)[0];V.append((x+X_,y+Y_,z));U.append((u+sd,v*w*1.+sd*.37))
        F=[[k*m*n+j*n+i,k*m*n+j*n+i+1,k*m*n+(j+1)*n+i+1,k*m*n+(j+1)*n+i] for k in(0,1) for j in range(m-1) for i in range(n-1)];o=m*n
        F+=[[j*n+i,j*n+i+1,o+j*n+i+1,o+j*n+i] for j in(0,m-1) for i in range(n-1)]+[[j*n+i,(j+1)*n+i,o+(j+1)*n+i,o+j*n+i] for i in(0,n-1) for j in range(m-1)];b.add(V,F,'烂木',False,U)
        for q in(-.42,.42):
            if R.random()<.6:X_,Y_=q*L*c,q*L*s;b.tube([(x+X_,y+Y_,bz+th*.5),(x+X_+R.uniform(-.004,.004),y+Y_+.003,bz+th+R.uniform(.003,.022))],.0016,'大梁',6)
    px,py=.62,cy-2.3
    for i in range(6):plank(px+R.uniform(-.05,.05),py-.42+i*.17+R.gauss(0,.02),R.uniform(.55,1.0),.092,.015,R.gauss(0,.10),.018*(i%2)+.006,R.gauss(0,.012))
    for q in(-.36,.05,.40):plank(px+q,py,R.uniform(.7,1.02),.070,.022,pi/2+R.gauss(0,.05),0.,R.gauss(0,.01))
    for _ in range(26):plank(R.choice((-1,1))*R.uniform(.05,1.05),cy+R.uniform(-6.3,6.3),R.uniform(.06,.42),R.choice((.09,.09,.05,.03)),R.uniform(.008,.016),R.uniform(0,pi),0,R.gauss(0,.03))
    for _ in range(90):
        x,y=(px+R.gauss(0,.4),py+R.gauss(0,.6)) if R.random()<.6 else (R.uniform(-1,1),cy+R.uniform(-6,6));a=R.uniform(0,pi);l=R.uniform(.015,.09);z=float(h(x,y))+.003;b.tube([(x,y,z),(x+l*math.cos(a),y+l*math.sin(a),z+R.uniform(0,.008))],[.0025,.0008],'烂木',4)
    def cup(x,y,ro,sq):
        """render script"""
        n=30;V=[];z0=float(h(x,y))+.036*sq+.004;c,s=math.cos(ro),math.sin(ro);prof=[(0,.0),(0,.029),(.02,.031),(.045,.034),(.07,.036),(.095,.039),(.108,.040),(.110,.0425),(.107,.043)]
        for t,r in prof:
            for k in range(n):a=2*pi*k/n;q=r*math.cos(a)*(1+.35*(1-sq))*(1+.10*math.sin(a*3+t*40)*(1-sq));w=r*math.sin(a)*sq*(1-.45*math.exp(-((t-.06)/.025)**2))+.004*math.sin(t*150+a*2);V.append((x+(t-.055)*c-q*s,y+(t-.055)*s+q*c,z0+w))
        b.add(V,[[i*n+k,i*n+(k+1)%n,(i+1)*n+(k+1)%n,(i+1)*n+k] for i in range(len(prof)-1) for k in range(n)],'纸杯',True)
    for x,y,ro,sq in((-.42,1.7,.5,.42),(.71,3.9,2.2,.30),(-.80,-1.1,1.1,.55),(.30,-4.6,-.6,.25),(-.66,4.9,2.8,.8)):cup(x,cy+y,ro,sq)
    for x,y in((-.30,1.55),(.86,3.75),(-.62,-3.0)):z=float(h(x,cy+y));P=[(0,.041),(.006,.043),(.010,.040),(.014,.037),(.015,.030),(.011,.028),(.011,.001)];b.tube([(x+.12*q,cy+y+.05*q,z+.003+q) for q,_ in P],[r for _,r in P],'杯盖',26,False)
    for _ in range(64):
        gx,gy=R.choice(((-.75,2.2),(.8,.6),(-.85,-3.7),(.5,5.3),(0,0)));x,y=np.clip(gx+R.gauss(0,.16 if gx else .6),-1.05,1.05),cy+gy+R.gauss(0,.28 if gx else 3);a=R.uniform(0,2*pi);z=float(h(x,y))+.0045;u=np.array((math.cos(a),math.sin(a),R.uniform(-.03,.08)));p=np.array((x,y,z));q=p+u*.021;e=q+u*R.uniform(.004,.016)+np.array((0,0,R.uniform(-.002,.003)));b.tube([p,q],[.0040,.0037],'滤嘴',8);b.tube([q,(q+e)/2,e],[.0039,.0030,.0036],'烟纸',8)
    def sheet(x,y,w,l,ro,m,amp,sd):
        c,s=math.cos(ro),math.sin(ro)
        def f(a,q):n_=_fb(a,q,.12,sd,3);X_=a*w*(1+.03*np.sin(q*30));Y_=q*l*(1+.03*np.sin(a*25));xx=x+X_*c-Y_*s;yy=y+X_*s+Y_*c;return xx,yy,h(xx,yy)+.003+amp*n_+.004*np.abs(np.sin(a*w*9))
        b.grid(np.linspace(-.5,.5,26),np.linspace(-.5,.5,26),f,m)
    sheet(-.55,cy-4.9,.52,.38,.4,'纸板',.022,151);sheet(.72,cy+2.4,.34,.46,1.9,'纸板',.016,152);sheet(-.2,cy+4.3,.16,.17,.8,'烟纸',.014,153);sheet(.45,cy-.5,.15,.13,2.1,'烟纸',.016,154);sheet(-.9,cy+.7,.30,.22,-.3,'纸板',.02,155)
    for _ in range(5):x,y=R.uniform(-.9,.9),cy+R.uniform(-6,6);a=R.uniform(0,6);z=float(h(x,y))+.004;b.tube([(x+.07*math.cos(a+t)*(1+t*.12),y+.05*math.sin(a+t),z+.006*math.sin(t*2)) for t in np.linspace(0,4.4,18)],.0018,'红管' if R.random()<.5 else '电线',5)
    out.append(b.obj('垃圾',1,coll,None))
    b=MB()
    for _ in range(420):
        sd=R.choice((-1,1));x=sd*(R.uniform(.78,1.15) if R.random()<.7 else R.uniform(0,.8));y=cy+R.uniform(-6.8,6.8);r=.006*R.random()**-.55;r=min(r,.05);z=float(h(x,y));V=[]
        for c in _BC:V.append([x+c[0]*r*R.uniform(.35,1.1),y+c[1]*r*R.uniform(.35,1.1),z+r*.25+c[2]*r*R.uniform(.25,.75)])
        F=[[0,1,3,2],[4,6,7,5],[0,4,5,1],[2,3,7,6],[0,2,6,4],[1,5,7,3]];b.add(V,F,'冰' if R.random()<.35 else '雪',False,脏=R.uniform(.2,1.1))
    out.append(b.obj('冰碴',1,coll,None));return out
def _wires(coll,cy,R):
    b=MB()
    for x0,z0,x1,z1,r,sag in((-7.5,8.6,5.6,8.1,.013,.75),(-7.5,8.3,5.6,7.75,.009,.85),(-4.0,7.4,8.2,8.8,.016,.6),(-7.3,7.7,5.6,7.4,.020,1.0)):
        ya,yb=cy+R.uniform(-9,-3),cy+R.uniform(3,9);P=[(x0+(x1-x0)*t,ya+(yb-ya)*t,z0+(z1-z0)*t-sag*4*t*(1-t)) for t in np.linspace(0,1,50)];b.tube(P,r,'电线',7)
        i=0
        while i<48:
            k=R.randint(2,6)
            if R.random()<.55:q=P[i:i+k+1];b.tube([(p[0],p[1],p[2]+r*1.2) for p in q],[r*.4]+[r*R.uniform(.9,1.5) for _ in q[2:]]+[r*.3],'雪',7,脏=.1) if len(q)>2 else None
            i+=k
    P=[(-.9+.05*math.sin(t*9),cy+1.5+5.*t,6.5+1.2*t-1.4*t*(1-t)) for t in np.linspace(0,1,30)];b.tube(P,.006,'电线',6)
    return [b.obj('电线',1,coll,None)]

class S:
    def __init__(s,g,o):s.g=g;s.o=o
    def _(a,b,op,r=0):
        if r:a,b=b,a
        return a.g.m(op,a,b) if isinstance(a,S) else b.g.m(op,a,b)
    def __add__(a,b):return a._(b,'ADD')
    def __radd__(a,b):return a._(b,'ADD')
    def __sub__(a,b):return a._(b,'SUBTRACT')
    def __rsub__(a,b):return a._(b,'SUBTRACT',1)
    def __mul__(a,b):return a._(b,'MULTIPLY')
    def __rmul__(a,b):return a._(b,'MULTIPLY')
    def __truediv__(a,b):return a._(b,'DIVIDE')
class GN:
    def __init__(s,name):
        s.t=D.node_groups.new(name,'GeometryNodeTree');s.t.interface.new_socket('Geometry',in_out='INPUT',socket_type='NodeSocketGeometry');s.t.interface.new_socket('Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry');s.i=s.t.nodes.new('NodeGroupInput');s.o=s.t.nodes.new('NodeGroupOutput')
    def put(s,k,v):
        if isinstance(v,S):s.t.links.new(v.o,k)
        elif k.type=='VECTOR' and not hasattr(v,'__len__'):k.default_value=(v,)*3
        else:k.default_value=v
    def node(s,kind,ins=(),out=0,**kw):
        n=s.t.nodes.new(kind)
        for k,v in kw.items():setattr(n,k,v)
        I=[i for i in n.inputs if i.enabled]
        for k,v in dict(ins).items():s.put(I[k] if isinstance(k,int) else next(i for i in I if i.name==k),v)
        O=[o for o in n.outputs if o.enabled];return S(s,O[out])
    def m(s,op,*a):
        n=s.t.nodes.new('ShaderNodeMath');n.operation=op
        for i,v in enumerate(a):s.put(n.inputs[i],v)
        return S(s,n.outputs[0])
    def at(s,name,typ='FLOAT'):return s.node('GeometryNodeInputNamedAttribute',{'Name':name},data_type=typ)
    def frame(s):return s.node('GeometryNodeInputSceneTime',out=1)
    def vec(s,x,y,z):return s.node('ShaderNodeCombineXYZ',{0:x,1:y,2:z})
    def clamp(s,v):return s.m('MINIMUM',s.m('MAXIMUM',v,0.),1.)
    def mod(s,o,name):m=o.modifiers.new(name,'NODES');m.node_group=s.t;return m
def _scrape_gn(o,sg):
    """render script"""
    g=GN('缝_刮_'+o.name);f=g.frame();d=f-g.at('scr_t');on=g.clamp(d/2.5);on=on*on*(3-2*on);a=g.at('scr_a')*on
    st=g.node('GeometryNodeStoreNamedAttribute',{'Geometry':S(g,g.i.outputs[0]),'Name':'scr','Value':a},data_type='FLOAT',domain='POINT')
    sp=g.node('GeometryNodeSetPosition',{'Geometry':st,'Offset':g.vec(g.at('scr_d')*g.clamp(d/4.)*sg,0.,0.)});g.t.links.new(sp.o,g.o.inputs[0]);g.mod(o,'刮')
def _drop_gn(o):
    """render script"""
    g=GN('缝_掉冰_'+o.name);v=g.t.nodes.new('ShaderNodeValue');v.name='F0';v.outputs[0].default_value=1e6;dr=g.at('drp');t=(g.frame()-S(g,v.outputs[0])-dr)/30.;t=g.m('MAXIMUM',t,0.)*g.m('GREATER_THAN',dr,.5);z=t*t*-4.9
    gone=g.m('GREATER_THAN',t,g.at('drt'));sp=g.node('GeometryNodeSetPosition',{'Geometry':S(g,g.i.outputs[0]),'Offset':g.vec(0.,0.,z-gone*30.)});g.t.links.new(sp.o,g.o.inputs[0]);g.mod(o,'掉');return v

def apply(ground=True,wires=True,status=True):
    """render script"""
    if _S.get('done'):return _S['out']
    bpy.context.view_layer.update();c=D.collections.new('缝近景');bpy.context.scene.collection.children.link(c);_strip();out={};_S.update(root={},skirt={},ice={},coll=c)
    for key,(sg,inst,_) in SIDE.items():
        i=D.objects[inst];r=D.objects.new('缝_根_'+key,None);c.objects.link(r);r.location=(0,i.location.y,i.location.z);r.empty_display_size=.2;R=random.Random(1500+sg);out[key],sk=_side(key,c,r,R);_S['root'][key]=r;_S['skirt'][key]=sk
        me=sk.data;n=len(me.vertices)
        for a,v in(('scr_t',1e6),('scr_a',0.),('scr_d',0.)):me.attributes.new(a,'FLOAT','POINT').data.foreach_set('value',np.full(n,v,np.float32))
        _scrape_gn(sk,sg);ice=next(o for o in out[key] if '缝_冰' in o.name);me=ice.data;n=len(me.vertices);co=np.empty(n*3,np.float32);me.vertices.foreach_get('co',co);me.attributes.new('drt','FLOAT','POINT').data.foreach_set('value',np.sqrt(np.maximum(co[2::3]-.03,.0)/4.9).astype(np.float32));_S['ice'][key]=_drop_gn(ice)
    if status:
        for sg,d,y,z in _S['lampz']:
            l=D.lights.new('缝_状态灯','POINT');l.energy=.12;l.color=(1,.36,.04);l.shadow_soft_size=.02;o=D.objects.new('缝_状态灯',l);c.objects.link(o);o.parent=_S['root']['L' if sg>0 else 'R'];o.location=(sg*d,y-.03,z)
    else:_mats()['状态灯'].node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value=0
    cy=D.objects['冷藏车_左'].location.y;R=random.Random(77)
    out['地']=_litter(c,cy,R) if ground else [];out['线']=_wires(c,cy,R) if wires else [];_S['done']=1;_S['out']=out;return out
def scrape(side,y0,y1,frame0,frame1,z=(.72,1.05),depth=.016,strength=1.,seed=None):
    """render script"""
    for key in side:
        sg=SIDE[key][0];o=_S['skirt'][key];me=o.data;n=len(me.vertices);co=np.empty(n*3,np.float32);me.vertices.foreach_get('co',co);co=co.reshape(-1,3);y=co[:,1]+_S['root'][key].location.y;h=co[:,2]+_S['root'][key].location.z
        g=lambda a:(lambda v:(me.attributes[a].data.foreach_get('value',v),v)[1])(np.empty(n,np.float32));T,A,Dp=g('scr_t'),g('scr_a'),g('scr_d');sd=seed if seed is not None else 200+sg*3+int(frame0)
        a,b=min(y0,y1),max(y0,y1);t=frame0+(y-y0)/((y1-y0) or 1e-6)*(frame1-frame0);zc=(z[0]+z[1])/2+.05*(_fb(y,y*0,1.3,sd,2)-.5)*2;hw=(z[1]-z[0])/2*(.70+.6*_fb(y,y*0+5,.7,sd+1,3))
        band=1-_ss(.55,1.,np.abs(h-zc)/hw);ends=_ss(a-.05,a+.25,y)*(1-_ss(b-.25,b+.05,y));k=band*ends*(.40+.60*_ss(.30,.62,_fb(y,h*.4,.8,sd+2,3)))*strength;hit=k>.01
        T=np.where(hit,np.minimum(T,t),T);A=np.maximum(A,k);wave=.25+.75*_fb(y,h*.5,.34,sd+4,3)**1.4;Dp=np.maximum(Dp,k*depth*wave)
        for q,v in(('scr_t',T),('scr_a',A),('scr_d',Dp)):me.attributes[q].data.foreach_set('value',v.astype(np.float32))
        me.update()
def _landing(f,car):
    """render script"""
    xs=np.linspace(-1.,1.,11);cy=D.objects['冷藏车_左'].location.y;ys=np.linspace(cy-7.5,cy+7.5,76);H=np.full((76,11),.03)
    if car:
        Sc=bpy.context.scene;f0=Sc.frame_current;Sc.frame_set(int(f)+8);dg=bpy.context.evaluated_depsgraph_get();ok=set(o.name for o in [car]+list(car.children_recursive))
        for j,y in enumerate(ys):
            for i,x in enumerate(xs):
                p=Vector((x*.97,y,3.4))
                for _ in range(6):
                    r=Sc.ray_cast(dg,p,Vector((0,0,-1)))
                    if not r[0]:break
                    if r[4].name in ok:H[j,i]=max(H[j,i],r[1].z);break
                    p=r[1]-Vector((0,0,.002))
        Sc.frame_set(f0)
    return lambda x,y:H[np.clip(np.round((np.asarray(y)-ys[0])/(ys[1]-ys[0])).astype(int),0,75),np.clip(np.round((np.asarray(x)+1)/.2).astype(int),0,10)]
def shake(frame,amount=1.,sides='LR',car=None,also=(),snow=1.):
    """render script"""
    F=int(frame);A=float(amount);out=[]
    for key in sides:
        sg,inst,_=SIDE[key];obs=[D.objects[inst],_S['root'][key]]+[o for o in also if (o.matrix_world.translation.x>0)==(sg>0)]
        for o in obs:
            base=o.delta_location.copy();rb=o.delta_rotation_euler.copy();px=o.location.x if not o.name.startswith('缝_根') else 0.;cx=sg*2.30-px
            for f in range(F-1,F+58):
                t=(f-F+.5)/30 if f>=F else 0.;fin=max(0.,1-t/1.88);e=math.exp(-t/.42)*min(1,fin*4);ph=0. if key=='L' else .35
                w=A*rad(.95)*e*math.sin(2*pi*1.75*t+ph*min(1,t*6));dx=A*.020*math.exp(-t/.5)*min(1,t*14)*min(1,fin*4)+abs(w)*1.4;dz=-A*(.030*math.exp(-t/.30)*abs(math.sin(2*pi*2.3*t))+.007*(1-math.exp(-t/.12)))
                if f<F:w=dx=dz=0.
                th=w*sg;o.delta_rotation_euler=(rb.x+A*rad(.12)*e*math.sin(2*pi*2.9*t)*(f>=F),rb.y+th,rb.z);o.delta_location=(base.x+sg*dx+cx*(1-math.cos(th)),base.y+A*-.012*e*math.sin(2*pi*2.1*t)*(f>=F),base.z+dz+cx*math.sin(th))
                o.keyframe_insert('delta_location',frame=f);o.keyframe_insert('delta_rotation_euler',frame=f)
        if _S['ice'][key].outputs[0].default_value>F:_S['ice'][key].outputs[0].default_value=F

    if snow<=0:return out
    rs=np.random.RandomState(F+9);land=_landing(F,car);V=[];FC=[];at={k:[] for k in('p0','vel','ax','t0','vt','tl')};n0=0;q=float(min(1.6,A)*snow)
    ic=np.array(_BC,float)*.62;ics=[[0,1,3,2],[4,6,7,5],[0,4,5,1],[2,3,7,6],[0,2,6,4],[1,5,7,3]]
    import bmesh
    bm=bmesh.new();bmesh.ops.create_icosphere(bm,subdivisions=2,radius=1);iv=np.array([v.co[:] for v in bm.verts]);iF=[[v.index for v in f.verts] for f in bm.faces];bm.free();tet=np.array([(1,1,1),(-1,-1,1),(-1,1,-1),(1,-1,-1)],float)*.6;tF=[[0,1,2],[0,3,1],[0,2,3],[1,3,2]]
    for key in sides:
        sg=SIDE[key][0];Ys,h=_S['seg'][key];w=h/h.sum();yb=_S['root'][key].location.y;clump=rs.choice(Ys,int(16*q)+1,p=w)
        for kind,n in(('大',int(34*q)),('中',int(330*q)),('粉',int(3600*q))):
            for i in range(n):
                y=(clump[rs.randint(len(clump))]+rs.normal(0,.16 if kind!='粉' else .30)) if rs.rand()<.78 else rs.choice(Ys,p=w);y=float(np.clip(y,-6,6));r={'大':rs.uniform(.022,.060),'中':.0035+.018*rs.rand()**2.4,'粉':.0010+.0022*rs.rand()**2}[kind]
                x=float(1.-r-.005-abs(rs.normal(0,.03)));z=3.95+rs.uniform(-.02,.10);tdelay=float(abs(rs.normal(0,.10))+(rs.exponential(.35) if rs.rand()<.4 else 0)+(rs.exponential(.5) if kind=='粉' else 0));vt={'大':rs.uniform(14,22),'中':4.+rs.rand()*5+r*200,'粉':rs.uniform(.8,3.)}[kind];vx=-sg*rs.uniform(.1,.75)*(1.3 if kind=='粉' else 1);vy=rs.normal(0,.22);k=1.2 if kind=='粉' else .35
                p=np.array([sg*x,y+yb,z]);xe=p[0]+vx/k*(1-math.exp(-k*1.0));zl=float(land(xe,p[1]+vy*.6))+r*.45;H=z-zl;tl=vt/9.8*math.acosh(math.exp(min(60.,9.8*H/vt**2)))
                if kind=='粉':U,G_=tet*r,tF
                else:
                    U=iv.copy()
                    for _ in range(5):nn=rs.normal(size=3);nn/=np.linalg.norm(nn);dd=U@nn;U=U-np.outer(np.maximum(dd-rs.uniform(.35,.8),0),nn)
                    U=U*r*rs.uniform(.6,1.25,3);G_=iF
                V.append(U+p);FC+=[[a+n0 for a in f] for f in G_];m=len(U);n0+=m;ax=rs.normal(size=3);ax/=np.linalg.norm(ax);ax*=rs.uniform(1,9)
                for a,v in(('p0',p),('vel',np.array([vx,vy,k])),('ax',ax)):at[a].append(np.broadcast_to(v,(m,3)))
                for a,v in(('t0',tdelay),('vt',vt),('tl',tl)):at[a].append(np.full(m,v))
    if not V:return out
    me=D.meshes.new('缝_落雪');me.from_pydata(np.concatenate(V).tolist(),[],FC)
    for a in('p0','vel','ax'):me.attributes.new(a,'FLOAT_VECTOR','POINT').data.foreach_set('vector',np.concatenate(at[a]).astype(np.float32).ravel())
    for a in('t0','vt','tl'):me.attributes.new(a,'FLOAT','POINT').data.foreach_set('value',np.concatenate(at[a]).astype(np.float32))
    me.materials.append(_mats()['雪']);o=D.objects.new('缝_落雪',me);_S['coll'].objects.link(o)
    g=GN('缝_落雪');raw=(g.frame()-float(F))/30.-g.at('t0');t=g.m('MINIMUM',g.m('MAXIMUM',raw,0.),g.at('tl'));vt=g.at('vt');dz=vt*vt/9.8*g.m('LOGARITHM',g.m('COSH',t*9.8/vt),math.e)
    ve=g.at('vel','FLOAT_VECTOR');sp=g.t.nodes.new('ShaderNodeSeparateXYZ');g.put(sp.inputs[0],ve);vx,vy,k=[S(g,q) for q in sp.outputs];s=(1.-g.m('EXPONENT',k*t*-1.))/k
    pos=g.node('GeometryNodeInputPosition');p0=g.at('p0','FLOAT_VECTOR');ax=g.at('ax','FLOAT_VECTOR');vm=lambda op,*a:g.node('ShaderNodeVectorMath',dict(enumerate(a)),operation=op)
    loc=vm('SUBTRACT',pos,p0);rot=g.node('ShaderNodeVectorRotate',{'Vector':loc,'Axis':ax,'Angle':S(g,vm('LENGTH',ax).o)*t},rotation_type='AXIS_ANGLE')
    on=g.m('GREATER_THAN',raw,0.);sc=g.node('ShaderNodeCombineXYZ',{0:on,1:on,2:on});new=vm('ADD',vm('ADD',p0,vm('MULTIPLY',rot,sc)),g.vec(vx*s,vy*s,dz*-1.));sp2=g.node('GeometryNodeSetPosition',{'Geometry':S(g,g.i.outputs[0]),'Position':new});g.t.links.new(sp2.o,g.o.inputs[0]);g.mod(o,'落')
    o.hide_render=o.hide_viewport=True
    for f,v in((0,True),(F-1,True),(F,False)):o.hide_render=o.hide_viewport=v;o.keyframe_insert('hide_render',frame=f);o.keyframe_insert('hide_viewport',frame=f)
    out.append(o);return out
def width(report=False,frame=None):
    """render script"""
    if frame is not None:bpy.context.scene.frame_set(frame)
    bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get();mn={1:(9,''),-1:(9,'')};rows={}
    def feed(name,co):
        for sg in(1,-1):
            q=co[(co[:,0]*sg>0)&(co[:,1]>-68)&(co[:,1]<-52)&(co[:,2]>-.5)]
            if len(q):
                v=float((q[:,0]*sg).min());rows[(name,sg)]=v
                if v<mn[sg][0]:mn[sg]=(v,name)
    def verts(o,mw):
        e=o.evaluated_get(dg);me=e.data;a=np.empty(len(me.vertices)*3,np.float32);me.vertices.foreach_get('co',a);M=np.array(mw);return a.reshape(-1,3)@M[:3,:3].T+M[:3,3]
    for key,(sg,inst,cn) in SIDE.items():
        for o in _S['out'][key]:feed(o.name,verts(o,o.matrix_world))
        for o in D.collections[cn].objects:
            if o.type=='MESH' and not o.hide_render:
                a=verts(o,D.objects[inst].matrix_world@o.matrix_world);u=np.zeros(len(a),bool);me=o.data;i=np.empty(len(me.loops),np.int32);me.loops.foreach_get('vertex_index',i);u[i]=True;feed(o.name,a[u])
    s=D.objects.get('侧裙')
    if s and not s.hide_render:feed('侧裙',verts(s,s.matrix_world))
    w=mn[1][0]+mn[-1][0]
    if report:
        for k,v in sorted(rows.items(),key=lambda q:q[1]):print('%-22s %+d  %.4f'%(k[0],k[1],v))
        print('净宽 %.4f 米　最近：右墙(+X) %s　左墙(-X) %s'%(w,mn[1],mn[-1]))
    return w
