from studio import *
import studio, bmesh, random
LAST=96
NAME='Tide'
KEYS=[(1,1.),(7,1.),(18,1.22),(34,1.99),(49,2.97),(63,3.79),(75,4.18),(85,4.03),(96,4.03)]
def volume(mesh):
 bm=bmesh.new()
 try:
  bm.from_mesh(mesh)
  if not all(e.is_manifold for e in bm.edges):raise ValueError('Mesh is not closed')
  return bm.calc_volume(signed=True)
 finally:bm.free()
def curve(s,v0,coefficient=1):
 for f,k in KEYS:
  s.target_volume=v0*(1+(k-1)*coefficient)
  s.keyframe_insert(data_path='target_volume',frame=f,group='Air charge')
def rubber():
 m=material('Vermilion pearl','ed492f',.246,.072)
 t=m.node_tree;b=t.nodes.get('Principled BSDF');b.inputs['IOR'].default_value=1.474
 b.inputs['Coat Weight'].default_value=.41;b.inputs['Coat Roughness'].default_value=.15
 b.inputs['Subsurface Weight'].default_value=.044
 b.inputs['Subsurface Scale'].default_value=.013
 f=t.nodes.new('ShaderNodeLayerWeight');f.location=(-700,390);f.inputs['Blend'].default_value=.34
 r=t.nodes.new('ShaderNodeValToRGB');r.location=(-405,385)
 r.color_ramp.elements[0].color=(.73,.047,.016,1)
 r.color_ramp.elements[1].color=(.95,.26,.092,1)
 r.color_ramp.elements.new(.58).color=(.49,.015,.009,1)
 t.links.new(f.outputs['Facing'],r.inputs[0]);t.links.new(r.outputs[0],b.inputs['Base Color'])
 coord=t.nodes.new('ShaderNodeTexCoord');coord.location=(-860,-200)
 noise=t.nodes.new('ShaderNodeTexNoise');noise.location=(-630,-115)
 noise.inputs['Scale'].default_value=172;noise.inputs['Detail'].default_value=3.7
 bump=t.nodes.new('ShaderNodeBump');bump.location=(-290,-200);bump.inputs['Strength'].default_value=.12;bump.inputs['Distance'].default_value=.00044
 t.links.new(coord.outputs['Generated'],noise.inputs[0]);t.links.new(noise.outputs[0],bump.inputs['Height']);t.links.new(bump.outputs[0],b.inputs['Normal'])
 return m
def membrane(factor):
 bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=4,radius=1,location=(0,0,.79))
 o=finish('Envelope',rubber());pins=o.vertex_groups.new(name='Bound lip')
 # The inflated body has no animated transforms, armature, hooks, displacement, or shape keys.
 for v in o.data.vertices:
  x,y,z=v.co;phi=math.atan2(y,x)
  folds=1+.034*cos(phi*7)*(1-z*z)
  w=(1+.143*z)*(.50+.50*min(1,max(0,(z+1)*3.05)))*folds
  v.co=(.216*x*w,.209*y*w,.247*z)
  if z<-.946:pins.add([v.index],1.,'REPLACE')
  elif z<-.846:pins.add([v.index],.20,'REPLACE')
 for f in o.data.polygons:f.use_smooth=True
 o.data.update();assert len(o.data.vertices)==642;v0=volume(o.data);assert .022<v0<.064
 o['rest_volume_m3']=v0;o['charge_factor']=factor
 cloth=o.modifiers.new('Pressure | air fill','CLOTH');s=cloth.settings
 s.quality=12;s.mass=.0025;s.air_damping=5;s.time_scale=.68
 s.tension_stiffness=5.5;s.compression_stiffness=4.1;s.shear_stiffness=3.5;s.bending_stiffness=.035
 s.tension_damping=7.;s.compression_damping=7.;s.shear_damping=5.;s.bending_damping=.4
 s.vertex_group_mass=pins.name;s.pin_stiffness=1.;s.effector_weights.gravity=0
 s.use_pressure=True;s.use_pressure_volume=True;s.uniform_pressure_force=0.;s.pressure_factor=factor
 cloth.collision_settings.use_collision=False;cloth.collision_settings.use_self_collision=False
 cache=cloth.point_cache;cache.frame_start=1;cache.frame_end=LAST;cache.use_disk_cache=False
 curve(s,v0)
 smooth=o.modifiers.new('Silhouette | live subdivision','SUBSURF');smooth.levels=1;smooth.render_levels=2
 return o
def scallop(name,r,h,mat,p):
 vs=[];fs=[]
 for i in range(72):
  a=i*pi/36
  for j,w in enumerate([.045,.055,.15,.7,1.]):
   z=h*[1,.84,.5,.18,0][j]
   radius=.014+r*w+.003*w*cos(12*a)
   vs.append((cos(a)*radius,sin(a)*radius,.471+z))
  for k in range(4):
   l=5*i+k;m=5*((i+1)%72)+k
   fs.append((l,l+1,m+1,m))
 data=bpy.data.meshes.new(name);data.from_pydata(vs,[],fs);data.update()
 obj=bpy.data.objects.new(name,data);studio.scene.collection.objects.link(obj);obj.parent=p;data.materials.append(mat)
 sol=obj.modifiers.new('Rim caliper','SOLIDIFY');sol.thickness=.0017
 sub=obj.modifiers.new('Soft rim','SUBSURF');sub.levels=1;sub.render_levels=2
def build():
 random.seed(103);setup();sc=studio.scene
 sc.render.fps=24;sc.frame_start=1;sc.frame_end=LAST;sc.frame_set(1)
 sc.render.resolution_x=1600;sc.render.resolution_y=1600;sc.cycles.samples=64
 sc.world.node_tree.nodes['Background'].inputs[0].default_value=(.18,.38,.54,1)
 sc.world.node_tree.nodes['Background'].inputs[1].default_value=.34
 sc.view_settings.exposure=-.33
 gold=material('Champagne satin','e8b574',.27,.8);ink=material('Midnight enamel','14303d',.29,.31)
 ocean=material('Atlantic','145261',.52);plaster=material('Patina','356a70',.71)
 lemon=material('Vanilla glow','ffd9a2',.32,.07,2.2);porcelain=material('Bone','f3e5c9',.27,.09)
 rose=material('Coral neck','d83d25',.32); dark=material('Claret','91291c')
 scenegrp=group('01 | Curved set');foot=group('02 | Plinth');knot=group('03 | Binding');festive=group('04 | Decorations')
 box('Floor',(0,0,-.025),(36,32,.05),ocean,.009,scenegrp)
 box('Backdrop',(0,2.01,2.48),(22,.11,6),ocean,.01,scenegrp)
 tube('Halo',(0,1.88,1.022),1.144,.064,plaster,scenegrp,.026,(pi/2,0,0),128)
 for r in (.986,1.023,1.196):hoop('Champagne line',(0,1.8,1.022),r,.006 if r<1.1 else .01,gold,scenegrp,(pi/2,0,0))
 for i in range(-23,24):
  if abs(i)<12:continue
  x=i*.107
  box('Reeded wall',(x,1.872,1.66),(.078,.148,3.33),ink,.038,scenegrp)
 for z,r,h,m in [(.039,.602,.078,ink),(.087,.593,.028,gold),(.135,.559,.076,porcelain),(.214,.51,.104,ink),(.277,.519,.034,gold),(.323,.513,.067,porcelain),(.366,.345,.025,ink),(.392,.153,.041,gold),(.436,.112,.048,ink),(.465,.088,.019,gold)]:
  tube('Turned base',(0,0,z),r,h,m,foot,min(h*.23,.013),sides=96)
 for i in range(80):
  a=i*2*pi/80
  box('Flute',(.508*cos(a),.508*sin(a),.214),(.018,.012,.089),gold if i%10==0 else ocean,.005,foot,a)
 for r in [.212,.253,.408,.458]:hoop('Inlay',(0,0,.357),r,.0034,gold,foot)
 for i in range(40):
  a=2*pi*i/40
  box('Index',(.43*cos(a),.43*sin(a),.358),(.035 if not i%5 else .016,.004,.003),gold,.0006,foot,a)
 scallop('Latex cuff',.057,.051,rose,knot)
 tube('Navel',(0,0,.528),.022,.063,rose,knot,.008)
 for i,r in enumerate((.032,.026,.029)):hoop('Knot',(0,0,.517+.013*i),r,.010,dark if i==1 else rose,knot)
 # Small fixed petals and asymmetric graphic accents surround the simulation volume.
 for sign in [-1,1]:
  cord('Curl',[(sign*.047,0,.536),(sign*.131,-.011,.501),(sign*.168,-.046,.437),(sign*.262,-.078,.406),(sign*.30,-.02,.438)],.0044,gold,knot)
 for i in range(41):
  a=random.random()*2*pi;r=random.uniform(.63,1.003)
  x=r*cos(a);z=1.03+r*sin(a)
  mat=random.choice([gold,porcelain,lemon])
  if i%4:oval('Pin light',(x,1.724,z),(.009,.007,.009),mat,festive)
  else:
   for angle in (.11,.11+pi/2):
    o=box('Glint',(x,1.705,z),(.009,.01,.076),mat,.004,festive);o.rotation_euler.y=angle
 for i in range(37):
  a=random.random()*2*pi;r=random.uniform(.687,1.37)
  box('Paper foil',(r*cos(a),r*sin(a),.003),(.045,.018,.004),random.choice([rose,gold,porcelain]),.001,festive,a*i)
 for g in scenegrp,foot,knot,festive:collect(g)
 o=membrane(float(os.environ.get('GT_PRESSURE','36')))
 for f,label in [(1,'REST'),(7,'FILL'),(34,'RISING'),(75,'FULL'),(96,'SETTLED')]:sc.timeline_markers.new(label,frame=f)
 lamp('Silk key',(-1.68,-1.41,2.73),(0,0,.95),143,1.72,(1,.89,.78))
 a=lamp('Tall strip',(1.27,-.63,1.61),(0,0,.88),51,.34,(.74,.91,1))
 a.data.shape='RECTANGLE';a.data.size_y=1.45
 lamp('Rim',(-.84,.92,2.11),(0,0,.91),92,.88,(1,.66,.38))
 lamp('Wall graze',(.14,1.26,1.91),(0,1.87,1.18),40,1.006,(.84,.94,1))
 camera('Portrait',(.83,-3.39,1.64),(0,0,.85),62)
 camera('Film',(0,-3.34,1.266),(0,0,.822),64)
 sc.frame_set(1)
 save(NAME,'''TIDE | 1-96 f, 24 fps. Simulate forward from frame 1. Envelope: Cloth > Pressure > Custom Volume. Bound lip is pinned. Change the pressure target curve to reshape the fill. Live subdivision follows Cloth. The mesh, pressure and all presentation pieces remain editable. No baked deformation, no external caches. See AC.md.''')
