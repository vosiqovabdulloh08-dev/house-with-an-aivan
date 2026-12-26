# Общие настройки Cycles.
import bpy, math
from mathutils import Vector
D = bpy.data; sc = bpy.context.scene
def gpu():
    p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'OPTIX'; p.get_devices()
    for d in p.devices: d.use = d.type == 'OPTIX'
    c = sc.cycles; sc.render.engine = 'CYCLES'; c.device = 'GPU'; c.max_bounces = 7; c.diffuse_bounces = 4; c.sample_clamp_indirect = 5; c.use_adaptive_sampling = False; c.transparent_max_bounces = 24
def ready():                                                         # стекло и вода не мешают солнцу
    for n in ('glass', 'water', 'cap1', 'cap2'): D.objects[n].hide_render = True
