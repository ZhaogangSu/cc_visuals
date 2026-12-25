"""render script"""
import bpy, math
import text3d as T
from mathutils import Vector as V
def dress(amp=.75):
    D=bpy.data; S=bpy.context.scene
    def mat(n,col,rough,metal=0):
        m=D.materials.new(n); m.use_nodes=True; p=m.node_tree.nodes['Principled BSDF']; p.inputs['Base Color'].default_value=(*col,1); p.inputs['Roughness'].default_value=rough; p.inputs['Metallic'].default_value=metal; return m
    TL=D.objects['FRAME_TILT']; gw=D.objects['FRAME_GLASS']; bpy.context.view_layer.update()
    L=TL.matrix_world.inverted()@gw.matrix_world; gp=[L@v.co for v in gw.data.vertices]; gx=sum(p.x for p in gp)/len(gp); gz0=min(p.z for p in gp); gz1=max(p.z for p in gp); gy=min(p.y for p in gp)
    fr=D.objects['FRAME']; Lf=TL.matrix_world.inverted()@fr.matrix_world; fp=[Lf@v.co for v in fr.data.vertices]; fy=min(p.y for p in fp)
    bpy.ops.mesh.primitive_cube_add(size=1); pl=bpy.context.object; pl.name='PLATE_16_03'; pl.parent=TL; pl.scale=(.142,.0022,.024); pl.location=(gx,fy-.0010,gz0-.0085); pl.data.materials.append(mat('PLATE_16_03',(.72,.50,.22),.28,1))
    bv=pl.modifiers.new('b','BEVEL'); bv.width=.04; bv.segments=2
    cu=D.curves.new('NAME_16_03','FONT'); cu.body='Mel Bonfiglio'; cu.font=T.font('NotoSerifSC-Bold.otf'); cu.size=.0188; cu.align_x='CENTER'; cu.align_y='CENTER'; cu.extrude=.0002; cu.materials.append(mat('ENGRAVE_16_03',(.012,.008,.005),.6))
    nm=D.objects.new('NAME_16_03',cu); S.collection.objects.link(nm); nm.parent=TL; nm.location=(gx,fy-.0024,gz0-.0085); nm.rotation_euler=(math.pi/2,0,0)
    for x in(-.064,.064):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=.0022,segments=16,ring_count=8); o=bpy.context.object; o.parent=TL; o.location=(gx+x,fy-.0022,gz0-.0085); o.data.materials.append(pl.data.materials[0])

    g=D.materials.new('GLASS_16_03'); g.use_nodes=True; nt=g.node_tree; N=nt.nodes; N.clear(); LK=nt.links.new
    def nd(t,**k):
        n=N.new('ShaderNode'+t)
        for a,v in k.items(): setattr(n,a,v)
        return n
    def mth(op,a,b=None,c=None):
        n=nd('Math',operation=op)
        for i,v in enumerate((a,b,c)):
            if v is None: continue
            if isinstance(v,(int,float)): n.inputs[i].default_value=v
            else: LK(v,n.inputs[i])
        return n.outputs[0]
    out=nd('OutputMaterial'); tc=nd('TexCoord'); sp=nd('SeparateXYZ'); LK(tc.outputs['Object'],sp.inputs[0])
    val={}
    for n in('cx','cz','rad','amp','wash'): v=nd('Value'); v.name=n; val[n]=v
    W=max(p.x for p in gp)-min(p.x for p in gp); og=gw.matrix_world.inverted()@TL.matrix_world
    u=mth('DIVIDE',mth('SUBTRACT',sp.outputs[0],(og@V((gx,0,0))).x),W); v_=mth('DIVIDE',mth('SUBTRACT',sp.outputs[2],(og@V((gx,gy,gz0))).z),W)
    nz=nd('TexNoise'); LK(tc.outputs['Object'],nz.inputs['Vector']); nz.inputs['Scale'].default_value=9; nz.inputs['Detail'].default_value=3
    wob=mth('MULTIPLY',mth('SUBTRACT',nz.outputs[0],.5),.22)
    du=mth('SUBTRACT',mth('ADD',u,mth('MULTIPLY',wob,.35)),val['cx'].outputs[0]); dv=mth('SUBTRACT',mth('ADD',v_,mth('MULTIPLY',wob,.35)),val['cz'].outputs[0])
    ca,sa=math.cos(.21),math.sin(.21)
    def bar(cx,cz,w,h,soft):
        a=mth('SUBTRACT',mth('ADD',mth('MULTIPLY',du,ca),mth('MULTIPLY',dv,sa)),cx); b=mth('SUBTRACT',mth('SUBTRACT',mth('MULTIPLY',dv,ca),mth('MULTIPLY',du,sa)),cz)
        def edge(x,half):
            m=nd('MapRange'); m.interpolation_type='SMOOTHSTEP'; m.inputs[1].default_value=half+soft; m.inputs[2].default_value=half-soft; LK(mth('ABSOLUTE',x),m.inputs[0]); return m.outputs[0]
        return mth('MULTIPLY',edge(a,w),edge(b,h))
    r=mth('DIVIDE',mth('SQRT',mth('ADD',mth('MULTIPLY',du,du),mth('MULTIPLY',dv,dv))),val['rad'].outputs[0])
    core=mth('MINIMUM',mth('ADD',mth('ADD',mth('ADD',mth('MULTIPLY',bar(.02,.075,.46,.034,.016),1.0),mth('MULTIPLY',bar(.02,-.045,.46,.034,.016),.9)),mth('MULTIPLY',bar(.02,.015,.50,.125,.05),.22)),mth('MULTIPLY',mth('POWER',2.718,mth('MULTIPLY',mth('POWER',r,2.2),-1.6)),.35)),1); halo=mth('POWER',2.718,mth('MULTIPLY',r,-1.5))
    nf=nd('TexNoise'); mp=nd('Mapping'); mp.inputs['Scale'].default_value=(14,14,150); mp.inputs['Rotation'].default_value=(0,.5,0); LK(tc.outputs['Object'],mp.inputs[0]); LK(mp.outputs[0],nf.inputs['Vector']); nf.inputs['Detail'].default_value=6
    smear=mth('ADD',.82,mth('MULTIPLY',nf.outputs[0],.36))
    st=mth('MULTIPLY',mth('ADD',mth('MULTIPLY',mth('ADD',core,mth('MULTIPLY',halo,.10)),val['amp'].outputs[0]),val['wash'].outputs[0]),smear)
    em=nd('Emission'); em.inputs[0].default_value=(1,.86,.68,1); LK(st,em.inputs[1])
    tr=nd('BsdfTransparent'); ds=mth('SUBTRACT',1,mth('MINIMUM',mth('MULTIPLY',core,.97),.97)); cc=nd('CombineColor')
    for i in range(3): LK(ds,cc.inputs[i])
    LK(cc.outputs[0],tr.inputs[0]); ad=nd('AddShader'); LK(tr.outputs[0],ad.inputs[0]); LK(em.outputs[0],ad.inputs[1])
    gs=nd('BsdfGlossy'); gs.inputs['Roughness'].default_value=.03; fz=nd('Fresnel'); fz.inputs[0].default_value=1.45; mx=nd('MixShader'); LK(fz.outputs[0],mx.inputs[0]); LK(ad.outputs[0],mx.inputs[1]); LK(gs.outputs[0],mx.inputs[2]); LK(mx.outputs[0],out.inputs[0])
    gw.data.materials.clear(); gw.data.materials.append(g)
    for n,q in dict(cx=-.02,cz=1.0,rad=.28,amp=amp,wash=.004).items(): val[n].outputs[0].default_value=q
    pm=D.materials['S16_photo'].node_tree; pb=next(n for n in pm.nodes if n.type=='BSDF_PRINCIPLED'); pi=next(n for n in pm.nodes if n.type=='TEX_IMAGE'); pm.links.new(pi.outputs[0],pb.inputs['Emission Color']); pb.inputs['Emission Strength'].default_value=.05
