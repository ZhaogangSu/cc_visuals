"""render script"""
import bpy,os,math,random
from mathutils import Vector as V,Matrix,Euler
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));D=bpy.data
_C={}
def _col():
    c=D.collections.get('素材09')
    if not c:c=D.collections.new('素材09');bpy.context.scene.collection.children.link(c)
    return c
def _load(name):
    """render script"""
    if name not in _C:
        with D.libraries.load(f'{R}/assets/{name}.blend',link=False) as (s,d):d.objects=[o for o in s.objects if o.startswith(name+'|')]
        g={}
        for o in d.objects:g.setdefault(int(o.name.split('|')[1]),[]).append(o)
        _C[name]=g
    return _C[name]
def parts(name):
    """render script"""
    r=[]
    for i,L in sorted(_load(name).items()):
        P=[V(c) for o in L for c in o.bound_box];r.append((i,L[0].name.split('|')[3],tuple(round(max(p[k] for p in P)-min(p[k] for p in P),3) for k in range(3))))
    return r
def _pick(name,part):
    g=_load(name)
    if part is None:return min(g)
    if isinstance(part,int):return part
    for i,L in sorted(g.items()):
        if any(part in o.name.split('|')[3] for o in L):return i
    raise KeyError(f'{name} 没有 {part}：{parts(name)}')
def _rot(r):return Euler([math.radians(x) for x in ((0,0,r) if isinstance(r,(int,float)) else r)]).to_matrix().to_4x4()
def place(name,loc=(0,0,0),rot=0,scale=1,part=None,parent=None,inner=None):
    """render script"""
    e=D.objects.new('摆_'+name,None);e.empty_display_size=.02;c=_col();c.objects.link(e)
    for o in _load(name)[_pick(name,part)]:
        q=o.copy();q.name='件_'+o.name.split('|')[0]+'_'+o.name.split('|')[3];c.objects.link(q);q.hide_render=False;q.parent=e
        q.matrix_basis=(inner or Matrix())@o.matrix_basis
    if parent:e.parent=parent
    e.matrix_basis=Matrix.Translation(loc)@_rot(rot)@Matrix.Diagonal((*((scale,)*3 if isinstance(scale,(int,float)) else scale),1));return e
def scatter(name,n,box,z=0.,part=None,seed=1,scale=(.92,1.08),tilt=0.,avoid=(),gap=.004,parent=None,tries=60):
    """render script"""
    rd=random.Random(f'{name}{seed}');P=part if isinstance(part,(list,tuple)) else [part] if part is not None else sorted(_load(name));B=list(avoid);out=[]
    size={i:s for i,_,s in parts(name)}
    for k in range(n):
        p=P[k%len(P)];s=size[_pick(name,p)];sc=rd.uniform(*scale);r=.42*math.hypot(s[0],s[1])*sc
        for _ in range(tries):
            x,y=rd.uniform(box[0],box[1]),rd.uniform(box[2],box[3])
            if all(math.hypot(x-a,y-b)>r+c+gap for a,b,c in B):break
        else:continue
        B.append((x,y,r));out.append(place(name,(x,y,z(x,y) if callable(z) else z),(rd.uniform(-tilt,tilt),rd.uniform(-tilt,tilt),rd.uniform(0,360)),sc,p,parent))
    return out
def flat(name,loc,rot=0,part=None,scale=1,parent=None):
    """render script"""
    i=_pick(name,part);s=next(p[2] for p in parts(name) if p[0]==i);k=s.index(min(s))
    M=Matrix.Translation((-s[2]/2,0,s[0]/2))@Matrix.Rotation(math.pi/2,4,'Y') if k==0 else Matrix.Translation((0,s[2]/2,s[1]/2))@Matrix.Rotation(math.pi/2,4,'X') if k==1 else Matrix()
    return place(name,loc,rot,scale,i,parent,M),s[k]*scale
def books(loc,n=4,rot=0,seed=1,jitter=9,part=None,name='decorative_book_set_01',parent=None):
    """render script"""
    rd=random.Random(seed);a=parts(name);L=[a[i] for i in part] if part else rd.sample(a,min(n,len(a)));L.sort(key=lambda p:-p[2][1]*p[2][2]);z=loc[2];out=[]
    for i,_,s in L:
        e,h=flat(name,(loc[0]+rd.uniform(-.008,.008),loc[1]+rd.uniform(-.008,.008),z),rot+rd.uniform(-jitter,jitter),i,parent=parent);z+=h+.0004;out.append(e)
    return out,z
def mat(name,size=1.,coords='Object',tint=None,rough=1.,rough_add=0.,bump=1.,disp=0.,sheen=0.,rot=0,sat=1.,val=1.):
    """render script"""
    k=f'{name}_{size}_{coords}_{tint}_{rough}_{rough_add}_{bump}_{disp}_{sheen}_{rot}_{sat}_{val}';m=D.materials.get(k)
    if m:return m
    m=D.materials.new(k);nt=m.node_tree;n=nt.nodes;l=nt.links;b=n['Principled BSDF'];out=n['Material Output'];box=coords!='UV'
    tc=n.new('ShaderNodeTexCoord');mp=n.new('ShaderNodeMapping');mp.inputs['Scale'].default_value=(1/size,)*3;mp.inputs['Rotation'].default_value=(0,0,math.radians(rot));l.new(tc.outputs[coords],mp.inputs[0])
    def img(f,data=True):
        p=f'{R}/assets/tex/{name}/{f}.jpg'
        if not os.path.exists(p):return None
        t=n.new('ShaderNodeTexImage');t.image=D.images.load(p,check_existing=True);t.image.colorspace_settings.name='Non-Color' if data else 'sRGB';l.new(mp.outputs[0],t.inputs[0])
        if box:t.projection='BOX';t.projection_blend=.25
        return t.outputs[0]
    c=img('color',False)
    if sat!=1 or val!=1:h=n.new('ShaderNodeHueSaturation');h.inputs['Saturation'].default_value=sat;h.inputs['Value'].default_value=val;l.new(c,h.inputs['Color']);c=h.outputs[0]
    if tint:x=n.new('ShaderNodeMix');x.data_type='RGBA';x.blend_type='MULTIPLY';x.inputs[0].default_value=1;l.new(c,x.inputs[6]);x.inputs[7].default_value=(*tint,1);c=x.outputs[2]
    l.new(c,b.inputs['Base Color']);r=img('rough')
    if r:a=n.new('ShaderNodeMath');a.operation='MULTIPLY_ADD';a.use_clamp=True;l.new(r,a.inputs[0]);a.inputs[1].default_value=rough;a.inputs[2].default_value=rough_add;l.new(a.outputs[0],b.inputs['Roughness'])
    d=img('disp');nm=None if box else img('normal');N=None
    if nm:q=n.new('ShaderNodeNormalMap');q.inputs['Strength'].default_value=bump;l.new(nm,q.inputs['Color']);N=q.outputs[0]
    elif d:q=n.new('ShaderNodeBump');q.inputs['Strength'].default_value=min(1,.8*bump);q.inputs['Distance'].default_value=.012*size*bump;l.new(d,q.inputs['Height']);N=q.outputs[0]
    if N:l.new(N,b.inputs['Normal'])
    if disp and d:q=n.new('ShaderNodeDisplacement');q.inputs['Scale'].default_value=disp;q.inputs['Midlevel'].default_value=.5;l.new(d,q.inputs['Height']);l.new(q.outputs[0],out.inputs['Displacement']);m.displacement_method='BOTH'
    if sheen:b.inputs['Sheen Weight'].default_value=sheen;b.inputs['Sheen Roughness'].default_value=.4
    return m
