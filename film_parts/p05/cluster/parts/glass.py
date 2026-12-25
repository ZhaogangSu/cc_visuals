"""render script"""
import bpy,bmesh,math,random
import numpy as np
from mathutils import Vector as V,Matrix,noise
from mathutils.bvhtree import BVHTree
D=bpy.data;S=bpy.context.scene
Z0,QZ,QM=1.41,.712,1.165
XM=.89;NRM=V((0,.7022,.7120)).normalized()
_s=lambda a,b,x:(lambda t:t*t*(3-2*t))(min(1,max(0,(x-a)/(b-a))))
def _lin(o):
    import text3d as T
    for fc in T._fc(o):
        for k in fc.keyframe_points:k.interpolation='LINEAR'
class _NT:
    def __init__(s,t):s.t=t
    def n(s,k,**a):
        q=s.t.nodes.new('ShaderNode'+k)
        for x,y in a.items():setattr(q,x,y)
        return q
    def put(s,sock,v):
        if hasattr(v,'is_linked') or hasattr(v,'links'):s.t.links.new(v,sock)
        else:sock.default_value=v
    def m(s,op,*a):
        q=s.n('Math',operation=op)
        for i,v in enumerate(a):s.put(q.inputs[i],v)
        return q.outputs[0]
    def r(s,x,a,b,c=0.,d=1.):
        q=s.n('MapRange',interpolation_type='SMOOTHSTEP')
        for i,v in enumerate((x,a,b,c,d)):s.put(q.inputs[i],v)
        return q.outputs[0]
    def v(s,op,*a,out=0):
        q=s.n('VectorMath',operation=op)
        for i,x in enumerate(a):s.put(q.inputs[i],x)
        return q.outputs[out]
    def noise(s,vec,sc,det=4,rough=.55,out=0):
        q=s.n('TexNoise');s.put(q.inputs['Vector'],vec);q.inputs['Scale'].default_value=sc;q.inputs['Detail'].default_value=det;q.inputs['Roughness'].default_value=rough;return q.outputs[out]
    def mix(s,f,a,b):
        q=s.n('MixShader')
        for i,v in enumerate((f,a,b)):s.put(q.inputs[i],v)
        return q.outputs[0]
    def now(s):
        q=s.n('Value');o=q.outputs[0]
        for f in(-100,2000):o.default_value=f;o.keyframe_insert('default_value',frame=f)
        _lin(s.t);return o
    def beads(s,pos,sc,cover,w=None,lo=.15,hi=.52):
        """render script"""
        pos=s.v('ADD',pos,s.v('MULTIPLY',s.v('SUBTRACT',s.n_col(pos,sc*.9),(.5,.5,.5)),(.45/sc,.45/sc,0)));o=s.n('TexVoronoi',voronoi_dimensions='4D' if w is not None else '3D');s.put(o.inputs['Vector'],pos);o.inputs['Scale'].default_value=sc;o.inputs['Randomness'].default_value=.92
        if w is not None:s.put(o.inputs['W'],w)
        sp=s.n('SeparateColor');s.put(sp.inputs[0],o.outputs['Color']);have=s.m('LESS_THAN',sp.outputs[0],cover);rad=s.m('ADD',lo,s.m('MULTIPLY',s.m('POWER',sp.outputs[1],2.2),hi-lo));d=s.m('DIVIDE',o.outputs['Distance'],rad)
        c=s.v('MULTIPLY',s.v('SUBTRACT',pos,o.outputs['Position']),(sc,sc,0));c=s.v('SCALE',c);s.put(c.node.inputs['Scale'],s.m('DIVIDE',1.,rad));xy=s.n('SeparateXYZ');s.put(xy.inputs[0],c)
        cb=s.n('CombineXYZ');s.put(cb.inputs[0],s.m('MULTIPLY',xy.outputs[0],.95));s.put(cb.inputs[1],s.m('MULTIPLY',xy.outputs[1],.67));s.put(cb.inputs[2],s.m('MULTIPLY',xy.outputs[1],-.66))
        nv=s.v('NORMALIZE',s.v('ADD',tuple(NRM*.75),cb.outputs[0]));tf=s.n('VectorTransform',vector_type='NORMAL',convert_from='OBJECT',convert_to='WORLD');s.put(tf.inputs[0],nv)
        return s.m('MULTIPLY',have,s.r(d,1.,.86)),tf.outputs[0],sp.outputs[2]
    def n_col(s,pos,sc):return s.noise(pos,sc,1,.5,out=1)
    def drop(s,nv,tint=(.97,.985,1,1)):
        a=s.n('BsdfRefraction');a.inputs['Color'].default_value=tint;a.inputs['Roughness'].default_value=.02;a.inputs['IOR'].default_value=1.33;s.put(a.inputs['Normal'],nv);b=s.n('BsdfAnisotropic') if hasattr(bpy.types,'ShaderNodeBsdfAnisotropic') else s.n('BsdfGlossy');b.inputs['Roughness'].default_value=.05;s.put(b.inputs['Normal'],nv);return s.mix(.07,a.outputs[0],b.outputs[0])
def _mat(n):
    m=D.materials.new(n);m.use_nodes=True;m.node_tree.nodes.clear();return m,_NT(m.node_tree)
class Windshield:
    def __init__(s,van,seed=1002):
        s.van=van;s.R=random.Random(seed);s.rs=np.random.default_rng(seed);s.B=[];s.W=[];s.C=[];s.DR=[];s.bk=[(0,.2)];s.wp=None;s.snow=.6;bpy.context.view_layer.update()
        G=D.objects['前挡玻璃'];M=van.matrix_world.inverted()@G.matrix_world;s.bv=BVHTree.FromPolygons([M@v.co for v in G.data.vertices],[list(p.vertices) for p in G.data.polygons])
        for o in D.objects:
            if o.name.startswith(('前挡玻璃','雨刮片','雨刮臂')):o.hide_render=True
        s.yc={}
        for i in range(0,61):
            z=1.43+i*(2.20-1.43)/60;h0=s.bv.ray_cast(V((0,0,z)),V((0,-1,0)))[0];h1=s.bv.ray_cast(V((.6,0,z)),V((0,-1,0)))[0];s.yc[i]=(h0.y,(h1.y-h0.y)/.36)
    def y(s,x,z):
        k=min(59.999,max(0,(z-1.43)/(2.20-1.43)*60));i=int(k);t=k-i;a=[s.yc[i][j]*(1-t)+s.yc[i+1][j]*t for j in(0,1)];return a[0]+a[1]*x*x-(max(0,1.43-z)-max(0,z-2.20))*.97
    def pt(s,x,z,off=.004):return V((x,s.y(x,z),z))+NRM*off
    def pq(s,x,q,off=.004):return s.pt(x,Z0+q*QZ,off)
    def hit(s,p,d):
        h=s.bv.ray_cast(V(p),V(d))[0];return (h.x,h.z) if h else None

    def base(s,keys):s.bk=keys
    def breathe(s,at,frames,r=.40,amount=.8,keep=.75,hold=30,fall=60):
        """render script"""
        for i,f in enumerate(frames):s.B.append((at[0]+s.R.uniform(-.03,.03),(at[1]-Z0)/QZ+s.R.uniform(-.03,.03),f,r*s.R.uniform(.9,1.12),amount,keep,hold,fall))
    def wipe(s,at,f0,dur=38,width=.52,height=.24,strokes=2):
        """render script"""
        s.W.append((at[0],(at[1]-Z0)/QZ,f0,dur,width,height/QZ,strokes))
    def clear(s,at,f0,f1,r,squash=1.5):s.C.append((at[0],(at[1]-Z0)/QZ,f0,f1,r,squash))
    def drops(s,n=80,shake=None,since=1,big=.0026):s.nd=(n,shake,since,big)
    def wipers(s,period=46,park=390,sweep=18,length=.92):s.wp=(period,park,sweep,length)

    def build(s,res=3584):
        S=bpy.context.scene;N=S.frame_end;W=res;H=int(res*QM/(2*XM));PX=W/(2*XM);u=lambda x:(XM-x)*PX;w_=lambda q:q*PX;R=s.R
        clear=np.zeros((H,W),np.float32);tim=np.full((H,W),1600,np.float32);res_=np.zeros((H,W),np.float32);edge=[]
        L1=lambda k,n:np.interp(np.arange(n)/n*k,np.arange(k+1),s.rs.random(k+1)).astype(np.float32)
        for x0,q0,f0,dur,wd,hg,ns in s.W:
            Rm=.46;yy,xx=np.mgrid[0:H,0:W].astype(np.float32);dx=(XM-xx/PX)-x0;dq=yy/PX-(q0-Rm);ra=np.hypot(dx,dq);an=np.arctan2(-dx,dq);hw=wd/2/Rm
            ri=(ra*8000).astype(int).clip(0,8000*2-1);ai=((an+math.pi)/(2*math.pi)*4000).astype(int).clip(0,3999);A=(L1(130,4000)-.5);A2=(L1(700,4000)-.5)
            lo=Rm-hg/2+(.034*(L1(46,4000)-.5)+.006*A)[ai];hi=Rm+hg/2+(.046*(L1(40,4000)-.5)+.006*np.roll(A,777))[ai]-.12*an*an;en=hw+(.10*(L1(90,16000)-.5)+.03*(L1(420,16000)-.5))[ri]
            d=np.minimum(np.minimum(ra-lo,hi-ra),(en-np.abs(an))*Rm);soft=.004+.016*L1(60,4000)[ai];m=np.clip(d/soft+.5,0,1);new=m>clear;clear=np.maximum(clear,m)
            bands=ns;k=np.clip(((ra-(Rm-hg/2))/hg*bands).astype(int),0,bands-1);t0=f0+dur*(bands-1-k)/bands;sg=np.where(k%2==0,an,-an) if ns>1 else an;tim=np.where(new,t0+dur/bands*(sg+hw)/(2*hw),tim).astype(np.float32)
            l1,l2,l3=L1(900,16000),L1(2600,16000),L1(90,4000);st=np.clip(.55*l1[ri]+.45*l2[ri]-.56+.16*(l3[ai]-.5),0,1)*4;seam=np.exp(-((ra-Rm+.006)/.004)**2)*.8*l3[ai];rim=np.exp(-((d-.004)/.010)**2)*.8
            res_=np.where(new,np.clip(np.maximum(st*.55,seam),0,1),res_).astype(np.float32);res_=np.maximum(res_,rim*(.3+.7*l3[ai])).astype(np.float32)
            for i in range(26):
                a=R.uniform(-hw,hw)*.97;b=Rm-hg/2+R.uniform(-.002,.012) if i%4 else Rm+R.uniform(-.4,.4)*hg;edge.append((x0-b*math.sin(a),q0-Rm+b*math.cos(a),f0+dur*.6+R.uniform(0,50)))

        n,shake,since,big=getattr(s,'nd',(0,None,1,.0026));P=edge+[(R.uniform(-.70,.70),R.uniform(.05,.95),since+R.uniform(-40,90)) for _ in range(n)];drops=[]
        for i,(x,q,f) in enumerate(P):
            r=big*R.uniform(.35,1.);K=[(f,q)]
            if i%5==2:
                a=max(f+14,R.uniform(f+14,f+150));dd=R.uniform(.05,.26);b=a+R.uniform(40,110);b=min(b,(shake or 1e9)-3)
                if b>a+10:
                    K.append((a,q));e=R.uniform(.25,.6);K+=[(a+(b-a)*.45,q-dd*e),(a+(b-a)*.62,q-dd*e-.002),(b,q-dd)];r=max(r,big*.85)
            if shake:
                g=max(shake+R.uniform(0,16),K[-1][0]+2);t1=K[-1][1]
                if R.random()<.8:K+=[(g,t1),(g+R.uniform(14,50),t1-R.uniform(.03,.30)*(.4+r/big))]
            if K[-1][0]<N-60 and i%7==1:K+=[(N-R.uniform(50,30),K[-1][1]),(N+4,K[-1][1]-R.uniform(.04,.10))]
            drops.append((x,K,r))
        wob=lambda x,q:.0035*noise.noise(V((x*31,q*9,2)))+.0012*noise.noise(V((x*31,q*48,5)))
        cm=clear.copy()
        for x,K,r in drops:
            if r<.0013:continue
            for (fa,qa),(fb,qb) in zip(K,K[1:]):
                if qa-qb<.004:continue
                m=max(2,int((qa-qb)*PX*1.1))
                for j in range(m):
                    q=qa+(qb-qa)*j/m;y=int(w_(q));wd=r*PX*(.62+.25*noise.noise(V((x*70,q*60,1))));c=u(x+wob(x,q))
                    if not 1<y<H-1:continue
                    a,b=int(c-wd-2),int(c+wd+3)
                    if a<1 or b>W-1:continue
                    pr=np.clip(wd+.8-np.abs(np.arange(a,b)-c),0,1);t=fa+(fb-fa)*j/m;z=slice(a,b);up=(pr>cm[y,z])&(clear[y,z]<.5);cm[y,z]=np.maximum(cm[y,z],pr);tim[y,z]=np.where(up,t,np.where(clear[y,z]<.5,np.minimum(tim[y,z],t),tim[y,z]))
        px=np.ones((H,W,4),np.float32);px[...,0]=cm;px[...,1]=np.clip((tim+50)/1000,0,1);px[...,2]=res_
        im=D.images.new('GLASS_MASK',W,H,alpha=True,float_buffer=True);im.colorspace_settings.name='Non-Color';im.pixels.foreach_set(px.ravel());im.update();im.pack();s.image=im;del px

        nx,nq=120,80;v=[];uv=[];ed=[]
        for j in range(nq+1):
            for i in range(nx+1):
                q=.004+(QM-.02)*j/nq;hw=.884-.142*q/QM;x=-hw+2*hw*i/nx;v.append(s.pq(x,q));uv.append(((XM-x)/(2*XM),q/QM));ed.append(min(1,min(hw-abs(x),q-.03,QM-.05-q)/.30) if min(hw-abs(x),q-.03,QM-.05-q)>0 else 0)
        w=nx+1;F=[(j*w+i,j*w+i+1,(j+1)*w+i+1,(j+1)*w+i) for j in range(nq) for i in range(nx)]
        def sheet(n,off,mt,extra=()):
            me=D.meshes.new(n);me.from_pydata([p+NRM*(off-.004) for p in v],[],F);me.polygons.foreach_set('use_smooth',[True]*len(F));ul=me.uv_layers.new(name='UV');ul.data.foreach_set('uv',[c for l in me.loops for c in uv[l.vertex_index]])
            for k,a in(('edge',ed),*extra):me.attributes.new(k,'FLOAT','POINT').data.foreach_set('value',a)
            me.materials.append(mt);o=D.objects.new(n,me);S.collection.objects.link(o);o.parent=s.van;o.visible_shadow=False;return o
        s.fog=sheet('GLASS_FOG',.004,s._fogmat(im));s.pane=sheet('GLASS_PANE',-.002,s._panemat())
        if s.wp:
            s._wipers();P_,pk,sw,ln=s.wp;ps=[];sl=[]
            for p,(a,b) in zip(v,uv):
                x=XM-a*2*XM;q=b*QM;best=None
                for px0,ln in zip(s.piv,s.len):
                    r=math.hypot(px0-x,q+.02);th=math.degrees(math.atan2(q+.02,px0-x))
                    if .10<r<ln and 3<=th<=100:best=(th-3)/97 if best is None else min(best,(th-3)/97)
                d=min([max(math.hypot(px0-x,q+.02)-ln+.02,(math.degrees(math.atan2(q+.02,px0-x))-99)/57*math.hypot(px0-x,q+.02)) for px0,ln in zip(s.piv,s.len)]);ps.append(math.acos(1-2*max(0,min(1,best)))/math.pi if best is not None else 1.);sl.append(max(d,.02-q*1.0))
            s.out=sheet('GLASS_OUT',-.007,s._outmat(),(('pas',ps),('slush',sl)))
        else:s.out=sheet('GLASS_OUT',-.007,s._outmat(),(('pas',[1.]*len(v)),('slush',[-.05]*len(v))))

        m,t=_mat('GLASS_DROP');out=t.n('OutputMaterial');gl=t.n('BsdfGlass');gl.inputs['IOR'].default_value=1.33;gl.inputs['Roughness'].default_value=0;m.node_tree.links.new(gl.outputs[0],out.inputs[0])
        MS=[]
        for k in range(5):
            bm=bmesh.new();bmesh.ops.create_icosphere(bm,subdivisions=3,radius=1);rr=random.Random(k)
            for p in bm.verts:
                c=p.co;t_=c.y;e=1+.16*noise.noise(c*1.3+V((k*7,0,0)));c.x*=e*(1-.22*max(0,t_));c.y*=e*(1+.28*max(0,t_));c.z=max(c.z,-.05)*.62
            me=D.meshes.new(f'GDROP{k}');bm.to_mesh(me);bm.free();me.polygons.foreach_set('use_smooth',[True]*len(me.polygons));me.materials.append(m);MS.append(me)
        rot=Matrix((V((1,0,0)),NRM.cross(V((1,0,0))),NRM)).transposed().to_quaternion();s.dropobj=[]
        for i,(x,K,r) in enumerate(drops):
            o=D.objects.new('GDROP',MS[i%5]);S.collection.objects.link(o);o.parent=s.van;o.rotation_mode='QUATERNION';o.rotation_quaternion=rot;o.visible_shadow=False;f0=K[0][0];s.dropobj.append(o)
            for f,k in((f0,0),(f0+26,1)):o.scale=(r*k,r*k*1.12,r*k);o.keyframe_insert('scale',frame=f)
            FF={f0}
            for (fa,qa),(fb,qb) in zip(K,K[1:]):FF|={fb} if qa==qb else {fb,*np.arange(fa,fb,3).tolist()}
            for f in sorted(FF):
                j=max(0,sum(1 for k in K if k[0]<=f)-1);q=K[j][1] if j>=len(K)-1 else K[j][1]+(K[j+1][1]-K[j][1])*(f-K[j][0])/max(1e-6,K[j+1][0]-K[j][0]);o.location=s.pq(x+wob(x,q),q,.0042);o.keyframe_insert('location',frame=f)
            _lin(o)
        print('风挡：水珠',len(drops),'哈气',len(s.B));return s
    def _pos(s,t):
        U=t.n('UVMap',uv_map='UV');q=t.v('MULTIPLY',U.outputs[0],(-2*XM,QM,0));return U,t.v('ADD',q,(XM,0,0))
    def _fogmat(s,im):
        m,t=_mat('GLASS_FOG');now=t.now();U,p=s._pos(t);big=t.noise(p,5.5,6,.6);mid=t.noise(p,34,5,.6);fin=t.noise(p,420,3,.6)
        a=t.v('SCALE',t.v('SUBTRACT',t.noise(p,190,2,out=1),(.5,.5,.5)));a.node.inputs['Scale'].default_value=.0030;I=t.n('TexImage',image=im,extension='EXTEND');t.put(I.inputs[0],t.v('ADD',U.outputs[0],a));sp=t.n('SeparateColor');t.put(sp.inputs[0],I.outputs[0])
        T0=t.m('SUBTRACT',t.m('MULTIPLY',sp.outputs[1],1000.),50.);on=t.r(t.m('SUBTRACT',now,T0),0.,5.);cl=t.m('MULTIPLY',t.r(sp.outputs[0],.02,.98),on);rs=t.m('MULTIPLY',sp.outputs[2],on)
        bs=t.n('Value');o=bs.outputs[0]
        for f,v in s.bk:o.default_value=v;o.keyframe_insert('default_value',frame=f)
        def puff(b):
            x,q,f,r,am,keep,hold,fall=b;d=t.m('ADD',t.v('DISTANCE',p,(x,q,0),out='Value'),t.m('ADD',t.m('MULTIPLY',t.m('SUBTRACT',big,.5),.34),t.m('MULTIPLY',t.m('SUBTRACT',mid,.5),.05)))
            rr=t.r(now,f,f+28.,.01,r);k=t.m('MULTIPLY',t.r(d,rr,t.m('MULTIPLY',rr,.15)),t.r(now,f,f+16.));return t.m('MULTIPLY',k,t.r(now,f+hold,f+hold+fall,am,am*keep))
        last=max([w[2]+w[3]*.8 for w in s.W],default=None);h1=t.m('MULTIPLY',o,t.m('ADD',.35,t.m('MULTIPLY',big,1.5)));h2=None
        for b in s.B:
            k=puff(b)
            if last is not None and b[2]>=last:h2=k if h2 is None else t.m('ADD',h2,k)
            else:h1=t.m('ADD',h1,k)
        E=t.n('Attribute',attribute_name='edge');h1=t.m('MULTIPLY',h1,t.r(E.outputs['Fac'],-.1,.8,.30,1.));keepf=t.m('SUBTRACT',1.,t.m('MULTIPLY',cl,t.m('SUBTRACT',1.,t.m('MULTIPLY',rs,.20))));h=t.m('MULTIPLY',h1,keepf)
        if h2 is not None:h=t.m('ADD',h,h2)
        for x,q,f0,f1,r,sq in s.C:
            e=t.v('MULTIPLY_ADD',p,(1,1/1.0,0),(-x,-q,0));e=t.v('LENGTH',t.v('MULTIPLY',e,(1,QZ*sq,0)),out='Value');e=t.m('ADD',e,t.m('ADD',t.m('MULTIPLY',t.m('SUBTRACT',big,.5),.16),t.m('MULTIPLY',t.m('SUBTRACT',mid,.5),.05)));ro=t.r(now,f0,f1,-.10,r);w=t.r(e,t.m('SUBTRACT',ro,.05),t.m('ADD',ro,.045),0.,1.);h=t.m('MULTIPLY',h,w);rs=t.m('MULTIPLY',rs,t.m('ADD',.12,t.m('MULTIPLY',w,.88)))
        h=t.m('MINIMUM',t.m('MULTIPLY',h,t.m('ADD',.82,t.m('MULTIPLY',fin,.36))),1.2);al=t.m('SUBTRACT',1.,t.m('EXPONENT',t.m('MULTIPLY',h,-4.2)))
        rf=t.n('BsdfRefraction');t.put(rf.inputs['Roughness'],t.r(h,.0,1.,.16,.46));rf.inputs['IOR'].default_value=1.18;rf.inputs['Color'].default_value=(.90,.93,.96,1);tl=t.n('BsdfTranslucent');tl.inputs[0].default_value=(.80,.84,.88,1);df=t.n('BsdfDiffuse');df.inputs[0].default_value=(.80,.84,.88,1)
        fog=t.mix(t.r(h,.08,.9,.14,.62),rf.outputs[0],t.mix(.25,tl.outputs[0],df.outputs[0]));tr=t.n('BsdfTransparent');sh=t.mix(al,tr.outputs[0],fog)

        old=t.r(big,.42,.70);c1=t.m('ADD',t.m('MULTIPLY',t.m('MULTIPLY',t.r(h,.25,.8),old),.50),t.m('ADD',t.m('MULTIPLY',rs,.75),.006));b1,n1,_=t.beads(p,620.,c1);sh=t.mix(b1,sh,t.drop(n1))
        c2=t.m('ADD',t.m('MULTIPLY',t.m('MULTIPLY',t.r(h,.35,.9),old),.16),t.m('MULTIPLY',rs,.20));b2,n2,_=t.beads(p,215.,c2);sh=t.mix(b2,sh,t.drop(n2));out=t.n('OutputMaterial');t.put(out.inputs[0],sh);return m
    def _panemat(s):
        m,t=_mat('GLASS_PANE');U,p=s._pos(t);sm=t.noise(t.v('MULTIPLY',p,(1,3.2,1)),7,7,.68);fr=t.n('Fresnel');fr.inputs[0].default_value=1.4;tr=t.n('BsdfTransparent');tr.inputs[0].default_value=(.90,.95,.93,1);g=t.n('BsdfAnisotropic') if hasattr(bpy.types,'ShaderNodeBsdfAnisotropic') else t.n('BsdfGlossy');g.inputs['Roughness'].default_value=.02
        rf=t.n('BsdfRefraction');rf.inputs['Roughness'].default_value=.22;rf.inputs['IOR'].default_value=1.1;film=t.mix(t.m('MULTIPLY',t.r(sm,.48,.75),.06),tr.outputs[0],rf.outputs[0]);out=t.n('OutputMaterial');t.put(out.inputs[0],t.mix(t.m('MULTIPLY',fr.outputs[0],.8),film,g.outputs[0]));return m
    def _outmat(s):
        m,t=_mat('GLASS_OUT');now=t.now();U,p=s._pos(t);P_,pk,sw,ln=s.wp or (200,0,18,.8);at=lambda n:t.n('Attribute',attribute_name=n).outputs['Fac']
        ph=t.m('ADD',t.m('SUBTRACT',now,float(s.phase0 if s.wp else 0)),t.m('MULTIPLY',at('pas'),-(sw*1.)));cyc=t.m('DIVIDE',ph,float(P_));k=t.m('FLOOR',cyc);tau=t.m('SUBTRACT',cyc,k);W=t.m('ADD',t.m('MULTIPLY',k,3.71),.13);dens=t.m('MULTIPLY',tau,s.snow)
        tr=t.n('BsdfTransparent');b0,n0,_=t.beads(p,330.,t.m('MULTIPLY',dens,.34),W);sh=t.mix(b0,tr.outputs[0],t.drop(n0));b1,n1,c1=t.beads(p,95.,t.m('MULTIPLY',dens,.24),W,.10,.30)
        ws=t.n('BsdfDiffuse');ws.inputs[0].default_value=(.78,.81,.86,1);wt=t.n('BsdfTranslucent');wt.inputs[0].default_value=(.78,.81,.86,1);wh=t.mix(.45,ws.outputs[0],wt.outputs[0]);melt=t.r(tau,t.m('MULTIPLY',c1,.9),t.m('ADD',t.m('MULTIPLY',c1,.9),.35));sh=t.mix(b1,sh,t.mix(melt,wh,t.drop(n1)))
        ng=t.noise(p,17,7,.66);sl=t.m('ADD',at('slush'),t.m('MULTIPLY',t.m('SUBTRACT',ng,.5),.16));sa=t.m('MULTIPLY',t.r(sl,.004,.030),min(1,s.snow*1.6));sh=t.mix(sa,sh,wh);out=t.n('OutputMaterial');t.put(out.inputs[0],sh);return m
    def _wipers(s):
        P_,pk,sw,ln=s.wp;S=bpy.context.scene;s.piv=(.66,-.06);s.len=(ln,ln*.86);s.phase0=pk-P_*math.ceil((pk+P_)/P_)+4;m,t=_mat('GLASS_WIPER');b=t.n('BsdfPrincipled');b.inputs['Base Color'].default_value=(.011,.011,.012,1);b.inputs['Roughness'].default_value=.42;o_=t.n('OutputMaterial');t.put(o_.inputs[0],b.outputs[0]);J=30;U=60
        sec=[(-.0045,.002),(.0045,.002),(.0035,.012),(-.0035,.012)]
        for n,x0,ln in zip(('GLASS_WIPER_L','GLASS_WIPER_R'),s.piv,s.len):
            PH=[]
            for a in range(J+1):
                th=math.radians(3+97*a/J);vs=[]
                def ring(r,wd,h0,h1,side=0):
                    for sx,_h in sec:
                        d=sx/.0045*wd+side;h=h0 if _h<.005 else h1;x=x0-r*math.cos(th)+d*math.sin(th);q=-.02+r*math.sin(th)+d*math.cos(th);vs.append(s.pt(max(-1,min(1,x)),Z0+q*QZ,-.008-h))
                for i in range(U+1):ring(.13+(ln-.13)*i/U,.0042,.001,.010)
                for i in range(U+1):
                    r=.15+(ln-.17)*i/U;c=abs(math.sin(i/U*math.pi*4));ring(r,.0058,.012+.007*c,.019+.010*c+.012*math.sin(i/U*math.pi))
                for i in range(U+1):r=.0+(.13+(ln-.13)*.5)*i/U;ring(r,.013-.005*i/U,.034+.004*math.sin(i*.2),.046-.006*i/U,.010*(1-i/U))
                PH.append(vs)
            F=[]
            for g in range(3):
                b0=g*(U+1)*4
                for i in range(U):F+=[(b0+4*i+k,b0+4*i+(k+1)%4,b0+4*i+4+(k+1)%4,b0+4*i+4+k) for k in range(4)]
                F+=[(b0,b0+1,b0+2,b0+3),(b0+U*4+3,b0+U*4+2,b0+U*4+1,b0+U*4)]
            me=D.meshes.new(n);me.from_pydata(PH[0],[],F);me.materials.append(m);o=D.objects.new(n,me);S.collection.objects.link(o);o.parent=s.van
            for a,vs in enumerate(PH):o.shape_key_add(name=str(a),from_mix=False).data.foreach_set('co',[c for p in vs for c in p])
            ky=me.shape_keys;ky.use_relative=False;t0,t1=ky.key_blocks[0].frame,ky.key_blocks[-1].frame
            for f in range(S.frame_start-1,S.frame_end+2):
                u=(f-s.phase0)%P_;g=u/sw if u<=sw else max(0,1-(u-sw-1)/sw);g=min(1,g);g=.5-.5*math.cos(math.pi*g) if P_>0 else 0;ky.eval_time=t0+(t1-t0)*g;ky.keyframe_insert('eval_time',frame=f)
            _lin(ky)
