"""render script"""
import bpy,math
D=bpy.data

BOWL=dict(z=((.0588,.00055,1.),(.0571,.00016,.8),(.0147,.00028,.9)),petal=(16,.0158,.0125))
SAUCER=dict(r=((.0530,.0005,1.),(.0513,.00018,.8),(.0310,.0003,.8)))
LID=dict(r=((.0402,.0005,1.),(.0387,.00016,.8),(.0160,.0003,.9)))
def _mat(src,name,z=(),r=(),petal=None):
    m=src.copy();m.name='蓝线瓷_'+name;nt=m.node_tree;L=nt.links.new;b=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED');bc=b.inputs['Base Color'];old=bc.links[0].from_socket
    def M(op,*a):
        n=nt.nodes.new('ShaderNodeMath');n.operation=op
        for k,v in enumerate(a):
            if hasattr(v,'links'): L(v,n.inputs[k])
            else: n.inputs[k].default_value=v
        return n.outputs[0]
    tc=nt.nodes.new('ShaderNodeTexCoord').outputs['Object'];sp=nt.nodes.new('ShaderNodeSeparateXYZ');L(tc,sp.inputs[0]);X,Y,Z=sp.outputs
    def noise(sc,d): n=nt.nodes.new('ShaderNodeTexNoise');n.inputs['Scale'].default_value=sc;n.inputs['Detail'].default_value=d;L(tc,n.inputs['Vector']);return n.outputs[0]
    R=M('SQRT',M('ADD',M('MULTIPLY',X,X),M('MULTIPLY',Y,Y)));wob=M('MULTIPLY',M('SUBTRACT',noise(45,2),.5),.0007);fine=noise(700,3)
    def line(v,c,w,k): d=M('ABSOLUTE',M('ADD',M('SUBTRACT',v,c),wob));return M('MULTIPLY',M('MAXIMUM',M('MINIMUM',M('ADD',M('DIVIDE',M('SUBTRACT',w,d),.00012),.5),1.),0.),M('MULTIPLY',k,M('ADD',.55,M('MULTIPLY',fine,.8))))
    q=[line(Z,*a) for a in z]+[line(R,*a) for a in r]
    if petal:
        n,z0,h=petal;ph=M('SUBTRACT',M('FRACT',M('ADD',M('MULTIPLY',M('ARCTAN2',Y,X),n/(2*math.pi)),100.)),.5)
        for wd,hh in((2.06,h),(3.1,h*.70)):
            top=M('ADD',z0,M('MULTIPLY',hh,M('SQRT',M('MAXIMUM',M('SUBTRACT',1.,M('POWER',M('MULTIPLY',M('ABSOLUTE',ph),wd),2.5)),0.))));q.append(M('MULTIPLY',line(M('SUBTRACT',Z,top),0.,.00030,.9),M('MULTIPLY',M('GREATER_THAN',Z,z0+.0004),M('GREATER_THAN',R,M('ADD',.0215,M('MULTIPLY',M('SUBTRACT',Z,.0150),.95))))))
    f=q[0]
    for a in q[1:]: f=M('MAXIMUM',f,a)
    x=nt.nodes.new('ShaderNodeMix');x.data_type='RGBA';L(M('MULTIPLY',f,.92),x.inputs[0]);L(old,x.inputs[6]);x.inputs[7].default_value=(.018,.05,.21,1);L(x.outputs[2],bc);return m
def tray(col=(.20,.125,.085)):
    """render script"""
    for m in D.materials:
        if '竹' not in m.name or '茶具_' not in m.name or m.get('泡深') or not m.node_tree: continue
        for b in [n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED']:
            I=b.inputs['Base Color'];x=m.node_tree.nodes.new('ShaderNodeMix');x.data_type='RGBA';x.blend_type='MULTIPLY';x.inputs[0].default_value=1.
            if I.links: m.node_tree.links.new(I.links[0].from_socket,x.inputs[6])
            else: x.inputs[6].default_value=I.default_value
            x.inputs[7].default_value=(*col,1);m.node_tree.links.new(x.outputs[2],I);m['泡深']=1
    print('茶盘泡深',[m.name for m in D.materials if m.get('泡深')])
def paint(*names):
    out=[]
    for n in names or('盖碗','盖碗_盖'):
        o=D.objects.get(n)
        if not o: continue
        for c in(o,*o.children_recursive):
            k=c.data.name if c.type=='MESH' else ''
            sp=('碗',BOWL) if '盖碗_碗' in k else ('托',SAUCER) if '盖碗_托' in k else ('盖',LID) if '盖碗_盖' in k else None
            if not sp or c in out: continue
            for s in c.material_slots:
                if s.material and s.material.name.startswith('茶具_白瓷'): m=_mat(s.material,sp[0],**sp[1]);s.link='OBJECT';s.material=m;out.append(c)
    tray();print('蓝线',[o.name for o in out]);return out
def thin(k=1.):
    """render script"""
    done=[]
    for m in D.materials:
        n=m.name.removeprefix('茶桌_')
        if not n.startswith(('蓝线瓷','茶具_白瓷','旧瓷杯')) or not m.node_tree: continue
        for b in m.node_tree.nodes:
            if b.type!='BSDF_PRINCIPLED': continue
            b.subsurface_method='RANDOM_WALK';I=b.inputs
            for q,v in(('Subsurface Weight',.88*k),('Subsurface Radius',(1.,.70,.42)),('Subsurface Scale',.0030)):
                for l in list(I[q].links): m.node_tree.links.remove(l)
                I[q].default_value=v
            done.append(m.name)
    print('薄胎',done);return done
