"""render script"""
from lib10 import *
import bmesh,numpy as np
import text3d as T
sys.path.insert(0,ROOT+'/cluster/parts');import radio as _R
from radio import RX,RY,RZ,HX,HY,HZ,CO
pi=math.pi
_VAN=[None]
def P(o,p=None):o.parent=p or _VAN[0];return o
def box(n,c,s,m,bev=.002,rot=(0,0,0),p=None):
    b=bmesh.new();bmesh.ops.create_cube(b,size=1);bmesh.ops.scale(b,vec=s,verts=b.verts)
    if bev:bmesh.ops.bevel(b,geom=b.edges[:],offset=bev,segments=3,profile=.6,affect='EDGES')
    me=D.meshes.new(n);b.to_mesh(me);b.free();o=D.objects.new(n,me);col().objects.link(o);o.location=c;o.rotation_euler=rot;me.materials.append(m)
    me.polygons.foreach_set('use_smooth',[True]*len(me.polygons));md=o.modifiers.new('n','WEIGHTED_NORMAL');md.keep_sharp=False;return P(o,p)
def lathe(n,pr,m,c=(0,0,0),seg=64,rot=(0,0,0),p=None):
    v=[(r*math.cos(2*pi*i/seg),r*math.sin(2*pi*i/seg),z) for r,z in pr for i in range(seg)];f=[(j*seg+i,j*seg+(i+1)%seg,(j+1)*seg+(i+1)%seg,(j+1)*seg+i) for j in range(len(pr)-1) for i in range(seg)]
    o=mesh(n,v,f,m,True);o.location=c;o.rotation_euler=rot;return P(o,p)
def worn(n,color,rough,scale=90,spread=.18,bump=.12,edge=None):
    """render script"""
    if n in D.materials:return D.materials[n]
    m=mat(n,color,rough);t=m.node_tree;b=t.nodes['Principled BSDF'];tc=t.nodes.new('ShaderNodeTexCoord');z=t.nodes.new('ShaderNodeTexNoise');z.inputs['Scale'].default_value=scale;z.inputs['Detail'].default_value=8;z.inputs['Roughness'].default_value=.7;t.links.new(tc.outputs['Object'],z.inputs['Vector'])
    r=t.nodes.new('ShaderNodeMapRange');r.inputs[1].default_value=.35;r.inputs[2].default_value=.65;r.inputs[3].default_value=max(.05,rough-spread);r.inputs[4].default_value=min(1,rough+spread);t.links.new(z.outputs[0],r.inputs[0]);t.links.new(r.outputs[0],b.inputs['Roughness'])
    bp=t.nodes.new('ShaderNodeBump');bp.inputs['Strength'].default_value=bump;bp.inputs['Distance'].default_value=.0006;z2=t.nodes.new('ShaderNodeTexNoise');z2.inputs['Scale'].default_value=1400;t.links.new(tc.outputs['Object'],z2.inputs['Vector']);t.links.new(z2.outputs[0],bp.inputs['Height']);t.links.new(bp.outputs[0],b.inputs['Normal'])
    if edge:
        g=t.nodes.new('ShaderNodeNewGeometry');q=t.nodes.new('ShaderNodeMapRange');q.inputs[1].default_value=.52;q.inputs[2].default_value=.6;t.links.new(g.outputs['Pointiness'],q.inputs[0]);x=t.nodes.new('ShaderNodeMix');x.data_type='RGBA';t.links.new(q.outputs[0],x.inputs[0]);x.inputs[6].default_value=(*color,1);x.inputs[7].default_value=(*edge,1);t.links.new(x.outputs[2],b.inputs['Base Color'])
    return m
def _mats():
    g=globals()
    g['BLK']=worn('旧黑塑料',(.016,.016,.018),.42,edge=(.09,.09,.09));g['CASE']=worn('电台机壳',(.03,.031,.034),.36,60,edge=(.28,.27,.25));g['RUB']=worn('黑胶线',(.012,.012,.013),.38,200,.1);g['STEEL']=mat('旧钢',(.42,.41,.39),.36,1);g['WHT']=mat('印字白',(.55,.55,.52),.6)
    g['GREEN']=mat('绿字',(.1,1,.25),.5,emit=5,ecolor=(.12,1,.22))
_mats()
def linear_keys(o):_R._linear(o.data.shape_keys)
def coil(M,sw=(0,0,0)):return [V(p) for p in _R.cord(M,tuple(sw))]
class Radio(_R.Radio):
    def __init__(s,VAN):_VAN[0]=VAN;super().__init__(VAN,col())
