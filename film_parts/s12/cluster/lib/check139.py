"""render script"""
import bpy,sys,os,json,re,math,time
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view as wv
T=sys.argv[sys.argv.index('--')+1];R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));S=bpy.context.scene;out=[];say=lambda *a:out.append(' '.join(map(str,a)))
d=os.path.join(R,'takes',T);src=open(d+'/take.py').read();J=json.load(open(d+'/take.json'));N=J['frames'];cut={x['take']:x['frames'] for x in json.load(open(R+'/cuts/11.json'))['takes']}
if S.frame_start!=1 or S.frame_end!=N or cut.get(T)!=N:say('帧数不一致：场景',S.frame_start,S.frame_end,'take.json',N,'剪辑表',cut.get(T))
code='\n'.join(l.split('#')[0] for l in src.splitlines())
for p in(r'bpy\.ops\.render',r'save_as_mainfile|save_mainfile',r'resolution_[xy]\s*=',r'cycles\.samples',r'\.device\s*=',r'urllib|requests|socket',r'subprocess',r'/tmp/|/home/',r'random\.(random|uniform|gauss|choice)\(|np\.random\.(rand|uniform|normal)\('):
    if re.search(p,code):say('源码里有不许的写法',p)
if 'finish(' not in code:say('末尾缺 T.finish(cam)')
def fl(F):
    o=[];F=sorted(F)
    for f in F:
        if o and f-o[-1][1]<=6:o[-1][1]=f
        else:o.append([f,f])
    return ' '.join(f'{a}-{b}' if a!=b else str(a) for a,b in o[:8])

P=[];Q=[]
for f in range(1,N+1):
    S.frame_set(f);c=S.camera;dg=bpy.context.evaluated_depsgraph_get();m=c.evaluated_get(dg).matrix_world;P.append(m.translation.copy());Q.append(m.to_quaternion())
v=[(b-a).length*30 for a,b in zip(P,P[1:])];w=[math.degrees(a.rotation_difference(b).angle)*30 for a,b in zip(Q,Q[1:])];w=[min(x,abs(10800-x)) for x in w]
print('镜头速度 米每秒：平均 %.2f 最大 %.2f(帧%d)；转速 度每秒：平均 %.0f 最大 %.0f(帧%d)'%(sum(v)/len(v),max(v),v.index(max(v))+1,sum(w)/len(w),max(w),w.index(max(w))+1))
acc=[i+1 for i in range(1,len(v)) if abs(v[i]-v[i-1])*30>25];(acc and say('镜头猛地加速或减速，帧',fl(acc)))
jk=[i+1 for i in range(1,len(w)) if abs(w[i]-w[i-1])>40];(jk and say('镜头转得一顿一顿，帧',fl(jk)))
st=[i+1 for i in range(len(v)-30) if max(v[i:i+30])<.002 and max(w[i:i+30])<.05];(st and say('镜头停死超过1秒，帧',fl(st)))

def mats(o):return [s.material for s in o.material_slots if s.material]
def rich(m):return bool(m.node_tree) and any(n.type in('TEX_IMAGE','TEX_NOISE','TEX_VORONOI','TEX_WAVE','TEX_MUSGRAVE') for n in m.node_tree.nodes)
coarse={};void=[];flat={};near=[];focus=[];sub=J.get('subject',[])
for f in [round(1+(N-1)*i/11) for i in range(12)]:
    S.frame_set(f);dg=bpy.context.evaluated_depsgraph_get();c=S.camera.evaluated_get(dg);M=c.matrix_world;fr=[M@x for x in c.data.view_frame(scene=S)];o=M.translation;miss=0;hit={};nd=9e9
    if c.data.type!='PERSP':continue
    for i in range(32):
        for j in range(18):
            u,t=(i+.5)/32,(j+.5)/18;p=fr[2].lerp(fr[3],u) if 0 else (fr[2].lerp(fr[1],u)).lerp(fr[3].lerp(fr[0],u),t);D=(p-o).normalized();org=o+D*max(c.data.clip_start,.001);ob=None
            for _ in range(8):
                ok,loc,no,ix,ob,mx=S.ray_cast(dg,org,D)
                if not ok or not(ob.hide_render or ob.name.startswith('LOOK') or re.search('haze|fog|雾|vapo|steam|snowfall',ob.name,re.I)):break
                org=loc+D*.002
            if not ok:miss+=1;continue
            z=(loc-o).length;nd=min(nd,z);hit[ob.name]=hit.get(ob.name,0)+1
            if z<1.5 and ob.type=='MESH' and len(ob.data.polygons)<200 and not any(rich(m) for m in mats(ob)):coarse.setdefault(ob.name,[]).append(f)
    if miss>200:void.append((f,round(miss/576*100)))
    if nd<.012:near.append(f)
    for n,k in hit.items():
        if k>259 and not any(rich(m) for m in mats(bpy.data.objects.get(n) or S.objects[0])):flat.setdefault(n,[]).append(f)
    dd=c.data.dof
    if not dd.use_dof:focus.append(f)
    for a,b,n in sub:
        if a<=f<=b and n in S.objects:
            q=S.objects[n].evaluated_get(dg);B=[wv(S,c,q.matrix_world@Vector(x)) for x in q.bound_box];x0,x1,y0,y1=min(e.x for e in B),max(e.x for e in B),min(e.y for e in B),max(e.y for e in B);cy=(y0+y1)/2
            if min(e.z for e in B)<0 or x1<0 or x0>1 or y1<0 or y0>1:say('主体出画',n,'帧',f)
            elif cy<.2:say('主体压在字幕区',n,'帧',f)
            elif (x1-x0)*(y1-y0)<.004:say('主体太小',n,'帧',f)
            elif n not in hit:say('主体可能被挡住',n,'帧',f)
if void:say('大片空的（帧,百分比）',void)
if near:say('镜头贴着或穿进东西，帧',near)
if focus:say('没开景深，帧',focus)
for n,F in coarse.items():say('1.5米内的粗模型、没有纹理：',n,'帧',F)
for n,F in flat.items():say('一片平的占了近半画面：',n,'帧',F)

mv=[o for o in S.objects if o.type in('MESH','CURVE') and not o.hide_render and (o.animation_data or (o.parent and o.parent.animation_data))][:400];last={};tp={}
for f in range(1,N+1,1 if len(mv)<150 else 2):
    S.frame_set(f);C=S.camera
    for o in mv:
        a=wv(S,C,o.matrix_world.translation)
        if o.name in last and a.z>0:
            b=last[o.name]
            if b.z>0 and max(abs(a.x-b.x),abs(a.y-b.y))>.35 and 0<a.x<1 and 0<a.y<1 and not o.hide_render:tp.setdefault(o.name,[]).append(f)
        last[o.name]=a
for n,F in list(tp.items())[:10]:say('一帧跳过三分之一画面以上：',n,'帧',fl(F))

E=[(o.data.energy,o.name) for o in S.objects if o.type=='LIGHT' and not o.hide_render and o.data.energy>0];print('灯',len(E),'最强',[(n,round(e,1)) for e,n in sorted(E,reverse=True)[:5]])
mem=0
for i in bpy.data.images:
    if i.source in('FILE','SEQUENCE','MOVIE') and i.users:
        mem+=i.size[0]*i.size[1]*4*(4 if i.is_float else 1)
        if not i.packed_file and not bpy.path.abspath(i.filepath).startswith(R):say('贴图没打包、路径在外面：',i.name,i.filepath)
        if i.size[0]==0:say('贴图坏了：',i.name)
fc=sum(len(o.data.polygons) for o in S.objects if o.type=='MESH' and not o.hide_render);print('面数',fc,'贴图内存 %.1fGB'%(mem/2**30))
try:
    import text3d as X;Z=sorted([c for c in X.CUES if c['k'] in('line','narr')],key=lambda c:c['f0'])
    for i,c in enumerate(Z):
        need=max(1.3,sum(1 if ord(x)>0x2e80 else .52 for x in c['zh'])/6+.6);end=Z[i+1]['f0'] if i+1<len(Z) else N
        if (end-c['f0'])/30<need:say('字幕来不及读：',c['zh'],'只有%.1f秒 要%.1f秒'%((end-c['f0'])/30,need))
    print('字幕',[(c.get('who','旁白'),c['zh'],round(c['f0']/30,1)) for c in Z])
except ImportError:say('没有用 text3d，字幕没登记')
print('==',T,'问题',len(out));print('\n'.join('- '+x for x in out) or '没有')
