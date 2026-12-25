"""render script"""
import bpy,bmesh,math,numpy as np
from mathutils import Vector,Matrix
BW=.048; TH=.0013; ZF=.098; SL=.33
def zc(y,HY): return ZF-SL*np.maximum(y+HY,0)
def hull(p):
    p=sorted(map(tuple,p)); cr=lambda o,a,b:(a[0]-o[0])*(b[1]-o[1])-(a[1]-o[1])*(b[0]-o[0]); L=[];U=[]
    for q in p:
        while len(L)>1 and cr(L[-2],L[-1],q)<=0:L.pop()
        L.append(q)
    for q in reversed(p):
        while len(U)>1 and cr(U[-2],U[-1],q)<=0:U.pop()
        U.append(q)
    return np.array(L[:-1]+U[:-1])
def ribbon(name,obj,col,mat,par,C,N,B,w,th,v0=0,taper=False):
    """render script"""
    prof=[(-.5,0),(-.485,.5),(-.46,.62),(-.3,.5),(-.1,.5),(.1,.5),(.3,.5),(.46,.62),(.485,.5),(.5,0),(.485,-.5),(.3,-.5),(.0,-.5),(-.3,-.5),(-.485,-.5)]; n=len(prof); bm=bmesh.new(); uv=bm.loops.layers.uv.new('UVMap'); s=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(C,axis=0),axis=1))])+v0
    R=[[bm.verts.new(C[i]+B[i]*a*w+N[i]*(b*th+th*.5)) for a,b in prof] for i in range(len(C))]
    for i in range(len(C)-1):
        for k in range(n):
            q=(k+1)%n; f=bm.faces.new((R[i][k],R[i+1][k],R[i+1][q],R[i][q])); f.smooth=True
            for l,(ii,kk) in zip(f.loops,((i,k),(i+1,k),(i+1,q),(i,q))): l[uv].uv=(prof[kk][0]*.985+.5,s[ii]/.096)
    for e in (R[0][::-1],R[-1]):
        f=bm.faces.new(e)
        for l in f.loops: l[uv].uv=(.5,0)
    bm.normal_update(); me=bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); return obj(name,me,col,mat,par)
def plate(name,obj,col,mat,par,outline,holes,z0,z1,bev=.0006,crown=0,W=.05):
    cu=bpy.data.curves.new(name,'CURVE'); cu.dimensions='2D'; cu.fill_mode='BOTH'
    for pl in [outline]+holes:
        s=cu.splines.new('POLY'); s.points.add(len(pl)-1); s.use_cyclic_u=True
        for p,(x,y) in zip(s.points,pl): p.co=(x,y,0,1)
    cu.extrude=max((z1-z0)/2-bev,1e-5); cu.bevel_depth=bev; cu.bevel_resolution=3; cu.offset=-bev; o=bpy.data.objects.new(name,cu); col.objects.link(o); bpy.context.view_layer.update(); me=bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(o)
    bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=1e-6)
    bmesh.ops.triangulate(bm,faces=[f for f in bm.faces if len(f.verts)>4]);
    if crown: bmesh.ops.subdivide_edges(bm,edges=[e for e in bm.edges if e.calc_length()>.006],cuts=3,use_grid_fill=False)
    for v in bm.verts: v.co.z+=(z0+z1)/2-crown*(v.co.x/(W/2))**2
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.to_mesh(me); bm.free(); me.materials.clear(); me.name=name; me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(38)); return obj(name,me,col,mat,par)
def rrect(x0,x1,y0,y1,r,n=7):
    P=[]
    for cx,cy,a in ((x1-r,y1-r,0),(x0+r,y1-r,90),(x0+r,y0+r,180),(x1-r,y0+r,270)):
        for k in range(n+1): t=math.radians(a+90*k/n); P.append((cx+r*math.cos(t),cy+r*math.sin(t)))
    return P
def build(P,col,root,MB,MM,MD,obj,H):
    HX,HY,HZ=H; V=P.reshape(-1,3); band=V[np.abs(V[:,2]-zc(V[:,1],HY))<BW*.5-.001]; hp=hull(band[:,:2])
    ax,ay=HX+.012,HY+.125
    pts=[tuple(q) for q in hp if q[1]<HY+.0]+[(ax,ay),(-ax,ay)]; hp=hull(pts); k=int(np.argmax(hp[:,0]*-10+hp[:,1]*10)); hp=np.roll(hp,-k,axis=0)
    s=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(hp,axis=0),axis=1))]); m=260; t=np.linspace(0,s[-1],m); C=np.stack([np.interp(t,s,hp[:,0]),np.interp(t,s,hp[:,1])],1)
    for _ in range(14): C[1:-1]=(C[:-2]+C[1:-1]*2+C[2:])/4
    T=np.gradient(C,axis=0); T/=np.linalg.norm(T,axis=1,keepdims=True); N=np.stack([T[:,1],-T[:,0],0*T[:,0]],1); C=C+N[:,:2]*.0006; z=zc(C[:,1],HY); z=np.convolve(np.pad(z,12,'edge'),np.ones(25)/25,'valid')
    C3=np.column_stack([C,z]); T3=np.gradient(C3,axis=0); T3/=np.linalg.norm(T3,axis=1,keepdims=True); B=np.cross(N,T3); B*=np.sign(B[:,2:3]);
    i0=int(np.argmin(np.abs(C[:,0]-.022)+np.where(C[:,1]<0,0,9))); c0=C3[i0]; n0=N[i0]; x0=T3[i0]*np.sign(T3[i0][0]); y0=np.cross(n0,x0); y0*=np.sign(y0[2]); ang=math.radians(-2.5)
    Mx=Matrix.Identity(4); Mx.col[0][:3]=x0; Mx.col[1][:3]=y0; Mx.col[2][:3]=n0; Mx.translation=Vector(c0+n0*.0022); e=bpy.data.objects.new('buckle',None); e.empty_display_size=.03; col.objects.link(e); e.parent=root; e.matrix_local=Mx@Matrix.Rotation(ang,4,'Z')
    xx=(C3-c0)@x0; fr=C[:,1]<0;
    iL=int(np.where(fr&(xx<-.020))[0].max()); iR=int(np.where(fr&(xx>.0475))[0].min())

    lift=lambda i,j:np.clip(1-abs(i-j)/7,0,1)
    CL=C3[:iL+1].copy(); CR=C3[iR:].copy(); CL+=N[:iL+1]*(.0030*np.array([lift(i,iL) for i in range(iL+1)])[:,None]); CR+=N[iR:]*(.0010*np.array([lift(i,0) for i in range(len(CR))])[:,None])
    ribbon('belt_left',obj,col,MB,root,CL,N[:iL+1],B[:iL+1],BW,TH); ribbon('belt_right',obj,col,MB,root,CR,N[iR:],B[iR:],BW,TH,.031)

    q=np.arange(iL-1,iL-44,-1); w=np.linspace(0,1,len(q))[:,None]; CT=C3[q]+N[q]*(TH*1.25+.0016*np.sin(w*3.14)+.003*w**3)+np.array((0,0,1))*(-.0035*w**1.4); ribbon('belt_free_end',obj,col,MB,root,CT,N[q],B[q],BW*.995,TH,.017)

    arc=np.concatenate([[0],np.cumsum(np.linalg.norm(np.diff(C3,axis=0),axis=1))]); ac=arc[i0]; sg=1 if arc[iR]>ac else -1
    def at(d,A): return np.stack([np.interp(ac+sg*np.asarray(d),arc,A[:,k]) for k in range(3)],1)
    d=np.linspace(.0468,.100,40); hgt=np.interp(d,(.0468,.0485,.0505,.0530,.0560,.0640,.0760,.100),(.0014,.0040,.0060,.0064,.0061,.0042,.0021,.0016)); hgt=np.convolve(np.pad(hgt,2,'edge'),np.ones(5)/5,'valid'); cs,ns,bs=at(d,C3),at(d,N),at(d,B); ts=at(d,T3); cs=cs+ns*hgt[:,None]
    ribbon('belt_right_fold',obj,col,MB,root,cs,ns,bs,BW*.985,TH*.95,.05)
    bm=bmesh.new()
    for row in range(5):
        for k in range(17):
            a=(20,24,28,32,36)[row]; nn=ns[a]; tt=ts[a]; bb=bs[a]; c=cs[a]+bb*(k-8)*.0026+nn*(TH*1.05); r=.00020
            r1=bmesh.ops.create_uvsphere(bm,u_segments=6,v_segments=5,radius=1)['verts']; X=Matrix((bb*.0011,tt*r,nn*r)).transposed()
            for v in r1: v.co=X@v.co+Vector(c)
    me=bpy.data.meshes.new('belt_stitches'); bm.to_mesh(me); bm.free(); me.shade_smooth(); obj('belt_stitches',me,col,MB,root)

    base=plate('buckle_base',obj,col,MD,e,rrect(-.029,.026,-.0262,.0262,.005),[rrect(-.0265,-.019,-.0244,.0244,.001)],-.0006,.0012,.0004)
    for sg in (1,-1): plate(f'buckle_cheek_{"a" if sg>0 else "b"}',obj,col,MD,e,rrect(-.017,.0255,sg*.0252-.0009,sg*.0252+.0009,.0008),[],.0006,.0068,.0003)
    bar=bmesh.new(); bmesh.ops.create_cone(bar,cap_ends=True,segments=20,radius1=.0021,radius2=.0021,depth=.0500); me=bpy.data.meshes.new('buckle_bar'); bar.to_mesh(me); bar.free(); me.shade_smooth(); me.set_sharp_from_angle(angle=.7); o=obj('buckle_bar',me,col,MM,e); o.rotation_euler=(math.pi/2,0,0); o.location=(-.0215,0,.0030)

    hinge=bpy.data.objects.new('buckle_latch_hinge',None); hinge.empty_display_size=.015; col.objects.link(hinge); hinge.parent=e; hinge.location=(.0225,0,.0052)
    nx,ny=44,30; X0,X1=-.0525,.0035; W=.0505; bm=bmesh.new(); G=[]
    for i in range(nx+1):
        u=i/nx; x=X0+(X1-X0)*u; row=[]
        for j in range(ny+1):
            v=j/ny*2-1; cr=.0060; sx=0
            d=max(0,(x-(X1-cr))/cr) if x>X1-cr else max(0,((X0+cr)-x)/cr) if x<X0+cr else 0; hw=W/2-cr*(1-math.sqrt(max(0,1-d*d)))
            y=v*hw; ed=max(0,(abs(v)-.90)/.10); z=.0040-.0012*v*v-.0042*ed**2.2 + .0052*math.exp(-((u)/.17)**2)-.0014*u - (.0040*max(0,(u-.93)/.07)**2)
            dish=max(0,1-((x+.0405)/.0075)**2-(y/.0165)**2); z-=.0011*dish**.8 if dish>0 else 0
            row.append(bm.verts.new((x,y,z)))
        G.append(row)
    for i in range(nx):
        for j in range(ny): bm.faces.new((G[i][j],G[i+1][j],G[i+1][j+1],G[i][j+1]))
    me=bpy.data.meshes.new('buckle_latch'); bm.to_mesh(me); bm.free(); me.shade_smooth(); o=obj('buckle_latch',me,col,MM,hinge); s=o.modifiers.new('sheet','SOLIDIFY'); s.thickness=.0011; s.offset=-1; b=o.modifiers.new('edge','BEVEL'); b.width=.0003; b.segments=2; b.angle_limit=.9; ss=o.modifiers.new('sub','SUBSURF'); ss.levels=0; ss.render_levels=1

    plate('buckle_tongue',obj,col,MD,e,rrect(.012,.0545,-.0262,.0262,.0045),[rrect(.0445,.0500,-.0243,.0243,.0012)],.0014,.0034,.0005)
    hinge['how']='rotate Y from 0 to -1.2 to lift the latch'
