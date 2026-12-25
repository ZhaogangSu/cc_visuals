#!/usr/bin/env python3
"""render script"""
import sys,os,math,random,bisect
try:
    import bpy,bmesh,numpy as np
    from mathutils import Vector,Matrix,Euler,noise
    from mathutils.geometry import delaunay_2d_cdt
except ImportError:bpy=None
HERE=os.path.dirname(os.path.abspath(__file__))
R0,CX,CZ=1.9,-1.013,.501
BELT=1.034;TH0=math.asin((BELT-CZ)/R0);TH_OPEN=.272;SLANT=.056
def G(z):return math.sqrt(R0*R0-(z-CZ)**2)+CX
def curve1(P):
    """render script"""
    xs=[p[0] for p in P];ys=[p[1] for p in P];n=len(P);d=[(ys[i+1]-ys[i])/(xs[i+1]-xs[i]) for i in range(n-1)];m=[d[0]]+[0 if d[i-1]*d[i]<=0 else 2*d[i-1]*d[i]/(d[i-1]+d[i]) for i in range(1,n-1)]+[d[-1]]
    def f(x):
        if x<=xs[0]:return ys[0]+(x-xs[0])*m[0]
        if x>=xs[-1]:return ys[-1]+(x-xs[-1])*m[-1]
        i=bisect.bisect_right(xs,x)-1;h=xs[i+1]-xs[i];u=(x-xs[i])/h
        return ys[i]*(2*u**3-3*u*u+1)+m[i]*h*(u**3-2*u*u+u)+ys[i+1]*(3*u*u-2*u**3)+m[i+1]*h*(u**3-u*u)
    return f

def _o(n):
    """render script"""
    L=sorted(o.name for o in bpy.data.objects if o.name==n or o.name.startswith(n+'.'));return bpy.data.objects[L[-1]]
def _curves(idb):
    a=idb.animation_data and idb.animation_data.action
    return [c for l in a.layers for s in l.strips for b in s.channelbags for c in b.fcurves] if a else []
def _lin(idb):
    for c in _curves(idb):
        for k in c.keyframe_points:k.interpolation='LINEAR'
def setin(md,name,val,frame=None):
    s=next(i for i in md.node_group.interface.items_tree if i.item_type=='SOCKET' and i.in_out=='INPUT' and i.name==name)
    try:md[s.identifier]=val
    except Exception:setattr(getattr(md.properties.inputs,s.identifier),'value',val)
def window(pts,shake=1.0):
    """render script"""
    g,ctl,seal,row=_o('taxi_window'),_o('taxi_wipe'),_o('taxi_belt_seal'),_o('taxi_belt_water');pts=sorted(pts);a,b=pts[0][0],pts[-1][0]
    def op(f):
        if f<=a:return pts[0][1]
        for (f0,v0),(f1,v1) in zip(pts,pts[1:]):
            if f0<=f<=f1:
                n=max(1,f1-f0);u=(f-f0)/n;r=min(.25,3/n) if v1>v0 else min(.32,9/n);A=1/(1-r)
                w=A*u*u/(2*r) if u<r else 1-A*(1-u)**2/(2*r) if u>1-r else A*(u-r/2)
                if v1<v0:w+=.0035*shake*math.sin(f*.9)*min(1,8*u*(1-u))
                return v0+(v1-v0)*w
        return pts[-1][1]
    top=op(a);prev=top
    for f in range(int(a)-1,int(b)+13):
        v=op(f)
        for (f0,v0),(f1,v1) in zip(pts,pts[1:]):
            if f>f1 and v1>v0 and f<=f1+12:q=(f-f1)/30;v+=-.010*shake*(v1-v0)*math.exp(-11*q)*math.sin(q*60)*min(1,16/max(1,f1-f0))
        v=max(0,min(1.01,v));top=max(top,v);th=v*TH_OPEN
        g.rotation_euler=(0,th,0);g.location=(CX,-SLANT*v,CZ);ctl.location=(0,0,R0*math.sin(TH0+top*TH_OPEN)-(.012 if top<=0 else 0));g.keyframe_insert('rotation_euler',index=1,frame=f);g.keyframe_insert('location',index=1,frame=f);ctl.keyframe_insert('location',index=2,frame=f)
        k=seal.data.shape_keys.key_blocks['drag'];k.value=max(-1,min(1,(v-prev)*30));k.keyframe_insert('value',frame=f);k=row.data.shape_keys.key_blocks['dry'];k.value=1-min(1,top/.12)*(.45+.55*min(1,v/.3));k.keyframe_insert('value',frame=f);prev=v
    for i in(g,ctl,seal.data.shape_keys,row.data.shape_keys):_lin(i)
def breath(start,dur=48,strength=1.0,loc=None,rot=None,voxel=.009,fps=30):
    """render script"""
    s=_o('taxi_breath');o=s if not s.get('used') else s.copy()
    if o is not s:o.data=s.data;[c.objects.link(o) for c in s.users_collection]
    o['used']=1;s['used']=1;md=o.modifiers['breath'];m=bpy.data.materials['TX_breath_vapor'].copy()
    for k,v in(('Start',float(start)),('Duration',float(dur)),('Strength',float(strength)),('FPS',float(fps)),('Voxel',voxel),('Material',m)):setin(md,k,v)
    if loc:o.location=loc
    if rot:o.rotation_euler=rot
    cy=bpy.context.scene.cycles;cy.volume_bounces=max(3,cy.volume_bounces)
    w=m.node_tree.nodes['NOISE'].inputs['W']
    for f,v in((start,0.),(start+dur,dur/fps*2.2),(start+dur+75,dur/fps*2.2+.9)):w.default_value=v;w.keyframe_insert('default_value',frame=f)
    _lin(m.node_tree)
    for f,h in((start-1,True),(start,False),(start+dur+78,True)):o.hide_render=h;o.keyframe_insert('hide_render',frame=f)
    for c in _curves(o):
        for k in c.keyframe_points:k.interpolation='CONSTANT'
    return o
HI,LO=9000.,5200.
def _em(n,pts):
    m=bpy.data.materials[n];i=next(x for x in m.node_tree.nodes if x.type=='BSDF_PRINCIPLED').inputs['Emission Strength']
    for f,v in pts:i.default_value=v;i.keyframe_insert('default_value',frame=f)
    _lin(m.node_tree)
def headlight(pts,k=1.0,spot=False,parent=None,energy=430):
    """render script"""
    q={'灭':0.,'近':1.,'远':2.};P=[(f,q.get(v,v)) for f,v in pts];S=[]
    for i,(f,v) in enumerate(P):
        if i:S.append((f-1,P[i-1][1]))
        S+=[(f+(2 if i else 0),v)]
    lo=lambda v:min(1.,v)*(1 if v<=1 else .85);hi=lambda v:max(0.,v-1);_em('TX_emit_low_beam',[(f,LO*k*lo(v)) for f,v in S]);_em('TX_emit_high_beam',[(f,HI*k*hi(v)) for f,v in S])
    if spot:
        d=bpy.data.lights.new('taxi_headlight_beam','SPOT');d.color=(1,.87,.66);d.spot_size=math.radians(62);d.spot_blend=.75;d.shadow_soft_size=.05;o=bpy.data.objects.new(d.name,d);bpy.context.scene.collection.objects.link(o);o.parent=parent or _o('taxi_window').parent;o.location=(.59,-2.62,.705)
        for f,v in S:o.rotation_euler=Vector((.02,-1,-.075 if v<=1 else -.012)).to_track_quat('-Z','Y').to_euler();o.keyframe_insert('rotation_euler',frame=f);d.energy=energy*k*(.55*lo(v)+1.3*hi(v));d.keyframe_insert('energy',frame=f)
        _lin(o);_lin(d);return o
def turn(pts,k=260.):_em('TX_emit_turn',[(f,v*k) for f,v in pts])
def sway(kicks,end=None,fps=30):
    """render script"""
    f0=int(min(k[0] for k in kicks))-1;end=int(end or max(k[0] for k in kicks)+fps*5)
    for n,w,z,ph in(('taxi_pine',9.4,.9,0.),('taxi_beads',8.1,.75,.7)):
        o=_o(n);R=o.get('rest',[0,0,0])
        for f in range(f0,end+1):
            px=py=pz=0
            for t0,a,b in kicks:
                t=(f-t0)/fps
                if t>0:d=math.exp(-z*t);px+=a*.55*d*math.sin(w*t);py+=b*.5*d*math.sin(w*1.06*t+ph*min(1,t*4));pz+=1.3*(abs(a)+abs(b))*math.exp(-.7*t)*math.sin(3.7*t+ph)*min(1,t*3)
            yaw=R[2]+pz;q=Euler((max(-1.,min(1.,px)),max(-.8,min(.8,py)),0)).to_quaternion()@Euler((0,0,yaw)).to_quaternion();o.rotation_euler=q.to_euler('XYZ',o.rotation_euler);o.keyframe_insert('rotation_euler',frame=f)
        _lin(o)
SEG={'0':'012345','1':'12','2':'01643','3':'01623','4':'5612','5':'05623','6':'054326','7':'012','8':'0123456','9':'0123565',' ':'','-':'6'}
def meter(t):
    """render script"""
    p=_o('taxi_meter_digits').data.polygons;t=str(t).rjust(4)[-4:]
    for d in range(4):
        for s in range(8):p[d*8+s].material_index=0 if (s==7 and d==1) or (s<7 and str(s) in SEG.get(t[d],'')) else 1
def remove_old(body,lamps=None):
    """render script"""
    body.data=body.data.copy();bm=bmesh.new();bm.from_mesh(body.data)
    def cut(co,no):bmesh.ops.bisect_plane(bm,geom=bm.verts[:]+bm.edges[:]+bm.faces[:],plane_co=co,plane_no=no,dist=1e-5)
    for co,no in(((.33,0,0),(1,0,0)),((0,-1.319,0),(0,1,0)),((0,.929,0),(0,1,0)),((0,0,.573),(0,0,1)),((0,0,.303),(0,0,1)),((0,0,.849),(0,0,1)),((0,-2.045,0),(0,1,0)),((.30,-2.05,0),(math.cos(math.radians(5)),math.sin(math.radians(5)),0))):cut(co,no)
    kill=[]
    for f in bm.faces:
        c=f.calc_center_median()
        if c.x>.33 and -1.319<c.y<.929 and c.z>.573:kill.append(f)
        elif f.material_index in(0,2,3) and -.72<c.x<=.33 and -1.0<c.y<.30 and .40<c.z<1.47:kill.append(f)
        elif .303<c.z<.849 and c.y<-2.045 and (c.x-.30)*math.cos(math.radians(5))+(c.y+2.05)*math.sin(math.radians(5))>0:kill.append(f)
    bmesh.ops.delete(bm,geom=kill,context='FACES');bm.to_mesh(body.data);bm.free()
    if lamps:
        lamps.data=lamps.data.copy();bm=bmesh.new();bm.from_mesh(lamps.data);bmesh.ops.delete(bm,geom=[f for f in bm.faces if f.calc_center_median().x>.2 and f.calc_center_median().y<0],context='FACES');bm.to_mesh(lamps.data);bm.free()

def make_textures(D):
    """render script"""
    import numpy as np,random,subprocess,zipfile,glob
    from PIL import Image,ImageDraw,ImageFont,ImageFilter
    from scipy import ndimage as nd
    os.makedirs(D,exist_ok=True);rs=random.Random(804);rg=np.random.default_rng(804)
    def acg(a,k):
        p=f'{D}/acg/{a}/{a}_1K-JPG_{k}.jpg'
        if not os.path.exists(p):
            os.makedirs(f'{D}/acg/{a}',exist_ok=True);z=f'{D}/acg/{a}.zip';subprocess.run(['curl','-sL','--retry','3','-o',z,f'https://ambientcg.com/get?file={a}_1K-JPG.zip'],check=True);zipfile.ZipFile(z).extractall(f'{D}/acg/{a}')
        return np.asarray(Image.open(p).convert('L'),'f4')/255
    def rsz(a,w,h):return np.asarray(Image.fromarray((np.clip(a,0,1)*255).astype('u1')).resize((w,h),Image.LANCZOS),'f4')/255
    def tile(a,w,h,sc,ox=0,oy=0):
        t=rsz(a,int(a.shape[1]*sc),int(a.shape[0]*sc));t=np.roll(t,(oy,ox),(0,1));return np.tile(t,(h//t.shape[0]+1,w//t.shape[1]+1))[:h,:w]
    def fbm(w,h,s0,oct=6,ro=.55,st=(1,1),seed=0):
        """render script"""
        g=np.random.default_rng(seed);o=np.zeros((h,w),'f4');a=1;t=0
        for i in range(oct):
            sx,sy=max(1.5,s0*st[0]/2**i),max(1.5,s0*st[1]/2**i);n=g.random((int(h/sy)+4,int(w/sx)+4)).astype('f4');z=nd.zoom(n,(h/(n.shape[0]-3),w/(n.shape[1]-3)),order=3 if i<4 else 1)[:h,:w];o+=a*z;t+=a;a*=ro
        o/=t;return np.clip((o-o.mean())/(o.std()*5)+.5,0,1)
    ss=lambda a,b,x:(lambda u:u*u*(3-2*u))(np.clip((x-a)/(b-a),0,1))
    mix=lambda a,b,f:a+(np.asarray(b,'f4')-a)*f[...,None]
    def layer(w,h,fn,blur=0,ssaa=1):
        im=Image.new('L',(w*ssaa,h*ssaa),0);fn(ImageDraw.Draw(im),ssaa)
        if ssaa>1:im=im.resize((w,h),Image.LANCZOS)
        if blur:im=im.filter(ImageFilter.GaussianBlur(blur))
        return np.asarray(im,'f4')/255
    def save(a,n,q=90):
        Image.fromarray((np.clip(a,0,1)*255+.5).astype('u1')).save(f'{D}/{n}.jpg',quality=q,subsampling=0);print('贴图',n,a.shape)
    si3=acg('SurfaceImperfections003','Opacity');si13=acg('SurfaceImperfections013','Opacity');fp=acg('Fingerprints002','Opacity');hand=acg('Fingerprints004','Opacity');smear=acg('Smear001','Roughness');scr=acg('Scratches004','Opacity')
    F=lambda n,s:ImageFont.truetype(n if '/' in n else f'/usr/share/fonts/truetype/liberation/Liberation{n}.ttf',s)

    W,H=4096,928;PX=lambda y:(y+1.35)/2.30*W;PZ=lambda z:(1.06-z)/.52*H;k=W/2.30
    Y=-1.35+(np.arange(W)+.5)/W*2.30;Z=1.06-(np.arange(H)+.5)/H*.52;Y,Z=np.meshgrid(Y,Z)
    big=fbm(W,H,900,5,.5,seed=1);med=fbm(W,H,160,6,.6,seed=2);fine=fbm(W,H,18,4,.65,seed=3)
    col=np.empty((H,W,3),'f4');col[:]=(.905,.622,.052)
    col=mix(col,(.86,.545,.045),ss(.4,.7,big));col=mix(col,(.93,.68,.16),ss(.52,.8,med)*.45)
    col=np.where((Y<-1.032)[...,None],col*np.array([.975,.90,1.25],'f4'),col)
    rough=.16+.10*ss(.4,.7,med)+.10*ss(.35,.75,big);hgt=np.full((H,W),.5,'f4')

    def torn(y0,y1,z0,z1,seed,keep,ink):
        nonlocal col,rough,hgt
        d=np.minimum(np.minimum(Y-y0,y1-Y),np.minimum(Z-z0,z1-Z));n=fbm(W,H,70,6,.62,seed=seed);n2=fbm(W,H,14,4,.6,seed=seed+50)
        box=ss(-.0004,.0006,d);edge=np.exp(-np.abs(d)/.0016)*(d<.004);col=mix(col,(.90,.60,.035),box*.5)
        glue=box*ss(.44,.56,n+.10*n2);col=mix(col,(.33,.29,.22),glue*.62);rough=rough+glue*.38;col=mix(col,(.16,.14,.11),edge*.6*ss(.3,.6,n2))
        kp=ss(0,.012,.5-np.abs((n*.8+n2*.2)-.5)-keep)*box;L=layer(W,H,ink,ssaa=1);c2=mix(np.full((H,W,3),.80,'f4')*np.array([1,.985,.93],'f4'),(.035,.035,.04),L)
        c2=mix(c2,(.45,.38,.28),ss(.5,.8,n2)*.5);col=col+(c2-col)*kp[...,None];rough=rough*(1-kp)+.55*kp;hgt=hgt+kp*.16
        ed=nd.gaussian_filter(kp,1.2)-kp;col=mix(col,(.95,.93,.88),np.clip(ed*3,0,1)*.6)
    def ink1(d,s):
        f=F('SansNarrow-Bold',30) if os.path.exists('/usr/share/fonts/truetype/liberation/LiberationSansNarrow-Bold.ttf') else F('Sans-Bold',26)
        x=PX(-.66)
        for i,t in enumerate(('RATE OF FARE','FIRST UNIT     0.00','EACH UNIT      0.00','WAITING        0.00','NIGHT          0.00')):d.text((x+14,PZ(.905)+8+i*32),t,font=f,fill=255)
        d.rectangle([x+8,PZ(.905)+4,PX(-.44)-8,PZ(.905)+5],fill=255)
    torn(-.66,-.44,.812,.905,11,.40,ink1)
    torn(-.35,-.265,.955,.992,31,.36,lambda d,s:[d.text((PX(-.345),PZ(.99)),'NO CHANGE',font=F('Sans-Bold',24),fill=255),d.text((PX(-.345),PZ(.975)),'OVER 20',font=F('Sans-Bold',28),fill=255)])

    num=layer(W,H,lambda d,s:d.text((PX(-.44),PZ(.80)),'0Q73',font=F('Sans-Bold',250),fill=255));nn=fbm(W,H,40,6,.65,seed=21)
    num=num*(1-ss(.70,.74,nn));col=mix(col,(.028,.027,.026),num);rough=rough*(1-num)+.34*num;hgt+=num*.10

    g=ss(1.0,.60,Z);st=tile(si3,W,H,1.6,200,0);run=fbm(W,H,60,5,.6,(.35,5),seed=5);salt=np.clip(g*(.25+.9*ss(.42,.75,run))+.18*ss(.55,.8,run),0,1)*(.35+1.3*st)*ss(.25,.65,med+.15)
    salt=np.clip(salt,0,1)

    def drips(d,s):
        for i in range(230):
            y=rs.uniform(-1.34,.94);z=rs.choice([1.02,1.0,.985,rs.uniform(.7,1.0)]);l=rs.expovariate(9)+.02;x=PX(y);p=[(x,PZ(z))];q=z
            while q>z-l:q-=.006;x+=rs.gauss(0,.9);p.append((x,PZ(q)))
            w=rs.choice((2,3,3,4,6));v=rs.randrange(90,220);d.line(p,fill=v,width=w);d.ellipse([x-w*.9,PZ(q)-w,x+w*.9,PZ(q)+w*1.3],fill=v)
    dr=layer(W,H,drips,.8);rim=np.clip(nd.gaussian_filter(dr,2.2)*1.5-dr,0,1);salt=np.clip(salt*(1-.75*dr)+rim*.7,0,1)
    col=mix(col,(.70,.68,.63),np.clip(salt*.62,0,1));rough=np.clip(rough+salt*.55,0,1);hgt+=salt*.035

    def mud(d,s):
        for i in range(5200):
            y=-1.35+min(2.3,rs.expovariate(1.5));z=.54+min(.52,rs.expovariate(7.5));r=min(9,.6+rs.expovariate(.95));x,q=PX(y),PZ(z);e=rs.uniform(1,2.6);v=rs.randrange(120,255)
            if y>-1.34:d.ellipse([x-r*e,q-r,x+r,q+r],fill=v)
    md=layer(W,H,mud,.7);md=np.clip(md*(.4+.9*fine),0,1);col=mix(col,(.115,.088,.062),md*.9);rough=np.clip(rough+md*.5,0,1);hgt+=md*.12

    def hair(d,s):
        for i in range(900):
            y,z=rs.uniform(-1.35,.95),rs.uniform(.56,1.03);l=rs.expovariate(16);a=rs.gauss(0,.12)+(1.5 if rs.random()<.06 else 0);d.line([(PX(y),PZ(z)),(PX(y+l*math.cos(a)/2),PZ(z+l*math.sin(a)/2+rs.gauss(0,.002))),(PX(y+l*math.cos(a)),PZ(z+l*math.sin(a)))],fill=rs.randrange(50,190),width=1)
        for i in range(520):
            y,z=rs.gauss(-.03,.055),rs.gauss(.862,.028);l=rs.uniform(.005,.05);a=rs.gauss(.2,.5);d.line([(PX(y),PZ(z)),(PX(y+l*math.cos(a)),PZ(z+l*math.sin(a)))],fill=rs.randrange(70,230),width=rs.choice((1,1,2)))
    ha=layer(W,H,hair,.4);ha=np.clip(ha+.35*tile(scr,W,H,1.0)*ss(.45,.6,med),0,1);col=mix(col,(.96,.80,.42),ha*.5);rough+=ha*.22;hgt-=ha*.06
    def deep(d,s):
        P=[((-.62,.972),(-.30,.957),6),((-.60,.966),(-.36,.955),3),((-1.31,.90),(-1.10,.915),5),((.20,.985),(.60,.972),4),((.02,.80),(.05,.74),5),((-.20,.70),(.05,.715),7)]
        for (a,b),(c,e),w in P:
            n=60
            for i in range(n):
                u=i/n;v=(i+1)/n;f=lambda t:(PX(a+(c-a)*t),PZ(b+(e-b)*t+.0012*math.sin(t*9+w)))
                if rs.random()<.93:d.line([f(u),f(v)],fill=255,width=max(1,int(w*(.35+.65*math.sin(math.pi*u))*rs.uniform(.6,1.1))))
    dp=layer(W,H,deep,.5)
    def chips(d,s):
        E=[(-1.030,1),(-1.034,1),(.103,1),(.128,1)]
        def blob(x,q,r):
            n=rs.randrange(7,13);a0=rs.random()*6;d.polygon([(x+r*rs.uniform(.55,1.15)*math.cos(a0+i*6.283/n),q+r*rs.uniform(.55,1.15)*math.sin(a0+i*6.283/n)) for i in range(n)],fill=255)
        for i in range(210):
            e=rs.choice(E)[0];z=rs.uniform(.56,1.02);blob(PX(e+(z-.57)*(.11 if e<0 else .045)+abs(rs.gauss(0,.0022))*(1 if e in(-1.03,.128) else -1)),PZ(z),min(9,1+rs.expovariate(.45)))
        for i in range(230):blob(PX(-1.35+min(2.2,rs.expovariate(1.4))),PZ(rs.uniform(.56,1.0)),min(8,.8+rs.expovariate(.8)))
        for i in range(34):blob(PX(rs.gauss(-.25,.010)),PZ(rs.gauss(.955,.012)),min(13,2+rs.expovariate(.25)))
        for i in range(60):blob(PX(rs.uniform(-.92,.1)),PZ(1.019+abs(rs.gauss(0,.002))),min(7,1+rs.expovariate(.6)))
    ch=layer(W,H,chips,.45);ch=np.maximum(ch,dp);core=ss(.55,.9,nd.gaussian_filter(ch,3.2));rust=ss(.45,.62,fbm(W,H,26,5,.6,seed=9)+.18*core)*core
    halo=np.clip(nd.gaussian_filter(rust,(9,4))*2.2,0,1);halo=np.maximum(halo,np.clip(nd.gaussian_filter(np.roll(rust,14,0),(16,2.2))*2.4,0,1))*(1-ch)
    col=mix(col,(.42,.17,.04),halo*.55);col=mix(col,(.56,.53,.46),ch);col=mix(col,(.30,.285,.27),core*.8);col=mix(col,(.36,.155,.055),rust);col=mix(col,(.52,.24,.08),rust*ss(.5,.8,fine)*.7)
    rough=rough*(1-ch)+(.52+.35*rust)*ch;hgt=hgt-ch*.22-core*.10+rust*ss(.3,.8,fine)*.20

    wet=ss(.50,.62,fbm(W,H,420,6,.6,(.5,1.6),seed=14)+.10*(run-.5));wet=np.maximum(wet*.9,ss(.3,.7,dr)*.8);rough=rough*(1-wet*.72)+.045*wet;col=col*(1-.20*wet*np.clip(salt+md+.15,0,1))[...,None]
    fg=np.zeros((H,W),'f4');h2=rsz(hand,330,330)
    def put(a,x,y,rot,v):
        b=nd.rotate(a,rot,reshape=True,order=1);h_,w_=b.shape;x=int(x-w_/2);y=int(y-h_/2);X0,Y0=max(0,x),max(0,y);X1,Y1=min(fgt.shape[1],x+w_),min(fgt.shape[0],y+h_)
        if X1>X0 and Y1>Y0:fgt[Y0:Y1,X0:X1]=np.maximum(fgt[Y0:Y1,X0:X1],b[Y0-y:Y1-y,X0-x:X1-x]*v)
    fgt=fg
    for i in range(9):put(h2,PX(rs.gauss(-.06,.09)),PZ(rs.gauss(.97,.03)),rs.uniform(-70,70),rs.uniform(.3,.8))
    s2=rsz(smear,460,300)
    for i in range(12):put(s2,PX(rs.uniform(-.9,.9)),PZ(rs.uniform(.84,1.0)),rs.uniform(-25,25),rs.uniform(.3,.8))
    rough=np.clip(rough+fg*.20*(1-wet)-fg*.0,0.03,1)
    orange=fbm(W,H,9,3,.6,seed=17);hgt+=(orange-.5)*.030*(1-ch)*(1-salt)
    save(np.stack([np.clip(col[...,i],0,1) for i in range(3)],-1),'door_c',88);save(np.stack([rough,hgt,wet],-1),'door_d',88)

    W=H=2048;GX=lambda y:(y+.75)/.96*W;GZ=lambda z:(1.51-z)/.96*H
    Y,Z=np.meshgrid(-.75+(np.arange(W)+.5)/W*.96,1.51-(np.arange(H)+.5)/H*.96)
    b1=fbm(W,H,500,6,.55,seed=41);v1=tile(si3,W,H,1.35);film=(.18+.55*ss(.35,.75,b1))*(.35+1.2*v1)
    edge=ss(.075,.0,Z-1.028)*.6*ss(.3,.6,fbm(W,H,40,5,seed=42))+ss(-.60,-.655,Y)*.45+ss(.05,.12,Y)*.35;film=np.clip(film+edge+.30*tile(si13,W,H,1.0,300,500),0,1)
    def tracks(d,s):
        for i in range(95):
            y=rs.uniform(-.68,.14);z=1.47-rs.expovariate(5);x=GX(y);p=[(x,GZ(z))];q=z;l=rs.expovariate(4)+.03;dx=0
            while q>max(.9,z-l):q-=.004;dx=dx*.8+rs.gauss(0,.8);x+=dx;p.append((x,GZ(q)))
            v=rs.randrange(120,255);d.line(p,fill=v,width=rs.choice((2,3,4,5,7)),joint='curve');r=rs.uniform(2,5);d.ellipse([x-r,GZ(q)-r,x+r,GZ(q)+r*1.5],fill=v)
    tr=layer(W,H,tracks,.7);rim=np.clip(nd.gaussian_filter(tr,2.5)*1.6-tr,0,1);film=np.clip(film*(1-.85*tr)+rim*.55,0,1)
    fgt=np.zeros((H,W),'f4');h3=rsz(hand,430,430);h3=nd.gaussian_filter(h3,.8)
    put(h3,GX(-.16),GZ(1.235),14,.95);put(h3,GX(-.03),GZ(1.12),-38,.6);put(h3,GX(-.46),GZ(1.11),25,.5)
    tips=fp
    for i in range(46):
        a,b=rs.randrange(0,900),rs.randrange(0,900);c=tips[a:a+110,b:b+110];yy,xx=np.mgrid[-1:1:110j,-1:1:110j]
        c=c*ss(1,.6,np.hypot(xx*1.35,yy)) if c.shape==(110,110) else c*0
        put(rsz(c,46,46),GX(rs.gauss(-.22,.22)),GZ(1.05+abs(rs.gauss(0,.11)) if i%3 else 1.45-abs(rs.gauss(0,.03))),rs.uniform(-40,40),1)
    fgt=np.maximum(fgt,.55*fgt)
    s3=rsz(smear,760,430)
    keep=fgt.copy();fgt=np.zeros((H,W),'f4');put(s3,GX(-.33),GZ(1.27),-24,.75);put(s3,GX(.0),GZ(1.33),35,.45);put(s3,GX(-.5),GZ(1.10),8,.5);fing=np.maximum(keep,fgt*.8)

    n=fbm(W,H,60,6,.65,seed=47);bx=((Y>.005)&(Y<.075)&(Z>1.05)&(Z<1.135)).astype('f4');res=bx*ss(.42,.5,n);film=np.clip(np.maximum(film,res*.98),0,1)
    save(np.stack([film,fing,tr],-1),'glass',88)

    W,H=1100,1500;im=Image.new('RGB',(W,H),(214,207,188));d=ImageDraw.Draw(im);bk=(38,36,36)
    d.text((W/2,64),'The Harbor Ledger',font=F('Serif-Bold',104),fill=bk,anchor='mm');d.line([(40,132),(W-40,132)],fill=bk,width=3);d.line([(40,166),(W-40,166)],fill=bk,width=2)
    d.text((52,138),'LATE CITY EDITION',font=F('Serif-Bold',20),fill=bk);d.text((W-52,138),'TWO SECTIONS',font=F('Serif-Bold',20),fill=bk,anchor='ra')
    d.text((W/2,230),'SNOW BURIES CITY',font=F('Serif-Bold',112),fill=bk,anchor='mm');d.text((W/2,318),'Plows Fall Behind; More on the Way',font=F('Serif-Italic',46),fill=bk,anchor='mm')
    words='the snow of a city that night was slow and more than one road had to close before the plows came down along the river while the wind held from the north and nobody could say when it would end'.split()
    def colm(x,y0,y1,w):
        y=y0;f=F('Serif-Regular',17)
        while y<y1:
            t='';
            while d.textlength(t+' xxxxx',font=f)<w:t+=(' ' if t else '')+rs.choice(words)
            d.text((x,y),t,font=f,fill=bk);y+=20
    ph=Image.fromarray((np.clip(fbm(500,330,160,6,.6,seed=61)*1.6-.3,0,1)*190+20).astype('u1'));dt=np.asarray(ph);yy,xx=np.mgrid[:330,:500];ph=Image.fromarray(np.where(dt>127+100*np.sin(xx*1.4)*np.sin(yy*1.4),205,40).astype('u1'))
    im.paste(ph.convert('RGB'),(300,370))
    for i in range(4):
        x=44+i*256
        if i in(1,2):colm(x,720,H-40,236)
        else:colm(x,372,H-40,236)
    a=np.asarray(im,'f4')/255;n=fbm(W,H,300,6,.6,seed=62);a=a*(1-.16*ss(.4,.8,n))[...,None];st=np.exp(-((np.hypot(np.mgrid[:H,:W][1]-760,np.mgrid[:H,:W][0]-980)-118)/7)**2)*ss(.3,.6,fbm(W,H,90,4,seed=63));a=mix(a,(.36,.22,.10),st*.7);save(a,'paper',84)

    W,H=1536,640;im=Image.new('RGB',(W*2,H*2),(236,233,224));d=ImageDraw.Draw(im);b=(28,62,128)
    d.rectangle([0,1040,2*W,1280],fill=b);d.rectangle([0,60,2*W,100],fill=b)
    for i in range(24):
        x=i*2*W/24
        for r,c in((58,(236,233,224)),(40,b),(22,(236,233,224))):d.ellipse([x+64-r,1130-r,x+64+r,1130+r],fill=c)
        d.pieslice([x-10,140,x+118,268],180,360,fill=b)
    for x in(W/2,W*1.5):
        d.text((x,430),'HOT',font=F('Serif-Bold',190),fill=b,anchor='mm');d.text((x,600),'COFFEE',font=F('Serif-Bold',150),fill=b,anchor='mm');d.text((x,760),'open all night',font=F('Serif-Italic',84),fill=b,anchor='mm')
    a=np.asarray(im.resize((W,H),Image.LANCZOS),'f4')/255;n=fbm(W,H,220,6,.6,seed=71);a=a*(1-.10*ss(.45,.8,n))[...,None]
    def cf(d,s):
        for i in range(5):
            x=rs.randrange(W);y=6;w=rs.choice((5,8,11));p=[]
            for j in range(rs.randrange(10,60)):p.append((x,y));y+=8;x+=rs.gauss(0,1.2)
            d.line(p,fill=255,width=w)
    c=layer(W,H,cf,1.2);a=mix(a,(.33,.18,.075),np.clip(c*.35+np.clip(nd.gaussian_filter(c,3)-c,0,1)*1.4,0,1));save(a,'cup',88)

    n=1024;save(np.stack([rsz(scr,n,n),rsz(fp,n,n),rsz(si3,n,n)],-1),'worn',86)

    W,H=512,768;n=fbm(W,H,120,6,.62,seed=81);f=fbm(W,H,5,2,.6,seed=82);a=np.empty((H,W,3),'f4');a[:]=(.035,.26,.10);a=mix(a,(.10,.36,.14),ss(.4,.75,n));a=mix(a,(.30,.42,.28),ss(.62,.9,n)*.6);a*=(.82+.36*f)[...,None]
    t=layer(W,H,lambda d,s:[d.text((256,470),'PINE',font=F('Sans-Bold',110),fill=255,anchor='mm'),d.text((256,560),'fresh as ever',font=F('Serif-Italic',44),fill=255,anchor='mm')],.6)*(1-ss(.48,.60,n));a=mix(a,(.80,.80,.70),t*.85);save(a,'pine',88)

O=bpy.data.objects if bpy else None;V3=lambda *a:Vector(a)
_sb=curve1([(.30,.848),(.40,.881),(.50,.902),(.60,.9125),(.68,.9155),(.75,.9145),(.80,.9115),(.85,.9055),(.90,.8955),(.945,.8815),(.975,.8680),(1.0,.8520),(1.022,.8330),(1.05,.8050)])
DENT=[(-.245,.955,.030,.0032),(-.05,.74,.085,.0060),(-.62,.84,.055,.0028),(.42,.90,.070,.0045),(-.20,.905,.018,.0012)]
def Sb(y,z,dent=True):
    """render script"""
    x=_sb(z)-.006*((y+.3)/.8)**2-(.10*(-1.2-y)**1.6 if y<-1.2 else 0)
    if dent:
        for a,b,r,d in DENT:
            q=((y-a)**2*.8+(z-b)**2)/(r*r)
            if q<9:x-=d*(math.exp(-q)-.18*math.exp(-(math.sqrt(q)-1.7)**2*4))
        x+=.00035*noise.noise((y*7,z*9,1.))
    return x
def srgb(c):return tuple((x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4) for x in c)
def obj(n,V,P,mats=(),smooth=True,uv=None,mi=None,parent=None,origin=None):
    if origin is not None:V=[Vector(v)-Vector(origin) for v in V]
    me=bpy.data.meshes.new(n);me.from_pydata([tuple(v) for v in V],[],P);me.update();o=O.new(n,me);COL.objects.link(o)
    for m in(mats if isinstance(mats,(list,tuple)) else [mats]):me.materials.append(m)
    if mi:me.polygons.foreach_set('material_index',mi)
    if uv:
        l=me.uv_layers.new(name='UV');q=np.empty(len(me.loops),'i4');me.loops.foreach_get('vertex_index',q);l.data.foreach_set('uv',np.asarray(uv,'f4')[q].ravel())
    if smooth:me.polygons.foreach_set('use_smooth',[True]*len(P))
    if origin is not None:o.location=origin
    if parent:o.parent=parent
    return o
def merge(L):
    """render script"""
    V=[];P=[];M=[]
    for v,p,m in L:n=len(V);V+=list(v);P+=[tuple(i+n for i in f) for f in p];M+=[m]*len(p)
    return V,P,M
def resample(P,h,closed=False):
    P=[Vector(p) for p in P];P=P+[P[0]] if closed else P;L=[0]
    for a,b in zip(P,P[1:]):L.append(L[-1]+(b-a).length)
    n=max(2,round(L[-1]/h));out=[];j=0
    for i in range(n if closed else n+1):
        s=L[-1]*i/n
        while j<len(P)-2 and L[j+1]<s:j+=1
        out.append(P[j].lerp(P[j+1],(s-L[j])/max(1e-9,L[j+1]-L[j])))
    return out
def rounded(P,r,h=.004,closed=True):
    P=[Vector(p) for p in P];n=len(P);out=[]
    for i,p in enumerate(P):
        q=r[i] if isinstance(r,(list,tuple)) else r
        if q<=0 or(not closed and i in(0,n-1)):out.append(p);continue
        a,b=(P[i-1]-p),(P[(i+1)%n]-p);t=min(q,a.length*.49,b.length*.49);A=p+a.normalized()*t;B=p+b.normalized()*t
        out+=[A*(1-u)**2+p*2*u*(1-u)+B*u*u for u in(k/8 for k in range(9))]
    return resample(out,h,closed)
def area(P):return sum(P[i-1].x*P[i].y-P[i].x*P[i-1].y for i in range(len(P)))/2
def offset(P,d,closed=True):
    """render script"""
    n=len(P);s=1 if not closed or area(P)>0 else -1;o=[]
    for i in range(n):
        a=P[i-1] if closed or i else P[0];b=P[(i+1)%n] if closed or i<n-1 else P[-1];t=(b-a).normalized();o.append(P[i]+Vector((t.y,-t.x))*d*s)
    return o
def inside(X,Y,P):
    c=np.zeros(X.shape,bool)
    for i in range(len(P)):
        a,b=P[i-1],P[i]
        if a.y!=b.y:c^=((a.y>Y)!=(b.y>Y))&(X<(b.x-a.x)*(Y-a.y)/(b.y-a.y)+a.x)
    return c
def panel(out,F,h=.007,holes=(),hem=.0025,flange=.014,uvf=None):
    """render script"""
    loops=[out if area(out)>0 else out[::-1]]+[q if area(q)>0 else q[::-1] for q in holes]
    ins=[offset(q,-hem if k==0 else hem) for k,q in enumerate(loops)]
    x0,x1=min(p.x for p in out),max(p.x for p in out);y0,y1=min(p.y for p in out),max(p.y for p in out)
    gx,gy=np.meshgrid(np.arange(x0,x1,h),np.arange(y0,y1,h*.87));gx=gx+(np.arange(gx.shape[0])%2)[:,None]*h/2;ok=inside(gx,gy,ins[0])
    for q in ins[1:]:ok&=~inside(gx,gy,q)
    B=np.array([(p.x,p.y) for q in ins for p in q],'f4');pts=np.stack([gx[ok],gy[ok]],1).astype('f4');keep=np.ones(len(pts),bool)
    for i in range(0,len(pts),2000):keep[i:i+2000]=((pts[i:i+2000,None]-B[None])**2).sum(2).min(1)>(h*.45)**2
    co=[Vector(p) for p in B.tolist()]+[Vector(p) for p in pts[keep].tolist()];E=[];n=0
    for q in ins:m=len(q);E+=[(n+i,n+(i+1)%m) for i in range(m)];n+=m
    vc,_,fc,ov,_,_=delaunay_2d_cdt(co,E,[],1,1e-7)
    if len(ins)>1:
        cc=[sum((vc[i] for i in f),Vector((0,0)))/len(f) for f in fc];cx_=np.array([c.x for c in cc]);cy_=np.array([c.y for c in cc]);bad=np.zeros(len(cc),bool)
        for q in ins[1:]:bad|=inside(cx_,cy_,q)
        fc=[f for f,b in zip(fc,bad) if not b]
    V2=[(v.x,v.y,0) for v in vc];P=[tuple(f) for f in fc];m0={o:i for i,L in enumerate(ov) for o in L};n=0
    for q,w in zip(loops,ins):
        m=len(q);prev=[m0[n+i] for i in range(m)];n+=m
        def ring(p2,dep):
            nonlocal prev,P
            cur=[]
            for p in p2:cur.append(len(V2));V2.append((p.x,p.y,dep))
            P+=[(prev[i],cur[i],cur[(i+1)%m],prev[(i+1)%m]) for i in range(m)];prev=cur
        for s in(.33,.67,1.0):ring([w[i].lerp(q[i],math.sin(s*math.pi/2)) for i in range(m)],hem*(1-math.cos(s*math.pi/2)))
        if flange:ring(q,hem+flange)
    V=[];uv=[]
    for a,b,d in V2:p,nn=F(a,b);V.append(p-nn*d);uv.append(uvf(a,b) if uvf else (a,b))
    return V,P,uv
def surf(fx):
    def F(y,z):
        e=.002;return Vector((fx(y,z),y,z)),Vector((1,-(fx(y+e,z)-fx(y-e,z))/(2*e),-(fx(y,z+e)-fx(y,z-e))/(2*e))).normalized()
    return F
def sweep(P,N,prof,closed=False,cap=True,scale=None,wob=None,flip=False):
    """render script"""
    n=len(P);k=len(prof);V=[];Q=[]
    for i in range(n):
        a=P[i-1] if closed or i else P[0];b=P[(i+1)%n] if closed or i<n-1 else P[-1];t=(b-a).normalized();nn=(N[i]-t*N[i].dot(t)).normalized();bb=t.cross(nn)*(-1 if flip else 1);sb,sn=scale(i) if scale else (1,1)
        for j,(x,y) in enumerate(prof):
            dx,dy=wob(i,j) if wob else (0,0);V.append(P[i]+bb*(x*sb+dx)+nn*(y*sn+dy))
    for i in range(n if closed else n-1):
        a,b=i*k,(i+1)%n*k;Q+=[(a+j,a+(j+1)%k,b+(j+1)%k,b+j) for j in range(k)]
    if cap and not closed:Q+=[tuple(range(k)),tuple(reversed(range((n-1)*k,n*k)))]
    return V,Q
def fixn(o):
    bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.recalc_face_normals(bm,faces=bm.faces);bm.to_mesh(o.data);bm.free();return o
def sharp(o,deg=35):o.data.set_sharp_from_angle(angle=math.radians(deg));return o
def tube(P,r,k=8,closed=False,rf=None):
    P=[Vector(p) for p in P];N=[];up=V3(0,0,1);n=len(P)
    for i in range(n):
        t=(P[(i+1)%n]-P[i-1] if closed or 0<i<n-1 else P[1]-P[0] if i==0 else P[-1]-P[-2]).normalized();q=up-t*up.dot(t)
        if q.length<.05:q=V3(1,0,0)-t*t.x
        up=q.normalized();N.append(up)
    return sweep(P,N,[(r*math.cos(2*math.pi*j/k),r*math.sin(2*math.pi*j/k)) for j in range(k)],closed,scale=(lambda i:(rf(i),)*2) if rf else None)
def lathe(prof,k=48,c=(0,0,0),axis=None):
    V=[];P=[];m=len(prof);M=axis.to_track_quat('Z','Y').to_matrix() if axis is not None else Matrix.Identity(3)
    for i in range(k):a=2*math.pi*i/k;V+=[Vector(c)+M@Vector((r*math.cos(a),r*math.sin(a),z)) for r,z in prof]
    for i in range(k):P+=[(i*m+j,(i+1)%k*m+j,(i+1)%k*m+j+1,i*m+j+1) for j in range(m-1)]
    return V,P
def rbox(c,s,r=.004,rot=None,seg=3):
    bm=bmesh.new();bmesh.ops.create_cube(bm,size=1);bmesh.ops.scale(bm,vec=s,verts=bm.verts);bmesh.ops.bevel(bm,geom=bm.edges[:],offset=r,segments=seg,profile=.5,affect='EDGES')
    bm.verts.index_update();M=(rot or Euler()).to_matrix();V=[Vector(c)+M@v.co for v in bm.verts];P=[tuple(v.index for v in f.verts) for f in bm.faces];bm.free();return V,P
def se(a,b,e,k=56):
    o=[]
    for i in range(k):t=2*math.pi*i/k;c,s=math.cos(t),math.sin(t);o.append((a*math.copysign(abs(c)**(2/e),c),b*math.copysign(abs(s)**(2/e),s)))
    return o
def loft(R,closed=True,cap0=True,cap1=True):
    k=len(R[0]);V=[p for r in R for p in r];P=[]
    for i in range(len(R)-1):P+=[(i*k+j,i*k+(j+1)%k,(i+1)*k+(j+1)%k,(i+1)*k+j) for j in range(k if closed else k-1)]
    if cap0:P.append(tuple(reversed(range(k))))
    if cap1:P.append(tuple(range((len(R)-1)*k,len(R)*k)))
    return V,P
def blob(n,balls,m,voxel=.0022,amp=.25,fr=120,seed=0,parent=None,sm=2):
    """render script"""
    ic=[]
    for d in(2,3):bm=bmesh.new();bmesh.ops.create_icosphere(bm,subdivisions=d,radius=1);bm.verts.index_update();ic.append((np.array([v.co[:] for v in bm.verts]),np.array([[v.index for v in f.verts] for f in bm.faces])));bm.free()
    VV=[];FF=[];k=0
    for c,r,s in balls:v,q=ic[0 if r<.006 else 1];VV.append(v*(np.array(s)*r)+np.array(c));FF.append(q+k);k+=len(v)
    me=bpy.data.meshes.new(n+'_t');me.from_pydata(np.concatenate(VV).tolist(),[],np.concatenate(FF).tolist());t=O.new(n+'_t',me);bpy.context.scene.collection.objects.link(t);q=t.modifiers.new('r','REMESH');q.mode='VOXEL';q.voxel_size=voxel;q=t.modifiers.new('s','SMOOTH');q.iterations=sm;q.factor=.6
    dg=bpy.context.evaluated_depsgraph_get();dg.update();w=bpy.data.meshes.new_from_object(t.evaluated_get(dg));O.remove(t);w.name=n;o=O.new(n,w);COL.objects.link(o)
    mr=sum(b[1] for b in balls)/len(balls);no=[v.normal.copy() for v in w.vertices]
    for v,a in zip(w.vertices,no):p=v.co*fr+Vector((seed*3.1,0,0));v.co+=a*mr*amp*(noise.noise(p)+.5*noise.noise(p*2.3)+.3*noise.noise(p*5.1))
    w.materials.clear();w.materials.append(m);w.polygons.foreach_set('use_smooth',[True]*len(w.polygons));o.parent=parent;return o
PRO={}
def drop_protos(m):
    """render script"""
    c=bpy.data.collections.new('taxi_drop_shapes');rs=random.Random(40)
    for q in range(40):
        g=0 if q<14 else 1 if q<28 else 2;k=(8,12,18)[g];big=(0,.25,1.)[g]*rs.uniform(.5,1.15);ph=rs.random()*90;hh=(.54,.46,.38)[g]*rs.uniform(.85,1.15);amp=(.10,.22,.34)[g];rings=(((.55,.80),(.92,.33),(1.,-.04)),((.40,.90),(.74,.62),(.95,.24),(1.,-.04)),((.28,.96),(.54,.83),(.76,.60),(.93,.28),(1.,-.03)))[g];V=[V3(.35*big*.5,0,hh)];P=[]
        for r_,h in rings:
            for j in range(k):an=2*math.pi*j/k;cs,sn=math.cos(an),math.sin(an);w=1+amp*noise.noise((ph+cs*1.2,sn*1.2,ph*.7))+amp*.4*noise.noise((ph+cs*3,sn*3,9));V.append(V3(cs*r_*w*(1+(big*1.1 if cs>0 else big*.2)),sn*r_*w*(1-.14*big),hh*h*(1+.4*big*max(0,cs)*r_)))
        P+=[(0,1+j,1+(j+1)%k) for j in range(k)]
        for a in range(len(rings)-1):P+=[(1+a*k+j,1+(a+1)*k+j,1+(a+1)*k+(j+1)%k,1+a*k+(j+1)%k) for j in range(k)]
        me=bpy.data.meshes.new(f'taxi_dropshape_{q:02d}');me.from_pydata([tuple(v) for v in V],[],P);me.polygons.foreach_set('use_smooth',[True]*len(P));me.materials.append(m);c.objects.link(bpy.data.objects.new(me.name,me))
    def tree(name,wipe):
        ng=bpy.data.node_groups.new(name,'GeometryNodeTree');ng.interface.new_socket('Geometry',in_out='INPUT',socket_type='NodeSocketGeometry');ng.interface.new_socket('Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry');nn=ng.nodes.new;l=ng.links.new;gi,go=nn('NodeGroupInput'),nn('NodeGroupOutput');src=gi.outputs[0]
        def at(n,t='FLOAT'):x=nn('GeometryNodeInputNamedAttribute');x.data_type=t;x.inputs[0].default_value=n;return next(s for s in x.outputs if s.enabled and s.name=='Attribute')
        if wipe:
            de,oi,sp,cm=nn('GeometryNodeDeleteGeometry'),nn('GeometryNodeObjectInfo'),nn('ShaderNodeSeparateXYZ'),nn('FunctionNodeCompare');oi.transform_space='RELATIVE';oi.inputs[0].default_value=CTL;cm.operation='LESS_THAN';l(src,de.inputs[0]);l(oi.outputs['Location'],sp.inputs[0]);l(at('zr'),cm.inputs[0]);l(sp.outputs[2],cm.inputs[1]);l(cm.outputs[0],de.inputs['Selection']);src=de.outputs[0]
        ip,ci,e2=nn('GeometryNodeInstanceOnPoints'),nn('GeometryNodeCollectionInfo'),nn('FunctionNodeEulerToRotation');ci.inputs[0].default_value=c;ci.inputs['Separate Children'].default_value=True;ci.inputs['Reset Children'].default_value=True;ip.inputs['Pick Instance'].default_value=True
        l(src,ip.inputs['Points']);l(ci.outputs[0],ip.inputs['Instance']);l(at('pid','INT'),ip.inputs['Instance Index']);l(at('rot','FLOAT_VECTOR'),e2.inputs[0]);l(e2.outputs[0],ip.inputs['Rotation']);l(at('scl','FLOAT_VECTOR'),ip.inputs['Scale']);l(ip.outputs[0],go.inputs[0]);return ng
    PRO['n']=tree('taxi_drops',False);PRO['w']=tree('taxi_drops_wiped',True)
def drops(n,src,count,seed,rmin=.0004,rmax=.0036,mean=.0009,filt=None,parent=None,wipe=False):
    """render script"""
    rs=random.Random(seed);T=[];A=[];tot=0
    for o in src:
        o.data.calc_loop_triangles();M=o.matrix_basis;co=[M@v.co for v in o.data.vertices]
        for t in o.data.loop_triangles:
            a,b,c=[co[i] for i in t.vertices];nn=(b-a).cross(c-a);ar=nn.length/2
            if ar<1e-10:continue
            nn.normalize();w=filt((a+b+c)/3,nn) if filt else 1
            if w>0:tot+=ar*w;T.append((a,b,c,nn));A.append(tot)
    V=[];Q=[];SC=[];ID=[];cell={}
    for _ in range(count*3):
        if len(V)>=count:break
        a,b,c,nn=T[min(len(T)-1,bisect.bisect(A,rs.random()*tot))];u,w=rs.random(),rs.random()
        if u+w>1:u,w=1-u,1-w
        p=a+(b-a)*u+(c-a)*w;r=min(rmax,rmin+rs.expovariate(1/mean));key=tuple(int(q//.005) for q in p)
        if any((q-p).length<(r+s)*1.02 for dx in(-1,0,1) for dy in(-1,0,1) for dz in(-1,0,1) for q,s in cell.get((key[0]+dx,key[1]+dy,key[2]+dz),())):continue
        cell.setdefault(key,[]).append((p,r));dn=V3(0,0,-1);dn=dn-nn*dn.dot(nn);st=dn.length;dn=dn.normalized() if st>.05 else nn.orthogonal().normalized();dn=(dn+nn.cross(dn)*rs.gauss(0,.15 if st>.3 else 3)).normalized();V.append(p);Q.append(Matrix((dn,nn.cross(dn),nn)).transposed().to_euler());k=1 if r<rmin+mean*1.2 else 2
        pid=rs.randrange(14) if r<.0011 else rs.randrange(14,28) if r<.0021 or st<.4 else rs.randrange(28,40);ID.append(pid);SC.append((r*rs.uniform(.9,1.15),r*rs.uniform(.9,1.1),r))
    me=bpy.data.meshes.new(n);me.from_pydata([tuple(v) for v in V],[],[]);o=O.new(n,me);COL.objects.link(o);o.parent=parent
    for k,t,v in(('rot','FLOAT_VECTOR',Q),('scl','FLOAT_VECTOR',SC)):me.attributes.new(k,t,'POINT').data.foreach_set('vector',[x for q in v for x in q])
    me.attributes.new('pid','INT','POINT').data.foreach_set('value',ID)
    if wipe:me.attributes.new('zr','FLOAT','POINT').data.foreach_set('value',[v.z for v in V])
    o.modifiers.new('drops','NODES').node_group=PRO['w' if wipe else 'n'];return o
def snow(n,src,box,step,thick,cover,m,seed,sc=28.,parent=None,extra=None,nzmin=.45):
    """render script"""
    V=[];P=[]
    for o in src:k=len(V);M=o.matrix_basis;V+=[M@v.co for v in o.data.vertices];P+=[[i+k for i in q.vertices] for q in o.data.polygons]
    from mathutils.bvhtree import BVHTree
    bt=BVHTree.FromPolygons(V,P);x0,x1,y0,y1=box;nx,ny=int((x1-x0)/step)+1,int((y1-y0)/step)+1;H={};Z={}
    f=lambda p,k:noise.noise((p.x*k+seed*7.1,p.y*k,seed*3.3))
    for i in range(nx):
        for j in range(ny):
            c,nn,_,_=bt.ray_cast(V3(x0+i*step,y0+j*step,3),V3(0,0,-1))
            if c is None:continue
            if nn.z<0:nn=-nn
            if nn.z<nzmin:continue
            v=.62*f(c,sc)+.34*f(c,sc*2.3)+.20*f(c,sc*5.1)+.12*f(c,sc*11);w=cover(c,nn)-.5+v*.9
            if w>-.06:Z[i,j]=c;H[i,j]=w
    idx={};OV=[];OP=[]
    for (i,j),c in Z.items():
        if not all((i+a,j+b) in Z and abs(Z[i+a,j+b].z-c.z)<step*2.6 for a,b in((1,0),(-1,0),(0,1),(0,-1)) if (i+a,j+b) in Z):continue
        w=H[i,j];h=-.0008 if w<=0 else thick*(1-math.exp(-w*5.5))**.55*(1+.22*f(c,150)+.10*f(c,420));idx[i,j]=len(OV);OV.append(c+V3(f(c,300)*step*.4,noise.noise((c.x*300,c.y*300,8))*step*.4,h))
    for (i,j) in idx:
        q=[(i,j),(i+1,j),(i+1,j+1),(i,j+1)]
        if all(k in idx for k in q) and max(H[k] for k in q)>0:OP.append(tuple(idx[k] for k in q))
    o=obj(n,OV,OP,m,parent=parent);bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.delete(bm,geom=[v for v in bm.verts if not v.link_faces],context='VERTS');bm.to_mesh(o.data);bm.free();return o

class NT:
    """render script"""
    def __init__(s,n):
        s.m=bpy.data.materials.new('TX_'+n);s.m.use_nodes=True;s.t=s.m.node_tree;s.t.nodes.clear();s.L=s.t.links;s.out=s.nd('OutputMaterial');s.c={}
    def nd(s,t,**k):
        x=s.t.nodes.new('ShaderNode'+t)
        for a,v in k.items():setattr(x,a,v)
        return x
    def put(s,i,v):
        if v is None:return
        if isinstance(v,bpy.types.NodeSocket):s.L.new(v,i)
        else:
            if hasattr(v,'__len__') and len(v)==3 and len(i.default_value)==4:v=(*v,1)
            i.default_value=v
    def set(s,x,**k):
        for a,v in k.items():s.put(x.inputs[a.replace('_',' ')],v)
        return x
    def M(s,op,a,b=None,c=None,cl=False):
        x=s.nd('Math',operation=op,use_clamp=cl)
        for i,v in enumerate((a,b,c)):s.put(x.inputs[i],v)
        return x.outputs[0]
    def add(s,a,b):return s.M('ADD',a,b)
    def mul(s,a,*b):
        for q in b:a=s.M('MULTIPLY',a,q)
        return a
    def rg(s,v,a,b,c=0,d=1):
        x=s.nd('MapRange',interpolation_type='SMOOTHSTEP')
        for i,q in enumerate((v,a,b,c,d)):s.put(x.inputs[i],q)
        return x.outputs[0]
    def mix(s,f,a,b):x=s.nd('Mix',data_type='RGBA');s.put(x.inputs[0],f);s.put(x.inputs[6],a);s.put(x.inputs[7],b);return x.outputs[2]
    def tc(s,k='Object'):
        if k not in s.c:s.c[k]=s.nd('TexCoord').outputs[k]
        return s.c[k]
    def mp(s,sc=(1,1,1),off=(0,0,0),rot=(0,0,0),v=None):x=s.nd('Mapping');s.put(x.inputs['Scale'],sc);s.put(x.inputs['Location'],off);s.put(x.inputs['Rotation'],rot);s.L.new(v or s.tc(),x.inputs[0]);return x.outputs[0]
    def ns(s,sc,st=None,det=5,ro=.6,di=0,v=None,off=None):
        v=v or s.tc()
        if st or off:v=s.mp(st or (1,1,1),off or (0,0,0),v=v)
        n=s.nd('TexNoise');s.set(n,Scale=sc,Detail=det,Roughness=ro,Distortion=di);s.L.new(v,n.inputs['Vector']);return n.outputs[0]
    def vor(s,sc,feat='F1',v=None):n=s.nd('TexVoronoi',feature=feat);s.set(n,Scale=sc);s.L.new(v or s.tc(),n.inputs['Vector']);return n.outputs[0]
    def sep(s,v):x=s.nd('SeparateXYZ');s.L.new(v,x.inputs[0]);return x.outputs
    def img(s,n,v=None,data=False,ext='REPEAT'):x=s.nd('TexImage',extension=ext);x.image=IMG(n,data);s.L.new(v or s.tc('UV'),x.inputs[0]);return x.outputs[0]
    def rgb(s,c):x=s.nd('SeparateColor');s.L.new(c,x.inputs[0]);return x.outputs
    def worn(s,sc,rot=(0,0,0)):
        """render script"""
        x=s.nd('TexImage',projection='BOX',projection_blend=.2);x.image=IMG('worn',True);s.L.new(s.mp((sc,)*3,rot=rot),x.inputs[0]);return s.rgb(x.outputs[0])
    def ao(s,d=.02):x=s.nd('AmbientOcclusion',samples=6);x.inputs['Distance'].default_value=d;return x.outputs['AO']
    def bump(s,h,dist,st=1.,n=None):
        x=s.nd('Bump');s.set(x,Distance=dist,Strength=st,Height=h)
        if n:s.L.new(n,x.inputs['Normal'])
        return x.outputs[0]
    def geo(s,k='Normal'):
        if 'g' not in s.c:s.c['g']=s.nd('NewGeometry')
        return s.c['g'].outputs[k]
    def pr(s,**k):return s.set(s.nd('BsdfPrincipled'),**k)
    def sh(s,x):return x.outputs[0] if hasattr(x,'outputs') else x
    def ms(s,f,a,b):x=s.nd('MixShader');s.put(x.inputs[0],f);s.L.new(s.sh(a),x.inputs[1]);s.L.new(s.sh(b),x.inputs[2]);return x.outputs[0]
    def done(s,x):s.L.new(s.sh(x),s.out.inputs['Surface']);return s.m
    def edge(s,r=.0012):
        """render script"""
        b=s.nd('Bevel',samples=6);b.inputs[0].default_value=r;d=s.nd('VectorMath',operation='DOT_PRODUCT');s.L.new(b.outputs[0],d.inputs[0]);s.L.new(s.geo(),d.inputs[1]);return s.rg(d.outputs['Value'],.985,.86)
    def shadow(s,x,col):
        """render script"""
        t=s.nd('BsdfTransparent');t.inputs[0].default_value=(*col,1);return s.ms(s.nd('LightPath').outputs['Is Shadow Ray'],x,t)
    def film(s,c,k=.55):
        d=s.nd('BsdfDiffuse');d.inputs[0].default_value=(*c,1);t=s.nd('BsdfTranslucent');t.inputs[0].default_value=(*c,1);return s.ms(k,d,t)
_im={}
def IMG(n,data=False):
    if n not in _im:i=bpy.data.images.load(f'{TEX}/{n}.jpg');i.name='taxi_'+n;i.colorspace_settings.name='Non-Color' if data else 'sRGB';_im[n]=i
    return _im[n]
SALT=(.70,.68,.63);YEL=(.905,.60,.050)
def materials():
    m={};c3=srgb
    t=NT('paint_door');c=t.img('door_c',ext='EXTEND');r,h,w=t.rgb(t.img('door_d',data=True,ext='EXTEND'))
    b=t.pr(Base_Color=c,Roughness=t.add(r,t.mul(t.M('SUBTRACT',t.ns(420,det=2),.5),.08)),Coat_Weight=t.rg(r,.5,.2,0,.75),Coat_Roughness=t.add(.04,t.mul(r,.28)))
    n=t.bump(h,.0011);n=t.bump(t.ns(300,det=1,ro=.4),.00006,1.,n);t.put(b.inputs['Normal'],n);t.put(b.inputs['Coat Normal'],t.bump(t.ns(240,det=2,ro=.4),.00010));m['door']=t.done(b)
    def paint(name,plastic,k):
        t=NT(name);z=t.sep(t.tc())[2];of=(k,3.3,1.7);b2=t.ns(11,det=6,off=of);f=t.ns(95,det=4,off=of)
        c=t.mix(t.rg(t.ns(1.7,off=of),.38,.66),c3(YEL),c3((.86,.545,.045)));c=t.mix(t.mul(t.rg(b2,.5,.75),.4),c,c3((.93,.68,.18)))
        run=t.ns(13,(1,1,.10),6,.66,.4,off=of);salt=t.mul(t.rg(run,.44,.74),t.add(.16,t.rg(z,1.25,.55,0,.8)));salt=t.add(salt,t.mul(t.rg(t.ns(38,off=of),.58,.75),.20));salt=t.mul(salt,t.rg(f,.25,.6,.4,1));c=t.mix(t.mul(salt,.62),c,c3(SALT))
        spk=t.mul(t.rg(t.vor(150),.22,.13),t.rg(t.ns(4.5,off=of),.50,.62));c=t.mix(t.mul(spk,.85),c,c3((.13,.10,.07)))
        cn=t.ns(62,ro=.7,off=(k+5,0,0));zone=t.rg(t.ns(3.2,off=(k+9,0,0)),.55,.66);chip=t.M('MAXIMUM',t.mul(t.rg(cn,.675,.69),zone),t.mul(t.edge(.0016),t.rg(t.ns(48,det=4,off=(0,k,0)),.50,.56)));core=t.mul(t.rg(cn,.70,.735),zone)
        c=t.mix(chip,c,c3((.55,.54,.50) if not plastic else (.10,.10,.10)));c=t.mix(core,c,c3((.36,.16,.06) if not plastic else (.07,.07,.07)));c=t.mix(t.mul(t.rg(t.ao(.03),.75,.30),.75),c,c3((.13,.11,.085)))
        hr,fg,_a=t.worn(2.2,(.2,.4,.15))[:3];c=t.mix(t.mul(hr,.35),c,c3((.96,.80,.42)))
        wet=t.rg(t.ns(4.2,(1,1,.5),6,.62,.5,off=of),.50,.60);rr=t.add(t.add(t.add(.17,t.mul(salt,.6)),t.mul(chip,.35)),t.add(t.mul(spk,.5),t.mul(fg,.22)));rr=t.M('MULTIPLY',rr,t.rg(wet,0,1,1,.32),cl=True)
        hg=t.add(t.add(t.mul(f,.10),t.mul(chip,-.6)),t.add(t.mul(core,.35),t.mul(spk,.45)));b=t.pr(Base_Color=c,Roughness=rr,Coat_Weight=t.rg(rr,.5,.2,0,.75),Coat_Roughness=.08);t.put(b.inputs['Normal'],t.bump(hg,.00045));t.put(b.inputs['Coat Normal'],t.bump(t.ns(230,det=2,ro=.4),.00010));return t.done(b)
    m['paint']=paint('paint_body',False,0.);m['bumper']=paint('paint_bumper',True,4.4)
    def black(name,base,rough,grain=0,chalk=.5,ec=(.33,.33,.34),salt=.5,me=0.):
        t=NT(name);b2=t.ns(34);c=t.mix(t.mul(t.rg(b2,.42,.75),chalk),base,tuple(q*3.2+.02 for q in base));e=t.mul(t.edge(.0010),t.rg(b2,.40,.56));c=t.mix(e,c,ec)
        cre=t.mul(t.rg(t.ao(.012),.80,.40),t.rg(t.ns(120),.38,.62));sa=t.mul(t.add(t.mul(cre,.9),t.mul(t.rg(t.ns(22,(1,1,.3),6,.65),.56,.74),.45)),salt);c=t.mix(sa,c,c3((.56,.54,.50)))
        r=t.add(t.add(rough,t.mul(sa,.45)),t.mul(t.M('SUBTRACT',b2,.5),.35));r=t.M('MULTIPLY',r,t.rg(t.rg(t.ns(9,det=6),.52,.60),0,1,1,.35),cl=True)
        b=t.pr(Base_Color=c,Roughness=r,Metallic=t.mul(e,me));n=t.bump(t.add(t.mul(t.ns(260,det=3),.3),t.mul(sa,.6)),.00018)
        if grain:n=t.bump(t.vor(grain,'SMOOTH_F1'),.00012,1.,n)
        t.put(b.inputs['Normal'],n);return t.done(b)
    m['frame']=black('black_frame',(.022,.022,.024),.34,chalk=.35,ec=c3((.60,.58,.52)),me=.4)
    m['plastic']=black('black_plastic',(.028,.028,.029),.50,900,.7,(.20,.20,.20),.6);m['trim']=black('trim_interior',(.020,.018,.017),.62,700,.4,(.09,.085,.08),.10)

    t=NT('rubber');z=t.ns(75);crk=t.mul(t.rg(t.vor(330,'DISTANCE_TO_EDGE'),.055,.0),t.rg(t.ns(21,det=4),.50,.60));c=t.mix(t.mul(t.rg(t.ns(14,det=6),.36,.70),.8),(.012,.012,.0125),(.060,.060,.062));sa=t.mul(t.rg(t.ao(.010),.86,.42),t.rg(z,.40,.60));sa=t.M('MAXIMUM',sa,t.mul(t.rg(t.ns(46,det=6,ro=.7),.60,.68),.75));c=t.mix(t.mul(sa,.80),c,c3((.68,.66,.62)));c=t.mix(crk,c,(.004,.004,.004))
    r=t.M('MULTIPLY',t.add(.58,t.mul(sa,.35)),t.rg(t.rg(t.ns(16,off=(3,1,0)),.54,.60),0,1,1,.22));b=t.pr(Base_Color=c,Roughness=r);t.put(b.inputs['Normal'],t.bump(t.add(t.mul(sa,.8),t.add(t.mul(z,.35),t.mul(crk,-1.2))),.00032));m['rubber']=t.done(b)
    t=NT('gap_dark');m['gap']=t.done(t.pr(Base_Color=(.006,.006,.006),Roughness=.8))

    def side(name,face):
        t=NT(name);g=t.pr(Base_Color=(.935,.968,.948),Transmission_Weight=1.,IOR=1.50,Roughness=0.)
        if not face:return t.done(t.shadow(g,(.86,.92,.89)))
        film,fing,trk=t.rgb(t.img('glass',data=True,ext='EXTEND'))[:3];q=t.nd('TexCoord');q.object=CTL;wp=t.rg(t.sep(q.outputs['Object'])[2],.002,-.002);un=t.M('SUBTRACT',1,wp)
        fw=t.add(t.mul(film,.10),t.mul(t.rg(t.ns(120,(1,1,.012),4,.7),.50,.72),.16));fl=t.add(t.mul(film,un),t.mul(fw,wp));fi=t.mul(fing,t.rg(wp,0,1,1,.45));tk=t.mul(trk,un)
        a=t.M('MULTIPLY',t.add(t.mul(fl,.42),t.mul(fi,.20)),t.rg(t.ns(900,det=2),.3,.7,.6,1.1),cl=True);t.put(g.inputs['Roughness'],t.mul(t.add(t.mul(fi,.22),t.mul(fl,.05)),t.M('SUBTRACT',1,tk)));t.put(g.inputs['Normal'],t.bump(t.add(tk,t.mul(t.ns(7,det=1),.3)),.0006))
        return t.done(t.shadow(t.ms(a,g,t.film((.60,.60,.58))),(.80,.86,.83)))
    m['glass']=side('glass_side_face',True);m['glass_in']=side('glass_side_edge',False)

    t=NT('glass_windshield');g=t.pr(Base_Color=(.93,.965,.945),Transmission_Weight=1.,IOR=1.5,Roughness=0.);u=t.sep(t.tc('UV'))[0];fr=t.rg(t.add(u,t.mul(t.M('SUBTRACT',t.vor(260),.4),.012)),.028,.024);x,y,z=t.sep(t.tc())[:3]
    rad=t.M('SQRT',t.add(t.M('POWER',t.M('SUBTRACT',x,.10),2),t.M('POWER',t.mul(t.M('ADD',y,1.08),1.22),2)));cv=t.nd('CombineXYZ');t.L.new(rad,cv.inputs[0]);arc=t.ns(170,det=3,v=cv.outputs[0]);inn=t.rg(rad,.56,.55);wv=t.worn(1.6)[2]
    d=t.add(t.mul(t.M('SUBTRACT',1,inn),t.add(.20,t.mul(wv,.9))),t.mul(inn,t.rg(arc,.52,.72),.12));d=t.add(d,t.mul(t.rg(rad,.545,.555),t.rg(rad,.575,.56),.3));d=t.M('MULTIPLY',d,.55,cl=True);m['wind']=t.done(t.ms(fr,t.shadow(t.ms(d,g,t.film((.55,.55,.53))),(.8,.86,.83)),t.pr(Base_Color=(.008,.008,.009),Roughness=.08)))
    t=NT('water_drops');m['water']=t.done(t.shadow(t.pr(Base_Color=(.97,.98,1.),Transmission_Weight=1.,IOR=1.333,Roughness=0.),(.95,.96,.98)))
    def ice(name,col,dc,tr,ro,dirt):
        t=NT(name);b2=t.ns(60,det=6,ro=.65);d=t.mul(t.add(t.rg(b2,.40,.68),t.rg(t.sep(t.geo())[2],.3,-.8,0,.4)),dirt);c=t.mix(d,col,dc);c=t.mix(t.mul(t.rg(t.vor(700),.20,.10),t.rg(t.ns(40),.45,.6),dirt),c,(.10,.085,.07))
        b=t.pr(Base_Color=c,Roughness=t.add(ro,t.mul(b2,.25)),Transmission_Weight=t.mul(tr,t.rg(d,0,.8,1,.25)),IOR=1.31,Subsurface_Weight=0. if tr>.4 else .8,Subsurface_Radius=(.004,.005,.006),Subsurface_Scale=1.);t.put(b.inputs['Normal'],t.bump(t.add(b2,t.mul(t.ns(420,det=3),.35)),.0009));return t.done(b)
    m['ice']=ice('ice_clear',(.86,.91,.93),(.36,.33,.29),.86,.10,.55);m['snow']=ice('snow_packed',(.84,.87,.90),(.52,.49,.45),0.,.55,.35);m['dice']=ice('ice_dirty',(.42,.41,.38),(.10,.085,.07),.45,.18,.9)
    t=NT('steel');b2=t.ns(70);b=t.pr(Base_Color=t.mix(t.rg(b2,.45,.7),(.55,.54,.52),(.26,.22,.18)),Metallic=1.,Roughness=t.rg(b2,.3,.7,.18,.55));t.put(b.inputs['Normal'],t.bump(t.ns(180,(1,8,1)),.0001));m['steel']=t.done(b)

    t=NT('mirror_silver');bad=t.M('MAXIMUM',t.mul(t.rg(t.sep(t.tc('UV'))[0],.010,.0),t.rg(t.ns(38,det=6),.40,.60)),t.mul(t.rg(t.ns(90),.70,.74),.6));m['mirror']=t.done(t.pr(Base_Color=t.mix(bad,(.80,.83,.83),(.05,.045,.04)),Metallic=1.,Roughness=t.add(t.mul(t.rg(t.ns(16,det=6),.45,.7),.10),t.mul(bad,.4)),Coat_Weight=1.,Coat_Roughness=0.))

    t=NT('lens_polycarbonate');up=t.rg(t.sep(t.tc())[2],.655,.765);w0=t.worn(3.)[0];hz=t.add(t.mul(up,.42),t.mul(t.rg(t.ns(16,det=6),.40,.70),.34));hz=t.add(hz,t.mul(t.rg(t.vor(190,'DISTANCE_TO_EDGE'),.05,.0),up,.30));hz=t.M('ADD',hz,t.mul(w0,.5),cl=True)
    g=t.pr(Base_Color=t.mix(up,(.97,.95,.86),(.93,.83,.55)),Transmission_Weight=1.,IOR=1.58,Roughness=t.mul(hz,.30));t.put(g.inputs['Normal'],t.bump(t.add(t.mul(w0,-.6),t.mul(t.rg(t.vor(420),.16,.08),t.rg(t.ns(8),.45,.6),-1.)),.0005));m['lens']=t.done(t.shadow(t.ms(t.mul(hz,.42),g,t.film(c3((.84,.72,.42)),.65)),(.75,.68,.5)))
    t=NT('reflector');b2=t.ns(24,det=6);m['refl']=t.done(t.pr(Base_Color=t.mix(t.rg(b2,.5,.75),(.86,.86,.85),(.42,.37,.30)),Metallic=1.,Roughness=t.rg(b2,.35,.75,.05,.28)))
    t=NT('amber_lens');m['amber']=t.done(t.shadow(t.pr(Base_Color=c3((1.,.52,.06)),Transmission_Weight=.92,IOR=1.5,Roughness=.12),c3((1,.5,.06))))
    def em(n,col,s,base=(.02,.02,.02)):t=NT(n);return t.done(t.pr(Base_Color=base,Emission_Color=col,Emission_Strength=s,Roughness=.4))
    m['fil_lo']=em('emit_low_beam',(1.,.80,.52),0.);m['fil_hi']=em('emit_high_beam',(1.,.86,.62),0.);m['turn']=em('emit_turn',(1.,.42,.06),0.);m['led']=em('emit_meter_red',(1.,.035,.012),9.);m['ledoff']=em('meter_segment_off',(1,.03,.01),0.,(.05,.006,.004));m['gauge']=em('emit_gauges',(.55,.85,1.),1.2)

    t=NT('seat_vinyl');b2=t.ns(9,det=6);b=t.pr(Base_Color=t.mix(t.rg(b2,.45,.7),(.035,.033,.034),(.085,.08,.078)),Roughness=t.rg(b2,.3,.7,.34,.62));t.put(b.inputs['Normal'],t.bump(t.add(t.rg(t.vor(210,'DISTANCE_TO_EDGE'),.0,.07),t.mul(b2,2.)),.0004));m['seat']=t.done(b)
    t=NT('tape_silver');b=t.pr(Base_Color=(.33,.33,.33),Metallic=.7,Roughness=.38);t.put(b.inputs['Normal'],t.bump(t.ns(300,(6,1,1)),.0002));m['tape']=t.done(b)
    t=NT('headliner');b=t.pr(Base_Color=t.mix(t.rg(t.ns(4,det=6),.45,.75),(.13,.12,.105),(.06,.05,.04)),Roughness=.95);t.put(b.inputs['Normal'],t.bump(t.ns(700,det=2),.0005));m['liner']=t.done(b)
    t=NT('webbing');w=t.nd('TexWave');w.inputs['Scale'].default_value=90;t.L.new(t.tc('UV'),w.inputs[0]);b=t.pr(Base_Color=(.055,.055,.06),Roughness=.75,Sheen_Weight=.3);t.put(b.inputs['Normal'],t.bump(w.outputs[1],.0004));m['belt']=t.done(b)
    t=NT('plexi_partition');sc,fg,_a=t.worn(1.4)[:3];g=t.pr(Base_Color=(.95,.96,.94),Transmission_Weight=1.,IOR=1.49,Roughness=t.mul(fg,.12));m['plexi']=t.done(t.shadow(t.ms(t.add(t.mul(sc,.35),t.mul(fg,.05)),g,t.film((.5,.5,.47),0.)),(.88,.9,.88)))
    t=NT('newspaper');c=t.img('paper');b=t.pr(Base_Color=c,Roughness=.85);tl=t.nd('BsdfTranslucent');t.L.new(c,tl.inputs[0]);t.put(b.inputs['Normal'],t.bump(t.ns(85),.0005));m['paper']=t.done(t.ms(.18,b,tl))
    t=NT('paper_cup');m['cup']=t.done(t.pr(Base_Color=t.img('cup'),Roughness=.42,Coat_Weight=.25,Subsurface_Weight=.15,Subsurface_Radius=(.003,.002,.001)))
    t=NT('cup_lid');b=t.pr(Base_Color=(.78,.78,.76),Roughness=.30,Subsurface_Weight=.4,Subsurface_Radius=(.004,.003,.003));t.put(b.inputs['Normal'],t.bump(t.ns(60),.0002));m['lid']=t.done(b)
    t=NT('pine_card');c=t.img('pine');b=t.pr(Base_Color=c,Roughness=.72,Sheen_Weight=.25);tl=t.nd('BsdfTranslucent');t.L.new(c,tl.inputs[0]);t.put(b.inputs['Normal'],t.bump(t.ns(480,det=3),.0004));m['pine']=t.done(t.ms(.10,b,tl))
    t=NT('wood_beads');g=t.ns(85,(1,1,.15),5,.6,1.2);h=t.nd('HueSaturation');t.L.new(t.mix(t.rg(g,.40,.65),c3((.52,.28,.12)),c3((.27,.12,.05))),h.inputs['Color']);t.L.new(t.add(.65,t.mul(t.geo('Random Per Island'),.7)),h.inputs['Value']);b=t.pr(Base_Color=h.outputs[0],Roughness=t.rg(t.ns(140),.35,.7,.16,.42),Coat_Weight=.35,Coat_Roughness=.12);t.put(b.inputs['Normal'],t.bump(g,.0002));m['wood']=t.done(b)
    t=NT('cord_red');m['cord']=t.done(t.pr(Base_Color=c3((.55,.10,.07)),Roughness=.85,Sheen_Weight=.5));t=NT('cord_white');m['cordw']=t.done(t.pr(Base_Color=(.55,.53,.46),Roughness=.8))
    return m

WTOP=curve1([(-.885,1.028),(-.725,1.165),(-.583,1.272),(-.465,1.354),(-.40,1.389),(-.323,1.42),(-.23,1.441),(-.134,1.456),(0,1.4655),(.136,1.468),(.35,1.469),(.6,1.464),(.8,1.450),(.95,1.430)])
v2=lambda a,b:Vector((a,b))
GP=lambda y,z,n=0:(lambda s:Vector((G(z)+n*s[0],y,z+n*s[1])))((math.cos(math.asin((z-CZ)/R0)),math.sin(math.asin((z-CZ)/R0))))
GN_=lambda z:(lambda a:V3(math.cos(a),0,math.sin(a)))(math.asin((z-CZ)/R0))
def on_glass(P2,n=0):return [GP(p.x,p.y,n) for p in P2],[GN_(p.y) for p in P2]
def crumbs(path,rs,n,r0,r1,sp=.002,flat=1.):
    """render script"""
    B=[]
    while len(B)<n:
        i=rs.randrange(len(path)-1);p=path[i].lerp(path[i+1],rs.random());c=p+V3(rs.gauss(0,sp),rs.gauss(0,sp),rs.gauss(0,sp))
        for k in range(rs.choice((1,2,3,5))):r=rs.uniform(r0,r1);B.append((c+V3(rs.gauss(0,r),rs.gauss(0,r*1.4),rs.gauss(0,r*.7)),r,(rs.uniform(.7,1.2),rs.uniform(.8,1.7),rs.uniform(.5,1)*flat)))
    return B
def side(m,E):
    """render script"""
    rs=random.Random(75);duv=lambda y,z:((y+1.35)/2.30,(z-.54)/.52)
    hole=rounded([v2(-.156,.874),v2(.006,.874),v2(.006,.930),v2(-.156,.930)],.017,.004)
    V,P,uv=panel(rounded([v2(-1.030,.572),v2(.103,.572),v2(.1215,1.0),v2(.1225,1.0215),v2(-.975,1.0215),v2(-.984,1.0)],.004,.005),surf(Sb),.0065,[hole],uvf=duv);door=obj('taxi_door',V,P,m['door'],uv=uv,parent=E)
    V,P,uv=panel(rounded([v2(.109,.572),v2(.93,.572),v2(.93,1.0215),v2(.1285,1.0215),v2(.1275,1.0)],.004,.006),surf(Sb),.009,uvf=duv);rd=obj('taxi_rear_door',V,P,m['door'],uv=uv,parent=E)

    for n,q in(('front',[v2(-1.065,.575),v2(-1.0,.575),v2(-.955,1.016),v2(-1.02,1.016)]),('rear',[v2(.075,.575),v2(.135,.575),v2(.155,1.016),v2(.095,1.016)])):V,P,uv=panel(rounded(q,.002,.02),surf(lambda y,z:Sb(y,z,False)-.0155),.03,flange=0);obj('taxi_gap_'+n,V,P,m['gap'],parent=E)

    R=[];Z80=lambda y:1.026-.10*max(0,-1.05-y)
    def sec(y):
        d=Z80(y)-1.026;L=[(Sb(y,z-d*min(1,max(0,(z-.80)/.12)),False),z) for z in np.linspace(.572,.985,34)]+[(.853+d*0,.999+d),(.842,1.0085+d),(.826,1.0175+d),(.804,1.0250+d),(.780,1.0290+d),(.750,1.0320+d),(.7225,1.0345+d)];return L
    def yend(x,z):return min(-.9905,-1.0345+.105*(z-.572)) if z<1.0 else -.9905-(.853-x)/(.853-.79)*.055 if x>.79 else -1.0455
    us=[k/36 for k in range(37)]
    for u in us:
        r=[]
        for j,(x,z) in enumerate(sec(-1.045)):y=-1.32+(yend(x,z)+1.32)*u;q=sec(y)[j];r.append(V3(q[0],y,q[1]))
        R.append(r)
    for dn,dy in((.0012,.0018),(.003,.0024),(.016,.0024)):
        r=[]
        for j,p in enumerate(R[36]):a=R[36][max(0,j-1)];b=R[36][min(len(R[36])-1,j+1)];t=(b-a).normalized();nn=V3(t.z,0,-t.x);r.append(p-nn*dn+V3(0,dy,0))
        R.append(r)
    V,P=loft(R,False,False,False);fen=obj('taxi_fender',V,P,m['door'],uv=[duv(p.y,min(p.z,1.055)) for p in V],parent=E)

    R=[]
    for y in np.linspace(-1.32,-1.080,18):R.append([V3(x,y,Z80(y)+.0085+.085*(.7185-x)-.09*(.7185-x)**2) for x in np.linspace(.7185,.325,24)])
    R.append([p+V3(0,.003,-.003) for p in R[-1]]);R.append([p+V3(0,.0005,-.018) for p in R[-1]]);R=[[r[0]+V3(.001,0,-.016),r[0]+V3(.0008,0,-.0018)]+r for r in R];V,P=loft(R,False,False,False);hood=obj('taxi_hood_corner',V,P,m['paint'],parent=E)
    R=[]
    for i,y in enumerate(np.linspace(-1.085,-1.030,40)):R.append([V3(x,y,1.0160+(y+1.085)*.10+.038*(.76-x)+(.0028 if (int((x+2)/.012)%3) else -.0030)*(1 if 8<i<30 else 0)+(.004 if i<8 else 0)) for x in np.linspace(.772,.325,110)])
    V,P=loft(R,False,False,False);cowl=obj('taxi_cowl',V,P,m['plastic'],parent=E)

    top=[v2(y,WTOP(y)) for y in np.linspace(-.885,.136,120)];W=rounded(top+[v2(.088,1.018)],[0]*(len(top)-1)+[.016,0],.0045,False);W=[p for p in W];W[0]=v2(-.8915,1.0224)
    P3,N3=on_glass(W);isB=lambda p:min(1,max(0,(p.x-.05)/.05))*min(1,max(0,(1.462-p.y)/.02))
    prof=[(.0085,-.042),(.0085,.0045),(.0100,.0070),(.0150,.0082),(.0205,.0072),(.0225,.0045),(.0225,-.042)]
    V,P=sweep(P3,N3,prof,flip=True,scale=lambda i:(1+.42*isB(W[i]),1));fr=sharp(fixn(obj('taxi_window_frame',V,P,m['frame'],parent=E)),40)
    lip=[(-.0050,.0012),(-.0057,.0025),(-.0034,.0052),(.0020,.0068),(.0068,.0062),(.0098,.0048),(.0098,-.012),(.0030,-.012),(.0030,.0004)]
    def wob(i,j):
        if j>3:return 0,0
        s=i*.0045;a=noise.noise((s*22,j*.3,1))*.0007+noise.noise((s*90,j,4))*.00022;tear=math.exp(-((s-.86)/.022)**2)
        return a-.0042*tear*(j<3),abs(noise.noise((s*30,7,j*.4)))*.0008+.0016*tear*(j<3)
    V,P=sweep(P3,N3,lip,flip=True,wob=wob);seal=fixn(obj('taxi_window_seal',V,P,m['rubber'],parent=E))
    V,P=sweep(P3,N3,[(-.0045,-.0052),(-.0050,-.0066),(0,-.0100),(.0098,-.0112),(.0098,-.0125),(.0030,-.0125),(.0030,-.0046)],flip=True);fixn(obj('taxi_window_seal_in',V,P,m['rubber'],parent=E))

    dv=lambda z:-.660+.109*(z-1.028);zt=1.2275;bar=[v2(dv(z),z) for z in np.linspace(1.018,zt,40)];P3b,N3b=on_glass(bar)
    V,P=sweep(P3b,N3b,[(-.0010,.0012),(-.0002,.0030),(.0030,.0066),(.0060,.0080),(.0150,.0080),(.0175,.0060),(.0175,-.014),(.0030,-.014),(.0030,.0004)],flip=True);dvb=fixn(obj('taxi_window_divider',V,P,m['rubber'],parent=E))
    sl=[v2(y,WTOP(y)-.0005) for y in np.linspace(-.872,-.656,30)];V,P,uv=panel(rounded([v2(-.878,1.024),v2(-.673,1.024)]+sl[::-1],[.002,.002]+[0]*30,.005),lambda y,z:(GP(y,z,.0035),GN_(z)),.008,hem=.0015,flange=.010);sail=obj('taxi_mirror_sail',V,P,m['plastic'],parent=E)

    gl=[v2(dv(.978)-.002,.978),v2(.088-.109*.05+.002,.978),v2(.136+.0015,1.4695)]+[v2(y,WTOP(y)+.0020) for y in np.linspace(.12,-.632,60)];gl=rounded(gl,[.004,.004,.013]+[0]*60,.005);guv=lambda y,z:((y+.75)/.96,(z-.55)/.96)
    a=panel(gl,lambda y,z:(GP(y,z),GN_(z)),.012,hem=.0010,flange=.0010,uvf=guv);b=panel(gl,lambda y,z:(GP(y,z,-.004),-GN_(z)),.012,hem=.0010,flange=.0010,uvf=guv);V,P,M=merge([(a[0],a[1],0),(b[0],b[1],1)])
    g=obj('taxi_window',V,P,[m['glass'],m['glass_in']],mi=M,uv=a[2]+b[2],origin=(CX,0,CZ),parent=E);bm=bmesh.new();bm.from_mesh(g.data);bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=.00004);bmesh.ops.recalc_face_normals(bm,faces=bm.faces);bm.to_mesh(g.data);bm.free()
    CTL.parent=g;CTL.location=(0,0,BELT-CZ-.06)
    tmp=obj('_t',[p-V3(CX,0,CZ) for p in a[0]],a[1],m['gap']);drop_protos(m['water']);drops('taxi_window_drops',[tmp],1500,31,mean=.0011,rmax=.0046,filt=lambda p,n:(1 if p.z>BELT-CZ else 0)*(.25+1.6*max(0,.5+noise.noise((p.y*6,p.z*5,3)))**2) if n.x>.5 else 0,parent=g,wipe=True);O.remove(tmp)

    W2=rounded([v2(.158,1.018)]+[v2(y,WTOP(y)) for y in np.linspace(.210,.93,60)],[0,.016]+[0]*59,.006,False);P3r,N3r=on_glass(W2);isB2=lambda p:min(1,max(0,(.26-p.x)/.05))*min(1,max(0,(1.462-p.y)/.02))
    V,P=sweep(P3r,N3r,prof,flip=True,scale=lambda i:(1+.32*isB2(W2[i]),1));sharp(fixn(obj('taxi_rear_window_frame',V,P,m['frame'],parent=E)),40);V,P=sweep(P3r,N3r,lip,flip=True,wob=lambda i,j:(noise.noise((i*.1,j*.3,9))*.0006,0) if j<4 else (0,0));fixn(obj('taxi_rear_window_seal',V,P,m['rubber'],parent=E))
    a=panel(rounded([v2(.156,1.015),v2(.935,1.015)]+[v2(y,WTOP(y)+.002) for y in np.linspace(.935,.212,40)],0,.012),lambda y,z:(GP(y,z),GN_(z)),.03,hem=.001,flange=.003,uvf=lambda y,z:((y-.22)/.96,(z-.55)/.96));rg=obj('taxi_rear_window',a[0],a[1],m['glass_in'],uv=a[2],parent=E)

    for n,y0,y1,s in(('',-.900,.1205,1),('_rear',.1295,.93,5)):
        L=[V3(Sb(y,1.0215,False),y,1.0215) for y in np.arange(y0,y1+.001,.0045)];N=[V3(1,0,0)]*len(L)
        V,P=sweep(L,N,[(-.012,.0006),(-.0125,.0018),(-.004,.0030),(.0015,.0028),(.0045,.0010),(.0058,-.003),(.0060,-.0105),(.0045,-.0115),(.0035,-.004),(-.002,-.0005)],flip=True,wob=lambda i,j:(noise.noise((i*.06,s,2))*.0005,noise.noise((i*.05,s,j*.1))*.0005));sharp(fixn(obj('taxi_belt_trim'+n,V,P,m['frame'],parent=E)),50)
        V=[];P=[];k=9
        for i,p in enumerate(L):
            q=noise.noise((i*.11,s*3,0));w=noise.noise((i*.5,s*3,2));gx=G(1.034);x0=p.x-.0095
            pr_=[(x0,1.0175),(x0+.0004,1.0250),(x0-.0016,1.0285+q*.0006),(gx+.0040,1.0318+q*.0010+w*.0004),(gx+.0011,1.0345+q*.0015+w*.0007),(gx+.0006,1.0335+q*.0015),(gx+.0024,1.0290+q*.001),(gx+.0050,1.0235),(gx+.0060,1.0175)]
            V+=[V3(a,p.y,b) for a,b in pr_]
            if i:b0=(i-1)*k;P+=[(b0+j,b0+(j+1)%k,b0+k+(j+1)%k,b0+k+j) for j in range(k)]
        o=fixn(obj('taxi_belt_seal'+n,V,P,m['rubber'],parent=E))
        if s==1:o.shape_key_add(name='Basis');kk=o.shape_key_add(name='drag');[setattr(kk.data[i],'co',v.co+V3(.0002,0,-.0016)*(1 if i%k in(3,4,5) else 0)) for i,v in enumerate(o.data.vertices)];kk.slider_min=-1

    V=[];P=[];S0=[];y=-.65
    while y<.085:
        r=min(.0036,.0010+rs.expovariate(900));ax,ay=lathe([(r*math.sin(a),r*.8*math.cos(a)) for a in np.linspace(.02,math.pi-.02,7)],10);c=V3(G(1.036)+.0016+r*.55,y,1.0352+r*.25);n0=len(V)
        for q in ax:V.append(c+V3(q.x*.8,q.y*(1+r*90),q.z));S0.append(c-V3(.001,0,.003))
        P+=[tuple(i+n0 for i in f) for f in ay];y+=r*2.1+(rs.expovariate(260) if rs.random()<.45 else 0)
    o=obj('taxi_belt_water',V,P,m['water'],parent=E);o.shape_key_add(name='Basis');kk=o.shape_key_add(name='dry');[setattr(kk.data[i],'co',S0[i]) for i in range(len(V))];kk.value=1

    ys=np.linspace(-.917,.90,230);t2=[v2(y,WTOP(y)) for y in ys];o2=offset(t2,-.0272,False);KEY=[(-.935,.772,-1.036,1.027),(-.775,.735,-.858,1.155),(-.63,.686,-.699,1.266),(-.49,.645,-.556,1.366),(-.355,.602,-.418,1.462),(-.30,.545,-.395,1.478),(-.22,.45,-.410,1.488),(-.13,.33,-.430,1.496),(-.06,.33,-.30,1.525),(0,.33,-.15,1.545),(.07,.33,0,1.555),(.3,.33,.3,1.560),(.93,.33,.93,1.543)]
    cv=[curve1([(k[0],k[i]) for k in KEY]) for i in(1,2,3)];R=[];IN=[]
    for i,p in enumerate(o2):
        q=max(0,min(1,(1.075-p.y)/.055));A=GP(p.x,p.y,.0075)+V3(.0125*q*q*(3-2*q),0,0);I=V3(*[c(p.x) for c in cv]);t=(o2[min(i+1,len(o2)-1)]-o2[max(i-1,0)]).normalized();up=V3(0,-t.y,t.x);nn=GN_(p.y);up=(up-nn*up.dot(nn)).normalized();L=(I-A).length;w=min(1,max(0,(p.x+.40)/.15));T1=((I-A).normalized()*.55+V3(-.6,0,-.16)).normalized().lerp(V3(-1,0,.05),w).normalized();T0=(up+nn*.30*(1-w)).normalized();r=[A-nn*.030-up*0,A-nn*.0025,A-nn*.0007+up*.0007]
        for k in range(17):u=k/16;r.append((A+up*.0025)*(2*u**3-3*u*u+1)+T0*L*.95*(u**3-2*u*u+u)+I*(3*u*u-2*u**3)+T1*L*.95*(u**3-u*u))
        r+=[r[-1]+V3(-.0015,0,-.002),r[-1]+V3(-.002,0,-.014)];R.append(r);IN.append(I)
    R=[[p+V3(-.004*k,-.022*k,-.030*k) for p in R[0]] for k in(2,1)]+R
    V,P=loft(R,False,False,False);pil=obj('taxi_pillar_roof',V,P,m['paint'],parent=E)
    mid=[A[2].lerp(A[0],.42)-(V3(0,0,.0035)) for A in R[2:]];V,P=tube(mid[::2],.0058,8);obj('taxi_door_weatherstrip',V,P,m['rubber'],parent=E)

    ed=[I for I,p in zip(IN,o2) if I.y<-.419 and p.x<-.34];ed=[ed[0]+V3(.02,-.03,-.026)]+ed;Zw=lambda x,y:1.213+.68*(y+.95)-.117*(y+.95)**2-.22*x*x;R=[];uv=[]
    for I in ed:xs=np.linspace(I.x-.002,.325,30);R.append([V3(x,I.y,Zw(x,I.y)) for x in xs]);uv+=[(min(I.x-x,(-.41-I.y)*1.25),I.y) for x in xs]
    dz=ed[-1].z-R[-1][0].z;V,P=loft(R,False,False,False);n=len(V);nw=V3(0,-.60,.80);V=V+[p-nw*.005 for p in V];k=30;nr=len(R);P=P+[tuple(reversed([i+n for i in f])) for f in P]+[(i*k,(i+1)*k,(i+1)*k+n,i*k+n) for i in range(nr-1)]+[((nr-1)*k+j,(nr-1)*k+j+1,(nr-1)*k+j+1+n,(nr-1)*k+j+n) for j in range(k-1)];ws=fixn(obj('taxi_windshield',V,P,m['wind'],uv=uv+uv,parent=E))
    ml=[I for I,p in zip(IN,o2) if p.x<-.135];NN=[(nw*.7+V3(.3,0,.25)).normalized()]*len(ml);V,P=sweep(ml,NN,[(-.0045,-.006),(-.0045,.0012),(-.002,.0028),(.004,.0026),(.0095,.0004),(.0105,-.004),(.008,-.006)],flip=False,wob=lambda i,j:(0,.0005*noise.noise((i*.2,j*.2,3)) if 0<j<5 else 0));fixn(obj('taxi_windshield_molding',V,P,m['rubber'],parent=E))

    a,b=V3(.70,-1.030,0),V3(.33,-1.006,0);pts=[a.lerp(b,i/40) for i in range(41)]
    for p in pts:p.z=Zw(p.x,p.y)+.006
    V,P=sweep(pts,[nw]*41,[(-.0006,-.0055),(-.0030,.002),(-.0045,.003),(-.0045,.0075),(.0045,.0075),(.0045,.003),(.0030,.002),(.0006,-.0055)]);fixn(obj('taxi_wiper_blade',V,P,m['rubber'],parent=E))
    ap=[V3(.66,-1.060,1.052)]+[pts[i]+nw*(.012+.010*math.sin(i/18*math.pi)) for i in range(4,22,2)];V,P=sweep(resample(ap,.01),[nw]*999,[(-.0065,0),(-.0060,.004),(.0060,.004),(.0065,0),(.0055,-.004),(-.0055,-.004)]);L=[(V,P,0)];v,p=lathe([(.0001,.018),(.010,.018),(.013,.014),(.013,-.02)],24,(.66,-1.062,1.045));L.append((v,p,0));V,P,M=merge(L);sharp(fixn(obj('taxi_wiper_arm',V,P,m['frame'],parent=E)),45)

    F=surf(Sb);cen=v2(-.075,.902);R=[]
    for s,d in((1.,.0022),(.985,.006),(.95,.014),(.86,.020),(.6,.022),(.25,.0225)):R.append([(lambda q:F(q.x,q.y)[0]-F(q.x,q.y)[1]*d)(cen+(q-cen)*s) for q in offset(hole,.0022)])
    V,P=loft(R,True,False,True);fixn(obj('taxi_handle_bowl',V,P,m['paint'],parent=E))
    V,P,_=panel(rounded([v2(-.166,.900),v2(.016,.900),v2(.017,.938),v2(-.167,.938)],[.007,.007,.012,.012],.003),lambda y,z:(F(y,z)[0]+F(y,z)[1]*(.0068+.0025*math.sin((y+.166)/.182*math.pi)-.0045*max(0,(z-.922)/.016)**2),F(y,z)[1]),.006,hem=.0035,flange=.0045);hx=Sb(-.075,.934)
    hd=obj('taxi_handle',V,P,m['plastic'],origin=(hx,-.075,.934),parent=E)
    c,nn=F(.034,.846);V,P,M=merge([(*lathe([(.0001,.0012),(.0040,.0012),(.0088,.0016),(.0094,.0010),(.0094,-.004)],40,c+nn*.0006,nn),0),(*rbox(c+nn*.0016,(.0012,.0012,.0085),.0003),1),(*lathe([(.0094,.0004),(.0118,.0012),(.0132,-.0005),(.0132,-.003)],40,c+nn*.0006,nn),2)]);sharp(fixn(obj('taxi_lock',V,P,[m['steel'],m['gap'],m['rubber']],mi=M,parent=E)),40)

    cx,cz=.947,1.118;R=[];SH=[(-.690,.1225,.0600),(-.6915,.1250,.0622),(-.700,.1290,.0655),(-.722,.1300,.0665),(-.7225,.1288,.0653),(-.7245,.1288,.0653),(-.7250,.1300,.0665),(-.750,.1280,.0650),(-.775,.1190,.0600),(-.795,.1020,.0500),(-.808,.0760,.0360),(-.814,.0420,.0190)]
    q=lambda y,a,b,dx=0,dz=0,e=3.4:[V3(cx+dx+x,y+.10*x*x/.0169*.12,cz+dz+z-.014*(x/.13)*(1 if x<0 else .2)*0) for x,z in se(a,b,e)]
    inn=[q(-.7120,.1180,.0555),q(-.7000,.1190,.0565),q(-.6905,.1200,.0575)];V,P=loft(inn+[q(y,a,b,(-.006*(i-6) if i>6 else 0),0) for i,(y,a,b) in enumerate(SH)],True,True,True);hs=sharp(fixn(obj('taxi_mirror_housing',V,P,m['plastic'],parent=E)),50)
    R=[]
    for u in np.linspace(0,1,12):p=V3(.790,-.765,1.082).lerp(V3(.862,-.762,1.098),u);w=1+1.2*(1-u)**4+.5*u**4;R.append([p+V3(0,a*.030*w,b*.0165*w) for a,b in se(1,1,2.8,28)])
    V,P=loft(R);fixn(obj('taxi_mirror_arm',V,P,m['plastic'],parent=E))

    poly=[v2(x,z) for x,z in se(.1135,.0515,3.6,72)];hit=v2(.052,.016);pcs=[poly]
    def cut(Q,a,d):
        n=v2(-d.y,d.x);A=[];B=[]
        for i,p in enumerate(Q):
            r=Q[(i+1)%len(Q)];s,t=(p-a).dot(n),(r-a).dot(n);(A if s>=0 else B).append(p)
            if s*t<0:x=p.lerp(r,s/(s-t));A.append(x);B.append(x)
        return [z for z in(A,B) if len(z)>2]
    r2=random.Random(5)
    for i in range(6):an=r2.uniform(0,math.pi) if i else .35;pcs=[z for Q in pcs for z in(cut(Q,hit+v2(r2.gauss(0,.002),r2.gauss(0,.002)),v2(math.cos(an),math.sin(an))) if i<3 or r2.random()<.75 else [Q])]
    for i in range(4):an=i*1.6+.4;r=.020;pcs=[z for Q in pcs for z in(cut(Q,hit+v2(math.cos(an),math.sin(an))*r,v2(-math.sin(an),math.cos(an))) if min((p-hit).length for p in Q)<.004 else [Q])]
    V=[];P=[];uv=[];bk=[]
    for Q in pcs:
        c=sum(Q,v2(0,0))/len(Q);tx,tz=r2.gauss(0,.006),r2.gauss(0,.006);n0=len(V)
        for p in Q:
            d=(c-p);p2=p+d.normalized()*min(.00022,d.length*.3);V.append(V3(p2.x,.0005+(p2.x-c.x)*tx+(p2.y-c.y)*tz,p2.y));uv.append((max(0,min((1-abs(p.x)/.1155)*.1155,(1-abs(p.y)/.053)*.053)),0))
        P.append(tuple(range(n0,n0+len(Q))))
        if len(Q)>2:
            a,b,c_=[V[i] for i in P[-1][:3]]
            if (b-a).cross(c_-a).y<0:P[-1]=P[-1][::-1]
    mg=obj('taxi_mirror_glass',[V3(p.x,p.y,p.z) for p in V],P,m['mirror'],smooth=False,uv=uv,parent=E);mg.location=(cx,-.7035,cz);mg.rotation_euler=(math.radians(-3),0,math.radians(20))
    V,P=loft([[V3(x,-.0005,z) for x,z in se(.1140,.0520,3.6)],[V3(x,-.006,z) for x,z in se(.1140,.0520,3.6)]]);o=obj('taxi_mirror_back',V,P,m['gap'],parent=mg)
    return dict(cowl=cowl,handle=hd,door=door,rd=rd,fen=fen,hood=hood,frame=fr,pil=pil,ws=ws,hs=hs,mg=mg,sail=sail,rg=rg,W=P3,mid=mid,ml=ml,pts=pts,F=F)
def wet(m,E,D):
    """render script"""
    rs=random.Random(11);pat=lambda p,s:.2+1.8*max(0,.45+noise.noise((p.y*s,p.z*s,p.x*s+4)))**2
    drops('taxi_drops_door',[D['door'],D['rd'],D['fen']],2300,1,filt=lambda p,n:pat(p,5)*(1+2*max(0,n.z))*(1 if p.z>.80 else .3) if n.x>.25 or n.z>.4 else 0,parent=E)
    drops('taxi_drops_body',[D['pil'],D['hood'],D['frame']],1700,2,filt=lambda p,n:pat(p,7)*(1 if p.x>.5 else .25) if n.x>.3 or n.z>.35 or n.y<-.5 else 0,parent=E)
    drops('taxi_drops_mirror',[D['hs'],D['sail']],620,3,filt=lambda p,n:pat(p,12)*(1 if n.z>-.4 else .2) if p.y<-.695 or p.x<.82 else 0,rmax=.0032,parent=E)
    drops('taxi_drops_mirror_glass',[D['mg']],130,4,rmin=.0005,rmax=.0036,mean=.0011,parent=E)
    drops('taxi_drops_windshield',[D['ws']],700,5,filt=lambda p,n:(3 if p.x>.60 else .5) if n.y<-.3 else 0,parent=E);drops('taxi_drops_rear_window',[D['rg']],380,6,filt=lambda p,n:pat(p,6) if n.x>.5 else 0,parent=E)
    W=D['W'];lo=[p+V3(.0055,0,.001) for p in W if p.z>1.06];B=crumbs(lo,rs,190,.0007,.0024,.0014)

    for c,k,s in((lo[int(len(lo)*.30)],26,.008),(lo[int(len(lo)*.80)],34,.010),(lo[-3],20,.010)):B+=[(c+V3(rs.gauss(0,.0012),rs.gauss(0,s),rs.gauss(0,s*.6)),rs.uniform(.0012,.0034),(.8,1.2,.9)) for _ in range(k)]
    blob('taxi_ice_seal',B,m['ice'],.0010,.30,300,1,E)
    L=[V3(Sb(y,1.022,False)-.0065,y,1.0262) for y in np.linspace(-.89,.92,80)];B=crumbs(L,rs,300,.0008,.0028,.0016)
    for y,k in((-.72,60),(-.60,26),(-.42,14),(.04,40),(.30,30),(.6,30)):B+=[(V3(Sb(y,1.022,False)-.007+rs.gauss(0,.003),y+rs.gauss(0,.018),1.027+abs(rs.gauss(0,.0025))),rs.uniform(.0015,.0045),(1,1.4,.7)) for _ in range(k)]
    blob('taxi_ice_belt',B,m['ice'],.0014,.30,260,2,E)
    g=lambda x,a,s:math.exp(-((x-a)/s)**2)

    snow('taxi_snow_shoulder',[D['door'],D['rd'],D['fen']],(.80,.884,-1.32,.93),.0021,.0055,lambda p,n:max(.62*g(p.y,-.93,.09),.55*g(p.y,-.68,.10),.58*g(p.y,.115,.03),.50*g(p.y,.55,.14),.60*g(p.y,-1.18,.12))+.10-1.4*max(0,.985-p.z)*10*.5-.5*max(0,(p.x-.862)/.02),m['snow'],3,42.,E,nzmin=.40)
    snow('taxi_snow_mirror',[D['hs']],(.82,1.075,-.812,-.692),.0021,.016,lambda p,n:1.02-1.5*abs((p.x-.947)/.135)**4-.9*g(p.y,-.692,.010)-1.6*max(0,.72-n.z),m['snow'],4,30.,E,nzmin=.35)
    snow('taxi_snow_cowl',[D['cowl'],D['ws'],D['hood'],D['fen']],(.335,.80,-1.16,-.985),.0030,.026,lambda p,n:.80*g(p.y,-1.045,.035)*(.45+.75*g(p.x,.70,.13))+.25*g(p.y,-1.09,.05),m['snow'],5,26.,E,nzmin=.3)
    snow('taxi_snow_handle',[D['handle']],(.86,.93,-.18,.03),.0016,.0045,lambda p,n:.66+.25*g(p.y,-.15,.04),m['snow'],6,70.,E)
    B=[]
    for _ in range(46):yy=rs.choice((rs.gauss(-.9,.12),rs.gauss(-.6,.12),rs.gauss(.3,.3)));z=rs.uniform(.99,1.016);r=.0007+rs.expovariate(900);F_=D['F'](max(-1.3,min(.92,yy)),z);B.append((F_[0]+F_[1]*r*.3,min(.0035,r),(1,1.2,.8)))
    blob('taxi_ice_crumbs',B,m['ice'],.0009,.3,300,9,E)
    B=[]
    for y0,g in((-1.032,1),(.1045,1)):
        for _ in range(130):z=rs.uniform(.60,1.0);y=y0+(.105 if y0<-1 else .0437)*(z-.572)+rs.gauss(0,.0012);B.append((V3(Sb(y,z,False)-rs.uniform(.001,.006),y,z),rs.uniform(.0010,.0026),(1,.8,1.5)))
    blob('taxi_ice_gaps',B,m['dice'],.0013,.3,260,6,E)
def cabin(m,E):
    """render script"""
    rs=random.Random(9);R=[]
    for y in np.linspace(-.90,.10,50):
        g=G(1.02);R.append([V3(x,y,z) for x,z in((g-.012,1.014),(g-.013,1.0225),(g-.022,1.027),(g-.050,1.026),(g-.072,1.018),(g-.083,1.000),(g-.088,.96),(g-.082,.90),(g-.070,.86),(g-.068,.70))])
    V,P=loft(R,False,False,False);obj('taxi_door_inner',V,P,m['trim'],parent=E)
    R=[[V3(x,y,1.500+.012*math.exp(-((y-.2)/.5)**2)-.118*x*x-.10*max(0,-.25-y)) for x in np.linspace(-.61,.612,30)] for y in np.linspace(-.42,.92,26)];V,P=loft(R,False,False,False);obj('taxi_headliner',V,P,m['liner'],parent=E)
    R=[]
    for z in np.linspace(.86,1.455,24):g=G(max(z,1.0));dy=.109*(z-1.028);R.append([V3(g-.045,.080+dy,z),V3(g-.060,.084+dy,z),V3(g-.064,.10+dy,z),V3(g-.064,.158+dy,z),V3(g-.060,.172+dy,z),V3(g-.045,.176+dy,z)])
    V,P=loft(R,False,False,False);L=[(V,P,0)];sharp(obj('taxi_bpillar_inner',V,P,m['trim'],parent=E),50)

    pts=[V3(G(1.34)-.074,.150,1.34).lerp(V3(.66,.10,.80),u)+V3(-.012*math.sin(u*3.1),0,0) for u in np.linspace(0,1,40)];V=[];P=[];uv=[]
    for i,p in enumerate(pts):
        a=.12*math.sin(i*.12);w=V3(math.sin(a)*.4,math.cos(a),.1).normalized()*.0235
        for s in(-1,1):V.append(p+w*s);uv.append((s*.0235,i*.014))
        if i:P.append((2*i-2,2*i-1,2*i+1,2*i))
    o=obj('taxi_seatbelt',V,P,m['belt'],uv=uv,parent=E);q=o.modifiers.new('t','SOLIDIFY');q.thickness=.0013;V,P=tube([V3(G(1.345)-.072,.150+.034*math.cos(a),1.35+.013*math.sin(a)) for a in np.linspace(0,2*math.pi,24)[:-1]],.0035,8,True);obj('taxi_belt_ring',V,P,m['steel'],parent=E)

    R=[]
    for x in np.linspace(-.62,.735,70):
        hump=.045*math.exp(-((x-.37)/.17)**4)
        R.append([V3(x,y,z) for y,z in((-1.045,.955),(-1.02,.995),(-.95,1.012),(-.82,1.020),(-.70,1.030+hump*.7),(-.635,1.030+hump),(-.600,1.020+hump),(-.592,1.004+hump),(-.600,.992+hump),(-.640,.975+hump*.7),(-.645,.955),(-.610,.935),(-.585,.90),(-.585,.70))])
    V,P=loft(R,False,False,False);obj('taxi_dash',V,P,m['trim'],parent=E)
    V=[];P=[]
    for c in(.29,.37,.45):v,p=lathe([(.0001,0),(.030,0)],32,(c,-.632,1.002),V3(0,.95,.3));P+=[tuple(i+len(V) for i in f) for f in p];V+=v
    obj('taxi_gauges',V,P,m['gauge'],parent=E)

    c=V3(.37,-.415,.925);ax=V3(0,.88,.475).normalized();M=ax.to_track_quat('Z','Y').to_matrix();ring=[c+M@V3(.188*math.cos(a),.188*math.sin(a),0) for a in np.linspace(0,2*math.pi,97)[:-1]];V,P=tube(ring,.0135,14,True,rf=lambda i:1+.05*noise.noise((i*.5,0,0))+(.08 if 18<i<27 else 0));L=[(V,P,0)]
    for f,n in((P,0),):L[0]=(V,P,0)
    for a in(-.25,math.pi+.25,-math.pi/2):d=M@V3(math.cos(a),math.sin(a),0);V,P=tube([c-ax*.03+d*.05,c-ax*.02+d*.12,c+d*.183],.011,10);L.append((V,P,0))
    L.append((*lathe([(.0001,-.012),(.055,-.014),(.074,-.024),(.078,-.045),(.05,-.09)],40,c,ax),0));V,P,M_=merge(L);obj('taxi_steering_wheel',V,P,m['seat'],parent=E)

    R=[]
    for u in np.linspace(0,1,26):z=.60+.575*u;w=.255-.030*u-.09*max(0,(u-.86)/.14)**2;t=.075-.012*u-.045*max(0,(u-.86)/.14)**2;y=.055+.115*u;R.append([V3(.365+x+(.004*noise.noise((x*9,z*9,1))),y+yy-.018*math.cos(x/.25*2.2)*(yy<0)+.004*noise.noise((x*14,z*14,5)),z) for x,yy in se(w,t,3.2,64)])
    V,P=loft(R);obj('taxi_seat_back',V,P,m['seat'],parent=E);R=[]
    for u in np.linspace(-1,1,16):s=(1-abs(u)**3.2)**(1/3.2)+.02;R.append([V3(.365+x*s,.178+y*s,1.238+.052*u) for x,y in se(.130,.046,3,48)])
    V,P=loft(R);v,p=tube([V3(.31,.172,1.15),V3(.31,.176,1.21)],.006,10);V2,P2,M2=merge([(V,P,0),(v,p,1),([q+V3(.11,0,0) for q in v],p,1)]);obj('taxi_headrest',V2,P2,[m['seat'],m['steel']],mi=M2,parent=E)
    R=[[V3(.365+x,-.16+.30*(u-.5)*1.7,.63+z+.03*math.sin(u*3)) for x,z in se(.255,.07,3,40)] for u in np.linspace(0,1,14)];V,P=loft(R);obj('taxi_seat_base',V,P,m['seat'],parent=E)
    T=[V3(.365+.215+dx*.045,.118+.006*j-.080+.020*abs(dx),1.02+j*.012) for j in range(9) for dx in(-1,-.33,.33,1)];obj('taxi_seat_tape',T,[(j*4+k,j*4+k+1,j*4+k+5,j*4+k+4) for j in range(8) for k in range(3)],m['tape'],parent=E)

    V,P=rbox((-.01,.262,1.195),(1.20,.006,.47),.001);obj('taxi_partition_plexi',V,P,m['plexi'],parent=E);L=[rbox((-.01,.262,1.440),(1.22,.022,.022),.003),rbox((-.01,.262,.955),(1.26,.022,.028),.003),rbox((.592,.262,1.19),(.022,.022,.50),.003),rbox((-.02,.262,1.19),(.018,.026,.49),.003),rbox((-.01,.262,.72),(1.26,.020,.46),.004),rbox((.10,.246,1.02),(.19,.03,.09),.004)]
    for x in np.linspace(-.55,.55,12):
        for z in(1.440,.955):L.append(lathe([(.0001,.0045),(.004,.004),(.0062,.0012),(.0062,0)],6,(x,.251,z),V3(0,-1,0)))
    V,P,M_=merge([(a,b,0) for a,b in L]);sharp(obj('taxi_partition_frame',V,P,m['frame'],parent=E),40)

    V,P=rbox((.045,-.402,1.392),(.250,.020,.062),.009,Euler((-.12,0,.18)),4);L=[(V,P,0)];v,p=rbox((.045+.0025,-.3908,1.3933),(.238,.0012,.050),.0004,Euler((-.12,0,.18)));L.append((v,p,1));v,p=tube([V3(.04,-.412,1.40),V3(.04,-.432,1.43),V3(.04,-.440,1.475)],.006,10);L.append((v,p,0));V,P,M_=merge(L);sharp(obj('taxi_inside_mirror',V,P,[m['plastic'],m['mirror']],mi=M_,parent=E),40)

    mt=V3(.055,-.520,1.115);V,P=rbox((0,0,0),(.176,.066,.058),.006,None,4);L=[(V,P,0),(*rbox((0,.0325,.003),(.150,.003,.036),.0008),1)]
    for i in range(4):L.append((*rbox((-.045+i*.030,.0335,-.0215),(.018,.004,.0075),.0012),2))
    L.append((*tube([V3(0,0,-.028),V3(0,-.01,-.06),V3(0,-.05,-.115)],.007,12),0));V,P,M_=merge(L);b=sharp(obj('taxi_meter',V,P,[m['plastic'],m['gap'],m['lid']],mi=M_,parent=E),40);b.location=mt;b.rotation_euler=(0,0,-.22)
    seg=[(0,1,0),(1,.5,1),(1,-.5,1),(0,-1,0),(-1,-.5,1),(-1,.5,1),(0,0,0)];V=[];P=[]
    for d in range(4):
        for sx,sz,ver in seg:
            c=V3(.048-d*.032-sx*.0082,.0346,.004+sz*.0118);n0=len(V);h,w=.0050 if ver else .0070,.00165;A=[(-h,0),(-h+w,w),(h-w,w),(h,0),(h-w,-w),(-h+w,-w)]
            for a,b_ in A:
                x,z=(b_,a) if ver else (a,b_);V.append(c+V3(x+z*-.10,0,z))
            P.append(tuple(range(n0,n0+6)))
        v,p=lathe([(.0001,0),(.0017,0)],10,c+V3(-.0085,0,-.0118),V3(0,1,0));n0=len(V);V+=v;P.append(tuple(n0+2*i+1 for i in range(10)))
    o=obj('taxi_meter_digits',V,P,[m['led'],m['ledoff']],smooth=False,parent=b)
    for p in o.data.polygons:
        if p.normal.y<0:p.flip()
    meter('1240')

    at=V3(.152,-.388,1.392);out=[(0,0),(.013,-.018),(.008,-.0195),(.0205,-.038),(.0125,-.040),(.028,-.060),(.0165,-.0625),(.0355,-.086),(.0055,-.088),(.0055,-.101),(.013,-.105),(.013,-.112)];pl=[v2(a,b) for a,b in out]+[v2(-a,b) for a,b in out[:0:-1]];pl=[p+v2(0,-.085) for p in pl];pl=rounded(pl,.0012,.0016);bend=lambda x,z:V3(x,.0022*math.sin((z+.14)*26)+x*x*2.2,z)
    pu=lambda x,z:((x+.040)/.080,(z+.200)/.118);a=panel(pl,lambda x,z:(bend(x,z),V3(0,1,0)),.004,hem=.0003,flange=.0006,uvf=pu);b=panel(pl,lambda x,z:(bend(x,z)-V3(0,.0016,0),V3(0,-1,0)),.004,hem=.0003,flange=.0002,uvf=lambda x,z:pu(-x,z))
    A=[(a[0],a[1],0),(b[0],b[1],0)];cd=[V3(.004*math.sin(u*math.pi),0,.004-u*.094) for u in np.linspace(0,1,24)]+[V3(-.003*math.sin(u*math.pi),.001,-.090+u*.094) for u in np.linspace(0,1,24)[1:-1]];cd=[p+V3(0,.0,0) for p in cd];v,p=tube(cd,.0007,6,True);A.append((v,p,1));V,P,M_=merge(A);o=obj('taxi_pine',V,P,[m['pine'],m['cordw']],mi=M_,uv=a[2]+b[2]+[(0,0)]*len(v),parent=E);o.location=at;o.rotation_euler=(0,0,math.radians(118));o['rest']=list(o.rotation_euler)

    L=[];n=27;path=[]
    for i in range(n):u=i/n*2*math.pi;path.append(V3(.026*math.sin(u)*(1+.25*math.sin(u/2)**2),.004*math.sin(u*2),-.086+.090*math.cos(u)))
    path=resample(path,.0111,True)
    for i,p in enumerate(path):
        t=(path[(i+1)%len(path)]-path[i-1]).normalized();r=.0054*(1+.06*noise.noise((i*3.3,1,1)));L.append((*lathe([(.0011,-r*.93),(.0026,-r*.88),(r*.72,-r*.66),(r*.96,-r*.25),(r*.97,r*.2),(r*.75,r*.63),(.0026,r*.88),(.0011,r*.93)],18,p,t),0))
    L.append((*tube(path,.0009,6,True),1));lo=min(path,key=lambda p:p.z);L.append((*lathe([(.0012,.010),(.0055,.007),(.0078,0),(.0055,-.007),(.0012,-.010)],20,lo+V3(0,0,-.017)),0))
    for i in range(46):a=rs.random()*6.28;r=rs.uniform(.0005,.0034);b0=lo+V3(math.cos(a)*r*.6,math.sin(a)*r*.6,-.026);L.append((*tube([b0,b0+V3(math.cos(a)*r*.9,math.sin(a)*r*.9,-.016),b0+V3(math.cos(a)*r*(1.6+rs.random()),math.sin(a)*r*1.8,-.034-rs.random()*.004)],.0004,4),1))
    V,P,M_=merge(L);o=obj('taxi_beads',V,P,[m['wood'],m['cord']],mi=M_,parent=E);o.location=at+V3(-.046,-.006,-.004);o.rotation_euler=(0,0,math.radians(100));o['rest']=list(o.rotation_euler)

    ax_=[(rs.uniform(0,6.28),rs.uniform(9,38),rs.uniform(0,9),rs.uniform(.3,1)) for _ in range(16)]
    def cr(u,v,s):
        h=0
        for a,f,p,w in ax_:q=(math.cos(a)*u+math.sin(a)*v)*f+p+s*2.1+.8*noise.noise((u*9,v*9,s));h+=w/f*(abs((q%2)-1)-.5)
        return h*.20
    V=[];P=[];uv=[];nx,ny=90,64
    for lay in range(3):
        n0=len(V)
        for i in range(nx+1):
            for j in range(ny+1):
                u,v=i/nx*.29,j/ny*.200;k=v/.2;z=.006+lay*.0095*(1-.7*(k<.06))+cr(u,v,lay)*(1+.35*lay)+.030*max(0,(u-.20)/.09)**2*(1+lay*.35)+.012*math.sin(k*math.pi)*lay*.5;V.append(V3(u-.145+cr(v,u,lay+5)*.35,v-.10+cr(u,v,lay+8)*.35,z+.001));uv.append((u/.29,1-(v/.2)*.45-.02 if lay<2 else .98-(1-k)*.48))
        P+=[(n0+i*(ny+1)+j,n0+(i+1)*(ny+1)+j,n0+(i+1)*(ny+1)+j+1,n0+i*(ny+1)+j+1) for i in range(nx) for j in range(ny)]
    o=obj('taxi_newspaper',V,P,m['paper'],uv=uv,parent=E);o.location=(.45,-.800,1.046);o.rotation_euler=(0,0,math.radians(196))

    H=.108;pf=[(.0001,.004),(.0265,.004),(.0278,0),(.0292,.0005),(.0292,.004)]+[(.0292+(.0418-.0292)*u,.004+(H-.004)*u) for u in np.linspace(0,1,20)]+[(.0432,H+.0008),(.0436,H+.0022),(.0426,H+.0034),(.0412,H+.0022),(.0406,H-.004),(.0290,.012),(.0001,.012)]
    V,P=lathe(pf,96);uv=[((i//len(pf))/96*2%1.0001,max(0,min(1,v.z/H))) for i,v in enumerate(V)]
    for i,v in enumerate(V):d=.0016*math.exp(-((v.z-.060)/.02)**2)*(noise.noise((v.x*40,v.y*40,2))-.4);v.x+=v.x/.035*d;v.y+=v.y/.035*d
    k=len(pf);keep=[(V,P,0)];lid=[(.0001,H+.0065),(.030,H+.0065),(.033,H+.0060),(.0345,H+.0082),(.0350,H+.0125),(.0362,H+.0138),(.0385,H+.0138),(.0398,H+.0120),(.0404,H+.0050),(.0445,H+.0040),(.0452,H+.0015),(.0446,H-.0025),(.0432,H-.003)];v,p=lathe(lid,96);keep.append((v,p,1));v2_,p2=rbox((.026,0,H+.0068),(.004,.012,.0012),.0006);keep.append((v2_,p2,2))
    V2,P2,M_=merge(keep);o=sharp(obj('taxi_cup',V2,P2,[m['cup'],m['lid'],m['gap']],mi=M_,uv=uv+[(0,0)]*(len(v)+len(v2_)),parent=E),50);o.location=(.6735,-.335,1.004);o.rotation_euler=(.03,-.02,2.2)
    c=V3(.6735,-.335,1.045);L=[(*tube([c+V3(.0425*math.cos(a),.0425*math.sin(a),0) for a in np.linspace(0,2*math.pi,49)[:-1]],.0035,8,True),0)]
    for a in(.3,-.3):L.append((*tube([c+V3(.0425*math.cos(a),.0425*math.sin(a),0),c+V3(.055,.05*math.sin(a),0),V3(G(1.03)-.055,c.y+.06*math.sin(a),1.034),V3(G(1.03)-.012,c.y+.06*math.sin(a),1.034)],.003,8),0))
    V,P,_=merge(L);obj('taxi_cup_holder',V,P,m['plastic'],parent=E)

def nose(m,E):
    """render script"""
    TH=[-10,0,10,20,30,40,50,60,70,80,90,100];tb={.29:[.50,.50,.50,.512,.538,.572,.588,.568,.546,.532,.53,.53],.32:[.527,.511,.509,.521,.547,.582,.6,.579,.557,.541,.54,.54],.36:[.548,.529,.527,.54,.568,.605,.62,.597,.571,.556,.555,.555],.44:[.62,.6,.594,.603,.625,.65,.651,.622,.591,.574,.573,.573],.52:[.625,.61,.6,.609,.631,.6565,.654,.619,.589,.574,.573,.573],.56:[.623,.612,.605,.614,.637,.662,.659,.624,.594,.58,.58,.58],.61:[.615,.606,.600,.609,.632,.657,.655,.621,.592,.579,.579,.579]}
    tc={.62:[.545,.527,.511,.53,.552,.585,.603,.597,.578,.569,.571,.575],.66:[.54,.522,.51,.513,.533,.566,.589,.59,.572,.563,.569,.573],.70:[.54,.522,.505,.505,.527,.558,.584,.587,.57,.562,.566,.571],.74:[.522,.505,.498,.492,.515,.549,.571,.576,.562,.555,.561,.566],.77:[.512,.494,.488,.477,.498,.532,.555,.561,.549,.549,.554,.56],.80:[.508,.49,.472,.450,.463,.492,.527,.536,.53,.531,.546,.553],.84:[.456,.435,.423,.396,.385,.405,.436,.476,.488,.499,.518,.53]}
    def field(T):
        zs=sorted(T);cs=[curve1(list(zip(TH,T[z]))) for z in zs]
        TA=np.arange(-10,100.01,.5);ZA=np.arange(zs[0]-.03,zs[-1]+.03,.002);M_=np.array([[c(t) for c in cs] for t in TA]);T_=np.array([[q(z) for z in ZA] for q in(curve1(list(zip(zs,r))) for r in M_.tolist())])
        def g(th,z):
            a=min(max((th+10)/.5,0),len(TA)-1.001);b=min(max((z-ZA[0])/.002,0),len(ZA)-1.001);i,j=int(a),int(b);a-=i;b-=j;return float((T_[i,j]*(1-a)+T_[i+1,j]*a)*(1-b)+(T_[i,j+1]*(1-a)+T_[i+1,j+1]*a)*b)
        return g
    Rb,Rh=field(tb),field(tc);K_=.55;C=V3(.30,-2.05,0)
    def pt(th,z,r):a=math.radians(th);return C+V3(r*math.sin(a),-r*math.cos(a),z)
    def Fh(off=0,rib=None):
        def F(u,z):
            t=math.degrees(u/K_);p=pt(t,z,Rh(t,z));a=pt(t+.6,z,Rh(t+.6,z))-pt(t-.6,z,Rh(t-.6,z));b=pt(t,z+.004,Rh(t,z+.004))-pt(t,z-.004,Rh(t,z-.004));n=a.cross(b).normalized();return p+n*(off+(rib(u,z) if rib else 0)),n
        return F
    U=lambda t:math.radians(t)*K_
    L0=rounded([v2(U(12.6),.638),v2(U(79.3),.638),v2(U(82.6),.7775),v2(U(14.6),.7775)],[.008,.010,.018,.014],.005);h1=offset(L0,.0028)
    V,P,uv=panel(rounded([v2(U(5),.612),v2(U(97),.612),v2(U(97),.850),v2(U(5),.850)],.004,.007),Fh(),.009,[h1],hem=.0018,flange=.018);fa=obj('taxi_headlight_surround',V,P,m['paint'],parent=E)

    a=panel(L0,Fh(-.0008),.008,hem=.0022,flange=.0008);b=panel(L0,lambda u,z:(Fh(-.0042)(u,z)[0],-Fh()(u,z)[1]),.010,hem=.0003,flange=.0002);V,P,_=merge([(a[0],a[1],0),(b[0],b[1],0)]);lens=obj('taxi_headlight_lens',V,P,m['lens'],parent=E);bm=bmesh.new();bm.from_mesh(lens.data);bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=.00025);bmesh.ops.recalc_face_normals(bm,faces=bm.faces);bm.to_mesh(lens.data);bm.free()

    bx,bz,rr=.585,.7075,.0570;yA=-2.352;f=.0185
    def solve(x,z,d):
        lo,hi=5.,80.
        for _ in range(28):
            t=(lo+hi)/2;q=pt(t,z,Rh(t,z)-d)
            if q.x<x:lo=t
            else:hi=t
        return t
    D_=.026;N_=96;rim=[];hc=[]
    for i in range(N_):a_=2*math.pi*i/N_;x,z=bx+rr*math.cos(a_),bz+rr*math.sin(a_);t=solve(x,z,D_);hc.append(v2(U(t),z));rim.append(pt(t,z,Rh(t,z)-D_))
    V,P,_=panel(offset(L0,-.004),Fh(-D_),.012,[hc],hem=.0015,flange=.012);obj('taxi_headlight_bezel',V,P,m['refl'],parent=E)
    R=[rim];
    for k in range(1,5):u=k/4;R.append([p.lerp(V3(p.x,yA-rr*rr/(4*f),p.z),u) for p in rim])
    for r in np.linspace(rr*.985,.011,22):R.append([V3(bx+r*math.cos(2*math.pi*i/N_),yA-r*r/(4*f)-.00055*abs(math.sin(i*math.pi/6))*(r/rr),bz+r*math.sin(2*math.pi*i/N_)) for i in range(N_)])
    V,P=loft(R,True,False,False);bowl=obj('taxi_headlight_reflector',V,P,m['refl'],parent=E);fo=V3(bx,yA-f,bz)
    V,P,M_=merge([(*lathe([(.0001,.034),(.004,.033),(.0072,.029),(.0080,.022),(.0080,-.016)],24,fo,V3(0,-1,0)),0)]);obj('taxi_headlight_capsule',V,P,m['glass_in'],parent=E)
    V,P=lathe([(.0001,.040),(.0075,.0395),(.0095,.036),(.0098,.026),(.0090,.026)],32,fo,V3(0,-1,0));ap,bp=tube([fo+V3(0,-.036,-.009),fo+V3(0,-.02,-.016),fo+V3(0,.012,-.015)],.0011,6);V,P,M_=merge([(V,P,0),(ap,bp,0),(*lathe([(.0001,.0),(.013,.0),(.015,-.006),(.02,-.02)],24,fo+V3(0,.015,0),V3(0,-1,0)),1)]);obj('taxi_headlight_cap',V,P,[m['steel'],m['gap']],mi=M_,parent=E)
    fil=lambda c:tube([c+V3(-.0028,0,0)]+[c+V3(-.0028+.0056*k/20,.0006*math.cos(k*2.),.0006*math.sin(k*2.)) for k in range(21)],.00045,5)
    V,P=fil(fo);obj('taxi_filament_high',V,P,m['fil_hi'],parent=E);V,P=fil(fo+V3(0,-.0085,.0022));obj('taxi_filament_low',V,P,m['fil_lo'],parent=E)

    q=rounded([v2(U(52),.650),v2(U(76.5),.650),v2(U(79),.765),v2(U(52),.765)],.006,.004);rib=lambda u,z:.0016*abs(math.sin(u/.0055*math.pi))+.0006*math.cos(z/.006*math.pi*2)
    a=panel(q,Fh(-.012,rib),.0028,hem=.001,flange=.004);obj('taxi_turn_lens',a[0],a[1],m['amber'],parent=E);p=pt(66,.708,Rh(66,.708)-.0215);V,P=lathe([(.0001,.007),(.004,.006),(.0055,.002),(.0055,-.004)],20,p,V3(math.sin(1.15),-math.cos(1.15),0));obj('taxi_turn_bulb',V,P,m['turn'],parent=E)

    R=[];ths=np.linspace(4,91,150)
    sec=[(.634,'h',-.030),(.6335,'h',-.004),(.6315,'m',.10),(.6300,'m',.45),(.6275,'m',.80),(.6215,'b',-.0055),(.6130,'b',-.0012)]+[(z,'b',0) for z in np.linspace(.605,.535,12)]+[(.5310,'b',-.0006),(.5295,'b',-.0040),(.5245,'b',-.0045),(.5230,'b',-.0008),(.5190,'b',0)]+[(z,'b',0) for z in np.linspace(.510,.335,24)]+[(.322,'b',-.002),(.312,'b',-.008),(.306,'b',-.018),(.303,'b',-.040),(.302,'b',-.070)]
    for t in ths:
        r=[]
        for z,k,d in sec:
            A=Rb(t,min(max(z,.29),.61));B=Rh(t,.634);q=B+d if k=='h' else B+(A-B)*d if k=='m' else A+d;dn=.011*math.exp(-((t-33)/6.5)**2-((z-.44)/.045)**2)+.004*math.exp(-((t-58)/4)**2-((z-.57)/.03)**2)
            r.append(pt(t,z-.0035*math.sin((t-4)/87*math.pi)*(z>.6)*0,q-dn+.0008*noise.noise((t*.12,z*14,3))))
        R.append(r)
    V,P=loft(R,False,False,False);bp_=obj('taxi_bumper_corner',V,P,m['bumper'],parent=E);cp=[];r1=random.Random(8);t,z=38.,.61
    while z>.47:cp.append(pt(t,z,Rb(t,z)-.011*math.exp(-((t-33)/6.5)**2-((z-.44)/.045)**2)+.0003));z-=.006;t+=r1.gauss(.12,.35)
    V=[];P=[]
    for i,p in enumerate(cp):w=.0011*math.sin((i+.5)/len(cp)*math.pi)**.7+.0001;V+=[p-V3(w,w*.6,0),p+V3(w,w*.6,0)];P+=[(2*i-2,2*i-1,2*i+1,2*i)] if i else []
    obj('taxi_bumper_crack',V,P,m['gap'],parent=E)

    rs=random.Random(21);B=[]
    for i in range(520):
        t=min(90,max(30,rs.gauss(74,13)));z=.303+abs(rs.gauss(0,.030))*(.4+(t-30)/60);r=rs.uniform(.004,.011)*(.6+(t-30)/90);B.append((pt(t,z,Rb(t,min(max(z,.29),.6))-r*.25-(.012 if z<.312 else 0)),r,(1,1,1.1)))
    ic=[]
    for i in range(34):
        t=rs.uniform(36,90);l=rs.choice((.018,.03,.045,.07,.10))*rs.uniform(.7,1.2);r0=.0026+l*.055;n=int(l/.0032)
        for k in range(n):u=k/n;B.append((pt(t,.305-l*u,Rb(t,.30)-.018)+V3(.0016*noise.noise((k*.4,i,0)),l*u*.16+.0016*noise.noise((k*.4,i,5)),0),r0*(1-u)**.8+.0011,(1,1,1.25)))
    blob('taxi_ice_bumper',B,m['dice'],.0029,.20,100,7,E,4)
    snow('taxi_snow_bumper',[bp_,fa],(.34,.90,-2.72,-2.05),.0028,.017,lambda p,n:(.72-.5*max(0,(p.x-.62)/.2)) if .60<p.z<.6345 else -1,m['snow'],8,24.,E,nzmin=.35)
    drops('taxi_drops_nose',[lens,fa,bp_],1300,9,filt=lambda p,n:(2 if .638<p.z<.777 else .6)*(.3+1.6*max(0,.4+noise.noise((p.x*8,p.y*8,p.z*8)))) if n.y<-.1 or n.x>.3 else 0,parent=E)

def breath_group(m):
    """render script"""
    rs=random.Random(88);N=9000;NPUF=5;me=bpy.data.meshes.new('taxi_breath');me.from_pydata([(0,0,0)]*N,[],[]);A={k:[] for k in('tb','rho','az','kind','r1','sd','dy','dz','far')};PU=[(0,0,-.02,1.0),(.17,.10,.05,.80),(.36,-.13,-.06,1.12),(.58,.05,.04,.92),(.80,-.06,-.01,1.05)]
    for i in range(N):
        b,dy,dz,fa=PU[rs.choices(range(NPUF),(1.3,.8,1.3,1,1.1))[0]];tr=rs.random()<.40;A['tb'].append(b+rs.random()*(.20 if tr else .055));A['rho'].append(rs.random()**.6);A['az'].append(rs.random()*2*math.pi);A['kind'].append(1. if tr else 0.);A['r1'].append(rs.random());A['sd'].append(b*37.7);A['dy'].append(dy);A['dz'].append(dz);A['far'].append(fa)
    for k,v in A.items():me.attributes.new(k,'FLOAT','POINT').data.foreach_set('value',v)
    o=O.new('taxi_breath',me);COL.objects.link(o)
    g=bpy.data.node_groups.new('taxi_breath','GeometryNodeTree');I=g.interface;I.new_socket('Geometry',in_out='INPUT',socket_type='NodeSocketGeometry');I.new_socket('Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
    for n,d in(('Start',100000.),('Duration',48.),('Strength',1.),('FPS',30.),('Voxel',.009),('Breeze',.05)):I.new_socket(n,in_out='INPUT',socket_type='NodeSocketFloat').default_value=d
    mt=I.new_socket('Material',in_out='INPUT',socket_type='NodeSocketMaterial');L=g.links;nn=g.nodes.new;gi=nn('NodeGroupInput');go=nn('NodeGroupOutput');G_={s.name:s for s in gi.outputs if s.name}
    def put(i,v):
        if isinstance(v,bpy.types.NodeSocket):L.new(v,i)
        else:i.default_value=v
    def M(op,a,b=None,c=None,cl=False):
        x=nn('ShaderNodeMath');x.operation=op;x.use_clamp=cl
        for i,v in enumerate((a,b,c)):
            if v is not None:put(x.inputs[i],v)
        return x.outputs[0]
    add=lambda a,b:M('ADD',a,b);sub=lambda a,b:M('SUBTRACT',a,b)
    def mul(a,*b):
        for q in b:a=M('MULTIPLY',a,q)
        return a
    ex=lambda x:M('EXPONENT',x);at=lambda n:(lambda x:(setattr(x.inputs[0],'default_value',n),next(s for s in x.outputs if s.enabled))[1])(nn('GeometryNodeInputNamedAttribute'))
    def vec(a,b,c):
        x=nn('ShaderNodeCombineXYZ');[put(x.inputs[i],v) for i,v in enumerate((a,b,c))];return x.outputs[0]
    def VM(op,a,b=None,s=None):
        x=nn('ShaderNodeVectorMath');x.operation=op;put(x.inputs[0],a)
        if b is not None:put(x.inputs[1],b)
        if s is not None:put(x.inputs['Scale'],s)
        return x.outputs[0]
    t=M('DIVIDE',sub(nn('GeometryNodeInputSceneTime').outputs['Frame'],G_['Start']),G_['FPS']);dur=M('DIVIDE',G_['Duration'],G_['FPS']);af=M('MAXIMUM',sub(t,dur),0.);tw=add(M('MINIMUM',t,dur),add(mul(sub(1.,ex(mul(af,-5.))),.075),mul(af,.045)))
    tb=mul(at('tb'),M('MINIMUM',dur,1e9));bt=mul(at('tb'),dur);k=sub(tw,bt);S_=G_['Strength'];s=mul(at('far'),M('POWER',S_,.6),.86,sub(1.,ex(mul(M('MAXIMUM',k,0.),-2.7))));kind=at('kind');rho=at('rho');az=at('az')
    r=add(.022,mul(s,.30));wind_=mul(M('LOGARITHM',add(1.,M('DIVIDE',s,.045)),2.71828),sub(2.9,mul(rho,2.0)));mi_=mul(r,.62,rho);ra=add(mul(r,.62),mul(mi_,M('COSINE',wind_)));xa=add(s,mul(mi_,1.15,M('SINE',wind_)))
    rb=mul(r,.50,M('SQRT',at('r1')),rho);xb=mul(s,add(.12,mul(at('r1'),.88)));lerp=lambda a,b,f:add(mul(a,sub(1.,f)),mul(b,f));X=lerp(xa,xb,kind);RR=lerp(ra,rb,kind);Y=add(mul(RR,M('COSINE',az)),mul(X,at('dy')));Z=add(mul(RR,M('SINE',az),.92),mul(X,at('dz')));p=vec(X,Y,Z)
    def tur(sc,amp,w):
        x=nn('ShaderNodeTexNoise');x.noise_dimensions='4D';L.new(VM('ADD',p,vec(at('sd'),0.,0.)),x.inputs['Vector']);put(x.inputs['W'],w);x.inputs['Scale'].default_value=sc;x.inputs['Detail'].default_value=2.;return VM('SCALE',VM('SUBTRACT',x.outputs['Color'],(.5,.5,.5)),None,amp)
    kk=M('MAXIMUM',k,0.);p=VM('ADD',p,tur(4.2,add(.012,mul(s,.52)),mul(kk,.9)));p=VM('ADD',p,tur(13.,add(.006,mul(s,.17)),mul(kk,1.8)));p=VM('ADD',p,tur(36.,add(.002,mul(s,.050)),mul(kk,2.6)))
    p=VM('ADD',p,vec(mul(af,G_['Breeze'],.4),mul(af,G_['Breeze'],-1.),add(mul(kk,kk,.022),mul(af,.030))))
    sp=nn('GeometryNodeSetPosition');L.new(G_['Geometry'],sp.inputs[0]);L.new(p,sp.inputs['Position']);de=nn('GeometryNodeDeleteGeometry');bad=nn('FunctionNodeBooleanMath');bad.operation='OR';c1=nn('FunctionNodeCompare');c1.operation='LESS_THAN';L.new(k,c1.inputs[0]);c1.inputs[1].default_value=.004;c2=nn('FunctionNodeCompare');c2.operation='GREATER_THAN';L.new(add(mul(M('MAXIMUM',sub(k,.55),0.),.45),mul(af,.42)),c2.inputs[0]);L.new(at('r1'),c2.inputs[1]);L.new(c1.outputs[0],bad.inputs[0]);L.new(c2.outputs[0],bad.inputs[1]);L.new(sp.outputs[0],de.inputs[0]);L.new(bad.outputs[0],de.inputs['Selection'])
    rad=add(.0075,add(mul(s,.026),mul(af,.012)));mp=nn('GeometryNodeMeshToPoints');L.new(de.outputs[0],mp.inputs[0]);L.new(rad,mp.inputs['Radius']);pv=nn('GeometryNodePointsToVolume')
    try:pv.resolution_mode='VOXEL_SIZE'
    except Exception:put(next(i for i in pv.inputs if 'esolution' in i.name),'Size')
    L.new(mp.outputs[0],pv.inputs[0]);L.new(G_['Voxel'],pv.inputs['Voxel Size']);L.new(rad,pv.inputs['Radius']);put(pv.inputs['Density'],mul(S_,ex(mul(af,-1.25))));sm=nn('GeometryNodeSetMaterial');L.new(pv.outputs[0],sm.inputs[0]);L.new(G_['Material'],sm.inputs['Material']);L.new(sm.outputs[0],go.inputs[0])

    t_=NT('breath_vapor');P=t_.tc();x=t_.sep(P)[0];at_=t_.nd('Attribute');at_.attribute_name='density';n=t_.nd('TexNoise',noise_dimensions='4D');n.name='NOISE';t_.set(n,Scale=17.,Detail=6.,Roughness=.64,Distortion=.5);t_.L.new(P,n.inputs['Vector']);er=t_.rg(n.outputs[0],.36,.62,.06,1.35);fal=t_.M('DIVIDE',1.,t_.add(1.,t_.M('POWER',t_.mul(x,2.6),2.)))
    v=t_.nd('VolumePrincipled');t_.set(v,Color=(.995,.997,1.),Anisotropy=.35,Density=t_.mul(at_.outputs['Fac'],er,fal,27.));v.inputs['Density Attribute'].default_value='';t_.L.new(v.outputs[0],t_.out.inputs['Volume'])
    md=o.modifiers.new('breath','NODES');md.node_group=g;setin(md,'Material',t_.m);o.location=(.605,-.225,1.205);o.rotation_euler=(0,math.radians(3),math.radians(-20));me.materials.append(t_.m);return o

def build(tex,out):
    global COL,CTL,TEX,O
    import subprocess,time
    TEX=os.path.abspath(tex)
    if not os.path.exists(TEX+'/pine.jpg'):subprocess.run(['python3',os.path.abspath(__file__),'贴图',TEX],check=True)
    bpy.ops.wm.read_factory_settings(use_empty=True);O=bpy.data.objects;S=bpy.context.scene;S.render.engine='CYCLES';S.render.fps=30;COL=bpy.data.collections.new('KIT_taxi');S.collection.children.link(COL)
    E=bpy.data.objects.new('taxi_root',None);COL.objects.link(E);E.empty_display_size=.1;CTL=bpy.data.objects.new('taxi_wipe',None);COL.objects.link(CTL);CTL.empty_display_size=.05
    t=time.time();lap=lambda n:print('造',n,round(time.time()-t),'秒',flush=True)
    m=materials();lap('材质');D=side(m,E);lap('车身');wet(m,E,D);lap('水冰雪');cabin(m,E);lap('车里');nose(m,E);lap('车头');b=breath_group(m);b.parent=E;b.hide_render=True;lap('白气')
    bpy.context.view_layer.update();n=0
    for o in COL.objects:
        if o.type=='MESH' and o.name!='taxi_breath' and not o.name.startswith('taxi_drops') and o.name!='taxi_window_drops':
            o.data.calc_loop_triangles();n+=len(o.data.loop_triangles);print('件',o.name,len(o.data.polygons),[round(x,3) for x in o.dimensions])
            if not o.data.materials:print('没有材质',o.name)
    print('总三角面',n);bpy.data.orphans_purge(do_recursive=True) if hasattr(bpy.data,'orphans_purge') else None
    for i in bpy.data.images:
        if i.filepath:i.pack()
    bpy.ops.wm.save_as_mainfile(filepath=out,compress=True);print('存',out,round(os.path.getsize(out)/1e6,2),'MB')
if __name__=='__main__':
    if '贴图' in sys.argv:make_textures(sys.argv[sys.argv.index('贴图')+1])
    elif bpy:
        a=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [];build(a[0] if a else '/tmp/kit08_taxi_tex',a[1] if len(a)>1 else os.path.join(HERE,'..','..','..','cluster','sets','kit08_taxi.blend'))
