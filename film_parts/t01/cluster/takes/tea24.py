"""render script"""
import bpy,math,random,os
from mathutils import Vector as V, Matrix, Quaternion, Euler, noise
H=os.path.dirname(os.path.abspath(__file__)); TEX=os.path.join(H,'tea24_tex'); O=bpy.data.objects; pi=math.pi
B=V((.17,10.37,.735)); TZ=.0545; RIM=.0585
def link(o,p=None): bpy.context.scene.collection.objects.link(o); o.parent=p; return o
def bsdf(m): return next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
def img(n,cs='sRGB'):
    i=bpy.data.images.load(os.path.join(TEX,n),check_existing=True); i.colorspace_settings.name=cs; return i
class G:
    def __init__(s,name):
        s.m=bpy.data.materials.new(name); s.m.use_nodes=True; s.N=s.m.node_tree.nodes; s.L=s.m.node_tree.links; s.p=bsdf(s.m).inputs; s.out=next(n for n in s.N if n.type=='OUTPUT_MATERIAL'); s.tc=s.n('TexCoord')
    def n(s,t): return s.N.new('ShaderNode'+t)
    def put(s,v,i):
        if isinstance(v,(int,float)): i.default_value=v
        elif isinstance(v,tuple): i.default_value=(*v,1) if len(v)==3 and len(i.default_value)==4 else v
        else: s.L.new(v,i)
    def ma(s,op,a,b=0.,c=None,clamp=False):
        q=s.n('Math'); q.operation=op; q.use_clamp=clamp; [s.put(v,q.inputs[i]) for i,v in enumerate((a,b,c)) if v is not None]; return q.outputs[0]
    def mix(s,f,a,b,mode='MIX'): q=s.n('Mix'); q.data_type='RGBA'; q.blend_type=mode; s.put(f,q.inputs[0]); s.put(a,q.inputs[6]); s.put(b,q.inputs[7]); return q.outputs[2]
    def noise(s,sc,det=5,rough=.6,dist=0,vec=None,stretch=None):
        q=s.n('TexNoise'); q.inputs['Scale'].default_value=sc; q.inputs['Detail'].default_value=det; q.inputs['Roughness'].default_value=rough; q.inputs['Distortion'].default_value=dist; v=vec or s.tc.outputs['Object']
        if stretch: mp=s.n('Mapping'); mp.inputs['Scale'].default_value=stretch; s.L.new(v,mp.inputs[0]); v=mp.outputs[0]
        s.L.new(v,q.inputs['Vector']); return q.outputs[0]
    def ramp(s,x,a,b,c=0.,d=1.): q=s.n('MapRange'); q.interpolation_type='SMOOTHSTEP'; s.put(x,q.inputs[0]); [setattr(q.inputs[i+1],'default_value',v) for i,v in enumerate((a,b,c,d))]; return q.outputs[0]
    def tex(s,im,vec,ext='REPEAT'): q=s.n('TexImage'); q.image=im; q.extension=ext; s.L.new(vec,q.inputs[0]); return q.outputs[0]
    def bump(s,h,st,d,nrm=None): q=s.n('Bump'); q.inputs['Strength'].default_value=st; q.inputs['Distance'].default_value=d; s.L.new(h,q.inputs['Height']); nrm and s.L.new(nrm,q.inputs['Normal']); return q.outputs[0]
def spline(P,k=5):
    out=[]
    for i in range(len(P)-1):
        p0,p1,p2,p3=[V(P[min(max(j,0),len(P)-1)]) for j in(i-1,i,i+1,i+2)]
        for a in range(k): u=a/k; out.append(.5*((2*p1)+(p2-p0)*u+(2*p0-5*p1+4*p2-p3)*u*u+(3*p1-p0-3*p2+p3)*u**3))
    return out+[V(P[-1])]
def lathe(name,P,m,par=None,seg=160,seed=1,wob=.0045,uvz=(0,.058)):
    """render script"""
    pts=spline(P); vs=[];fs=[]; n=len(pts)
    for k in range(seg):
        a=2*pi*k/seg
        for r,z in pts:
            w=noise.noise(V((math.cos(a)*1.1+seed*9,math.sin(a)*1.1,z*30))); w2=noise.noise(V((math.cos(a)*.8,math.sin(a)*.8+seed*5,3)))
            rr=r*(1+wob*w); vs.append((rr*math.cos(a),rr*math.sin(a),z+.0007*w2*min(1,z/.03)))
    for k in range(seg):
        for i in range(n-1): a,b=k*n+i,((k+1)%seg)*n+i; fs.append((a,b,b+1,a+1))
    me=bpy.data.meshes.new(name); me.from_pydata(vs,[],fs); uv=me.uv_layers.new(name='UVMap');
    for p in me.polygons:
        p.use_smooth=True; k=p.index//(n-1)
        for li in p.loop_indices: vi=me.loops[li].vertex_index; kk=vi//n; kk=seg if (k==seg-1 and kk==0) else kk; uv.data[li].uv=(kk/seg,(vs[vi][2]-uvz[0])/(uvz[1]-uvz[0]))
    me.materials.append(m); me.validate(); return link(bpy.data.objects.new(name,me),par)
def porcelain(name,print_=True,stain=None,rep=4):
    """render script"""
    g=G(name); uv=g.tc.outputs['UV']; ob=g.tc.outputs['Object']; sp=g.n('SeparateXYZ'); g.L.new(ob,sp.inputs[0]); x,y,z=sp.outputs; r=g.ma('SQRT',g.ma('ADD',g.ma('MULTIPLY',x,x),g.ma('MULTIPLY',y,y)))
    mp=g.n('Mapping'); mp.inputs['Scale'].default_value=(14,14,14); g.L.new(ob,mp.inputs[0]); q=g.n('TexImage'); q.image=img('glaze.jpg'); q.projection='BOX'; q.projection_blend=.3; g.L.new(mp.outputs[0],q.inputs[0]); gz=g.mix(.55,(.80,.785,.74),q.outputs[0]); base=gz
    big=g.noise(32,5,.6,.5);
    if print_:
        m2=g.n('Mapping'); m2.inputs['Scale'].default_value=(rep,1.55,1); m2.inputs['Location'].default_value=(0,-.38,0); g.L.new(uv,m2.inputs[0]); t=g.tex(img('print.jpg'),m2.outputs[0],'MIRROR'); bw=g.n('RGBToBW'); g.L.new(t,bw.inputs[0]); ge=g.n('NewGeometry'); no=g.n('SeparateXYZ'); g.L.new(ge.outputs['Normal'],no.inputs[0])
        outside=g.ramp(g.ma('ADD',g.ma('MULTIPLY',no.outputs[0],x),g.ma('MULTIPLY',no.outputs[1],y)),.0,.002)
        ink=g.ma('MULTIPLY',g.ma('MULTIPLY',g.ramp(bw.outputs[0],.56,.20),outside),g.ma('MULTIPLY',g.ramp(z,.012,.018),g.ramp(z,.054,.050)))
        base=g.mix(g.ma('MULTIPLY',ink,g.ramp(big,.2,.7,.95,.65)),base,(.030,.060,.20))
        band=g.ma('MULTIPLY',g.ramp(g.ma('ABSOLUTE',g.ma('SUBTRACT',g.ma('ADD',z,g.ma('MULTIPLY',big,.0006)),.0555)),.0007,.0004),outside); base=g.mix(g.ma('MULTIPLY',band,.85),base,(.035,.065,.21))
    fine=g.noise(130,6,.7,1.5)
    if stain:
        s=g.ma('MULTIPLY',g.ramp(g.ma('ABSOLUTE',g.ma('SUBTRACT',g.ma('ADD',z,g.ma('MULTIPLY',g.ma('SUBTRACT',big,.5),stain[1]*1.6)),stain[0])),stain[1],0),g.ramp(fine,.25,.65,.35,.95)); base=g.mix(g.ma('MULTIPLY',s,.75),base,(.20,.085,.022))
    ao=g.n('AmbientOcclusion'); ao.samples=6; ao.inputs['Distance'].default_value=.008; base=g.mix(g.ma('MULTIPLY',g.ramp(ao.outputs['AO'],.75,.25),g.ramp(fine,.3,.6,.4,.9)),base,(.17,.10,.045))
    sk=g.ramp(g.noise(9,4,.6,1),.60,.74); base=g.mix(g.ma('MULTIPLY',sk,.22),base,(.42,.27,.12)); g.L.new(base,g.p['Base Color'])
    g.L.new(g.ma('ADD',.045,g.ma('ADD',g.ma('MULTIPLY',g.ramp(g.noise(21,5,.65,1.2),.48,.75),.17),g.ma('MULTIPLY',sk,.12))),g.p['Roughness'])
    g.p['IOR'].default_value=1.52; g.p['Subsurface Weight'].default_value=.55; g.p['Subsurface Radius'].default_value=(1,.62,.36); g.p['Subsurface Scale'].default_value=.0045
    g.L.new(g.bump(g.noise(75,3,.5),.16,.0010,g.bump(g.noise(900,2,.5),.05,.0002)),g.p['Normal']); return g.m
def liquid(name,edge,mid,rad=None,ior=1.34):
    """render script"""
    g=G(name); N=g.N; N.remove(bsdf(g.m)); tr=g.n('BsdfTransparent'); gl=g.n('BsdfGlossy'); gl.inputs['Roughness'].default_value=.0; fr=g.n('Fresnel'); fr.inputs[0].default_value=ior; mx=g.n('MixShader')
    sp=g.n('SeparateXYZ'); g.L.new(g.tc.outputs['Object'],sp.inputs[0]); r=g.ma('SQRT',g.ma('ADD',g.ma('MULTIPLY',sp.outputs[0],sp.outputs[0]),g.ma('MULTIPLY',sp.outputs[1],sp.outputs[1])))
    if rad: g.L.new(g.mix(g.ramp(r,rad,rad*.55),edge,mid),tr.inputs[0])
    else: tr.inputs[0].default_value=(*edge,1)
    g.L.new(fr.outputs[0],mx.inputs[0]); g.L.new(tr.outputs[0],mx.inputs[1]); g.L.new(gl.outputs[0],mx.inputs[2]); g.L.new(mx.outputs[0],g.out.inputs[0]); g.gl,g.fr,g.x,g.y=gl,fr,sp.outputs[0],sp.outputs[1]; return g
def disc(name,rad,z,m,par,seg=128,men=.0016,up=.0007):
    vs=[(0,0,z)];R_=[rad*.5,rad-men,rad-men*.6,rad-men*.3,rad]; Z_=[0,0,up*.12,up*.42,up]
    for r,h in zip(R_,Z_): vs+=[(r*math.cos(2*pi*i/seg),r*math.sin(2*pi*i/seg),z+h) for i in range(seg)]
    fs=[(0,1+i,1+(i+1)%seg) for i in range(seg)]+[(1+k*seg+i,1+(k+1)*seg+i,1+(k+1)*seg+(i+1)%seg,1+k*seg+(i+1)%seg) for k in range(4) for i in range(seg)]
    me=bpy.data.meshes.new(name); me.from_pydata(vs,[],fs); [setattr(p,'use_smooth',True) for p in me.polygons]; me.materials.append(m); return link(bpy.data.objects.new(name,me),par)
def puddle(x,y,r,seed,m,z=.73512,h=.00042,sx=1.,dry=False):
    """render script"""
    q=random.Random(seed); n=120; A=(.35,.6,.76,.86,.92,.955,.98,1.,1.03,1.08); Zp=(1,.92,.72,.42,.2,.09,.03,.008,.004,.004); vs=[(0,0,h)]; e=[0.]
    for a,b in zip(A,Zp):
        for i in range(n): t=2*pi*i/n; w=1+.34*noise.noise(V((math.cos(t)*1.4+seed*3,math.sin(t)*1.4,1)))+.15*noise.noise(V((math.cos(t)*3.4,math.sin(t)*3.4+seed*7,2)))+.05*noise.noise(V((math.cos(t)*11,math.sin(t)*11+seed,4))); vs.append((r*a*w*sx*math.cos(t),r*a*w*math.sin(t),h*b*(0 if dry else 1)+.00002)); e.append(a)
    R_=len(A); fs=[(0,1+i,1+(i+1)%n) for i in range(n)]+[(1+k*n+i,1+(k+1)*n+i,1+(k+1)*n+(i+1)%n,1+k*n+(i+1)%n) for k in range(R_-1) for i in range(n)]
    me=bpy.data.meshes.new('茶水滩'); me.from_pydata(vs,[],fs); me.attributes.new('e','FLOAT','POINT').data.foreach_set('value',e); [setattr(p,'use_smooth',True) for p in me.polygons]; me.materials.append(m); o=link(bpy.data.objects.new('茶水滩',me)); o.location=(x,y,z); o.rotation_euler.z=q.uniform(0,6); o.visible_shadow=False; return o
def puddlemat(name,wet=True):
    """render script"""
    g=G(name); g.N.remove(bsdf(g.m)); at=g.n('Attribute'); at.attribute_name='e'; e=g.ma('ADD',at.outputs[2],g.ma('MULTIPLY',g.ma('SUBTRACT',g.noise(260,4,.6),.5),.07)); nb=g.noise(70,4,.6)
    body=g.ramp(e,1.0,.80); ring=g.ma('MULTIPLY',g.ma('MULTIPLY',g.ramp(e,.80,.985),g.ramp(e,1.07,.99)),g.ramp(nb,.30,.60,.25,1.)); c=g.mix(g.ma('MULTIPLY',body,1. if wet else g.ramp(nb,.3,.7,.25,.75)),(1.,1.,1.),(.86,.68,.45) if wet else (.95,.90,.82)); c=g.mix(g.ma('MULTIPLY',ring,.42 if wet else .24),c,(.52,.33,.18)); tr=g.n('BsdfTransparent'); g.L.new(c,tr.inputs[0])
    if not wet: g.L.new(tr.outputs[0],g.out.inputs[0]); return g.m
    gl=g.n('BsdfGlossy'); gl.inputs['Roughness'].default_value=.03; fr=g.n('Fresnel'); fr.inputs[0].default_value=1.33; mx=g.n('MixShader'); g.L.new(g.ma('MULTIPLY',fr.outputs[0],g.ramp(e,.965,.86)),mx.inputs[0]); g.L.new(tr.outputs[0],mx.inputs[1]); g.L.new(gl.outputs[0],mx.inputs[2]); g.L.new(mx.outputs[0],g.out.inputs[0]); return g.m
def settle(items,grounds,z=.7351):
    """render script"""
    import numpy as np
    bpy.context.view_layer.update(); GR=[np.array([o.matrix_world@v.co for v in o.data.vertices]) for o in grounds]
    for o in items:
        if o.parent: continue
        P=np.array([o.matrix_world@v.co for v in o.data.vertices]); c=P[:,:2].mean(0); h=z
        for g in GR:
            d=((g[:,:2]-c)**2).sum(1); k=d.argmin()
            if d[k]<.0045**2: h=max(h,float(g[d<.007**2][:,2].max()))
        o.location.z+=h-float(P[:,2].min())
def flower(seed,par):
    """render script"""
    q=random.Random(seed); vs=[];fs=[]
    for ly,(n,l,w,up) in enumerate(((6,.0098,.0040,.10),(5,.0068,.0034,.65))):
        for k in range(n):
            a=(k+.5*ly+q.uniform(-.18,.18))/n*2*pi; ll=l*q.uniform(.75,1.15); b=len(vs); cu=up*q.uniform(.4,1.7); tw=q.uniform(-.5,.5); Z=Matrix.Rotation(a,3,'Z')
            for i in range(9):
                u=i/8; ww=w*math.sin(pi*(.08+.86*u)**.85)*(1 if i<8 else .3)
                for j in range(-2,3): vs.append(Z@V((.0008+ll*u*math.cos(cu*u),j/2*ww,ll*u*math.sin(cu*u)+.0011*(j/2)**2*(1-.3*u)+tw*.0014*u*j/2+ly*.0007+q.uniform(-.00012,.00012))))
            for i in range(8):
                for j in range(4): fs.append((b+5*i+j,b+5*i+5+j,b+5*i+6+j,b+5*i+1+j))
    me=bpy.data.meshes.new('茉莉'); me.from_pydata(vs,[],fs); [setattr(p,'use_smooth',True) for p in me.polygons]; m=bpy.data.materials.get('茶_茉莉')
    if not m: g=G('茶_茉莉'); g.L.new(g.mix(g.ramp(g.noise(260,4,.6),.4,.75),(.80,.74,.55),(.46,.31,.12)),g.p['Base Color']); g.p['Roughness'].default_value=.32; g.p['Subsurface Weight'].default_value=.6; g.p['Subsurface Scale'].default_value=.0015; m=g.m
    me.materials.append(m); return link(bpy.data.objects.new('茉莉',me),par)
def prop(name,loc,rz=0,parts=None,tilt=None):
    import lib24 as K
    r=K.prop(name,loc,rz,parts=parts)
    if tilt: r.rotation_euler=[a+b for a,b in zip(r.rotation_euler,tilt)]
    return r
def wood():
    g=G('茶桌木'); mp=g.n('Mapping'); mp.inputs['Scale'].default_value=(1/.62,)*3; mp.inputs['Rotation'].default_value=(0,0,.03); g.L.new(g.tc.outputs['Object'],mp.inputs[0])
    def T(n,cs): q=g.n('TexImage'); q.image=img(n,cs); q.projection='BOX'; q.projection_blend=.1; g.L.new(mp.outputs[0],q.inputs[0]); return q.outputs[0]
    c=T('wood_table_worn_diff_2k.jpg','sRGB'); r=T('wood_table_worn_rough_2k.jpg','Non-Color'); n=T('wood_table_worn_nor_gl_2k.jpg','Non-Color'); bw=g.n('RGBToBW'); g.L.new(r,bw.inputs[0])
    smear=g.ramp(g.noise(7,5,.62,1.4),.42,.66); wet=g.ramp(g.noise(3.1,4,.55,.8),.54,.62); c=g.mix(1.,c,(.92,.70,.58),'MULTIPLY'); c=g.mix(g.ma('MULTIPLY',wet,.5),c,(.045,.018,.008))
    for x,y,rr,s in((.02,10.20,.031,.8),(.33,10.52,.034,.55),(-.18,10.40,.030,.7),(.045,10.215,.032,.45),(.40,10.12,.055,.5)):
        sp=g.n('SeparateXYZ'); ge=g.n('NewGeometry'); g.L.new(ge.outputs['Position'],sp.inputs[0]); dx,dy=g.ma('SUBTRACT',sp.outputs[0],x),g.ma('SUBTRACT',sp.outputs[1],y); d=g.ma('SQRT',g.ma('ADD',g.ma('MULTIPLY',dx,dx),g.ma('MULTIPLY',dy,dy))); k=g.ma('MULTIPLY',g.ramp(g.ma('ABSOLUTE',g.ma('SUBTRACT',d,rr)),.0022,.0006),g.ramp(g.noise(24,3),.38,.6,0.,s)); c=g.mix(k,c,(.022,.010,.005))
    for x,y,a,l in((.205,10.205,.5,.010),(.06,10.075,2.2,.014),(-.28,10.30,1.1,.011),(.42,10.38,2.8,.009),(.335,10.155,.1,.008)):
        sp=g.n('SeparateXYZ'); ge=g.n('NewGeometry'); g.L.new(ge.outputs['Position'],sp.inputs[0]); dx,dy=g.ma('SUBTRACT',sp.outputs[0],x),g.ma('SUBTRACT',sp.outputs[1],y); p=g.ma('ADD',g.ma('MULTIPLY',dx,math.cos(a)/l),g.ma('MULTIPLY',dy,math.sin(a)/l)); q=g.ma('ADD',g.ma('MULTIPLY',dx,-math.sin(a)/.0042),g.ma('MULTIPLY',dy,math.cos(a)/.0042)); d=g.ma('ADD',g.ma('SQRT',g.ma('ADD',g.ma('MULTIPLY',p,p),g.ma('MULTIPLY',q,q))),g.ma('MULTIPLY',g.ma('SUBTRACT',g.noise(180,4),.5),.7)); c=g.mix(g.ramp(d,1.9,1.0,0,.6),c,(.10,.042,.012)); c=g.mix(g.ramp(d,1.05,.5,0,.95),c,(.008,.006,.005))
    g.L.new(c,g.p['Base Color']); g.L.new(g.ma('SUBTRACT',g.ma('ADD',g.ma('MULTIPLY',bw.outputs[0],.55),g.ma('MULTIPLY',smear,.16)),g.ma('MULTIPLY',wet,.14),clamp=True),g.p['Roughness']); g.p['Coat Weight'].default_value=.28; g.p['Coat Roughness'].default_value=.22
    nm=g.n('NormalMap'); nm.inputs[0].default_value=1.1; nm.space='OBJECT' if False else 'TANGENT'; bh=g.n('RGBToBW'); g.L.new(c,bh.inputs[0]); g.L.new(g.bump(bh.outputs[0],.75,.0016,g.bump(g.noise(420,3,.6,0,None,(1,9,1)),.12,.0004)),g.p['Normal']); g.N.remove(nm); return g.m
def kit():
    """render script"""
    p=os.path.join(H,'..','parts','teatable.blend')
    with bpy.data.libraries.load(p,link=False) as (a,b): b.objects=[n for n in a.objects if n.startswith('TT_')]; b.materials=['茶桌_扫描_桌面']
    for o in b.objects:
        if o.name.startswith('TT_壳'): o.data.name='瓜子壳_网'
    return {o.name:o for o in b.objects},b.materials[0]
def group(KT,tag,at,loc,rz=0,name=None):
    """render script"""
    r=link(bpy.data.objects.new(name or tag,None)); r.location=loc; r.rotation_euler.z=rz
    for n,o in KT.items():
        if n.startswith('TT_'+tag+'_'): c=o.copy(); bpy.context.scene.collection.objects.link(c); c.name='茶桌_'+n[3:]; M=o.matrix_basis.copy(); c.parent=r; c.matrix_basis=Matrix.Translation(-V(at))@M
    return r
def cup(x,y,m,tl,fill=.7,s=1.,rz=0,z=.735):
    r=link(bpy.data.objects.new('小茶杯',None)); r.location=(x,y,z); r.scale=(s,)*3; r.rotation_euler.z=rz
    lathe('杯',[(.004,.0032),(.013,.0036),(.014,.0008),(.0155,.0002),(.0158,.003),(.0215,.010),(.0275,.022),(.0305,.0335),(.0312,.0345),(.0304,.0349),(.0286,.0330),(.0255,.022),(.0195,.0095),(.010,.0055),(.0005,.0050)],m,r,96,seed=int(x*100)%17+2)
    if fill: disc('杯茶',.0195+.0095*fill,.0095+.0215*fill,tl,r,64)
    return r
def table(bowl=True):
    """render script"""
    S=bpy.context.scene; R=random.Random(2414); X={}
    for n in('盖碗','盖碗_盖','茶杯_客1','茶杯_客2','茶杯3','茶杯4','茶杯5','公道杯','茶盘','茶渍圈','茶渍圈.001','茶渍圈.002','电水壶','佟瑶的手机','佟瑶的手机_屏','cigarette_pack_main','账本2'):
        if n in O: O[n].hide_render=True
    KT,W=kit()
    for n in('桌板','桌腿','桌腿.001','桌脚','桌脚.001','横枨'): O[n].data.materials.clear(); O[n].data.materials.append(W)
    O['茶叶罐'].hide_render=True; X['tin']=group(KT,'罐',(.05,10.53,.7352),(-.50,10.56,.7352),.5,'茶叶罐组'); X['tray']=group(KT,'盘',(.45,10.32,.7352),(.60,10.32,.7352),0,'茶盘组'); X['fair']=group(KT,'公道',(.57,10.33,.7702),(.70,10.36,.7702),.4,'公道杯组'); O['纸巾盒'].location+=V((-.12,0,0)); O['纸巾'].location+=V((-.12,0,0))

    P1=porcelain('茶瓷_碗',True,(.0525,.0032)); P2=porcelain('茶瓷_盖',False,(.001,.003)); P3=porcelain('茶瓷_托',False,(.007,.003)); P4=porcelain('茶瓷_杯',False,(.026,.004))
    if bowl:
        gw=X['gw']=link(bpy.data.objects.new('GW',None)); gw.location=B; gw.rotation_euler.z=.35
        X['bowl']=lathe('茶瓷碗',[(.0005,.0065),(.019,.0060),(.0205,.0034),(.0218,.0030),(.0229,.0036),(.0234,.0080),(.0285,.0130),(.0365,.0220),(.0432,.0345),(.0477,.0470),(.0515,.0562),(.0526,.0582),(.0519,.0588),(.0506,.0572),(.0462,.0470),(.0416,.0350),(.0345,.0228),(.0245,.0128),(.0120,.0095),(.0005,.0090)],P1,gw,192,seed=3)
        X['saucer']=lathe('茶瓷托',[(.0005,.0024),(.0250,.0022),(.0270,.0003),(.0290,.0002),(.0305,.0024),(.0450,.0062),(.0570,.0112),(.0588,.0126),(.0582,.0133),(.0560,.0126),(.0440,.0080),(.0330,.0052),(.0262,.0050),(.0250,.0042),(.0005,.0040)],P3,gw,160,seed=5)
        lid=X['lid']=link(bpy.data.objects.new('GWLID',None),gw)
        X['lidmesh']=lathe('茶瓷盖',[(.0480,.0002),(.0486,.0010),(.0480,.0020),(.0440,.0052),(.0360,.0100),(.0260,.0140),(.0165,.0162),(.0108,.0172),(.0094,.0192),(.0100,.0222),(.0122,.0252),(.0127,.0264),(.0119,.0270),(.0105,.0262),(.0085,.0225),(.0060,.0205),(.0005,.0200)],P2,lid,160,seed=8); lathe('茶瓷盖里',[(.0480,.0002),(.0466,.0010),(.0428,.0038),(.0350,.0082),(.0255,.0120),(.0140,.0144),(.0005,.0148)],P2,lid,160,seed=8)
        g=liquid('茶汤',(.93,.66,.24),(.80,.40,.065),.050,1.42); X['tea']=disc('茶汤面',.0493,TZ,g.m,gw); A=g.n('Value'); PH=g.n('Value'); A.outputs[0].default_value=0
        def waves(cx,cy,lam,mul,amp):
            dx,dy=g.ma('SUBTRACT',g.x,cx),g.ma('SUBTRACT',g.y,cy); r=g.ma('MAXIMUM',g.ma('SQRT',g.ma('ADD',g.ma('MULTIPLY',dx,dx),g.ma('MULTIPLY',dy,dy))),.0015); s=g.ma('DIVIDE',g.ma('MULTIPLY',g.ma('SINE',g.ma('SUBTRACT',g.ma('MULTIPLY',r,2*pi/lam),g.ma('MULTIPLY',PH.outputs[0],mul))),amp),r); return g.ma('MULTIPLY',s,dx),g.ma('MULTIPLY',s,dy)
        w1,w2=waves(0,0,.0068,1.,1.),waves(-.012,.004,.0101,-.74,.45); cb=g.n('CombineXYZ'); cb.inputs[2].default_value=0
        for i in(0,1): g.L.new(g.ma('MULTIPLY',g.ma('MULTIPLY',g.ma('ADD',w1[i],w2[i]),A.outputs[0]),-1),cb.inputs[i])
        ge=g.n('NewGeometry'); ad=g.n('VectorMath'); ad.operation='ADD'; g.L.new(ge.outputs['Normal'],ad.inputs[0]); g.L.new(cb.outputs[0],ad.inputs[1]); nn=g.n('VectorMath'); nn.operation='NORMALIZE'; g.L.new(ad.outputs[0],nn.inputs[0]); g.L.new(nn.outputs[0],g.gl.inputs['Normal']); g.L.new(nn.outputs[0],g.fr.inputs['Normal'])
        X['amp'],X['phase'],X['teamat']=A.outputs[0],PH.outputs[0],g.m
        def ripple(ks,hz=2.3,end=480):
            for f,v in ks: A.outputs[0].default_value=v; A.outputs[0].keyframe_insert('default_value',frame=f)
            for f,v in((1,0),(end,2*pi*hz*(end-1)/30)): PH.outputs[0].default_value=v; PH.outputs[0].keyframe_insert('default_value',frame=f)
            import lib24 as K
            for fc in K.fcs(g.m.node_tree):
                for k in fc.keyframe_points: k.interpolation='LINEAR'
        X['ripple']=ripple
        X['flowers']=[flower(i,gw) for i in range(4)]
        for o,(x,y,a) in zip(X['flowers'],((-.030,.022,.4),(-.022,-.031,2.),(.036,-.012,4.),(-.036,-.004,1.))): o.location=(x,y,TZ-.0002); o.rotation_euler.z=a

    tl=liquid('杯中茶',(.92,.62,.20),(.84,.46,.10),.028).m; pm=puddlemat('桌上茶水'); dm=puddlemat('桌上茶渍干',False)
    for x,y,r,s,k in((.262,10.462,.022,1,1.35),(.300,10.440,.005,2,1),(.285,10.500,.0028,8,1)): puddle(x,y,r,s,pm,sx=k,h=.00022)
    for x,y,r,s,k in((.045,10.300,.0255,4,1.),(-.13,10.13,.028,23,1.),(.18,9.85,.05,26,1.4)): puddle(x,y,r,s,dm,sx=k,dry=True,z=.73506)
    if bowl: ss=puddle(B.x+.036,B.y+.012,.011,12,pm,z=B.z+.0062,h=.0006)
    full=lambda x,y,z,rz: group(KT,'满杯',(.36,10.26,.7702),(x,y,z),rz,'小茶杯')
    X['cups']=[full(.413,10.232,.7702,1),full(-.02,10.135,.7352,2),full(.545,10.41,.7702,3),full(-.27,9.95,.7352,.6),full(.60,10.09,.7352,4)]
    tip=group(KT,'空杯',(.42,10.30,.7702),(.475,10.10,.7712),0,'倒了的小杯'); tip.rotation_euler=(1.72,0,.9)

    def mat(n,a,b,rough,sc,st=None,ss_=0): g=G(n); g.L.new(g.mix(g.ramp(g.noise(sc,5,.65,.3,None,st),.38,.66),a,b),g.p['Base Color']); g.p['Roughness'].default_value=rough; g.p['Subsurface Weight'].default_value=ss_; g.p['Subsurface Scale'].default_value=.002; g.L.new(g.bump(g.noise(sc*2.5,4,.6),.3,.0006),g.p['Normal']); return g.m
    sm=mat('瓜子',(.035,.028,.022),(.52,.46,.36),.5,160,(1,7,1)); lm=mat('茶叶渣',(.045,.038,.014),(.13,.10,.03),.38,300); am=mat('烟灰',(.33,.32,.31),(.10,.10,.10),1,500); rb=mat('橡皮筋旧',(.50,.23,.07),(.36,.13,.04),.45,120,None,.3); pp=mat('旧纸条',(.62,.58,.48),(.50,.44,.33),.85,30)
    def seed(i):
        l,w=R.uniform(.0062,.0078),R.uniform(.0024,.0032); vs=[];fs=[]; half=i%3!=0
        for a in range(9):
            u=a/8; rr=w*(math.sin(pi*min(1,u*.93+.05))**.8)*(1 if u<.6 else 1-.35*(u-.6)/.4)
            for b in range(8): t=2*pi*b/8; zz=rr*.55*math.sin(t); vs.append(((u-.5)*2*l,rr*math.cos(t),max(zz,-.0002) if half else zz))
        for a in range(8):
            for b in range(8): fs.append((a*8+b,a*8+(b+1)%8,a*8+8+(b+1)%8,a*8+8+b))
        me=bpy.data.meshes.new('瓜子'); me.from_pydata(vs,[],fs); [setattr(p,'use_smooth',True) for p in me.polygons]; me.materials.append(sm); return me
    SD=[o.data for n,o in sorted(KT.items()) if n.startswith('TT_壳_')]; X['shells']=SD
    def scat(me,x,y,z=.7362,s=1): o=link(bpy.data.objects.new(me.name,me)); o.location=(x,y,z); o.rotation_euler=(R.uniform(-.16,.16),R.uniform(-.09,.09),R.uniform(0,6.3)); SC.append(o); o.scale=(s*R.uniform(.85,1.15),)*3; return o
    SC=[]; ok=lambda x,y: (V((x,y))-V((B.x,B.y))).length>.066 and -.8<x<1.1 and 9.76<y<10.64
    HG={}
    def heap(cx,cy,n,sg):
        for i in range(n):
            me=SD[R.randrange(len(SD))]; q=.55+.9*(i/n); x,y=R.gauss(cx,sg*q),R.gauss(cy,sg*.75*q); M=Euler((R.uniform(-.45,.45),R.uniform(-.35,.35),R.uniform(0,6.3))).to_matrix().to_4x4()@Matrix.Scale(R.uniform(.88,1.08),4); vs=[M@v.co for v in me.vertices]; ce=[(round((x+v.x)/.0012),round((y+v.y)/.0012)) for v in vs]; z=max(HG.get(c,0.)-v.z for c,v in zip(ce,vs))
            for c,v in zip(ce,vs): HG[c]=max(HG.get(c,0.),z+v.z)
            o=link(bpy.data.objects.new('瓜子壳堆',me)); o.matrix_world=Matrix.Translation((x,y,.73515+z-.00025))@M
    heap(.052,10.452,46,.0125); heap(-.135,10.235,22,.013)
    for cx,cy,n,sg in((.052,10.452,8,.030),(-.12,10.23,5,.035)):
        for i in range(n):
            x,y=R.gauss(cx,sg),R.gauss(cy,sg*.7)
            if ok(x,y): scat(SD[R.randrange(len(SD))],x,y)
    def leaf(i):
        n=9; l=R.uniform(.004,.010); w=l*R.uniform(.10,.2); vs=[]; c=R.uniform(-3,3)
        for k in range(n+1): u=k/n; ww=w*math.sin(pi*min(.98,u*.9+.06)); a=c*(u-.5); x=(u-.5)*l; y=l*.10*math.sin(u*4+i); vs+=[(x,y-ww*math.cos(a),.0008+ww*math.sin(a)),(x,y,.0004),(x,y+ww*math.cos(a),.0008-ww*math.sin(a))]
        me=bpy.data.meshes.new('茶叶渣'); me.from_pydata(vs,[],[(3*k+j,3*k+3+j,3*k+4+j,3*k+1+j) for k in range(n) for j in(0,1)]); [setattr(p,'use_smooth',True) for p in me.polygons]; me.materials.append(lm); return me
    LV=[leaf(i) for i in range(8)]
    for cx,cy,n,sg in((.262,10.455,11,.012),(.05,10.28,8,.012)):
        for i in range(n):
            x,y=R.gauss(cx,sg),R.gauss(cy,sg)
            if ok(x,y): scat(LV[R.randrange(8)],x,y,.7354)
    for i in range(9 if bowl else 0): a=R.uniform(0,6.3); r=R.uniform(.012,.040); o=scat(LV[i%8],0,0,0); o.parent=gw; o.location=(r*math.cos(a),r*math.sin(a),TZ-R.uniform(.001,.014)); o.scale=(1.1,)*3
    for i in range(34):
        x,y=R.gauss(.052,.024),R.gauss(10.452,.018)
        if ok(x,y): o=scat(LV[0],x,y,.7354,R.uniform(.08,.22)); o.material_slots[0].link='OBJECT'; o.material_slots[0].material=am if i%3 else pp
    for i,(x,y,s) in enumerate(((.335,10.475,.020),(-.06,10.33,.024),(.44,10.33,.026),(.02,10.53,.018),(.25,10.12,.025))):
        c=bpy.data.curves.new('橡皮筋','CURVE'); c.dimensions='3D'; c.bevel_depth=.00075; sp=c.splines.new('NURBS'); sp.points.add(13); sp.use_cyclic_u=True; sp.order_u=4
        for k,p in enumerate(sp.points): t=2*pi*k/14; w=s*(1+.45*noise.noise(V((math.cos(t)*1.3+i*4,math.sin(t)*1.3,i)))); p.co=(w*math.cos(t),w*.7*math.sin(t),.0008+.002*max(0,noise.noise(V((t,i,2)))),1)
        c.materials.append(rb); o=link(bpy.data.objects.new('橡皮筋',c)); o.location=(x,y,.7355); o.rotation_euler.z=R.uniform(0,6)
    import tea24_bits; X['bits']=tea24_bits.bits(__import__('tea24'))
    settle(SC,[o for o in bpy.data.objects if o.name.startswith(('收据','账页','便条')) and o.type=='MESH'])

    import sys; sys.path.append(os.path.join(H,'..','parts'))
    try: import cash; NEW=hasattr(cash,'bundle')
    except Exception as ex: print('INFO cash',ex); NEW=False
    if NEW: cash.loose(9,area=(.07,.05),seed=5,center=(.84,10.03),z=.7356)
    src=[O[n] for n in('钱捆2.110','钱捆6.103','钱捆2.108')]; bpy.context.view_layer.update()
    def bundle(x,y,z,a,i=0,lean=0):
        if NEW: c=cash.bundle(('旧','旧双筋','旧','旧纸带')[i%4],seed=i%6,lod=0); c.location=(x,y,z); c.rotation_euler=(lean,0,a); return c
        c=src[i%3].copy(); c.parent=None; link(c); C=[v.co for v in c.data.vertices]; d=[max(p[k] for p in C)-min(p[k] for p in C) for k in range(3)]; ax=d.index(min(d)); q=V([1. if k==ax else 0. for k in range(3)]).rotation_difference(V((0,0,1))); lo=min((q@p).z for p in C); lg=(q@V([1. if k==d.index(max(d)) else 0. for k in range(3)])).to_2d(); c.rotation_mode='XYZ'
        c.matrix_world=Matrix.Translation((x,y,z-lo))@Matrix.Rotation(a-math.atan2(lg.y,lg.x),4,'Z')@Matrix.Rotation(lean,4,'X')@q.to_matrix().to_4x4(); return c
    X['bundle']=bundle
    for i,(x,y,z,a) in enumerate(((.56,9.91,.735,.4),(.58,9.92,.760,.1),(.54,9.89,.785,-.2),(1.02,10.10,.735,1.2),(-.45,10.06,.735,.2),(-.47,10.07,.760,.5),(-.62,10.24,.735,-.5),(-.60,10.23,.760,-.1))): bundle(x,y,z,a,i)
    prop('cigarette_pack',(-.085,10.525,.7365),25,tilt=(-pi/2,0,0));  prop('binder_notebook',(1.00,10.40,.737),14,parts=['closed'])

    ld=bpy.data.lights.new('桌灯','SPOT'); ld.energy=30; ld.color=(1,.70,.40); ld.spot_size=1.9; ld.spot_blend=.6; ld.shadow_soft_size=.045; o=link(bpy.data.objects.new('桌灯',ld)); o.location=(.62,9.86,1.42); o.rotation_euler=(V((.17,10.33,.76))-o.location).to_track_quat('-Z','Y').to_euler(); o.visible_camera=False; X['warm']=o; X['ash']=V((-.37,10.22,.765))
    return X
