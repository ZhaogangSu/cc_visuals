"""真实感公用库（Blender 5.3）。在 take.py 里，景和镜头都做完以后、T.finish 之前调用：

    import look
    look.wear(.6)                       # 全场材质加：指纹和油污、积灰、缝里的脏、磨圆的边、每件东西颜色深浅不一
    look.haze(.010, box=((x0,y0,z0),(x1,y1,z1)))   # 薄雾：灯有光柱，远处退下去。室内 .006–.02，户外雪夜 .002–.006
    look.camera(cam, focus=物体或点, frames=(1,N))  # 电影机：按距离自动算光圈，椭圆虚化，可以移焦
    look.lowkey(key=['桌上灯管'], fill=.12)         # 只留主光，其余灯压到原来的几分之几
成像（颗粒、高光红晕、暗角、调色）在出片时统一加，各台不要自己做。预览想看效果：python3 look_post.py 入.png 出.jpg
"""
import bpy, math
from mathutils import Vector
SKIP=('TXT','雪','snow','屏','screen','glass','玻璃','水','water','LOOK')

def _wear_group():
    g=bpy.data.node_groups.get('LOOK_WEAR2')
    if g: return g
    g=bpy.data.node_groups.new('LOOK_WEAR2','ShaderNodeTree'); I=g.interface
    for n,t,d in(('Color','NodeSocketColor',(.5,.5,.5,1)),('Roughness','NodeSocketFloat',.5),('Amount','NodeSocketFloat',1.0),('Metallic','NodeSocketFloat',0.0)):
        I.new_socket(n,in_out='INPUT',socket_type=t).default_value=d
    I.new_socket('Color',in_out='OUTPUT',socket_type='NodeSocketColor'); I.new_socket('Roughness',in_out='OUTPUT',socket_type='NodeSocketFloat'); I.new_socket('Height',in_out='OUTPUT',socket_type='NodeSocketFloat')
    N=g.nodes; L=g.links; gi=N.new('NodeGroupInput'); go=N.new('NodeGroupOutput')
    def M(op,a,b=None,c=None,clamp=False):
        n=N.new('ShaderNodeMath'); n.operation=op; n.use_clamp=clamp
        for i,v in enumerate((a,b,c)):
            if v is None: continue
            if hasattr(v,'links'): L.new(v,n.inputs[i])
            else: n.inputs[i].default_value=v
        return n.outputs[0]
    geo=N.new('ShaderNodeNewGeometry'); oi=N.new('ShaderNodeObjectInfo'); tc=N.new('ShaderNodeTexCoord')
    add=N.new('ShaderNodeVectorMath'); add.operation='MULTIPLY_ADD'; L.new(oi.outputs['Random'],add.inputs[0]); add.inputs[1].default_value=(37,19,53); L.new(tc.outputs['Object'],add.inputs[2])
    def noise(sc,det=6,rough=.6,dist=0,stretch=None):
        n=N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=sc; n.inputs['Detail'].default_value=det; n.inputs['Roughness'].default_value=rough; n.inputs['Distortion'].default_value=dist
        v=add.outputs[0]
        if stretch: mp=N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=stretch; mp.inputs['Rotation'].default_value=(.3,.5,.9); L.new(v,mp.inputs[0]); v=mp.outputs[0]
        L.new(v,n.inputs['Vector']); return n.outputs[0]
    def ramp(x,a,b,c=0,d=1):
        m=N.new('ShaderNodeMapRange'); m.interpolation_type='SMOOTHSTEP'; L.new(x,m.inputs[0])
        for i,v in enumerate((a,b,c,d)): m.inputs[i+1].default_value=v
        return m.outputs[0]
    big=noise(1.7,5,.6,.6); smear=noise(9,4,.65,1.6,(1,3.2,1)); fine=noise(160,3,.6); scr=noise(26,2,.5,0,(1,34,1))
    amt=gi.outputs['Amount']
    ao=N.new('ShaderNodeAmbientOcclusion'); ao.samples=4; ao.inputs['Distance'].default_value=.07
    crev=M('MULTIPLY',ramp(ao.outputs['AO'],.92,.45),ramp(big,.3,.65,.35,1)); crev=M('MULTIPLY',crev,amt,clamp=True)
    up=N.new('ShaderNodeSeparateXYZ'); L.new(geo.outputs['Normal'],up.inputs[0])
    dust=M('MULTIPLY',ramp(up.outputs[2],.55,.98),ramp(big,.38,.72,.05,.42)); dust=M('MULTIPLY',dust,ramp(smear,.62,.36,.25,1)); dust=M('MULTIPLY',dust,amt,clamp=True)
    # 浅色的东西（白墙、瓷、塑料、雪）脏得轻：越浅，斑和缝里的黑越淡，不然像发霉
    bw=N.new('ShaderNodeRGBToBW'); L.new(gi.outputs['Color'],bw.inputs[0]); lum=M('MINIMUM',bw.outputs[0],1.0); lt=M('SUBTRACT',1.0,ramp(lum,.12,.65,0,.80))
    # 颜色：每件东西深浅不一 → 大片不匀 → 缝里发黑 → 上面落灰
    hsv=N.new('ShaderNodeHueSaturation'); L.new(gi.outputs['Color'],hsv.inputs['Color'])
    L.new(M('ADD',M('MULTIPLY',M('SUBTRACT',oi.outputs['Random'],.5),M('MULTIPLY',.22,M('MULTIPLY_ADD',lt,.6,.4))),M('ADD',M('MULTIPLY',M('SUBTRACT',big,.5),M('MULTIPLY',M('MULTIPLY',amt,.45),lt)),.96)),hsv.inputs['Value']); L.new(M('ADD',M('MULTIPLY',M('SUBTRACT',smear,.5),.3),.92),hsv.inputs['Saturation'])
    def mix(f,a,col):
        m=N.new('ShaderNodeMix'); m.data_type='RGBA'; L.new(f,m.inputs[0]); L.new(a,m.inputs[6]); m.inputs[7].default_value=col; return m.outputs[2]
    c=mix(M('MULTIPLY',crev,M('MULTIPLY_ADD',lt,.55,.25)),hsv.outputs[0],(.018,.014,.010,1)); c=mix(M('MULTIPLY',M('MULTIPLY',dust,.55),lt),c,(.20,.18,.155,1)); L.new(c,go.inputs['Color'])
    # 粗糙度：手印、擦痕、灰
    r=M('ADD',gi.outputs['Roughness'],M('MULTIPLY',M('SUBTRACT',smear,.46),M('MULTIPLY',amt,.42))); r=M('ADD',r,M('MULTIPLY',ramp(scr,.60,.72),M('MULTIPLY',amt,.10))); r=M('ADD',r,M('MULTIPLY',dust,.45)); r=M('MAXIMUM',M('MINIMUM',r,1.0),.045); L.new(r,go.inputs['Roughness'])
    L.new(M('ADD',M('MULTIPLY',fine,.35),M('MULTIPLY',smear,.65)),go.inputs['Height'])
    return g

def wear(amount=1.0,skip=(),bevel=.0016,only=None):
    g=_wear_group(); n=0
    for m in bpy.data.materials:
        if not m.node_tree or not m.users or any(k.lower() in m.name.lower() for k in (*SKIP,*skip)) or (only and m.name not in only): continue
        nt=m.node_tree; N=nt.nodes; L=nt.links
        if N.get('LOOK'): continue
        for b in [x for x in N if x.type=='BSDF_PRINCIPLED']:
            P=b.inputs
            if P['Transmission Weight'].default_value>.3 or P['Transmission Weight'].is_linked or (not P['Emission Strength'].is_linked and P['Emission Strength'].default_value>.3 and max(P['Emission Color'].default_value[:3])>.05): continue
            w=N.new('ShaderNodeGroup'); w.node_tree=g; w.name='LOOK'; w.inputs['Amount'].default_value=amount
            for k in('Base Color','Roughness'):
                a=w.inputs['Color' if k=='Base Color' else k]
                if P[k].is_linked: L.new(P[k].links[0].from_socket,a)
                else: a.default_value=P[k].default_value
                L.new(w.outputs['Color' if k=='Base Color' else k],P[k])
            bp=N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=.10*amount; bp.inputs['Distance'].default_value=.002; L.new(w.outputs['Height'],bp.inputs['Height'])
            if P['Normal'].is_linked: L.new(P['Normal'].links[0].from_socket,bp.inputs['Normal'])
            elif bevel:
                bv=N.new('ShaderNodeBevel'); bv.samples=4; bv.inputs['Radius'].default_value=bevel; L.new(bv.outputs[0],bp.inputs['Normal'])
            L.new(bp.outputs[0],P['Normal']); n+=1
    print('做旧',n,'种材质'); return n

def haze(density=.01,box=None,color=(.93,.95,1),aniso=.55):
    s=bpy.context.scene
    if not box:
        P=[o.matrix_world@Vector(c) for o in s.objects if o.type=='MESH' and not o.hide_render for c in o.bound_box]; box=[[f(p[i] for p in P) for i in range(3)] for f in(min,max)]
    a,b=map(Vector,box); me=bpy.data.meshes.new('LOOK_HAZE'); V=[(x,y,z) for x in(a.x,b.x) for y in(a.y,b.y) for z in(a.z,b.z)]
    me.from_pydata(V,[],[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]); o=bpy.data.objects.new('LOOK_HAZE',me); s.collection.objects.link(o)
    m=bpy.data.materials.new('LOOK_HAZE'); m.use_nodes=True; nt=m.node_tree; nt.nodes.clear(); out=nt.nodes.new('ShaderNodeOutputMaterial'); v=nt.nodes.new('ShaderNodeVolumePrincipled')
    v.inputs['Density'].default_value=density; v.inputs['Color'].default_value=(*color,1); v.inputs['Anisotropy'].default_value=aniso; nt.links.new(v.outputs[0],out.inputs['Volume']); me.materials.append(m); return o

def lowkey(key=(),fill=.12):
    """只留主光：名字在 key 里的灯不动，其余灯（带关键帧的一起）压到 fill。"""
    from bpy_extras import anim_utils
    done=set()
    for o in bpy.context.scene.objects:
        if o.type!='LIGHT' or o.data in done or any(k in o.name for k in key): continue
        d=o.data; done.add(d); d.energy*=fill; ad=d.animation_data
        if ad and ad.action:
            for bag in [b for ly in ad.action.layers for st in ly.strips for b in st.channelbags]:
                for fc in bag.fcurves:
                    if fc.data_path=='energy':
                        for k in fc.keyframe_points: k.co.y*=fill; k.handle_left.y*=fill; k.handle_right.y*=fill

def camera(cam,focus=None,depth=.30,ratio=1.33,blades=0,fstop=None,frames=None):
    """电影机。focus 是物体或点；depth 是清楚的前后范围占对焦距离的比例（.15 很虚，.3 平常，.6 比较实），光圈按距离自动算，近拍不会整张糊掉。
    镜头在走就给 frames=(起,止)，逐 6 帧重算距离和光圈并打关键帧（focus 可以是 [(帧,点或物体),…] 来移焦）。"""
    s=bpy.context.scene; c=cam.data; d=c.dof; d.use_dof=True; d.focus_object=None; d.aperture_ratio=ratio; d.aperture_blades=blades
    P=lambda o: o.matrix_world.translation.copy() if hasattr(o,'matrix_world') else Vector(o)
    def at(f):
        if not isinstance(focus,list): return P(focus)
        k=[x for x in focus if x[0]<=f] or focus[:1]; a=k[-1]; n=[x for x in focus if x[0]>f]
        if not n: return P(a[1])
        t=max(0,min(1,(f-a[0])/max(1,n[0][0]-a[0]))); t=t*t*(3-2*t); return P(a[1]).lerp(P(n[0][1]),t)
    def one(f,key):
        z=max(.05,-(cam.matrix_world.inverted()@at(f)).z) if focus is not None else max(.05,d.focus_distance)
        d.focus_distance=z; d.aperture_fstop=fstop or max(1.4,min(22,depth*c.lens**2/(2*.025*z*1000)))
        if key: d.keyframe_insert('focus_distance',frame=f); d.keyframe_insert('aperture_fstop',frame=f)
    if frames:
        now=s.frame_current; ad=c.animation_data
        if ad and ad.action:                       # 先清掉机位函数早先逐帧写的对焦键，不然新旧混在一起，焦点每 6 帧跳一下
            for bag in [b for ly in ad.action.layers for st in ly.strips for b in st.channelbags]:
                for fc in [q for q in bag.fcurves if q.data_path.startswith('dof.')]: bag.fcurves.remove(fc)
        for f in sorted({*range(int(frames[0]),int(frames[1])+1,6),int(frames[1])}): s.frame_set(f); one(f,True)
        s.frame_set(now)
    else: bpy.context.view_layer.update(); one(s.frame_current,False)
