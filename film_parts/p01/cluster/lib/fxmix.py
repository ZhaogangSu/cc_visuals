#!/usr/bin/env python3
"""render script"""
import sys,os,json,subprocess as sp,numpy as np
SR=48000;R=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
J=json.load(open(sys.argv[1]));C=json.load(open(f'{R}/cluster/cuts/{J["scene"]}.json'));t=0;TK={}
for k in C['takes']:TK[k['take']]=(t,t+k['frames']/30);t+=k['frames']/30
N=round(t*SR);cache={}
def load(f):
    if f not in cache:
        p=f if os.path.isabs(f) else (f'{R}/{J["dir"]}/{f}' if os.path.exists(f'{R}/{J["dir"]}/{f}') else f'{R}/声音/{f}')
        if not os.path.exists(p):sys.exit('缺文件 '+f)
        cache[f]=np.frombuffer(sp.run(['ffmpeg','-v','error','-i',p,'-f','f32le','-ar',str(SR),'-ac','2','-'],capture_output=True,check=True).stdout,np.float32).reshape(-1,2).astype(np.float32)
    return cache[f]
def curve(v,n):
    if isinstance(v,(int,float)):return float(v)
    x,y=zip(*v);k=np.arange(0,n+480,480);return np.interp(np.arange(n),k,np.interp(k/SR,x,y)).astype(np.float32)[:,None]
def filt(y,lo=None,hi=None):
    n=len(y);m=1<<int(np.ceil(np.log2(n+4096)));f=np.fft.rfftfreq(m,1/SR);g=np.ones(len(f))
    if hi:g/=np.sqrt(1+(f/hi)**6)
    if lo:g/=np.sqrt(1+(lo/np.maximum(f,.1))**4)
    return np.fft.irfft(np.fft.rfft(y,m,axis=0)*g[:,None],m,axis=0)[:n].astype(np.float32)
def lpc(y,v):
    if isinstance(v,(int,float)):return filt(y,hi=v)
    n=len(y);hz=np.interp(np.arange(n)/SR,*zip(*v));B=[250,500,1000,2000,4000,8000,16000];L=np.log2(np.clip(hz,B[0],B[-1])/B[0]);o=np.zeros_like(y)
    for i,b in enumerate(B):
        w=np.clip(1-abs(L-i),0,1).astype(np.float32)[:,None]
        if w.any():o+=filt(y,hi=b)*w
    return o
G=np.random.default_rng(14)
def ir(kind):
    d,lo,hi,pre,early={'street':(2.6,120,4200,.045,[(.07,.6),(.11,.5),(.19,.45),(.31,.3)]),'car':(.18,150,6000,.002,[(.004,.6),(.009,.4)]),'room':(.55,120,6500,.006,[(.011,.6),(.019,.5),(.03,.3)]),'coffin':(.25,80,700,.001,[(.003,.8)]),'hall':(1.8,90,5000,.02,[(.03,.6),(.05,.5)])}[kind]
    n=int((d*1.1)*SR);x=G.standard_normal((n,2))*np.exp(-6.9*np.arange(n)/SR/d)[:,None]*.35;p=int(pre*SR);x[:p]=0
    for a,g in early:x[int(a*SR)]+=[g*G.uniform(3,6),g*G.uniform(3,6)]
    x=filt(x.astype(np.float32),lo,hi);return x/np.sqrt((x**2).sum()/2)
BUS={};out=np.zeros((N,2),np.float32);REG=[];stems={}
for tr in J['tracks']:
    ts=[]
    for c in tr['clips']:
        a,b=TK[c['take']];s=a+((c['f']-1)/30 if 'f' in c else c.get('at',0));y=load(c['file'])[int(c.get('start',0)*SR):]
        sd=c.get('speed',1)
        if sd!=1:
            q=np.arange(0,len(y)-1,sd);y=np.stack([np.interp(q,np.arange(len(y)),y[:,i]) for i in(0,1)],1).astype(np.float32)
        d=c.get('dur') or (TK[c['to']][1]-s if 'to' in c else len(y)/SR)
        if c.get('loop') and len(y)<d*SR:
            xf=min(int(.8*SR),len(y)//4);w=np.linspace(0,1,xf,dtype=np.float32)[:,None];L=y[:len(y)-xf].copy();L[:xf]=L[:xf]*np.sqrt(w)+y[len(y)-xf:]*np.sqrt(1-w)
            first=y[:len(y)-xf];y=np.concatenate([first]+[L]*(int(d*SR/len(L))+2))
        n=min(len(y),int(d*SR),N-int(s*SR));y=y[:n].copy()
        if n<=0:print('空的一段',tr['name'],c);continue
        if c.get('hp'):y=filt(y,lo=c['hp'])
        if c.get('lp'):y=lpc(y,c['lp'])
        for k,e in(('fi',0),('fo',1)):
            m=min(n,int(c.get(k,.004 if k=='fi' else .02)*SR))
            if m:
                w=np.sin(np.linspace(0,np.pi/2,m,dtype=np.float32))[:,None]
                if e:y[n-m:]*=w[::-1]
                else:y[:m]*=w
        y*=10**(curve(c.get('db',0),n)/20);p=curve(c.get('pan',0),n);l,r=(np.cos((p+1)*np.pi/4)*1.414,np.sin((p+1)*np.pi/4)*1.414)
        if isinstance(p,float):
            if p:
                m=y.mean(1,keepdims=True);y=(y*(1-abs(p))+m*abs(p))*np.array([[l,r]],np.float32)
        else:m=y.mean(1,keepdims=True);y=np.concatenate([m*l,m*r],1)
        y=y.astype(np.float32);i=int(s*SR);j=max(0,-i);out[i+j:i+n]+=y[j:]
        for k,g in c.get('send',[]):BUS.setdefault(k,np.zeros((N,2),np.float32))[i+j:i+n]+=y[j:]*10**(g/20)
        ts.append({'t0':round(s,3),'t1':round(s+n/SR,3),'source':c['file'],**{k:c[k] for k in('db','pan','lp','hp','speed','send','loop') if k in c}})
    REG.append({'name':tr['name'],'layer':tr.get('layer',''),'clips':ts})
for k,b in BUS.items():
    I=ir(k);m=1<<int(np.ceil(np.log2(N+len(I))));w=np.fft.irfft(np.fft.rfft(b,m,axis=0)*np.fft.rfft(I,m,axis=0),m,axis=0)[:N].astype(np.float32)
    if k in J.get('gate',{}):w*=10**(curve(J['gate'][k],N)/20)
    out+=w
o=sys.argv[1].replace('.tracks.src.json','')
def lufs(y):
    e=sp.run(['ffmpeg','-hide_banner','-f','f32le','-ar',str(SR),'-ac','2','-i','-','-af','ebur128=peak=true','-f','null','-'],input=y.astype(np.float32).tobytes(),capture_output=True).stderr.decode()[-900:];g=lambda k:float(e.split(k)[1].split()[0]);return g('I:'),g('Peak:')
I0,_=lufs(out);y=out*10**((J.get('lufs',-20)-I0)/20);th=10**(J.get('peak',-3.5)/20)
pk=np.abs(y).max(1);h=96;m=int(np.ceil(N/h));e=np.pad(pk,(0,m*h-N)).reshape(m,h).max(1);W=5;e=np.max(np.stack([np.roll(e,k) for k in range(-W,W+1)]),0);g=np.minimum(1,th*.97/np.maximum(e,1e-9))
for i in range(1,m):g[i]=min(g[i],g[i-1]+(1-g[i-1])*.02)
g=np.convolve(np.pad(g,W,mode='edge'),np.ones(2*W+1)/(2*W+1),'valid');y=np.clip(y*np.interp(np.arange(N),np.arange(m)*h+h/2,g)[:,None],-th,th);I1,P1=lufs(y)
sp.run(['ffmpeg','-v','error','-y','-f','f32le','-ar',str(SR),'-ac','2','-i','-','-sample_fmt','s32',o+'.fx.flac'],input=y.astype(np.float32).tobytes(),check=True)
CAT={}
for q in sorted(os.listdir(f'{R}/{J["dir"]}')):
    if q.startswith('catalog') and q.endswith('.json'):CAT.update({x['file']:x for x in json.load(open(f'{R}/{J["dir"]}/{q}'))})
used=sorted({c['source'] for r in REG for c in r['clips']});src={f:{k:CAT[f][k] for k in('author','license','url') if k in CAT[f]} if f in CAT else J.get('sources',{}).get(f,'没有记录') for f in used}
W30=[(a,sum(any(c['t0']<a+30 and c['t1']>a for c in r['clips']) for r in REG)) for a in np.arange(0,max(1,t-30)+.1,1)]
json.dump({'scene':J['scene'],'seconds':t,'lufs':I1,'peak':P1,'min_tracks_in_30s':min(W30,key=lambda x:x[1])[1],'tracks':REG,'sources':src},open(o+'.tracks.json','w'),ensure_ascii=False,indent=1)
mi=min(W30,key=lambda x:x[1]);print(f'{o}.fx.flac {N/SR:.3f}秒 {I1} LUFS 峰 {P1} dBFS 共{len(REG)}轨 {len(used)}个素材 最稀的30秒从{mi[0]:.0f}秒起 {mi[1]}轨');print('没记来源:',[f for f in used if src[f]=='没有记录'])
