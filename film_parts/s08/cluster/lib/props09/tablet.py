"""render script"""
import bpy,math,json,os
from mathutils import Vector as V,Matrix
R=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))));TEX=R+'/lib/props09/tex/';MP=json.load(open(TEX+'tablet_地图.json',encoding='utf-8'));FPS=30
SX,SY,BH=.2235,.167625,.1843
AVN={'麦迪逊':'麦迪逊大道','公园':'公园大道','第五':'第五大道','列克星敦':'列克星敦大道'}
_ST={a:{int(k) if k.isdigit() else k:V(p) for k,p in d.items()} for a,d in MP['street'].items()}
VIEW={'上城':dict(tex='tablet_上城近',far='tablet_上城远',width=640.),'下城':dict(tex='tablet_下城',far=None,width=1000.)}

def _along(P,s):
    for a,b in zip(P,P[1:]):
        l=(b-a).length
        if s<=l or b is P[-1]:return a+(b-a)*(s/l)
        s-=l
def canal(n):
    """render script"""
    P=list(_ST['坚尼街'].items());s=0
    for i,(k,p) in enumerate(P):
        if i:s+=(p-P[i-1][1]).length
        if k==n:return s
    raise KeyError(n)
def xy(p):
    """render script"""
    if not isinstance(p[0],str):return V((p[0],p[1]))
    a,k=p
    if a in('车y','场景y'):a,k='麦迪逊',76+k/80.3
    if a=='坚尼街':return _along(list(_ST[a].values()),canal(k) if isinstance(k,str) else float(k))
    d=_ST[AVN.get(a,a)];K=sorted(d);k=min(max(float(k),K[0]),K[-1]);i=min(int(math.floor(k)),K[-1]-1);return d[i].lerp(d[i+1],k-i)
def _scalar(p):return (p[0],canal(p[1]) if p[0]=='坚尼街' and isinstance(p[1],str) else float(p[1])) if isinstance(p[0],str) else None
def _pchip(K,t):
    """render script"""
    T=[k[0] for k in K];Y=[k[1] for k in K];n=len(K)
    if n==1 or t<=T[0]:return Y[0]
    if t>=T[-1]:return Y[-1]
    h=[T[i+1]-T[i] for i in range(n-1)];d=[(Y[i+1]-Y[i])/h[i] for i in range(n-1)];m=[d[0]]+[0 if d[i-1]*d[i]<=0 else 3*(h[i-1]+h[i])/((2*h[i]+h[i-1])/d[i-1]+(h[i]+2*h[i-1])/d[i]) for i in range(1,n-1)]+[d[-1]];i=max(j for j in range(n-1) if T[j]<=t);u=(t-T[i])/h[i]
    return Y[i]*(2*u**3-3*u*u+1)+m[i]*h[i]*(u**3-2*u*u+u)+Y[i+1]*(-2*u**3+3*u*u)+m[i+1]*h[i]*(u**3-u*u)
def _path(P):
    """render script"""
    if callable(P):return P
    S=[_scalar(p) for _,p in P]
    if all(S) and len({s[0] for s in S})==1:K=[(t,s[1]) for (t,_),s in zip(P,S)];return lambda t:(S[0][0],_pchip(K,t))
    Q=[(t,xy(p)) for t,p in P];return lambda t:(_pchip([(a,b.x) for a,b in Q],t),_pchip([(a,b.y) for a,b in Q],t))

class G:
    def __init__(s,nt):s.t=nt
    def n(s,ty,i={},name=None,**k):
        x=s.t.nodes.new(ty)
        for a,b in k.items():setattr(x,a,b)
        for a,b in i.items():
            if hasattr(b,'is_output'):s.t.links.new(b,x.inputs[a])
            else:x.inputs[a].default_value=b
        if name:x.name=x.label=name
        return x
    def m(s,op,a,b=0.,c=0.,clamp=False):return s.n('ShaderNodeMath',{0:a,1:b,2:c},operation=op,use_clamp=clamp).outputs[0]
    def v(s,op,a,b=(0,0,0),out=0):return s.n('ShaderNodeVectorMath',{0:a,1:b},operation=op).outputs[out]
    def sc(s,a,k):return s.n('ShaderNodeVectorMath',{0:a,'Scale':k},operation='SCALE').outputs[0]
    def rng(s,x,a,b,c=0.,d=1.):return s.n('ShaderNodeMapRange',{0:x,1:a,2:b,3:c,4:d},interpolation_type='SMOOTHSTEP').outputs[0]
    def mix(s,f,a,b):return s.n('ShaderNodeMix',{0:f,6:a,7:b},data_type='RGBA').outputs[2]
    def val(s,name,x=0.):o=s.n('ShaderNodeValue',{},name);o.outputs[0].default_value=x;return o.outputs[0]
    def xyz(s,x,y,z=0.):return s.n('ShaderNodeCombineXYZ',{0:x,1:y,2:z}).outputs[0]
    def sep(s,x):return s.n('ShaderNodeSeparateXYZ',{0:x}).outputs
    def img(s,name,uv,ext='CLIP',cs='sRGB',interp='Linear'):
        i=bpy.data.images.load(TEX+name+'.png',check_existing=True);i.colorspace_settings.name=cs;i.alpha_mode='CHANNEL_PACKED';return s.n('ShaderNodeTexImage',{0:uv},image=i,extension=ext,interpolation=interp).outputs
def _curves(a):return [fc for l in a.layers for s in l.strips for b in s.channelbags for fc in b.fcurves]
def key(nt,name,fn,frames,const=False):
    """render script"""
    o=nt.nodes[name].outputs[0];F=list(frames);Y=[float(fn(f)) for f in F]
    if max(Y)-min(Y)<1e-9:o.default_value=Y[0];return
    pa=f'nodes["{name}"].outputs[0].default_value';a=nt.animation_data and nt.animation_data.action
    if a:
        for l in a.layers:
            for s in l.strips:
                for b in s.channelbags:
                    for fc in [c for c in b.fcurves if c.data_path==pa]:b.fcurves.remove(fc)
    for i,(f,y) in enumerate(zip(F,Y)):
        if 0<i<len(F)-1 and y==Y[i-1]==Y[i+1]:continue
        o.default_value=y;o.keyframe_insert('default_value',frame=f)
    for fc in _curves(nt.animation_data.action):
        if fc.data_path==pa:
            for k in fc.keyframe_points:k.interpolation='CONSTANT' if const else 'LINEAR'

def hero_file():
    for p in(R+'/hero/cupphone.blend',R+'/hero/_src/cupphone_tablet.blend'):
        if os.path.exists(p):
            with bpy.data.libraries.load(p) as (a,b):
                if 'HERO_tablet' in a.collections:return p
    raise FileNotFoundError('还没有 HERO_tablet')
def part(root,name):
    """render script"""
    return next(o for o in root.children_recursive if o.name.split('.')[0]==name)
def build(loc=(0,0,0),rot=0.,tilt=66.,size=12.9,power=.4,smudge=1.,cable=False,lod=False,stand=True):
    n='HERO_tablet_LOD' if lod else 'HERO_tablet'
    with bpy.data.libraries.load(hero_file()) as (a,b):b.collections=[n]
    c=b.collections[0];bpy.context.scene.collection.children.link(c);hr=next(o for o in c.objects if o.name.startswith('tablet_root'))
    P=bpy.data.objects.new('平板_位',None);P.empty_display_size=.05;c.objects.link(P);P.rotation_mode='XYZ';P.location=loc;P.rotation_euler=rot if hasattr(rot,'__len__') else (0,0,rot);P.scale=(size/11.,)*3
    hr.parent=P;hr.scale=(1,1,1);hr.location=(0,BH/2,0);hr['tilt']=float(tilt);hr.update_tag();P['hero']=hr.name
    sfx='_LOD' if lod else '';s=part(P,'tablet_screen'+sfx);s['screen_power']=float(power);s['smudge']=part(P,'tablet_glass'+sfx)['smudge']=float(smudge)
    if not stand:
        for o in P.children_recursive:
            if 'flap' in o.name or 'hinge' in o.name:o.hide_render=o.hide_viewport=True
    if cable:_cable(P,c)
    return P
def swap(old='pr_ipad.001',**k):
    """render script"""
    o=bpy.data.objects[old];bpy.context.view_layer.update();l,q,s=o.matrix_world.decompose()
    for x in(o,*o.children_recursive):x.hide_render=x.hide_viewport=True
    return build(tuple(l),q.to_euler('XYZ')[:],**k)
def _cable(P,c):
    """render script"""
    t=part(P,'tablet_tilt');bpy.context.view_layer.update();T=math.radians(bpy.data.objects[P['hero']]['tilt']);H2=BH/2;z=.0016+.00265
    q=lambda x,y,h:V((x,y*math.cos(T)-h*math.sin(T),.0016+y*math.sin(T)+h*math.cos(T)))
    m=bpy.data.materials.new('LOOK_tablet_cable');m.use_nodes=True;g=G(m.node_tree);b=m.node_tree.nodes['Principled BSDF'];b.inputs['Base Color'].default_value=(.36,.36,.355,1);b.inputs['Roughness'].default_value=.7
    w=g.n('ShaderNodeTexWave',{'Scale':900.,'Distortion':0.},wave_type='BANDS',bands_direction='DIAGONAL');g.t.links.new(g.n('ShaderNodeBump',{'Height':w.outputs[1],'Strength':.5,'Distance':.0002}).outputs[0],b.inputs['Normal'])
    def tube(name,pts,r,res=6):
        cu=bpy.data.curves.new(name,'CURVE');cu.dimensions='3D';cu.bevel_depth=r;cu.bevel_resolution=res;cu.resolution_u=16;cu.use_fill_caps=True;s=cu.splines.new('BEZIER');s.bezier_points.add(len(pts)-1)
        for p,a in zip(s.bezier_points,pts):p.co=a;p.handle_left_type=p.handle_right_type='AUTO'
        cu.materials.append(m);o=bpy.data.objects.new(name,cu);c.objects.link(o);o.parent=P;return o
    x0=.2408/2;tube('tablet_cable',[q(x0+.018,H2,z),q(x0+.034,H2-.002,z-.001),V((x0+.062,.045,.030)),V((x0+.078,.075,.0024)),V((x0+.070,.150,.0019)),V((x0+.10,.26,.0019))],.0016)
    k=tube('tablet_plug',[q(x0-.0012,H2,z),q(x0+.0205,H2,z)],.0034);k.data.materials.clear();pm=bpy.data.materials.new('LOOK_tablet_plug');pm.use_nodes=True;pm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.55,.55,.54,1);pm.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value=.38;k.data.materials.append(pm)

def _screen_nodes(root,view,dots):
    """render script"""
    s=next(o for o in root.children_recursive if o.name.startswith('tablet_screen'));m=s.data.materials[0].copy();m.name='LOOK_tablet_screen_地图';s.data=s.data.copy();s.data.materials[0]=m;nt=m.node_tree;g=G(nt);old=nt.nodes['SCREEN'];to=[l.to_socket for l in old.outputs[0].links]
    uv=g.n('ShaderNodeUVMap',uv_map='UVMap').outputs[0];cx,cy,wd,hd=g.val('VIEW_x'),g.val('VIEW_y'),g.val('VIEW_w',640.),g.val('VIEW_rot',0.)
    q=g.v('MULTIPLY',g.v('SUBTRACT',uv,(.5,.5,0)),(1.,.75,0));q=g.n('ShaderNodeVectorRotate',{0:q,'Angle':hd},rotation_type='Z_AXIS').outputs[0];p=g.v('ADD',g.sc(q,wd),g.xyz(cx,cy))
    def layer(t):
        a=MP['tex'][t];return g.img(t,g.v('ADD',g.v('DIVIDE',g.v('SUBTRACT',p,(*a['cen'],0)),(a['w'],a['h'],1)),(.5,.5,0)),'EXTEND',interp='Cubic')[0]
    vw=VIEW[view];c=layer(vw['tex'])
    if vw['far']:c=g.mix(g.rng(wd,1250.,1700.),c,layer(vw['far']))
    COL={'蓝':(.042,.23,.92,1),'暖':(.92,.30,.025,1)}
    for i,d in enumerate(dots):
        gr=g.val(f'D{i}_grey')
        for j in range(d['_nseg']):
            a=g.xyz(g.val(f'D{i}_a{j}x'),g.val(f'D{i}_a{j}y'));b=g.xyz(g.val(f'D{i}_b{j}x'),g.val(f'D{i}_b{j}y'));ba=g.v('SUBTRACT',b,a);pa=g.v('SUBTRACT',p,a);h=g.m('DIVIDE',g.v('DOT_PRODUCT',pa,ba,1),g.m('MAXIMUM',g.v('DOT_PRODUCT',ba,ba,1),.01),clamp=True);dd=g.m('DIVIDE',g.v('LENGTH',g.v('SUBTRACT',pa,g.sc(ba,h)),out=1),wd);e=g.rng(dd,.0050,.0062,1.,0.) if j==0 else g.m('MAXIMUM',e,g.rng(dd,.0050,.0062,1.,0.))
        if d['_nseg']:c=g.mix(g.m('MULTIPLY',e,.62),c,g.mix(gr,COL[d['color']],(.17,.18,.20,1)))
    for i,d in enumerate(dots):
        D_=g.xyz(g.val(f'D{i}_x'),g.val(f'D{i}_y'));r=g.sc(g.v('SUBTRACT',p,D_),g.m('DIVIDE',1.,wd));l=g.v('LENGTH',r,out=1);sz=.105*d.get('size',1.);gr=nt.nodes[f'D{i}_grey'].outputs[0];ph=g.val(f'D{i}_pulse');sh=g.val(f'D{i}_show',1.)
        pr=g.m('ADD',sz*.16,g.m('MULTIPLY',ph,sz*.62));ring=g.m('MULTIPLY',g.rng(l,g.m('SUBTRACT',pr,.0016),pr,1.,0.),g.m('ADD',.16,g.m('MULTIPLY',g.rng(g.m('ABSOLUTE',g.m('SUBTRACT',l,pr)),0.,.0022,1.,0.),.4)));ring=g.m('MULTIPLY',g.m('MULTIPLY',ring,g.m('SUBTRACT',1.,ph)),g.m('MULTIPLY',sh,g.m('SUBTRACT',1.,gr)));c=g.mix(ring,c,COL[d['color']])
        u=g.v('ADD',g.sc(g.n('ShaderNodeVectorRotate',{0:r,'Angle':g.val(f'D{i}_head')},rotation_type='Z_AXIS').outputs[0],1./sz),(.5,.5,0));a=g.img('tablet_点'+d['color'],u);b=g.img('tablet_点灰',u);c=g.mix(g.m('MULTIPLY',sh,g.mix(gr,a[1],b[1])),c,g.mix(gr,a[0],b[0]))
    S_=g.sep(uv);px=g.m('MULTIPLY',S_[0],2400.);py=g.m('MULTIPLY',S_[1],1800.)
    b=g.img('tablet_按钮',uv);c=g.mix(b[1],c,b[0])
    def atlas(name,x0,y0,w,h,n,node):
        u=g.m('DIVIDE',g.m('SUBTRACT',px,x0),w);v=g.m('DIVIDE',g.m('SUBTRACT',py,y0),h);ins=g.m('MULTIPLY',g.m('MULTIPLY',g.m('GREATER_THAN',v,.004),g.m('LESS_THAN',v,.996)),g.m('MULTIPLY',g.m('GREATER_THAN',u,0.),g.m('LESS_THAN',u,1.)));i=g.img(name,g.xyz(u,g.m('DIVIDE',g.m('ADD',v,g.m('SUBTRACT',float(n-1),g.val(node))),float(n))));return g.m('MULTIPLY',ins,i[1]),i[0]
    f,k=atlas('tablet_状态栏',0.,1716.,2400.,84.,len(MP['tex']['状态栏']),'CLOCK');c=g.mix(f,c,k)
    f,k=atlas('tablet_卡片',48.,34.,1000.,440.,len(MP['tex']['卡片']),'CARD');c=g.mix(g.m('MULTIPLY',f,g.val('CARD_show',1.)),c,k)
    for t in to:nt.links.new(c,t)
    return nt
def animate(root,dots,view=None,center=None,width=None,clock=((0,'0:26'),),card='auto',frames=None,offset=(.0,.06),power=None,pulse=1.5):
    """render script"""
    N=frames or bpy.context.scene.frame_end;F=range(0,N+2);sec=lambda f:(f-1)/FPS;D=[dict(d) for d in dots]
    for d in D:
        d['_p']=_path(d['path']);st=d.get('stop');d['at']=lambda f,d=d,st=st:d['_p'](min(sec(f),st) if st is not None else sec(f));tr=d.get('trail');d['_nseg']=0
        if tr:
            a=_scalar(tr);k=[_scalar(d['at'](f)) for f in(1,N)]
            if a and all(k) and a[0]==k[0][0]!='车y':
                lo,hi=a[1],max(k[0][1],k[1][1]);cuts=[canal(n) for n in _ST['坚尼街']] if a[0]=='坚尼街' else sorted(_ST[AVN.get(a[0],a[0])])
                C=[lo]+[c for c in cuts if lo<c<hi]
                while len(C)>5:
                    dv=[(xy((a[0],C[i]))-xy((a[0],C[i-1]))).angle(xy((a[0],C[i+1] if i+1<len(C) else hi))-xy((a[0],C[i])),0.) for i in range(1,len(C))];C.pop(1+dv.index(min(dv)))
                d['_seg']=[(a[0],c) for c in C];d['_nseg']=len(C)
            else:d['_seg']=[tr];d['_nseg']=1
    if view is None:view='下城' if xy(D[0]['at'](1)).y<-3500 else '上城'
    nt=_screen_nodes(root,view,D);w=width or VIEW[view]['width'];W=(lambda f:w) if not isinstance(w,(list,tuple)) else (lambda f:_pchip(w,sec(f)))
    p0=lambda f:xy(D[0]['at'](f));o=V((offset[0],offset[1]))
    if center=='follow':C=lambda f:p0(f)+o*W(f)
    elif center is None:c0=(p0(1)+p0(N))/2;C=lambda f:c0+o*W(f)
    elif isinstance(center,list):q=_path(center);C=lambda f:xy(q(sec(f)))
    else:c0=xy(center);C=lambda f:c0
    key(nt,'VIEW_x',lambda f:C(f).x,F);key(nt,'VIEW_y',lambda f:C(f).y,F);key(nt,'VIEW_w',W,F)
    for i,d in enumerate(D):
        q=lambda f:xy(d['at'](f));key(nt,f'D{i}_x',lambda f:q(f).x,F);key(nt,f'D{i}_y',lambda f:q(f).y,F)
        G_=d.get('grey');key(nt,f'D{i}_grey',lambda f:0. if G_ is None else max(0.,min(1.,(sec(f)-G_)/.28)),F);sp=d.get('stop');sh=d.get('show');key(nt,f'D{i}_show',lambda f:1. if not sh else [v for t,v in sh if t<=sec(f) or t==sh[0][0]][-1],F,True)
        ps=lambda f:(sec(f)/pulse)%1 if sp is None or sec(f)<sp else ((sec(f)-sp)/(pulse*.42))%1;key(nt,f'D{i}_pulse',ps,F)
        def head(f):
            a,b=q(max(0,f-2)),q(f+2)
            if (b-a).length<.05:
                g_=f
                while g_>0 and (q(g_+2)-q(max(0,g_-2))).length<.05:g_-=1
                a,b=q(max(0,g_-2)),q(g_+2)
                if (b-a).length<.01:return math.radians(MP['az']) if view=='上城' else 0.
            return math.atan2((b-a).x,(b-a).y)
        key(nt,f'D{i}_head',head,F)
        if d['_nseg']:
            S_=d['_seg'];A=[xy(s) for s in S_]
            for j in range(len(S_)):
                key(nt,f'D{i}_a{j}x',lambda f:A[j].x,F);key(nt,f'D{i}_a{j}y',lambda f:A[j].y,F)
                def B(f):
                    p=d['at'](f)
                    if len(S_)==1:return q(f)
                    c=_scalar(p)[1]
                    return A[j] if c<=S_[j][1] else A[j+1] if j+1<len(S_) and c>=S_[j+1][1] else q(f)
                key(nt,f'D{i}_b{j}x',lambda f:B(f).x,F);key(nt,f'D{i}_b{j}y',lambda f:B(f).y,F)
    TT,CC=MP['tex']['状态栏'],MP['tex']['卡片'];ck=[(0,clock)] if isinstance(clock,str) else clock;last=lambda K,t:[v for a,v in K if a<=t or a==K[0][0]][-1];key(nt,'CLOCK',lambda f:TT.index(last(ck,sec(f))),F,True)
    if card=='auto':
        d=D[0]
        if view=='上城':
            def cd(f):
                p=_scalar(d['at'](f)) or ('麦迪逊',76.);k=76+p[1]/80.3 if p[0] in('车y','场景y') else p[1];return CC.index(f'东{min(89,max(66,int(k+.12)))}街')
        else:
            h=[x for x in D if x['color']=='暖'][0];cd=lambda f:CC.index('断' if h.get('grey') is not None and sec(f)>=h['grey'] else '停' if h.get('stop') is not None and sec(f)>=h['stop']+.5 else '坚尼街')
    elif card is None:nt.nodes['CARD_show'].outputs[0].default_value=0.;cd=lambda f:0
    else:cd=lambda f:CC.index(last(card,sec(f)))
    key(nt,'CARD',cd,F,True)
    s=next(o for o in root.children_recursive if o.name.startswith('tablet_screen'))
    if power:
        for f in F:s['screen_power']=float(_pchip(list(power),sec(f)));s.keyframe_insert('["screen_power"]',frame=f)
    root['view']=[C(1).x,C(1).y,W(1)];_STATE[root.name]=dict(C=C,W=W,D=D);return nt
_STATE={}
def map_uv(street,avenue='麦迪逊',root=None,frame=1):
    """render script"""
    st=_STATE[root.name if root else next(iter(_STATE))];d=(xy((avenue,street))-st['C'](frame))/st['W'](frame);return d.x+.5,d.y/.75+.5
def dot_uv(root,i=0,frame=1):
    st=_STATE[root.name];d=(xy(st['D'][i]['at'](frame))-st['C'](frame))/st['W'](frame);return d.x+.5,d.y/.75+.5
def world(root,uv,frame=None):
    """render script"""
    if frame is not None:bpy.context.scene.frame_set(frame)
    dg=bpy.context.evaluated_depsgraph_get();s=next(o for o in root.children_recursive if o.name.startswith('tablet_screen'));return s.evaluated_get(dg).matrix_world@V(((uv[0]-.5)*SX,(uv[1]-.5)*SY,0))
def normal(root):
    dg=bpy.context.evaluated_depsgraph_get();s=next(o for o in root.children_recursive if o.name.startswith('tablet_screen'));return (s.evaluated_get(dg).matrix_world.to_3x3()@V((0,0,1))).normalized()
def glow(root,energy=.05,color=(.55,.68,1.)):
    """render script"""
    s=next(o for o in root.children_recursive if o.name.startswith('tablet_screen'));l=bpy.data.lights.new('平板光','AREA');l.shape='RECTANGLE';l.size,l.size_y=SX,SY;l.energy=energy;l.color=color;o=bpy.data.objects.new('平板光',l);bpy.context.scene.collection.objects.link(o);o.parent=s;o.location=(0,0,.002);o.rotation_euler=(math.pi,0,0);o.visible_camera=False;return o

def _fcurve_path(name='灵车_根',lift=(0,-.75,1.6)):
    o=bpy.data.objects[name];C={c.array_index:c for c in _curves(o.animation_data.action) if c.data_path=='location'};return lambda f:V([C[i].evaluate(f) if i in C else o.location[i] for i in range(3)])+V(lift)
def reflection(cam,path=None,frames=690,campos=None,k=.05,drift=None,half=((1,150.,112.),),power=((1,1.),),dot_power=((1,1.),),labels=.8,dot_size=4.4,ground=.3,black=.0):
    """render script"""
    N=frames;F=range(0,N+2);path=path or _fcurve_path()
    if campos is None:
        C={c.array_index:c for c in _curves(cam.animation_data.action) if c.data_path=='location'};campos=lambda f:V([C[i].evaluate(f) if i in C else cam.location[i] for i in range(3)])
    dr=drift or (lambda f:(V((0,0,0)),0.,1.));lin=lambda K,f,j=1:_pchip([(a[0],a[j]) for a in K],f);T_=MP['tex']['tablet_倒影'];a_,b_=T_['w']/2,T_['h']/2;M=Matrix
    def fit(f):p=campos(f);return M.Translation(p)@M.Diagonal((k,k,k,1))@M.Translation(-p)
    def mapM(f):
        o,r,s=dr(f);d=path(f);d=V((d.x,d.y,ground));return fit(f)@M.Translation(d+V(o))@M.Rotation(r,4,'Z')@M.Diagonal((s,s,1,1))@M.Translation(V((-d.x,-d.y,0)))
    def dotM(f):o,r,s=dr(f);return fit(f)@M.Translation(path(f)+V(o))
    def plane(name,w,h,m):
        me=bpy.data.meshes.new(name);me.from_pydata([(-w,-h,0),(w,-h,0),(w,h,0),(-w,h,0)],[],[(0,1,2,3)]);l=me.uv_layers.new(name='UVMap')
        for i,q in enumerate(((0,0),(1,0),(1,1),(0,1))):l.data[i].uv=q
        me.materials.append(m);o=bpy.data.objects.new(name,me);bpy.context.scene.collection.objects.link(o)
        for q in('visible_shadow','visible_diffuse','visible_glossy','visible_transmission','visible_volume_scatter'):setattr(o,q,False)
        m.cycles.emission_sampling='NONE';return o
    def mat(name):m=bpy.data.materials.new(name);m.use_nodes=True;m.node_tree.nodes.clear();return m,G(m.node_tree)
    def out(g,c,e,al=0.):
        t=g.n('ShaderNodeBsdfTransparent').outputs[0]
        if al:t=g.n('ShaderNodeBsdfTransparent',{0:(1-al,)*3+(1,)}).outputs[0]
        g.t.links.new(g.n('ShaderNodeAddShader',{0:g.n('ShaderNodeEmission',{0:c,1:e}).outputs[0],1:t}).outputs[0],g.n('ShaderNodeOutputMaterial').inputs[0])
    m,g=mat('倒影_地图_屏');ob=g.n('ShaderNodeTexCoord').outputs['Object'];uv=g.n('ShaderNodeUVMap',uv_map='UVMap').outputs[0];c=g.img('tablet_倒影',uv,interp='Cubic')[0];t=g.img('tablet_倒影_字',uv,interp='Cubic');c=g.mix(g.m('MULTIPLY',t[1],labels),c,t[0])
    c=g.v('MAXIMUM',g.v('SUBTRACT',c,(.012,.014,.018)),(0,0,0))
    q=g.sep(ob);X=g.val('CX');Y=g.val('CY');hw=g.val('HW',150.);hh=g.val('HH',112.);rc=g.m('MULTIPLY',hw,.061);ax=g.m('SUBTRACT',g.m('ABSOLUTE',g.m('SUBTRACT',q[0],X)),g.m('SUBTRACT',hw,rc));ay=g.m('SUBTRACT',g.m('ABSOLUTE',g.m('SUBTRACT',q[1],Y)),g.m('SUBTRACT',hh,rc));l=g.v('LENGTH',g.xyz(g.m('MAXIMUM',ax,0.),g.m('MAXIMUM',ay,0.)),out=1);sd=g.m('ADD',g.m('SUBTRACT',l,rc),g.m('MINIMUM',g.m('MAXIMUM',ax,ay),0.));ins=g.rng(sd,-.5,.0,1.,0.)
    out(g,c,g.m('MULTIPLY',ins,g.val('POWER',1.)),black);mp=plane('倒影_地图',a_,b_,m);nt=m.node_tree
    key(nt,'CX',lambda f:path(f).x,F);key(nt,'CY',lambda f:path(f).y,F);key(nt,'HW',lambda f:lin(half,f),F);key(nt,'HH',lambda f:lin(half,f,2),F);key(nt,'POWER',lambda f:lin(power,f),F)
    m,g=mat('倒影_蓝点_屏');s_=dot_size/.84;t=g.img('tablet_点蓝',g.n('ShaderNodeUVMap',uv_map='UVMap').outputs[0]);ob=g.n('ShaderNodeTexCoord').outputs['Object'];l=g.v('LENGTH',ob,out=1);ph=g.val('PULSE');pr=g.m('ADD',dot_size*.42,g.m('MULTIPLY',ph,dot_size*1.1));rg=g.m('MULTIPLY',g.rng(g.m('ABSOLUTE',g.m('SUBTRACT',l,pr)),0.,dot_size*.05,1.,0.),g.m('MULTIPLY',g.m('SUBTRACT',1.,ph),.22))
    out(g,g.v('ADD',g.sc(t[0],t[1]),g.sc((.042,.23,.92),rg)),g.val('POWER',1.));z=1.7*dot_size;dt=plane('倒影_蓝点',z,z,m)
    r_=z/(s_/2)
    for i,q in enumerate(((0,0),(1,0),(1,1),(0,1))):dt.data.uv_layers[0].data[i].uv=((q[0]-.5)*r_+.5,(q[1]-.5)*r_+.5)
    key(m.node_tree,'POWER',lambda f:lin(dot_power,f),F);key(m.node_tree,'PULSE',lambda f:(f/FPS/1.5)%1,F)
    for o,fn in((mp,mapM),(dt,dotM)):
        o.rotation_mode='QUATERNION'
        for f in F:
            o.location,o.rotation_quaternion,o.scale=fn(f).decompose()
            for q in('location','rotation_quaternion','scale'):o.keyframe_insert(q,frame=f)
        for fc in _curves(o.animation_data.action):
            for kp in fc.keyframe_points:kp.interpolation='LINEAR'
    def err(f):
        """render script"""
        from bpy_extras.object_utils import world_to_camera_view as wc
        sc=bpy.context.scene;sc.frame_set(f);bpy.context.view_layer.update();pj=lambda p:V((wc(sc,cam,p).x*1920,wc(sc,cam,p).y*1080));d=path(f);a=pj(d);b=pj(dt.matrix_world.translation);g0=V((d.x,d.y,ground));return (a-b).length,(pj(g0)-pj(mp.matrix_world@V((d.x,d.y,0)))).length
    return dict(map=mp,dot=dt,err=err)
