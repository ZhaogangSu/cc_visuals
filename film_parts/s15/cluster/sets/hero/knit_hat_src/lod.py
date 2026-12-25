
def tile(ncol,nrow,px,ribs,back):
    """render script"""
    X=ncol*px; Yp=nrow*int(px*H/W); s=W/px; h=np.full((Yp,X),-3.,'f'); n=60; f=np.arange(n)/n; p=f*2*np.pi
    for r in range(-2,nrow+2):
        for c in range(-2,ncol+2):
            x=(c+f)*W+a_*np.sin(2*p)+a4*np.sin(4*p); y=(r+.5)*H-h_*np.cos(p)-h3*np.cos(3*p); zz=-d_*np.cos(2*p)+d4*np.cos(4*p)
            if ribs: zz=zz*(1 if c%4<2 else -1)*np.clip(np.minimum(f,1-f)*8.3,0,1)+1.45*np.cos((x/W-1)*np.pi/2)
            if back: zz=-zz
            C=np.c_[x,y,zz]; T=np.gradient(C,axis=0); T/=np.linalg.norm(T,axis=1)[:,None]; N=np.array([0,0,1.])-T*T[:,2:]; N/=np.linalg.norm(N,axis=1)[:,None]; B_=np.cross(T,N)
            for q_ in range(4):
                an=f*2*np.pi*2+q_*np.pi/2; Q=C+(N*np.cos(an)[:,None]+B_*np.sin(an)[:,None])*.60; r_=.50; k=int(r_/s)+1
                for x0,y0,z0 in Q:
                    i,j=int(round(x0/s)),int(round(y0/s))
                    if i<-k or j<-k or i>X+k or j>Yp+k: continue
                    yy,xx=np.mgrid[max(0,j-k):min(Yp,j+k+1),max(0,i-k):min(X,i+k+1)]
                    if not xx.size: continue
                    d2=(xx*s-x0)**2+(yy*s-y0)**2; hh=np.where(d2<r_*r_,z0+np.sqrt(np.maximum(r_*r_-d2,0)),-3); b=h[yy[0,0]:yy[-1,0]+1,xx[0,0]:xx[0,-1]+1]; np.maximum(b,hh,out=b)
    h=np.maximum(h,np.percentile(h,3)); gx=(np.roll(h,-1,1)-np.roll(h,1,1))/2/s; gy=(np.roll(h,-1,0)-np.roll(h,1,0))/2/s; k=.7; l=np.sqrt(1+k*k*(gx**2+gy**2)); lo,hi=np.percentile(h,[2,98])
    if back: gx=gx
    return np.dstack([-gx*k/l*.5+.5,-gy*k/l*.5+.5,np.clip((h-lo)/(hi-lo),0,1)])
def img(n,a):
    i=D.images.new(n,a.shape[1],a.shape[0]); i.colorspace_settings.name='Non-Color'; i.pixels.foreach_set(np.dstack([a,np.ones(a.shape[:2])]).astype('f').ravel()); i.file_format='PNG'; i.pack(); return i
TK=img('HAT_lod_knit',tile(2,4,96,False,False)); TR=img('HAT_lod_rib',tile(4,4,64,True,True))
def lod_mat():
    m_,t=mat('HAT_WOOL_LOD'); wear_,wet_,salt_,fade_=wool_masks(t); uv=t.n('ShaderNodeUVMap',uv_map='UVMap'); rib_=t.n('ShaderNodeAttribute',attribute_name='rib',out=None).outputs[2]
    a=t.n('ShaderNodeTexImage',{'Vector':t.v('MULTIPLY',uv,(1/2,1/4,0.))},image=TK); b=t.n('ShaderNodeTexImage',{'Vector':t.v('MULTIPLY',uv,(1/4,1/4,0.))},image=TR); q=t.n('ShaderNodeSeparateColor',[mixc(t,rib_,a,b)],out=None).outputs
    nx,ny=[t.m('SUBTRACT',t.m('MULTIPLY',v_,2.),1.) for v_ in q[:2]]; nz_=t.m('SQRT',t.m('MAXIMUM',t.m('SUBTRACT',1.,t.m('ADD',t.m('MULTIPLY',nx,nx),t.m('MULTIPLY',ny,ny))),.01)); nc=t.n('ShaderNodeCombineColor',[q[0],q[1],t.m('ADD',t.m('MULTIPLY',nz_,.5),.5)]); nm=t.n('ShaderNodeNormalMap',{'Strength':1.,'Color':nc},uv_map='UVMap')
    c=mixc(t,t.m('MULTIPLY',t.ramp(fade_,.3,1.),.8),(.013,.021,.054,1),(.040,.058,.105,1)); c=mixc(t,t.m('MULTIPLY',salt_,.45),c,(.36,.38,.40,1)); c=mixc(t,t.m('MULTIPLY',wet_,.6),c,(.003,.005,.011,1)); c=mixc(t,t.ramp(q[2],.55,.0,0.,.9),c,(.0012,.0018,.004,1))
    b=t.n('ShaderNodeBsdfPrincipled',{'Base Color':c,'Roughness':t.m('SUBTRACT',.88,t.m('MULTIPLY',wet_,.4)),'Normal':nm,'Specular IOR Level':.25,'Sheen Weight':t.m('MULTIPLY',t.m('SUBTRACT',1.,wet_),.7),'Sheen Roughness':.4,'Sheen Tint':(.55,.68,1,1)},out=0); t.n('ShaderNodeOutputMaterial',{'Surface':b},out=None); return m_
ML=lod_mat()
bn=np.clip(np.round(VV),0,NV-1).astype(int)*NU+np.round(U).astype(int)%NU; bc=np.maximum(np.bincount(bn,minlength=NV*NU),1); mg=np.stack([np.bincount(bn,a,minlength=NV*NU)/bc for a in(wear,wet,salt,fade)],1)
vv,uu=np.meshgrid(np.arange(NV)*1.,np.arange(NU)*1.,indexing='ij'); vv,uu=vv.ravel(),uu.ravel(); rel=np.where(vv<RIB,1.45*np.cos((uu-1)*np.pi/2),0)+np.where(vv<FOLD,-.7,.7)
LV=[(G[k].reshape(-1,3)+G_n(k,vv,uu)*rel[:,None])*.001-np.array([0,0,base]) for k in(0,1)]; fold=np.arange(FOLD*NU,(FOLD+1)*NU); LV=[np.concatenate([a,a[fold]]) for a in LV]; mg=np.concatenate([mg,mg[fold]]); LF=[];LU=[];LR=[]
for v in range(NV-1):
    ma,mb=(12,12) if v<RIB+BODY else (mv[v],mv[v+1])
    for u in range(NU):
        a=[v*NU+u,v*NU+(u+1)%NU,(v+1)*NU+(u+1)%NU,(v+1)*NU+u]; k=u%12; w_=[(k*ma/12,v),((k+1)*ma/12,v),((k+1)*mb/12,v+1),(k*mb/12,v+1)]
        if v==FOLD-1: a[2]=NV*NU+(u+1)%NU; a[3]=NV*NU+u
        flip=(sgn<0)!=(v<FOLD)
        if v<RIB: w_=[(p_[0]+u-k,p_[1]) for p_ in w_]
        if flip: a=a[::-1]; w_=w_[::-1]
        LF.append(a); LU+=w_; LR.append(1. if v<RIB else 0.)
lm=D.meshes.new('HAT_knit_lod'); lm.from_pydata([tuple(p) for p in LV[0]],[],LF); lm.polygons.foreach_set('use_smooth',[True]*len(LF)); uvl=lm.uv_layers.new(name='UVMap'); uvl.data.foreach_set('uv',np.array(LU,'f').ravel()); lm.materials.append(ML)
ra=lm.attributes.new('rib','FLOAT','FACE'); ra.data.foreach_set('value',LR); attr(lm,'mask','BYTE_COLOR',np.clip(mg,0,1).astype('f')); lm.update()
lc=D.collections.new('HAT_knit_lod'); bpy.context.scene.collection.children.link(lc); lo_=D.objects.new('HAT_knit_lod',lm); lc.objects.link(lo_)
def keyed(ob,co): ob.shape_key_add(name='Basis'); k=ob.shape_key_add(name='Settle'); k.data.foreach_set('co',co.astype('f').ravel()); k.value=1.; ob.data.shape_keys.name=ob.name+'_SETTLE'
keyed(lo_,LV[1])

nh=5200; i=draw(sm(.1,.4,expo)*(1-.6*wet),nh); L_=(.8+4.2*R.random(nh)**2.2)*(1-.5*wet[i]); d1=np.stack([outward(1,k) for k in i]); d1=d1+R.normal(size=(nh,3))*.55; d1/=np.linalg.norm(d1,axis=1)[:,None]; d2=d1+R.normal(size=(nh,3))*.5; HP=[]
for k in(0,1): p_=(P0,P1)[k][i]*.001-np.array([0,0,base]); HP.append(np.stack([p_+d1*.0008,p_+d1*(.0008+L_[:,None]*.0005),p_+d1*(.0008+L_[:,None]*.0005)+d2*L_[:,None]*.0005],1).reshape(-1,3))
hm=D.meshes.new('HAT_knit_lod_fuzz'); hm.vertices.add(nh*3); q_=np.arange(nh)*3; ed=np.concatenate([np.c_[q_,q_+1],np.c_[q_+1,q_+2]]); hm.edges.add(len(ed)); hm.vertices.foreach_set('co',HP[0].astype('f').ravel()); hm.edges.foreach_set('vertices',ed.astype('i').ravel()); hm.update(); attr(hm,'mask','BYTE_COLOR',np.clip(np.repeat(mm_[:NY][i],3,0),0,1).astype('f'))
ho=D.objects.new('HAT_knit_lod_fuzz',hm); lc.objects.link(ho); keyed(ho,HP[1]); hm.materials.append(M_FUZZ)
ng=D.node_groups.new('HAT_LOD_FUZZ','GeometryNodeTree'); ng.is_modifier=True; ng.interface.new_socket('Geometry',in_out='INPUT',socket_type='NodeSocketGeometry'); ng.interface.new_socket('Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry'); t=NT(ng)
t.n('NodeGroupOutput',[t.n('GeometryNodeSetMaterial',{'Geometry':t.n('GeometryNodeSetCurveRadius',{'Curve':t.n('GeometryNodeMeshToCurve',{'Mesh':t.n('NodeGroupInput')}),'Radius':.00005}),'Material':M_FUZZ})],out=None); ho.modifiers.new('FUZZ','NODES').node_group=ng
print('LOD faces',len(LF))
