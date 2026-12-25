"""render script"""
import bpy, math, os, random
from mathutils import Vector, Matrix
_L=os.path.dirname(os.path.abspath(__file__)); D=bpy.data; pi=math.pi
def _link(o):
    c=D.collections.get('S02_ARCHIVE')
    if not c: c=D.collections.new('S02_ARCHIVE'); bpy.context.scene.collection.children.link(c)
    c.objects.link(o); return o
def _kid(o,van): o.parent=van; o.matrix_parent_inverse=Matrix(); return o
def _m(name,col,rough=.6,metal=0):
    m=D.materials.get(name)
    if m: return m
    m=D.materials.new(name); m.use_nodes=True; b=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED').inputs
    b['Base Color'].default_value=(*col,1); b['Roughness'].default_value=rough; b['Metallic'].default_value=metal; return m
def _paper(i):
    m=D.materials.get(f'arc_print{i}')
    if m: return m
    m=D.materials.new(f'arc_print{i}'); m.use_nodes=True; nt=m.node_tree; b=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED'); A=nt.nodes.new; Lk=nt.links.new
    im=D.images.load(os.path.join(_L,'s02_archive',f'{i:02d}.jpg'),check_existing=True); t=A('ShaderNodeTexImage'); t.image=im; g=A('ShaderNodeNewGeometry')
    mx=A('ShaderNodeMix'); mx.data_type='RGBA'; Lk(g.outputs['Backfacing'],mx.inputs[0]); Lk(t.outputs[0],mx.inputs[6]); mx.inputs[7].default_value=(.62,.58,.48,1); Lk(mx.outputs[2],b.inputs['Base Color'])
    b.inputs['Roughness'].default_value=.33; return m
def _box(name,c,s,m,van,parent=None):
    x,y,z=[v/2 for v in s]; vs=[(a*x,b*y,e*z) for a in(-1,1) for b in(-1,1) for e in(-1,1)]
    me=D.meshes.new(name); me.from_pydata(vs,[],[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]); me.materials.append(m)
    o=_kid(_link(D.objects.new(name,me)),parent or van); o.location=c; return o
def _font(n):
    for f in D.fonts:
        if f.get('src')==n: return f
    f=D.fonts.load(os.path.join(os.path.dirname(_L),'fonts',n)); f['src']=n; f.pack(); return f
def _txt(s,size,m,van,loc,rot,parent=None,font='LXGWWenKaiTC-Regular.ttf'):
    c=D.curves.new('arc_txt','FONT'); c.body=s; c.font=_font(font); c.size=size; c.align_x='CENTER'; c.align_y='CENTER'; c.offset=size*.022; c.resolution_u=3; c.materials.append(m)
    o=_kid(_link(D.objects.new('arc_txt',c)),parent or van); o.location=loc; o.rotation_euler=rot; o.visible_shadow=False; return o

def photo(i,w=.15,curl=.011,seed=0,tall=False):
    """render script"""
    i%=16; h=w*2/3; n=13; vs=[];uv=[]; r=random.Random(i*31+seed); k=r.uniform(.35,1.5)*curl*(w/.15); cl,cr=r.uniform(.2,1.9),r.uniform(.2,1.9); roll=r.uniform(-.5,1.0); ph=r.uniform(0,6); wv=r.uniform(.2,.9)*.0012; cx=r.uniform(.42,.58)
    for b in range(n):
        for a in range(n):
            x,y=a/(n-1),b/(n-1); dn,sd=(x,(y-.5)*2) if tall else (1-y,(x-.5)*2)
            z=k*(.55*dn**2.2+.45*dn**3*(cl*max(0,-sd)**2+cr*max(0,sd)**2)+.18*roll*sd*sd)+wv*math.sin(x*7+ph)*math.sin(y*5+ph*2)
            vs.append(((x-.5)*w,(y-.5)*h,z)); uv.append((cx+(y-.5)*.44,.96-.92*x) if tall else (x,y))
    fs=[(b*n+a,b*n+a+1,b*n+n+a+1,b*n+n+a) for b in range(n-1) for a in range(n-1)]
    me=D.meshes.new('arc_photo'); me.from_pydata(vs,[],fs); l=me.uv_layers.new(name='UV')
    for p in me.polygons:
        p.use_smooth=True
        for li in p.loop_indices: l.data[li].uv=uv[me.loops[li].vertex_index]
    me.materials.append(_paper(i)); o=_link(D.objects.new('arc_photo',me)); o['pic']=i; return o
def _tapebit(van,parent,loc,rot,l=.045,w=.018):
    me=D.meshes.new('arc_tape'); me.from_pydata([(-l/2,-w/2,0),(l/2,-w/2,0),(l/2,w/2,0),(-l/2,w/2,0)],[],[(0,1,2,3)]); me.materials.append(_m('arc_masking',(.52,.43,.24),.75))
    o=_kid(_link(D.objects.new('arc_tape',me)),parent); o.location=loc; o.rotation_euler=(0,0,rot); return o

def tape_rack(van,years=(2007,2026),y0=.17,z0=1.955,pitch=.036,per_year=2,x=-.722):
    """render script"""
    R=random.Random(2007); ply=D.materials.get('旧胶合板') or _m('arc_ply',(.3,.2,.1)); ink=_m('arc_ink',(.02,.025,.06),.7)
    lab=[_m(f'arc_label{i}',c,.8) for i,c in enumerate(((.42,.37,.26),(.50,.47,.40),(.36,.22,.10)))]; case=[_m(f'arc_case{i}',c,.4) for i,c in enumerate(((.02,.02,.024),(.035,.028,.024),(.018,.026,.045),(.05,.018,.016)))]
    ys=[(y,k) for y in range(years[0],years[1]+1) for k in range(per_year)]; half=math.ceil(len(ys)/2); out=[]
    for t in range(2):
        z=z0+(1-t)*.182; xx=x+(.028 if t==0 else 0); row=ys[t*half:(t+1)*half]; W=half*pitch
        _box('arc_board',(xx-.005,y0+W/2-pitch/2,z-.008),(.135,W+.05,.014),ply,van)
        for i,(yr,k) in enumerate(row):
            if t==1 and i==5: continue
            if yr==years[1] and k: continue
            h=.147*(1 if R.random()<.8 else .94); e=_kid(_link(D.objects.new('arc_box',None)),van); e.location=(xx+R.uniform(-.006,.006),y0+i*pitch,z); e.rotation_euler=((.115 if (t,i)==(1,6) else R.uniform(-.014,.014)),R.uniform(-.02,.02),0); e.location.x+=.022*((t,i) in((0,4),(1,11)))+.010*(R.random()<.2); e.empty_display_size=.02
            _box('arc_case',(0,0,h/2),(.106,pitch-.0022,h),case[R.randrange(4)],van,e); _box('arc_lab',(.0534,0,h*.52),(.0008,pitch-.0055,h*.78),lab[min(2,R.randrange(5)//2)],van,e)
            _txt(str(yr),.044,ink,van,(.0543,.0005,h*.58),(pi/2,-pi/2+R.gauss(0,.05),pi/2),e); _txt('AB'[k%2],.018,ink,van,(.0543,0,h*.20),(pi/2,0,pi/2),e); out.append(e)
    return out

def _wallx(y,z):
    """render script"""
    s=D.objects.get('内皮')
    if s:
        van=s
        while van.parent: van=van.parent
        M=(van.matrix_world.inverted()@s.matrix_world); I=M.inverted(); ok,p,n,_=s.ray_cast(I@Vector((0,y,z)),(I.to_3x3()@Vector((-1,0,0))).normalized())
        if ok: return (M@p).x
    return -.95+.1*z/2
def print_wall(van,y=(-.31,.30),z=(1.50,2.10),n=42,seed=3,years=(2007,2026)):
    """render script"""
    R=random.Random(seed); out=[]; cols=6; rows=math.ceil(n/cols); base=max(_wallx(yy,zz) for yy in(y[0],0,y[1]) for zz in(z[0],1.6))+.028
    top=_wallx(0,z[1])+.028; lean=math.atan2(top-base,z[1]-z[0]); sx=lambda zz:base+(top-base)*(zz-z[0])/(z[1]-z[0])
    order=list(range(n)); R.shuffle(order); hero=(0,2,5,9,12)
    for q,i in enumerate(order):
        c,rw=i%cols,i//cols; w=R.choice((.10,.13,.15,.15,.18,.20))*R.uniform(.95,1.06); tall=R.random()<.22
        yy=y[0]+.05+(y[1]-y[0]-.1)*(c+.5*(rw%2)*.8)/(cols-.6)+R.uniform(-.045,.045); zz=z[1]-.05-(z[1]-z[0]-.1)*rw/max(1,rows-1)+R.uniform(-.04,.04)
        o=_kid(photo(R.randrange(16) if q%3 else hero[q//3%5],w,seed=q,tall=tall),van); o.location=(sx(zz)+q*.0009,yy,zz)
        o.rotation_mode='XYZ'; o.rotation_euler=(pi/2+lean,R.gauss(0,.13)+(pi/2 if tall else 0),pi/2)
        if tall: _tapebit(van,o,(-w/2+.004,R.uniform(-.01,.01),.0018),pi/2+R.gauss(0,.2))
        elif q%4: _tapebit(van,o,(R.uniform(-.012,.012),w/3-.002,.0018),R.gauss(0,.2))
        else:
            for sg in(-1,1): _tapebit(van,o,(sg*(w/2-.008),w/3-.006,.0022),-sg*.75+R.gauss(0,.15),.036,.015)
        out.append(o)
    ink=_m('arc_ink',(.02,.025,.06),.7); N=years[1]-years[0]+1
    for j,yr in enumerate((years[0],years[0]+4,years[0]+8,years[0]+12,years[0]+16,years[1])):
        zz=z[1]-.05-(z[1]-z[0]-.14)*(j//2)/2; yy=y[0]+.13+(j%2)*.36+R.uniform(-.03,.03); e=_kid(_link(D.objects.new('arc_year',None)),van); e.location=(sx(zz)+n*.0009+.016,yy,zz); e.rotation_euler=(pi/2+lean,R.gauss(0,.05),pi/2); e.empty_display_size=.02
        _tapebit(van,e,(0,0,0),0,.125,.042); _txt(str(yr),.046,ink,van,(0,0,.0008),(0,0,0),e)
    return out
def rear_wall(van,x=(-.74,.74),z=(1.50,2.14),n=54,seed=8,hide_vest=True,years=(2007,2026)):
    """render script"""
    R=random.Random(seed); out=[]; cols=9; rows=6
    if hide_vest:
        for o in D.objects:
            if o.name.split('.')[0] in('反光背心','反光条','反光条竖','挂钩'): o.hide_render=True
    order=list(range(n)); R.shuffle(order)
    for q,i in enumerate(order):
        c,rw=i%cols,i//cols; w=R.uniform(.17,.225); xx=x[0]+.08+(x[1]-x[0]-.16)*(c+.4*(rw%2))/(cols-.6)+R.uniform(-.02,.02); zz=z[0]+.06+(z[1]-z[0]-.12)*rw/(rows-1)+R.uniform(-.02,.02)
        if abs(xx)>.62 and zz>2.0: xx*=.85
        o=_kid(photo(R.randrange(16) if q%2 else (0,2,5,9,12)[q%5],w,seed=q+90),van); o.location=(xx,2.832-q*.0006,zz); o.rotation_euler=(pi/2,R.gauss(0,.05),0); _tapebit(van,o,(0,w/3-.002,.0016),R.gauss(0,.15),.055,.02); out.append(o)
    return out
def archive_lights(van,k=1.0):
    """render script"""
    out=[]
    for n,loc,to,e,sz,col in(('arc_l_print',(-.34,-.02,2.30),(-.85,.02,1.80),1.1,.10,(1,.74,.46)),('arc_l_tape',(-.30,.45,2.33),(-.70,.45,2.05),.8,.25,(1,.78,.52)),('arc_l_rear',(-.05,2.25,2.36),(0,2.83,1.8),2.0,.2,(1,.82,.6))):
        ld=D.lights.new(n,'AREA'); ld.size=sz; ld.energy=e*k; ld.color=col; ld.spread=1.9; o=_kid(_link(D.objects.new(n,ld)),van); o.location=loc; o.rotation_euler=(Vector(to)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); o.visible_camera=False; o.visible_glossy=False; out.append(o)
    return out
def archive(van,years=(2007,2026),light=1.0):
    return {'tapes':tape_rack(van,years),'prints':print_wall(van,years=years),'rear':rear_wall(van,years=years),'lights':archive_lights(van,light) if light else []}
