
import sys,bpy,math;sys.path.insert(0,'/home/user/vrcg/cluster/props')
import h19,look
from mathutils import Vector as V
a=sys.argv[sys.argv.index('--')+1:];IDX=[int(x) for x in a[2].split(',')]

CAM=[('J',(-.12,-1,.95),.105,(.001,-.001,0),100,22),('J',(-.35,-1,.55),.105,(.001,-.002,.0),100,22),('J',(0,-.35,1),.13,(0,0,0),100,16),('JP',(-.2,-1,.8),.16,(0,0,0),100,16),
     ('W',(-.55,-1,.85),.27,(0,-.002,.005),100,14),('W',(.75,-1,.35),.22,(.004,-.012,.004),100,14),('W',(-.2,-.5,1.2),.62,(0,-.012,.004),100,11),('W',(.3,-1,.55),.24,(0,-.055,.004),100,14),('W',(-.5,1,.6),.24,(0,.05,.004),100,14),('W',(-.3,-.8,1.),.15,(.003,.002,.007),100,16)]
def cup(R=.0353,TZ=.0385):
    pr=[(.0165,.0012),(.0190,.0),(.0205,.0001),(.0212,.0046),(.0232,.0064),(.0275,.0105),(.0316,.0170),(.0343,.0250),(.0358,.0335),(.0366,.0410),(.0372,.0462),(.0373,.0474),(.0370,.0480),(.0364,.0479),(.0359,.0470),(.0352,.0410),(.0342,.0335),(.0326,.0255),(.0298,.0180),(.0256,.0122),(.0200,.0088),(.0120,.0074),(.00001,.0070)]
    h19.lathe('CUP',pr,h19.mat('LOOK瓷',(.74,.735,.70),.08,coat=.5),(0,0,-TZ),160)
    m=h19.mat('LOOK茶',(.86,.50,.11),0,trans=1.,ior=1.33);nt=m.node_tree;b=nt.nodes['Principled BSDF'];lp=nt.nodes.new('ShaderNodeLightPath');tr=nt.nodes.new('ShaderNodeBsdfTransparent');tr.inputs[0].default_value=(.95,.78,.36,1);mx=nt.nodes.new('ShaderNodeMixShader');L=nt.links.new;L(lp.outputs['Is Shadow Ray'],mx.inputs[0]);L(b.outputs[0],mx.inputs[1]);L(tr.outputs[0],mx.inputs[2]);L(mx.outputs[0],nt.nodes['Material Output'].inputs[0])
    t=h19.lathe('TEA',[(1-i/16,0) for i in range(16)]+[(.002,0)],m,n=160);t.scale=(R*.9985,R*.9985,1);return t
def make():
    G={}
    k={CAM[i][0] for i in IDX}
    if 'J' in k or 'JP' in k:
        import jasmine as J;t=cup();G['J']=r=J.make((-.001,.001,0),.5);J.pond(r,t)
        if 'JP' in k:J.pond(J.petal((.019,.012,0),2.),t);J.pond(J.bud((-.021,.010,0),1.1),t)
    if 'W' in k:
        import watch19 as W;G['W']=W.make(time=2.9);p=h19.mat('LOOK纸',(.80,.77,.68),.8,bump=.08,scale=900);h19.box('PAPER',(0,-.02,-.0005),(.3,.4,.001),p,0)
    old=look.camera;n=[0]
    def cam(c,focus=None,**kw):
        w,d,ds,t,l,f=CAM[IDX[n[0]]];n[0]+=1;d=V(d).normalized();t=V(t);c.data.lens=l;c.data.clip_start=.005;c.location=t+d*ds;c.rotation_euler=d.to_track_quat('Z','Y').to_euler()
        for o in list(bpy.data.objects):
            if o.type=='LIGHT':bpy.data.objects.remove(o)
        h19.light('LAMP','AREA',(.30,.16,.20),1.9,(1,.66,.36),.07,at=(0,0,0));h19.light('RIM','AREA',(-.35,.55,.22),1.1,(.62,.80,1),.16,at=(0,0,0));h19.light('CARD','AREA',(.13,.38,.36),.8,(.95,.9,.8),.16,at=(0,0,0));h19.light('FILL','AREA',(-.4,-.5,.5),.25,(.8,.88,1),.3,at=(0,0,0))
        old(c,focus=t,fstop=f)
    look.camera=cam;return bpy.data.objects.new('x',None)
