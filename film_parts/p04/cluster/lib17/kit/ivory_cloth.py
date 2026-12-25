"""render script"""
import bpy,math,os,random,numpy as np
from mathutils import Vector,Matrix
from rosary import _T,_tube,_grid
D=bpy.data;HERE=os.path.dirname(os.path.abspath(__file__));FPS=30;NAP=.56
def _img(n):
    p=os.path.join(HERE,f'ivory_cloth_{n}.jpg');i=D.images.load(p,check_existing=True);i.colorspace_settings.name='Non-Color';return i
def _coll():
    c=D.collections.get('KIT_CLOTH') or D.collections.new('KIT_CLOTH');s=bpy.context.scene.collection
    if c.name not in s.children: s.children.link(c)
    return c
def _tex(s,name,vec,box=False,ext='REPEAT'):
    n=s.n('ShaderNodeTexImage',image=_img(name),extension=ext)
    if box: n.projection='BOX';n.projection_blend=.3
    s.put(n.inputs[0],vec);return n.outputs[0]
def _attr(s,n,typ='GEOMETRY',out='Vector'): return s.n('ShaderNodeAttribute',attribute_name=n,attribute_type=typ).outputs[out]
def _vm(s,op,a,b=None,c=None,out=0):
    n=s.n('ShaderNodeVectorMath',operation=op)
    for i,v in enumerate((a,b,c)):
        if v is not None: s.put(n.inputs['Scale'] if op=='SCALE' and i==1 else n.inputs[i],v)
    return n.outputs['Value'] if op in('DOT_PRODUCT','LENGTH') else n.outputs[0]
def _sep(s,v): n=s.n('ShaderNodeSeparateXYZ');s.put(n.inputs[0],v);return n.outputs
def _comb(s,*v):
    n=s.n('ShaderNodeCombineXYZ')
    for i,q in enumerate(v): s.put(n.inputs[i],q)
    return n.outputs[0]
LIGHT=(.80,.715,.565);DEEP=(.43,.335,.215)
def _stains(s,c,rest,flip=1,k=1.):
    """render script"""
    x,y,z=_sep(s,rest);uv=_comb(s,s.math('ADD',s.math('MULTIPLY',x,1/.64),.5),s.math('ADD',s.math('MULTIPLY',y,flip/2.2),.5),0);r,g,b=_sep(s,_tex(s,'stain',uv,ext='EXTEND'))
    c=s.mix(s.math('MULTIPLY',r,.62*k),c,s.mix(.62,c,(.60,.44,.235)));c=s.mix(s.math('MULTIPLY',b,.55*k),c,(.36,.27,.165))
    grain=s.rng(s.math('ADD',s.math('MULTIPLY',g,.75),s.math('MULTIPLY',s.math('SUBTRACT',s.noise(rest,1500,2,.7),.5),1.9)),.50,.85);sm=s.math('ADD',s.math('MULTIPLY',grain,.42),s.math('MULTIPLY',g,.20),clamp=True)
    return s.mix(s.math('MULTIPLY',sm,k),c,s.mix(s.noise(rest,240,2),(.40,.135,.018),(.62,.27,.035)))
def velvet_mat(name,flip=1,off=(0,0),nap=(0,1),thin=.10,shade=1.):
    m=D.materials.get(name)
    if m: return m
    s=_T(name);p=s.p;rest=_attr(s,'kit_rest');x,y,z=_sep(s,rest);geo=s.n('ShaderNodeNewGeometry');N=geo.outputs['Normal'];I=geo.outputs['Incoming']
    warp=s.math('MULTIPLY',s.math('SUBTRACT',s.noise(rest,45,2),.5),.004);uv=_comb(s,s.math('ADD',s.math('MULTIPLY',s.math('ADD',x,warp),1/NAP),off[0]),s.math('ADD',s.math('MULTIPLY',s.math('ADD',y,warp),flip/NAP),off[1]),0)
    lx,ly,cr=_sep(s,_tex(s,'nap',uv));lx=s.math('MULTIPLY',s.math('SUBTRACT',lx,.5),2);ly=s.math('MULTIPLY',s.math('SUBTRACT',ly,.5),2*flip)
    if tuple(nap)!=(0,1): lx,ly=s.math('ADD',s.math('MULTIPLY',lx,nap[1]),s.math('MULTIPLY',ly,nap[0])),s.math('SUBTRACT',s.math('MULTIPLY',ly,nap[1]),s.math('MULTIPLY',lx,nap[0]))
    vt=s.n('ShaderNodeVectorTransform',vector_type='VECTOR',convert_from='OBJECT',convert_to='WORLD');s.put(vt.inputs[0],_comb(s,lx,ly,0));L=vt.outputs[0]
    t=_vm(s,'SUBTRACT',L,_vm(s,'SCALE',N,_vm(s,'DOT_PRODUCT',L,N)))
    T=_vm(s,'NORMALIZE',_vm(s,'ADD',N,_vm(s,'SCALE',t,1.15)));Nf=_vm(s,'NORMALIZE',_vm(s,'SUBTRACT',N,_vm(s,'SCALE',t,.62*shade)))
    sv=_vm(s,'SCALE',rest,1/.284);fr=_tex(s,'velvet_r',sv,True);fh=_tex(s,'velvet_h',sv,True)
    d=s.math('ABSOLUTE',_vm(s,'DOT_PRODUCT',T,I));tuft=s.noise(s.mapping(rest,(1,.8,1)),2600,2,.6);row=s.math('ADD',.5,s.math('MULTIPLY',.5,s.math('SINE',s.math('ADD',s.math('MULTIPLY',y,2*math.pi/.00046),s.math('MULTIPLY',s.noise(rest,70,2),9)))))
    see=s.math('ADD',d,s.math('ADD',s.math('MULTIPLY',s.math('SUBTRACT',tuft,.5),.42),s.math('MULTIPLY',s.math('SUBTRACT',fr,.5),-.26)));see=s.math('ADD',see,s.math('MULTIPLY',s.math('SUBTRACT',row,.5),.07))
    deep=s.math('MULTIPLY',s.rng(see,.42,1.12),s.rng(cr,.35,.85,.45,1.))
    c=s.mix(deep,LIGHT,DEEP);c=_stains(s,c,rest,flip);s.put(p.inputs['Base Color'],c)
    h=s.math('ADD',s.math('MULTIPLY',fr,.6),s.math('MULTIPLY',tuft,.9));b=s.bump(h,.00032,.75,Nf);b=s.bump(s.math('ADD',fh,s.math('MULTIPLY',cr,1.3)),.0009,.55,b);s.put(p.inputs['Normal'],b)
    s.put(p.inputs['Roughness'],s.rng(cr,.4,.9,.36,.58));p.inputs['Specular IOR Level'].default_value=.32;p.inputs['Anisotropic'].default_value=.75;s.put(p.inputs['Tangent'],_vm(s,'NORMALIZE',_vm(s,'ADD',t,_comb(s,.001,.002,.0015))))
    p.inputs['Sheen Weight'].default_value=.38;p.inputs['Sheen Roughness'].default_value=.33;p.inputs['Sheen Tint'].default_value=(1,.955,.88,1)
    if thin:
        tr=s.n('ShaderNodeBsdfTranslucent');s.put(tr.inputs[0],s.mix(.5,c,(.75,.55,.33)));mx=s.n('ShaderNodeMixShader');s.put(mx.inputs[0],thin);out=[n for n in s.t.nodes if n.type=='OUTPUT_MATERIAL'][0];s.put(mx.inputs[1],p.outputs[0]);s.put(mx.inputs[2],tr.outputs[0]);s.put(out.inputs[0],mx.outputs[0])
    s.m['kit_nap']=[flip,off[0],off[1],nap[0],nap[1]];return s.m
def crepe_mat(name='KIT_crepe'):
    m=D.materials.get(name)
    if m: return m
    s=_T(name);p=s.p;rest=_attr(s,'kit_rest');h=_tex(s,'crepe_h',_vm(s,'SCALE',rest,1/.2634),True);g=_attr(s,'kit_gather',out='Fac');v=s.noise(rest,22,4,.6)
    c=s.mix(s.rng(v,.35,.7),(.77,.69,.545),(.69,.595,.43));c=s.mix(s.rng(g,.0,.55,.55,0.),c,(.42,.31,.185));c=s.mix(s.math('MULTIPLY',s.math('SUBTRACT',1,h),.22),c,(.36,.27,.16));s.put(p.inputs['Base Color'],c)
    s.put(p.inputs['Normal'],s.bump(h,.00022,.8,s.bump(s.noise(s.mapping(rest,(1,1,.4)),160,3),.0009,.30)));s.put(p.inputs['Roughness'],s.math('ADD',.40,s.math('MULTIPLY',v,.25)));p.inputs['Specular IOR Level'].default_value=.38;p.inputs['Sheen Weight'].default_value=.12;p.inputs['Sheen Roughness'].default_value=.45
    tr=s.n('ShaderNodeBsdfTranslucent');s.put(tr.inputs[0],c);mx=s.n('ShaderNodeMixShader');s.put(mx.inputs[0],.16);out=[n for n in s.t.nodes if n.type=='OUTPUT_MATERIAL'][0];s.put(mx.inputs[1],p.outputs[0]);s.put(mx.inputs[2],tr.outputs[0]);s.put(out.inputs[0],mx.outputs[0]);return s.m
def cotton_mat(name='KIT_cotton',seed=0,rest=True,into=None):
    """render script"""
    m=D.materials.get(name)
    if m and not into: return m
    if into: s=_T.__new__(_T);s.m=into;s.t=into.node_tree;s.t.nodes.clear();s.p=s.n('ShaderNodeBsdfPrincipled');o=s.n('ShaderNodeOutputMaterial');s.t.links.new(s.p.outputs[0],o.inputs[0])
    else: s=_T(name)
    p=s.p;v=_attr(s,'kit_rest') if rest else s.n('ShaderNodeNewGeometry').outputs['Position'];v=_vm(s,'ADD',v,(seed*.37,seed*.11,seed*.23));h=_tex(s,'cotton_h',_vm(s,'SCALE',v,1/.36),True);ox=_sep(s,v)
    slub=s.noise(s.mapping(v,(3,160,160)),6,3,.6);slub=s.math('MAXIMUM',slub,s.noise(s.mapping(v,(160,3,3)),6,3,.6));lo=s.noise(v,5,5,.62,.4);mid=s.noise(v,17,5,.6,.6)
    c=s.mix(s.rng(lo,.35,.7),(.60,.605,.585),(.475,.475,.445))
    ed=s.math('SUBTRACT',1,s.math('MULTIPLY',s.math('ABSOLUTE',s.math('SUBTRACT',mid,.61)),26),clamp=True);inside=s.rng(mid,.60,.64);st=s.math('ADD',s.math('MULTIPLY',ed,.42),s.math('MULTIPLY',inside,.24));c=s.mix(st,c,(.27,.235,.185))
    sp=s.rng(s.noise(v,95,2,.5),.70,.76);c=s.mix(s.math('MULTIPLY',sp,.45),c,(.24,.16,.105));sc=s.math('MULTIPLY',s.rng(s.noise(v,420,1),.77,.80),.8)
    c=s.mix(s.math('MULTIPLY',s.math('SUBTRACT',1,h),.38),c,(.26,.26,.25));c=s.mix(sc,c,(.70,.72,.72));s.put(p.inputs['Base Color'],c)
    cr=s.math('POWER',s.math('SUBTRACT',1,s.math('MULTIPLY',s.math('ABSOLUTE',s.math('SUBTRACT',s.noise(v,26,3,.5,.8),.5)),6),clamp=True),3);cr2=s.math('POWER',s.math('SUBTRACT',1,s.math('MULTIPLY',s.math('ABSOLUTE',s.math('SUBTRACT',s.noise(v,63,2,.5,.6),.5)),6),clamp=True),3)
    b=s.bump(s.math('ADD',cr,s.math('MULTIPLY',cr2,.45)),.0011,.55);b=s.bump(s.math('ADD',h,s.math('MULTIPLY',slub,.8)),.00028,.8,b);s.put(p.inputs['Normal'],b);s.put(p.inputs['Roughness'],s.math('SUBTRACT',.86,s.math('MULTIPLY',st,.25)));p.inputs['Specular IOR Level'].default_value=.3;p.inputs['Sheen Weight'].default_value=.22;p.inputs['Sheen Roughness'].default_value=.6
    tr=s.n('ShaderNodeBsdfTranslucent');s.put(tr.inputs[0],c);mx=s.n('ShaderNodeMixShader');s.put(mx.inputs[0],.10);out=[n for n in s.t.nodes if n.type=='OUTPUT_MATERIAL'][0];s.put(mx.inputs[1],p.outputs[0]);s.put(mx.inputs[2],tr.outputs[0]);s.put(out.inputs[0],mx.outputs[0]);return s.m
def cotton_over(names):
    for i,n in enumerate(names):
        m=D.materials.get(n)
        if m: cotton_mat(n,i+3,False,into=m)
def silk_cord_mat():
    m=D.materials.get('KIT_gimp')
    if m: return m
    s=_T('KIT_gimp');v=s.n('ShaderNodeTexCoord').outputs['Object'];n=s.noise(v,3000,2);s.put(s.p.inputs['Base Color'],s.mix(s.rng(s.noise(v,60,3),.4,.7),(.70,.58,.385),(.50,.375,.215)));s.p.inputs['Roughness'].default_value=.38;s.p.inputs['Sheen Weight'].default_value=.3;s.put(s.p.inputs['Normal'],s.bump(n,.0001,.8));return s.m

def _co(me):
    k=me.shape_keys;c=np.empty(len(me.vertices)*3,'f');(k.key_blocks[0].data if k else me.vertices).foreach_get('co',c);return c.reshape(-1,3)
def _rest(me,co=None):
    a=me.attributes.get('kit_rest') or me.attributes.new('kit_rest','FLOAT_VECTOR','POINT');a.data.foreach_set('vector',(_co(me) if co is None else np.asarray(co,'f')).ravel())
def dress(o,kind='velvet',nap=(0,1),slots=None,**kw):
    _rest(o.data)
    if kind=='velvet': m=velvet_mat(kw.pop('name','KIT_velvet_'+o.name),nap=nap,**kw)
    elif kind=='crepe': m=crepe_mat()
    else: m=cotton_mat(kw.pop('name','KIT_cotton_'+o.name),**kw)
    if not o.data.materials: o.data.materials.append(m)
    for i,q in enumerate(o.data.materials):
        if slots is None or(q and q.name.split('.')[0] in slots): o.data.materials[i]=m
    return m
def _mk(name,V,F,m,parent=None,smooth=True):
    me=D.meshes.new(name);me.from_pydata(np.asarray(V).tolist(),[],[tuple(int(i) for i in f) for f in F]);me.materials.append(m)
    if smooth: me.shade_smooth()
    o=D.objects.new(name,me);_coll().objects.link(o);o.parent=parent;return o
def cord(path,name,parent,r=.0011,closed=True,pitch=.0075):
    """render script"""
    P=np.asarray(path,float);Q=np.vstack([P,P[:1]]) if closed else P;s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(Q,axis=0),axis=1))];n=int(s[-1]/.0009);u=np.linspace(0,s[-1],n,endpoint=not closed);C=np.stack([np.interp(u,s,Q[:,k]) for k in range(3)],1)
    T=np.roll(C,-3,0)-np.roll(C,3,0) if closed else np.gradient(C,axis=0);T/=np.linalg.norm(T,axis=1,keepdims=True);a=np.cross(T,[0,0,1.]);a/=np.linalg.norm(a,axis=1,keepdims=True)+1e-9;b=np.cross(T,a);tw=round(s[-1]/pitch) if closed else s[-1]/pitch;V=[];F=[]
    for ply in range(2):
        q=u/s[-1]*2*np.pi*tw+ply*np.pi;c=C+(a*np.cos(q)[:,None]+b*np.sin(q)[:,None])*r*.62;V_=[]
        for k in range(8): w=2*np.pi*k/8;V_.append(c+(a*math.cos(w)+b*math.sin(w))*r*.70)
        V_=np.stack(V_,1).reshape(-1,3);F+=[tuple(i+len(V)*0+ply*len(V_) for i in f) for f in _grid(n,8,closed)];V.append(V_)
    return _mk(name,np.concatenate(V),F,silk_cord_mat(),parent)
def _sim(which):
    z=np.load(os.path.join(HERE,f'ivory_cloth_{which}.npz'));return z['co'].astype('f')*z['s']+z['o'],z['F'],z['seam']
def _shape(o,which):
    """render script"""
    V,F,seam=_sim(which);old=_co(o.data);lo,hi=old.min(0),old.max(0);a,b=V.min(0),V.max(0);k=(hi-lo)/(b-a);k[2]=min(k[2],k[:2].mean()*1.15) if which=='pillow' else k[2];V=(V-(a+b)/2)*k+(lo+hi)/2
    V[:,2]+=lo[2]-V[:,2].min();me=D.meshes.new(o.data.name+'_kit');me.from_pydata(V.tolist(),[],[tuple(f) for f in F.tolist()]);me.shade_smooth();me.materials.append(o.data.materials[0]);o.data=me;return V[seam]
def _gather(o,amp=.0016,wave=.0062):
    """render script"""
    me=o.data;co=_co(me);n=np.empty(len(co)*3,'f');me.vertices.foreach_get('normal',n);n=n.reshape(-1,3);lo,hi=co.min(0),co.max(0);c=(lo+hi)/2;h=(hi-lo)/2;x,y=(co-c)[:,0],(co-c)[:,1];side=(h[0]-abs(x))<(h[1]-abs(y))
    s=np.where(side,y*np.sign(x),x*np.sign(y)+7);ph=2*np.pi*s/wave+2.2*np.sin(s*61)+1.5*np.sin(s*143+1)+.9*np.sin(s*331+2);w=((1+np.sin(ph))/2)**.6;w2=(1+np.sin(ph*.37+s*50))/2;g=.75*w+.25*w2
    edge=np.minimum(h[0]-abs(x),h[1]-abs(y));fade=.35+.65*np.exp(-edge/.03)
    if 'LINING' in o.name: g=np.ones(len(co));
    else: me.vertices.foreach_set('co',(co+n*((g-.6)*amp*fade)[:,None]).astype('f').ravel());me.update()
    a=me.attributes.get('kit_gather') or me.attributes.new('kit_gather','FLOAT','POINT');a.data.foreach_set('value',g.astype('f'))
def _subdiv(o,n=1):
    import bmesh
    bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.subdivide_edges(bm,edges=bm.edges[:],cuts=n,use_grid_fill=True,smooth=0);bm.to_mesh(o.data);bm.free();o.data.shade_smooth()
def upgrade(shape=True,lint_=True):
    g=lambda n:D.objects.get(n);M,P=g('MATTRESS'),g('PILLOW')
    if shape:
        for o,w in((M,'mattress'),(P,'pillow')):
            if o and os.path.exists(os.path.join(HERE,f'ivory_cloth_{w}.npz')) and not o.data.name.endswith('_kit'):
                seam=_shape(o,w);c=cord(seam,o.name+'_CORD',o,.0013 if w=='pillow' else .0015);c.hide_render=o.hide_render
    for i,o in enumerate((M,P)):
        if o: dress(o,'velvet',flip=1,off=((.13,.31),(.62,.77))[i],thin=.04)
    v=g('VELVET_SHEET')
    if v: dress(v,'velvet',slots=('S16_velvet_flat',),flip=-1,off=(.37,.55),thin=.14)
    for n in('LID_HEAD_TUFT','LID_FOOT_TUFT','LID_HEAD_BUTTONS','LID_FOOT_BUTTONS','THROW'):
        o=g(n)
        if o: dress(o,'velvet',name='KIT_velvet_lid' if 'LID' in n else 'KIT_velvet_throw',off=(.2,.1),thin=.03,flip=-1)
    for n in('LID_HEAD_PUFF','LID_FOOT_PUFF','LINING_SIDES'):
        o=g(n)
        if o:
            if 'PUFF' in n and not o.data.get('kit'): _subdiv(o,2);o.data['kit']=1;_gather(o)
            elif 'PUFF' not in n: _gather(o)
            dress(o,'crepe')
    if lint_ and v and not v.hide_render: lint(v,(0,-.3,.303),.5,90,local=True)
    if lint_ and P and not P.hide_render: lint(P,(0,-.80,.42),.25,40,local=True)

def _tris(o):
    me=o.data;me.calc_loop_triangles();t=np.empty(len(me.loop_triangles)*3,'i');me.loop_triangles.foreach_get('vertices',t);return _co(me),t.reshape(-1,3)
def _naplean(m,xy):
    """render script"""
    i=_img('nap');w,h=i.size;a=np.empty(w*h*4,'f');i.pixels.foreach_get(a);a=a.reshape(h,w,4);f,o0,o1,n0,n1=m['kit_nap'];u=((xy[:,0]/NAP+o0)%1*w).astype(int)%w;v=((xy[:,1]*f/NAP+o1)%1*h).astype(int)%h;q=a[v,u];lx=(q[:,0]-.5)*2;ly=(q[:,1]-.5)*2*f
    return np.stack([lx*n1+ly*n0,ly*n1-lx*n0],1),q[:,2]*1.2
def fibre_mat():
    m=D.materials.get('KIT_pile')
    if m: return m
    s=_T('KIT_pile');p=s.p;hi=s.n('ShaderNodeHairInfo');r=hi.outputs['Random'];k=hi.outputs['Intercept'];col=_attr(s,'kit_col','INSTANCER','Color');c=s.mix(s.rng(k,.0,.75),(.50,.385,.24),LIGHT);c=s.mix(s.math('MULTIPLY',r,.35),c,(.66,.55,.385))
    n=s.n('ShaderNodeMix',data_type='RGBA',blend_type='MULTIPLY');n.inputs[0].default_value=1;s.put(n.inputs[6],c);s.put(n.inputs[7],col);c=n.outputs[2];s.put(p.inputs['Base Color'],c);p.inputs['Roughness'].default_value=.34;p.inputs['Specular IOR Level'].default_value=.45
    tr=s.n('ShaderNodeBsdfTranslucent');s.put(tr.inputs[0],c);mx=s.n('ShaderNodeMixShader');s.put(mx.inputs[0],.42);out=[q for q in s.t.nodes if q.type=='OUTPUT_MATERIAL'][0];s.put(mx.inputs[1],p.outputs[0]);s.put(mx.inputs[2],tr.outputs[0]);s.put(out.inputs[0],mx.outputs[0]);return s.m
def _patches(n=6,R=.0042,strands=780,length=.0014):
    """render script"""
    c=D.collections.get('KIT_PILE_PATCHES')
    if c: return c
    c=D.collections.new('KIT_PILE_PATCHES');rs=np.random.RandomState(8)
    for k in range(n):
        pts=[];a=rs.rand(strands)*2*np.pi;r=R*np.sqrt(rs.rand(strands))*(.82+.18*rs.rand(strands));x,y=r*np.cos(a),r*np.sin(a);y=np.round(y/.00023)*.00023+rs.normal(0,.00003,strands)
        ln=length*rs.normal(1,.045,strands);clump=np.stack([np.sin(x*2100+k)+np.sin(y*1700+2*k),np.cos(x*1500+y*900+k)],1)*.055;lean=clump+rs.normal(0,.085,(strands,2));bend=rs.normal(0,.05,(strands,2))
        for i in range(strands):
            b=np.array([x[i],y[i],0]);d=np.array([*lean[i],1.]);e=np.array([*bend[i],0.]);pts+=[b-d*.00008,b+d*ln[i]*.5,b+(d+e)*ln[i]]
        h=D.hair_curves.new(f'KIT_pile{k}');h.add_curves([3]*strands);h.points.foreach_set('position',np.array(pts,'f').ravel());rad=np.tile(np.array([.000034,.000033,.000014],'f'),strands)*np.repeat(rs.uniform(.75,1.25,strands),3)
        at=h.attributes.get('radius') or h.attributes.new('radius','FLOAT','POINT');at.data.foreach_set('value',rad.astype('f'));h.materials.append(fibre_mat());o=D.objects.new(h.name,h);c.objects.link(o)
    return c
def _pile_nodes(target,patches):
    g=D.node_groups.new('KIT_pile','GeometryNodeTree');g.interface.new_socket('Geometry',in_out='INPUT',socket_type='NodeSocketGeometry');g.interface.new_socket('Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry');N,L=g.nodes.new,g.links.new;gi=N('NodeGroupInput');go=N('NodeGroupOutput')
    oi=N('GeometryNodeObjectInfo');oi.inputs['Object'].default_value=target;oi.transform_space='ORIGINAL';pos=N('GeometryNodeInputPosition')
    def at(n,t):
        a=N('GeometryNodeInputNamedAttribute');a.data_type=t;a.inputs[0].default_value=n;return a.outputs[0]
    def smp(i):
        s=N('GeometryNodeSampleIndex');s.data_type='FLOAT_VECTOR';s.domain='POINT';L(oi.outputs['Geometry'],s.inputs['Geometry']);L(pos.outputs[0],s.inputs['Value']);L(at(f'v{i}','INT'),s.inputs['Index']);return s.outputs[0]
    def vm(op,a,b=None):
        n=N('ShaderNodeVectorMath');n.operation=op;L(a,n.inputs[0])
        if b is not None: L(b,n.inputs['Scale'] if op=='SCALE' else n.inputs[1])
        return n.outputs[0]
    p0,p1,p2=smp(0),smp(1),smp(2);e1,e2=vm('SUBTRACT',p1,p0),vm('SUBTRACT',p2,p0);n=vm('NORMALIZE',vm('CROSS_PRODUCT',e1,e2));lin=lambda a,b:vm('ADD',vm('SCALE',e1,at(a,'FLOAT')),vm('SCALE',e2,at(b,'FLOAT')))
    P=vm('ADD',p0,lin('w1','w2'));X=vm('NORMALIZE',lin('xa','xb'));Y=vm('CROSS_PRODUCT',n,X);Z=vm('ADD',vm('SCALE',n,at('ht','FLOAT')),lin('la','lb'))
    sp=N('GeometryNodeSetPosition');L(gi.outputs[0],sp.inputs['Geometry']);L(P,sp.inputs['Position']);ci=N('GeometryNodeCollectionInfo');ci.inputs[0].default_value=patches;ci.inputs['Separate Children'].default_value=True;ci.inputs['Reset Children'].default_value=True
    ip=N('GeometryNodeInstanceOnPoints');L(sp.outputs[0],ip.inputs['Points']);L(ci.outputs[0],ip.inputs['Instance']);ip.inputs['Pick Instance'].default_value=True;L(at('kind','INT'),ip.inputs['Instance Index'])
    cm=N('FunctionNodeCombineMatrix')
    for c,v in enumerate((X,Y,Z,P)):
        s=N('ShaderNodeSeparateXYZ');L(v,s.inputs[0])
        for r in range(3): L(s.outputs[r],cm.inputs[c*4+r])
        cm.inputs[c*4+3].default_value=1 if c==3 else 0
    st=N('GeometryNodeSetInstanceTransform');L(ip.outputs[0],st.inputs[0]);L(cm.outputs[0],st.inputs['Transform']);L(st.outputs[0],go.inputs[0]);return g
def pile(o,centers,radius=.12,density=9.5,seed=1,height=1.):
    """render script"""
    m=next((q for q in o.data.materials if q and q.get('kit_nap') is not None),None) or dress(o,'velvet');co,T=_tris(o);bpy.context.view_layer.update();Mi=o.matrix_world.inverted();C=[np.array(Mi@Vector(c)) for c in centers]
    mi=np.array([list(o.data.materials).index(m)]);ti=np.empty(len(o.data.loop_triangles),'i');o.data.loop_triangles.foreach_get('material_index',ti);p0,p1,p2=co[T[:,0]],co[T[:,1]],co[T[:,2]];ce=(p0+p1+p2)/3;ds=np.min([np.linalg.norm(ce-c,axis=1) for c in C],0)
    n=np.cross(p1-p0,p2-p0);ar=np.linalg.norm(n,axis=1)/2;keep=np.nonzero((ds<radius)&(ti==mi[0])&(ar>1e-12))[0];rs=np.random.RandomState(seed);w=ar[keep]/ar[keep].sum();cnt=int(ar[keep].sum()*1e4*density)
    if cnt<1: print('#ivory_cloth.pile: nothing inside the radius on',o.name);return None
    f=keep[np.searchsorted(np.cumsum(w),(np.arange(cnt)+rs.rand(cnt))/cnt).clip(0,len(keep)-1)];a,b=rs.rand(cnt),rs.rand(cnt);s=a+b>1;a[s],b[s]=1-a[s],1-b[s];q0,e1,e2=p0[f],p1[f]-p0[f],p2[f]-p0[f];P=q0+e1*a[:,None]+e2*b[:,None];nn=n[f]/(2*ar[f])[:,None]
    ln,cr=_naplean(m,P);L3=np.column_stack([ln,np.zeros(cnt)]);ed=np.clip((radius-np.min([np.linalg.norm(P-c,axis=1) for c in C],0))/(radius*.25),0,1)
    ht=height*cr*(.25+.75*ed)*rs.normal(1,.04,cnt);L3=(L3-nn*(L3*nn).sum(1,keepdims=True))*1.15*ht[:,None]
    def bary(v):
        A,B,Cc=(e1*e1).sum(1),(e1*e2).sum(1),(e2*e2).sum(1);d1,d2=(v*e1).sum(1),(v*e2).sum(1);de=A*Cc-B*B+1e-30;return (Cc*d1-B*d2)/de,(A*d2-B*d1)/de
    x3=np.tile([1.,0,0],(cnt,1));x3=x3-nn*(x3*nn).sum(1,keepdims=True);x3+=np.where(np.linalg.norm(x3,axis=1,keepdims=True)<.1,np.cross(nn,[0,1.,0]),0)
    fl=np.where(rs.rand(cnt)<.5,1,-1)[:,None];xa,xb=bary(x3*fl);la,lb=bary(L3);me=D.meshes.new(o.name+'_PILE');me.from_pydata(P.tolist(),[],[]);at=lambda k,t,v:me.attributes.new(k,t,'POINT').data.foreach_set('value' if t!='FLOAT_COLOR' else 'color',np.ascontiguousarray(v,'i' if t=='INT' else 'f').ravel())
    for i in range(3): at(f'v{i}','INT',T[f,i])
    for k,v in dict(w1=a,w2=b,xa=xa,xb=xb,la=la,lb=lb,ht=ht).items(): at(k,'FLOAT',v)
    pt=_patches();at('kind','INT',rs.randint(0,len(pt.objects),cnt));im=_img('stain');W,H=im.size;px=np.empty(W*H*4,'f');im.pixels.foreach_get(px);px=px.reshape(H,W,4);fv=m['kit_nap'][0];u=((P[:,0]/.64+.5)*W).astype(int).clip(0,W-1);v=((P[:,1]*fv/2.2+.5)*H).astype(int).clip(0,H-1);st=px[v,u]
    col=np.ones((cnt,4));y_=st[:,:1]*.35;col[:,:3]=1-y_*(1-np.array([.80,.66,.45]));col[:,:3]*=1-st[:,2:3]*.45*(1-np.array([.55,.45,.35]));g=(st[:,1:2]*(.55+rs.normal(0,.22,(cnt,1)))).clip(0,.8);col[:,:3]=col[:,:3]*(1-g)+g*np.array([.66,.27,.05]);at('kit_col','FLOAT_COLOR',col)
    h=D.objects.new(o.name+'_PILE',me);_coll().objects.link(h);h.parent=o.parent;h.matrix_parent_inverse=o.matrix_parent_inverse.copy();h.matrix_basis=o.matrix_basis.copy();md=h.modifiers.new('pile','NODES');md.node_group=_pile_nodes(o,pt);h.hide_render=o.hide_render;print('#ivory_cloth.pile',o.name,cnt,'cushions');return h
def lint(o,center,radius,n=60,seed=5,local=False):
    """render script"""
    from mathutils.bvhtree import BVHTree
    bpy.context.view_layer.update();co,T=_tris(o);t=BVHTree.FromPolygons(co.tolist(),T.tolist());c=Vector(center) if local else o.matrix_world.inverted()@Vector(center);r=random.Random(seed);V=[[],[]];F=[[],[]]
    for i in range(n):
        a=r.uniform(0,6.28);d=radius*math.sqrt(r.random());h=t.ray_cast(Vector((c.x+d*math.cos(a),c.y+d*math.sin(a),c.z+.12)),Vector((0,0,-1)),.3)
        if h[0] is None: continue
        L=min(.016,.0045*math.exp(r.gauss(0,.55)));k=r.gauss(0,190);k2=r.gauss(0,60000);th=r.uniform(0,6.28);p=[h[0].x,h[0].y];P=[];ok=True
        for j in range(13):
            q=t.ray_cast(Vector((p[0],p[1],h[0].z+.05)),Vector((0,0,-1)),.1)
            if q[0] is None: ok=False;break
            P.append((p[0],p[1],q[0].z+.0011+.0005*math.sin(j*.7+i)));th+=(k+k2*j*L/12)*L/12;p=[p[0]+math.cos(th)*L/12,p[1]+math.sin(th)*L/12]
        if not ok: continue
        w=1 if r.random()<.18 else 0;v,f=_tube(P,r.uniform(.000011,.00002),4);b=sum(len(x) for x in V[w]);V[w].append(v);F[w]+=[tuple(x+b for x in q) for q in f]
    def mt(nm,col):
        m=D.materials.get(nm)
        if not m: s=_T(nm);s.p.inputs['Base Color'].default_value=(*col,1);s.p.inputs['Roughness'].default_value=.4;m=s.m
        return m
    out=[]
    for w,(nm,col) in enumerate((('KIT_lint',(.86,.82,.74)),('KIT_lint_dark',(.10,.09,.10)))):
        if V[w]: h=_mk(o.name+'_LINT',np.concatenate(V[w]),F[w],mt(nm,col),o.parent);h.matrix_basis=o.matrix_basis.copy();h.matrix_parent_inverse=o.matrix_parent_inverse.copy();h.hide_render=o.hide_render;out.append(h)
    return out

def ring_keys(starts,on=.9,level=1.):
    k=[(0,0)]
    for s in starts: k+=[(s,0),(s+.10,.9*level),(s+.22,level),(s+on-.14,.93*level),(s+on+.05,0)]
    return k
def velvet_glow(center,size,pulse_keys,obj=None,gaps=None,strength=1.6,color=(.50,.70,1.),line=.0030,leak=.30):
    """render script"""
    o=obj or D.objects['VELVET_SHEET'];m=next((q for q in o.data.materials if q and q.get('kit_nap') is not None),None) or dress(o,'velvet',thin=.14)
    m=m.copy();m.name='KIT_velvet_glow_'+o.name
    for i,q in enumerate(o.data.materials):
        if q and q.get('kit_nap') is not None: o.data.materials[i]=m
    s=_T.__new__(_T);s.m=m;s.t=m.node_tree;s.p=next(n for n in s.t.nodes if n.type=='BSDF_PRINCIPLED');bpy.context.view_layer.update();Mi=o.matrix_world.inverted();c=Mi@Vector(center);rest=_attr(s,'kit_rest');x,y,z=_sep(s,rest)
    gl=[(Mi@Vector((g,center[1],center[2]))).x for g in(gaps if gaps is not None else (center[0]-.049,center[0]+.017))]
    wob=s.math('MULTIPLY',s.math('SUBTRACT',s.noise(rest,16,2),.5),.014);X=s.math('ADD',s.math('SUBTRACT',x,c.x),wob);Y=s.math('ADD',s.math('SUBTRACT',y,c.y),wob);x1=s.math('ADD',x,s.math('MULTIPLY',wob,.10))
    soft=lambda a,h,w:s.rng(s.math('ABSOLUTE',a),h-w,h+w,1.,0.);gs=lambda a,sg:s.math('EXPONENT',s.math('MULTIPLY',s.math('MULTIPLY',a,a),-1/(2*sg*sg)))
    rect=s.math('MULTIPLY',soft(X,size[0]/2,size[0]*.32),soft(Y,size[1]/2,size[1]*.22));far=soft(Y,size[1]/2+.05,.075);tot=s.math('MULTIPLY',rect,leak);r2=s.math('ADD',s.math('MULTIPLY',X,X),s.math('MULTIPLY',s.math('MULTIPLY',Y,Y),.35));tot=s.math('ADD',tot,s.math('MULTIPLY',s.math('EXPONENT',s.math('MULTIPLY',r2,-1/(2*(size[0]*.75)**2))),leak*.35))
    for i,g in enumerate(gl):
        q=s.math('SUBTRACT',x1,g);wd=s.rng(s.noise(_comb(s,i*3.1,y,0),14,2),.32,.68,.35,1.);near=gs(s.math('SUBTRACT',c.x,g),size[0]*.8);tot=s.math('ADD',tot,s.math('MULTIPLY',s.math('MULTIPLY',s.math('ADD',s.math('MULTIPLY',gs(q,line),.95),s.math('MULTIPLY',gs(q,line*3.6),.32)),s.math('MULTIPLY',wd,far)),near))
    warp=s.math('ABSOLUTE',s.math('SINE',s.math('ADD',s.math('MULTIPLY',x,math.pi/.00034),s.math('MULTIPLY',s.noise(rest,160,2),2.4))));weft=s.math('ABSOLUTE',s.math('SINE',s.math('ADD',s.math('MULTIPLY',y,math.pi/.00046),s.math('MULTIPLY',s.noise(rest,120,2),2.6))));thr=s.noise(s.mapping(rest,(900,14,1)),1,2);thw=s.noise(s.mapping(rest,(14,800,1)),1,2)
    weave=s.math('ADD',.48,s.math('MULTIPLY',s.math('MULTIPLY',warp,weft),s.math('MULTIPLY',s.math('ADD',thr,thw),1.25)));cloud=s.rng(s.noise(rest,34,4,.6),.25,.75,.68,1.25)
    geo=s.n('ShaderNodeNewGeometry');see=s.rng(s.math('ABSOLUTE',_vm(s,'DOT_PRODUCT',geo.outputs['Normal'],geo.outputs['Incoming'])),.05,.9,.45,1.1)
    pu=s.n('ShaderNodeValue');pu.name='PULSE';tot=s.math('MULTIPLY',s.math('MULTIPLY',s.math('MULTIPLY',tot,weave),s.math('MULTIPLY',cloud,see)),pu.outputs[0]);s.put(s.p.inputs['Emission Strength'],tot)
    s.put(s.p.inputs['Emission Color'],s.mix(s.rng(tot,0,strength*.7),(color[0]*.86,color[1]*.80,color[2]*.80),color));v=pu.outputs[0]
    for t,a in pulse_keys: v.default_value=strength*a;v.keyframe_insert('default_value',frame=t*FPS+1)
    return m

class _Coat:
    """render script"""
    ST=.0125
    def __init__(c,k):
        z=np.load(os.path.join(HERE,f'ivory_cloth_coat{k}.npz'));c.V=z['co'].astype('f')*z['s']+z['o'];c.R=z['R'].astype('f')*.0001;c.F=z['F'];n=np.zeros_like(c.V);a,b,d,e=(c.V[c.F[:,i]] for i in range(4));fn=np.cross(d-a,e-b)
        for i in range(4): np.add.at(n,c.F[:,i],fn)
        c.N=n/(np.linalg.norm(n,axis=1,keepdims=True)+1e-12);c.i=np.round((c.R[:,0]+.01)/c.ST).astype(int);c.j=np.round(c.R[:,1]/c.ST).astype(int);c.j0=c.j.min();c.G=-np.ones((c.i.max()+2,c.j.max()-c.j0+2),int);c.G[c.i,c.j-c.j0]=np.arange(len(c.V))
        s=np.sign(c.N[c.V[:,2]>-.01][:,2].mean());c.N*=s;c.fl=s<0
    def at(c,u,v,off=0.):
        u,v=np.broadcast_arrays(np.asarray(u,float),np.asarray(v,float));a=(u+.01)/c.ST;b=v/c.ST-c.j0;i=np.clip(np.floor(a).astype(int),0,c.G.shape[0]-2);j=np.clip(np.floor(b).astype(int),0,c.G.shape[1]-2);fa,fb=(a-i),(b-j);P=N=W=0
        for di,dj,w in((0,0,(1-fa)*(1-fb)),(1,0,fa*(1-fb)),(0,1,(1-fa)*fb),(1,1,fa*fb)):
            g=c.G[i+di,j+dj];w=np.where(g<0,1e-6*(g<0),np.maximum(w,1e-5));w=np.where(g<0,0,w)[...,None];P=P+c.V[g]*w;N=N+c.N[g]*w;W=W+w
        ok=W[...,0]>.2;W=np.maximum(W,1e-9);P=P/W;N=N/(np.linalg.norm(N,axis=-1,keepdims=True)+1e-9);return P+N*np.asarray(off,float)[...,None],N,ok
def _strip(c,name,u0,u1,v0,v1,h,m,bulge=0.,step=.0045):
    """render script"""
    nu,nv=max(3,int((u1-u0)/step)),max(5,int((v1-v0)/step));e=np.r_[0,.0004,.0012];U=np.unique(np.r_[u0+e,np.linspace(u0+.003,u1-.003,nu),u1-e]);Vv=np.unique(np.r_[v0+e,np.linspace(v0+.003,v1-.003,nv),v1-e]);A,B=np.meshgrid(U,Vv,indexing='ij')
    d=np.minimum(np.minimum(A-u0,u1-A),np.minimum(B-v0,v1-B));H=h*np.sqrt(np.clip(1-(1-np.clip(d/.0012,0,1))**2,0,1))-.0003+bulge*np.clip(np.sin(np.pi*(A-u0)/(u1-u0)),0,1)*np.sin(np.pi*(B-v0)/(v1-v0))+.0005*np.sin(A*310+B*90)*np.sin(B*260)*(d>.0015);P,N,ok=c.at(A,B,H);n,k=A.shape;ok=ok.ravel()
    F=[f for f in _grid(n,k,False,False) if ok[list(f)].all()];o=_mk(name,P.reshape(-1,3),F,m);_rest(o.data,np.stack([A,B,0*A],-1).reshape(-1,3));return o
def _stitches(c,pts,off,parts,step=.0024):
    for (a,b),(d,e) in zip(pts,pts[1:]):
        L=math.hypot(d-a,e-b);n=int(L/step);t=(np.arange(n)+.5)/n;U=a+(d-a)*t;W=b+(e-b)*t;q=np.array([d-a,e-b])/L*step*.34;x0,_,o0=c.at(U-q[0],W-q[1],off);x1,_,_=c.at(U,W,off+.00028);x2,_,o2=c.at(U+q[0],W+q[1],off)
        for i in range(n):
            if o0[i] and o2[i]: parts.append(_tube([x0[i],x1[i],x2[i]],np.array([.00012,.00021,.00012]),5))
def _button(r=.0095):
    pr=[(.0001,.0017),(r*.52,.0017),(r*.66,.0020),(r*.76,.0031),(r*.88,.0033),(r*.97,.0027),(r,.0014),(r*.92,.0002),(.0002,.0001)];a=np.linspace(0,2*np.pi,28,endpoint=False);v=np.concatenate([np.stack([q*np.cos(a),q*np.sin(a),0*a+z],1) for q,z in pr]);f=[q[::-1] for q in _grid(len(pr),28)];parts=[(v,f,0)]
    for i in range(4):
        b=math.pi/4+i*math.pi/2;k=np.linspace(0,2*np.pi,10,endpoint=False);w=np.stack([.0022*math.cos(b)+.0009*np.cos(k),.0022*math.sin(b)+.0009*np.sin(k),0*k+.00175],1);parts.append((w,[tuple(range(10))],1))
    for s in(-1,1):
        for t in(-.00035,.00035): d=np.array([math.cos(math.pi/4),s*math.sin(math.pi/4),0]);n=np.array([-d[1],d[0],0]);w,f=_tube([-d*.0024+n*t+[0,0,.0012],-d*.0018+n*t+[0,0,.0021],n*t+[0,0,.00235],d*.0018+n*t+[0,0,.0021],d*.0024+n*t+[0,0,.0012]],.00024,6);parts.append((w,f,2))
    return parts
def coats():
    """render script"""
    from rosary import _me,_join
    C=D.collections.get('白大褂铺车');out=[]
    if not C: print('#ivory_cloth.coats: collection not in this file');return out
    if not all(os.path.exists(os.path.join(HERE,f'ivory_cloth_coat{k}.npz')) for k in range(3)):
        for k,n in enumerate(('白大褂0','白大褂1','白大褂2','枕头大褂')):
            o=D.objects.get(n)
            if o: dress(o,'cotton',seed=k);out.append(o)
        print('#ivory_cloth.coats: only the cloth is new, shapes and seams are not ready');return out
    s=D.materials.get('KIT_button') or _T('KIT_button').m;p=[n for n in s.node_tree.nodes if n.type=='BSDF_PRINCIPLED'][0];p.inputs['Base Color'].default_value=(.60,.565,.47,1);p.inputs['Roughness'].default_value=.27
    hole=D.materials.get('KIT_button_hole') or _T('KIT_button_hole').m;hole.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.02,.02,.02,1);th=D.materials.get('KIT_thread') or _T('KIT_thread').m;th.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.50,.50,.465,1);th.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value=.7
    BM=_me('KIT_button',_button(),[s,hole,th],None,45);before=set(_coll().objects)
    for k in range(3):
        o=D.objects.get(f'白大褂{k}')
        if not o: continue
        c=_Coat(k);m=cotton_mat(f'KIT_cotton{k}',k);me=D.meshes.new(f'KIT_coat{k}');F=c.F[:,::-1] if c.fl else c.F;me.from_pydata(c.V.tolist(),[],[tuple(int(i) for i in f) for f in F]);me.shade_smooth();me.materials.append(m);_rest(me,np.column_stack([c.R,0*c.R[:,0]]));o.data=me;o.modifiers.clear();q=o.modifiers.new('s','SUBSURF');q.levels=q.render_levels=1;q=o.modifiers.new('t','SOLIDIFY');q.thickness=.0011;q.offset=-1
        _strip(c,f'KIT_hem{k}',.992,1.0135,-.268,.268,.0016,m);_strip(c,f'KIT_placket{k}',.085,1.0,-.020,.020,.0014,m);T=[]
        _stitches(c,[(.9945,-.265),(.9945,.265)],.0016,T);_stitches(c,[(.09,-.0165),(.995,-.0165)],.0014,T);_stitches(c,[(.09,.0165),(.995,.0165)],.0014,T)
        for sg in(-1,1):
            _strip(c,f'KIT_pocket{k}',.56,.72,min(sg*.075,sg*.205),max(sg*.075,sg*.205),.0014,m,.004);a,b=.079*sg,.201*sg;_stitches(c,[(.565,a),(.7165,a),(.7165,b),(.565,b)],.0014,T);_stitches(c,[(.578,a),(.578,b)],.0026,T);_stitches(c,[(.17,.232*sg),(.99,.262*sg)],.0004,T)
        V,F,_=_join([(v,f,0) for v,f in T]);_mk(f'KIT_stitches{k}',V,F,th)
        for u in(.13,.27,.41,.55,.69,.83):
            P,N,ok=c.at(u,.002,.0014)
            if not ok: continue
            b=D.objects.new('KIT_button',BM);_coll().objects.link(b);b.matrix_basis=Matrix.Translation(P.tolist())@Vector((0,0,1)).rotation_difference(Vector(N.tolist())).to_matrix().to_4x4()@Matrix.Rotation(u*37,4,'Z')
        out.append(o)
    B0=out[0].matrix_basis.copy() if out else Matrix()
    for q in [x for x in _coll().objects if x not in before]: q.matrix_basis=B0@q.matrix_basis;_coll().objects.unlink(q);C.objects.link(q);q.hide_render=out[0].hide_render if out else False
    return out
