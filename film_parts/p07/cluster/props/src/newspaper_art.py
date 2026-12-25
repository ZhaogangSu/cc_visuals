"""render script"""
import sys,numpy as np,cv2
from PIL import Image,ImageDraw,ImageFont,ImageFilter
HDR,OUT=sys.argv[1:3];W,H=2400,4640;LL='/usr/share/fonts/truetype/liberation/';B,R,I=[LL+'LiberationSerif-%s.ttf'%k for k in('Bold','Regular','Italic')]
im=Image.new('L',(W,H),232);d=ImageDraw.Draw(im);f=ImageFont.truetype
A={
'Trains Run|Late Again':"""Commuters waited on cold platforms for a second morning on Tuesday as crews chipped ice from switches along the east side lines.
Most trains were running by noon, but some riders said the trip downtown had taken twice as long as usual.
“I left early and I was still late,” said a nurse who had stood for forty minutes with a paper cup of soup.
The transit office said the trouble began before dawn, when wet snow froze on the third rail near two outdoor stations.
Extra workers were called in overnight. They carried brooms, salt and a good deal of patience.
Service should be close to normal on Wednesday, the office said, though it asked riders to allow a little more time.
Buses fared better. The main avenues had been plowed twice by sunrise, and drivers reported only short delays.
On the side streets it was another matter. Several cars were buried to the door handles, and one owner had left a note on the windshield asking the plow to be kind.
Trains will run on a holiday schedule through Friday. Late service will be added after midnight for people going home from parties.
A lost and found desk at the central station has already collected eleven single gloves, two umbrellas and a trombone.""",
'Clear Skies,|Hard Cold':"""Today will be clear and very cold, with a high near 21 degrees and light wind from the northwest.
Tonight will be clear. The low will be 12 in the parks and about 16 near the water.
Thursday will be sunny, with a high of 25. No new snow is expected before the weekend.
High tide at the harbor is at 7:14 in the morning and 7:52 in the evening. The sun sets at 4:39.""",
'Deaths':"""ALDERWICK, Edna, 88, of the east side, on Monday, at home. She taught piano for fifty years and never raised her voice. Services will be private.
PELLUM, Walter, 79, a retired ferry captain, on Sunday, after a short illness. He leaves two daughters, a brother and a very old dog. Friends may call on Friday from two until five.
QUINBY, Rose, 93, on Saturday, in her sleep. She kept a flower stall outside the market for four decades. The family asks that in place of flowers, people feed the birds.
TARROWAY, Leon, 71, a tailor, on Monday. He is survived by his wife, three sons and a great many good coats. A service will be held on Saturday at eleven.""",
'':"""Snow fell on the city for nineteen hours and stopped a little after midnight, leaving the park white and almost silent.
By daybreak the first walkers had already cut narrow paths between the elms. Dogs went ahead of them, up to their chests.
The parks office measured eleven inches at the boathouse, the most for this date in more than twenty years.
Plows worked through the night on the avenues. Side streets would take another day, the city said, and residents were asked to leave their cars where they stood.
Schools are closed for the holiday, and the hills behind the museum filled with children before nine o’clock.
Most had sleds. Others used trays, box lids and, in one case, the lid of a trash can.
“It is the quiet I like,” said a retired teacher who had come out to feed the birds. “You can hear your own boots.”
The skating rink opened two hours late, after workers cleared the ice by hand. There was a line at the gate by then.
No serious injuries were reported. A branch came down across a footpath near the pond and was removed by noon.
Forecasters expect clear skies and hard cold through the first days of the new year, with little melting before the weekend.
Shopkeepers along the avenue spent the morning with shovels. A baker gave rolls to anyone who cleared a yard of sidewalk.
The city has used a third of its road salt for the season, an official said, and more is on its way by barge.""",
'Library Finds|a Lost Atlas':"""A book of maps that had been missing for sixty-one years came back to a branch library last week in a plain brown envelope.
There was no letter with it, only a dime taped to the first page.
The librarian said the fine would have come to more than the price of the building’s new roof. It has been forgiven.
The atlas is in good order apart from one page, where someone has drawn a small boat in pencil on the ocean.
Readers may see it in a glass case near the front desk until the end of January.""",
'Bakers Start|at Two':"""The ovens on the corner are lit at two in the morning, and by four the street smells of butter.
Four people work the early shift. They fold the dough three times and let it rest, and they do not talk much before the coffee is ready.
On the last day of the year they bake twice as much as usual and still sell out by ten.
“Cold weather is good for pastry,” the owner said. “It is good for customers, too.”""",
'Ferry Keeps|Its Bell':"""The oldest ferry on the river will keep its brass bell after neighbors asked that it not be replaced by a recording.
The bell is rung by hand at each landing. In fog it can be heard from the far shore.
Engineers had planned to remove it during repairs this winter. More than nine hundred people signed a letter.
The boat returns to service in March with a new engine, fresh green paint and the same bell.""",
'Clock Runs|Right Again':"""The clock over the market hall is telling the right time for the first time since spring.
A repairman climbed the tower on Monday and found a nest wedged behind the minute hand. It was empty.
He cleaned the gears, set the hands and left the nest on a shelf where the birds may find it.""",
'Winter Soup|for a Crowd':"""Begin with onions, and do not hurry them. Add carrots, barley and a good handful of parsley.
Cover with stock and leave the pot alone for an hour. Salt it at the end.
It will feed eight people, or four who have been out in the snow.""" ,
'Chess Club|Stays Open':"""The chess tables in the south square were cleared of snow by eight, and by nine there was a game on every one.
Players wore gloves with the fingertips cut off. A thermos went around.
The oldest member, who is ninety, won twice and went home for lunch."""}
HY={w.replace('-',''):w for w in '''com-mut-ers plat-forms morn-ing switch-es run-ning rid-ers down-town for-ty min-utes tran-sit of-fice trou-ble be-fore out-door sta-tions work-ers over-night car-ried pa-tience ser-vice nor-mal Wednes-day thought al-low lit-tle bet-ter av-e-nues sun-rise driv-ers re-port-ed on-ly de-lays an-oth-er mat-ter sev-er-al bur-ied han-dles own-er wind-shield ask-ing hol-i-day sched-ule Fri-day mid-night go-ing peo-ple par-ties cen-tral al-ready col-lect-ed elev-en sin-gle um-brel-las trom-bone north-west Thurs-day ex-pect-ed week-end har-bor eve-ning pri-vate Mon-day Sun-day Sat-ur-day re-tired cap-tain ill-ness daugh-ters broth-er flow-er out-side mar-ket de-cades fam-i-ly flow-ers sur-vived Al-der-wick play-ers fin-ger-tips ther-mos old-est mem-ber en-gi-neers neigh-bors re-placed re-cord-ing land-ing planned re-move dur-ing re-pairs win-ter hun-dred let-ter re-turns en-gine paint car-rots bar-ley hand-ful pars-ley re-pair-man climbed be-hind emp-ty cleaned wher-ev-er miss-ing six-ty li-brary en-ve-lope li-brar-i-an build-ing for-giv-en some-one pen-cil Jan-u-ary cor-ner but-ter pas-try cus-tom-ers cof-fee uni-ver-sal res-i-dents chil-dren mu-se-um teach-er in-ju-ries foot-path Fore-cast-ers melt-ing Shop-keep-ers side-walk sea-son of-fi-cial neigh-bor-hood ser-vices'''.split()}
HY.update({k.capitalize():v.capitalize() for k,v in list(HY.items())})
def width(s,ft): return ft.getlength(s)
def flow(paras,X,y,w,y1,s=34,ink=36):
    ft=f(R,s);lh=int(s*1.14);sp=ft.getlength(' ')
    while paras:
        ws=paras[0];ind=int(s*1.0);k=0
        while ws:
            if y+lh>y1: paras[0]=ws;return y
            ln=[];tw=0;lim=w-(ind if k==0 else 0)
            while ws and tw+width(ws[0],ft)+sp*.82*len(ln)<=lim: ln.append(ws.pop(0));tw+=width(ln[-1],ft)
            if not ln: ln=[ws.pop(0)];tw=width(ln[0],ft)
            g=sp if not ws or len(ln)<2 else (lim-tw)/(len(ln)-1);x=X+(ind if k==0 else 0)
            if ws and g>sp*1.9 and ws[0].strip('“”.,’') in HY:
                w0=ws[0];core=w0.strip('“”.,’');i0=w0.index(core);cut=[i0+len(''.join(HY[core].split('-')[:n])) for n in range(HY[core].count('-'),0,-1)]
                for c in cut:
                    if width(w0[:c]+'-',ft)+tw+sp*.8*len(ln)<=lim: ln.append(w0[:c]+'-');ws[0]=w0[c:];tw+=width(ln[-1],ft);g=(lim-tw)/(len(ln)-1);break
            g=min(g,sp*3.0)
            for q in ln: d.text((x,y),q,font=ft,fill=ink);x+=width(q,ft)+g
            y+=lh;k+=1
        paras.pop(0)
    return y
words=lambda t:[p.split() for p in t.strip().split('\n')]
t='The East River Courier';ft=f(B,206);l=width(t,ft);d.text(((W-l)/2,40),t,font=ft,fill=22)
d.line((90,342,W-90,342),fill=40,width=5);d.line((90,408,W-90,408),fill=40,width=3);q=f(R,40);d.text((100,347),'VOL. CXII  No. 38,914',font=q,fill=40);d.text((W/2-300,347),'NEW YORK, WEDNESDAY, DECEMBER 31',font=q,fill=40);d.text((W-380,347),'LATE EDITION',font=q,fill=40)
cw=(W-180-5*36)/6;X=lambda c:90+c*(cw+36);h=f(B,150);d.text((X(0),440),'Snow Buries the Park,',font=h,fill=24);d.text((X(0),606),'City Digs Out by Night',font=h,fill=24)
a=cv2.imread(HDR,-1);g=a[int(a.shape[0]*.30):int(a.shape[0]*.62),int(a.shape[1]*.32):int(a.shape[1]*.68)].mean(2);g=np.clip(g/np.percentile(g,93),0,1)**.55
pw=int(4*cw+3*36);ph=int(pw*g.shape[0]/g.shape[1]);g=cv2.resize(g,(pw,ph),interpolation=cv2.INTER_CUBIC);g=np.clip((g-.12)*1.15,0,1);yy,xx=np.mgrid[:ph,:pw];u=(xx+yy)*.7071;v=(xx-yy)*.7071;p=7.2;ht=(np.cos(2*np.pi*u/p)+np.cos(2*np.pi*v/p))/4+.5;k=1/(1+np.exp(-(g-ht)*9));im.paste(Image.fromarray((40+190*k).astype('uint8')),(int(X(0)),830));py=830+ph
d.text((X(0),py+10),'The park at first light on Tuesday. Walkers had the paths to themselves until the sleds arrived.',font=f(I,35),fill=40)
rest=[k for k in A if k and k not in('Trains Run|Late Again','Clear Skies,|Hard Cold','Deaths')];lead=words(A['']);qi=0
def head(c,y,k):
    for j,s in enumerate(k.split('|')): d.text((X(c),y+j*75),s,font=f(B,64),fill=28)
    return y+75*2+10
def fill(c,y):
    global qi
    while y<H-420:
        d.line((X(c)+cw*.3,y+14,X(c)+cw*.7,y+14),fill=60,width=3);y=head(c,y+34,rest[qi%len(rest)]);y=flow(words(A[rest[qi%len(rest)]]),X(c),y,cw,H-140);qi+=1
for c in range(4):
    y=flow(lead,X(c),py+100,cw,py+100+(1040 if c<3 else 700)) if lead else py+80;fill(c,y)
for c,k in((4,'Trains Run|Late Again'),(5,'Clear Skies,|Hard Cold')):
    y=flow(words(A[k]),X(c),head(c,440,k)+10,cw,H-900)
    if c==5: d.line((X(c)+cw*.3,y+14,X(c)+cw*.7,y+14),fill=60,width=3);y=flow(words(A['Deaths']),X(c),head(c,y+34,'Deaths')-70,cw,H-900)
    fill(c,y)
for c in range(5): d.line((X(c)+cw+18,(py+110 if c<3 else 640),X(c)+cw+18,H-140),fill=120,width=2)
a=np.asarray(im.filter(ImageFilter.GaussianBlur(.8))).astype('f');rs=np.random.RandomState(2);n=rs.normal(0,1,(H,W)).astype('f');G=cv2.GaussianBlur;nm=lambda s:(lambda z:(z-z.mean())/z.std())(G(n,(0,0),s))

rub=np.clip(nm(60)*.5+nm(9)*.35-.55,0,1)*.55;yv=np.arange(H)[:,None]/H;fold=np.exp(-((yv-.29-.002*nm(40)[:, :1])/.0035)**2)*np.clip(.55+.4*nm(5),0,1);dry=np.clip(nm(1.3)*.6-.75,0,1)*.7
wear=np.clip(rub+fold*.8+dry,0,.85);a=a+(232-a)*wear;back=G(np.fliplr(a),(0,0),5);a=a+nm(1.2)*2.2+nm(7)*1.5-(232-back)*.07-nm(120)*3
a=np.clip(a,0,255)/255;Image.fromarray((np.stack([a,a*.972,a*.905],-1)*255).astype('uint8')).save(OUT+'/newspaper_page.jpg',quality=80)

w,h=1200,760;s=Image.new('RGB',(w,h),(238,236,229));d=ImageDraw.Draw(s);c=(40,74,128)
for y in(70,690): d.line((90,y,w-60,y),fill=c,width=9);d.line((90,y+(16 if y<200 else -16),w-60,y+(16 if y<200 else -16)),fill=c,width=3)
q=f(B,230);l=width('SUGAR',q);d.text(((w-l)/2+30,210),'SUGAR',font=q,fill=c);q=f(I,74);t='pure cane';l=width(t,q);d.text(((w-l)/2+30,130),t,font=q,fill=(150,52,40));q=f(R,46);t='NET WT 1/8 OZ (3.5 g)';l=width(t,q);d.text(((w-l)/2+30,490),t,font=q,fill=c);t='tear here';q=f(I,40);z=Image.new('RGBA',(200,60));ImageDraw.Draw(z).text((5,5),t,font=q,fill=c+(255,));z=z.rotate(90,expand=1);s.paste(z,(96,290),z)
b=np.asarray(s).astype('f');b=b+(255-b)*0.0+cv2.GaussianBlur(rs.normal(0,1,(h,w)).astype('f'),(0,0),1.5)[...,None]*8;Image.fromarray(np.clip(b,0,255).astype('uint8')).save(OUT+'/sugar_packet.jpg',quality=88)
