import bpy, math, os, sys, json, traceback
from pathlib import Path
from mathutils import Vector
from math import pi, cos, sin
BASE=Path(os.environ['GT_JOB']).resolve()
R=BASE/'Result'; E=R/'Evidence'
R.mkdir(exist_ok=True); E.mkdir(exist_ok=True)
def setup():
 global scene
 bpy.ops.wm.read_factory_settings(use_empty=True)
 scene=bpy.context.scene
 scene.render.engine='CYCLES';scene.cycles.device='GPU';scene.cycles.samples=12;scene.cycles.max_bounces=6
 scene.cycles.use_denoising=True;scene.cycles.use_adaptive_sampling=True
 scene.cycles.adaptive_threshold=.055
 scene.render.threads_mode='FIXED';scene.render.threads=2;scene.unit_settings.system="METRIC";scene.unit_settings.scale_length=1.0
 scene.render.resolution_x=1120;scene.render.resolution_y=840;scene.render.resolution_percentage=100
 scene.render.image_settings.file_format='PNG';scene.render.use_persistent_data=False
 scene.view_settings.view_transform='AgX'
 try:scene.view_settings.look='AgX - Medium High Contrast'
 except:pass
 scene.world=bpy.data.worlds.new('Skylight');scene.world.use_nodes=True
 scene.world.node_tree.nodes['Background'].inputs[0].default_value=(.68,.77,1,1)
 scene.world.node_tree.nodes['Background'].inputs[1].default_value=.4
 bpy.context.preferences.filepaths.save_version=0
def material(name,color,rough=.4,metal=0,light=0):
 m=bpy.data.materials.new(name);m.use_nodes=True
 c=tuple(int(color[i:i+2],16)/255 for i in range(0,6,2))
 rgba=tuple(v**2.2 for v in c)+(1,)
 m.diffuse_color=rgba
 b=m.node_tree.nodes.get('Principled BSDF')
 b.inputs['Base Color'].default_value=rgba;b.inputs['Roughness'].default_value=rough;b.inputs['Metallic'].default_value=metal
 if light:b.inputs['Emission Color'].default_value=rgba;b.inputs['Emission Strength'].default_value=light
 return m
def finish(name,mat,par=None,bev=0):
 o=bpy.context.object;o.name=name
 if mat:o.data.materials.append(mat)
 if par:o.parent=par
 if bev:
    m=o.modifiers.new('Soft perimeter','BEVEL');m.width=bev;m.segments=4;m.limit_method='ANGLE'
    m.harden_normals=True
    o.modifiers.new('Highlight continuity','WEIGHTED_NORMAL')
 return o
def group(name,loc=(0,0,0),par=None):
 o=bpy.data.objects.new(name,None);scene.collection.objects.link(o);o.location=loc;o.empty_display_size=.22
 if par:o.parent=par
 return o
def box(name,p,size,mat,b=.04,par=None,angle=0):
 bpy.ops.mesh.primitive_cube_add(size=1,location=p)
 o=bpy.context.object
 for v in o.data.vertices:v.co.x*=size[0];v.co.y*=size[1];v.co.z*=size[2]
 o.rotation_euler.z=angle
 return finish(name,mat,par,b)
def tube(name,p,r,h,mat,par=None,b=.02,tilt=(0,0,0),sides=48):
 bpy.ops.mesh.primitive_cylinder_add(vertices=sides,radius=r,depth=h,location=p,rotation=tilt)
 return finish(name,mat,par,b)
def oval(name,p,scale,mat,par=None):
 bpy.ops.mesh.primitive_uv_sphere_add(segments=32,ring_count=18,location=p)
 o=finish(name,mat,par);o.scale=scale
 for f in o.data.polygons:f.use_smooth=True
 return o
def hoop(name,p,r,h,mat,par=None,rot=(0,0,0)):
 bpy.ops.mesh.primitive_torus_add(major_radius=r,minor_radius=h,major_segments=56,minor_segments=10,location=p,rotation=rot)
 o=finish(name,mat,par)
 for f in o.data.polygons:f.use_smooth=True
 return o
def cord(name,pts,r,mat,par=None):
 data=bpy.data.curves.new(name,'CURVE');data.dimensions='3D';data.resolution_u=16;data.bevel_depth=r;data.bevel_resolution=3
 line=data.splines.new('BEZIER');line.bezier_points.add(len(pts)-1)
 for v,p in zip(line.bezier_points,pts):v.co=p;v.handle_left_type=v.handle_right_type='AUTO'
 o=bpy.data.objects.new(name,data);scene.collection.objects.link(o);data.materials.append(mat)
 if par:o.parent=par
 return o
def aim(o,t):o.rotation_euler=(Vector(t)-o.location).to_track_quat('-Z','Y').to_euler()
def lamp(name,p,t,energy,size,color=(1,.88,.76)):
 data=bpy.data.lights.new(name,'AREA');data.energy=energy;data.shape='DISK';data.size=size;data.color=color
 o=bpy.data.objects.new(name,data);scene.collection.objects.link(o);o.location=p;aim(o,t);return o
def camera(name,p,t,lens=54,ortho=None):
 data=bpy.data.cameras.new(name);data.lens=lens;data.clip_end=500
 if ortho:data.type='ORTHO';data.ortho_scale=ortho
 o=bpy.data.objects.new(name,data);scene.collection.objects.link(o);o.location=p;aim(o,t);scene.camera=o;return o

def report(file,content):
 (E/file).write_text(json.dumps(content,ensure_ascii=False,indent=2,allow_nan=False),encoding='utf-8')
def save(name,doc):
 sc=bpy.context.scene
 sc.render.filepath='//Evidence/'
 sc['commission']=BASE.name
 sc['source']='Original geometry and shaders; material reference in RIGHTS.md'
 note=bpy.data.texts.new('START HERE.txt');note.write(doc)
 for a in bpy.context.screen.areas if bpy.context.screen else []:
  if a.type=='VIEW_3D':
   a.spaces.active.region_3d.view_perspective='CAMERA'
   a.spaces.active.overlay.show_overlays=False
 bpy.ops.object.select_all(action='DESELECT')
 bpy.ops.file.pack_all()
 b=R/(name+'.blend')
 assert 'FINISHED' in bpy.ops.wm.save_as_mainfile(filepath=str(b),compress=True)
def load(name):
 global scene
 assert 'FINISHED' in bpy.ops.wm.open_mainfile(filepath=str(R/(name+'.blend')),load_ui=False,use_scripts=False)
 scene=bpy.context.scene
 assert scene['commission']==BASE.name
 return scene
def basics():
 sc=bpy.context.scene
 bad=[im.name for im in bpy.data.images if im.source in ('FILE','MOVIE','SEQUENCE','TILED') and not im.packed_file]
 objs=list(sc.objects);mods={}
 for o in objs:
  for m in o.modifiers:mods[m.type]=mods.get(m.type,0)+1
 assert not bad and len(bpy.data.libraries)==0
 broken=[x for x in bpy.utils.blend_paths(absolute=True,packed=False) if x and not os.path.exists(x)]
 assert not broken,broken
 assert not any(o.type=='MESH' and not o.data.materials for o in objs)
 assert not any(m.use_nodes and not any(t.type=='OUTPUT_MATERIAL' and t.inputs[0].is_linked for t in m.node_tree.nodes) for m in bpy.data.materials)
 return dict(blender=bpy.app.version_string,meshes=sum(o.type=='MESH' for o in objs),materials=len(bpy.data.materials),constraints=sum(len(o.constraints) for o in objs),modifiers=mods,unpacked=bad,missing=broken,cameras=[o.name for o in objs if o.type=='CAMERA'],rigs=sum(o.type=='ARMATURE' for o in objs),actions=len(bpy.data.actions),procedural_noise=sum(n.type=='TEX_NOISE' for m in bpy.data.materials if m.use_nodes for n in m.node_tree.nodes))
def gpu():
 # Explicit opt-in; there is no CPU rendering fallback.
 assert os.environ.get('GT_COLAB_T4')=='1' and sys.platform=='linux' and Path('/content').is_dir()
 sc=bpy.context.scene
 pref=bpy.context.preferences.addons['cycles'].preferences
 for backend in ['OPTIX','CUDA']:
  try:
   pref.compute_device_type=backend;pref.refresh_devices()
   for dev in pref.devices:dev.use=dev.type==backend and 'T4' in dev.name.upper()
   devices=[dev.name for dev in pref.devices if dev.use]
   if devices:break
  except (TypeError,RuntimeError):continue
 else:raise RuntimeError('No T4 available in Cycles')
 sc.render.engine='CYCLES';sc.cycles.device='GPU'
 sc.cycles.use_denoising=True;sc.cycles.denoiser='OPENIMAGEDENOISE';sc.cycles.denoising_use_gpu=True
 return dict(backend=backend,devices=devices,denoiser=sc.cycles.denoiser)
def shot(cam,filename,w,h,samples):
 sc=bpy.context.scene;assert sc.cycles.device=='GPU' and os.environ.get('GT_COLAB_T4')=='1'
 sc.camera=bpy.data.objects[cam];sc.render.resolution_x=w;sc.render.resolution_y=h
 sc.render.resolution_percentage=100;sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGB'
 sc.cycles.samples=samples;sc.cycles.adaptive_threshold=.023 if samples>=48 else .057
 path=E/(filename+'.png');path.parent.mkdir(exist_ok=True,parents=True)
 sc.render.filepath=str(path);assert 'FINISHED' in bpy.ops.render.render(write_still=True)
 assert path.is_file() and path.stat().st_size>3000
def descendants(obj):
 return [obj]+list(obj.children_recursive)
def collect(obj):
 col=bpy.data.collections.new(obj.name)
 bpy.context.scene.collection.children.link(col)
 for element in descendants(obj):
  old=list(element.users_collection)
  col.objects.link(element)
  for c in old:c.objects.unlink(element)
def mask(obj,hidden):
 for element in descendants(obj):element.hide_render=hidden
