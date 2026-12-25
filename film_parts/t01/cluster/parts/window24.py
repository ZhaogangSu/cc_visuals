"""render script"""
import bpy,math,random
import numpy as np
from mathutils import Vector as V, noise
class _G:
    """render script"""
    def __init__(s,nt): s.nt=nt; s.N=nt.nodes; s.L=nt.links
    def n(s,t,**k):
        q=s.N.new(t)
        for a,b in k.items(): setattr(q,a,b)
        return q
    def put(s,q,i,v):
        if hasattr(v,'links') and hasattr(v,'node'): s.L.new(v,q.inputs[i])
        else: q.inputs[i].default_value=v
    def m(s,op,*a,clamp=False):
        q=s.n('ShaderNodeMath',operation=op,use_clamp=clamp)
        for i,v in enumerate(a): s.put(q,i,v)
        return q.outputs[0]
    def vm(s,op,*a):
        q=s.n('ShaderNodeVectorMath',operation=op)
        for i,v in enumerate(a): s.put(q,i,v)
        return q.outputs['Value'] if op in('DOT_PRODUCT','LENGTH') else q.outputs[0]
    def rng(s,x,a,b,c=0.,d=1.):
        q=s.n('ShaderNodeMapRange',interpolation_type='SMOOTHSTEP'); s.put(q,0,x)
        for i,v in enumerate((a,b,c,d)): s.put(q,i+1,v)
        return q.outputs[0]
    def noise(s,v,sc,det=5,st=(1,1,1),rough=.55,dist=0,col=False):
        mp=s.n('ShaderNodeMapping'); mp.inputs['Scale'].default_value=st; s.L.new(v,mp.inputs[0]); q=s.n('ShaderNodeTexNoise'); s.L.new(mp.outputs[0],q.inputs['Vector'])
        for a,b in(('Scale',sc),('Detail',det),('Roughness',rough),('Distortion',dist)): q.inputs[a].default_value=b
        return q.outputs[1 if col else 0]
    def mix(s,f,a,b):
        q=s.n('ShaderNodeMix',data_type='RGBA'); s.put(q,0,f)
        for i,v in((6,a),(7,b)): s.put(q,i,(*v,1) if isinstance(v,tuple) and len(v)==3 else v)
        return q.outputs[2]
    def add(s,a,b,mode='ADD',f=1.0):
        q=s.n('ShaderNodeMix',data_type='RGBA',blend_type=mode); s.put(q,0,f)
        for i,v in((6,a),(7,b)): s.put(q,i,(*v,1) if isinstance(v,tuple) and len(v)==3 else v)
        return q.outputs[2]
    def _sc(s,c,f):
        q=s.n('ShaderNodeVectorMath',operation='SCALE'); s.put(q,0,c); s.put(q,3,f); return q.outputs[0]

def _drive(nt,name,holder,prop,idx=None):
    q=nt.nodes.new('ShaderNodeValue'); q.name=name; d=q.outputs[0].driver_add('default_value').driver; d.type='SUM'; v=d.variables.new(); v.type='SINGLE_PROP'; v.targets[0].id=holder; v.targets[0].data_path=f'["{prop}"]'; return q.outputs[0]

def _sundir(g,h):
    az,al=_drive(g.nt,'W24_AZ',h,'az'),_drive(g.nt,'W24_ALT',h,'alt'); r=math.pi/180
    a=g.m('MULTIPLY',az,r); e=g.m('MULTIPLY',al,r); ce=g.m('COSINE',e); c=g.n('ShaderNodeCombineXYZ'); g.put(c,0,g.m('MULTIPLY',g.m('COSINE',a),g.m('MULTIPLY',ce,-1.))); g.put(c,1,g.m('MULTIPLY',g.m('SINE',a),g.m('MULTIPLY',ce,-1.))); g.put(c,2,g.m('SINE',e)); return c.outputs[0]

def _sky(h,clouds):
    """render script"""
    w=bpy.context.scene.world; g=_G(w.node_tree); out=next(n for n in g.N if n.type=='OUTPUT_WORLD'); src=out.inputs[0].links[0].from_socket
    tc=g.n('ShaderNodeTexCoord').outputs['Generated']; d=g.vm('NORMALIZE',tc); sx=g.n('ShaderNodeSeparateXYZ'); g.L.new(d,sx.inputs[0]); z=sx.outputs[2]; S=_sundir(g,h); dk=_drive(g.nt,'W24_DUSK',h,'dusk')
    ct=g.vm('DOT_PRODUCT',d,S); toward=g.rng(ct,-.2,1.0); ang=g.m('ARCCOSINE',g.m('MINIMUM',ct,.9999999))
    def ramp(cols):
        q=g.n('ShaderNodeValToRGB'); g.L.new(g.m('DIVIDE',g.m('ADD',z,.02),.62),q.inputs[0]); r=q.color_ramp; r.interpolation='B_SPLINE'
        for i,(p,c) in enumerate(cols):
            e=r.elements[i] if i<2 else r.elements.new(p); e.position=p; e.color=(*c,1)
        return q.outputs[0]
    near=ramp([(0,(.62,.19,.05)),(1,(.040,.090,.165)),(.05,(.60,.24,.09)),(.12,(.44,.26,.15)),(.24,(.22,.215,.21)),(.45,(.085,.145,.20))])
    far=ramp([(0,(.18,.11,.10)),(1,(.035,.065,.13)),(.08,(.20,.13,.12)),(.22,(.15,.13,.16)),(.5,(.07,.10,.16))])
    day=ramp([(0,(.44,.40,.34)),(1,(.07,.15,.33)),(.08,(.43,.41,.38)),(.3,(.24,.31,.41))])
    base=g.mix(dk,day,g.mix(toward,far,near))

    p=g.n('ShaderNodeCombineXYZ'); iz=g.m('DIVIDE',1.,g.m('MAXIMUM',g.m('ADD',z,.06),.03)); g.put(p,0,g.m('MULTIPLY',sx.outputs[0],iz)); g.put(p,1,g.m('MULTIPLY',sx.outputs[1],iz)); g.put(p,2,_drive(g.nt,'W24_T',h,'drift'))
    n1=g.noise(p.outputs[0],.55,7,(1,.32,1),.62,.5); n2=g.noise(p.outputs[0],1.7,6,(1,.25,1),.6,.8); cl=g.m('MULTIPLY',g.rng(g.m('ADD',g.m('MULTIPLY',n1,.7),g.m('MULTIPLY',n2,.3)),.49,.70),g.m('MULTIPLY',g.rng(z,.015,.09),clouds*.85))
    lit=g.mix(g.rng(ang,.9,.05),(.20,.15,.17),(1.25,.46,.14)); cc=g.mix(dk,(.52,.49,.46),lit); base=g.mix(cl,base,cc)
    glow=g.m('ADD',g.m('MULTIPLY',g.m('EXPONENT',g.m('MULTIPLY',ang,-26.)),1.7),g.m('MULTIPLY',g.m('EXPONENT',g.m('MULTIPLY',ang,-6.)),.38)); gc=g.mix(dk,(1.,.80,.55),(1.,.42,.12))
    disc=g.m('MULTIPLY',g.rng(ang,.0060,.0049),g.m('SUBTRACT',1.,g.m('MULTIPLY',cl,.75))); dc=g.mix(dk,(60.,42.,24.),(26.,9.,1.9))
    col=g.add(base,g._sc(gc,glow)); col=g.mix(disc,col,dc)
    b=g.n('ShaderNodeBackground'); g.L.new(col,b.inputs[0]); g.put(b,1,_drive(g.nt,'W24_GAIN',h,'gain')); mx=g.n('ShaderNodeMixShader'); lp=g.n('ShaderNodeLightPath'); g.L.new(lp.outputs['Is Diffuse Ray'],mx.inputs[0]); g.L.new(b.outputs[0],mx.inputs[1]); g.L.new(src,mx.inputs[2]); g.L.new(mx.outputs[0],out.inputs[0])

def _aerial(h):
    """render script"""
    import re
    done=set()
    for o in bpy.data.objects:
        if not o.name.startswith('外_') or o.type!='MESH': continue
        for m in o.data.materials:
            if not m or m.name in done or not m.node_tree: continue
            done.add(m.name); g=_G(m.node_tree); out=next(n for n in g.N if n.type=='OUTPUT_MATERIAL' and n.is_active_output)
            if not out.inputs[0].links: continue
            src=out.inputs[0].links[0].from_socket; cd=g.n('ShaderNodeCameraData'); ge=g.n('ShaderNodeNewGeometry'); S=_sundir(g,h); dk=_drive(g.nt,'W24_DUSK',h,'dusk')
            sx=g.n('ShaderNodeSeparateXYZ'); g.L.new(ge.outputs['Position'],sx.inputs[0]); low=g.rng(sx.outputs[2],40.,-95.,.40,.95)
            f=g.m('SUBTRACT',1.,g.m('EXPONENT',g.m('MULTIPLY',g.m('MULTIPLY',cd.outputs['View Distance'],low),-1/3200))); view=g.vm('SCALE',ge.outputs['Incoming']); view.node.inputs[3].default_value=-1.
            t=g.m('POWER',g.m('MAXIMUM',g.vm('DOT_PRODUCT',view,S),0.),16.); hz=g.mix(dk,(.36,.38,.41),g.mix(t,(.040,.078,.108),(.36,.135,.055)))
            e=g.n('ShaderNodeEmission'); g.L.new(hz,e.inputs[0]); g.put(e,1,_drive(g.nt,'W24_GAIN',h,'gain')); mx=g.n('ShaderNodeMixShader'); lp=g.n('ShaderNodeLightPath'); g.L.new(g.m('MULTIPLY',f,g.m('SUBTRACT',1.,lp.outputs['Is Diffuse Ray'])),mx.inputs[0]); g.L.new(src,mx.inputs[1]); g.L.new(e.outputs[0],mx.inputs[2]); g.L.new(mx.outputs[0],out.inputs[0])
            if m.name.startswith('外_楼面'):
                nit=next((n for n in g.N if n.type=='TEX_IMAGE' and n.image and '夜' in n.image.name),None); p=next((n for n in g.N if n.type=='BSDF_PRINCIPLED'),None)
                if nit and p:
                    c=nit.inputs[0].links[0].from_socket if nit.inputs[0].links else g.n('ShaderNodeTexCoord').outputs['UV']; k=g.rng(g.noise(c,9.,1),.56,.60); g.L.new(nit.outputs[0],p.inputs['Emission Color']); g.L.new(g.m('MULTIPLY',g.m('MULTIPLY',k,dk),.55),p.inputs['Emission Strength'])

def _glass(h,grime,fogk):
    m=bpy.data.materials.new('W24_玻璃'); m.use_nodes=True; g=_G(m.node_tree); g.N.clear(); out=g.n('ShaderNodeOutputMaterial'); P=g.n('ShaderNodeNewGeometry').outputs['Position']; sx=g.n('ShaderNodeSeparateXYZ'); g.L.new(P,sx.inputs[0]); y,z=sx.outputs[1],sx.outputs[2]
    fogv=_drive(g.nt,'W24_FOG',h,'fog')

    film=g.rng(g.noise(P,2.2,6),.35,.75,.018,.060); rain=g.m('MULTIPLY',g.rng(g.noise(P,34.,4,(1,1,.045),.6,.3),.56,.74),g.rng(g.noise(P,3.,3),.4,.65,.15,1.)); spots=g.rng(g.noise(P,190.,2),.70,.78,0.,.10)
    cy=g.m('ABSOLUTE',g.m('SUBTRACT',g.m('ABSOLUTE',g.m('SUBTRACT',y,.05)),1.20)); corner=g.rng(g.m('ADD',cy,g.m('MULTIPLY',g.noise(P,9.,4),.16)),.52,.74,0.,.16)
    wipe=g.m('MULTIPLY',g.rng(g.noise(P,26.,2,(1,.12,1),.5,1.8),.52,.72,0.,.035),1.); dirt=g.m('MULTIPLY',g.m('ADD',g.m('ADD',film,g.m('MULTIPLY',rain,.085)),g.m('ADD',g.m('ADD',spots,corner),wipe)),grime)

    wob=g.m('MULTIPLY',g.m('SUBTRACT',g.noise(P,4.5,5,(1,1,.6)),.5),.36); base=g.m('MINIMUM',g.m('SUBTRACT',z,.82),g.m('ADD',g.m('ABSOLUTE',g.m('SUBTRACT',z,1.66)),g.m('MULTIPLY',g.m('LESS_THAN',z,1.655),9.)))
    fg=g.rng(g.m('ADD',base,wob),g.m('ADD',g.m('MULTIPLY',fogv,.34),.0),.0); run=g.m('MULTIPLY',g.rng(g.noise(P,46.,1,(1,1,.03),.5,.35),.63,.68),g.rng(g.noise(P,7.,2),.42,.55)); fg=g.m('MULTIPLY',fg,g.m('SUBTRACT',1.,g.m('MULTIPLY',run,.9))); bead=g.noise(P,520.,1); fog=g.m('MULTIPLY',fg,g.rng(bead,.40,.62,.42,.80))

    pr=None
    for cyy,czz,rot,k in((1.02,1.50,.3,1.),(1.043,1.517,.2,.9),(1.066,1.512,.05,.95),(1.088,1.495,-.15,.9),(1.52,1.22,.5,1.1),(-1.02,1.47,.2,1.),(-1.045,1.485,.1,.95),(-1.069,1.478,-.1,.9)):
        c=g.n('ShaderNodeCombineXYZ'); g.put(c,0,g.m('SUBTRACT',y,cyy)); g.put(c,1,g.m('SUBTRACT',z,czz)); mp=g.n('ShaderNodeMapping',vector_type='TEXTURE'); mp.inputs['Rotation'].default_value=(0,0,rot); mp.inputs['Scale'].default_value=(.0078*k,.0112*k,1); g.L.new(c.outputs[0],mp.inputs[0]); r=g.vm('LENGTH',mp.outputs[0])
        wv=g.n('ShaderNodeTexWave',wave_type='RINGS',rings_direction='SPHERICAL'); wv.inputs['Scale'].default_value=2.6; wv.inputs['Distortion'].default_value=2.4; g.L.new(mp.outputs[0],wv.inputs[0]); q=g.m('MULTIPLY',g.rng(r,1.,.6),g.m('ADD',g.m('MULTIPLY',wv.outputs[1],.7),.3)); pr=q if pr is None else g.m('MAXIMUM',pr,q)
    palm=g.m('MULTIPLY',g.rng(g.m('ADD',g.m('POWER',g.m('DIVIDE',g.m('SUBTRACT',y,1.40),.11),2.),g.m('POWER',g.m('DIVIDE',g.m('SUBTRACT',z,1.12),.05),2.)),1.,.2),g.rng(g.noise(P,60.,3,(1,.2,1)),.4,.7))
    dens=g.m('MINIMUM',g.m('ADD',g.m('ADD',dirt,g.m('MULTIPLY',g.m('ADD',pr,g.m('MULTIPLY',palm,.6)),.13*grime)),fog),.88)

    bp=g.n('ShaderNodeBump'); bp.inputs['Strength'].default_value=.20; bp.inputs['Distance'].default_value=.004; g.L.new(g.noise(P,3.1,2,(1,1,.5)),bp.inputs['Height'])
    tr=g.n('ShaderNodeBsdfTransparent'); tr.inputs[0].default_value=(.90,.93,.915,1); gl=g.n('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value=.003; g.L.new(bp.outputs[0],gl.inputs['Normal']); fr=g.n('ShaderNodeFresnel'); fr.inputs['IOR'].default_value=1.72
    lp=g.n('ShaderNodeLightPath'); cam=lp.outputs['Is Camera Ray']; a=g.n('ShaderNodeMixShader'); g.L.new(g.m('MULTIPLY',fr.outputs[0],cam),a.inputs[0]); g.L.new(tr.outputs[0],a.inputs[1]); g.L.new(gl.outputs[0],a.inputs[2])
    tl=g.n('ShaderNodeBsdfTranslucent'); tl.inputs[0].default_value=(.86,.88,.90,1); df=g.n('ShaderNodeBsdfDiffuse'); df.inputs[0].default_value=(.60,.60,.60,1); md=g.n('ShaderNodeMixShader'); md.inputs[0].default_value=.25; g.L.new(tl.outputs[0],md.inputs[1]); g.L.new(df.outputs[0],md.inputs[2])
    b=g.n('ShaderNodeMixShader'); g.L.new(g.m('MULTIPLY',dens,g.m('SUBTRACT',1.,g.m('MULTIPLY',lp.outputs['Is Diffuse Ray'],.8))),b.inputs[0]); g.L.new(a.outputs[0],b.inputs[1]); g.L.new(md.outputs[0],b.inputs[2])

    sh=g.n('ShaderNodeBsdfTransparent'); c=g.n('ShaderNodeCombineXYZ'); k=g.m('SUBTRACT',.93,g.m('MULTIPLY',dens,.55)); [g.put(c,i,k) for i in range(3)]; g.L.new(c.outputs[0],sh.inputs[0]); e=g.n('ShaderNodeMixShader'); g.L.new(lp.outputs['Is Shadow Ray'],e.inputs[0]); g.L.new(b.outputs[0],e.inputs[1]); g.L.new(sh.outputs[0],e.inputs[2]); g.L.new(e.outputs[0],out.inputs[0])
    for o in bpy.data.objects:
        if o.name.startswith('西窗') and '玻璃' in o.name: o.data.materials.clear(); o.data.materials.append(m)

def _frame():
    """render script"""
    src=bpy.data.materials.get('木作白漆'); m=src.copy() if src else bpy.data.materials.new('x'); m.name='W24_窗漆'; m.use_nodes=True; g=_G(m.node_tree); p=next(n for n in g.N if n.type=='BSDF_PRINCIPLED'); ge=g.n('ShaderNodeNewGeometry'); P=ge.outputs['Position']; sx=g.n('ShaderNodeSeparateXYZ'); g.L.new(ge.outputs['Normal'],sx.inputs[0])
    ed=g.n('ShaderNodeBevel',samples=4); ed.inputs[0].default_value=.004; edge=g.rng(g.vm('DOT_PRODUCT',ed.outputs[0],ge.outputs['Normal']),.97,.80); chip=g.m('MULTIPLY',edge,g.rng(g.noise(P,38.,4),.56,.62)); dust=g.m('MULTIPLY',g.rng(sx.outputs[2],.6,.98),g.rng(g.noise(P,11.,5),.3,.7,.2,.75)); ao=g.n('ShaderNodeAmbientOcclusion',samples=4); ao.inputs['Distance'].default_value=.02; crev=g.rng(ao.outputs['AO'],.75,.3)
    c=g.mix(g.rng(g.noise(P,2.5,4),.35,.7),(.62,.585,.52),(.70,.67,.61)); c=g.mix(dust,c,(.24,.215,.18)); c=g.mix(g.m('MULTIPLY',crev,.75),c,(.075,.06,.045)); c=g.mix(chip,c,(.16,.085,.04)); g.L.new(c,p.inputs['Base Color']); g.L.new(g.m('ADD',g.rng(g.noise(P,16.,4),.3,.7,.24,.46),g.m('MULTIPLY',dust,.4)),p.inputs['Roughness'])
    b=g.n('ShaderNodeBump'); b.inputs['Strength'].default_value=.35; b.inputs['Distance'].default_value=.0009; g.L.new(g.m('ADD',g.m('ADD',g.noise(P,75.,3,(1,.25,.25)),g.m('MULTIPLY',g.noise(P,240.,2),.35)),g.m('MULTIPLY',chip,-1.6)),b.inputs['Height']); g.L.new(ed.outputs[0],b.inputs['Normal']); g.L.new(b.outputs[0],p.inputs['Normal'])
    for o in bpy.data.objects:
        if o.type=='MESH' and o.name.startswith('西窗') and '玻璃' not in o.name and '雪' not in o.name and '锁' not in o.name:
            for i,q in enumerate(o.data.materials):
                if q is src: o.data.materials[i]=m
            for q in o.modifiers:
                if q.type=='BEVEL': q.width=max(q.width,.003); q.segments=3

    pm=bpy.data.materials.new('W24_油灰'); pm.use_nodes=True; g=_G(pm.node_tree); p=next(n for n in g.N if n.type=='BSDF_PRINCIPLED'); P=g.n('ShaderNodeNewGeometry').outputs['Position']; g.L.new(g.mix(g.rng(g.noise(P,30.,5),.35,.7),(.33,.29,.22),(.52,.48,.40)),p.inputs['Base Color']); p.inputs['Roughness'].default_value=.8; b=g.n('ShaderNodeBump'); b.inputs['Strength'].default_value=.6; b.inputs['Distance'].default_value=.002; g.L.new(g.noise(P,130.,4),b.inputs['Height']); g.L.new(b.outputs[0],p.inputs['Normal'])
    vs=[];fs=[]
    for o in list(bpy.data.objects):
        if not(o.name.startswith('西窗') and '玻璃' in o.name): continue
        C=[o.matrix_world@V(q) for q in o.bound_box]; x=max(q.x for q in C); y0,y1,z0,z1=min(q.y for q in C),max(q.y for q in C),min(q.z for q in C),max(q.z for q in C)
        for a,e,inn in(((y0,z0),(y1,z0),(0,1)),((y0,z1),(y1,z1),(0,-1)),((y0,z0),(y0,z1),(1,0)),((y1,z0),(y1,z1),(-1,0))):
            n=60; b0=len(vs)
            for i in range(n+1):
                t=i/n; yy=a[0]+(e[0]-a[0])*t; zz=a[1]+(e[1]-a[1])*t; w=.009+.0022*noise.noise(V((yy*17,zz*17,x))); d=.008+.0015*noise.noise(V((yy*23,zz*23,x+5)))
                vs+=[(x+.0005,yy+inn[0]*w,zz+inn[1]*w),(x+d*.55,yy+inn[0]*w*.45,zz+inn[1]*w*.45),(x+d,yy-inn[0]*.004,zz-inn[1]*.004)]
            for i in range(n):
                for k in(0,1): fs.append((b0+3*i+k,b0+3*i+k+1,b0+3*i+k+4,b0+3*i+k+3))
    me=bpy.data.meshes.new('W24_油灰'); me.from_pydata(vs,[],fs); me.materials.append(pm); me.polygons.foreach_set('use_smooth',[True]*len(me.polygons)); o=bpy.data.objects.new('W24_油灰',me); bpy.context.scene.collection.objects.link(o); return o

def _sill():
    """render script"""
    m=bpy.data.materials.new('W24_窗台雪'); m.use_nodes=True; g=_G(m.node_tree); p=next(n for n in g.N if n.type=='BSDF_PRINCIPLED'); P=g.n('ShaderNodeNewGeometry').outputs['Position']; g.L.new(g.mix(g.rng(g.noise(P,24.,6),.45,.75),(.86,.88,.91),(.60,.59,.57)),p.inputs['Base Color']); p.inputs['Subsurface Weight'].default_value=.55; p.inputs['Subsurface Radius'].default_value=(1,.75,.55); p.inputs['Subsurface Scale'].default_value=.012; g.L.new(g.rng(g.noise(P,40.,4),.4,.6,.22,.7),p.inputs['Roughness']); b=g.n('ShaderNodeBump'); b.inputs['Strength'].default_value=.7; b.inputs['Distance'].default_value=.0022; g.L.new(g.m('ADD',g.noise(P,900.,2),g.noise(P,160.,5)),b.inputs['Height']); g.L.new(b.outputs[0],p.inputs['Normal'])
    for o in bpy.data.objects:
        if '窗台雪' not in o.name: continue
        o.hide_render=True; C=[o.matrix_world@V(q) for q in o.bound_box]; x0,x1,y0,y1=min(q.x for q in C),max(q.x for q in C),min(q.y for q in C),max(q.y for q in C); z0=min(q.z for q in C); nx,ny=30,190; vs=[]
        for i in range(nx+1):
            for j in range(ny+1):
                u,v=i/nx,j/ny; x=x0+(x1-x0)*u; y=y0+(y1-y0)*v; q=V((x*5,y*5,y0)); hh=.050+.030*(1-v)+.030*noise.noise(q)+.012*noise.noise(q*3.7)+.005*noise.noise(q*11); hh*=min(1,(u/.16))**.5*(1-max(0,(u-.72)/.28)**2*.85)*min(1,v/.02,(1-v)/.02)**.5; hh-=.022*max(0,noise.noise(V((y*9,x*9,3)))-.25); vs.append((x+.006*noise.noise(q*4),y,z0+max(.001,hh)))
        fs=[(i*(ny+1)+j,(i+1)*(ny+1)+j,(i+1)*(ny+1)+j+1,i*(ny+1)+j+1) for i in range(nx) for j in range(ny)]; me=bpy.data.meshes.new('W24_窗台雪'); me.from_pydata(vs,[],fs); me.materials.append(m); me.polygons.foreach_set('use_smooth',[True]*len(me.polygons)); q=bpy.data.objects.new('W24_窗台雪',me); bpy.context.scene.collection.objects.link(q)

def build(dusk=1.0,sun=(1.2,4.0),grime=1.0,fog=1.0,clouds=1.0,gain=1.0,outside=True):
    r=bpy.data.objects.new('W24',None); bpy.context.scene.collection.objects.link(r)
    for k,v in dict(dusk=float(dusk),az=float(sun[0]),alt=float(sun[1]),fog=float(fog),gain=float(gain),drift=0.0).items(): r[k]=v
    r['drift']=0.0; r.keyframe_insert('["drift"]',frame=1); r['drift']=.05; r.keyframe_insert('["drift"]',frame=600)
    _sky(r,clouds)
    if outside: _aerial(r)
    _glass(r,grime,fog); _frame(); _sill()
    return r
def key(r,frame,**k):
    """render script"""
    for a,b in k.items(): r[a]=float(b); r.keyframe_insert(f'["{a}"]',frame=frame)
