"""render script"""
import bpy, os, json, math
from mathutils import Matrix, Vector
BLEND=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'sets','props_phones.blend')
MEAN={'quarterback':.147,'sal':.040,'bets':.035,'call':.070,'chen':.047}
WHITE={'quarterback':1.9,'sal':1.7,'anthony':1.55,'chen':1.75}
def _F(t): s=bpy.context.scene; return 1+t*s.render.fps/s.render.fps_base
def part(ph,n): return next((o for o in ph.children_recursive if str(o.get('件',''))==n),None)
def lamp(ph): return part(ph,'光')
def _tree(ph): return part(ph,'屏').data.materials[0].node_tree
def val(ph,n): return _tree(ph).nodes[n].outputs[0]
def _curves(idb):
    a=idb.animation_data.action if idb.animation_data else None; return [c for l in a.layers for st in l.strips for b in st.channelbags for c in b.fcurves] if a else []
def _key(owner,ks,interp='LINEAR',path='default_value'):
    """render script"""
    d={}
    for t,v in ks: d[round(_F(t),3)]=v
    for f in sorted(d): setattr(owner,path,d[f]); owner.keyframe_insert(path,frame=f)
    full=owner.path_from_id(path) if owner!=owner.id_data else path
    for c in _curves(owner.id_data):
        if c.data_path==full:
            for k in c.keyframe_points: k.interpolation=interp
def _step(owner,ks): _key(owner,ks,'CONSTANT')
def _power(on,off,dim,power):
    if power: return power
    P=[(-1.,0.),(on,0.),(on+.034,.45),(on+.17,1.)] if on is not None else [(-1.,1.)]
    if dim is not None: P+=[(dim,1.),(dim+.12,.22)]
    if off is not None: e=.22 if dim is not None else 1.; P+=[(off-.05,e),(off,0.)]
    return P
BASE=.62
def phone(who,app=None,loc=(0,0,0),rot=(0,0,0),parent=None,origin='front',scale=None,name=None,on=None,off=None,dim=None,power=None,bright=1.,light=None,**k):
    bright*=BASE; scale=scale or (.93 if who=='quarterback' else 1.); s=bpy.context.scene; cn='手机_'+who; have=set(bpy.data.collections)
    with bpy.data.libraries.load(BLEND,link=False) as (a,b): b.collections=[cn]
    col=b.collections[0]; s.collection.children.link(col); col.use_fake_user=False; ph=next(o for o in col.objects if o.parent is None); ph.name=name or {'quarterback':'手机71'}.get(who,'手机')
    dz={'front':0.,'center':ph['厚']/2,'back':ph['厚']}[origin]
    if dz:
        for o in ph.children: o.location.z+=dz
    ph.parent=parent; ph.location=loc; ph.rotation_euler=rot; ph.scale=(scale,)*3; kind=app or who; ld=lamp(ph).data
    if who=='anthony': kind=app or 'bets'
    P=_power(on,off,dim,power); _key(val(ph,'屏亮'),[(t,v*bright) for t,v in P]); A=ld.size*ld.size_y; w0=light if light is not None else 3*math.pi*A*MEAN[kind]*WHITE[who]*bright; pulse=[]
    if who=='quarterback':
        sc=k.get('scan') or [((on or 0)+.1+.55*i,i%2) for i in range(4)]; _key(val(ph,'扫描'),[(sc[0][0]-.01,-.05)]+[(t,.02+.96*v) for t,v in sc],'BEZIER')
        t0=on or 0; _key(val(ph,'箭头'),[(t0+.25*i,1. if i%2 else .25) for i in range(9)]+[(t0+2.3,1.)])
    elif who=='sal':
        r=json.loads(ph['路线']); R,Ln,St=r['route'],r['len'],k.get('progress') or r['stops']; pg=list(k.get('pings') or []); at=k.get('at',0); at=min(at,len(St)-1); X,Y,K=val(ph,'点X'),val(ph,'点Y'),val(ph,'进度'); fps=s.render.fps
        def pos(q):
            i=max(0,min(len(R)-2,next((i for i in range(len(Ln)-1) if q<=Ln[i+1]),len(R)-2))); u=(q-Ln[i])/max(1e-9,Ln[i+1]-Ln[i]); u=min(1.,max(0.,u)); return 74.5+R[i][0]+(R[i+1][0]-R[i][0])*u,34.5-R[i][1]-(R[i+1][1]-R[i][1])*u
        kx,ky,kk,row,hot,ring=[],[],[],[(-1,at)],[(-1,0.)],[(-1,1.)]; q0=St[at]; x,y=pos(q0); kx.append((-1,x)); ky.append((-1,y)); kk.append((-1,q0)); trail=lambda i,q,t:[_step(val(ph,'旧点%s%d'%(c,i)),[(-1,-50.),(t,v)] if t>-1 else [(-1,v)]) for c,v in zip('XY',pos(q))]
        for i in range(at): trail(i,St[i],-1)
        for j,t in enumerate(pg):
            n=min(at+j+1,len(St)-1); q1=St[n]; f0=round(t*fps)/fps
            for i in range(5): u=i/4; u=u*u*(3-2*u); q=q0+(q1-q0)*u; x,y=pos(q); kx.append((f0+i/fps,x)); ky.append((f0+i/fps,y)); kk.append((f0+i/fps,q))
            if n-1<6 and q1!=q0: trail(n-1,q0,f0)
            row.append((f0+3/fps,n)); a=f0+4/fps; hot+=[(f0,0.),(a,1.),(a+.16,.45),(a+.5,0.)]; ring+=[(f0,1.),(a-.01,1.),(a,.02),(a+.30,.62),(a+.62,1.)]; pulse+=[(f0,1.),(a,1.7),(a+.40,1.)]; q0=q1
        _key(X,kx); _key(Y,ky); _key(K,kk); _step(val(ph,'行'),row); _key(val(ph,'点亮'),hot); _key(val(ph,'圈'),ring)
        val(ph,'卡片').default_value=1. if k.get('card',True) else 0.
        if part(ph,'汗珠'): part(ph,'汗珠').hide_render=not k.get('sweat',True)
    elif kind=='bets':
        val(ph,'界面').default_value=0.; H=list(k.get('hits') or []); fr=1/s.render.fps; n=[(-1,0.)]+[(t,i+1.) for i,t in enumerate(H)]; _step(val(ph,'输了几场'),n); _step(val(ph,'有累计'),[(-1,0.)]+[(t,1.) for t in H[:1]]); fl=[(-1,0.)]; sc=[(-1,0.)]
        for i,t in enumerate(H):
            fl+=[(t-fr,0.),(t,1.),(t+.10,.55),(t+.24,0.)]; pulse+=[(t-fr,1.),(t+.02,1.55),(t+.22,1.)]
            if i: a=max(H[i-1]+.05,t-.22); sc+=[(a,i-1.),(a+.055,i-.62),(a+.105,i+.035),(a+.15,float(i))]
        _key(val(ph,'闪'),fl); _key(val(ph,'卷到'),sc)
    elif kind=='call':
        val(ph,'界面').default_value=1.; tk=k.get('talk'); _step(val(ph,'秒'),[(-1,0.)]+([(tk+i,1.+i) for i in range(40)] if tk is not None else [])); sp=k.get('speaker'); _step(val(ph,'免提'),[(-1,0.),(sp,1.)] if sp is not None else [(-1,1.)])
    elif who=='chen':
        sl=k.get('slide'); pg=k.get('page')
        if sl:
            a,b=sl; d=b-a; e=lambda x:(lambda u:u*u*(3-2*u))(min(1.,max(0.,x))); f0,f1=round(_F(a)),round(_F(b)); fps=s.render.fps
            f=lambda t:.10*e((t-a)/(.25*d))+.52*e((t-a-.15*d)/(.50*d))+.38*e((t-a-.55*d)/(.45*d)); _key(val(ph,'滑块'),[(-1,0.)]+[((q-1)/fps,f((q-1)/fps)) for q in range(f0-1,f1+2)])
        if pg is not None: _key(val(ph,'关机页'),[(-1,0.),(pg,0.),(pg+.18,1.)])
    if not w0: lamp(ph).hide_render=True
    else:
        def at_(ks,t,d=1.):
            ks=sorted(ks,key=lambda q:q[0])
            if not ks: return d
            if t<=ks[0][0]: return ks[0][1]
            for (a,x),(b,y) in zip(ks,ks[1:]):
                if a<=t<=b: return y if b==a else x+(y-x)*(t-a)/(b-a)
            return ks[-1][1]
        T=sorted({t for t,_ in P}|{t for t,_ in pulse}); _key(ld,[(t,w0*at_(P,t)*at_(pulse,t)) for t in T],path='energy')
    return ph
