"""render script"""
import bpy, math, random
from types import SimpleNamespace
from mathutils import Vector, Matrix
from s02 import link, ease, lerp, hide_until
D=bpy.data; rad=math.radians; PIV=(.03,-.43)
def aim(p,d,e): p=Vector(p); return p+Vector((-math.sin(rad(d))*math.cos(rad(e)),math.cos(rad(d))*math.cos(rad(e)),math.sin(rad(e))))*12
def exhale(f,f0): x=(f-f0)/12; return 0 if x<=0 else 1-(1-min(1,x))**3
class Net:
    """render script"""
    def __init__(s,name): s.m=D.materials.new(name); s.m.use_nodes=True; s.t=s.m.node_tree; s.t.nodes.clear(); s.n=s.t.nodes.new; s.l=s.t.links.new
    def set(s,sock,v):
        if isinstance(v,(int,float,tuple)): sock.default_value=v
        else: s.l(v,sock)
    def M(s,op,*a,clamp=False):
        q=s.n('ShaderNodeMath'); q.operation=op; q.use_clamp=clamp
        for i,v in enumerate(a): s.set(q.inputs[i],v)
        return q.outputs[0]
    def smooth(s,v,a,b,c=0,d=1):
        q=s.n('ShaderNodeMapRange'); q.interpolation_type='SMOOTHSTEP'; s.l(v,q.inputs[0])
        for i,x in enumerate((a,b,c,d)): q.inputs[i+1].default_value=x
        return q.outputs[0]
    def noise(s,vec,scale,detail=4,rough=.55,loc=(0,0,0),sc=(1,1,1)):
        mp=s.n('ShaderNodeMapping'); s.l(vec,mp.inputs[0]); mp.inputs['Location'].default_value=loc; mp.inputs['Scale'].default_value=sc
        q=s.n('ShaderNodeTexNoise'); q.inputs['Scale'].default_value=scale; q.inputs['Detail'].default_value=detail; q.inputs['Roughness'].default_value=rough; s.l(mp.outputs[0],q.inputs['Vector']); return q.outputs[0]
    def value(s,vals):
        q=s.n('ShaderNodeValue'); o=q.outputs[0]; last=None
        for f,v in enumerate(vals,1):
            if last is None or abs(v-last)>1e-5 or f==len(vals) or (f<len(vals) and abs(vals[f]-v)>1e-5): o.default_value=v; o.keyframe_insert('default_value',frame=f)
            last=v
        return o

def wig(k):
    """render script"""
    q=random.Random(500+k); return [(q.uniform(.0022,.0042),q.uniform(38,60),q.uniform(0,6)),(q.uniform(.0007,.0016),q.uniform(110,190),q.uniform(0,6))],q.choice((3,4,5))
def wx(k,y): return sum(a*math.sin(w*y+p) for a,w,p in wig(k)[0])
def crawl(k,f0,N,f):
    """render script"""
    u=max(0,min(1,(f-f0)/(N+12-f0)))**.8; n=wig(k)[1]; return u-math.sin(2*math.pi*n*u)*.92/(2*math.pi*n)
def build(GL,N,pose,PUFF,SWEEP,RUNS,FINGERS,origin,seed=77):
    bpy.context.view_layer.update(); Gi=GL.matrix_world.inverted()
    def glass(p,d,e):
        v=(aim((0,0,0),d,e)).normalized(); h,q,n,_=GL.ray_cast(Gi@Vector(p),(Gi.to_3x3()@v).normalized()); assert h,('no glass',d,e)
        return GL.matrix_world@q
    def gframe(p,d,e):
        a,b,c=glass(p,d,e),glass(p,d-1.5,e),glass(p,d,e+1.5)
        z=(b-a).cross(c-a).normalized()
        if z.y>0: z=-z
        x=Vector((-z.y,z.x,0)).normalized(); y=z.cross(x).normalized(); return Matrix((x,y,z)).transposed()
    P0=pose(origin[0]); FO=glass(P0,*origin[1:]); FB=gframe(P0,*origin[1:]); FM=Matrix.Translation(FO)@FB.to_4x4(); FI=FM.inverted()
    def on_glass(f,d,e): q=FI@glass(pose(f),d,e); return q.x,q.y
    def fog_material(name,first):
        g=Net(name); M=g.M; tc=g.n('ShaderNodeTexCoord').outputs['Object']; sp=g.n('ShaderNodeSeparateXYZ'); g.l(tc,sp.inputs[0]); X,Y=sp.outputs[0],sp.outputs[1]
        big=M('SUBTRACT',g.noise(tc,9,5,.6),.5); mid=M('SUBTRACT',g.noise(tc,42,4,.6,(3,1,0)),.5); wob=M('ADD',M('MULTIPLY',big,.11),M('MULTIPLY',mid,.030)); clear=None
        for i,(f0,d,e,r) in enumerate(PUFF):
            cx,cy=on_glass(f0,d,e); keep=.42 if f0<100 else .30 if f0<200 else .15 if f0<300 else .02
            rr=[]; st=[]
            for f in range(1,N+1):
                swell=sum(.075*exhale(f,q[0])*(1-ease(q[0]+8,q[0]+26,f)) for q in PUFF if q[0]>f0)
                rr.append(r*(.22+.78*exhale(f,f0))*(1-.13*ease(f0+14,f0+75,f))*(1+swell)); st.append(ease(f0-1,f0+6,f)*(1-keep*ease(f0+16,f0+90,f)))
            dx,dy=M('SUBTRACT',X,cx),M('MULTIPLY',M('SUBTRACT',Y,cy),.80); dist=M('SQRT',M('ADD',M('MULTIPLY',dx,dx),M('MULTIPLY',dy,dy)))
            edge=M('ADD',M('SUBTRACT',g.value(rr),dist),wob); a=M('MULTIPLY',g.smooth(edge,-.030,.055),g.value(st)); c=M('SUBTRACT',1,a); clear=c if clear is None else M('MULTIPLY',clear,c)
        base=M('ADD',M('MAXIMUM',g.smooth(M('ADD',Y,wob),-.085,-.21,0,.55),g.smooth(M('ADD',M('ABSOLUTE',M('SUBTRACT',X,.02)),M('MULTIPLY',wob,1.6)),.16,.34,0,.42)),M('MULTIPLY',g.smooth(big,-.05,.25),.08))
        wx,wy=M('SUBTRACT',X,.42),M('ADD',Y,.62); wr=M('SQRT',M('ADD',M('MULTIPLY',wx,wx),M('MULTIPLY',wy,wy))); wc=g.n('ShaderNodeCombineXYZ'); g.l(M('MULTIPLY',M('ARCTAN2',wx,wy),1.1),wc.inputs[0]); g.l(M('MULTIPLY',wr,120),wc.inputs[1]); base=M('ADD',base,M('MULTIPLY',g.smooth(g.noise(wc.outputs[0],1,4,.65),.52,.78),.13))
        for fx,fy,ro,sz in FINGERS:
            c_,s_=math.cos(ro),math.sin(ro); ax,ay=M('SUBTRACT',X,fx),M('SUBTRACT',Y,fy); u=M('ADD',M('MULTIPLY',ax,c_),M('MULTIPLY',ay,s_)); v=M('MULTIPLY',M('SUBTRACT',M('MULTIPLY',ay,c_),M('MULTIPLY',ax,s_)),.70)
            ov=M('SQRT',M('ADD',M('MULTIPLY',u,u),M('MULTIPLY',v,v))); wh=M('SQRT',M('ADD',M('MULTIPLY',u,u),M('POWER',M('ADD',v,sz*.25),2))); rid=M('ADD',M('MULTIPLY',M('SINE',M('ADD',M('MULTIPLY',wh,6800),M('MULTIPLY',mid,9))),.5),.5)
            base=M('ADD',base,M('MULTIPLY',M('MULTIPLY',g.smooth(ov,sz,sz*.8),M('ADD',.35,M('MULTIPLY',rid,.65))),M('ADD',.20,M('MULTIPLY',mid,.5))))
        base=M('MULTIPLY',base,1,clamp=True); clear=M('MULTIPLY',clear,M('SUBTRACT',1,base)); thick=M('SUBTRACT',1,clear)

        vo=g.n('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value=1500; g.l(tc,vo.inputs['Vector']); vb=g.n('ShaderNodeTexVoronoi'); vb.inputs['Scale'].default_value=240; g.l(tc,vb.inputs['Vector'])
        drop=g.smooth(M('SUBTRACT',vo.outputs['Distance'],M('MULTIPLY',thick,.62)),.10,-.10); fogv=M('MULTIPLY',thick,M('ADD',.62,M('MULTIPLY',drop,.38))); bead=M('MULTIPLY',g.smooth(vb.outputs['Distance'],.30,.16),g.smooth(M('ADD',thick,M('MULTIPLY',mid,.5)),.72,.98))
        fogv=M('MULTIPLY',fogv,M('SUBTRACT',1,M('MULTIPLY',bead,.60)))

        spark=None
        for sc_,keep_,amp in ((820,.10,1.0),(430,.38,1.0),(240,.55,.9)):
            v_=g.n('ShaderNodeTexVoronoi'); v_.inputs['Scale'].default_value=sc_; g.l(tc,v_.inputs['Vector']); c_=g.n('ShaderNodeSeparateXYZ'); g.l(v_.outputs['Color'],c_.inputs[0]); p_=g.n('ShaderNodeSeparateXYZ'); g.l(v_.outputs['Position'],p_.inputs[0])
            size=M('MULTIPLY',g.smooth(c_.outputs[0],keep_,1,.10,.46),g.smooth(M('ADD',thick,M('MULTIPLY',mid,.6)),.35,.85)); inn=M('SUBTRACT',size,v_.outputs['Distance'])
            low=M('MULTIPLY',M('ADD',M('MULTIPLY',M('SUBTRACT',X,p_.outputs[0]),.55),M('MULTIPLY',M('SUBTRACT',Y,p_.outputs[1]),-.83)),sc_); cre=M('MULTIPLY',M('MULTIPLY',g.smooth(inn,0,.07),g.smooth(low,.03,.20)),amp); body_=M('MULTIPLY',g.smooth(inn,0,.06),amp)
            spark=cre if spark is None else M('MAXIMUM',spark,cre); fogv=M('MULTIPLY',fogv,M('SUBTRACT',1,M('MULTIPLY',body_,.45)))

        run=None; rim=None
        for k_,(x,y0,ln,f0,w) in enumerate(RUNS):
            tip=g.value([y0-ln*crawl(k_,f0,N,f) for f in range(1,N+1)]); off=X
            for a_,w_,p_ in wig(k_)[0]: off=M('SUBTRACT',off,M('MULTIPLY',M('SINE',M('ADD',M('MULTIPLY',Y,w_),p_)),a_))
            xx=M('SUBTRACT',M('ABSOLUTE',M('SUBTRACT',off,x)),M('MULTIPLY',mid,w*1.6))
            z=M('MULTIPLY',g.smooth(xx,w*1.5,w*.8),M('MULTIPLY',g.smooth(M('SUBTRACT',Y,tip),0,.002),g.smooth(M('SUBTRACT',y0,Y),0,.012))); z=M('MULTIPLY',z,g.value([ease(f0,f0+3,f) for f in range(1,N+1)])); run=z if run is None else M('MAXIMUM',run,z)
            e_=M('MULTIPLY',M('MULTIPLY',M('MULTIPLY',z,M('SUBTRACT',1,z)),4),g.smooth(M('SUBTRACT',off,x),-w,w,.45,1)); rim=e_ if rim is None else M('MAXIMUM',rim,e_)
        fogv=M('MULTIPLY',fogv,M('SUBTRACT',1,M('MULTIPLY',run,.55)))

        px,py=M('SUBTRACT',X,PIV[0]),M('SUBTRACT',Y,PIV[1]); rad_=M('SQRT',M('ADD',M('MULTIPLY',px,px),M('MULTIPLY',py,py))); th=M('ARCTAN2',px,py); cmb=g.n('ShaderNodeCombineXYZ'); g.l(M('MULTIPLY',th,1.6),cmb.inputs[0]); g.l(M('MULTIPLY',rad_,150),cmb.inputs[1])
        thread=g.noise(cmb.outputs[0],1,3,.6); fold=g.noise(cmb.outputs[0],.28,2,.5,(7,3,0)); film=None; ridge=None
        for i,(r,w,a0,a1,f0,f1) in enumerate(SWEEP):
            sg=1 if a1>a0 else -1; pr=g.value([rad(lerp(a0-sg*8,a1,ease(f0,f1,f)**.8)) for f in range(1,N+1)])
            band=M('ADD',M('SUBTRACT',w,M('ABSOLUTE',M('SUBTRACT',M('ADD',rad_,M('MULTIPLY',M('SINE',M('ADD',M('MULTIPLY',th,5),0 if i>1 else i*2.0)),.010)),r))),M('ADD',M('MULTIPLY',mid,min(.030,w*1.6)),M('MULTIPLY',M('SUBTRACT',fold,.5),min(.014,w*.7))))
            ahead=M('ADD',M('MULTIPLY',M('SUBTRACT',pr,th),sg*r),M('ADD',M('MULTIPLY',big,.05),M('MULTIPLY',M('SUBTRACT',fold,.5),.020))); start=M('ADD',M('MULTIPLY',M('SUBTRACT',th,rad(a0)),sg*r),M('MULTIPLY',big,.06))
            on=g.value([float(f>=f0) for f in range(1,N+1)]); lim=M('MINIMUM',M('MINIMUM',band,ahead),start); lift=g.smooth(M('ADD',M('MULTIPLY',M('SUBTRACT',rad(a1),th),sg*r),M('ADD',M('MULTIPLY',big,.10),M('MULTIPLY',M('SUBTRACT',fold,.5),.10))),-.005,.085,.0,1); a=M('MULTIPLY',M('MULTIPLY',g.smooth(lim,-.002,.007),on),lift); b=M('MULTIPLY',M('MULTIPLY',M('MULTIPLY',g.smooth(lim,-.012,-.003),g.smooth(lim,.004,-.001)),on),lift)
            film=a if film is None else M('MAXIMUM',film,a); ridge=b if ridge is None else M('MULTIPLY',M('MAXIMUM',ridge,b),M('SUBTRACT',1,a))
        left=M('ADD',.012,M('ADD',M('MULTIPLY',g.smooth(thread,.57,.76),.13),M('MULTIPLY',g.smooth(fold,.54,.70),.20))); fogv=M('ADD',M('MULTIPLY',fogv,M('SUBTRACT',1,film)),M('MULTIPLY',M('MULTIPLY',film,left),thick)); gone=M('SUBTRACT',1,film); lit=M('MULTIPLY',M('MAXIMUM',spark,rim),gone); fogv=M('MAXIMUM',M('MULTIPLY',fogv,1,clamp=True),M('MULTIPLY',lit,.9))
        tr=g.n('ShaderNodeBsdfTransparent'); rf=g.n('ShaderNodeBsdfRefraction'); rf.inputs['Color'].default_value=(.93,.95,.97,1); rf.inputs['IOR'].default_value=1.05; g.set(rf.inputs['Roughness'],M('MULTIPLY',M('ADD',.45,M('MULTIPLY',thick,.45)),M('SUBTRACT',1,M('MULTIPLY',run,.70))))
        body=rf.outputs[0]
        if first:
            bp=g.n('ShaderNodeBump'); bp.inputs['Strength'].default_value=.5; bp.inputs['Distance'].default_value=.0012; g.l(M('ADD',M('MULTIPLY',bead,1),M('ADD',M('MULTIPLY',ridge,1.2),run)),bp.inputs['Height'])
            tl=g.n('ShaderNodeBsdfTranslucent'); tl.inputs[0].default_value=(.80,.84,.88,1); df=g.n('ShaderNodeBsdfDiffuse'); df.inputs[0].default_value=(.62,.66,.70,1); mm=g.n('ShaderNodeMixShader'); mm.inputs[0].default_value=.45; g.l(tl.outputs[0],mm.inputs[1]); g.l(df.outputs[0],mm.inputs[2])
            q=g.n('ShaderNodeMixShader'); g.l(M('MULTIPLY',thick,M('SUBTRACT',.46,M('MULTIPLY',bead,.25))),q.inputs[0]); g.l(body,q.inputs[1]); g.l(mm.outputs[0],q.inputs[2]); body=q.outputs[0]
            gl=g.n('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value=.12; g.l(bp.outputs[0],gl.inputs['Normal']); q=g.n('ShaderNodeMixShader'); g.l(M('MULTIPLY',M('MAXIMUM',bead,M('MAXIMUM',ridge,run)),.10),q.inputs[0]); g.l(body,q.inputs[1]); g.l(gl.outputs[0],q.inputs[2]); body=q.outputs[0]
        if first:
            hi=g.n('ShaderNodeBsdfTranslucent'); hi.inputs[0].default_value=(2.6,2.5,2.4,1); q=g.n('ShaderNodeMixShader'); g.l(M('MULTIPLY',lit,.75),q.inputs[0]); g.l(body,q.inputs[1]); g.l(hi.outputs[0],q.inputs[2]); body=q.outputs[0]
        mx=g.n('ShaderNodeMixShader'); g.l(M('MAXIMUM',fogv,M('MULTIPLY',ridge,.75)),mx.inputs[0]); g.l(tr.outputs[0],mx.inputs[1]); g.l(body,mx.inputs[2]); ou=g.n('ShaderNodeOutputMaterial'); g.l(mx.outputs[0],ou.inputs[0]); return g.m
    def sheet(name,off,flip,m):
        W3=GL.matrix_world; nr=W3.to_3x3(); vs=[]
        for v in GL.data.vertices:
            n=(nr@v.normal).normalized(); n=n if n.y<0 else -n; vs.append(FI@(W3@v.co+n*off))
        fs=[tuple(p.vertices) for p in GL.data.polygons]; a,b,c=(vs[i] for i in fs[0][:3]); up=(b-a).cross(c-a).z>0
        if up==flip: fs=[f[::-1] for f in fs]
        me=D.meshes.new(name); me.from_pydata([tuple(v) for v in vs],[],fs); me.materials.append(m)
        for p in me.polygons: p.use_smooth=True
        o=link(D.objects.new(name,me)); o.matrix_world=FM; o.visible_shadow=False; return o
    sheet('breath_film_a',.0075,False,fog_material('breath_a',True)); sheet('breath_film_b',.0045,True,fog_material('breath_b',False))

    wat=D.materials.new('breath_drop'); wat.use_nodes=True; b_=next(n for n in wat.node_tree.nodes if n.type=='BSDF_PRINCIPLED').inputs; b_['Transmission Weight'].default_value=1; b_['IOR'].default_value=1.33; b_['Roughness'].default_value=.02; b_['Base Color'].default_value=(.97,.98,1,1)

    nt=wat.node_tree; pb=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED'); ou=next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL'); ge=nt.nodes.new('ShaderNodeNewGeometry'); dt=nt.nodes.new('ShaderNodeVectorMath'); dt.operation='DOT_PRODUCT'; nt.links.new(ge.outputs['Normal'],dt.inputs[0]); dt.inputs[1].default_value=tuple(FB.col[0]*.6-FB.col[1]*.8)
    mr=nt.nodes.new('ShaderNodeMapRange'); mr.interpolation_type='SMOOTHSTEP'; nt.links.new(dt.outputs['Value'],mr.inputs[0]); mr.inputs[1].default_value=.15; mr.inputs[2].default_value=.65; mr.inputs[4].default_value=.75; hl=nt.nodes.new('ShaderNodeBsdfTranslucent'); hl.inputs[0].default_value=(3.0,2.9,2.8,1); mx=nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(mr.outputs[0],mx.inputs[0]); nt.links.new(pb.outputs[0],mx.inputs[1]); nt.links.new(hl.outputs[0],mx.inputs[2]); nt.links.new(mx.outputs[0],ou.inputs[0])
    def dome(c,rx,ry,r):
        vs=[]; fs=[]; k=9
        for a,h in ((1,0),(.94,.22),(.72,.46),(.38,.62)):
            for i in range(k): t=2*math.pi*i/k; w=1+.10*math.sin(2*t+r); vs.append((c[0]+rx*a*w*math.cos(t),c[1]+ry*a*w*math.sin(t),c[2]+rx*h))
        vs.append((c[0],c[1],c[2]+rx*.68))
        for j_ in range(3):
            for i in range(k): fs.append((j_*k+i,j_*k+(i+1)%k,(j_+1)*k+(i+1)%k,(j_+1)*k+i))
        fs+=[(3*k+i,3*k+(i+1)%k,4*k) for i in range(k)]; return vs,fs
    def surf(x,y):
        p=FM@Vector((x,y,.5)); d_=-(FM.to_3x3()@Vector((0,0,1))); h,q,n,_=GL.ray_cast(Gi@p,(Gi.to_3x3()@d_).normalized()); return (FI@(GL.matrix_world@q)).z+.0085 if h else None
    def swept(x,y):
        px,py=x-PIV[0],y-PIV[1]; rr,th=math.hypot(px,py),math.degrees(math.atan2(px,py))
        for r,w,a0,a1,f0,f1 in SWEEP:
            if abs(rr-r)<w+.004 and min(a0,a1)-2<th<max(a0,a1)+4: return f0+(f1-f0)*max(0,min(1,(th-a0)/(a1-a0)))**.9
    GR={}; Q=random.Random(seed)
    def add(x,y,size,f0,ry=1):
        z=surf(x,y)
        if z is None: return
        t=swept(x,y); key=(f0,None if t is None else int(t//6)*6); GR.setdefault(key,[]).append(((x,y,z),size,size*ry*Q.uniform(1.0,1.35),Q.uniform(0,6)))
    for f0,d,e,r_ in PUFF:
        cx,cy=on_glass(f0,d,e)
        for _ in range(int(17000*r_*r_)+30):
            a=Q.uniform(0,6.283); q=r_*Q.random()**.5*.92; add(cx+q*math.cos(a),cy+q*math.sin(a)*1.1,.0005+.0026*Q.random()**3.2,f0+int(Q.random()*2)*11)
    for _ in range(420): add(Q.uniform(-.34,.36),Q.choice((Q.uniform(-.24,.24),Q.uniform(-.24,-.10))),.0005+.0021*Q.random()**3.2,-80)
    for (r,w,a0,a1,f0,f1),sd in zip(SWEEP,(1,-1)):
        for _ in range(420):
            th=rad(lerp(a0,a1,Q.random()*.93)); q=r+sd*(w+.0045+abs(Q.gauss(0,.005))); x,y=PIV[0]+q*math.sin(th),PIV[1]+q*math.cos(th)
            if swept(x,y) is None: add(x,y,.0005+.0019*Q.random()**2.6,int(lerp(f0,f1,(math.degrees(th)-a0)/(a1-a0)))//7*7+4,1.25)
    for k_,(x,y0,ln,f0,w) in enumerate(RUNS):
        v,f=dome((0,0,0),w*1.45,w*2.0,1); me=D.meshes.new('head'); me.from_pydata(v,[],f); me.materials.append(wat)
        for p in me.polygons: p.use_smooth=True
        o=link(D.objects.new('run_head',me)); o.visible_shadow=False; o.rotation_mode='QUATERNION'; o.rotation_quaternion=FM.to_quaternion()
        for f in range(1,N+1,3):
            y=y0-ln*crawl(k_,f0,N,f); x_=x+wx(k_,y); z=surf(x_,y); z=0 if z is None else z; o.location=FM@Vector((x_,y,z)); o.keyframe_insert('location',frame=f)
        cu=D.curves.new('run','CURVE'); cu.dimensions='3D'; cu.bevel_depth=1; cu.bevel_resolution=2; cu.use_fill_caps=True; sp=cu.splines.new('POLY'); n=70; sp.points.add(n); q=random.Random(900+k_); ph=q.uniform(0,6)
        for i,pt in enumerate(sp.points):
            y=y0-ln*i/n; x_=x+wx(k_,y); z=surf(x_,y); t=.42+.26*math.sin(y*150+ph)+.20*math.sin(y*370+2*ph); pt.co=(x_,y,(0 if z is None else z)-.0004,1); pt.radius=w*max(.10,t)*min(1,i/8+.15)
            if t<.12 and q.random()<.6: add(x_+q.uniform(-1,1)*w*.4,y,w*q.uniform(.3,.55),int(f0+(N-f0)*(i/n)**1.25)//60*60+2)
        cu.materials.append(wat); c=link(D.objects.new('run',cu)); c.matrix_world=FM; c.visible_shadow=False
        for f in range(1,N+1,3): cu.bevel_factor_end=max(.001,crawl(k_,f0,N,f)); cu.keyframe_insert('bevel_factor_end',frame=f)
        if f0>1: hide_until(o,int(f0)); hide_until(c,int(f0))
    for (f0,t1),L_ in GR.items():
        V0=[];V1=[];FS=[]
        for c,rx,ry,q in L_:
            v,f=dome(c,rx,ry,q); k=len(V1); V1+=v; V0+=[c]*len(v); FS+=[tuple(i+k for i in p) for p in f]
        me=D.meshes.new('drops'); me.from_pydata(V1,[],FS); me.materials.append(wat)
        for p in me.polygons: p.use_smooth=True
        o=link(D.objects.new('drops',me)); o.matrix_world=FM; o.visible_shadow=False
        if f0>1 or t1:
            o.shape_key_add(name='full'); kb=o.shape_key_add(name='none')
            for i,v in enumerate(V0): kb.data[i].co=v
            ks=[(max(1,f0+4),1),(f0+34,.25),(f0+140,0)] if f0>1 else [(1,0)]
            if t1: ks=[x for x in ks if x[0]<t1-1]; ks+=[(t1-1,ks[-1][1] if ks else 1),(t1,1)]
            for f,v in ks: kb.value=v; kb.keyframe_insert('value',frame=f)
    return SimpleNamespace(glass=glass,gframe=gframe,on_glass=on_glass,surf=surf,matrix=FM)
