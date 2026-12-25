"""电影字幕（全片唯一一套）。对白、旁白、时间地点、实物标注、人物出场，都由这里排版。只用标准库，出 ASS，由 ffmpeg 烧进画面，矢量，540p 到 4K 都清楚。

    python3 subs.py 出.ass 场.json            # 场.json: {"cues":[…], "seconds":秒}
    python3 subs.py --check 场.json …          # 只查：上屏不足1.2秒、每秒超过7个字的，和断成了几行

cue 种类（时间单位：秒）
  line   {"k":"line","who":"Richie","zh":"他会冷的，Paul。","en":"He's gonna be cold, Paul.","t0":3.2,"t1":4.6}
  narr   {"k":"narr","zh":"…","t0":…,"t1":…}
  card   {"k":"card","who":"Richie","name":"Richie Palmeri","role":"给 Mel 开了26年车的司机","t0":…,"t1":…}
  slug   {"k":"slug","time":"凌晨 1:10","date":"12月31日　星期四","place":"布鲁克林　日落公园","sub":"福旺蔬果批发　地下室","left":"离葬礼弥撒还有 8 小时 20 分","t0":…,"t1":…}
  note   {"k":"note","zh":"Faema E61\\n1961年出厂","t0":…,"t1":…,"path":[[秒,实物x,实物y,字x,字y],…]}   x y 是 0..1，左上角为 0
规矩：一次一人一句；每行中文不超过 18 字；句末不带逗号句号，句中逗号空一格（挨着英文名的逗号照留）；先按标点断，没有标点按词断，一行不少于4个字；要自己定断处就写｜；不弹不跳，只有很短的淡入淡出。
"""
import json,re,sys,os,gzip,math
W,H=1920,1080
NAME={'他':None,'旁白':None,'标注':None,'众人':None}
COL={'小雨':'FF8A8A','玛姬':'7FD8B0','维多利亚':'EBCB8E','Wilson':'A9E07C','外婆':'FFB56B','Richie':'E0B878','Paul':'AEBBCB','Anthony':'FF7A5C',
     'Rosalie':'E6E3D8','Sal':'C3B4DE','Haggerty':'F2B25E','Priya':'7CC4F0','翁老板':'F0756A','佟瑶':'9FDCCB','Kessler':'CF9A78','Dom':'A8B0BA','Benny':'F0A070','Bebo':'8FB2F2','Yesenia':'F0A0D0'}
def ts(t): t=max(0,t); c=round(t*100); return f'{c//360000}:{c//6000%60:02d}:{c//100%60:02d}.{c%100:02d}'
def bgr(h): return f'&H{h[4:6]}{h[2:4]}{h[0:2]}&'
def esc(s): return re.sub(r'\\[nN]','\n',s).replace('\\','＼').replace('{','（').replace('}','）').replace('\n','\\N')
def zhfix(s):
    s=re.sub(r'(?<=[A-Za-z0-9.])[ ]*[，、](?=\S)|[，、](?=[A-Za-z0-9])',lambda m:m[0].strip(),s.strip()); s=re.sub(r'(?<![A-Za-z0-9.])[，；](?=[^\sA-Za-z0-9])|；(?=\S)','\u2002',s); s=re.sub(r'。(?=[^”’」])','\u2002',s)
    return re.sub(r'[，。；、：\s\u2002]+$','',s)
def vis(s): return sum(1 if ord(c)>0x2E80 else .52 for c in s)
def split_zh(s,n=18):
    if vis(s)<=n and not re.search(r'[。？！｜].',s.rstrip('”’')): return [s]
    if len(q:=[x for x in re.split(r'(?<=[。？！｜])(?![”’」。？！])',s) if x.strip('｜')])>1:      # 先按整句断；很短的两句可以并一行
        o=[]
        for x in q:
            if o and (vis(o[-1])+vis(x)<=11 or min(vis(zhfix(o[-1])),vis(zhfix(x)))<4) and not o[-1].endswith('｜'): o[-1]+=x
            else: o.append(x)
        if len(o)>1: return [z for x in o for z in split_zh(x.strip('｜'),n)]
        return [s] if vis(s)<=n else lines_of(s,n)
    return [o for x in s.split('｜') if x for o in lines_of(x,n) if zhfix(o)]
_W=[]
def words(s):
    """切成词。词频表来自结巴分词（jieba，MIT 许可）；英文名、数字和书名连成一块不拆"""
    if not _W:
        d={}; p=os.path.join(os.path.dirname(os.path.abspath(__file__)),'zhwords.txt.gz')
        if os.path.exists(p):
            with gzip.open(p,'rt',encoding='utf-8') as h: d={a:math.log(int(b)/6.01e7) for a,b in (l.split(' ') for l in h)}
        for w in COL:
            if not w.isascii(): d[w]=-6
        _W.append(d)
    d=_W[0]; o=[]
    for m in re.finditer(r"[A-Za-z0-9$#][A-Za-z0-9.,'’&:/$%#-]*(?: [A-Za-z0-9&][A-Za-z0-9.,'’&:/$%#-]*)*|[\u4e00-\u9fff]+|\s+|.",s):
        x=m[0]
        if not '\u4e00'<=x[0]<='\u9fff': o.append(x); continue
        N=len(x); B=[(0,0)]+[(-1e9,0)]*N
        for i in range(N):
            for j in range(i+1,min(N,i+5)+1):
                g=d.get(x[i:j],-19 if j==i+1 else None)
                if g is not None and B[i][0]+g>B[j][0]: B[j]=(B[i][0]+g,i)
        q=[]; j=N
        while j: q.append(x[B[j][1]:j]); j=B[j][1]
        o+=q[::-1]
    return o
NOHEAD=set('的了吗呢吧着过们啊呀嘛么地得'); NOTAIL=set('不很是在把被就也都还再又和跟给对从向为这那每一几第没别将让')
def lines_of(s,n=18,least=4):
    """长句分行：标点后最好，没有标点就在词和词之间；不切词，每行至少 least 个字，几行长短相近"""
    if vis(s)<=n: return [s]
    T=[]
    for w in words(s):      # 收尾的标点跟着前一个词，开头的引号跟着后一个词
        if T and (re.match(r'[，。？！；：、…—”’」）》\s]',w) or T[-1][-1] in '“‘「（《'): T[-1]+=w
        else: T.append(w)
    N=len(T); V=[0]
    for w in T: V.append(V[-1]+vis(w))
    best=None
    for k in range(max(2,math.ceil(V[N]/n)),math.ceil(V[N]/n)+3):
        avg=V[N]/k; D=[{0:(0,None)}]
        for a in range(k):
            E={}
            for i,(c,_) in D[-1].items():
                for j in range(i+1,N+1):
                    L=V[j]-V[i]
                    if L>n+.6 and j>i+1: break      # 末尾的标点不上屏，容半个字
                    if (j==N)!=(a==k-1): continue
                    x=c+3*((L-avg)/avg)**2+(9 if L<least else 0)
                    if j<N:
                        e=T[j-1]; x+=0 if e[-1] in '。？！；…—' else .15 if e[-1] in '，：' else 1 if e[-1] in '、”’」）》' else 2.2+(3 if T[j][0] in NOHEAD else 0)+(2 if e in NOTAIL else 0)+(3 if T[j][:2] in('时候','时') else 0)+(1 if e[-1]=='个' else 0)
                    if j not in E or x<E[j][0]: E[j]=(x,i)
            D.append(E)
        if N in D[k] and (best is None or D[k][N][0]+1.2*k<best[0]):
            o=[]; j=N
            for a in range(k,0,-1): i=D[a][j][1]; o.append(''.join(T[i:j]).strip()); j=i
            best=(D[k][N][0]+1.2*k,o[::-1])
    return best[1] if best else [s]
def split_en(s,w):
    """按中文各段的比例切英文，尽量切在标点后。"""
    ws=s.split(); L=len(s); out=[]; i=0; acc=0; tot=sum(w)
    for k,x in enumerate(w[:-1]):
        acc+=x; tgt=L*acc/tot; best=None; p=len(' '.join(ws[:i]))
        for j in range(i+1,len(ws)):
            p=len(' '.join(ws[:j])); d=abs(p-tgt)-(12 if ws[j-1][-1] in ',.?!;—' else 0)
            if best is None or d<best[0]: best=(d,j)
        if not best: out.append(''); continue
        out.append(' '.join(ws[i:best[1]])); i=best[1]
    return out+[' '.join(ws[i:])]
def screen(d):
    """每一行字几秒上、几秒下"""
    L=[]
    for c in sorted((c for c in d['cues'] if c['k'] in('line','narr')),key=lambda c:c['t0']):
        zs=split_zh(c['zh']); w=[vis(z) for z in zs]; es=split_en(c.get('en') or '',w) if c.get('en') else ['']*len(zs); t=c['t0']; D=c['t1']-c['t0']
        for i,(z,e,x) in enumerate(zip(zs,es,w)):
            q=t+D*x/sum(w); L.append({'who':c.get('who'),'k':c['k'],'z':zhfix(z),'e':e,'a':t,'b':q,'last':i==len(zs)-1,'pos':c.get('pos')}); t=q
    L.sort(key=lambda l:l['a'])
    for i,l in enumerate(L):      # 读得完：每秒 6 字再加 0.6 秒，最短 1.3 秒；不压下一句，句间留 2 帧
        need=max(1.3,vis(l['z'])/6+.6); nxt=L[i+1]['a'] if i+1<len(L) else d.get('seconds',1e9)
        l['b']=min(max(l['b']+(.45 if l['last'] else 0),l['a']+need),max(nxt-.067,l['a']+.4)) if nxt>l['a']+.25 else l['b']
    return L
def check(d):
    """读不完的：上屏不足 1.2 秒，或每秒超过 7 个字"""
    return [dict(t=round(l['a'],2),sec=round(l['b']-l['a'],2),cps=round(vis(l['z'])/max(.01,l['b']-l['a']),1),zh=l['z']) for l in screen(d) if l['b']-l['a']<1.195 or vis(l['z'])/max(.01,l['b']-l['a'])>7.05]
def slug_y(c,d,L):
    """左上角的时间地点：同时有别的字挤在那里就往下让"""
    h=sum(78 if k=='time' else 54 if k=='left' else 40 for k in('time','date','place','sub','left') if c.get(k)); w=max([vis(c[k])*(68 if k=='time' else 36) for k in('time','date','place','sub','left') if c.get(k)] or [0]); B=[]
    for l in L:
        if l['pos']=='top' and l['a']<c['t1'] and l['b']>c['t0']: x=vis(l['z']+(l['who'] or ''))*52/2+60; B.append((W/2-x,W/2+x,112,240))
    for q in d['cues']:
        if q['k']=='note' and q['t0']<c['t1'] and q['t1']>c['t0']:
            z=q['zh'].replace('\\N','\n').split('\n'); g=max(vis(x) for x in z)*36
            for p in q['path']:
                if c['t0']-1<p[0]<c['t1']+1: x=p[3]*W; B.append((x-(0 if p[3]>=p[1] else g),x+(g if p[3]>=p[1] else 0),p[4]*H-8,p[4]*H+len(z)*42))
    hit=lambda y:any(x0<120+w+20 and x1>100 and y0<y+h+8 and y1>y-8 for x0,x1,y0,y1 in B)
    return next((y for y in range(112,620,20) if not hit(y)),112)
def build(d):
    ev=[]; add=lambda layer,a,b,style,t: ev.append(f'Dialogue: {layer},{ts(a)},{ts(b)},{style},,0,0,0,,{t}'); L=screen(d)
    up={}
    for i,l in enumerate(L):      # 真的抢话才上下两层
        l['row']=1 if any(j is not l and j.get('row')==0 and j['a']<l['b']-.1 and j['b']>l['a']+.1 for j in L[max(0,i-3):i]) else 0
        y=(150 if l['pos']=='top' else H-(150 if l['e'] else 104)-l['row']*118); who=l['who']; nm='' if l['k']=='narr' or who in NAME else f'{{\\c{bgr(COL.get(who,"D8D2C4"))}\\fs34}}{esc(who)}{{\\r}}\u2002\u2002'
        st='Narr' if l['k']=='narr' else 'Zh'; f='{\\fad(120,90)'; add(5,l['a'],l['b'],st,f'{f}\\an5\\pos({W//2},{y})}}{nm}{esc(l["z"])}')
        if l['e']: add(5,l['a'],l['b'],'En',f'{f}\\an5\\pos({W//2},{y+54})}}{esc(l["e"])}')
    for c in d['cues']:
        a,b=c['t0'],c['t1']
        if c['k']=='card':
            col=bgr(COL.get(c['who'],'D8D2C4')); add(6,a,b,'Card',f'{{\\fad(350,300)\\an1\\pos(148,826)}}{esc(c["name"])}'); add(6,a+.12,b,'Role',f'{{\\fad(350,300)\\an7\\pos(149,838)}}{esc(c["role"])}')
            add(6,a,b,'Shape',f'{{\\fad(200,300)\\an7\\pos(122,768)\\c{col}\\fscy0\\t(0,350,\\fscy100)\\p1}}m 0 0 l 4 0 4 112 0 112{{\\p0}}')
        elif c['k']=='slug':
            y=y0=slug_y(c,d,L)
            for k,st,dy,g in(('time','Time',0,78),('date','Meta',0,40),('place','Meta',0,40),('sub','Meta',0,40),('left','Left',14,40)):
                if c.get(k): add(6,a+(y-y0)/900,b,st,f'{{\\fad(500,500)\\an7\\pos(120,{y+dy})}}{esc(c[k])}'); y+=g+dy
        elif c['k']=='note':
            K=sorted(c['path']); P=[]; n=max(2,round((b-a)*30))
            for i in range(n):         # 逐帧补齐，跟着实物走
                t=a+(b-a)*i/n; j=next((k for k in range(len(K)) if K[k][0]>=t),len(K)-1); u=K[max(0,j-1)]; v=K[j]; r=0 if v[0]<=u[0] else min(1,max(0,(t-u[0])/(v[0]-u[0])))
                P.append([t]+[u[m]+(v[m]-u[m])*r for m in range(1,5)])
            for i,p in enumerate(P):
                t0=max(a,p[0]); t1=b if i+1==len(P) else min(b,P[i+1][0])
                if t1<=t0: continue
                q=P[min(i+1,len(P)-1)]; ms=max(1,round((t1-t0)*1000)); fa=lambda t:round(255*(1-min(1,max(0,(t-a)/.35),1)*1) ) if t<a+.35 else (round(255*min(1,(t-(b-.3))/.3)) if t>b-.3 else 0)
                A=f'\\alpha&H{max(0,min(255,fa(t0))):02X}&'; X=lambda u:u*W; Y=lambda v:v*H
                al=7 if p[3]>=p[1] else 9; add(4,t0,t1,'Note',f'{{\\an{al}\\move({X(p[3]):.2f},{Y(p[4]):.2f},{X(q[3]):.2f},{Y(q[4]):.2f}){A}}}'+esc(c['zh']).replace('\\N','\\N{\\rNoteS'+A+'}'))
                dx,dy=X(p[3])-X(p[1]),Y(p[4])+20-Y(p[2]); s=-10 if al==7 else 10; g=min(1,max(.02,(t0-a)/.35)); dx=(dx+s)*g; dy*=g; n=(dx*dx+dy*dy)**.5 or 1; ux,uy=-dy/n*.9,dx/n*.9
                add(3,t0,t1,'Shape',f'{{\\an7\\pos({X(p[1]):.2f},{Y(p[2]):.2f}){A}\\p4}}m {ux*8:.0f} {uy*8:.0f} l {(dx+ux)*8:.0f} {(dy+uy)*8:.0f} {(dx-ux)*8:.0f} {(dy-uy)*8:.0f} {-ux*8:.0f} {-uy*8:.0f} m -32 0 b -32 -18 -18 -32 0 -32 b 18 -32 32 -18 32 0 b 32 18 18 32 0 32 b -18 32 -32 18 -32 0{{\\p0}}')
    S=lambda n,f,fs,c='F2F0EA',sp=0,o=1.4,sh=0,bl=0,oc='90000000':f'Style: {n},{f},{fs},&H00{c[4:6]}{c[2:4]}{c[0:2]},&H00FFFFFF,&H{oc},&H00000000,0,0,0,0,100,100,{sp},0,1,{o},{sh},5,60,60,60,1'
    st=[S('Zh','Film Sans',50,sp=1),S('Narr','Film Serif',50,'EDE6D6',sp=2),S('En','Film Sans',30,'C9C6BE',sp=.3),S('Card','Film Sans',44,sp=1),S('Role','Film Sans Light',32,'DAD6CC',sp=1),
        S('Time','Film Sans Light',68,sp=2),S('Meta','Film Sans Light',33,'E4E0D6',sp=2),S('Left','Film Sans',27,'F0B25E',sp=1.5),S('Note','Film Sans',34,sp=.5),S('NoteS','Film Sans',28,'DAD6CC',sp=.5),S('Shape','Film Sans',20,o=0)]
    head=f'[Script Info]\nScriptType: v4.00+\nPlayResX: {W}\nPlayResY: {H}\nWrapStyle: 2\nScaledBorderAndShadow: yes\nYCbCr Matrix: TV.709\n\n[V4+ Styles]\nFormat: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n'
    # 每句字底下再垫一层很软的影子，亮画面上也读得清，不用黑框
    soft=[re.sub(r'^Dialogue: 5',"Dialogue: 2",e).replace('{\\fad','{\\1a&HFF&\\3a&H70&\\bord7\\blur9\\fad',1).replace('{\\r}','{\\fs50}') for e in ev if e.startswith('Dialogue: 5')]
    soft=[re.sub(r'\\c&H[0-9A-F]+&','',e) for e in soft]
    return head+'\n'.join(st)+'\n\n[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n'+'\n'.join(soft+ev)+'\n'
if __name__=='__main__' and sys.argv[1:2]==['--check']:
    n=0
    for p in sys.argv[2:]:
        d=json.load(open(p,encoding='utf-8-sig')); d=d if isinstance(d,dict) else {'cues':d}
        for l in screen(d): print(f"{p.rsplit('/',1)[-1]} {l['a']:7.2f}–{l['b']:.2f}  {l['z']}")
        for x in check(d): n+=1; print(f"  !! 读不完：{x['t']} 秒，上屏 {x['sec']} 秒，每秒 {x['cps']} 字：{x['zh']}")
    sys.exit(1 if n else 0)
if __name__=='__main__': open(sys.argv[1],'w',encoding='utf-8').write(build(json.load(open(sys.argv[2],encoding='utf-8'))))
