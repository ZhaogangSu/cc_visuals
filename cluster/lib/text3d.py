"""【04:05 起改了】对白不再是立体字。speak / name_card / note 照旧调用，但只登记成电影字幕（cluster/lib/subs.py 排版），
画面里不出现；返回的 Line 照旧能用（物体都藏着）。真要字长在景里（雪地上的、墙上影子的、印在东西上的），写 scene=True，一场最多一处。
take.py 最后一行写 T.finish(cam)：带环境变量 FILM_SUBS=1 跑时，写出 cluster/subs/SS-NN.json（时间单位秒，从本镜第一帧算）。

特效字幕公用库（Blender 5.3，只用 bpy，不渲染）。

    import sys, os; sys.path.insert(0, os.path.join(ROOT,'cluster/lib')); import text3d as T
    s = T.speak('Anthony', '你是谁？', en='Who the fuck are you?', start=48, dur=40,
                loc=(0,2,1.4), face=cam, size=0.30)          # face: 给相机就朝着它；或给 rot=(x,y,z)
    s.leave(140, 'dust')          # 到第140帧开始散；不写就一直留在现场
    T.name_card('Anthony', start=48, end=170, above=s)       # 头一次出场
    T.note('Faema E61　1961年', at=(…), to=(…), start=…, end=…, face=cam)   # 引线标注

speak 返回 Line：.root 空物体（可以再动它、挂到车上）、.chars 每个字的 {'o','ch','f','x','w'}、.w .h 尺寸(米)。
words=[('你',48),('是',55)…] 给每个字的帧；或 json_times()；都不给就按字数匀开、标点停顿。
每个字三层：pos（出场位移）、jit（站住以后的动）、字本身（缩放），互不打架。
出场 enter: rise slam stamp pop flicker breath type write still；离场 leave: fade dust drop melt cut
覆盖角色设定：color= mat= glow= enter= stay= font= weight=
"""
import bpy, json, math, os, random
from mathutils import Vector, Matrix, Euler
HERE=os.path.dirname(os.path.abspath(__file__)); FONTS=os.path.join(os.path.dirname(HERE),'fonts')
CAST=json.load(open(os.path.join(HERE,'cast.json'),encoding='utf-8'))
MISSING=json.load(open(os.path.join(FONTS,'missing.json'),encoding='utf-8'))
_W={}
LINES=[]
CUES=[]
_IN=[0]
PAUSE={'，':3,'、':2,'。':6,'？':6,'！':6,'；':5,'：':4,',':2,'.':4,'?':5,'!':5,'…':3,'—':2}

def font(name):
    p=os.path.join(FONTS,name)
    for f in bpy.data.fonts:
        if f.get('src')==name: return f
    f=bpy.data.fonts.load(p); f['src']=name; f.pack(); return f

def _font_for(ch,name,bold=False):
    if ch in MISSING.get(name,''): name='NotoSansSC-Bold.otf' if bold else 'NotoSansSC-Regular.otf'
    return name

def _advance(ch,fname):
    """字宽，单位是字高 1。量一次就记住。"""
    k=(ch,fname)
    if k in _W: return _W[k]
    sc=bpy.data.scenes.get('zz_measure') or bpy.data.scenes.new('zz_measure')   # 空场景里量，不让整场重算
    def m(s):
        c=bpy.data.curves.new('_m','FONT'); c.body=s; c.font=font(fname); c.size=1
        o=bpy.data.objects.new('_m',c); sc.collection.objects.link(o)
        sc.view_layers[0].update(); w=o.dimensions.x
        bpy.data.objects.remove(o); bpy.data.curves.remove(c); return w
    _W[k]=max(.05,m('H'+ch+'H')-m('HH'))*(1.08 if ord(ch)>=0x2E80 else 1.03); return _W[k]

def _fc(o):
    """取物体（或数据块）的全部 fcurve，兼容 5.x 的分层动作。"""
    a=o.animation_data.action if o.animation_data else None
    if not a: return []
    if hasattr(a,'layers') and len(a.layers):
        slot=o.animation_data.action_slot
        out=[]
        for l in a.layers:
            for s in l.strips:
                b=s.channelbag(slot) if slot else None
                if b: out+=list(b.fcurves)
        return out
    return list(getattr(a,'fcurves',[]))

def _interp(o,kind='BEZIER',easing=None,path=None):
    for fc in _fc(o):
        if path and fc.data_path!=path: continue
        for k in fc.keyframe_points:
            k.interpolation=kind
            if easing: k.easing=easing

def material(who,glow=None,color=None,mat=None):
    c=CAST.get(who,CAST['众人']); mat=mat or c['mat']; col=tuple(color or c['color']); g=c['glow'] if glow is None else glow
    n=f'TXT_{who}_{mat}_{g:.2f}_{"_".join("%.2f"%x for x in col)}'
    if n in bpy.data.materials: return bpy.data.materials[n]
    m=bpy.data.materials.new(n); m.use_nodes=True; nt=m.node_tree; N=nt.nodes; L=nt.links; N.clear()
    out=N.new('ShaderNodeOutputMaterial'); mix=N.new('ShaderNodeMixShader'); tr=N.new('ShaderNodeBsdfTransparent')
    b=N.new('ShaderNodeBsdfPrincipled'); oi=N.new('ShaderNodeObjectInfo')
    L.new(oi.outputs['Alpha'],mix.inputs[0]); L.new(tr.outputs[0],mix.inputs[1]); L.new(b.outputs[0],mix.inputs[2]); L.new(mix.outputs[0],out.inputs[0])
    P=b.inputs; P['Base Color'].default_value=(*col,1)
    # 物体颜色的 R 当发光开关，用来做闪、亮起、冷却
    sep=N.new('ShaderNodeSeparateColor'); L.new(oi.outputs['Color'],sep.inputs[0])
    mul=N.new('ShaderNodeMath'); mul.operation='MULTIPLY'; mul.inputs[1].default_value=g*{'hot':.42,'neon':.6,'light':.8,'lacquer':.5,'candle':.6,'amber':.65,'glass':.6}.get(mat,1); L.new(sep.outputs[0],mul.inputs[0]); L.new(mul.outputs[0],P['Emission Strength'])
    P['Emission Color'].default_value=(*col,1)
    pre={'light':(.4,0,0),'neon':(.25,0,0),'amber':(.4,0,0),'candle':(.5,0,0),'hot':(.55,.6,0),'paint':(.35,0,.5),'gold':(.18,1,0),
         'brass':(.28,1,0),'steel':(.32,1,0),'silver':(.2,1,0),'chalk':(.95,0,0),'lacquer':(.12,0,1),'glass':(.05,0,1),'rust':(.85,.4,0)}[mat]
    P['Roughness'].default_value,P['Metallic'].default_value,P['Coat Weight'].default_value=pre
    if mat=='glass': P['Transmission Weight'].default_value=.6; P['IOR'].default_value=1.4
    if mat in('rust','chalk','brass','steel','paint','hot','candle'):
        tc=N.new('ShaderNodeTexCoord'); nz=N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value={'chalk':60,'candle':6}.get(mat,14); nz.inputs['Detail'].default_value=8
        L.new(tc.outputs['Object'],nz.inputs['Vector']); bp=N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value=.25; bp.inputs['Distance'].default_value=.02
        L.new(nz.outputs[0],bp.inputs['Height']); L.new(bp.outputs[0],P['Normal'])
        if mat=='hot':      # 烧红的铸铁：暗的地方是黑铁，亮的地方深红到橙，不发白
            P['Base Color'].default_value=(.05,.012,.008,1); nz.inputs['Scale'].default_value=5; nz.inputs['Roughness'].default_value=.62
            cr=N.new('ShaderNodeValToRGB'); e=cr.color_ramp.elements; e[0].position=.36; e[0].color=(.16,.004,.001,1); e[1].position=.68; e[1].color=(1.0,.17,.02,1)
            q=e.new(.5); q.color=(.8,.03,.004,1); L.new(nz.outputs[0],cr.inputs[0]); L.new(cr.outputs[0],P['Emission Color'])
        if mat=='chalk':
            mr=N.new('ShaderNodeMapRange'); mr.inputs[1].default_value=.38; mr.inputs[2].default_value=.5; mr.inputs[3].default_value=.35; mr.inputs[4].default_value=1
            L.new(nz.outputs[0],mr.inputs[0]); a=N.new('ShaderNodeMath'); a.operation='MULTIPLY'; L.new(mr.outputs[0],a.inputs[0]); L.new(oi.outputs['Alpha'],a.inputs[1]); L.new(a.outputs[0],mix.inputs[0])
    return m

def char_frames(text,start,dur):
    """没有逐字时间时：按字数匀开，标点停顿。返回每个字符的帧。"""
    w=[(PAUSE.get(c,0)*.5 if c in PAUSE else (.45 if ord(c)<0x2E80 else 1.0)) for c in text]; s=sum(w) or 1; t=0; out=[]
    for x in w: out.append(start+dur*t/s); t+=x
    return out

def words_to_frames(text,words):
    """words=[(词,帧),…] 对到每个字符；词里的字按下一个词的时间匀开。"""
    out=[None]*len(text); pos=0
    for i,(w,f) in enumerate(words):
        w=w.strip(); j=text.find(w,pos)
        if j<0 or not w: continue
        nf=words[i+1][1] if i+1<len(words) else f+4*len(w)
        for k in range(len(w)): out[j+k]=f+(nf-f)*k/len(w)
        pos=j+len(w)
    last=words[0][1] if words else 1
    for i in range(len(out)):
        if out[i] is None: out[i]=last
        last=out[i]
    return out

def _wrap(text,maxw,fname):
    """按宽度折行；不把标点放行首，不拆英文单词。\\n 强制换行。"""
    lines=[];cur='';w=0;i=0;toks=[]
    while i<len(text):
        c=text[i]
        if ord(c)<0x2E80 and not c.isspace() and c not in PAUSE:
            j=i
            while j<len(text) and ord(text[j])<0x2E80 and not text[j].isspace(): j+=1
            toks.append(text[i:j]); i=j
        else: toks.append(c); i+=1
    for t in toks:
        if t=='\n': lines.append(cur);cur='';w=0;continue
        tw=sum(_advance(c,_font_for(c,fname)) for c in t)
        if w+tw>maxw and cur and t not in PAUSE and t not in '”’）》」':
            lines.append(cur);cur='';w=0
        cur+=t;w+=tw
    lines.append(cur); return lines

def _empty(n,parent=None,loc=(0,0,0)):
    o=bpy.data.objects.new(n,None); o.empty_display_size=.05; bpy.context.scene.collection.objects.link(o); o.parent=parent; o.location=loc; return o

def _aim(root,face,frame):
    sc=bpy.context.scene
    if frame is not None: sc.frame_set(int(frame))
    M=face.evaluated_get(bpy.context.evaluated_depsgraph_get()).matrix_world
    root.rotation_euler=M.to_euler()     # 与像平面平行，字永远端正

class Line:
    def leave(s,frame,how='fade',dur=24,seed=0):
        r=random.Random(seed+int(frame)); n=max(1,len(s.chars))
        for i,c in enumerate(s.chars):
            o=c['o']; p=c['pos']; j=c['jit']; f=frame+(i*dur*.6/n if how!='cut' else 0)
            _drop_after(o,'color',f)
            base=list(o.color)
            o.color=base; o.keyframe_insert('color',frame=f)
            o.color=(base[0]*(.3 if how!='cut' else 0),base[1],base[2],0); o.keyframe_insert('color',frame=f+(1 if how=='cut' else dur*.5))
            if how in('dust','melt','drop'):
                j.keyframe_insert('location',frame=f); j.keyframe_insert('rotation_euler',frame=f); L=Vector(j.location); h=s.size
                if how=='dust': j.location=L+Vector((r.uniform(.2,1.4)*h,r.uniform(.2,1.2)*h,r.uniform(-.6,.6)*h)); j.rotation_euler=[r.uniform(-1.2,1.2) for _ in range(3)]
                if how=='melt': j.location=L+Vector((0,-1.2*h,0))
                if how=='drop': j.location=L+Vector((r.uniform(-.2,.2)*h,-s.drop,r.uniform(-.1,.3)*h)); j.rotation_euler=[r.uniform(-1.6,1.6) for _ in range(3)]
                j.keyframe_insert('location',frame=f+dur*.6); j.keyframe_insert('rotation_euler',frame=f+dur*.6)
                for fc in _fc(j):
                    for k in fc.keyframe_points:
                        if abs(k.co.x-f)<.01: k.interpolation='QUAD'; k.easing='EASE_IN'
        return s

def _drop_after(o,path,f):
    for fc in _fc(o):
        if fc.data_path==path:
            for k in reversed(list(fc.keyframe_points)):
                if k.co.x>f: fc.keyframe_points.remove(k)
            for i in range(4):
                if fc.array_index==i: o.color[i]=fc.evaluate(f)

def _animate(c,f,enter,stay,h,glow_on,r,end):
    o,p,j=c['o'],c['pos'],c['jit']
    def col(fr,g,a): o.color=(g,1,1,a); o.keyframe_insert('color',frame=fr)
    def P(fr,v): p.location=Vector(c['base'])+Vector(v); p.keyframe_insert('location',frame=fr)
    def S(fr,v): o.scale=(v,v,v); o.keyframe_insert('scale',frame=fr)
    def R(fr,v): p.rotation_euler=v; p.keyframe_insert('rotation_euler',frame=fr)
    if enter=='still': col(1,1,1)
    elif enter=='rise': col(f-1,0,0);P(f-1,(0,-.35*h,0));col(f+7,1.25,1);P(f+9,(0,0,0));col(f+18,1,1)
    elif enter=='slam':
        col(f-3,2.5,0);col(f-2,2.5,1);P(f-3,(0,.1*h,3.2*h));P(f,(0,0,0));S(f-3,1.5);S(f,1.12);S(f+4,1);col(f+1,3,1);col(f+16,1,1)
        R(f,(0,0,r.uniform(-.10,.10)));R(f+3,(0,0,r.uniform(-.03,.03)))
    elif enter=='stamp': col(f-1,1.6,0);col(f,1.6,1);S(f-1,1.35);S(f+2,1);col(f+10,1,1)
    elif enter=='pop': col(f-1,1.4,0);col(f,1.4,1);S(f-1,.2);S(f+3,1.18);S(f+6,1);col(f+9,1,1)
    elif enter=='flicker':
        col(f-1,0,0)
        for d,g in((0,1.6),(1,.1),(3,1.2),(4,.2),(6,1.5),(9,1)): col(f+d,g,1 if g>.15 else .55)
    elif enter=='breath': col(f-1,.2,0);P(f-1,(0,-.05*h,-.25*h));S(f-1,.86);col(f+14,1,.92);P(f+22,(0,0,0));S(f+22,1)
    elif enter=='type': col(f-1,0,0);col(f,1.8,1);col(f+5,1,1)
    elif enter=='write': col(f-1,.4,0);S(f-1,1.08);col(f+6,1,1);S(f+7,1)
    if enter in('type','flicker'): _interp(o,'CONSTANT',path='color')
    if enter=='slam': _interp(p,'QUAD','EASE_IN',path='location')
    if stay!='still':
        a,per={'bob':(.03,34),'shake':(.018,2.6),'flame':(.02,7)}[stay]; t=f+8; k=0
        while t<end:
            j.location=(r.uniform(-a,a)*h*(.4 if stay=='bob' else 1),r.uniform(-a,a)*h*(1.5 if stay=='flame' else 1),0); j.keyframe_insert('location',frame=t); t+=per; k+=1

def speak(who,zh,en='',start=1,dur=None,loc=(0,0,1.5),rot=None,face=None,size=.25,width=12,align='CENTER',words=None,words_en=None,scene=False,
          en_scale=.42,gap=.06,line=1.22,seed=1,end=None,bevel=.006,depth_scale=1,shadow=True,drop=1.5,aim_frame=None,light=True,**kw):
    """zh 大字，en 小字（排在下方）。size 是中文字高(米)，width 是一行最多几个字宽。返回 Line。"""
    c=dict(CAST.get(who,CAST['众人'])); c.update({k:v for k,v in kw.items() if v is not None})
    dur=dur or max(12,len(zh)*5); end=end or bpy.context.scene.frame_end; r=random.Random(f'{seed}{who}{zh}{start}')
    M=material(who,c['glow'],c['color'],c['mat']); L=Line(); L.size=size; L.drop=drop; L.chars=[]; L.who=who; L.start=start
    root=L.root=_empty(f'LINE_{who}_{start}',None,loc)
    if rot is not None: root.rotation_euler=rot
    elif face is not None: _aim(root,face,aim_frame or start+dur/2)
    else: root.rotation_euler=(math.pi/2,0,0)
    blocks=[(zh,c['font'],size,words)]
    if en: blocks.append((en,c['latin'],size*en_scale,words_en))
    y=0;W=0
    for bi,(txt,fn,h,wd) in enumerate(blocks):
        flat=''.join(txt.split('\n')); fr=words_to_frames(flat,wd) if wd else char_frames(flat,start,dur); idx=0
        for ln in _wrap(txt,width*size/h,fn):
            lw=sum(_advance(ch,_font_for(ch,fn)) for ch in ln)*h; W=max(W,lw)
            x={'CENTER':-lw/2,'LEFT':0,'RIGHT':-lw}[align]
            for ch in ln:
                f2=_font_for(ch,fn); w=_advance(ch,f2)*h
                f=fr[min(idx,len(fr)-1)]; idx+=1
                if not ch.isspace():
                    key=f'TXT_{f2}_{ord(ch):x}_{c["weight"]:.2f}'; cu=bpy.data.curves.get(key)
                    if not cu:
                        cu=bpy.data.curves.new(key,'FONT'); cu.body=ch; cu.font=font(f2); cu.size=1; cu.extrude=c['weight']/2*depth_scale
                        cu.bevel_depth=bevel if c['weight'] else 0; cu.bevel_resolution=1; cu.resolution_u=6; cu.offset=-bevel if c['weight'] else 0; cu.align_x='CENTER'
                    p=_empty('pos',root,(x+w/2,y,0)); j=_empty('jit',p); hld=_empty('siz',j); hld.scale=(h,h,h)
                    o=bpy.data.objects.new(f'{who}_{ch}',cu); bpy.context.scene.collection.objects.link(o); o.parent=hld
                    if not cu.materials: cu.materials.append(M)
                    o.material_slots[0].link='OBJECT'; o.material_slots[0].material=M
                    o.visible_shadow=shadow
                    d={'o':o,'pos':p,'jit':j,'ch':ch,'f':f,'x':x+w/2,'w':w,'base':(x+w/2,y,0)}
                    _animate(d,f,c['enter'],c['stay'],h,1,r,end); L.chars.append(d)
                x+=w
            y-=h*line
        y-=gap*size-(size*.45 if en and bi==0 else 0)
    L.w=W; L.h=-y; L.zh=zh; L.scene=scene; LINES.append(L)
    if not _IN[0] and not scene: CUES.append({'k':'line','who':who,'zh':zh.replace('\n',''),'en':en,'f0':start,'f1':start+dur})
    if light and c['glow']>=1.5:      # 发光的字把周围照亮一点，跟着字的出现亮起来
        ld=bpy.data.lights.new('TXTLIGHT','AREA'); ld.shape='RECTANGLE'; ld.size=max(W,.1); ld.size_y=size; ld.color=[max(.02,v) for v in c['color']]
        e=c['glow']*W*size*5; lo=L.light=bpy.data.objects.new('TXTLIGHT',ld); bpy.context.scene.collection.objects.link(lo); lo.parent=root; lo.location=(0,-L.h/2,size*.6)
        lo.rotation_euler=(math.pi,0,0); lo.visible_camera=False
        # 朝字背后的墙和物件照
        for f,v in((start-1,0),(start+dur,e)): ld.energy=v; ld.keyframe_insert('energy',frame=f)
    if not scene:
        for o in [root,*root.children_recursive]: o.hide_render=True; o.hide_viewport=True
    return L

def name_card(who,start,end,above=None,loc=None,face=None,size=None,title=None):
    """头一次出场：姓名和身份，小字，压在话的上方左侧。"""
    t=title or CAST.get(who,{}).get('id') or who; a,_,b=t.partition('　'); CUES.append({'k':'card','who':who,'name':a,'role':b,'f0':start,'f1':end}); _IN[0]+=1
    s=size or (above.size*.42 if above else .1); L=speak('标注',t,start=start,dur=min(24,len(t)*1.5),loc=loc or (0,0,0),face=face,size=s,width=40,align='LEFT',color=CAST.get(who,CAST['众人'])['color'],light=False,shadow=False)
    if above: L.root.parent=above.root; L.root.rotation_euler=(0,0,0); L.root.location=(-above.w/2,above.size*1.25,0)
    L.leave(end,'fade'); _IN[0]-=1; return L

def note(text,at,to,start,end,face=None,rot=None,size=.05,color=(1,1,1),line_w=.0018,align='LEFT'):
    """实物标注：从 to（实物上的点）拉一根细线到 at，再打出字。text 里 \\n 前面是名字，后面是一行说明。"""
    CUES.append({'k':'note','zh':text,'f0':start,'f1':end,'at':tuple(at),'to':tuple(to)}); _IN[0]+=1
    L=speak('标注',text,start=start+8,dur=min(30,len(text)*1.4),loc=at,face=face,rot=rot,size=size,width=26,align=align,color=color,light=False,shadow=False)
    cu=bpy.data.curves.new('NOTELINE','CURVE'); cu.dimensions='3D'; cu.bevel_depth=line_w; sp=cu.splines.new('POLY'); sp.points.add(1)
    sp.points[0].co=(*to,1); sp.points[1].co=(*at,1); cu.materials.append(material('标注',2.2,color)); o=bpy.data.objects.new('NOTELINE',cu); bpy.context.scene.collection.objects.link(o)
    for f,v in((start-1,0),(start+10,1),(end,1),(end+10,0)): cu.bevel_factor_end=v; cu.keyframe_insert('bevel_factor_end',frame=f)
    o.color=(1,1,1,1); o.visible_shadow=False; L.leave(end,'fade'); L.line=o; o.hide_render=True; o.hide_viewport=True; _IN[0]-=1; return L

def shake_camera(cam,frame,amount=.03,decay=14,seed=3):
    """吼的字砸下来时让相机震一下（加在 delta 上，不动原来的关键帧）。"""
    r=random.Random(seed+int(frame)); cam.delta_location=(0,0,0); cam.keyframe_insert('delta_location',frame=frame-1)
    for i in range(decay):
        a=amount*(1-i/decay)**2; cam.delta_location=[r.uniform(-a,a) for _ in range(3)]; cam.keyframe_insert('delta_location',frame=frame+i)
    cam.delta_location=(0,0,0); cam.keyframe_insert('delta_location',frame=frame+decay)

def audit(cam,step=15,safe=.03,min_h=.05,bottom=.0):
    """在 take.py 末尾临时调用，查字：出画、太小、两句叠在一起、背对镜头。只打印，不改东西。交片前应当没有“坏”。"""
    from bpy_extras.object_utils import world_to_camera_view as wv
    sc=bpy.context.scene; bad={}
    for f in range(1,sc.frame_end+1,step):
        sc.frame_set(f); dg=bpy.context.evaluated_depsgraph_get(); C=cam.evaluated_get(dg); rects=[]
        for L in LINES:
            if L.who=='标注' or not L.scene: continue
            vis=[c for c in L.chars if c['o'].evaluated_get(dg).color[3]>.5 and f>=c['f']]
            if len(vis)<max(1,len(L.zh)*.3): continue
            P=[];hs=[]
            for c in vis:
                o=c['o'].evaluated_get(dg); b=[wv(sc,C,o.matrix_world@Vector(q)) for q in o.bound_box]
                xs=[q.x for q in b]; ys=[q.y for q in b]; P.append((min(xs),min(ys),max(xs),max(ys),min(q.z for q in b))); hs.append(max(ys)-min(ys))
            on=[q for q in P if q[4]>0 and q[2]>0 and q[0]<1 and q[3]>0 and q[1]<1]
            if not on: continue
            cut=[q for q in on if q[0]<safe or q[2]>1-safe or q[1]<safe or q[3]>1-safe]
            K=lambda t:bad.setdefault((L.who,L.zh[:14],t),[]).append(f)
            age=f-L.start
            if len(cut)>len(P)*.15: K('出画')
            if max(hs)<min_h*.8: K('太小')
            x=[wv(sc,C,c['o'].evaluated_get(dg).matrix_world.translation).x for c in (vis[0],vis[min(3,len(vis)-1)])]
            if len(vis)>3 and x[1]<x[0]-.002: K('反字')
            r=(min(q[0] for q in on),min(q[1] for q in on),max(q[2] for q in on),max(q[3] for q in on)); rects.append((L,r))
        for i in range(len(rects)):
            for k in range(i):
                a,b=rects[i][1],rects[k][1]; w=min(a[2],b[2])-max(a[0],b[0]); h=min(a[3],b[3])-max(a[1],b[1])
                if w>.02 and h>.015: bad.setdefault((rects[k][0].zh[:10],rects[i][0].zh[:10],'两句叠在一起'),[]).append(f)
    for k,v in bad.items(): print('坏字',k[2],k[0],k[1],'帧',v[0],'到',v[-1],f'({len(v)*step/30:.1f}秒)')
    if not bad: print('坏字 没有')
    return bad

def narr(zh,start,end):
    """旁白字幕，没有声音。能靠画面说清的就不要写。"""
    CUES.append({'k':'narr','zh':zh,'f0':start,'f1':end})

def finish(cam=None):
    """take.py 最后一行。平时什么都不做；FILM_SUBS=1 时写 cluster/subs/SS-NN.json。"""
    if not os.environ.get('FILM_SUBS'): return
    import sys
    from bpy_extras.object_utils import world_to_camera_view as wv
    sc=bpy.context.scene; cam=cam or sc.camera; fps=sc.render.fps/sc.render.fps_base; f00=sc.frame_start; out=[]
    N=[c for c in CUES if c['k']=='note']; P={id(c):[] for c in N}
    if N:
        for f in range(int(min(c['f0'] for c in N)),int(max(c['f1'] for c in N))+3,2):
            sc.frame_set(f); C=cam.evaluated_get(bpy.context.evaluated_depsgraph_get())
            for c in N:
                if c['f0']<=f<=c['f1']+2:
                    a,b=wv(sc,C,Vector(c['to'])),wv(sc,C,Vector(c['at']))
                    if a.z>0 and b.z>0: P[id(c)].append([round((f-f00)/fps,3),round(a.x,5),round(1-a.y,5),round(b.x,5),round(1-b.y,5)])
    for c in CUES:
        d={k:v for k,v in c.items() if k not in('f0','f1','at','to')}; d['t0']=round((c['f0']-f00)/fps,3); d['t1']=round((c['f1']-f00)/fps,3)
        if c['k']=='note':
            d['path']=P[id(c)]
            if not d['path']: continue
        out.append(d)
    t=os.path.basename(os.path.dirname(os.path.abspath(sys.argv[sys.argv.index('-P')+1]))); p=os.path.join(os.path.dirname(HERE),'subs'); os.makedirs(p,exist_ok=True)
    json.dump({'take':t,'seconds':(sc.frame_end-f00+1)/fps,'cues':out},open(os.path.join(p,t+'.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=1); print('字幕',t,len(out))
