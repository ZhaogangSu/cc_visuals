"""render script"""
import bpy,math
import numpy as np
D=bpy.data
def _link(o,p=None):
    bpy.context.scene.collection.objects.link(o)
    if p: o.parent=p
    return o
def _linear(idb):
    for l in idb.animation_data.action.layers:
        for s in l.strips:
            for cb in s.channelbags:
                for fc in cb.fcurves:
                    for k in fc.keyframe_points:k.interpolation='LINEAR'
class _N:
    """render script"""
    def __init__(s,nt):s.nt=nt
    def new(s,t,**k):
        n=s.nt.nodes.new('ShaderNode'+t)
        for a,v in k.items():setattr(n,a,v)
        return n
    def put(s,v,i):
        if hasattr(v,'links'):s.nt.links.new(v,i)
        else:i.default_value=v
    def m(s,op,*a):
        n=s.new('Math',operation=op)
        for i,v in enumerate(a):s.put(v,n.inputs[i])
        return n.outputs[0]
    def ss(s,x,a,b,c=0.,d=1.):
        n=s.new('MapRange',interpolation_type='SMOOTHSTEP')
        for i,v in enumerate((x,a,b,c,d)):s.put(v,n.inputs[i])
        return n.outputs[0]
    def mix(s,f,a,b):
        n=s.new('MixShader');s.put(f,n.inputs[0]);s.nt.links.new(a,n.inputs[1]);s.nt.links.new(b,n.inputs[2]);return n.outputs[0]
    def out(s,x):s.nt.links.new(x,s.new('OutputMaterial').inputs[0])
def _mat(name):
    m=D.materials.new(name);m.use_nodes=True;m.node_tree.nodes.clear();return m,_N(m.node_tree)
def steam(loc,h=.17,w=.055,gain=1.,seed=1,n=600,cam=None,off=None,lean=.012,speed=.10,layers=6,parent=None,name='热气',fade_keys=None):
    S=bpy.context.scene;cam=cam or S.camera;fps=S.render.fps;root=_link(D.objects.new(name,None),parent);root.location=loc;root.empty_display_size=.02;R=np.random.default_rng(seed);W=w*3.2
    for k in range(layers):
        m,N=_mat('%s_%d'%(name,k));L=N.nt.links.new;M=N.m;sd=float(R.uniform(0,50));tv=N.new('Value');to=tv.outputs[0]
        for f in(1,n):to.default_value=(f-1)/fps;to.keyframe_insert('default_value',frame=f)
        _linear(N.nt);uv=N.new('TexCoord');sp=N.new('SeparateXYZ');L(uv.outputs['UV'],sp.inputs[0]);v=sp.outputs[1];x=M('MULTIPLY',M('SUBTRACT',sp.outputs[0],.5),W);zz=M('MULTIPLY',v,h)
        rise=M('SUBTRACT',zz,M('MULTIPLY',to,speed*float(R.uniform(.85,1.15))))
        def noi(a,b,c,scale,det):
            cb=N.new('CombineXYZ');N.put(a,cb.inputs[0]);N.put(b,cb.inputs[1]);N.put(c,cb.inputs[2]);q=N.new('TexNoise');q.inputs['Scale'].default_value=scale;q.inputs['Detail'].default_value=det;q.inputs['Roughness'].default_value=.45;L(cb.outputs[0],q.inputs[0]);return M('SUBTRACT',q.outputs[0],.5)
        slow=M('ADD',M('MULTIPLY',to,.012),sd)
        sway=M('MULTIPLY',noi(sd,rise,slow,11.,1.),M('MULTIPLY',v,w*1.9))
        curl=M('MULTIPLY',noi(M('MULTIPLY',x,1.),rise,slow,26.,1.),M('ADD',.006,M('MULTIPLY',v,.040)))
        X=M('SUBTRACT',M('ADD',M('ADD',x,sway),curl),M('MULTIPLY',M('MULTIPLY',v,v),lean))
        a=noi(X,M('MULTIPLY',rise,.62),slow,34.,1.6);b=noi(M('ADD',X,.7),M('MULTIPLY',rise,.8),slow,15.,0.)
        body=M('MULTIPLY',N.ss(a,-.13,.27),N.ss(b,-.11,.17))
        of=float(R.uniform(-1,1));cx=M('MULTIPLY',w*.42*of,M('ADD',.35,v));wd=M('MULTIPLY',w,M('ADD',.27,M('MULTIPLY',v,.36)));e=M('DIVIDE',M('SUBTRACT',X,cx),wd);env=M('EXPONENT',M('MULTIPLY',M('MULTIPLY',e,e),-2.))
        ed=M('MULTIPLY',N.ss(sp.outputs[0],0.,.16),N.ss(sp.outputs[0],1.,.84))
        fade=M('MULTIPLY',N.ss(v,0.,.20),N.ss(v,1.,.18));f=M('MULTIPLY',M('MULTIPLY',M('MULTIPLY',body,env),fade),ed)
        if off:f=M('MULTIPLY',f,N.ss(M('SUBTRACT',to,M('DIVIDE',zz,speed)),off[0],off[1],1.,0.))
        if fade_keys:
            gv=N.new('Value').outputs[0]
            for q,g_ in fade_keys: gv.default_value=g_;gv.keyframe_insert('default_value',frame=q)
            f=M('MULTIPLY',f,gv)
        lw=N.new('LayerWeight');lw.inputs[0].default_value=.5;f=M('MULTIPLY',f,N.ss(lw.outputs['Facing'],.85,.35))
        f=M('MINIMUM',M('MULTIPLY',f,.20*gain*6/layers),.9)
        tl=N.new('BsdfTranslucent');tl.inputs['Color'].default_value=(.93,.95,.97,1);tr=N.new('BsdfTransparent');N.out(N.mix(f,tr.outputs[0],tl.outputs[0]));m.node_tree.nodes[-1].name='出'
        me=D.meshes.new(name);me.from_pydata([(-W/2,0,0),(W/2,0,0),(W/2,0,h),(-W/2,0,h)],[],[(0,1,2,3)]);u=me.uv_layers.new()
        for i,c in enumerate(((0,0),(1,0),(1,1),(0,1))):u.data[i].uv=c
        me.materials.append(m);o=_link(D.objects.new('%s_面%d'%(name,k),me),root);o.visible_shadow=o.visible_diffuse=False
        p=(k-(layers-1)/2)/layers*w*.55;o.location=(p*float(R.uniform(-1,1)),p*float(R.uniform(-1,1)),0)
        if cam:c=o.constraints.new('LOCKED_TRACK');c.target=cam;c.track_axis='TRACK_NEGATIVE_Y';c.lock_axis='LOCK_Z'
    return root
