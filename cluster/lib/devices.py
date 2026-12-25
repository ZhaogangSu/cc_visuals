"""Prints the render devices Blender can really use, as one JSON line."""
import bpy,sys,os,json
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));import tk
P=bpy.context.preferences.addons['cycles'].preferences;o=dict(type='CPU',names=[])
for t in tk.GPU:
    D=tk.devices(P,t)
    if D:o=dict(type=t,names=[d.name for d in D]);break
print('DEVICES '+json.dumps(o),flush=True)
