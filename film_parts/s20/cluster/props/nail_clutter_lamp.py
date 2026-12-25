
SC=.72; J1,J2,J3=V((0,-.02,.04)),V((0,-.285,.395)),V((0,.06,.70)); dz0=-min(v.co.z for v in L_.data.vertices)
raw=bmesh.new(); raw.from_mesh(L_.data)

raw.transform(Matrix.Translation(V((-.0176,-.0103,-.08799))))
bmesh.ops.remove_doubles(raw,verts=raw.verts,dist=1e-5)
base=V((.02,-.497,.004)); tgt=P(.10,.165); dirh=V((tgt.x-base.x,tgt.y-base.y,0)); hd=dirh.length; ang=math.atan2(dirh.y,dirh.x)-math.pi/2
l1,l2=(J2-J1).length*SC,(J3-J2).length*SC; j1=V((0,-.02*SC,.04*SC)); g3=V((0,hd-.075,.335)); w_=g3-j1; q=min(w_.length,(l1+l2)*.999)
a0=math.atan2(w_.z,w_.y); al=math.acos((l1*l1+q*q-l2*l2)/(2*l1*q)); th=a0+al; j2=j1+V((0,math.cos(th),math.sin(th)))*l1
rot=lambda a,b:Matrix.Rotation(math.atan2(b.z,b.y)-math.atan2(a.z,a.y),4,'X')
def seg(A,B,a): return Matrix.Translation(a)@rot(A,B)@Matrix.Scale(SC,4)
M1=Matrix.Scale(SC,4); M2=Matrix.Translation(j1)@rot(J2-J1,j2-j1)@Matrix.Scale(SC,4)@Matrix.Translation(-J1); M3=Matrix.Translation(j2)@rot(J3-J2,g3-j2)@Matrix.Scale(SC,4)@Matrix.Translation(-J2); M4=Matrix.Translation(g3)@Matrix.Rotation(rad(14),4,'X')@Matrix.Scale(SC,4)@Matrix.Translation(-J3)
def dl(p,a,b): d=b-a; t=max(0,min(1,(p-a).dot(d)/d.dot(d))); return (p-(a+d*t)).length
seen=set()
for v0 in raw.verts:
    if v0 in seen: continue
    st_=[v0]; isl=[]; seen.add(v0)
    while st_:
        a=st_.pop(); isl.append(a)
        for e in a.link_edges:
            o_=e.other_vert(a)
            if o_ not in seen: seen.add(o_); st_.append(o_)
    c=sum((x.co for x in isl),V())/len(isl); c.x=0
    mt=M4 if c.y>.075 or (c.y>.045 and c.z>.70) else M1 if c.z<.046 and c.y>-.06 else (M2 if dl(c,J1,J2)<dl(c,J2,J3) else M3)
    for x in isl: x.co=mt@x.co
raw.to_mesh(L_.data); raw.free(); L_.location=base; L_.rotation_euler=(0,0,ang)
bulb=M4@V((0,.185,.655)); W_=Matrix.Translation(base)@Matrix.Rotation(ang,4,'Z'); e=bpy.data.objects.new('台灯_灯泡',None); link(e); e.location=W_@bulb; e.empty_display_size=.02; axis=(W_.to_3x3()@(M4.to_3x3()@V((0,.42,-.907)))).normalized(); e.rotation_mode='QUATERNION'; e.rotation_quaternion=axis.to_track_quat('-Z','Y')
print('LAMP bulb',tuple(round(x,3) for x in e.location),'axis',tuple(round(x,2) for x in axis),'elbow',tuple(round(x,3) for x in W_@j2))

for m in L_.data.materials:
    nt=m.node_tree; b=nt.nodes['Principled BSDF'] if 'Principled BSDF' in nt.nodes else [n for n in nt.nodes if n.type=='BSDF_PRINCIPLED'][0]
    if m.name.endswith('_light'): b.inputs['Emission Color'].default_value=(1,.62,.30,1); b.inputs['Emission Strength'].default_value=14; m.name='台灯灯泡'
    else:
        s=b.inputs['Base Color'];
        if s.is_linked: hs=nt.nodes.new('ShaderNodeHueSaturation'); hs.inputs['Hue'].default_value=.55; hs.inputs['Saturation'].default_value=.35; hs.inputs['Value'].default_value=.8; nt.links.new(s.links[0].from_socket,hs.inputs['Color']); nt.links.new(hs.outputs[0],s)

cu=bpy.data.curves.new('台灯线','CURVE'); cu.dimensions='3D'; cu.bevel_depth=.0024; s=cu.splines.new('NURBS'); pts=[base+V((.01,-.01,.03)),base+V((.05,.05,.004)),V((.14,-.40,.0035)),V((.205,-.30,.0035)),V((.17,-.23,.0035)),V((.215,-.10,.0035)),V((.232,-.02,.0035)),V((.248,.01,-.02)),V((.25,.02,-.30)),V((.24,.05,-.72))]; s.points.add(len(pts)-1); s.use_endpoint_u=True
for p_,q_ in zip(s.points,pts): p_.co=(*q_,1)
ob('台灯线',cu,KP.m)
