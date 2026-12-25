"""render script"""
import bpy,os,math,time,numpy as np
from scipy import ndimage as nd
import openvdb as vdb
D=bpy.data;pi=math.pi;F=np.float32
ONLY=os.environ.get('ONLY','').split()

def L2(*a):
    s=0
    for x in a:s=s+x*x
    return np.sqrt(s)
mx,mn=np.maximum,np.minimum
def smin(a,b,k):h=np.clip(.5+.5*(b-a)/k,0,1);return b*(1-h)+a*h-k*h*(1-h)
def smax(a,b,k):return -smin(-a,-b,k)
def sub(a,b,k=.3):return smax(a,-b,k)
def rb2(x,y,hx,hy,r):
    a=abs(x)-hx+r;b=abs(y)-hy+r;return L2(mx(a,0),mx(b,0))+mn(mx(a,b),0)-r
def ext(d2,h,r=0):
    """render script"""
    a=d2+r;b=h+r;return L2(mx(a,0),mx(b,0))+mn(mx(a,b),0)-r
def rbox(x,y,z,hx,hy,hz,r):
    a,b,c=abs(x)-hx+r,abs(y)-hy+r,abs(z)-hz+r;return L2(mx(a,0),mx(b,0),mx(c,0))+mn(mx(a,mx(b,c)),0)-r
def cyl(q,y,r,y0,y1,e):return ext(q-r,abs(y-(y0+y1)/2)-(y1-y0)/2,e)
def poly(px,pz,P):
    d=None;s=1.
    n=len(P)
    for i in range(n):
        ax,az=P[i];bx,bz=P[(i-1)%n];ex,ez=bx-ax,bz-az;wx,wz=px-ax,pz-az;t=np.clip((wx*ex+wz*ez)/(ex*ex+ez*ez),0,1);q=(wx-ex*t)**2+(wz-ez*t)**2;d=q if d is None else mn(d,q)
        c1=pz>=az;c2=pz<bz;c3=ex*wz>ez*wx;s=np.where((c1&c2&c3)|(~c1&~c2&~c3),-s,s)
    return s*np.sqrt(d)
def cross(a,b,y,r,dep):
    """render script"""
    k=1-np.clip(y/dep,0,1)*.55;q=mn(rb2(a,b,r*k,r*.19*k,.05),rb2(a,b,r*.19*k,r*k,.05));return mx(q,y-dep)
def part(name,lo,hi,h,fn,mat,tris=None,origin=(0,0,0),parent=None,edge=(.5,1.),smooth=1.,rot=(0,0,0)):
    """render script"""
    if ONLY and not any(name.startswith(o) for o in ONLY):return None
    t0=time.time();n=[int(math.ceil((b-a)/h))+1 for a,b in zip(lo,hi)];X=[(lo[i]+h*np.arange(n[i],dtype=F)).reshape([-1 if j==i else 1 for j in range(3)]) for i in range(3)]
    d=np.broadcast_to(fn(*X),n).astype(F).copy();np.clip(d,-6,6,out=d)
    g=vdb.FloatGrid(6.);g.copyFromArray(d);p,tr,qd=g.convertToPolygons(0.,0.);p=np.asarray(p,F);n0=len(p)
    me=D.meshes.new(name);me.from_pydata((p*h+np.array(lo,F)).tolist(),[],qd.tolist()+tr.tolist());me.update();o=D.objects.new(name,me);bpy.context.scene.collection.objects.link(o)
    nt=2*len(qd)+len(tr)
    if tris and nt>tris:
        m=o.modifiers.new('d','DECIMATE');m.ratio=tris/nt;m.use_collapse_triangulate=True;dg=bpy.context.evaluated_depsgraph_get();m2=D.meshes.new_from_object(o.evaluated_get(dg));o.modifiers.clear();o.data=m2;D.meshes.remove(me);me=m2;me.name=name
    v=np.empty(len(me.vertices)*3,F);me.vertices.foreach_get('co',v);v=v.reshape(-1,3);G=np.gradient(d,h);at=lambda A,v:nd.map_coordinates(A,((v-np.array(lo,F))/h).T,order=1,mode='nearest')
    for _ in range(3):
        N=np.stack([at(a,v) for a in G],1);N/=np.linalg.norm(N,axis=1)[:,None]+1e-9;s=at(d,v)[:,None];v=v-N*np.clip(s,-h*.6,h*.6)
    N=np.stack([at(a,v) for a in G],1);N/=np.linalg.norm(N,axis=1)[:,None]+1e-9

    s1=max(edge[0],h*1.2);a1=at(nd.gaussian_filter(d,s1/h,mode='nearest'),v)/s1;s2=max(edge[1]*2.2,h*2);a2=at(nd.gaussian_filter(d,s2/h,mode='nearest'),v)/s2;s3=s2*2.5;a3=at(nd.gaussian_filter(np.clip(d,-s3,s3),s3/h,mode='nearest',truncate=2.),v)/s3
    del G
    k=np.percentile(a1,45);a1=np.clip(a1-max(0,k-.12),None,None)*(1.3 if k>.12 else 1)
    C=np.zeros((len(v),4),F);C[:,0]=np.clip(a1*2.2,0,1);C[:,1]=np.clip(-mn(a1*1.4,a2*1.6),0,1);C[:,2]=np.clip(-a3*2.,0,1);C[:,3]=1
    fl=np.empty(len(me.polygons)*3,F);me.polygons.foreach_get('normal',fl);li=np.empty(len(me.polygons),np.int32);me.polygons.foreach_get('loop_start',li);vi=np.empty(len(me.loops),np.int32);me.loops.foreach_get('vertex_index',vi)
    if (fl.reshape(-1,3)*N[vi[li]]).sum()<0:me.flip_normals()
    v=np.round(v*256)/256;me.vertices.foreach_set('co',(np.round(v*256)/256000.).ravel());me.update();me.polygons.foreach_set('use_smooth',np.ones(len(me.polygons),bool));me.normals_split_custom_set_from_vertices(N.tolist())
    c=me.color_attributes.new('m','BYTE_COLOR','POINT');c.data.foreach_set('color',C.ravel());me.materials.clear();me.materials.append(mat)
    o.location=[q*.001 for q in origin];o.rotation_euler=rot;o.parent=parent
    print('PART %-10s %5.1fs 格%s 面%d→%d 棱%.2f 缝%.2f'%(name,time.time()-t0,'x'.join(map(str,n)),nt,len(me.polygons),C[:,0].mean(),C[:,1].mean()),flush=True)
    if os.environ.get('DUMP'):np.savez_compressed(os.environ['DUMP']+'/'+name+'.npz',v=v,n=N,c=C,f=np.array([tuple(q.vertices)[:3] for q in me.polygons]+[(q.vertices[0],q.vertices[2],q.vertices[3]) for q in me.polygons if len(q.vertices)>3]),o=np.array(origin,F),p=parent.name if parent else '')
    return o

def screw(q,a,b,y,r,y0,dome=.6):
    """render script"""
    hd=ext(q-r,abs(y-y0-.7)-.9+(q/r)**2*dome*.6,.45);return smax(hd,-cross(a,b,y0+1.6-dome*.2-y,r*.62,1.5),.12)
def bezel(x,y,z):
    u=-x;v=z;d=rb2(u,v,87.5,25,6.5);crown=((u/87.5)**4*.5+(v/25)**4*.35)
    f=ext(d+mx(66-y,0)*.012,abs(y-63)-7+np.where(y>63,crown,0),2.4)
    f=smax(f,-ext(rb2(u,v,83.2,20.8,4),58.5-y-0*u,.4)*0-mx(rb2(u,v,83.2,20.8,4),y-59.5),.3)
    f=sub(f,ext(rb2(u+12,v-6.2,44.5,14.4,3.4),68.7-y,.35),.5)
    f=sub(f,ext(rb2(u+12,v-5.6,34.6,9.6,1.6),62.-y,.3),.35)
    for i in range(5):
        du,dv=u+12-(i-2)*17.2,v+16.2;f=sub(f,ext(rb2(du,dv,7.0,3.75,2.3),62-y,.2),.45);f=smin(f,L2(rb2(du,dv,7.9,4.65,3.1),y-69.75)-.42,.4)
    q=L2(u-69,v+1.5);f=sub(f,ext(q-16.2,69.0-y,.5),.7);f=mn(f,cyl(q,y,4,60,72,.4))
    q=L2(u-42.5,v-11);f=sub(f,ext(q-9.2,69.2-y,.4),.6)
    q=L2(u+72,v+8);f=sub(f,ext(q-10.2,69.2-y,.3),.4)
    q=L2(u+72,v-13.5);f=sub(f,ext(q-2.7,66-y,.2),.5);f=smin(f,L2(q-3.5,y-69.8)-.5,.5)
    for a in(-1,1):
        for b in(-1,1):f=sub(f,ext(L2(u-a*82.2,v-b*19.6)-2.95,68.1-y,.3),.4)
    f=mx(f,-(L2(d,y-58.4)-.38))
    for u0,w in((-52,.5),(52,.5)):f=smax(f,-(L2(u-u0,mx(abs(y-60),0)*.2,mx(-d-.2,0))-w),.2)
    f=smax(f,-(L2(u-24.6,v+16.2,(y-71.8))-3.2),.4)
    return f
def body(x,y,z):
    d=rb2(x,z,85.3,22.,3.2);f=ext(d,abs(y+31)-89,1.6)
    f=mx(f,-ext(rb2(x,z-22,80,3.6,.8),abs(y+38)-74,.8)) if False else f
    top=18.4;cut=ext(rb2(x,y+37,81.5,72,4),top-z,1.2);f=sub(f,cut,1.0)
    k=np.clip(np.round(x/11.4),-6,6);fin=rb2(x-k*11.4,z-19,1.15+(22.2-z)*.05,3.4,.9);f=smin(f,ext(fin,abs(y+37)-69.5+mx(z-19,0)*.9,.6),1.3)
    kx=np.clip(np.round((x-5.7)/22.8),-3,2);ky=np.clip(np.round((y+36)/46),-1,1);f=smax(f,-cyl(L2(x-5.7-kx*22.8,y+36-ky*46),z,3.1,top-.28,30,.1),.12)
    f=mx(f,-mx(abs(z+13.6)-.35,-d-.9))
    for s in(-1,1):
        f=sub(f,ext(rb2(y+36,z-2,66,11.5,3),84.1-s*x,.6),.7);f=smin(f,cyl(L2(y+5,z),s*x,9.5,70,85.2,.6),.8)
        for yy in(-100,-68,38):f=smin(f,cyl(L2(y-yy,z-2),s*x,4.2,70,84.9,.5),.6);f=sub(f,cyl(L2(y-yy,z-2),s*x,1.7,82.2,90,.2),.2)
        f=smax(f,-mx(abs(abs(y+36)-30)-.0,99),.1) if False else f
        for yy in(-90,-20,45):f=sub(f,cyl(L2(y-yy,z+18.2),s*x,2.9,84.4,90,.2),.2)
    return f
def key(x,y,z):
    f=ext(rb2(x,z,6.6,3.35,2.),abs(y+3)-4.6+(x/6.6)**2*.35+(z/3.35)**2*.12*0-(z/3.35)**2*.35,.75);return f
def knob_big(x,y,z):
    q=L2(x,z);a=np.arctan2(z,x);n=30;r=13.4-y*.045;g=np.cos(a*n)
    band=np.clip((y-3.6)/.8,0,1)*np.clip((14.6-y)/.8,0,1);f=ext(q-r+band*(.30-.34*np.clip(g*1.6,-1,1)),abs(y-8.6)-8.6+.0*q,1.5)*.8
    f=smax(f,-ext(q-9.6,16.4-y,.6),.8);f=smin(f,ext(q-8.9,abs(y-10)-6.35,.5),.35)
    f=smin(f,cyl(q,y,14.7,.4,2.6,.8),.6)
    f=sub(f,rbox(x,y-17.1,z-11,.65,.75,3.2,.35),.25);return f
def knob_small(x,y,z):
    q=L2(x,z);a=np.arctan2(z,x);g=np.cos(a*18);band=np.clip((y-2.2)/.6,0,1)
    f=ext(q-7.0+y*.05+band*(.30-.32*np.clip(g*1.5,-1,1)),abs(y-6.6)-6.4,1.1)*.8;f=smin(f,cyl(q,y,7.9,.3,1.9,.6),.5);f=smax(f,-(L2(x,y-17.2,z)-5.2),.5)
    return sub(f,rbox(x,y-12.8,z-4.6,.55,.8,2.6,.3),.25)
def insert(x,y,z):return rbox(x,y,z,.5,.32,2.95,.25)
def jack(x,y,z):
    """render script"""
    q=L2(x,z);a=np.arctan2(z,x);f=cyl(q,y,9.9,0,1.5,.35);f=mx(f,-(L2(abs(q-9.0),y-1.5)-.25))
    kn=(np.abs(((a*24/pi+y*.62)%2)-1)+np.abs(((a*24/pi-y*.62)%2)-1)-1)*.30;b=np.clip((y-3.3)/.4,0,1)*np.clip((11.2-y)/.4,0,1)
    f=smin(f,ext(q-8.5-b*kn,abs(y-7.2)-5.4,.7)*.7,.15);f=mx(f,-(L2(q-8.6,y-12.05)-.3));f=mx(f,-(L2(q-8.7,y-2.45)-.3))
    f=mn(f,ext(q-6.9+mx(y-13,0)*.05,abs(y-15.2)-4.6,.7))
    for s in(-1,1):f=sub(f,cyl(L2(y-16.6,z),s*x,1.45,6.1,9,.1),.15);h=cyl(L2(y-16.6,z),s*x,1.3,3,6.35,.2);f=mn(f,mx(h,-mx(abs(z)-.22,5.7-s*x)))
    return f
def jackboot(x,y,z):
    q=L2(x,z);k=((y-1.)/2.3)%1.;r=4.3-.10*y;f=ext(q-r+np.where((y>1.)&(y<10.2),.75*np.clip(np.sin((k-.25)*2*pi)*2+.6,0,1),0),abs(y-6.)-6.6,.5)*.7;return f
def ledlens(x,y,z):q=L2(x,z);return smax(L2(x,y+1.8,z)-3.3,q-2.45,.3)
def bracket(x,y,z):
    out=rb2(x,z-8,92.,27.,4.5);wall=mx(mx(out,-(out+2.)),-(z+18.));leg=rb2(y+14,z+3+0*y,25,21,8)
    prof=np.where(z>12,abs(y+14)-25.,leg);f=mx(wall,prof);f=smax(f,abs(y+14)-25,.8)
    for s in(-1,1):f=sub(f,rb2(y+5,z,3.3+0*y,3.3,3.2)+np.where(s*x>0,0,99),.25)
    for a in(-60,-20,20,60):f=sub(f,rb2(x-a,y+14,7,2.4,2.3)+np.where(z>20,0,99),.3)
    return smax(f,-(out+2.),.35)
def plate(x,y,z):
    """render script"""
    d=rb2(x,z-2,112,44,7);w=.5*np.sin(x*.31)+.35*np.sin(x*.83+1)+.4*np.sin(z*.4);f=ext(d,abs(y+61)-1.6,.9);f=mn(f,ext(d+3.5,abs(y+70)-8,.6));f=sub(f,rb2(x,z,86.6+w*.7,23.4+w,2.5),.3)
    for a in(-1,1):
        for b in(-1,1):q=L2(x-a*103,z-2-b*35);f=sub(f,q-2.2,.3)
    return f
def wing(x,y,z):
    """render script"""
    q=L2(x,z);a=np.arctan2(z,x);f=ext(q-10.2-1.1*np.cos(a*7),abs(y-6.)-4.6+q*.03,1.6)*.8;f=smin(f,cyl(q,y,6.2,0,3,.4),.6);return f
def bolt(x,y,z):q=L2(x,z);f=cyl(q,y,4.4,0,1.4,.35);a=mx(abs(x)*.866+abs(z)*.5,abs(z))-3.1;return mn(f,ext(a,abs(y-2.6)-1.7+q*.07,.35))
def hookf(x,y,z):
    """render script"""
    t=.8;pl=rb2(x,z+5,14.,17.5,5.);slot=rb2(x,z-12.,4.35+mx(z-6,0)*.22,16.1,4.2);front=sub(ext(pl,abs(y-(-.4))-t,.3),slot,.35)
    f=front
    Y=(y+66.4+.47*(z+9))/1.1
    for s in(-1,1):f=smin(f,smax(ext(rb2(y+34,z+9,35,10.5,3),abs(s*x-13.2)-t,.3),-Y-t,.3),1.3)
    for s in(-1,1):b=ext(rb2(s*x-20.5,z+9,8,10.5,3),abs(Y)-t,.3);b=sub(b,cyl(L2(s*x-22,z+9),y,2.4,-99,99,.1),.25);f=smin(f,b,1.3)
    return f
def _micout():
    z=np.linspace(-36.5,40.5,24);w=np.interp(z,[-36.5,-14,4,16,25,33,40.5],[13.6,16.9,20.0,21.35,21.5,20.8,19.]);w=nd.gaussian_filter1d(w,1.6,mode='nearest');return [(a,b) for a,b in zip(w[::-1],z[::-1])]+[(-a,b) for a,b in zip(w,z)]
def polymic(x,z):return poly(x*1.,z*1.,_micout())-9.5
GX,GZ,PITCH,NSL=0,14.2,4.35,9
def mic(x,y,z):
    d=polymic(x,z);c=(x/31)**2*1.3+((z-4)/46)**2*1.1;yf=y+1
    side=-1.0*np.exp(-((z+18)/13)**2)
    df=ext(d-side*.8+mx(yf,0)*.05,yf-16.2+c,5.2);db=ext(d-side*.8-mn(yf,0)*.06,-yf-12+c*.6,7.);f=np.where(yf>0,df,db);f=mx(mn(f,3),f)
    f=smax(f,-(L2(mx(-(d-side*.8)-.55,0),yf)-.30),.18)
    p=rb2(y-2,z-8,7.4,19.6,3.);f=smin(f,ext(p-1.5,abs(x-26)-4.,1.1),1.2);f=sub(f,mx(p,24.5-x),.5)
    reg=rb2(x-GX,z-GZ,22.6,21.8,8);f=sub(f,ext(reg,14.55-c-y,.5),.9)
    inner=rb2(x-GX,z-GZ,20.6,20.0,6.5);k=np.clip(np.round((z-GZ)/PITCH),-(NSL//2),NSL//2);sl=smax(abs(z-GZ-k*PITCH)-1.12-mx(y-13.4,0)*.18,inner,.9)
    f=smax(f,-mx(sl,7.2-y),.42);f=mx(f,-rbox(x-GX,y-6.,z-GZ,20.8,4.6,20.4,2.))
    for s in(-1,1):f=mn(f,rbox(x-s*9.6,y-9.4,z-GZ,.75,1.5,20.3,.3))
    f=sub(f,ext(rb2(x-3.5,z+19.5,13.8,4.6,1.3),14.35-y,.25),.35)
    q=L2(x+16,z+31);f=smin(f,L2(q-4.1,y-13.9)-.55,.8);f=sub(f,cyl(q,y,3.05,8,30,.1),.25)
    for s in(-1,1):
        for zz,xx in((38,17.5),(-31,11)):f=sub(f,ext(L2(x-s*xx,z-zz)-3.2,y+10.2,.3),.5)
    f=sub(f,ext(rb2(x,z+11,15.5,10.5,1.5),y+12.1-c*.6,.25),.35)
    q=L2(x,z-28);f=smin(f,cyl(q,-y,9.2,8,13.4,.5),.8)
    for i in range(4):f=smax(f,-(L2(mx(-(d-side*.8)-.75,0),z+4-i*6.2+0*y)+mx(abs(yf-1)-6.5,0)*.6-.95)+np.where(x<0,0,-99),.6)
    f=smin(f,cyl(L2(x,y),-z,7.4,38,47.6,.8),1.6);f=mx(f,-cyl(L2(x,y),-z,5.2,46.4,60,.1))
    return f
def ptt(x,y,z):
    f=ext(rb2(y,z,5.9,17.4,2.4),abs(x+.6)-3.5+(z/17.4)**2*.9+(y/5.9)**2*.35,1.3)
    k=np.clip(np.round(z/3.1),-3,3);f=smax(f,-(L2(z-k*3.1,x-3.15+(z/17.4)**2*.9)-.62)+mx(abs(y)-4.0,0),.35);return f
def gauze(x,y,z):
    """render script"""
    p=.62;b=.7*np.exp(-(x**2+z**2)/160);w=.16*np.sin(x*pi/p)*np.sign(np.sin((z/p+.5)*pi)+1e-6);h1=L2(((z/p)%1.-.5)*p,y-b-w)-.16;w2=-.16*np.sin(z*pi/p)*np.sign(np.sin((x/p+.5)*pi)+1e-6);h2=L2(((x/p)%1.-.5)*p,y-b-w2)-.16;return mn(h1,h2)
def boot(x,y,z):
    """render script"""
    q=L2(x,y);a=np.arctan2(y,x);t=-z;r=5.6-t*.115;k=np.floor((t-3.2)/1.95);fr=((t-3.2)/1.95)%1.;sl=np.maximum(abs(fr-.5)*1.95-.48,-(np.abs(((a+k*pi/2)/pi%1.)-.5)*pi*q-1.0));sl=mx(sl,mx(3.2-t,t-14.8))
    f=ext(q-r,abs(t-7.6)-9.2,.7);f=smin(f,cyl(q,t,6.6,-1.6,1.7,.6),.5);return smax(f,-mx(sl,2.9-q),.25)
def peg(x,y,z):
    """render script"""
    q=L2(x,z);t=-y;f=cyl(q,t,7.3,-.5,1.1,.35);f=smin(f,cyl(q,t,3.4,0,11,.2),1.2);h=ext(q-7.6,abs(t-11.7)-1.65+q*q*.012,.9);f=smin(f,h,.7);return smax(f,-cross(x,z,t-9.9-0*q-2.7,3.0,1.8),.15)
def hx(x,y,z):q=L2(x,z);return screw(q,x,z,y,2.65,0)
def slab(hx_,hy,hz,r):return lambda x,y,z:rbox(x,y,z,hx_,hy,hz,r)
def lensf(x,y,z):return ext(rb2(x,z,44.1,14.0,3.1),abs(y)-.9,.3)
def tape(x,y,z):
    """render script"""
    e=.18*np.sin(z*2.1)+.12*np.sin(z*5.3+1);l=mx(-x-7.5,0)*mx(z-.5,0)*.075;b=.10*np.exp(-((x+4)/3)**2-((z-1)/1.6)**2)+.05*np.sin(x*.9+z*.5);return mx(rb2(x+e*np.sign(x),z,12.2,4.4,.4),abs(y-.12-l-b*.8)-.085)
def make(M):
    E=lambda n,l:(lambda o:(bpy.context.scene.collection.objects.link(o),setattr(o,'location',l),o)[2])(D.objects.new(n,None))
    R=E('电台_根',(0,0,0));K=E('话筒_根',(0,0,0));H=E('挂钩_根',(0,0,0))
    part('面框',(-89.5,56.8,-27),(89.5,72.6,27),.25,bezel,M['黑塑料'],70000,parent=R,edge=(.45,.8))
    part('机身',(-88,-122.5,-24.5),(88,60.5,24.8),.4,body,M['压铸铝'],60000,parent=R,edge=(.7,1.2))
    for i in range(5):
        o=part('键%d'%i,(-7.6,-3,-4.4),(7.6,2.6,4.4),.13,key,M['键胶'],5000,(-(-12+(i-2)*17.2),70.6,-16.2),R,(.3,.6)) if i==0 else None
        if i==0:k0=o
        elif k0:o=D.objects.new('键%d'%i,k0.data);bpy.context.scene.collection.objects.link(o);o.parent=R;o.location=((12-(i-2)*17.2)*.001,.0706-(.0004 if i==3 else 0),-.0162)
    part('音量钮',(-15.8,-.3,-15.8),(15.8,18,15.8),.17,knob_big,M['旋钮胶'],34000,(-69,69.2,-1.5),R,(.35,.6),rot=(0,-.62,0))
    part('静噪钮',(-8.8,-.3,-8.8),(8.8,14,8.8),.13,knob_small,M['旋钮胶'],18000,(-42.5,69.4,11),R,(.3,.5),rot=(0,.9,0))
    for n,p,a,s in(('音量线',(-69,69.2,-1.5),-.62,(0,16.55,11)),('静噪线',(-42.5,69.4,11),.9,(0,11.75,5.1))):
        c,q=math.cos(a),math.sin(a);part(n,(-.9,-.6,-3.4),(.9,.6,3.4),.08,insert,M['白漆'],900,(p[0]+s[2]*q,p[1]+s[1],p[2]+s[2]*c),R,(.15,.3),rot=(0,a,0))
    part('航插',(-10.4,-.3,-10.4),(10.4,20.3,10.4),.14,jack,M['镀镍'],42000,(72,69.4,-8),R,(.3,.5))
    part('尾套',(-5.2,-1.,-5.2),(5.2,13,5.2),.13,jackboot,M['胶'],8000,(72,89.0,-8),R,(.3,.5))
    part('发射灯',(-3,-3,-3),(3,2,3),.12,ledlens,M['灯罩暗'],1500,(72,69.6,13.5),R,(.3,.5))
    o=D.objects.get('发射灯')
    if o:
        q=o.copy();q.data=o.data.copy();q.name='发射灯亮';q.data.materials[0]=M['灯罩亮'];bpy.context.scene.collection.objects.link(q);q.hide_render=True
    sc=part('螺丝',(-3.2,-.8,-3.2),(3.2,2.2,3.2),.1,hx,M['发黑螺丝'],2600,(82.2,68.05,19.6),R,(.25,.5),rot=(0,.4,0))
    def cp(src,n,loc,rot,par,mat=None):
        if not src:return
        o=D.objects.new(n,src.data);bpy.context.scene.collection.objects.link(o);o.parent=par;o.location=[a*.001 for a in loc];o.rotation_euler=rot;return o
    for i,(a,b,r) in enumerate(((-82.2,19.6,1.3),(82.2,-19.6,2.2),(-82.2,-19.6,.15))):cp(sc,'螺丝f%d'%i,(a,68.05,b),(0,r,0),R)
    for s in(-1,1):
        for i,yy in enumerate((-90,-20,45)):cp(sc,'螺丝s%d%d'%(s,i),(s*84.3,yy,-18.2),(0,0,-s*pi/2),R)
        for a in(-1,1):cp(sc,'螺丝p%d%d'%(s,a),(s*103,-59.9,2+a*35),(0,s+a*.7,0),R)
    w=part('支架钮',(-12.4,-.3,-12.4),(12.4,11.2,12.4),.2,wing,M['胶木'],7000,(92.2,-5,0),R,(.4,.8),rot=(0,0,-pi/2));cp(w,'支架钮2',(-92.2,-5,0),(.3,0,pi/2),R)
    w=part('支架栓',(-4.8,-.3,-4.8),(4.8,4.6,4.8),.12,bolt,M['镀锌钢'],1800,(101.8,-5,0),R,(.25,.5),rot=(0,0,-pi/2));cp(w,'支架栓2',(-101.8,-5,0),(.8,0,pi/2),R)
    part('支架',(-93,-41,-25),(93,12,36),.35,bracket,M['旧钢板'],12000,parent=R,edge=(.6,1.))
    part('安装板',(-113.5,-80,-44),(113.5,-58,48),.45,plate,M['胶木'],12000,parent=R,edge=(.8,1.4))
    part('屏窗',(-45,-1.4,-14.8),(45,1.4,14.8),.2,lensf,M['屏窗'],3000,(12,69.2,6.2),R,(.3,.5))
    part('标签带',(-14.6,-.4,-5.4),(14.6,1.6,5.4),.07,tape,M['标签带'],10000,(-44.8,69.99,-14.3),R,(.15,.4),rot=(0,.045,0))
    part('话筒壳',(-33.5,-15.5,-49.5),(33.5,17,52),.25,mic,M['话筒塑料'],130000,parent=K,edge=(.4,.8))
    part('讲话键',(-5,-7,-18.6),(4.4,7,18.6),.14,ptt,M['键胶2'],18000,(32.5,2,8),K,(.35,.7))
    part('铜网',(-21,-.8,-20.6),(21,1.6,20.6),.13,gauze,M['铜网'],90000,(0,7.6,14.2),K,(.2,.4))
    part('护线套',(-7,-7,-17.4),(7,7,2),.13,boot,M['胶'],18000,(0,0,-46.4),K,(.3,.5))
    part('挂钉',(-8,-14,-8),(8,1,8),.12,peg,M['镀镍'],9000,(0,-13.2,28),K,(.3,.6))
    part('话筒灯罩',(-3.4,-3,-3.4),(3.4,2,3.4),.12,lambda x,y,z:smax(L2(x,y+2.2,z)-3.9,L2(x,z)-2.95,.3),M['话筒灯'],2400,(-16,13.6,-31),K,(.3,.5))
    part('铭牌',(-14,-.6,-5),(14,.6,5),.13,slab(13.55,.3,4.35,.25),M['铝牌'],1200,(3.5,14.35,-19.5),K,(.2,.5))
    part('背标',(-15.6,-.5,-10.8),(15.6,.5,10.8),.14,slab(15.1,.22,10.1,.15),M['旧纸标'],1200,(0,-12.05,-11),K,(.2,.5))
    for i,(xx,zz) in enumerate(((17.5,38),(-17.5,38),(11,-31),(-11,-31))):cp(sc,'螺丝m%d'%i,(xx,-10.4,zz),(pi,i*.9,0),K)
    part('挂钩座',(-31,-74,-24),(31,2,18),.3,hookf,M['旧钢板'],14000,parent=H,edge=(.5,1.))
    for s in(-1,1):cp(sc,'螺丝h%d'%s,(s*22,-65.6,-9),(.44,0,0),H)
    return R,K,H

SRC=os.environ.get('SRC','');IM={}
def img(name,arr=None,file=None,size=2048,q=80):
    """render script"""
    from PIL import Image
    import tempfile
    if file:
        a=np.asarray(Image.open(file).convert('L'),F)/255;lo,hi=np.percentile(a,1),np.percentile(a,99.7);a=np.clip((a-lo)/(hi-lo),0,1);arr=(a*255).astype('uint8')
    im=Image.fromarray(arr)
    if im.size[0]>size:im=im.resize((size,size*im.size[1]//im.size[0]),Image.LANCZOS)
    p=tempfile.gettempdir()+'/rd_%s.jpg'%name;im.save(p,quality=q,subsampling=0);i=D.images.load(p);i.name='RD_'+name;i.colorspace_settings.name='Non-Color';i.pack();i.filepath='//RD_%s.jpg'%name;os.remove(p);IM[name]=i;return i
def canvas(w,h,k=3):
    from PIL import Image,ImageDraw
    im=Image.new('L',(w*k,h*k));return im,ImageDraw.Draw(im)
def draw_textures():
    from PIL import Image,ImageFilter
    A='_2K-JPG_Opacity.jpg'
    for n,a in(('fp','Fingerprints002'),('fpr','Fingerprints006'),('scr','Scratches003'),('scl','Scratches005'),('lint','SurfaceImperfections013'),('dust','SurfaceImperfections015')):img(n,file=f'{SRC}/{a}/{a}{A}',q=68)

    W,H=2048,564;k=2;mm=W*k/69.
    def segs(on,ghost):
        im,dr=canvas(W,H,k)
        def P(x,z):return ((x+z*.10+34.5)*mm,(9.5-z)*mm)
        def seg(cx,s):
            w,h,t,g=3.55,5.75,1.02,.16
            Q={'a':(0,h,0),'g':(0,0,0),'d':(0,-h,0),'b':(w,h/2,1),'c':(w,-h/2,1),'f':(-w,h/2,1),'e':(-w,-h/2,1)}
            for n in s:
                x,z,v=Q[n];L=(h/2 if v else w)-g;t0=t
                p=[(-L,0),(-L+t0,t0),(L-t0,t0),(L,0),(L-t0,-t0),(-L+t0,-t0)];p=[(b,a) if v else (a,b) for a,b in p];dr.polygon([P(cx+x+a,z+b) for a,b in p],fill=255)
        N={0:'abcdef',5:'acdfg',8:'abcdefg'}
        for i,c in enumerate((8.6,19.6)):seg(c,N[8] if ghost else N[on[i]])
        if ghost:
            for i in range(5):dr.rectangle([*P(-29+i*2.2,-6.6+1.0+i*.75),*P(-27.6+i*2.2,-7.4)],fill=255)
            dr.ellipse([*P(-28.8,6.9),*P(-25.8,3.9)],outline=255,width=int(.5*mm));dr.line([P(-25.8,5.4),P(-21.6,5.4)],fill=255,width=int(.55*mm));dr.line([P(-22.2,5.4),P(-22.2,4.1)],fill=255,width=int(.5*mm))
            dr.polygon([P(-15.5,6.2),P(-14.2,6.2),P(-12.6,7.4),P(-12.6,3.4),P(-14.2,4.6),P(-15.5,4.6)],fill=255)
            dr.rectangle([*P(-6.4,6.8),*P(-1.4,4.0)],outline=255,width=int(.45*mm))
        elif True:
            for i in range(3):dr.rectangle([*P(-29+i*2.2,-6.6+1.0+i*.75),*P(-27.6+i*2.2,-7.4)],fill=255)
        return im.resize((W,H),Image.LANCZOS)
    a,b=segs((0,5),0),segs((0,5),1);sh=a.filter(ImageFilter.GaussianBlur(9));img('lcd',np.stack([np.asarray(q) for q in(a,b,sh)],2),q=90)

    W,H=2048,586;k=3;mm=W*k/175.;im,dr=canvas(W,H,k);P=lambda u,v:((u+87.5)*mm,(25-v)*mm)
    for (u,v),r0,r1,n in(((69,-1.5),17.4,19.2,11),((42.5,11),9.9,11.1,9)):
        for i in range(n):
            t=math.radians(-225+270*i/(n-1));w=.55 if i in(0,n-1) or i==n//2 else .3;c,s_=math.cos(t),-math.sin(t);dr.line([P(u+c*r0,v+s_*r0),P(u+c*r1,v+s_*r1)],fill=255,width=int(w*mm))
    def tri(u,v,s_,up):dr.polygon([P(u-s_,v-s_*.6*up),P(u+s_,v-s_*.6*up),P(u,v+s_*.9*up)],fill=255)
    for i in range(5):
        u=-12+(i-2)*17.2;v=-10.0
        if i==0:tri(u,v,1.1,1)
        if i==1:tri(u,v,1.1,-1)
        if i==2:dr.ellipse([*P(u-.8,v+.8),*P(u+.8,v-.8)],outline=255,width=int(.32*mm));[dr.line([P(u+math.cos(t)*1.15,v+math.sin(t)*1.15),P(u+math.cos(t)*1.6,v+math.sin(t)*1.6)],fill=255,width=int(.28*mm)) for t in [j*pi/4 for j in range(8)]]
        if i==3:dr.rectangle([*P(u-1.3,v+.75),*P(u+1.3,v-.75)],outline=255,width=int(.32*mm))
        if i==4:[dr.line([P(u-1.2,v+w),P(u+1.2,v+w)],fill=255,width=int(.32*mm)) for w in(-.7,0,.7)]
    im=im.resize((W,H),Image.LANCZOS);img('print',np.asarray(im),q=88)

    W,H=1024,366;k=3;mm=W*k/28.;im,dr=canvas(W,H,k);P=lambda u,v:((u+14)*mm,(5-v)*mm);rn=np.random.default_rng(5)
    def pen(S_,w=.62):
        S_=np.array(S_,float);t=np.linspace(0,len(S_)-1,len(S_)*26);i=np.arange(len(S_));x=nd.map_coordinates(S_[:,0],[t],order=2,mode='nearest');y=nd.map_coordinates(S_[:,1],[t],order=2,mode='nearest')
        for j,(a,b) in enumerate(zip(x,y)):
            r=w/2*(1+.22*math.sin(j*.13+a))*mm;c=P(a,b);dr.ellipse([c[0]-r,c[1]-r*1.25,c[0]+r,c[1]+r*1.25],fill=255)
    pen([(-6.7,2.0),(-7.7,2.9),(-9.3,2.4),(-10.1,.2),(-9.4,-2.0),(-7.9,-2.5),(-6.6,-1.6)]);pen([(-4.9,3.0),(-5.0,.5),(-5.2,-2.6)]);pen([(-5.0,.2),(-3.4,.4),(-2.2,.3)]);pen([(-2.1,2.8),(-2.2,.2),(-2.0,-2.7)])
    pen([(6.0,2.9),(3.6,2.7),(3.0,2.7)],.75);pen([(3.2,2.7),(2.9,1.0),(2.9,.5),(4.4,.9),(5.9,-.2),(5.4,-2.2),(3.6,-2.9),(2.3,-2.2)],.75);pen([(8.0,-2.6),(9.5,-2.3),(11.3,-2.7)],.4)
    im=im.resize((W,H),Image.LANCZOS).filter(ImageFilter.GaussianBlur(1.6));img('ink',np.asarray(im),q=88)

    W,H=1024,700;im=np.zeros((H,W),'uint8');x=90
    while x<640:w=int(rn.integers(2,11));im[80:250,x:x+w]=230;x+=w+int(rn.integers(3,12))
    for r in range(6):
        x=90;y=300+r*56
        while x<(900 if r%3 else 600):
            w=int(rn.integers(6,16));h=int(rn.integers(16,27));im[y+27-h:y+27,x:x+w]=rn.integers(110,220);x+=w+int(rn.integers(3,8))+(18 if rn.random()<.18 else 0)
    img('label',np.asarray(Image.fromarray(im).filter(ImageFilter.GaussianBlur(2.2))),q=85)

class NT:
    def __init__(s,name):
        m=D.materials.get(name) or D.materials.new(name);m.use_nodes=True;s.m=m;s.t=m.node_tree;s.t.nodes.clear();s.out=s.n('OutputMaterial');k=s.n('NewGeometry');k.name='LOOK';s.geo=k
        s.oi=s.n('ObjectInfo')
    def n(s,k,**a):
        q=s.t.nodes.new('ShaderNode'+k)
        for x,y in a.items():setattr(q,x,y)
        return q
    def put(s,sock,v):
        if hasattr(v,'is_output'):s.t.links.new(v,sock)
        elif isinstance(v,(tuple,list)) and len(v)==3 and getattr(sock,'type','')=='RGBA':sock.default_value=(*v,1)
        else:sock.default_value=v
    def op(s,o,a,b=0.,c=0.,clamp=False):
        q=s.n('Math',operation=o,use_clamp=clamp)
        for i,v in enumerate((a,b,c)):s.put(q.inputs[i],v)
        return q.outputs[0]
    def mul(s,*a):
        r=a[0]
        for b in a[1:]:r=s.op('MULTIPLY',r,b)
        return r
    def add(s,*a):
        r=a[0]
        for b in a[1:]:r=s.op('ADD',r,b)
        return r
    def rng(s,x,a,b,c=0.,d=1.):
        q=s.n('MapRange',interpolation_type='SMOOTHSTEP');s.put(q.inputs[0],x)
        for i,v in enumerate((a,b,c,d)):s.put(q.inputs[i+1],v)
        return q.outputs[0]
    def mix(s,f,a,b):
        q=s.n('Mix',data_type='RGBA');s.put(q.inputs[0],f);s.put(q.inputs[6],a);s.put(q.inputs[7],b);return q.outputs[2]
    def lerp(s,f,a,b):
        q=s.n('Mix',data_type='FLOAT');s.put(q.inputs[0],f);s.put(q.inputs[2],a);s.put(q.inputs[3],b);return q.outputs[0]
    def noise(s,v,sc,det=4,rough=.6,dist=0.,stretch=None):
        if stretch:v=s.vec(v,stretch)
        q=s.n('TexNoise');s.put(q.inputs['Vector'],v);q.inputs['Scale'].default_value=sc;q.inputs['Detail'].default_value=det;q.inputs['Roughness'].default_value=rough;q.inputs['Distortion'].default_value=dist;return q.outputs[0]
    def vec(s,v,scale=(1,1,1),loc=(0,0,0),rot=(0,0,0)):
        q=s.n('Mapping');s.put(q.inputs[0],v);q.inputs['Scale'].default_value=scale;q.inputs['Location'].default_value=loc;q.inputs['Rotation'].default_value=rot;return q.outputs[0]
    def tex(s,name,v,size,rot=0.,box=True,ext='REPEAT'):
        """render script"""
        q=s.n('TexImage',image=IM[name],extension=ext)
        if box:q.projection='BOX';q.projection_blend=.3
        k=1/size;s.put(q.inputs[0],s.vec(v,(k,k,k),(rot*.37,rot*.71,rot*.13),(0,0,rot)) if size else v);return q
P_=None
def surf(name,base,rough,metal=0.,worn=None,edge=(.35,.75),edge_amt=1.,grain=(2600,.10),oil=.6,oil_r=.30,grime=(.055,.045,.034),gr_amt=.8,dust=.5,scr=.4,spec=.5,coat=0.,uv=False,cb=None,fade=.25,polish=None,lint=.6):
    s=NT(name);t=s.n('TexCoord');off=s.n('VectorMath',operation='MULTIPLY_ADD');s.put(off.inputs[0],s.oi.outputs['Random']);off.inputs[1].default_value=(.31,.17,.23);s.put(off.inputs[2],t.outputs['UV' if uv else 'Object']);O=off.outputs[0]
    at=s.n('Attribute',attribute_name='m');sp=s.n('SeparateColor');s.put(sp.inputs[0],at.outputs['Color']);E,C,B=sp.outputs;b=s.n('BsdfPrincipled');s.t.links.new(b.outputs[0],s.out.inputs[0]);bx=not uv
    big=s.noise(O,38,4,.62,.5);mid=s.noise(O,210,5,.65,.4);fine=s.noise(O,1500,3,.6)
    fp=s.tex('fp',O,.150,.4,bx).outputs[0];fpr=s.tex('fpr',O,.165,1.1,bx).outputs[0];sc=s.tex('scr',O,.085,.7,bx).outputs[0];sl=s.tex('scl',O,.060,2.1,bx).outputs[0];li=s.tex('lint',O,.105,.9,bx).outputs[0];du=s.tex('dust',O,.050,.2,bx).outputs[0]

    c=s.mix(s.mul(s.rng(big,.35,.7),fade),base,tuple(min(1,q*1.9+.012) for q in base));r=s.add(rough,s.mul(s.op('SUBTRACT',mid,.5),.16));M=metal

    zone=s.rng(s.noise(O,26,3,.5,.8),.38,.62);oi=s.mul(s.op('MAXIMUM',s.mul(fp,zone),s.mul(fpr,.9)),oil);r=s.lerp(s.op('MULTIPLY',oi,1.,clamp=True),r,oil_r);
    if polish:
        pz=s.mul(s.rng(E,.05,.5),s.rng(big,.25,.6,.5,1.));c=s.mix(s.mul(pz,.55),c,polish);r=s.lerp(pz,r,.17)

    S_=s.mul(s.op('MAXIMUM',s.rng(sc,.25,.8),s.mul(s.rng(sl,.35,.9),.6)),s.rng(mid,.36,.6),scr)
    w=worn or (tuple(q*2.6+.03 for q in base),min(.6,rough),metal);c=s.mix(s.mul(S_,.45),c,w[0]);r=s.add(r,s.mul(S_,.15))

    e=s.add(E,s.mul(s.op('SUBTRACT',mid,.5),.55),s.mul(s.op('SUBTRACT',fine,.5),.25),s.mul(s.op('SUBTRACT',big,.5),.5));ed=s.mul(s.rng(e,*edge),edge_amt)
    ed=s.op('MAXIMUM',ed,s.mul(s.rng(sc,.7,.95),s.rng(big,.5,.68),scr*edge_amt));c=s.mix(ed,c,w[0]);r=s.lerp(ed,r,s.add(w[1],s.mul(s.op('SUBTRACT',fine,.5),.25)));M=s.lerp(ed,metal,w[2]) if w[2]!=metal else metal
    if cb:c,r=cb(s,t,c,r,dict(E=E,C=C,B=B,big=big,mid=mid,fine=fine,sc=sc,ed=ed,O=O,li=li,du=du,fp=fp))

    g=s.op('MULTIPLY',s.add(s.mul(s.rng(C,.10,.62),s.rng(mid,.22,.62,.45,1.)),s.mul(s.rng(B,.25,.9),s.rng(du,.2,.8),.35)),gr_amt,clamp=True);gc=s.mix(s.rng(big,.3,.7),grime,tuple(q*.42 for q in grime));c=s.mix(g,c,gc);r=s.lerp(g,r,.86);M=s.lerp(g,M,0.) if metal or w[2] else M

    up=s.n('SeparateXYZ');s.put(up.inputs[0],s.geo.outputs['Normal']);u=s.rng(up.outputs[2],-.15,.9,.10,1.);df=s.op('MULTIPLY',s.add(s.mul(u,s.rng(du,.30,.85),s.rng(big,.25,.65,.35,1.)),s.mul(s.rng(li,.45,.85),s.rng(u,.05,.7,.3,.8),lint)),dust,clamp=True)
    c=s.mix(s.mul(df,.62),c,(.21,.19,.165));r=s.lerp(s.mul(df,.8),r,.95);M=s.lerp(s.mul(df,.7),M,0.) if metal or w[2] else M
    s.put(b.inputs['Base Color'],c);s.put(b.inputs['Roughness'],s.op('MINIMUM',s.op('MAXIMUM',r,.07),1.));s.put(b.inputs['Metallic'],M);b.inputs['Specular IOR Level'].default_value=spec
    if coat:b.inputs['Coat Weight'].default_value=coat;b.inputs['Coat Roughness'].default_value=.12

    vz=s.n('TexVoronoi',feature='SMOOTH_F1');s.put(vz.inputs['Vector'],O);vz.inputs['Scale'].default_value=grain[0];gn=s.add(s.mul(vz.outputs[0],.7),s.mul(s.noise(O,grain[0]*.6,2,.5),.6))
    h=s.add(s.mul(gn,s.op('SUBTRACT',1.,s.mul(s.op('MAXIMUM',oi,ed),.72)),grain[1]),s.mul(S_,-.10),s.mul(df,fine,.12),s.mul(g,mid,.10));bp=s.n('Bump');bp.inputs['Strength'].default_value=1.;bp.inputs['Distance'].default_value=.0002;s.put(bp.inputs['Height'],h);s.put(b.inputs['Normal'],bp.outputs[0]);s.b=b;return s
def materials():
    M={}
    def add(n,*a,**k):s=surf(n,*a,**k);M[n]=s.m;return s
    def prt(s,t,c,r,q):
        g=s.n('SeparateXYZ');s.put(g.inputs[0],t.outputs['Object']);v=s.n('CombineXYZ');s.put(v.inputs[0],s.add(s.mul(g.outputs[0],-1/.175),.5));s.put(v.inputs[1],s.add(s.mul(g.outputs[2],1/.05),.5));im=s.n('TexImage',image=IM['print'],extension='CLIP');s.put(im.inputs[0],v.outputs[0])
        a=s.mul(im.outputs[0],s.rng(g.outputs[1],.0675,.0685),s.rng(s.add(q['mid'],s.mul(q['big'],.6)),.60,.86,.95,.12),s.rng(q['sc'],.3,.6,1,.2));return s.mix(a,c,(.46,.45,.40)),s.lerp(a,r,.6)
    add('黑塑料',(.017,.017,.019),.50,worn=((.075,.073,.07),.24,0),edge=(.42,1.0),edge_amt=.75,grain=(2300,.16),oil=.75,oil_r=.24,cb=prt,grime=(.085,.070,.052),dust=.55,scr=.5)
    add('压铸铝',(.030,.031,.034),.52,worn=((.55,.54,.52),.34,1),edge=(.30,.62),grain=(1500,.30),oil=.35,dust=.85,scr=.9,gr_amt=.7,fade=.4)
    add('键胶',(.030,.030,.032),.62,worn=((.052,.052,.055),.2,0),polish=(.012,.012,.013),grain=(3200,.07),oil=.95,oil_r=.20,grime=(.10,.085,.065),edge=(.6,1.2),edge_amt=.5,dust=.35,scr=.12)
    add('键胶2',(.040,.040,.043),.60,worn=((.07,.07,.072),.2,0),polish=(.014,.014,.015),grain=(3000,.08),oil=1.,oil_r=.19,grime=(.12,.10,.078),edge=(.6,1.2),edge_amt=.5,dust=.2,scr=.15,lint=.3)
    add('旋钮胶',(.016,.016,.017),.56,worn=((.035,.035,.036),.22,0),polish=(.011,.011,.012),grain=(2600,.08),oil=.9,oil_r=.23,grime=(.135,.112,.085),gr_amt=1.,edge=(.55,1.1),edge_amt=.55,dust=.5,scr=.15)
    add('胶木',(.014,.014,.015),.46,worn=((.10,.097,.092),.42,0),grain=(1900,.18),oil=.5,dust=.9,scr=.7)
    add('胶',(.013,.013,.0135),.50,worn=((.045,.044,.043),.4,0),grain=(2400,.07),oil=.85,oil_r=.27,grime=(.115,.095,.072),gr_amt=1.,edge=(.6,1.2),edge_amt=.4,dust=.5,scr=.1)
    add('镀镍',(.50,.48,.44),.24,1.,worn=((.42,.33,.19),.32,1),edge=(.45,.95),edge_amt=.7,grain=(900,.03),oil=.8,oil_r=.36,grime=(.030,.022,.014),gr_amt=1.,dust=.4,scr=.6,fade=.15)
    add('镀锌钢',(.40,.40,.38),.40,1.,worn=((.20,.10,.05),.7,.3),edge=(.45,.9),grain=(1200,.08),oil=.4,grime=(.09,.045,.02),dust=.7,scr=.6)
    add('发黑螺丝',(.035,.034,.034),.36,.85,worn=((.48,.46,.43),.28,1),edge=(.28,.66),grain=(1500,.08),oil=.4,grime=(.075,.045,.025),gr_amt=1.,dust=.4,scr=.6)
    add('旧钢板',(.052,.052,.052),.44,.3,worn=((.46,.44,.41),.34,1),edge=(.34,.72),grain=(1500,.16),oil=.45,grime=(.10,.052,.024),dust=.75,scr=1.)
    add('白漆',(.52,.50,.44),.5,worn=((.10,.10,.095),.4,0),edge=(.7,1.3),grain=(1500,.05),oil=.5,dust=.2,scr=.3)
    add('铝牌',(.50,.49,.47),.30,1.,worn=((.62,.61,.59),.25,1),grain=(900,.02),oil=.9,oil_r=.42,grime=(.03,.024,.017),dust=.2,scr=1.2,lint=.2)
    add('铜网',(.055,.045,.032),.45,.8,worn=((.40,.28,.13),.3,1),edge=(.62,1.0),edge_amt=.6,grain=(1500,.05),oil=.2,grime=(.09,.075,.055),gr_amt=1.,dust=.9,scr=0.)
    def plast(s,t,c,r,q):
        g=s.n('SeparateXYZ');s.put(g.inputs[0],t.outputs['Object']);h=s.op('MULTIPLY',s.mul(s.rng(g.outputs[2],.010,-.022),s.rng(q['big'],.28,.62,.45,1.)),.85,clamp=True);return s.mix(s.mul(h,.4),c,(.011,.011,.012)),s.lerp(h,r,.23)
    add('话筒塑料',(.019,.019,.021),.50,worn=((.075,.073,.07),.24,0),edge=(.42,1.),edge_amt=.75,grain=(2100,.17),oil=.95,oil_r=.23,cb=plast,grime=(.115,.094,.07),gr_amt=.95,dust=.32,scr=.55,lint=.4)
    def ink(im,w,h,col,front):
        def f(s,t,c,r,q):
            g=s.n('SeparateXYZ');s.put(g.inputs[0],t.outputs['Object']);v=s.n('CombineXYZ');s.put(v.inputs[0],s.add(s.mul(g.outputs[0],front/w),.5));s.put(v.inputs[1],s.add(s.mul(g.outputs[2],1/h),.5));i=s.n('TexImage',image=IM[im],extension='CLIP');s.put(i.inputs[0],v.outputs[0]);a=s.mul(i.outputs[0],s.rng(q['mid'],.3,.62,.95,.45))
            e=s.op('MAXIMUM',s.rng(s.op('ABSOLUTE',g.outputs[0]),w*.36,w*.5),s.rng(s.op('ABSOLUTE',g.outputs[2]),h*.28,h*.47));c=s.mix(s.mul(e,s.rng(q['mid'],.25,.65),.75),c,(.20,.115,.045));return s.mix(a,c,col),r
        return f
    s=add('标签带',(.56,.44,.225),.42,worn=((.42,.30,.13),.5,0),edge=(.9,1.6),grain=(1100,.10),oil=.8,oil_r=.30,grime=(.10,.07,.04),dust=.3,scr=.5,cb=ink('ink',.0262,.010,(.045,.034,.05),-1),fade=.3);s.b.inputs['Subsurface Weight'].default_value=.15;s.b.inputs['Subsurface Radius'].default_value=(.6,.4,.2);s.b.inputs['Subsurface Scale'].default_value=.0005
    add('旧纸标',(.50,.44,.31),.62,worn=((.30,.24,.15),.7,0),grain=(1300,.08),oil=.9,oil_r=.4,grime=(.08,.06,.04),dust=.3,scr=.8,cb=ink('label',.0302,.0202,(.05,.045,.04),1))
    s=add('卷线胶',(.0125,.0125,.0135),.36,worn=((.042,.041,.040),.3,0),edge=(.55,1.15),edge_amt=.6,grain=(1700,.045),oil=1.,oil_r=.19,grime=(.105,.09,.07),gr_amt=.85,dust=.55,scr=.35,uv=True,lint=.9,fade=.8,spec=.55)
    add('碎屑',(.30,.235,.16),.85,grain=(2500,.2),oil=.1,dust=.6,scr=0.,fade=.9,uv=True)

    s=NT('屏_液晶');t=s.n('TexCoord');i=s.n('TexImage',image=IM['lcd'],extension='EXTEND');s.put(i.inputs[0],t.outputs['UV']);sp=s.n('SeparateColor');s.put(sp.inputs[0],i.outputs[0]);j=s.n('TexImage',image=IM['lcd'],extension='EXTEND');s.put(j.inputs[0],s.vec(t.outputs['UV'],(1,1,1),(-.006,.028,0)));s2=s.n('SeparateColor');s.put(s2.inputs[0],j.outputs[0])
    x=s.n('SeparateXYZ');s.put(x.inputs[0],t.outputs['UV']);gx=s.op('ABSOLUTE',s.op('SUBTRACT',x.outputs[0],.5));bl=s.add(.52,s.mul(s.rng(gx,.10,.52),.62),s.mul(s.rng(x.outputs[1],.0,.5,1.,0.),.16),s.mul(s.op('SUBTRACT',s.noise(t.outputs['UV'],5,3),.5),.22))
    k=s.mul(bl,s.op('SUBTRACT',1.,s.mul(s2.outputs[2],.42)),s.op('SUBTRACT',1.,s.mul(sp.outputs[1],.075)),s.op('SUBTRACT',1.,s.mul(sp.outputs[0],.955)))
    e=s.n('Emission');s.put(e.inputs[0],s.mix(s.rng(bl,.5,1.2),(.20,.62,.075),(.40,1.,.16)));v=s.n('Value');v.name='亮度';v.outputs[0].default_value=1.;s.put(e.inputs[1],s.mul(k,v.outputs[0]));d=s.n('BsdfPrincipled');d.inputs['Base Color'].default_value=(.10,.13,.07,1);d.inputs['Roughness'].default_value=.35;a=s.n('AddShader');s.put(a.inputs[0],e.outputs[0]);s.put(a.inputs[1],d.outputs[0]);s.put(s.out.inputs[0],a.outputs[0]);M['屏_液晶']=s.m

    s=NT('屏窗');t=s.n('TexCoord');O=t.outputs['Object'];x=s.n('SeparateXYZ');s.put(x.inputs[0],O);hole=s.mul(s.rng(s.op('ABSOLUTE',x.outputs[0]),.0337,.0341,1,0),s.rng(s.op('ABSOLUTE',s.add(x.outputs[2],.0006)),.0088,.0092,1,0))
    fp=s.op('MAXIMUM',s.mul(s.tex('fp',O,.13,1.3).outputs[0],s.rng(s.noise(O,40,3),.42,.62)),s.tex('fpr',O,.12,.3).outputs[0]);sc=s.op('MAXIMUM',s.tex('scr',O,.055,.5).outputs[0],s.mul(s.tex('scl',O,.045,1.9).outputs[0],.6));du=s.mul(s.tex('lint',O,.07,.2).outputs[0],.7);at=s.n('Attribute',attribute_name='m');sp=s.n('SeparateColor');s.put(sp.inputs[0],at.outputs['Color'])
    ro=s.add(.06,s.mul(fp,.24),s.mul(sc,.2));bp=s.n('Bump');bp.inputs['Strength'].default_value=.5;bp.inputs['Distance'].default_value=.00006;s.put(bp.inputs['Height'],s.add(s.mul(sc,-1.),s.mul(s.noise(O,60,2),.8)))
    k=s.n('BsdfPrincipled');s.put(k.inputs['Base Color'],s.mix(s.op('MULTIPLY',s.add(s.mul(sc,.35),s.mul(du,.4),s.mul(fp,.05),s.mul(sp.outputs[0],.2)),1.,clamp=True),(.004,.004,.0045),(.22,.21,.19)));s.put(k.inputs['Roughness'],ro);s.put(k.inputs['Normal'],bp.outputs[0])
    tr=s.n('BsdfTransparent');tr.inputs[0].default_value=(.80,.84,.80,1);gl=s.n('BsdfGlossy');gl.inputs[0].default_value=(1,1,1,1);s.put(gl.inputs['Roughness'],ro);s.put(gl.inputs['Normal'],bp.outputs[0]);fr=s.n('Fresnel');fr.inputs[0].default_value=1.49;s.put(fr.inputs['Normal'],bp.outputs[0]);m1=s.n('MixShader');s.put(m1.inputs[0],fr.outputs[0]);s.put(m1.inputs[1],tr.outputs[0]);s.put(m1.inputs[2],gl.outputs[0])
    dd=s.n('BsdfDiffuse');dd.inputs[0].default_value=(.32,.30,.27,1);m0=s.n('MixShader');s.put(m0.inputs[0],s.op('MULTIPLY',s.add(s.mul(sc,.28),s.mul(du,.34),s.mul(fp,.07)),1.,clamp=True));s.put(m0.inputs[1],m1.outputs[0]);s.put(m0.inputs[2],dd.outputs[0]);m2=s.n('MixShader');s.put(m2.inputs[0],hole);s.put(m2.inputs[1],k.outputs[0]);s.put(m2.inputs[2],m0.outputs[0]);s.put(s.out.inputs[0],m2.outputs[0]);M['屏窗']=s.m

    for n,col,e in(('灯罩暗',(.10,.006,.004),0.),('灯罩亮',(.45,.02,.01),14.),('话筒灯',(.13,.007,.005),0.)):
        s=NT(n);b=s.n('BsdfPrincipled');lw=s.n('LayerWeight');lw.inputs[0].default_value=.45;core=s.op('POWER',s.op('SUBTRACT',1.,lw.outputs[1]),1.8);b.inputs['Base Color'].default_value=(*col,1);b.inputs['Roughness'].default_value=.16;b.inputs['Coat Weight'].default_value=.6;s.put(b.inputs['Emission Color'],s.mix(core,(.10,.0012,.0006),(.55,.05,.018)));b.inputs['Emission Strength'].default_value=e;s.put(s.out.inputs[0],b.outputs[0]);M[n]=s.m
    M['黑洞']=None;s=NT('黑洞');b=s.n('BsdfPrincipled');b.inputs['Base Color'].default_value=(.004,.004,.004,1);b.inputs['Roughness'].default_value=.95;s.put(s.out.inputs[0],b.outputs[0]);M['黑洞']=s.m
    return M
def author(out):
    S=bpy.context.scene
    for o in list(D.objects):D.objects.remove(o)
    draw_textures();M=materials();R,K,H=make(M)

    me=D.meshes.new('液晶');x,z,y=.0345,.0095,.0628;cx,cz=.012,.0056;me.from_pydata([(cx+x,y,cz-z),(cx-x,y,cz-z),(cx-x,y,cz+z),(cx+x,y,cz+z)],[],[(0,1,2,3)]);uv=me.uv_layers.new(name='UVMap')
    for l,c in zip(uv.data,((0,0),(1,0),(1,1),(0,1))):l.uv=c
    me.materials.append(M['屏_液晶']);o=D.objects.new('液晶',me);S.collection.objects.link(o);o.parent=R
    me=D.meshes.new('喇叭膜');x,z=.0206,.0202;me.from_pydata([(x,.0052,.0142-z),(-x,.0052,.0142-z),(-x,.0052,.0142+z),(x,.0052,.0142+z)],[],[(0,1,2,3)]);me.materials.append(M['黑洞']);o=D.objects.new('喇叭膜',me);S.collection.objects.link(o);o.parent=K
    c=D.collections.new('RADIO');keep=[D.materials['卷线胶'],D.materials['碎屑']]
    for m in keep:m.use_fake_user=True
    for o in list(D.objects):
        c.objects.link(o);o.data and setattr(o.data,'name','RD_'+o.name)
    for m in M.values():m.name='RD_'+m.name
    D.libraries.write(out+'.tmp.blend',{c,*keep},path_remap='NONE',compress=True);os.replace(out+'.tmp.blend',out);[print('IMG',k,round(v.packed_file.size/1e6,2)) for k,v in IM.items()];print('写出',out,round(os.path.getsize(out)/1e6,1),'MB 面',sum(len(o.data.polygons) for o in c.objects if o.data))
if os.environ.get('OUT'):author(os.path.abspath(os.environ['OUT']))
elif os.environ.get('DUMP'):
    class A(dict):
        def __missing__(s,k):s[k]=D.materials.new(k);return s[k]
    make(A())
