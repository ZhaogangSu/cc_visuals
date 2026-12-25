"""render script"""
import json,os,re,subprocess,sys,glob
R=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))));os.chdir(R)
bad=[];say=print
cut=json.load(open('cluster/cuts/21.json'));say('剪辑表',str(cut)[:160])
T=sorted(d for d in os.listdir('cluster/takes') if re.fullmatch(r'21-\d\d',d));tot=0
tracked=set(subprocess.run(['git','-c','core.quotepath=off','ls-files'],capture_output=True,text=True).stdout.split('\n'))
NET=re.compile(r'\b(requests|urllib|socket|subprocess|os\.system|pip)\b');SAVE=re.compile(r'(save_as_mainfile|save_mainfile|render\.render\(|resolution_[xy]\s*=|cycles\.samples\s*=)')
for t in T:
    d='cluster/takes/'+t;j=json.load(open(d+'/take.json'));tot+=j['frames']
    for f in glob.glob(d+'/*'):
        if os.path.isfile(f) and f not in tracked:bad.append('没进库 '+f)
    for f in glob.glob(d+'/*.py'):
        s=open(f).read()
        if NET.search(s):bad.append(f'{f} 有联网或开进程：{NET.search(s).group(0)}')
        if SAVE.search(s):bad.append(f'{f} 动了渲染或存盘：{SAVE.search(s).group(0)}')
        if '/tmp/' in s or '/home/' in s:bad.append(f+' 写死了本机路径')
        for m in re.findall(r"[\"'](cluster/[^\"'*{}%]+\.\w+)[\"']",s):
            if m not in tracked:bad.append(f'{f} 用到的 {m} 不在库里')
    last=[x for x in open(d+'/take.py').read().split('\n') if x.strip()][-1]
    if 'finish' not in last:bad.append(t+' 最后一行不是 T.finish：'+last[:60])
    if not os.path.exists(f'cluster/preview/{t}.jpg'):bad.append(t+' 没有预览图')
    if not os.path.exists(f'cluster/subs/{t}.json'):bad.append(t+' 没有字幕文件')
    say(t,j['frames'],'帧',j['set'])
say('合计',tot,'帧',tot/30,'秒')
if tot!=3030:bad.append('总帧数不是 3030')
S=[f for f in tracked if f.startswith('cluster/') and os.path.exists(f)]
for f in S:
    if os.path.getsize(f)>90e6:bad.append('超过 90MB '+f)
n=sum(os.path.getsize(f) for f in S if f.startswith('cluster/sets/') and re.search(r'21',f))/1e6;say('第21场布景 %.0fMB'%n)
if n>400:bad.append('布景超过 400MB')
for f in ['cluster/audio/21.fx.flac','cluster/audio/21.tracks.json','素材来源.md','cluster/shots.md']:
    if f not in tracked:bad.append('没进库 '+f)
if '--blender' in sys.argv:
    ck="import bpy,os\nS=bpy.context.scene\nprint('@@',S.frame_start,S.frame_end,S.camera and S.camera.name,S.render.use_motion_blur)\nfor i in list(bpy.data.images)+list(bpy.data.libraries):\n    p=bpy.path.abspath(i.filepath)\n    if i.filepath and not getattr(i,'packed_file',None) and not os.path.exists(p):print('@@缺',i.name,p)\n"
    for t in T:
        j=json.load(open(f'cluster/takes/{t}/take.json'));r=subprocess.run(['blender','-b','--factory-startup','cluster/sets/'+j['set'],'--python-exit-code','1','-P',f'cluster/takes/{t}/take.py','--python-expr',ck],capture_output=True,text=True,errors='replace')
        L=[x for x in r.stdout.split('\n') if x.startswith('@@')];say(t,r.returncode,L[:6])
        if r.returncode or not L or f' {j["frames"]} ' not in L[0] or 'None' in L[0] or 'False' in L[0]:bad.append(f'{t} 跑不通或对不上 '+(L[0] if L else (r.stdout+r.stderr)[-300:]))
        bad+=[t+' '+x for x in L if x.startswith('@@缺')]
say('\n'.join('坏：'+b for b in bad) or '全好');sys.exit(bool(bad))
