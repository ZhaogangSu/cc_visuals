"""render script"""
from h19 import *
from h19 import _cr
import numpy as np
nz3=lambda x,y,z=0.: noise.noise(Vector((x,y,z)))
sm=lambda a,b,x:(lambda t:t*t*(3-2*t))(min(1,max(0,(x-a)/(b-a))))
def hide(o,kv):
    for f,v in kv: o.hide_render=v; o.keyframe_insert('hide_render',frame=f)
def const(o,path):
    for fc in fcurves(o):
        if fc.data_path==path:
            for k in fc.keyframe_points:k.interpolation='CONSTANT'
def skey(k,kv):
    for f,v in kv:k.value=v;k.keyframe_insert('value',frame=f)
def nodes(name):
    m=bpy.data.materials.new(name);m.use_nodes=True;nt=m.node_tree;return m,nt,nt.nodes,nt.links
def at(d,n,dom,vals):a=d.attributes.get(n) or d.attributes.new(n,'FLOAT',dom);a.data.foreach_set('value',np.array(vals,np.float32))
def beads(name,pts,mt,squash=.75,sub=2):
    import bmesh;bm=bmesh.new();bmesh.ops.create_icosphere(bm,subdivisions=sub,radius=1);bv=np.array([v.co[:] for v in bm.verts]);bf=np.array([[v.index for v in f.verts] for f in bm.faces]);bm.free();V=[];F=[]
    for p,n,r in pts:
        q=np.array(n.to_track_quat('Z','Y').to_matrix());F.append(bf+len(V)*len(bv));V.append((bv*np.array([r,r,r*squash]))@q.T+np.array(p+n*r*.5))
    return mesh(name,np.concatenate(V).tolist(),np.concatenate(F).tolist(),mt,smooth=True)
def group(name,before):
    """render script"""
    c=bpy.data.collections.new(name);bpy.context.scene.collection.children.link(c)
    for o in list(bpy.context.scene.collection.objects):
        if o not in before:bpy.context.scene.collection.objects.unlink(o);c.objects.link(o)
    return c

def planks(x0,y0,z0,rot,L_=.87,n=5,w=.0815,th=.013):
    """render script"""
    m,nt,N,L=nodes('箱盖木板_LOOK');b=N['Principled BSDF'];I=b.inputs;tc=N.new('ShaderNodeTexCoord');at_=N.new('ShaderNodeAttribute');at_.attribute_name='nail';oi=N.new('ShaderNodeObjectInfo')
    def M(op,a,b_=None,c=None):
        q=N.new('ShaderNodeMath');q.operation=op
        for k,v in enumerate((a,b_,c)):
            if v is None:continue
            if hasattr(v,'links'):L.new(v,q.inputs[k])
            else:q.inputs[k].default_value=v
        return q.outputs[0]
    off=N.new('ShaderNodeVectorMath');off.operation='MULTIPLY_ADD';L.new(oi.outputs['Random'],off.inputs[0]);off.inputs[1].default_value=(3,7,5);L.new(tc.outputs['Object'],off.inputs[2])
    def NZ(sc,st,det=6.,dist=0.):
        mp=N.new('ShaderNodeMapping');mp.inputs['Scale'].default_value=st;L.new(off.outputs[0],mp.inputs[0]);q=N.new('ShaderNodeTexNoise');q.inputs['Scale'].default_value=sc;q.inputs['Detail'].default_value=det;q.inputs['Distortion'].default_value=dist;L.new(mp.outputs[0],q.inputs['Vector']);return q.outputs[0]
    def MR(x,a,b_,c=0.,d=1.):
        q=N.new('ShaderNodeMapRange');q.interpolation_type='SMOOTHSTEP';L.new(x,q.inputs[0])
        for k,v in enumerate((a,b_,c,d)):q.inputs[k+1].default_value=v
        return q.outputs[0]
    def MX(f,a,b_):
        q=N.new('ShaderNodeMix');q.data_type='RGBA';L.new(f,q.inputs[0])
        for k,v in((6,a),(7,b_)):
            if hasattr(v,'links'):L.new(v,q.inputs[k])
            else:q.inputs[k].default_value=(*v,1)
        return q.outputs[2]
    grain=NZ(95,(1,.045,1),8.,.6);fib=NZ(620,(1,.03,1),4.);broad=NZ(9,(1,.35,1),4.,.4);wet=MR(NZ(11,(1,.6,1),5.,.8),.44,.56);pore=NZ(1500,(1,.12,1),2.)
    c=MX(MR(grain,.36,.66),(.150,.108,.070),(.052,.034,.021));c=MX(MR(broad,.35,.7,0,.55),c,(.105,.098,.088));c=MX(M('MULTIPLY',MR(fib,.45,.75),.45),c,(.030,.021,.014));c=MX(M('MULTIPLY',wet,.62),c,(.020,.013,.009));c=MX(M('MULTIPLY',at_.outputs['Fac'],MR(grain,.3,.6,.55,1.)),c,(.045,.014,.006));L.new(c,I['Base Color'])
    L.new(M('MAXIMUM',M('ADD',M('MULTIPLY_ADD',wet,-.50,.74),M('MULTIPLY',M('SUBTRACT',fib,.5),.25)),.12),I['Roughness'])
    bp=N.new('ShaderNodeBump');bp.inputs['Strength'].default_value=.8;bp.inputs['Distance'].default_value=.0009;L.new(M('MULTIPLY',M('ADD',M('MULTIPLY',grain,-1.),M('ADD',M('MULTIPLY',fib,-.45),M('MULTIPLY',pore,-.15))),M('MULTIPLY_ADD',wet,-.45,1.)),bp.inputs['Height']);L.new(bp.outputs[0],I['Normal'])
    NL=mat('锈钉_LOOK',(.060,.026,.014),.55,metal=.6,bump=.4,scale=900);r=random.Random(88);out=[];R_=Euler((0,0,rot)).to_matrix();nu,nv=26,260
    for k in range(n):
        ww=w*r.uniform(.95,1.02);LL=L_*r.uniform(.985,1.01);tw=r.uniform(-.0016,.0016);cup=r.uniform(-.0016,.0024);V=[];A=[];nl=[(sx*ww*.27+r.uniform(-.004,.004),sy*(LL/2-.022)+r.uniform(-.004,.004)) for sx in(-1,1) for sy in(-1,1)];chip=[(r.choice((-1,1)),r.uniform(-.45,.45)*LL,r.uniform(.006,.022),r.uniform(.0012,.0035)) for _ in range(5)]
        for j in range(nv+1):
            for i in range(nu+1):
                u=i/nu*2-1;x=u*ww/2;y=(j/nv-.5)*LL;e=max(0,abs(u)-.93)/.07;ey=max(0,abs(y)-(LL/2-.0025))/.0025;z=th+cup*(1-u*u)+tw*u*y/LL*2-.0016*(e*e+ey*ey)+.00035*nz3(x*90,y*6,k*3.)
                for sd,cy_,cl,cd in chip:
                    if sd*u>.8:q=math.exp(-((y-cy_)/cl)**2);x-=sd*cd*q*(abs(u)-.8)/.2;z-=.7*cd*q*(abs(u)-.8)/.2
                y+=.0012*nz3(x*160,k,9.)*(1 if j in(0,nv) else 0);V.append((x,y,z));A.append(max(math.exp(-(((x-a)/.0065)**2+((y-b_)/.016)**2)) for a,b_ in nl))
        F=[(j*(nu+1)+i,j*(nu+1)+i+1,(j+1)*(nu+1)+i+1,(j+1)*(nu+1)+i) for j in range(nv) for i in range(nu)];rim=[i for i in range(nu+1)]+[j*(nu+1)+nu for j in range(1,nv+1)]+[nv*(nu+1)+i for i in range(nu-1,-1,-1)]+[j*(nu+1) for j in range(nv-1,0,-1)];b0=len(V);V+=[(V[i][0],V[i][1],0.) for i in rim];A+=[0]*len(rim);q=len(rim);F+=[(rim[i],b0+i,b0+(i+1)%q,rim[(i+1)%q]) for i in range(q)]
        o=mesh('箱盖木板',V,F,m,smooth=True);at(o.data,'nail','POINT',A);o.location=Vector((x0,y0,z0))+R_@Vector(((k-(n-1)/2)*w,0,0));o.rotation_euler=(0,0,rot+r.uniform(-.004,.004));out.append(o)
        for a,b_ in nl:t=lathe('箱盖钉头',[(0,.0011),(.0022,.0010),(.0029,.0005),(.0031,-.0006)],NL,n=18);t.parent=o;t.location=(a,b_,th+cup*.7+.0001)
    return out

def coat(XC,CUT):
    RND=random.Random(1905);B0=set(bpy.data.objects);COL=bpy.context.scene.collection

    m,nt,N,L=nodes('羊毛_LOOK');b=N['Principled BSDF'];I=b.inputs
    def M(op,a,b_=None,c=None,clamp=False):
        n=N.new('ShaderNodeMath');n.operation=op;n.use_clamp=clamp
        for k,v in enumerate((a,b_,c)):
            if v is None:continue
            if hasattr(v,'links'):L.new(v,n.inputs[k])
            else:n.inputs[k].default_value=v
        return n.outputs[0]
    def MR(x,a,b_,c=0.,d=1.):
        n=N.new('ShaderNodeMapRange');n.interpolation_type='SMOOTHSTEP';L.new(x,n.inputs[0])
        for k,v in enumerate((a,b_,c,d)):n.inputs[k+1].default_value=v
        return n.outputs[0]
    def MX(f,a,b_):
        n=N.new('ShaderNodeMix');n.data_type='RGBA';L.new(f,n.inputs[0])
        for k,v in((6,a),(7,b_)):
            if hasattr(v,'links'):L.new(v,n.inputs[k])
            else:n.inputs[k].default_value=(*v,1)
        return n.outputs[2]
    AG=N.new('ShaderNodeValue');AG.name=AG.label='AGE';AGE=AG.outputs[0];ed=N.new('ShaderNodeAttribute');ed.attribute_name='edge';ED=ed.outputs['Fac']
    tc=N.new('ShaderNodeTexCoord');OBJ=tc.outputs['Object']
    def NZ(sc,det=4.,vec=None):
        n=N.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value=sc;n.inputs['Detail'].default_value=det;L.new(vec or OBJ,n.inputs['Vector']);return n.outputs[0]
    wv=N.new('ShaderNodeTexWave');wv.bands_direction='DIAGONAL';wv.inputs['Scale'].default_value=170;wv.inputs['Distortion'].default_value=2.5;wv.inputs['Detail'].default_value=3;L.new(OBJ,wv.inputs['Vector'])
    big=NZ(24,5.);mid=NZ(150,5.);fine=NZ(900,4.);rub=M('MULTIPLY',AGE,M('MULTIPLY',MR(ED,.05,.75),MR(big,.32,.62,.35,1.)),clamp=True)
    col=MX(fine,(.0085,.0082,.0095),(.0165,.0155,.0170));col=MX(M('MULTIPLY',AGE,MR(big,.35,.70,.25,.80)),col,(.0265,.0225,.0200));col=MX(M('MULTIPLY',rub,.75),col,(.060,.050,.043));L.new(col,I['Base Color'])
    L.new(M('SUBTRACT',.96,M('MULTIPLY',rub,.34)),I['Roughness']);L.new(M('SUBTRACT',.62,M('MULTIPLY',rub,.35)),I['Sheen Weight']);I['Sheen Roughness'].default_value=.42;I['Sheen Tint'].default_value=(.60,.60,.62,1);I['Specular IOR Level'].default_value=.25
    ht=M('ADD',M('MULTIPLY',wv.outputs[1],M('MULTIPLY_ADD',rub,.9,.30)),M('ADD',M('MULTIPLY',mid,.8),M('MULTIPLY',fine,.55)))
    bp=N.new('ShaderNodeBump');bp.inputs['Strength'].default_value=.65;bp.inputs['Distance'].default_value=.0011;L.new(ht,bp.inputs['Height']);L.new(bp.outputs[0],I['Normal']);WOOL=m
    SILK=mat('衬里缎子',(.030,.0045,.008),.27,coat=.2,bump=.08,scale=30);HORN=mat('牛角扣',(.022,.013,.009),.22,coat=.6,bump=.1,scale=120);THR=mat('扣线',(.03,.03,.033),.8)
    PTH=[(-.62,(6.88,.893)),(-.30,(7.17,.893)),(-.20,(7.275,.900)),(-.12,(7.345,.940)),(-.05,(7.405,1.000)),(0,(7.443,1.031)),(.045,(7.476,1.012)),(.09,(7.487,.970)),(.20,(7.489,.862)),(.60,(7.470,.462)),(.70,(7.465,.362)),(.84,(7.462,.222))]
    PTH=[(a,Vector((*p,0))) for a,p in PTH]
    def base(X,s):
        w=sm(.16,.66,s);s=s+.085-.17*X;q=_cr(PTH,s);l=max(0,-X-.150);r=max(0,X-.215);k=1 if s>-.1 else max(0,1+(s+.1)*4)
        z=q.y-(1.25*l*sm(0,.045,l)+1.6*r*r+.007*math.sin(math.pi*sm(-.12,.24,X)))*k;x=(X+.55*l)*(1-.33*w)-.045*w
        y=q.x+w*(.030*math.sin(X*27+.6+1.1*nz3(X*4,s*2)+.8*w)+.012*math.sin(X*61+2+1.5*w)+.020*nz3(X*7,s*5,3))+.0045*nz3(X*20,s*14,6)*sm(.0,.08,s)+.010*sm(.05,.3,w)
        if s<-.08:z+=.006*nz3(X*9,s*9,5)
        return Vector((XC-x+.014*w*nz3(s*6,1.1),y,z))
    def nb(X,s,e=.003):
        n=(base(X+e,s)-base(X-e,s)).cross(base(X,s+e)-base(X,s-e)).normalized();return n if n.y+n.z>0 else -n
    def bez(P_,t):
        P_=[Vector(p) for p in P_]
        return _cr([(i/(len(P_)-1),Vector((p.x,p.y,0))) for i,p in enumerate(P_)],t)
    def piece(name,A_,B_,off,nu=40,nv=90,th=.0036,mt=None,lin=False,swap=False):
        """render script"""
        def f(a,b):
            p,q=bez(A_,b),bez(B_,b);x=p.lerp(q,a);return base(x.x,x.y)+nb(x.x,x.y)*off(a,b)
        V=[f(i/nu,j/nv) for j in range(nv+1) for i in range(nu+1)];F=[(j*(nu+1)+i,j*(nu+1)+i+1,(j+1)*(nu+1)+i+1,(j+1)*(nu+1)+i) for j in range(nv) for i in range(nu)]
        o=mesh(name,V,F,mt or WOOL,smooth=True);o.data.materials.append(SILK);md=o.modifiers.new('厚','SOLIDIFY');md.thickness=th;md.offset=0;bv=o.modifiers.new('边','BEVEL');bv.width=.0013;bv.segments=3;bv.limit_method='ANGLE';bv.angle_limit=1;at(o.data,'edge','POINT',[max(sm(.90,1.,i/nu) if name[:2] in('驳领','翻领') else 0,sm(.93,1.,j/nv) if name[:2]=='驳领' else 0,1-sm(0,.05,i/nu) if name=='门襟' else 0) for j in range(nv+1) for i in range(nu+1)]);PC[name]=f;return o
    PC={}
    piece('衣身前片',[(-.265,s) for s in(-.55,-.2,.1,.4,.62)],[(.265,s) for s in(-.55,-.2,.1,.4,.62)],lambda a,b:0,110,170)
    piece('衬里V',[(-.050,-.13),(-.058,-.03),(-.036,.14),(-.004,.325)],[(.050,-.13),(.058,-.03),(.036,.14),(.004,.325)],lambda a,b:.0032-.0008*math.sin(a*math.pi),30,70,.001,SILK)
    roll=lambda a,h,e:h*(math.sin(math.pi*min(1,a*2.2+.18)*.5) if a<.4 else 1)*(1-.35*sm(.5,1,a))+e*(1-sm(0,.22,a))*.5
    for m_,nm in((1,'右'),(-1,'左')):
        k=lambda P_,m_=m_:[(m_*x,s) for x,s in P_]; hi=.0025 if m_>0 else 0
        piece('驳领'+nm,k([(.060,.012),(.044,.10),(.022,.21),(-.008,.335)]),k([(.112,.040),(.158,.098),(.118,.205),(.004,.342)]),lambda a,b,hi=hi:.0055+hi+roll(a,.0085,.004)*(1-.55*b)+.0026*nz3(a*2.3,b*4,7)+.0009*nz3(a*9,b*14,3),44,110)
        piece('翻领'+nm,k([(.047,-.150),(.054,-.085),(.060,-.03),(.060,.020)]),k([(.118,-.150),(.134,-.080),(.148,-.012),(.146,.040)]),lambda a,b,hi=hi:.0085+hi+roll(a,.0125,.006)+.0024*nz3(a*2.4,b*3,2)+.0009*nz3(a*8,b*9,5),44,80)
    piece('翻领后',[(-.052,s) for s in(-.20,-.18,-.16,-.145)],[(.052,s) for s in(-.20,-.18,-.16,-.145)],lambda a,b:.010+.012*math.sin(math.pi*min(1,b*.8+.1)),40,16)
    piece('门襟',[(-.034,.332),(-.037,.42),(-.036,.52),(-.034,.62)],[(.020,.332),(.06,.42),(.06,.52),(.06,.62)],lambda a,b:.0062*(1-.75*sm(.55,1,a)),40,70)
    def onp(name,a,b,h=0):
        f=PC[name];p=f(a,b);n=(f(min(1,a+.02),b)-f(max(0,a-.02),b)).cross(f(a,min(1,b+.01))-f(a,max(0,b-.01))).normalized();n=n if n.y+n.z>0 else -n;return p+n*h,n

    s0_=base(-.205,-.03)
    def tube(u,v):
        a=2*math.pi*u;g=sm(-.02,.16,v);h=(.030+.028*g)*(1-.16*v)+.004*math.sin(v*9);t=.004+.009*g+.009*math.exp(-((v-.16)/.10)**2)+.006*sm(.86,1,v)+.004*nz3(v*7,2.);c=s0_+Vector((.004+.050*g+.030*v+.020*math.sin(v*4.2),-.020+.040*g+.012*math.sin(v*5+1),-.010-.60*v))
        cr=.0055*nz3(u*5,v*9,3)+.006*math.exp(-((v-.50-.10*math.cos(a))/.035)**2);tw=.35+.55*v
        q=Vector((h*math.cos(a),(t+cr)*math.sin(a)*(1 if math.sin(a)>0 else .8)+cr*.5,0));return c+Vector((q.x*math.cos(tw)-q.y*math.sin(tw),q.x*math.sin(tw)*.45+q.y*math.cos(tw),.018*math.cos(a)*v))
    nu,nv=72,120;o=mesh('左袖',[tube(i/nu,j/nv) for j in range(nv+1) for i in range(nu)],[(j*nu+i,(j+1)*nu+i,(j+1)*nu+(i+1)%nu,j*nu+(i+1)%nu) for j in range(nv) for i in range(nu)],WOOL,smooth=True);o.data.materials.append(SILK);md=o.modifiers.new('厚','SOLIDIFY');md.thickness=.0038;md.offset=0;at(o.data,'edge','POINT',[sm(.965,1,j/nv) for j in range(nv+1) for i in range(nu)])
    PC['左袖']=lambda a,b:tube(.02+.46*a,b)
    def stitch(name,pts,w=.00045):
        V=[];F=[]
        for (a,b),(a2,b2) in pts:
            p,n=onp(name,a,b,.0024);q,_=onp(name,a2,b2,.0024);d=(q-p).normalized();s=d.cross(n)*w;i=len(V);V+=[p-s,p+s,(p+q)/2+n*.0006+s,(p+q)/2+n*.0006-s,q+s,q-s];F+=[(i,i+1,i+2,i+3),(i+3,i+2,i+4,i+5)]
        return mesh('车线',V,F,THR)
    for n_ in('驳领右','驳领左'): stitch(n_,[((.94,.02+k*.0105),(.94,.0275+k*.0105)) for k in range(88)])
    for n_ in('翻领右','翻领左'): stitch(n_,[((.94,.02+k*.0155),(.94,.031+k*.0155)) for k in range(62)])
    stitch('驳领右',[((.62+.030*k,.235+.006*k),(.632+.030*k,.238+.006*k)) for k in range(8)],.0011)
    for b_ in(.16,.62):
        p,n=onp('门襟',.36,b_,.0024);q=n.to_track_quat('Z','Y');o=lathe('扣子',[(0,.0012),(.0075,.0012),(.0095,.0032),(.0118,.0036),(.0130,.0024),(.0131,.0008),(.012,-.0008),(0,-.0008)],HORN,n=40);o.location=p+n*.0015;o.rotation_mode='QUATERNION';o.rotation_quaternion=q@Euler((.07,-.09,b_*7)).to_quaternion()
        for a in(0,1): t=box('扣线',(0,0,0),(.0065,.0009,.0007),THR,.0003);t.parent=o;t.location=(0,(.0022 if a else -.0022),.0017)
    def side(u,v):
        y=5.66+1.60*u;s=v*1.17;xe=1.292
        if s<.60: x=xe-.60+s;z=.886+.006*nz3(x*7,y*6,1)+.006*sm(.42,.60,s)*(1-sm(.56,.62,s));dn=0.
        else: t=s-.60;r=.03;a=min(math.pi/2,t/r);x=xe+r*math.sin(a);z=.886-r*(1-math.cos(a))-max(0,t-r*math.pi/2);dn=max(0,t-.03)
        w=dn/.5;x+=.030*w*math.sin(y*17+1.6*nz3(y*3,.3,4)+.7*w)+.016*w*math.sin(y*37+2+1.3*w)+.020*nz3(y*5,dn*5,7)*min(1,w*2)+.020*w+(.004 if dn else 0);z+=(.022*nz3(y*4,2.2)+.012*math.sin(y*17+.5))*w;return Vector((x,y+.012*w*math.cos(y*17),z))
    nu,nv=170,100;o=mesh('大衣_身',[side(i/nu,j/nv) for j in range(nv+1) for i in range(nu+1)],[(j*(nu+1)+i,j*(nu+1)+i+1,(j+1)*(nu+1)+i+1,(j+1)*(nu+1)+i) for j in range(nv) for i in range(nu)],WOOL,smooth=True);md=o.modifiers.new('厚','SOLIDIFY');md.thickness=.004

    rg=np.random.default_rng(1905);FP=[];FR=[];PL=[[],[],[],[]]
    def tabl(nm,vr,G_=70):
        q=[[onp(nm,i/G_,vr[0]+(vr[1]-vr[0])*j/G_,.0014) for i in range(G_+1)] for j in range(G_+1)];return np.array([[x[0][:] for x in r] for r in q]),np.array([[x[1][:] for x in r] for r in q])
    def lerp2(T_,a,b):
        G_=T_.shape[0]-1;x=np.clip(a*G_,0,G_-1e-4);y=np.clip(b*G_,0,G_-1e-4);i=x.astype(int);j=y.astype(int);u=(x-i)[:,None];v=(y-j)[:,None];return (T_[j,i]*(1-u)+T_[j,i+1]*u)*(1-v)+(T_[j+1,i]*(1-u)+T_[j+1,i+1]*u)*v
    unit=lambda v:v/np.linalg.norm(v,axis=1,keepdims=True)
    def fur(P_,N_,lmin,lmax,rad,lay=.9,curl=.55):
        n=len(P_);l=(lmin+(lmax-lmin)*rg.random(n)**2.2)[:,None];d=unit(N_*lay+rg.normal(0,.7,(n,3))+np.array([.1,0,-.35]));c=rg.normal(0,curl,(n,3));q=[P_-N_*.0006]
        for k in range(1,5): d=unit(d+c*.45+rg.normal(0,.22,(n,3)));q.append(q[-1]+d*l/4)
        FP.append(np.stack(q,1));FR.append(np.tile(np.array([1,.95,.85,.7,.3])*rad,(n,1)))
    WG=[('衣身前片',70000,(.33,.97)),('驳领右',62000,(0,1)),('驳领左',52000,(0,1)),('翻领右',46000,(0,1)),('翻领左',40000,(0,1)),('门襟',14000,(0,1)),('翻领后',9000,(0,1)),('左袖',22000,(0,1))]
    for nm,n,vr in WG:
        TP,TN=tabl(nm,vr);a=rg.random(n);b_=rg.random(n);k=rg.random(n)<.10;a=np.where(k,1-rg.random(n)**3*.02,a);p=lerp2(TP,a,b_);nn_=unit(lerp2(TN,a,b_));fur(p,nn_,.0009,.0052,1.9e-5)
        m_=int(n/620);a=rg.random(m_);b_=rg.random(m_);p=lerp2(TP,a,b_);nn_=unit(lerp2(TN,a,b_))
        for q,w in zip(p,nn_):
            r_=rg.uniform(.0004,.0011);c_=q+w*r_*.8;e=unit(rg.normal(0,1,(110,3)));f_=unit(np.cross(e,rg.normal(0,1,(110,3))));pt=[c_+e*r_*math.cos(t)+f_*r_*math.sin(t)*rg.uniform(.8,1.25,(110,1)) for t in(0,.7,1.4,2.1,2.8)];PL[int(rg.choice(4,p=[.10,.22,.30,.38]))].append(np.stack(pt,1))
    for yr in range(1,4):
        for nm in('驳领右','驳领左','翻领右','翻领左','门襟'):
            n=700*yr;TP,TN=tabl(nm,(0,1));b_=rg.random(n);k=np.array([nz3(x*7,yr*3.1,len(nm)) for x in b_])>-.05;b_=b_[k];a=(np.zeros if nm=='门襟' else np.ones)(len(b_));k0=len(FP);fur(lerp2(TP,a,b_),unit(lerp2(TN,a,b_)),.003,.0095,2.0e-5,.35,.9);PL[yr].append(FP.pop());FR.pop()
    FB=mat('毛_LOOK',(.020,.019,.021),.5)
    def strands(name,pos,rad,frm):
        pos=np.concatenate(pos).astype(np.float32);d=bpy.data.hair_curves.new(name);d.add_curves([5]*len(pos));d.attributes['position'].data.foreach_set('vector',pos.ravel());at(d,'radius','POINT',rad if len(rad) else np.tile(np.array([1,.97,.9,.8,.5])*1.8e-5,len(pos)));o=bpy.data.objects.new(name,d);COL.objects.link(o);d.materials.append(FB)
        if frm>1:hide(o,[(1,True),(frm,False)]);const(o,'hide_render')
    strands('绒毛',FP,np.concatenate(FR).ravel(),1)
    for yr in range(4):strands(f'毛球{yr}',PL[yr],[],CUT[yr])
    lint=[]
    for i in range(16):
        p,n=onp(RND.choice(['驳领右','翻领右','驳领左','衣身前片']),RND.random(),RND.uniform(.2,.9),.0022);d=Vector((RND.gauss(0,1),RND.gauss(0,.2),RND.gauss(0,1))).normalized();c=Vector((RND.gauss(0,1),RND.gauss(0,.3),RND.gauss(0,1)))*.35;q=[p]
        for k in range(4):d=(d+c).normalized();q.append(q[-1]+d*RND.uniform(.0006,.0016))
        lint+=q
    lc=bpy.data.hair_curves.new('线头');lc.add_curves([5]*16);lc.attributes['position'].data.foreach_set('vector',np.array([p[:] for p in lint],np.float32).ravel());at(lc,'radius','POINT',[.00003]*80);lo=bpy.data.objects.new('线头',lc);COL.objects.link(lo);lc.materials.append(mat('线头_LOOK',(.55,.53,.5),.7))

    LB=mat('织标_LOOK',(.42,.37,.27),.45,bump=.25,scale=900);V=[]
    for j in range(9):
        for i in range(25):x=-.026+.052*i/24;V.append(base(x,-.105+.016*j/8)+nb(x,-.10)*(.0046+.0008*math.sin(i*.4)))
    mesh('织标',V,[(j*25+i,j*25+i+1,(j+1)*25+i+1,(j+1)*25+i) for j in range(8) for i in range(24)],LB,smooth=True)
    c=bpy.data.curves.new('挂环','CURVE');c.dimensions='3D';c.bevel_depth=.0013;q=c.splines.new('NURBS');P=[base(x,-.118)+Vector((0,0,h)) for x,h in((-.034,.004),(-.024,.013),(0,.017),(.024,.012),(.034,.004))];q.points.add(4);q.use_endpoint_u=True
    for a,p in zip(q.points,P):a.co=(*p,1)
    o=bpy.data.objects.new('挂环',c);COL.objects.link(o);c.materials.append(SILK)
    c=group('PH_COAT',B0);c['notch']=onp('驳领右',.62,.04)[0][:];return c

def sandwich(SR,PEEL,POP,NEND):
    RND=random.Random(1955);B0=set(bpy.data.objects)
    OUT=[]
    c3=[Vector((-.072,-.030)),Vector((.066,-.030)),Vector((-.006,.046))];Rk=[.006,.007,.016]
    for i in range(3):
        a,b_,c_=c3[i-1],c3[i],c3[(i+1)%3];d1=(a-b_).normalized();d2=(c_-b_).normalized();q0,q1=b_+d1*Rk[i]*1.6,b_+d2*Rk[i]*1.6
        for k in range(9):t=k/8;OUT.append(q0*(1-t)**2+b_*2*t*(1-t)+q1*t*t)
    def dens(P_,st=.0011):
        o=[]
        for i,p in enumerate(P_):
            q=P_[(i+1)%len(P_)];n=max(1,int((q-p).length/st));o+=[p.lerp(q,k/n) for k in range(n)]
        return o
    OUT=dens(OUT);CEN=Vector((-.004,-.006));NO=len(OUT)
    press=lambda x,y:1-.42*math.exp(-((x-.022)**2+(y-.0)**2)/.0011)-.16*math.exp(-((x+.045)**2+(y+.02)**2)/.0005)
    Hb=.0105
    def pore(x,y,z):
        d=noise.voronoi(Vector((x*520,y*520,z*520)))[0][0];e=noise.voronoi(Vector((x*230+9,y*230,z*230)))[0][0];return .0010*max(0,1-d*2.0)+.0016*max(0,1-e*2.9)*(1 if nz3(x*90,y*90,z*90)>-.1 else 0)
    def slice_(name,z0,top,spring=False):
        V=[];F=[];cr=[];R_=52
        def pt(r,k,face):
            p=CEN+(OUT[k]-CEN)*r*(1+.012*nz3(k*.11,z0*90));e=sm(.90,1.0,r);x,y=p;pr=press(x,y);zt=z0+Hb*pr*(1-.35*e*e)+.0009*nz3(x*160,y*160,z0*50)-pore(x,y,z0+face*.5);zb=z0+Hb*.10*e
            return Vector((x,y,zt if face else zb))
        for face in(1,0):
            b=len(V);V.append(pt(0,0,face));cr.append(0)
            for j in range(1,R_+1):
                for k in range(NO):
                    r=(j/R_)**.8;V.append(pt(r,k,face));leg=1 if OUT[k].y>-.027 else 0;cr.append(sm(.93,.985,r)*leg)
            I=lambda j,k:b+1+(j-1)*NO+k%NO
            for k in range(NO):F.append((b,I(1,k),I(1,k+1)) if face else (b,I(1,k+1),I(1,k)))
            for j in range(1,R_):
                for k in range(NO):q=(I(j,k),I(j+1,k),I(j+1,k+1),I(j,k+1));F.append(q if face else q[::-1])
            if face: tb=I(R_,0)
            else:
                bb=I(R_,0);n=13;mid=len(V)
                for h in range(1,n):
                    for k in range(NO):
                        t=h/n;p=V[tb+k].lerp(V[bb+k],t);o=(OUT[k]-CEN).normalized()*(.0016*math.sin(math.pi*t)+.0010*nz3(k*.21,t*4,z0*99)-(pore(p.x,p.z+p.y,z0+3) if OUT[k].y<=-.027 else .0004*nz3(k*.9,t*9)));V.append(p+Vector((*o,0)));cr.append(1 if OUT[k].y>-.027 else 0)
                row=lambda h,k:(tb+k%NO) if h==0 else (bb+k%NO) if h==n else mid+(h-1)*NO+k%NO
                for h in range(n):
                    for k in range(NO):F.append((row(h,k),row(h+1,k),row(h+1,k+1),row(h,k+1)))
        o=mesh(name,V,F,None,smooth=True);at(o.data,'crust','POINT',cr);o.parent=SR;return o
    m,nt,N,L=nodes('吐司_LOOK');b=N['Principled BSDF'];b.inputs['Roughness'].default_value=.85;b.inputs['Subsurface Weight'].default_value=.12;b.inputs['Subsurface Radius'].default_value=(.004,.002,.001);b.inputs['Subsurface Scale'].default_value=1
    tc=N.new('ShaderNodeTexCoord');a=N.new('ShaderNodeAttribute');a.attribute_name='crust';n1=N.new('ShaderNodeTexNoise');n1.inputs['Scale'].default_value=55;n1.inputs['Detail'].default_value=9;vo=N.new('ShaderNodeTexVoronoi');vo.inputs['Scale'].default_value=330;vo.inputs['Randomness'].default_value=1;L.new(tc.outputs['Object'],n1.inputs['Vector']);L.new(tc.outputs['Object'],vo.inputs['Vector'])
    r1=N.new('ShaderNodeValToRGB');r1.color_ramp.elements[0].position=.40;r1.color_ramp.elements[0].color=(.80,.60,.34,1);r1.color_ramp.elements[1].position=.66;r1.color_ramp.elements[1].color=(.47,.225,.075,1);L.new(n1.outputs[0],r1.inputs[0]);mx=N.new('ShaderNodeMix');mx.data_type='RGBA';L.new(a.outputs['Fac'],mx.inputs['Factor']);L.new(r1.outputs[0],mx.inputs[6]);mx.inputs[7].default_value=(.205,.075,.020,1);L.new(mx.outputs[2],b.inputs['Base Color'])
    bp=N.new('ShaderNodeBump');bp.inputs['Strength'].default_value=.8;bp.inputs['Distance'].default_value=.0012;L.new(vo.outputs['Distance'],bp.inputs['Height']);L.new(bp.outputs[0],b.inputs['Normal']);TOAST=m
    b1=slice_('吐司_下',0,False);b2=slice_('吐司_上',.0205,True)
    for o in(b1,b2):o.data.materials.append(TOAST)
    def sheet(name,z,mt,ext,amp,fr_,seed,nu=90,nv=54,droop=0.,curl=0.):
        V=[];F=[];ok={}
        for j in range(nv+1):
            for i in range(nu+1):
                x=-.080+.158*i/nu;y=-.046+.092*j/nv
                r=max((-.030-ext-y+.004*nz3(x*70,seed)),(x*.76/1.0+y*.72-.026-.3*ext),(-x*.76+y*.70-.031-.3*ext))
                if r>.0008:continue
                fr=sm(-.030,-.030-ext-.001,y);pr=press(x,y)
                zz=z*(.62+.38*pr)+amp*(nz3(x*fr_,y*fr_*.6,seed)+.6*nz3(x*fr_*2.1,y*fr_*1.4,seed+4))+fr*(curl*math.sin(x*fr_*5.2+seed)-droop);ok[i,j]=len(V);V.append((x,y,zz))
        for j in range(nv):
            for i in range(nu):
                q=[(i,j),(i+1,j),(i+1,j+1),(i,j+1)]
                if all(k in ok for k in q):F.append(tuple(ok[k] for k in q))
        o=mesh(name,V,F,mt,smooth=True);o.parent=SR;s=o.modifiers.new('厚','SOLIDIFY');s.thickness=.0011;s.offset=0;return o
    m,nt,N,L=nodes('火鸡_LOOK');b=N['Principled BSDF'];b.inputs['Roughness'].default_value=.33;b.inputs['Subsurface Weight'].default_value=.3;b.inputs['Subsurface Radius'].default_value=(.006,.002,.001);b.inputs['Subsurface Scale'].default_value=1;tc=N.new('ShaderNodeTexCoord');n1=N.new('ShaderNodeTexNoise');n1.inputs['Scale'].default_value=60;n1.inputs['Detail'].default_value=9;n1.inputs['Distortion'].default_value=.8;mp=N.new('ShaderNodeMapping');mp.inputs['Scale'].default_value=(9,1.3,5);mp.inputs['Rotation'].default_value=(0,.3,.5);L.new(tc.outputs['Object'],mp.inputs[0]);L.new(mp.outputs[0],n1.inputs['Vector']);bp=N.new('ShaderNodeBump');bp.inputs['Strength'].default_value=.6;bp.inputs['Distance'].default_value=.0009;L.new(n1.outputs[0],bp.inputs['Height']);L.new(bp.outputs[0],b.inputs['Normal']);r1=N.new('ShaderNodeValToRGB');r1.color_ramp.elements[0].position=.35;r1.color_ramp.elements[0].color=(.60,.33,.23,1);r1.color_ramp.elements[1].position=.62;r1.color_ramp.elements[1].color=(.80,.60,.47,1);L.new(n1.outputs[0],r1.inputs[0]);L.new(r1.outputs[0],b.inputs['Base Color']);TUR=m
    m,nt,N,L=nodes('生菜_LOOK');b=N['Principled BSDF'];b.inputs['Roughness'].default_value=.38;b.inputs['Subsurface Weight'].default_value=.15;b.inputs['Subsurface Scale'].default_value=.003;tc=N.new('ShaderNodeTexCoord');n1=N.new('ShaderNodeTexNoise');n1.inputs['Scale'].default_value=48;n1.inputs['Detail'].default_value=8;n1.inputs['Distortion'].default_value=2.5;L.new(tc.outputs['Object'],n1.inputs['Vector']);r1=N.new('ShaderNodeValToRGB');r1.color_ramp.elements[0].position=.38;r1.color_ramp.elements[0].color=(.045,.10,.012,1);r1.color_ramp.elements[1].position=.66;r1.color_ramp.elements[1].color=(.30,.34,.07,1);e=r1.color_ramp.elements.new(.78);e.color=(.22,.13,.03,1);L.new(n1.outputs[0],r1.inputs[0]);L.new(r1.outputs[0],b.inputs['Base Color']);LET=m
    for i in range(4):sheet(f'火鸡{i}',.0112+.0017*i,TUR,.0035+.0022*((i*2)%3),.0009,38+9*i,i*3.1+1,droop=.0008*i,curl=.0009)
    sheet('生菜0',.0188,LET,.0075,.0013,46,9.,droop=.0035,curl=.0022);sheet('生菜1',.0200,LET,.0105,.0014,58,13.,droop=.0068,curl=.0026)
    mayo=mat('蛋黄酱_LOOK',(.88,.82,.62),.22,coat=.4);beads('酱',[(Vector((x,-.0325-.001*(i%2),.0175+.0008*(i%3))),Vector((0,-1,.2)).normalized(),r) for i,(x,r) in enumerate(((-.034,.0022),(-.030,.0016),(.012,.0025),(.016,.0018),(.040,.0014)))],mayo,.6).parent=SR

    b2.shape_key_add(name='B');sk=b2.shape_key_add(name='SPRING');hd=Vector((.90,-.43)).normalized()
    for i,v in enumerate(b2.data.vertices):
        d=max(0,v.co.x*hd.x+v.co.y*hd.y-.018)
        if d:a=d*17;sk.data[i].co=Vector((v.co.x-hd.x*d*(1-math.cos(a*.7)),v.co.y-hd.y*d*(1-math.cos(a*.7)),v.co.z+d*math.sin(min(1.1,a))*1.0))
    fp=sec(POP);skey(sk,[(1,0),(sec(PEEL),0),(fp-2,.12),(fp+2,1.),(fp+5,.66),(fp+8,.88),(fp+11,.75),(fp+16,.80)])

    m,nt,N,L=nodes('保鲜膜');N.clear();out=N.new('ShaderNodeOutputMaterial');fz=N.new('ShaderNodeFresnel');fz.inputs[0].default_value=1.5;gl=N.new('ShaderNodeBsdfGlossy');gl.inputs['Roughness'].default_value=.07;tr=N.new('ShaderNodeBsdfTransparent');tr.inputs[0].default_value=(.965,.975,.97,1);mx=N.new('ShaderNodeMixShader');ad=N.new('ShaderNodeMath');ad.inputs[1].default_value=.035;tc=N.new('ShaderNodeTexCoord');vo=N.new('ShaderNodeTexVoronoi');vo.feature='DISTANCE_TO_EDGE';vo.inputs['Scale'].default_value=95;ns=N.new('ShaderNodeTexNoise');ns.inputs['Scale'].default_value=60;ns.inputs['Detail'].default_value=5;mp=N.new('ShaderNodeVectorMath');mp.operation='MULTIPLY_ADD';mp.inputs[1].default_value=(.02,.02,.02);L.new(tc.outputs['Object'],ns.inputs['Vector']);L.new(ns.outputs['Color'],mp.inputs[0]);L.new(tc.outputs['Object'],mp.inputs[2]);L.new(mp.outputs[0],vo.inputs['Vector']);bp=N.new('ShaderNodeBump');bp.inputs['Strength'].default_value=.7;bp.inputs['Distance'].default_value=.004;L.new(vo.outputs['Distance'],bp.inputs['Height'])
    for q in(fz,gl):L.new(bp.outputs[0],q.inputs['Normal'])
    L.new(fz.outputs[0],ad.inputs[0]);L.new(ad.outputs[0],mx.inputs[0]);L.new(gl.outputs[0],mx.inputs[2])
    fgN=N.new('ShaderNodeTexNoise');fgN.inputs['Scale'].default_value=42;fgN.inputs['Detail'].default_value=4;L.new(tc.outputs['Object'],fgN.inputs['Vector']);dr=N.new('ShaderNodeTexVoronoi');dr.inputs['Scale'].default_value=900;L.new(tc.outputs['Object'],dr.inputs['Vector'])
    f1=N.new('ShaderNodeMapRange');f1.interpolation_type='SMOOTHSTEP';L.new(fgN.outputs[0],f1.inputs[0]);f1.inputs[1].default_value=.50;f1.inputs[2].default_value=.70;f1.inputs[4].default_value=.30
    f2=N.new('ShaderNodeMapRange');L.new(dr.outputs['Distance'],f2.inputs[0]);f2.inputs[1].default_value=.55;f2.inputs[2].default_value=.15;f2.inputs[3].default_value=.25;f3=N.new('ShaderNodeMath');f3.operation='MULTIPLY';L.new(f1.outputs[0],f3.inputs[0]);L.new(f2.outputs[0],f3.inputs[1])
    fd=N.new('ShaderNodeBsdfTranslucent');fd.inputs[0].default_value=(.80,.84,.86,1);fm_=N.new('ShaderNodeMixShader');L.new(f3.outputs[0],fm_.inputs[0]);L.new(tr.outputs[0],fm_.inputs[1]);L.new(fd.outputs[0],fm_.inputs[2]);L.new(fm_.outputs[0],mx.inputs[1]);L.new(mx.outputs[0],out.inputs[0]);FILM=m
    def insd(x,y):return max(-.030-y,x*.735+y*.68-.0285,-x*.755+y*.655-.0345)
    def film(x,y):
        r=insd(x,y);top=.0325*(.60+.40*press(x,y));h=top*(1-sm(-.002,.013,r))+.0012;an=math.atan2(y,x)
        w=(1-abs(nz3(x*60,y*38,2)*2.2))*.0016+(1-abs(nz3(x*95+y*60,y*120-x*40,8)*2.2))*.0010+.0022*sm(-.006,.012,r)*math.sin(an*23+3*nz3(an*3,r*40));return h+max(-.0005,w)*(1 if r<.02 else .8)
    V=[];F=[];ok={};nu,nv=210,150
    for j in range(nv+1):
        for i in range(nu+1):
            x=-.110+.215*i/nu;y=-.068+.150*j/nv
            if insd(x,y)>.026+.007*nz3(x*30,y*30,5)+.004*nz3(x*110,y*110,6):continue
            ok[i,j]=len(V);V.append(Vector((x,y,film(x,y))))
    for j in range(nv):
        for i in range(nu):
            q=[(i,j),(i+1,j),(i+1,j+1),(i,j+1)]
            if all(k in ok for k in q):F.append(tuple(ok[k] for k in q))
    fm=mesh('保鲜膜',V,F,FILM,smooth=True);fm.parent=SR;fm.shape_key_add(name='B');pd=Vector((.80,-.60)).normalized()
    for nm,am,org in(('P1',9.,.040),('P2',26.,.022)):
        k=fm.shape_key_add(name=nm)
        for i,v in enumerate(V):
            d=v.x*pd.x+v.y*pd.y-org
            if d<=0:continue
            a=min(2.9,am*d);R_=d/a if a>1e-4 else 0;al=R_*math.sin(a);up=R_*(1-math.cos(a));z=v.z if v.z>.02 else .02+.4*v.z
            k.data[i].co=Vector((v.x-pd.x*(d-al),v.y-pd.y*(d-al),max(v.z,.020*sm(0,.02,d)+v.z*.5)+up+.002*nz3(v.x*70,v.y*70,11)))
    s0=sec(PEEL-.1);p1,p2=[fm.data.shape_keys.key_blocks[n] for n in('P1','P2')]
    skey(p1,[(1,0),(s0,0),(s0+6,.35),(s0+9,.38),(s0+15,.9),(s0+19,.86),(fp,.4),(fp+4,0)]);skey(p2,[(1,0),(s0+13,0),(fp,.5),(fp+4,.92),(fp+9,.84),(NEND,.93)])

    NAP=mat('棕餐巾纸',(.36,.235,.135),.95,bump=.35,scale=700)
    nu=60;V=[];
    for j in range(nu+1):
        for i in range(nu+1):
            x,y=-.105+.21*i/nu,-.085+.17*j/nu;d=min(i,j,nu-i,nu-j)/nu;V.append((x,y,.0015+.004*abs(nz3(x*22,y*22,1))+.0035*max(0,.12-d)*8*abs(nz3(x*14,y*14,9))*1.6-.0025*math.exp(-((x/.06)**2+(y/.05)**2))))
    o=mesh('餐巾纸',V,[(j*(nu+1)+i,j*(nu+1)+i+1,(j+1)*(nu+1)+i+1,(j+1)*(nu+1)+i) for j in range(nu) for i in range(nu)],NAP,smooth=True);o.parent=SR;o.rotation_euler.z=-.35;o.location=(-.004,.004,-.001);SR.location.z+=.0025
    CR=mat('面包渣_LOOK',(.55,.33,.14),.9);beads('渣',[(Vector((RND.gauss(0,.055),-.050+RND.gauss(0,.016),.004)),Vector((RND.gauss(0,1),RND.gauss(0,1),1)).normalized(),RND.uniform(.0005,.0015)) for _ in range(46)],CR,.8).parent=SR
    o=beads('蹦出来的渣',[(Vector(),Vector((0,0,1)),.0021),(Vector((.004,.003,.002)),Vector((0,1,1)).normalized(),.0013)],CR,.8);o.parent=SR
    for k in range(0,17):t=k/30;o.location=(.050+.10*t,-.030-.13*t,max(.0045,.024+.62*t-4.9*t*t));o.rotation_euler=(k*.5,k*.3,0);o.keyframe_insert('location',frame=fp+k);o.keyframe_insert('rotation_euler',frame=fp+k)
    hide(o,[(1,True),(fp,False)]);const(o,'hide_render')

    return group('PH_SAND',B0)
