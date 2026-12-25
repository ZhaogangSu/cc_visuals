"""render script"""
import bpy,math,os,sys
from mathutils import Vector as V,Matrix
H_=os.path.dirname(os.path.abspath(__file__));T=H_+'/tablet_tex/'
W,H,TH=.2408,.1843,.0053;SW,SH=.2235,.167625;FT,BT=.0016,.0016;RC=.0150;RS=.0068
L1,L2,L3=.060,.062,.0605
O=bpy.data.objects;D=bpy.data
def rr(w,h,r,n):
    """render script"""
    return [(sx*(w/2-r)+r*math.cos(a),sy*(h/2-r)+r*math.sin(a)) for sx,sy,a0 in((1,1,0),(-1,1,90),(-1,-1,180),(1,-1,270)) for a in[math.radians(a0+90*i/n) for i in range(n+1)]]
def obj(name,v,f,mats,col,mi=None,smooth=True,uv=None,sharp=35):
    me=D.meshes.new(name);me.from_pydata(v,[],f);me.validate()
    for m in(mats if isinstance(mats,(list,tuple)) else [mats]):me.materials.append(m)
    if mi:me.polygons.foreach_set('material_index',mi)
    if smooth:me.polygons.foreach_set('use_smooth',[True]*len(me.polygons));me.set_sharp_from_angle(angle=math.radians(sharp))
    if uv:
        l=me.uv_layers.new(name='UVMap')
        for i,lp in enumerate(me.loops):l.data[i].uv=uv(me.vertices[lp.vertex_index].co)
    o=O.new(name,me);col.objects.link(o);return o
def loft(R,cap0=True,cap1=True):
    """render script"""
    n=len(R[0]);v=[p for r in R for p in r];f=[(i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j) for i in range(len(R)-1) for j in range(n)]
    if cap0:f.append(tuple(range(n))[::-1])
    if cap1:f.append(tuple((len(R)-1)*n+j for j in range(n)))
    return v,f
def ring(w,h,r,z,ins,n):return [(x,y,z) for x,y in rr(w-2*ins,h-2*ins,max(r-ins,.0003),n)]

class G:
    def __init__(s,name):
        s.m=D.materials.new('LOOK_'+name);s.t=s.m.node_tree;s.t.nodes.clear();s.o=s.t.nodes.new('ShaderNodeOutputMaterial')
    def n(s,ty,i={},name=None,**k):
        x=s.t.nodes.new(ty)
        for a,b in k.items():setattr(x,a,b)
        for a,b in i.items():
            if hasattr(b,'is_output'):s.t.links.new(b,x.inputs[a])
            else:x.inputs[a].default_value=b
        if name:x.name=x.label=name
        return x
    def math(s,op,a,b=0.,c=0.,clamp=False):return s.n('ShaderNodeMath',{0:a,1:b,2:c},operation=op,use_clamp=clamp).outputs[0]
    def rng(s,x,a,b,c=0.,d=1.):return s.n('ShaderNodeMapRange',{0:x,1:a,2:b,3:c,4:d},interpolation_type='SMOOTHSTEP').outputs[0]
    def mix(s,f,a,b,**k):return s.n('ShaderNodeMix',{0:f,6:a,7:b},data_type='RGBA',**k).outputs[2]
    def noise(s,sc,de=4,ro=.6,di=0,vec=None):
        i={2:sc,3:de,4:ro}
        x=s.n('ShaderNodeTexNoise',i);x.inputs['Distortion'].default_value=di;s.t.links.new(vec or s.n('ShaderNodeTexCoord').outputs['Object'],x.inputs[0]);return x.outputs[0]
    def out(s,x):s.t.links.new(x,s.o.inputs[0]);return s.m
def img(p,cs='sRGB'):
    i=D.images.load(p,check_existing=True);i.colorspace_settings.name=cs;return i
def glass_inputs(g):
    """render script"""
    uv=g.n('ShaderNodeAttribute',attribute_name='glass_uv').outputs['Vector'];t=g.n('ShaderNodeTexImage',{0:uv},image=img(T+'smudge.png','Non-Color'),extension='EXTEND',name='SMUDGE')
    s=g.n('ShaderNodeSeparateColor',{0:t.outputs[0]}).outputs;amt=g.n('ShaderNodeAttribute',attribute_type='OBJECT',attribute_name='smudge').outputs['Fac']
    oil=g.math('MULTIPLY',s[0],amt);dust=g.math('MULTIPLY',s[1],amt)
    ro=g.math('ADD',.035,g.math('MULTIPLY',oil,.28));return oil,dust,ro
def screen_mat():
    g=G('tablet_screen');oil,dust,ro=glass_inputs(g);uv=g.n('ShaderNodeUVMap',uv_map='UVMap').outputs[0]
    t=g.n('ShaderNodeTexImage',{0:uv},image=img(T+'screen_default.png'),extension='EXTEND',interpolation='Cubic',name='SCREEN');P=g.n('ShaderNodeAttribute',attribute_type='OBJECT',attribute_name='screen_power',name='POWER').outputs['Fac']

    lw=g.n('ShaderNodeLayerWeight',{0:.5}).outputs['Facing'];an=g.math('SUBTRACT',1.,g.math('MULTIPLY',g.math('POWER',lw,2.2),.45));lk=g.n('ShaderNodeVectorMath',{0:t.outputs[0],1:(.0016,.0018,.0024)},operation='ADD').outputs[0]
    c=g.mix(g.math('MULTIPLY',oil,.10),lk,(.030,.036,.046,1));st=g.math('MULTIPLY',g.math('MULTIPLY',P,an),1.)
    return g.out(g.n('ShaderNodeBsdfPrincipled',{'Base Color':g.mix(g.math('MINIMUM',g.math('MULTIPLY',dust,.30),1.),(.0025,.0027,.003,1),(.34,.33,.31,1)),'Roughness':ro,'IOR':1.5,'Emission Color':c,'Emission Strength':st,'Coat Weight':0.},name='SURFACE').outputs[0])
def glass_mat():
    g=G('tablet_glass');oil,dust,ro=glass_inputs(g)
    return g.out(g.n('ShaderNodeBsdfPrincipled',{'Base Color':g.mix(g.math('MULTIPLY',dust,.30),(.0028,.0029,.0032,1),(.34,.33,.31,1)),'Roughness':ro,'IOR':1.5}).outputs[0])
def alu():
    g=G('tablet_alu');fi=g.noise(2600,2,.5);sm=g.noise(38,5,.6,1.5);ge=g.n('ShaderNodeNewGeometry');ed=g.rng(ge.outputs['Pointiness'],.52,.60);nk=g.math('MULTIPLY',ed,g.rng(g.noise(420,3),.60,.66))
    c=g.mix(nk,g.mix(sm,(.30,.305,.315,1),(.37,.375,.385,1)),(.72,.72,.72,1));b=g.n('ShaderNodeBump',{'Height':fi,'Strength':.12,'Distance':.00004})
    return g.out(g.n('ShaderNodeBsdfPrincipled',{'Base Color':c,'Metallic':1.,'Roughness':g.math('ADD',.27,g.math('MULTIPLY',sm,.16)),'Normal':b.outputs[0]}).outputs[0])
def plain(n,c,r,me=0.,**k):
    g=G(n);return g.out(g.n('ShaderNodeBsdfPrincipled',{'Base Color':(*c,1),'Roughness':r,'Metallic':me,**k}).outputs[0])
def leather():
    """render script"""
    g=G('tablet_case');co=g.n('ShaderNodeTexCoord').outputs['Object'];vo=g.n('ShaderNodeTexVoronoi',{0:co,2:1500.},feature='DISTANCE_TO_EDGE').outputs[0];gr=g.rng(vo,.0,.28);n1=g.noise(55,6,.62,.8);n2=g.noise(900,3,.6);cr=g.n('ShaderNodeAttribute',attribute_name='crease').outputs['Fac']
    st=g.n('ShaderNodeMapping',{0:co,2:(0,0,.5),3:(30,900,30)}).outputs[0];sc=g.math('MULTIPLY',g.rng(g.noise(1.,3,.6,0,st),.66,.72),g.rng(n1,.5,.62))
    w=g.math('MULTIPLY',cr,g.rng(g.math('ADD',n1,g.math('MULTIPLY',n2,.35)),.50,.78));w=g.math('ADD',w,g.math('MULTIPLY',sc,.22),clamp=True)
    c=g.mix(w,g.mix(n1,(.017,.019,.023,1),(.028,.031,.037,1)),(.115,.112,.108,1));b=g.n('ShaderNodeBump',{'Height':g.math('ADD',gr,g.math('MULTIPLY',cr,g.math('MULTIPLY',g.noise(160,4,.7,2.),2.5))),'Strength':.35,'Distance':.00012})
    return g.out(g.n('ShaderNodeBsdfPrincipled',{'Base Color':c,'Roughness':g.math('SUBTRACT',.66,g.math('MULTIPLY',g.rng(n1,.45,.7),.20)),'Normal':b.outputs[0],'Specular IOR Level':.4}).outputs[0])
def attr(o,name,fn,ty='FLOAT_VECTOR'):
    a=o.data.attributes.new(name,ty,'POINT');a.data.foreach_set('vector' if ty=='FLOAT_VECTOR' else 'value',[x for v in o.data.vertices for x in(fn(v.co) if ty=='FLOAT_VECTOR' else (fn(v.co),))])
def boolean(o,cuts):
    for c in cuts:
        m=o.modifiers.new('b','BOOLEAN');m.object=c;m.operation='DIFFERENCE';m.solver='EXACT'
        with bpy.context.temp_override(object=o,active_object=o):bpy.ops.object.modifier_apply(modifier='b')
        D.objects.remove(c)
def capsule(name,cx,cy,cz,w,h,d,col,mat,n=10):
    """render script"""
    r=h/2;P=[(cy+sy*(w/2-r)+r*math.cos(a),cz+r*math.sin(a)) for sy,a0 in((1,-90),(-1,90)) for a in[math.radians(a0+180*i/n) for i in range(n+1)]];k=len(P);v=[(cx-d/2,*p) for p in P]+[(cx+d/2,*p) for p in P]
    return obj(name,v,[(j,(j+1)%k,k+(j+1)%k,k+j) for j in range(k)]+[tuple(range(k))[::-1],tuple(range(k,2*k))],mat,col)
def drv(o,path,idx,expr,root):
    d=o.driver_add(path,idx).driver;d.type='SCRIPTED';v=d.variables.new();v.name='t';v.targets[0].id=root;v.targets[0].data_path='["tilt"]';d.expression=expr
def build(cname='HERO_tablet',lod=False):
    col=D.collections.new(cname);bpy.context.scene.collection.children.link(col);sfx='_LOD' if lod else '';N=5 if lod else 20
    MA={k:(D.materials.get('LOOK_'+k) or f()) for k,f in(('tablet_screen',screen_mat),('tablet_glass',glass_mat),('tablet_alu',alu),('tablet_case',leather),('tablet_black',lambda:plain('tablet_black',(.006,.006,.007),.35)),('tablet_gasket',lambda:plain('tablet_gasket',(.004,.004,.004),.7)),('tablet_lens',lambda:plain('tablet_lens',(.003,.003,.005),.03,0.,**{'IOR':1.6,'Coat Weight':1.,'Coat Roughness':.02})),('tablet_flash',lambda:plain('tablet_flash',(.75,.70,.58),.25)),('tablet_pin',lambda:plain('tablet_pin',(.75,.56,.28),.25,1.)))}
    E=lambda n,p=None,loc=(0,0,0):(lambda o:(col.objects.link(o),setattr(o,'parent',p),setattr(o,'location',loc),setattr(o,'empty_display_size',.03),o)[-1])(O.new(n+sfx,None))
    root=E('tablet_root');root['tilt']=0.;root.id_properties_ui('tilt').update(min=0.,max=80.,soft_min=0.,soft_max=80.,description='立起来的角度（度），支架跟着折')
    tilt=E('tablet_tilt',root,(0,-H/2,FT));drv(tilt,'rotation_euler',0,'radians(t)',root)
    def add(o,loc=(0,0,0),p=tilt):o.name=o.name.split('.')[0]+sfx if lod else o.name;o.parent=p;o.location=loc;return o
    z0=BT;z1=BT+TH;cy=H/2;C=(0,cy,0)

    pr=[(.0011,z0),(.0005,z0+.00012),(.00014,z0+.00042),(0,z0+.0009),(0,z1-.00072),(.00010,z1-.00040),(.00030,z1-.00014),(.00058,z1-.00004),(.00074,z1-.00006),(.00078,z1-.0005)]
    if lod:pr=[(.0006,z0),(0,z0+.0008),(0,z1-.0005),(.00058,z1-.00004)]
    v,f=loft([ring(W,H,RC,z,i,N) for i,z in pr]);b=add(obj('tablet_body',v,f,[MA['tablet_alu'],MA['tablet_black']],col,sharp=50),C)
    mid=(z0+z1)/2
    if not lod:
        cuts=[capsule('usb',W/2,0,mid,.0090,.0032,.014,col,MA['tablet_black'])]
        for sx in(-1,1):
            for sy in(-1,1):
                for k in range(9):cuts.append(capsule('sp',sx*W/2,sy*(.034+.0034*k),mid,.0017,.0017,.004,col,MA['tablet_black'],8))
        for c in cuts:c.data.polygons.foreach_set('material_index',[0]*len(c.data.polygons))
        print("开孔",len(cuts),flush=True);boolean(b,cuts);print("孔好了",flush=True);me=b.data;ix=[i for i,m in enumerate(me.materials) if m and m.name=='LOOK_tablet_black'][0]
        for p in me.polygons:
            c=p.center
            if abs(c.x)<W/2-.00035 and abs(c.x)>W/2-.0075 and abs(c.z-mid)<.0018 and abs(c.y)<.064 and (abs(p.normal.x)>.9 or abs(c.x)<W/2-.0006) and abs(p.normal.z)<=1:p.material_index=ix if not(abs(p.normal.x)<.1 and abs(abs(c.z-mid))>.0023) else 0
        me.polygons.foreach_set('use_smooth',[True]*len(me.polygons));me.set_sharp_from_angle(angle=math.radians(38))

        t=capsule('tablet_port',W/2-.0036,0,mid,.0067,.0007,.0058,col,MA['tablet_black'],6);t.data.materials.append(MA['tablet_pin'])
        v,f=[],[]
        for k in range(12):
            y=(-5.5+k)*.0005
            for s_ in(-1,1):i=len(v);z=mid+s_*.00037;v+=[(W/2-.0052,y-.00014,z),(W/2-.0012,y-.00014,z),(W/2-.0012,y+.00014,z),(W/2-.0052,y+.00014,z)];f.append((i,i+1,i+2,i+3))
        pins=obj('pins',v,f,MA['tablet_pin'],col,smooth=False);bm=__import__('bmesh').new();bm.from_mesh(t.data);n0=len(bm.faces);bm.from_mesh(pins.data);bm.faces.ensure_lookup_table()
        for q in bm.faces[n0:]:q.material_index=1
        bm.to_mesh(t.data);bm.free();D.objects.remove(pins);add(t,C)

        for q,(x,w_) in enumerate(((-.070,.0011),(.070,.0011))):
            v,f=loft([[(x+sx*w_/2,H/2+.00002,mid+sz*.00165) for sx,sz in((-1,-1),(1,-1),(1,1),(-1,1))]],False,True);add(obj('tablet_antenna%d'%q,v,f,D.materials.get('LOOK_tablet_antenna') or plain('tablet_antenna',(.30,.305,.31),.55),col,smooth=False),C)

    zg=z1;gp=[(.00082,zg-.0005),(.00082,zg-.00016),(.00092,zg-.00006),(.00112,zg-.00001),(.0016,zg)] if not lod else [(.0006,zg-.00004),(.0016,zg)]
    R_=[ring(W,H,RC,z,i,N) for i,z in gp];sc=ring(SW,SH,RS,zg,0,N);v,f=loft(R_+[sc],False,False);guv=lambda c:(c.x/W+.5,c.y/H+.5,0)
    gl=add(obj('tablet_glass',v,f,MA['tablet_glass'],col,sharp=60),C);attr(gl,'glass_uv',guv);gl['smudge']=1.
    s=obj('tablet_screen',[(x,y,0) for x,y,_ in sc],[tuple(range(len(sc)))],MA['tablet_screen'],col,smooth=False,uv=lambda c:(c.x/SW+.5,c.y/SH+.5));attr(s,'glass_uv',guv);s['screen_power']=.5;s['smudge']=1.;s.id_properties_ui('screen_power').update(min=0.,soft_max=3.,max=100.,description='屏幕亮度');add(s,(0,cy,zg))

    def disc(name,rs,mats,loc,n=32):
        v=[(r*math.cos(2*math.pi*i/n),r*math.sin(2*math.pi*i/n),z) for r,z,_ in rs for i in range(n)];f=[(k*n+i,k*n+(i+1)%n,(k+1)*n+(i+1)%n,(k+1)*n+i) for k in range(len(rs)-1) for i in range(n)]+[tuple((len(rs)-1)*n+i for i in range(n))];mi=[rs[k][2] for k in range(len(rs)-1) for i in range(n)]+[rs[-1][2]]
        return add(obj(name,v,f,mats,col,mi),loc)
    if not lod:
        disc('tablet_frontcam',[(.0021,0,0),(.0019,.00001,0),(.0013,.000012,1),(.0006,.000014,1)],[MA['tablet_gasket'],MA['tablet_lens']],(0,cy+(SH/2+H/2)/2-.0002,zg+.00001))
        v,f=[],[]
        for x,l in((W/2-.030,.0165),(W/2-.056,.0125),(W/2-.0715,.0125)):
            i=len(v);a,b_=loft([[(x+px,H/2+d,mid+py) for px,py in rr(l-2*q,.0024-2*q,.0012-q,6)] for d,q in((-.0006,0),(.00034,0),(.00048,.00014))],False,True);v+=a;f+=[tuple(i+j for j in q)[::-1] for q in b_]
        add(obj('tablet_buttons',v,f,MA['tablet_alu'],col),C)

        cx_,cy_=-(W/2-.0205),H-.0205;v,f=loft([[(x,-y,z) for x,y in rr(.0265-2*q,.0265-2*q,.0072-q,10)] for z,q in((z0+.0002,0),(-.0004,0),(-.0007,.0002),(-.00085,.0006))],False,True);cam=add(obj('tablet_camera',v,f,MA['tablet_alu'],col),(cx_,cy_,0))
        for k,(dx,dy,r) in enumerate(((-.0045,.0045,.0052),(.0058,-.0050,.0036))):
            q=disc('tablet_lens%d'%k,[(r+.0007,0,0),(r+.0006,.00055,0),(r,.00055,0),(r-.0002,.0003,1),(r*.5,.00025,1),(r*.45,.00012,1)],[MA['tablet_alu'],MA['tablet_lens']],(cx_+dx,cy_+dy,-.00085));q.rotation_euler.x=math.pi
        q=disc('tablet_flash',[(.0023,0,0),(.0022,.0002,0),(.0012,.00025,0)],[MA['tablet_flash']],(cx_+.0062,cy_+.0062,-.00085),20);q.rotation_euler.x=math.pi

    def slab(name,w,y0,y1,t0,t1,rb,rt,mat=MA['tablet_case'],ny=2,cre=()):
        """render script"""
        def out(ins,z,n=N if not lod else 3):
            P=[]
            for sx,sy,a0 in((1,1,0),(-1,1,90),(-1,-1,180),(1,-1,270)):
                r=max((rt if sy>0 else rb)-ins,.0002)
                for i in range(n+1):
                    a=math.radians(a0+90*i/n);P.append((sx*(w/2-ins-r)+r*math.cos(a),(y1-ins-r if sy>0 else y0+ins+r)+r*math.sin(a),z))
            return P
        t=t1-t0;R_=[(.0040,t0+t*.0),(.0009,t0),(.00025,t0+t*.12),(0,t0+t*.35),(0,t0+t*.65),(.00025,t0+t*.88),(.0009,t1),(.0040,t1)] if not lod else [(0,t0),(0,t1)]
        v,f=loft([out(i,z) for i,z in R_]);o=obj(name,v,f,mat,col,sharp=70)
        def c(p):
            e=min(w/2-abs(p.x),p.y-y0,y1-p.y);k=max(0,1-e/.0012)*.75
            for y in cre:k=max(k,max(0,1-abs(p.y-y)/.004))
            return k
        attr(o,'crease',c,'FLOAT');return o
    cb=slab('tablet_case_back',W+.0006,0,H,0,BT,RC,RC,cre=(0,))

    add(cb)
    for i,(a,b_,rb,rt,cr) in enumerate(((.0009,L1-.0007,.0022,.0022,(0,L1)),(.0007,L2-.0007,.0022,.0022,(0,L2)),(.0007,L3,.0022,RC*.8,(0,)))):
        q=slab(f'tablet_case_flap{i+1}',W-.0004,a,b_,-FT,0,rb,rt,cre=cr)
        if not lod:
            n=10;xs=[-(W/2-.004)+(W-.008)*k/24 for k in range(25)];r=.00125;v=[(x,r*math.cos(t_)*1.25,-.0002+r*math.sin(t_)*(.95)) for x in xs for t_ in[2*math.pi*k/n for k in range(n)]];f=[(k*n+j,k*n+(j+1)%n,(k+1)*n+(j+1)%n,(k+1)*n+j) for k in range(24) for j in range(n)]+[tuple(range(n))[::-1],tuple(24*n+j for j in range(n))]
            h=obj(f'tablet_case_hinge{i+1}',v,f,MA['tablet_case'],col,sharp=80);attr(h,'crease',lambda c:.8,'FLOAT');h.parent=q
        if i==0:q=add(q,(0,-H/2,FT),root)
        else:q=add(q,(0,(L1,L2)[i-1],0),prev)
        prev=q

    s2=f'asin(sin(radians(t))*{L1/L2:.6f})';f2=O['tablet_case_flap2'+sfx];f3=O['tablet_case_flap3'+sfx]
    drv(f2,'rotation_euler',0,f'radians(t)+{s2}',root);drv(f3,'rotation_euler',0,f'-{s2}',root)
    return root
if __name__=='__main__':
    bpy.ops.wm.read_factory_settings(use_empty=True);O=bpy.data.objects;D=bpy.data;S=bpy.context.scene;S.unit_settings.system='METRIC'
    r=build();l=build('HERO_tablet_LOD',True);l.location.x=.4
    r['说明']='看 cluster/hero/cupphone.md 的“平板”一节';D.images.update()
    for i in D.images:i.pack() if i.source=='FILE' else 0
    for t_ in(0.,30.,66.):
        r['tilt']=t_;r.update_tag();bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get();bpy.context.scene.frame_set(1)
        P=[(o.evaluated_get(dg).matrix_world@V(c),o.name) for o in D.collections['HERO_tablet'].objects if o.type=='MESH' for c in(v.co for v in o.data.vertices)];q=lambda k,f:f(P,key=lambda p:p[0][k])
        e=O['tablet_case_flap3'].evaluated_get(dg).matrix_world;m=O['tablet_tilt'].evaluated_get(dg).matrix_world;d=(m.inverted()@e.translation);print('tilt',t_,'z %.5f(%s) … %.5f'%(q(2,min)[0].z,q(2,min)[1],q(2,max)[0].z),'y %.4f…%.4f'%(q(1,min)[0].y,q(1,max)[0].y),'第三折起点离背板 %.6f 高 %.4f，方向差 %.5f'%(d.z,d.y,(e.to_3x3()@V((0,1,0))).angle(m.to_3x3()@V((0,1,0)))))
    r['tilt']=0.;bpy.context.view_layer.update()
    for c in('HERO_tablet','HERO_tablet_LOD'):print(c,sum(len(o.data.polygons) for o in D.collections[c].objects if o.type=='MESH'),[o.name for o in D.collections[c].objects])
    b=O['tablet_body'];print('机身',tuple(round(x*1000,1) for x in b.dimensions),'屏',tuple(round(x*1000,1) for x in O['tablet_screen'].dimensions),'材质面',__import__('collections').Counter(p.material_index for p in b.data.polygons))
    bpy.ops.wm.save_as_mainfile(filepath=H_+'/cupphone_tablet.blend',compress=True)
