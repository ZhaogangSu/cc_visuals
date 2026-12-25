"""render script"""
import bpy,sys,os,math,time,json
import numpy as np
HERE=os.path.dirname(os.path.abspath(__file__)) if '__file__' in globals() else '/home/user/vrcg/cluster/sets/src'
NX,NY=121,161;DX=.0150
T_BR,T_GO,T_END=80,195,470
PER=(138/3,111/3,93/3)
CX=(1.08,.40,-.42);SY=-2.44;SEAT=.48
P0=dict(mass=.35,tension=25,compression=8,shear=6,bending=60,bd=2,air=.5,quality=4,cq=3,ts=1.07,sq=.89,gather=6.,fric=14,ang=-3)
FL=[
 dict(t=0,n=6,d=(-1.3,3.0,4.1)),dict(t=3,n=6,d=(-.6,3.0,4.3)),dict(t=6,n=6,d=(.3,2.9,4.0))]

def _acc(mass,res): return mass/(.395*(DX/res)**2)
FLY=dict(yc=1.,sq=.70,ang=6,y0=-2.62,turn=.36,gather=4.)
def heightfield(sofa_tris,x0=-1.25,x1=1.95,y0=-3.0,y1=-1.9,h=.03):
    """render script"""
    X=np.arange(x0,x1+1e-6,h);Y=np.arange(y0,y1+1e-6,h);Z=np.full((len(Y),len(X)),-.2)
    for a,b,c in sofa_tris:
        lo=np.minimum(np.minimum(a,b),c);hi=np.maximum(np.maximum(a,b),c)
        i0=max(0,int(math.ceil((lo[0]-x0)/h)));i1=min(len(X)-1,int((hi[0]-x0)//h));j0=max(0,int(math.ceil((lo[1]-y0)/h)));j1=min(len(Y)-1,int((hi[1]-y0)//h))
        if i1<i0 or j1<j0: continue
        gx,gy=np.meshgrid(X[i0:i1+1],Y[j0:j1+1]);d=(b[1]-c[1])*(a[0]-c[0])+(c[0]-b[0])*(a[1]-c[1])
        if abs(d)<1e-12: continue
        u=((b[1]-c[1])*(gx-c[0])+(c[0]-b[0])*(gy-c[1]))/d;v=((c[1]-a[1])*(gx-c[0])+(a[0]-c[0])*(gy-c[1]))/d;w=1-u-v
        m=(u>=-1e-6)&(v>=-1e-6)&(w>=-1e-6);z=u*a[2]+v*b[2]+w*c[2];s=Z[j0:j1+1,i0:i1+1];s[m]=np.maximum(s[m],z[m])
    D=Z.copy();pz=np.pad(Z,1,constant_values=-.2)

    for a in(-1,0,1):
        for b in(-1,0,1): D=np.maximum(D,pz[1+a:1+a+Z.shape[0],1+b:1+b+Z.shape[1]])
    return X,Y,D

def pads(X,Y):
    """render script"""
    gx,gy=np.meshgrid(X,Y);R=[]
    line=lambda a,b,n,r,z:[(a[0]+(b[0]-a[0])*k/(n-1),a[1]+(b[1]-a[1])*k/(n-1),r*(1+.12*math.sin(2.1*k+a[0]*9)),r*(1-.10*math.sin(1.7*k)),z*(1+.13*math.sin(1.9*k+1))) for k in range(n)]
    B=[
     line((-.20,.02),(.24,-.03),6,.20,.065)+[(.02,.13,.15,.16,.05)],
     line((-.24,-.10),(.24,.26),7,.22,.10)+[(-.18,.12,.16,.17,.05)],
     [(.00,.02,.27,.25,.17),(-.13,.08,.17,.17,.11),(.12,-.05,.18,.18,.12)]]
    for i,bs in enumerate(B):
        h=np.zeros_like(gx)
        for dx,dy,rx,ry,z in bs:
            r2=((gx-CX[i]-dx)/rx)**2+((gy-SY-dy)/ry)**2;h=np.maximum(h,0)+0;k=z*np.clip(1-r2,0,None)**1.5
            h=np.log(np.exp(18*h)+np.exp(18*k)-1)/18
        R.append(h)
    return R

def build(sofa_tris,res=1.0,par=P0,fl=FL,force=.45):
    ACC=_acc(par['mass'],res);bpy.ops.wm.read_factory_settings(use_empty=True);S=bpy.context.scene;S.render.fps=30;S.frame_start=1;S.frame_end=T_END
    col=S.collection;nx=int(round((NX-1)*res))+1;ny=int(round((NY-1)*res))+1;W=(NX-1)*DX;L=(NY-1)*DX
    def add(n,v,f):
        m=bpy.data.meshes.new(n);m.from_pydata([tuple(map(float,p)) for p in v],[],[tuple(map(int,q)) for q in f]);o=bpy.data.objects.new(n,m);col.objects.link(o);return o

    X,Y,Z=heightfield(sofa_tris);from_y=np.meshgrid(X,Y)
    gx,gy=from_y;t=np.clip((gy+2.18)/.13,0,1);wob=.03*np.sin(gx*9)+.02*np.sin(gx*21+1);sl=(.46+wob)*(1-t*t*(3-2*t));side=np.clip(np.minimum(gx+.80,1.50-gx)/.12,0,1);Z=np.where(gy>-2.2,np.maximum(Z,np.where(sl*side>.06,sl*side,-.2)),Z)
    R=pads(X,Y);gx,gy=from_y;ny_,nx_=Z.shape
    base=np.stack([gx,gy,Z],-1).reshape(-1,3)
    q=[(j*nx_+i,j*nx_+i+1,(j+1)*nx_+i+1,(j+1)*nx_+i) for j in range(ny_-1) for i in range(nx_-1) if max(Z[j,i],Z[j,i+1],Z[j+1,i],Z[j+1,i+1])>-.1]
    so=add('SOFA_C',base,q);so.shape_key_add(name='b')
    for i in range(3):
        k=so.shape_key_add(name='p%d'%i);c=base.copy();c[:,2]+=R[i].ravel();k.data.foreach_set('co',c.ravel().astype(np.float32))
        k.slider_max=2
        for f in range(0,T_GO+30):
            t0=T_GO+fl[i]['t']
            if f<T_BR: a=1
            elif f<t0:
                p=((f-T_BR)/PER[i]+(.0,.37,.71)[i]);p-=math.floor(p);w=.5-.5*math.cos(math.pi*p/.42) if p<.42 else .5+.5*math.cos(math.pi*(p-.42)/.46) if p<.88 else 0
                a=1+(.02/(.065,.10,.17)[i])*w*min(1,(f-T_BR)/20)*min(1,(t0-f)/8)
            else: a=max(0,1+.9*math.sin(min(1,(f-t0)/7)*math.pi)-(f-t0)/12)
            k.value=a;k.keyframe_insert('value',frame=f)
    fr=add('FLOOR_C',[(-4,-4,.02),(4,-4,.02),(4,4,.02),(-4,4,.02)],[(0,1,2,3)])
    for o,fric in((so,par.get('fric',12)),(fr,80)):
        o.modifiers.new('c','COLLISION');c=o.collision;c.thickness_outer=.015;c.thickness_inner=.12;c.cloth_friction=fric;c.damping=.6;c.use_culling=o is fr;c.use_normal=o is fr

    V=[];F=[];rng=np.random.default_rng(22);ANG=math.radians(par.get('ang',4))
    u=np.linspace(-W/2,W/2,nx);v=np.linspace(-L/2,L/2,ny);uu,vv=np.meshgrid(u,v)
    def fold(s,lam,rat,ph):
        """render script"""
        n=6000;t=np.linspace(-1.8,1.8,n);lo,hi=0,.5
        for _ in range(30):
            A=(lo+hi)/2;l=np.hypot(1,A*2*np.pi/lam*np.cos(2*np.pi*t/lam+ph)).mean();lo,hi=(A,hi) if l<1/rat else (lo,A)
        z=A*np.sin(2*np.pi*t/lam+ph);a=np.concatenate([[0],np.cumsum(np.hypot(np.diff(t),np.diff(z)))]);a-=np.interp(0,t,a);return np.interp(s,a,t),np.interp(s,a,z)
    px,pz=fold(vv,.31,par.get('sq',.84),.6);pz=pz+.02*np.sin(uu*8+1)*np.cos(vv*4)

    s0=uu+W/2;fl_=par.get('turn',.30)+.05*np.sin(vv*2.1+.5);k=W-fl_;r0=.05;c_=np.pi*r0;t=np.clip((s0-k)/c_,0,1)*np.pi;over=np.maximum(0,s0-k-c_)
    yy=np.minimum(s0,k)+r0*np.sin(t)-over;pz=pz*np.where(s0>k,.6,1)+r0*(1-np.cos(t));yc=par.get('yc',.78);yy=yy*yc;pz=pz+.43/np.pi*math.sqrt(max(0,1/yc-1))*.90*np.sin(2*np.pi*s0/.43+1.6*np.sin(vv*2.3)+.8*np.sin(vv*5.1+1));py=-(yy-(W-.30)*yc)+.09*np.sin(vv*2.7+1.1)+.04*np.sin(vv*6.1)
    ca,sa=math.cos(ANG),math.sin(ANG);V=np.stack([.36+px*ca-py*sa,par.get('y0',-2.50)+px*sa+py*ca,par.get('z0',.98)+pz],-1).reshape(-1,3)+rng.normal(0,.0006,(nx*ny,3))
    F=[(j*nx+i,j*nx+i+1,(j+1)*nx+i+1,(j+1)*nx+i) for j in range(ny-1) for i in range(nx-1)];cl=add('CLOTH',V,F)

    m=cl.modifiers.new('cloth','CLOTH');s=m.settings;c=m.collision_settings
    s.quality=par['quality'];s.mass=par['mass'];s.tension_stiffness=par['tension'];s.compression_stiffness=par['compression'];s.shear_stiffness=par['shear'];s.bending_model='ANGULAR';s.bending_stiffness=par['bending']
    s.time_scale=par.get('ts',1.0);s.tension_damping=8;s.compression_damping=8;s.shear_damping=5;s.bending_damping=par.get('bd',.8);s.air_damping=par['air']
    cl.shape_key_add(name='b');rk=cl.shape_key_add(name='rest');rr=np.random.default_rng(5);RP=[]
    z=sum(.004*np.sin(uu*rr.uniform(4,16)+vv*rr.uniform(-14,14)+rr.uniform(0,6)) for _ in range(6));RP=[np.stack([uu,vv,z],-1).reshape(-1,3)]
    rk.data.foreach_set('co',np.concatenate(RP).ravel().astype(np.float32));rk.value=0;s.rest_shape_key=rk
    c.use_collision=True;c.collision_quality=par['cq'];c.distance_min=.008;c.use_self_collision=True;c.self_distance_min=.0095 if res>.8 else .014;c.self_friction=8;c.impulse_clamp=0;c.self_impulse_clamp=0
    m.point_cache.frame_start=1;m.point_cache.frame_end=T_END

    ew=s.effector_weights
    def field(n,typ,loc,rot=(0,0,0)):
        o=bpy.data.objects.new(n,None);col.objects.link(o);o.location=loc;o.rotation_mode='QUATERNION' if len(rot)==4 else 'XYZ'
        if len(rot)==4:o.rotation_quaternion=rot
        else:o.rotation_euler=rot
        bpy.context.view_layer.objects.active=o;o.select_set(True)
        if o.field is None or o.field.type=='NONE': bpy.ops.object.forcefield_toggle()
        o.select_set(False);o.field.type=typ;return o
    from mathutils import Vector
    def keyc(o,ks):
        for f,v in ks: o.field.strength=v;o.field.keyframe_insert('strength',frame=f)
        an=o.animation_data.action
    for b in range(3):
        o=field('GATHER%d'%b,'FORCE',(CX[b],SY,SEAT+.15));f=o.field;f.falloff_power=0;f.use_max_distance=True;f.distance_max=.9;f.falloff_type='SPHERE'
        o.location=((.80,SY+.02,SEAT),(-.04,SY+.05,SEAT),(1.50,SY+.05,SEAT))[b];f.distance_max=(.40,.40,.28)[b]
        g=ACC*par.get('gather',1.5);keyc(o,[(1,0),(8,-g),(45,-g),(70,-g*.3),(100,0)])
        d=Vector(fl[b]['d'])*(30/(fl[b]['n']+1))+Vector((0,0,9.8));o=field('FLING%d'%b,'FORCE',Vector((CX[b],SY+.22,SEAT+.1))-d.normalized()*.5,tuple(d.to_track_quat('Z','Y')));f=o.field;f.shape='PLANE';f.falloff_type='TUBE';f.falloff_power=0;f.use_radial_max=True;f.radial_max=.72;f.use_max_distance=True;f.distance_max=2.2
        t=T_GO+fl[b]['t'];n=fl[b]['n'];g=ACC*force*d.length;keyc(o,[(1,0),(t-1,0),(t+1,g),(t+n,g),(t+n+2,0)])
    gy=par.get('north',7.2);gz=-9.81
    for f,v in((1,0),(T_GO,0),(T_GO+2,gy),(T_GO+9,gy),(T_GO+11,0)): S.gravity=(-.12*v,v,gz);S.keyframe_insert('gravity',frame=f)
    for a in bpy.data.actions:
        for fc in getattr(a,'fcurves',[]) or [c for l in a.layers for st in l.strips for bag in st.channelbags for c in bag.fcurves]:
            for k in fc.keyframe_points:k.interpolation='LINEAR'
    return cl,nx,ny

def run(cl,nx,ny,out,a=1,b=None,log=print,every=20,save=()):
    S=bpy.context.scene;b=b or T_END;P=np.zeros((b-a+1,ny,nx,3),np.float32);t=time.time();buf=np.empty(nx*ny*3,np.float32)
    for f in range(a,b+1):
        S.frame_set(f);e=cl.evaluated_get(bpy.context.evaluated_depsgraph_get());e.data.vertices.foreach_get('co',buf);P[f-a]=buf.reshape(ny,nx,3)
        if f%every==0 or f==a:
            q=P[f-a].reshape(-1,3);log(f,'%.0fs'%(time.time()-t),'中 (%.2f %.2f %.2f) 低 %s 高 %s'%(*q.mean(0),q.min(0).round(2),q.max(0).round(2)))
        if f in save: np.savez(out,P=P[:f-a+1]);log('part',f)
        if os.path.exists(out+'.stop'): P=P[:f-a+1];log('stopped',f);break
    np.savez(out,P=P);log('saved',out,P.shape)
    return P

def sofa_from_scene(path):
    """render script"""
    bpy.ops.wm.open_mainfile(filepath=path);dg=bpy.context.evaluated_depsgraph_get();T=[]
    for c in('长沙发','沙发靠枕'):
        for o in bpy.data.collections[c].objects:
            if o.type not in('MESH','CURVE'): continue
            e=o.evaluated_get(dg);m=e.to_mesh();m.calc_loop_triangles();M=np.array(o.matrix_world)
            v=np.empty(len(m.vertices)*3,np.float32);m.vertices.foreach_get('co',v);v=v.reshape(-1,3)@M[:3,:3].T+M[:3,3];t=np.empty(len(m.loop_triangles)*3,np.int32);m.loop_triangles.foreach_get('vertices',t);T.append(v[t.reshape(-1,3)]);e.to_mesh_clear()
    return np.concatenate(T)

if __name__=='__main__' and '--' in sys.argv:
    a=sys.argv[sys.argv.index('--')+1:];tr=sofa_from_scene(HERE+'/../living_day22.blend')
    run(*build(tr,float(a[0])),a[1],save=(249,400))
