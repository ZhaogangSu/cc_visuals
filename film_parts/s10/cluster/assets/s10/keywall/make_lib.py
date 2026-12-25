"""render script"""
import bpy,bmesh,math,json,os,random,sys
import numpy as np
from mathutils import Vector,Matrix
HERE=os.path.dirname(os.path.abspath(__file__)); D=bpy.data
for o in list(D.objects): D.objects.remove(o)
SC=bpy.context.scene.collection
CW,CH=48.,96.
MATS={}
def mat(n):
    if n not in MATS: MATS[n]=D.materials.new('keywall_LOOKED_'+n); MATS[n].use_fake_user=True
    return MATS[n]

def rpoly(pts,rad,seg=8):
    """render script"""
    n=len(pts); rad=[rad]*n if not hasattr(rad,'__len__') else rad; out=[]
    for i in range(n):
        a,p,b=(np.array(pts[j%n],float) for j in(i-1,i,i+1)); r=rad[i]
        u=(a-p); v=(b-p); lu,lv=np.linalg.norm(u),np.linalg.norm(v); u/=lu; v/=lv
        c=np.clip(u@v,-1,1); half=math.acos(c)/2
        if r<=0 or half>math.pi/2-.02: out.append(p); continue
        t=min(r/math.tan(half),lu*.49,lv*.49); r2=t*math.tan(half); m=(u+v)/np.linalg.norm(u+v); C=p+m*(r2/math.sin(half)); p0,p1=p+u*t,p+v*t
        a0=math.atan2(*(p0-C)[::-1]); a1=math.atan2(*(p1-C)[::-1]); d=(a1-a0+math.pi)%(2*math.pi)-math.pi
        k=max(2,int(seg*abs(d)/1.2)+1)
        for j in range(k+1): q=a0+d*j/k; out.append(C+r2*np.array((math.cos(q),math.sin(q))))
    return np.array(out)
def circ(x,y,r,n=40,ry=None): a=np.arange(n)*2*math.pi/n; return np.stack((x+r*np.cos(a),y+(ry or r)*np.sin(a)),1)
def sup(x,y,a,b,e=2.6,n=72,taper=0,egg=0):
    t=np.arange(n)*2*math.pi/n; c,s=np.cos(t),np.sin(t); X=a*np.sign(c)*abs(c)**(2/e); Y=b*np.sign(s)*abs(s)**(2/e); X=X*(1+taper*Y/b); return np.stack((x+X,y+Y+egg*(1-(X/a)**2)*0),1)
def slot(x,y,w,h,n=10): return rpoly([(x-w/2,y-h/2),(x+w/2,y-h/2),(x+w/2,y+h/2),(x-w/2,y+h/2)],min(w,h)/2-.01,n)
def rect(x,y,w,h,r=1.,n=6): return rpoly([(x-w/2,y-h/2),(x+w/2,y-h/2),(x+w/2,y+h/2),(x-w/2,y+h/2)],r,n)

def fin(o,m,angle=32,weighted=True):
    me=o.data; me.materials.clear(); me.materials.append(mat(m))
    return o
def plate(outs,thick,bev,m,y=0.,res=3,name='p'):
    """render script"""
    c=D.curves.new(name,'CURVE'); c.dimensions='2D'; c.fill_mode='BOTH'; c.extrude=max(0,thick/2-bev); c.bevel_depth=bev; c.bevel_resolution=res; c.offset=-bev
    for P in outs:
        s=c.splines.new('POLY'); s.points.add(len(P)-1)
        for q,p in zip(s.points,P): q.co=(p[0],p[1],0,1)
        s.use_cyclic_u=True
    o=D.objects.new(name,c); SC.objects.link(o); bpy.context.view_layer.update()
    me=D.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); D.objects.remove(o)
    bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=.002)
    bmesh.ops.transform(bm,matrix=Matrix.Translation((0,y,0))@Matrix.Rotation(math.pi/2,4,'X'),verts=bm.verts)
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.to_mesh(me); bm.free(); me.materials.append(mat(m)); return me
def pillow(P,hf,hb,m,edge=3.,rings=9,power=2.2,dome=.8,y=0.,name='b',dish=0.):
    """render script"""
    P=np.asarray(P,float); C=P.mean(0); d=P-C; n=len(P); L=np.linalg.norm(d,axis=1)
    V=[];F=[]
    def ring(k,h): V.extend([(C[0]+q[0],h,C[1]+q[1]) for q in d*np.maximum(0,(L-k)/L)[:,None]])
    ins=[];hs=[]
    for i in range(rings): a=i/(rings-1)*math.pi/2; ins.append(edge*(1-math.cos(a)**(2/power*1.)) if 0 else edge*(1-math.cos(a))); hs.append(math.sin(a))
    seq=[]
    for i in range(rings-1,-1,-1): seq.append((ins[i],-hf*(1-dome*.12)*hs[i]))
    for i in range(1,rings): seq.append((ins[i],hb*(1-dome*.12)*hs[i]))
    ext=[]
    mid=L.min()
    fr=[.35,.7,.93]
    front=[];
    for q in fr[::-1]: front.append((q,-hf*(1-dome*.12)-hf*dome*.12*(1-(1-q)**2)+dish*q*q))
    for q,h in front: V.extend([(C[0]+x[0],h,C[1]+x[1]) for x in d*(((L-edge)/L)*(1-q))[:,None]])
    for k,h in seq: ring(k,h)
    for q in fr: V.extend([(C[0]+x[0],hb*(1-dome*.12)+hb*dome*.12*(1-(1-q)**2),C[1]+x[1]) for x in d*(((L-edge)/L)*(1-q))[:,None]])
    R=len(V)//n
    for r in range(R-1):
        for i in range(n): j=(i+1)%n; F.append((r*n+i,r*n+j,(r+1)*n+j,(r+1)*n+i))
    F.append(tuple(range(n))[::-1]); F.append(tuple((R-1)*n+i for i in range(n)))
    me=D.meshes.new(name); me.from_pydata([(v[0],v[1]+y,v[2]) for v in V],[],F); bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.to_mesh(me); bm.free(); me.materials.append(mat(m)); return me
def tube(pts,r,m,seg=10,closed=False,name='t'):
    P=[Vector(p) for p in pts]; n=len(P); V=[];F=[]; last=None
    for i in range(n):
        a=P[(i-1)%n] if closed or i else P[i]; b=P[(i+1)%n] if closed or i<n-1 else P[i]; t=(b-a).normalized()
        u=last-t*last.dot(t) if last else t.orthogonal(); u.normalize(); last=u; v=t.cross(u); ri=r[i] if hasattr(r,'__len__') else r
        V+=[P[i]+(u*math.cos(k*2*math.pi/seg)+v*math.sin(k*2*math.pi/seg))*ri for k in range(seg)]
    for i in range(n if closed else n-1):
        for k in range(seg): F.append((i*seg+k,i*seg+(k+1)%seg,((i+1)%n)*seg+(k+1)%seg,((i+1)%n)*seg+k))
    if not closed: F.append(tuple(range(seg))[::-1]); F.append(tuple((n-1)*seg+k for k in range(seg)))
    me=D.meshes.new(name); me.from_pydata([tuple(v) for v in V],[],F); me.materials.append(mat(m)); return me
def lathe(prof,m,axis='Y',at=(0,0,0),seg=40,name='l',sides=None):
    """render script"""
    V=[];F=[]; n=len(prof)
    for r,h in prof:
        for k in range(seg): a=k*2*math.pi/seg; V.append((r*math.cos(a)+at[0],h+at[1],r*math.sin(a)+at[2]) if axis=='Y' else (r*math.cos(a)+at[0],r*math.sin(a)+at[1],h+at[2]))
    for i in range(n-1):
        for k in range(seg): F.append((i*seg+k,i*seg+(k+1)%seg,(i+1)*seg+(k+1)%seg,(i+1)*seg+k))
    F+= [tuple(range(seg)),tuple((n-1)*seg+k for k in range(seg))]
    me=D.meshes.new(name); me.from_pydata(V,[],F); bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=.0005); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.to_mesh(me); bm.free(); me.materials.append(mat(m)); return me
def blade(x0,z0,L,H,T,top,bot,groove,m,tip='v',laser=None,step=.21,name='bl'):
    """render script"""
    X=np.arange(-3,L+1e-6,step); X[-1]=L; fl,tan=.62,math.tan(math.radians(41))
    def edge(cuts):
        e=np.full(len(X),H/2)
        for x,d in cuts: e=np.minimum(e,H/2-np.maximum(0,d-np.maximum(0,abs(X-x)-fl)*tan))
        return e
    et=edge(top); eb=edge(bot); r=L-X
    lim=np.minimum(H/2,.55+r*(1.05 if tip=='v' else 2.4)) if tip!='r' else np.minimum(H/2,np.sqrt(np.maximum(0,(H/2)**2-np.maximum(0,H/2-r)**2))+.25)
    if tip=='one': et=np.minimum(et,.2-H/2+1.4+r*1.0); eb=np.minimum(eb,H/2-.4*np.maximum(0,1.5-r))
    else: et=np.minimum(et,lim); eb=np.minimum(eb,lim)
    Y=[-H/2]; g=np.arange(-H/2+.3,H/2-.2,.36); ny=len(g); bv=.13; n=ny+4
    rows=np.empty((len(X),n)); lo,hi=-eb,et
    rows[:,0]=lo; rows[:,1]=lo+bv; rows[:,-2]=hi-bv; rows[:,-1]=hi
    for j in range(ny): rows[:,j+2]=np.clip(g[j],lo+bv+(j+1)*.003,np.maximum(lo+bv+(j+1)*.003,hi-bv-(ny-j)*.003))
    V=[];
    def hz(side):
        z=np.empty_like(rows)
        for j in range(n): z[:,j]=T/2-groove(side,rows[:,j])
        if laser is not None:
            cx=laser(X)[:,None]; w=1.35; z-=np.clip((w-abs(rows-cx))/.22,0,1)*.95*(X[:,None]>1.5)
        z[:,0]-=bv; z[:,-1]-=bv; z*=np.clip(.62+(r/1.6),0,1)[:,None]; return z
    f,b=hz(0),hz(1); nx=len(X); loop=2*n
    P=np.empty((nx,loop,3)); P[:,:n,0]=rows+x0; P[:,:n,1]=-f; P[:,n:,0]=rows[:,::-1]+x0; P[:,n:,1]=b[:,::-1]; P[:,:,2]=(z0-X)[:,None]
    i,k=np.meshgrid(np.arange(nx-1),np.arange(loop),indexing='ij'); k2=(k+1)%loop; F=np.stack((i*loop+k,i*loop+k2,(i+1)*loop+k2,(i+1)*loop+k),-1).reshape(-1,4).tolist()
    F.append([ (nx-1)*loop+q for q in range(loop)]); me=D.meshes.new(name); me.from_pydata(P.reshape(-1,3).tolist(),[],F); bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.to_mesh(me); bm.free()
    a=me.attributes.new('edge','FLOAT','POINT'); d=np.minimum(rows-lo[:,None],hi[:,None]-rows); e=np.clip(1-d/.55,0,1); e=np.maximum(e,np.clip(1-r/2.2,0,1)[:,None]); e=np.maximum(e,.0); a.data.foreach_set('value',np.concatenate((e,e[:,::-1]),1).ravel().astype('f'))
    me.materials.append(mat(m)); return me
def gr(*L):
    """render script"""
    def f(s,y):
        d=np.zeros_like(y)
        for sd,c,w,dp in L:
            if sd==s: d=np.maximum(d,dp*np.clip((w/2-abs(y-c))/.16+.0,0,1))
        return d
    return f
def cuts(r,n,first,pitch,depths,mx=99):
    out=[];p=0
    for i in range(n):
        d=r.choice(depths)
        while abs(d-p)>mx: d=r.choice(depths)
        out.append((first+i*pitch,d)); p=d
    return out
MODELS={}
def emit(name,parts,hole,T,H=None,cell=True,off=(0,0),angle=33):
    """render script"""
    ob=[]
    for me in parts: o=D.objects.new('x',me); SC.objects.link(o); ob.append(o)
    for o in ob: o.select_set(True)
    bpy.context.view_layer.objects.active=ob[0]; bpy.ops.object.join() if len(ob)>1 else None
    o=bpy.context.view_layer.objects.active; me=o.data; me.transform(Matrix.Translation((-hole[0],0,-hole[1])))
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True)
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(angle),keep_sharp_edges=True) if hasattr(bpy.ops.object,'shade_smooth_by_angle') else None
    w=o.modifiers.new('w','WEIGHTED_NORMAL'); w.keep_sharp=True; w.weight=60; w.mode='FACE_AREA_WITH_ANGLE'
    bpy.ops.object.modifier_apply(modifier='w')
    co=np.empty(len(me.vertices)*3); me.vertices.foreach_get('co',co); co=co.reshape(-1,3); lo,hi=co.min(0),co.max(0)
    vi=np.empty(len(me.loops),'i'); me.loops.foreach_get('vertex_index',vi)
    fn=np.empty(len(me.polygons)*3); me.polygons.foreach_get('normal',fn); fn=fn.reshape(-1,3); lt=np.empty(len(me.polygons),'i'); me.polygons.foreach_get('loop_total',lt); back=np.repeat(fn[:,1]>0,lt)
    while me.uv_layers: me.uv_layers.remove(me.uv_layers[0])
    l=me.uv_layers.new(name='UVMap'); q=co[vi]; cx=(lo[0]+hi[0])/2; u=(q[:,0]-cx)/CW+.5; v=(q[:,2]-hi[2]-3)/CH+1.
    u=np.where(back,1-u,u)
    uv=np.stack((u,v),1); me['cx']=cx; me['top']=float(hi[2])
    b=me.attributes.new('back','FLOAT','CORNER'); b.data.foreach_set('value',back.astype('f')); l=me.uv_layers[0]; l.data.foreach_set('uv',uv.ravel().astype('f'))
    if 'edge' not in me.attributes: me.attributes.new('edge','FLOAT','POINT')
    o.name=me.name=name; me.use_fake_user=True
    base=name.split('#')[0]; MODELS[name]=dict(base=base,lo=[round(float(x),3) for x in lo],hi=[round(float(x),3) for x in hi],T=T,cx=round(float(cx),4),top=round(float(hi[2]),4),verts=len(me.vertices)); return o
W=.9
RV=random.Random(77)
def bow_uncut(z): return z

def k_ford(v):
    r=random.Random(100+v); c=cuts(r,10,4.2,2.34,(0,.64,1.27,1.6),1.3); c2=[(x,d) for x,d in c]
    out=rpoly([(-8.2,-14),(-12.6,-9),(-13.4,9),(-9.5,14.2),(9.5,14.2),(13.4,9),(12.6,-9),(8.2,-14)],[2.5,5,6,5,5,6,5,2.5])
    return [plate([out,circ(0,8.4,4.0)],2.1,.32,'nickel'),plate([rpoly([(-9.2,-9.5),(-9.8,1.6),(9.8,1.6),(9.2,-9.5)],2.4)],2.5,.2,'nickel'),
      plate([rpoly([(-5.4,-20),(-5.4,-12),(5.4,-12),(5.4,-20)],[.8,2,2,.8])],2.1,.3,'nickel'),
      blade(0,-19.5,29.5,8.4,2.05,c,c2,gr((0,.2,1.5,.62),(1,.2,1.5,.62)),'nickel')],(0,8.4+4-W),2.5
def k_gmsq(v):
    r=random.Random(200+v); c=cuts(r,6,5.2,3.05,(0,.6,1.2,1.8,2.4),1.9)
    out=rpoly([(-7,-13),(-11.6,-9.5),(-12.2,11.8),(12.2,11.8),(11.6,-9.5),(7,-13)],[2,3,2.4,2.4,3,2])
    return [plate([out,slot(0,7.2,10.5,4.8)],2.2,.3,'nickel'),plate([rpoly([(-5,-18.5),(-5,-12),(5,-12),(5,-18.5)],[.6,1.5,1.5,.6])],2.2,.3,'nickel'),
      blade(0,-18.2,28.6,8.7,2.2,c,[],gr((0,1.1,1.1,.8),(0,-2.2,1.5,.7),(1,-.6,1.4,.85),(1,2.7,.9,.5)),'nickel',tip='one')],(0,9.6-W),2.2
def k_gmrd(v):
    r=random.Random(300+v); c=cuts(r,6,5.2,3.05,(0,.6,1.2,1.8,2.4),1.9); out=sup(0,0,12.6,13.4,2.15,64)
    return [plate([out,slot(0,7.6,8.6,4.6)],2.2,.3,'brass'),plate([rpoly([(-5,-18.5),(-6,-10),(6,-10),(5,-18.5)],[.6,1,1,.6])],2.2,.3,'brass'),
      blade(0,-18.2,28.6,8.7,2.2,c,[],gr((0,1.1,1.1,.8),(0,-2.2,1.5,.7),(1,-.6,1.4,.85),(1,2.7,.9,.5)),'brass',tip='one')],(0,9.9-W),2.2
def k_clover(v):
    r=random.Random(400+v); c=cuts(r,7,4.6,2.9,(0,.6,1.1,1.7),1.2); t=np.arange(96)*2*math.pi/96; R=11.3+2.1*np.cos(3*(t-math.pi/2)); out=np.stack((R*np.cos(t)*1.08,R*np.sin(t)),1)
    return [plate([out,circ(0,8.0,3.1)],2.0,.3,'nickel'),plate([circ(0,-1.2,5.6,48),circ(0,-1.2,4.6,48)],2.45,.16,'nickel'),plate([rpoly([(-5,-17),(-5.5,-7),(5.5,-7),(5,-17)],[.7,1,1,.7])],2.0,.3,'nickel'),
      blade(0,-16.6,29,8.0,2.0,c,[(x+.4,d) for x,d in c],gr((0,1.9,1.2,.65),(1,-1.9,1.2,.65)),'nickel')],(0,11.1-W),2.45
def k_import(v):
    r=random.Random(500+v); c=cuts(r,8,4,2.6,(0,.5,1.0,1.5),1.1); out=rpoly([(-6,-14),(-11.8,-10),(-11.8,12.2),(11.8,12.2),(11.8,-10),(6,-14)],[2,4,6,6,4,2]); inn=rpoly([(-9.2,-9),(-9.2,3),(9.2,3),(9.2,-9)],[3,2,2,3])
    return [plate([out,circ(0,7.6,3.6)],1.9,.3,'nickel'),plate([rpoly([(-10.4,-10.2),(-10.4,4),(10.4,4),(10.4,-10.2)],[4,2.6,2.6,4]),inn],2.6,.25,'nickel'),plate([rpoly([(-4.6,-19),(-4.6,-12),(4.6,-12),(4.6,-19)],[.7,1,1,.7])],1.9,.3,'nickel'),
      blade(0,-18.6,31,7.6,1.9,c,c,gr((0,-1.5,1.0,.55),(0,1.5,1.0,.55),(1,0,1.6,.6)),'nickel')],(0,11.2-W),2.6
def k_house(v):
    r=random.Random(600+v); c=cuts(r,5,5.6,3.81,(.5,1.1,1.7,2.4,3.),2.); t=np.arange(110)*2*math.pi/110; R=12.2+1.0*abs(np.cos(2*(t)))**.7; out=np.stack((R*np.cos(t),R*np.sin(t)*.98),1)
    return [plate([out,circ(0,8.0,3.0)],2.0,.3,'brass'),plate([rpoly([(-5.2,-16.5),(-6,-9),(6,-9),(5.2,-16.5)],[.5,1,1,.5])],2.0,.3,'brass'),
      blade(0,-16,28.5,8.4,2.0,c,[],gr((0,1.9,1.4,.7),(0,-2.3,1.0,.5),(1,-.4,1.6,.8)),'brass',tip='one')],(0,11-W),2.0
def k_padlock(v):
    r=random.Random(700+v); c=cuts(r,4,3.4,3.0,(.4,.9,1.4,2.),1.5); out=rpoly([(-4,-9.5),(-9,-5),(-9.4,6),(-4.5,9.4),(4.5,9.4),(9.4,6),(9,-5),(4,-9.5)],[1.5,4,4,4,4,4,4,1.5])
    return [plate([out,circ(0,5.0,2.6)],1.7,.25,'brass'),blade(0,-9.0,19.5,6.4,1.7,c,[],gr((0,.9,1.2,.6),(1,-1.0,1.1,.55)),'brass',tip='one')],(0,7.6-W),1.7
def head(out,hole,hf,m,edge=2.2):
    return [plate([out,hole],hf*2,min(edge,hf-.05),m,res=6)]
def k_plast(v):
    r=random.Random(800+v); c=cuts(r,8,5.0,2.5,(0,.55,1.1,1.6),1.2); out=rpoly([(-6.5,-19),(-15,-13),(-16.6,9),(-10,18),(10,18),(16.6,9),(15,-13),(6.5,-19)],[3,6,9,8,8,9,6,3])
    ins=rpoly([(-9.5,-12),(-11,3.5),(11,3.5),(9.5,-12)],3.5)
    return head(out,slot(0,11.8,11,5.4),4.0,'plastic')+[plate([ins],8.7,.35,'plastic',res=3),plate([rect(0,-20.5,13,5.4,1.6)],5.6,1.0,'plastic'),
      blade(0,-22.5,31,8.4,2.1,c,c,gr((0,.2,1.5,.62),(1,.2,1.5,.62)),'nickel')],(0,14.5-W),8.7
def k_plov(v):
    r=random.Random(900+v); c=cuts(r,7,5.0,2.6,(0,.6,1.1,1.7),1.2); out=sup(0,0,15.4,17,2.3,72,taper=.10)
    return head(out,circ(0,10.4,3.7),2.9,'plastic',1.6)+[plate([circ(0,-3.0,8.0,48)],6.3,.3,'nickel'),plate([rect(0,-17,11.5,5,1.4)],4.6,.8,'plastic'),
      blade(0,-19,30,8.0,2.0,c,[],gr((0,1.9,1.2,.65),(0,-1.4,1.2,.6),(1,-.4,1.6,.65)),'nickel',tip='one')],(0,14.1-W),6.3
def screw(x,z,y,r=1.7,s=1): return lathe([(0,-.9),(r*.55,-.85),(r*.92,-.5),(r,0),(r,1)],'steel',at=(x,y,z),seg=20)
def btn(x,z,w,h,y,m='rubber',r=2.,up=.9,e=2.6): return pillow(sup(x,z,w/2,h/2,e,40),up,.5,m,edge=min(.8,up),rings=5,y=y,dish=.35)
def k_remhead(v):
    r=random.Random(1000+v); c=cuts(r,8,5.0,2.5,(0,.55,1.1,1.6),1.2); out=rpoly([(-8,-27),(-17.5,-20),(-18.6,14),(-11,24.5),(11,24.5),(18.6,14),(17.5,-20),(8,-27)],[4,8,14,9,9,14,8,4])
    return head(out,slot(0,18.4,12,5.4),5.6,'plastic',3.4)+[plate([rpoly([(-11.5,-19),(-13.2,10),(13.2,10),(11.5,-19)],5)],11.9,.5,'plastic',y=-.15),btn(0,3.6,17,8.4,-6.0),btn(0,-5.6,17,8.4,-6.0),btn(0,-14.4,12.5,6.6,-6.0,'rubber_red'),
      plate([rect(0,-28.4,14,6,1.8)],7.4,1.3,'plastic'),screw(0,-22.5,5.4,1.5),blade(0,-30.8,32,8.6,2.1,c,c,gr((0,.2,1.5,.62),(1,.2,1.5,.62)),'nickel')],(0,21.1-W),13.6
def k_laser(v):
    r=random.Random(1100+v); p=[r.uniform(-1.7,1.7) for _ in range(12)]
    def w(X): x=np.clip((X-2)/2.7,0,10.99); i=x.astype(int); f=x-i; f=np.clip((f-.25)/.5,0,1); q=np.array(p); return (q[i]*(1-f)+q[i+1]*f)*np.clip((31-X)/6,.0,1)
    out=rpoly([(-7,-21),(-15.5,-15),(-15.8,13),(-9,20),(9,20),(15.8,13),(15.5,-15),(7,-21)],[3,7,10,8,8,10,7,3])
    return head(out,slot(-6.5,14.0,8.5,5.2),4.6,'plastic',2.8)+[plate([rect(0,-4,19,17,5)],9.7,.4,'plastic'),plate([rect(0,-22.4,12.6,5,1.2)],6.4,.9,'chrome'),
      blade(0,-24.5,38,8.8,2.6,[],[],gr(),'steel',tip='r',laser=w)],(-6.5,16.6-W),9.7
FB=lambda: rpoly([(-13,-29),(-18.4,-22),(-18.4,20),(-12,30),(12,30),(18.4,20),(18.4,-22),(13,-29)],[7,14,14,10,10,14,14,7])
def flip(v,opened):
    r=random.Random(1200+v); parts=head(FB(),rect(-13.4,24.2,.1,.1,.02) if 0 else circ(11.2,23.6,2.9),7.4,'plastic',4.6)
    parts+=[plate([rpoly([(-11.5,-21),(-13,13.5),(13,13.5),(11.5,-21)],[6,4,4,6])],15.2,.45,'plastic',y=-.1),btn(0,8.6,17,7.0,-7.6),btn(0,-.6,17,7.0,-7.6),btn(0,-9.8,17,7.0,-7.6),btn(0,-17.3,8,4.4,-7.6,'rubber_red'),
      plate([rect(0,-1.2,27.5,36,7),rect(0,-1.2,26.3,34.8,6.4)],15.35,.2,'plastic'),screw(0,-6,6.9,1.6),plate([FB()*np.array((1.012,1.008))],.55,.2,'gap')]
    def w(X): x=np.clip((X-2)/2.7,0,10.99); i=x.astype(int); f=np.clip((x-i-.25)/.5,0,1); q=np.array(p); return (q[i]*(1-f)+q[i+1]*f)*np.clip((31-X)/6,.0,1)
    p=[r.uniform(-1.7,1.7) for _ in range(12)]
    parts+=[lathe([(0,-8.2),(3.2,-8.2),(3.9,-7.6),(3.9,7.9),(3.3,8.3),(0,8.3)],'chrome',at=(-11.0 if 0 else -10.6,0,23.4) if not opened else (-10.6,0,-22.6),seg=32)]
    if opened: parts+=[plate([rect(-10.0,-28,11,9,1.4)],5.8,.9,'chrome'),blade(-9.6,-31.5,41,8.8,2.6,[],[],gr(),'steel',tip='r',laser=w)]
    else: parts+=[blade(-15.9,17.0,40,8.8,2.6,[],[],gr(),'steel',tip='r',laser=w)]
    return parts,(11.2,23.6+2.9-W),15.4
def k_flipo(v): return flip(v,True)
def k_flipc(v): return flip(v,False)
def k_smart(v):
    out=rpoly([(-18.5,-35),(-19.4,30),(-9,36),(9,36),(19.4,30),(18.5,-35)],[10,9,6,6,9,10]); hole=slot(0,31.6,10.5,4.0)
    P=[plate([out,hole],13.0,4.6,'gloss',res=8),plate([out*np.array((1.018,1.010)),out*.955],2.4,.7,'chrome',res=3),plate([rect(0,-4,27.5,53,8)],13.25,.35,'plastic')]
    for z,m in((14.5,'rubber'),(3.8,'rubber'),(-6.9,'rubber'),(-19.5,'rubber_red')): P.append(btn(0,z,21,8.0 if z>-10 else 8.6,-6.6,m,up=.75,e=3.4))
    P.append(plate([rpoly([(-9,-31.5),(-9,-29.6),(9,-29.6),(9,-31.5)],.7)],13.3,.2,'gap')); return P,(0,33.6-W),13.6
def k_pebble(v):
    t=np.arange(90)*2*math.pi/90; R=1-.12*np.sin(t); out=np.stack((19.6*np.cos(t)*R,33*np.sin(t)*(1+.03*np.cos(2*t))),1)
    lug=plate([rpoly([(-6,27),(-5,37.5),(5,37.5),(6,27)],[1,4.4,4.4,1]),slot(0,34.0,6.6,3.6)],5.4,1.3,'chrome',res=4)
    P=[pillow(out,6.6,6.2,'gloss',edge=7.5,rings=11,dome=1.6),lug,plate([out*np.array((1.012,1.008)),out*.93],1.3,.4,'chrome')]
    for z in(13,1.5,-10): P.append(btn(0,z,15.5,8.6,-6.75,'plastic',up=.8,e=2.1))
    return P,(0,35.8-W),13.6
def k_oldrem(v):
    out=rpoly([(-13,-26),(-17,-18),(-17.6,16),(-9,27),(9,27),(17.6,16),(17,-18),(13,-26)],[8,12,12,10,10,12,12,8])
    P=[plate([out,circ(0,22.4,2.6)],11.8,3.9,'plastic',res=7),plate([rpoly([(-12.6,-18.5),(-13.4,11),(13.4,11),(12.6,-18.5)],6)],12.4,.4,'plastic'),btn(-5.9,4,10,12.5,-6.2),btn(5.9,4,10,12.5,-6.2),btn(-5.9,-10.4,10,11.5,-6.2),btn(5.9,-10.4,10,11.5,-6.2,'rubber_red'),screw(0,-20.5,5.7,1.8),plate([out*np.array((1.01,1.007))],.5,.18,'gap')]
    P.append(lathe([(0,-6.6),(1.1,-6.6),(1.5,-6.2),(1.5,0)],'led',at=(0,0,15.2),seg=20)); return P,(0,25-W),13.0
def k_fish(v):
    out=rpoly([(-8,-31),(-15.6,-20),(-16.8,8),(-12,26),(-7,30.5),(7,30.5),(12,26),(16.8,8),(15.6,-20),(8,-31)],[5,14,20,10,5,5,10,20,14,5]); low=rpoly([(-7.4,-32),(-12.9,-22.5),(-14.6,-14),(14.6,-14),(12.9,-22.5),(7.4,-32)],[4,6,2,2,6,4])
    P=[plate([out,slot(0,26.0,9,4)],10.6,3.7,'gloss',res=8),plate([low],11.0,3.0,'chrome',res=7),plate([rect(0,-35,8.4,9,1.6)],4.0,.8,'chrome')]
    for z in(11.5,1,-8): P.append(btn(0,z,13.5,7.6,-5.35,'rubber',up=.7,e=2.2))
    return P,(0,28-W),12.0
def k_barrel(v):
    P=[plate([rpoly([(-6,-10),(-11,-5),(-11,7),(-6,11),(6,11),(11,7),(11,-5),(6,-10)],3.5),circ(0,6.6,2.5)],2.4,.4,'nickel'),lathe([(2.4,-31),(3.6,-31),(3.9,-30.6),(3.9,-9),(4.8,-8.6),(4.8,-6.8),(4.1,-6.2),(0,-6.2)],'nickel',axis='Z',seg=36)]
    for a in range(7): t=a*math.pi*2/7.7+.4; P.append(tube([(3.15*math.cos(t),3.15*math.sin(t),-31.2),(3.15*math.cos(t),3.15*math.sin(t),-28.4-.35*((a*5)%4))],.72,'gap',8))
    P.append(tube([(0,-3.6,-27.6),(0,-4.7,-27.6)],1.0,'nickel',12)); return P,(0,9.1-W),9.6
def k_tape(v):
    parts,h,T=k_oldrem(v); r=random.Random(5+v)
    base=rpoly([(-13,-26),(-17,-18),(-17.6,16),(-9,27),(9,27),(17.6,16),(17,-18),(13,-26)],[8,12,12,10,10,12,12,8])
    for z,tl in((-7,7),(-13,-5),(-19.5,2)):
        sec=rect(0,0,37.2,13.6,5.5,8); V=[];F=[];n=len(sec)
        for k,dz in enumerate((-9.2,-9,0,9,9.2)):
            for i,p in enumerate(sec): q=1.0 if 0<k<4 else .985; V.append((p[0]*q*(1-.10*max(0,-(z+dz)-14)/8),p[1]*q+.12*math.sin(i*1.7+z),z+dz+math.tan(math.radians(tl))*p[0]+.25*math.sin(i*.9+k)))
        for k in range(4):
            for i in range(n): j=(i+1)%n; F.append((k*n+i,k*n+j,(k+1)*n+j,(k+1)*n+i))
        me=D.meshes.new('tp'); me.from_pydata(V,[],F); me.materials.append(mat('tape')); parts.append(me)
    return parts,h,14.

def split_ring(R,w,turns=2.0,m='steel'):
    """render script"""
    n=int(72*turns); P=[]
    for i in range(n+1): a=i/n*turns*2*math.pi+.9; y=(i/n-.5)*w*1.9*1.0; k=1.0; P.append((R*k*math.sin(a),y,-R+R*k*math.cos(a)))
    V=[];F=[];sg=10; me=tube(P,w*.5,m,sg); return [me]
def wire_ring(R,w,m='copper'):
    P=[];r=random.Random(int(R*10))
    for i in range(61): a=(i/60)*2*math.pi*.965+.12; q=R*(1+.05*math.sin(2*a+.6)+.03*math.sin(3*a)); P.append((q*math.sin(a),.8*math.sin(a*1.0)+(.0 if i<30 else .3),-R+q*math.cos(a)))
    e=P[-1]; s=P[0]
    tw=[(e[0]+1.0*math.cos(k*1.25)*1.0-0.4*k*.35,1.0*math.sin(k*1.25),e[2]+.62*k) for k in range(16)]; tw2=[(e[0]-1.0*math.cos(k*1.25)-0.4*k*.35,-1.0*math.sin(k*1.25),e[2]+.62*k) for k in range(15)]
    return [tube(P,w/2,m,9),tube(tw,w/2,m,8),tube(tw2,w/2,m,8)]
def t_brass(v):
    out=circ(0,0,15.8,80); return [plate([out,circ(0,11.6,2.3)],1.5,.3,'brass'),plate([circ(0,0,15.8,80),circ(0,0,14.6,80)],1.75,.2,'brass')],(0,13.9-W),1.75
def t_fibre(v):
    out=rpoly([(-14,-16),(-14,16),(14,16),(14,-16)],[14*.98,5,5,14*.98]); return [plate([out,circ(0,11.6,2.4)],1.4,.22,'fibre'),lathe([(2.3,-.95),(3.6,-.95),(3.9,-.7),(3.9,.7),(3.6,.95),(2.3,.95)],'brass',at=(0,0,11.6),seg=28)],(0,13.9-W),1.9
def t_plastic(v):
    out=rpoly([(-10.6,-27),(-10.6,14),(-6,22),(6,22),(10.6,14),(10.6,-27)],[3,5,5,5,5,3]); win=rect(0,-7,15.6,32,1.4)
    return [plate([out,circ(0,17,3.0)],3.6,.7,'tagplastic',res=4),plate([rect(0,-7,17.8,34.4,2),win],4.3,.3,'tagplastic')],(0,20-W),4.3
def t_leather(v):
    out=rpoly([(-9,-30),(-10.5,16),(-6,23),(6,23),(10.5,16),(9,-30)],[8,6,5,5,6,8]); st=[]
    for i in range(26):
        t=i/26; a=t*2*math.pi; p=(8.0*np.sign(math.cos(a))*abs(math.cos(a))**.5,-3.6+24*np.sign(math.sin(a))*abs(math.sin(a))**.6)
        st.append(tube([(p[0]-.1,-1.5,p[1]-1.1),(p[0],-1.95,p[1]),(p[0]+.1,-1.5,p[1]+1.1)],.33,'thread',6))
    return [plate([out,circ(0,17.6,2.6)],3.2,.9,'leather',res=4),lathe([(2.4,-1.9),(3.8,-1.9),(4.2,-1.6),(4.2,1.6),(3.8,1.9),(2.4,1.9)],'nickel',at=(0,0,17.6),seg=28)]+st,(0,20-W),3.8
def t_ball(v):
    P=[lathe([(0,-40.0+13-13)]+[(13*math.sin(a),-40-13*math.cos(a)+13-0) for a in np.linspace(0,math.pi,26)][1:-1]+[(0,-14)],'ball',axis='Z',at=(0,0,0),seg=48)]
    for i in range(6): z=-1.0-i*2.4; P.append(lathe([(0,-1.15)]+[(1.15*math.sin(a),-1.15*math.cos(a)) for a in np.linspace(0,math.pi,9)][1:-1]+[(0,1.15)],'chrome',axis='Z',at=(0,0,z),seg=12))
    P.append(lathe([(0,-16.2),(3.6,-15.6),(3.0,-13.6),(1.2,-13),(0,-13)],'chrome',axis='Z',seg=24)); return P,(0,0),26.
def t_torch(v):
    p=[(0,-54),(5.2,-54),(6.0,-53.4),(6.0,-46),(5.2,-45.2),(5.2,-44)]
    for i in range(9): p+=[(5.2,-43-i*2.3),(4.75,-43.3-i*2.3+(-.5)),(4.75,-44.3-i*2.3),(5.2,-44.7-i*2.3)]
    p+=[(5.2,-22),(5.6,-21.4),(5.6,-13),(4.8,-12),(0,-12)]; p=[q for i,q in enumerate(p)]
    lug=[(3.0*math.sin(a),0,-10.6+3.0*math.cos(a)) for a in np.linspace(0,2*math.pi,25)[:-1]]
    return [lathe(p,'anodised',axis='Z',seg=36),tube(lug,.75,'steel',8,True)]+[tube([(2.6*math.sin(a),0,-5.2+2.6*math.cos(a)) for a in np.linspace(0,2*math.pi,25)[:-1]],.5,'steel',8,True)],(0,-3.6),12.

def h_cup(v):
    P=[(0,3,0),(0,-9,0)]
    for a in np.linspace(0,math.pi*1.28,22): P.append((0,-9-7.2*math.sin(a),-7.2+7.2*math.cos(a)))

    P=[(x,y,-z) for x,y,z in P]; P=[(x,y,z-7.2*0) for x,y,z in P]
    Q=[(0,3,7.0),(0,-5,7.0),(0,-7,6.6)]+[(0,-7-7.4*(1-math.cos(a)),7.4-7.4*math.sin(a)+0) for a in np.linspace(.05,math.pi*1.05,22)]
    r=[1.25]*len(Q); r[-1]=.7; r[-2]=1.1
    return [tube(Q,r,'brass',12),lathe([(0,-1.6),(3.4,-1.3),(4.6,-.5),(4.8,0),(4.8,.6),(0,.6)],'brass',at=(0,0,7.0),seg=32)],(0,0),2
def h_nail(v):
    r=random.Random(v+31); up=r.uniform(.10,.26); L=r.uniform(25,33); b=r.uniform(-.10,.10); P=[(b*max(0,t-10)*.6,-t,up*t) for t in np.linspace(-3,L,10)]; n=Vector((b*.6,-1,up)).normalized(); e=Vector(P[-1])
    hd=lathe([(0,-1.0),(2.3,-1.0),(2.75,-.75),(2.8,-.3),(2.2,.1),(1.2,1.2)],'rusty',seg=20); hd.transform(Matrix.Translation(e)@n.to_track_quat('-Y','Z').to_matrix().to_4x4())
    return [tube(P,1.25,'rusty',12),hd],(0,0),2
def h_screw(v):
    r=random.Random(v+61); up=r.uniform(.05,.16); L=r.uniform(20,27); prof=[(1.45,3)]
    n=int(L/1.25)-4; P=[]
    b=[lathe([(1.35,3),(1.35,-L)],'steel',seg=16)]
    H=[((1.75)*math.cos(t),-3-t/(2*math.pi)*1.25,1.75*math.sin(t)) for t in np.linspace(-2.4*math.pi*2,(n-1)*2*math.pi,(n+2)*14)]; b.append(tube(H,.36,'steel',5))
    b.append(lathe([(0,-L-2.2),(1.6,-L-2.35),(3.4,-L-1.9),(4.0,-L-1.1),(3.9,-L-.7),(1.5,-L+1)],'steel',seg=28))
    for a in(0,1): m=D.meshes.new_from_object(D.objects.new('q',plate([rect(0,0,4.2,.9,.2)],1.4,.1,'gap'))); m.transform(Matrix.Translation((0,-L-2.0,0))@Matrix.Rotation(a*math.pi/2+.4+v,4,'Y')); b.append(m)
    for m in b: m.transform(Matrix.Rotation(up,4,'X').inverted())
    return b,(0,0),2
def h_peg(v):
    Q=[(0,4,3.2),(0,-1.2,3.2),(0,-2.4,2.2),(0,-2.8,0),(0,-4.2,-2.0),(0,-7,-2.6)]+[(0,-t,-2.6+.02*t) for t in(12,18,24,30)]+[(0,-34,-1.2),(0,-37,2.2),(0,-38.4,6)]
    out=[Vector(Q[0])]
    for a,b in zip(Q,Q[1:]): a,b=Vector(a),Vector(b); out+=[a.lerp(b,t) for t in(.25,.5,.75,1)]
    for _ in range(3): out=[out[0]]+[(out[i-1]+out[i]*2+out[i+1])/4 for i in range(1,len(out)-1)]+[out[-1]]
    return [tube(out,1.6,'galv',12)],(0,0),2
JOBS=[('ford',k_ford,5),('gmsq',k_gmsq,4),('gmrd',k_gmrd,4),('clover',k_clover,3),('import',k_import,4),('house',k_house,4),('padlock',k_padlock,2),('plast',k_plast,4),('plov',k_plov,3),('remhead',k_remhead,2),('laser',k_laser,2),('flipo',k_flipo,2),('flipc',k_flipc,1),('smart',k_smart,1),('pebble',k_pebble,1),('oldrem',k_oldrem,1),('fish',k_fish,1),('barrel',k_barrel,1),('tape',k_tape,1),
 ('tbrass',t_brass,1),('tfibre',t_fibre,1),('tplastic',t_plastic,1),('tleather',t_leather,1),('tball',t_ball,1),('ttorch',t_torch,1)]
ONLY=os.environ.get('KW_ONLY')
for n,f,k in JOBS:
    if ONLY and n not in ONLY.split(','): continue
    for v in range(k): P,h,T=f(v); emit(f'{n}#{v}',P,h,T)
for n,f,k in(('hcup',h_cup,1),('hnail',h_nail,5),('hscrew',h_screw,2),('hpeg',h_peg,1)):
    for v in range(k): P,h,T=f(v); emit(f'{n}#{v}',P,h,T)
for n,P in(('ring25#0',split_ring(12.2,1.9)),('ring30#0',split_ring(14.8,2.1)),('ring35#0',split_ring(17.2,2.3)),('wire28#0',wire_ring(14,1.5)),('wire34#0',wire_ring(17,1.4,'steel'))): emit(n,P,(0,0),2)
cells=[]
for n in MODELS:
    b=n.split('#')[0]
    if b not in cells and not b[0]=='h' or b=='house' and b not in cells:
        if not b.startswith(('ring','wire','tball','ttorch')): cells.append(b)
json.dump(dict(models=MODELS,cells=cells),open(os.path.join(HERE,'models.json'),'w'),indent=0)
for m in MATS.values(): m.use_nodes=False if hasattr(m,'use_nodes') else None
D.libraries.write(os.path.join(HERE,'lib.blend'),{D.meshes[n] for n in MODELS},compress=True,fake_user=True)
print('MODELS',len(MODELS),'verts',sum(m['verts'] for m in MODELS.values()),'cells',cells,'size',os.path.getsize(os.path.join(HERE,'lib.blend'))/1e6)

from mathutils.bvhtree import BVHTree
RW,RH=256,512; HM={}
for b in cells:
    me=D.meshes[b+'#0']; t=BVHTree.FromPolygons([v.co for v in me.vertices],[p.vertices for p in me.polygons]); info=MODELS[b+'#0']
    for s in(0,1):
        h=np.full((RH,RW),np.nan,'f'); sg=-1 if s==0 else 1
        for j in range(RH):
            z=(j+.5)/RH*CH-CH+3+info['top']
            if z<info['lo'][2]-1: continue
            for i in range(RW):
                x=((i+.5)/RW-.5)*CW*(1 if s==0 else -1)+info['cx']
                if x<info['lo'][0] or x>info['hi'][0]: continue
                p=t.ray_cast(Vector((x,sg*60,z)),Vector((0,-sg,0)))[0]
                if p is not None: h[j,i]=p.y*sg
        HM[f'{b}_{s}']=h
np.savez_compressed(os.path.join(HERE,'relief.npz') if os.environ.get('KW_KEEP') else '/tmp/claude-0/s/129928073530/scratchpad/kw/relief.npz',**HM)
print('RELIEF',len(HM))

