from studio import *
from generate import NAME,volume,curve,KEYS,LAST
from statistics import mean
import studio,csv,hashlib
VIEWS=[('Film','01-rest'),('Film','02-inflating'),('Portrait','03-full')]
MARKS={1:VIEWS[0],43:VIEWS[1],96:VIEWS[2]}
def hashmodel():return hashlib.sha256((R/(NAME+'.blend')).read_bytes()).hexdigest()
def envelope(sc):
 o=sc.objects['Envelope'];cl=o.modifiers[0]
 assert o.type=='MESH' and len(o.data.vertices)>=640 and o.data.shape_keys is None
 assert o.parent is None and not o.constraints and not o.data.animation_data
 assert [m.type for m in o.modifiers]==['CLOTH','SUBSURF']
 assert cl.show_render and cl.show_viewport and cl.settings.use_pressure and cl.settings.use_pressure_volume
 assert cl.settings.vertex_group_mass=='Bound lip' and not cl.point_cache.is_baked
 assert cl.point_cache.frame_start==1 and cl.point_cache.frame_end==LAST and not cl.point_cache.use_disk_cache
 assert sc.frame_start==1 and sc.frame_end==LAST and sc.render.fps==24 and sc.render.fps_base==1.
 assert o.animation_data and o.animation_data.action
 assert o.animation_data.drivers is not None and len(o.animation_data.drivers)==0
 return o,cl
def pins(o):
 index=o.vertex_groups['Bound lip'].index
 return [v.index for v in o.data.vertices for g in v.groups if g.group==index and g.weight>.999]
def sample(o,ids):
 ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh()
 try:
  pos=[ev.matrix_world @ v.co for v in me.vertices]
  vol=volume(me)
  if not (math.isfinite(vol) and .001<vol<.68):raise ArithmeticError('Unstable signed volume')
  if ids:
   assert len(pos)==len(o.data.vertices)
   drift=max((pos[i]-(o.matrix_world@o.data.vertices[i].co)).length for i in ids)
  else:drift=0.
  z=[p.z for p in pos]
  return vol,drift,min(z),max(z),max(math.hypot(p.x,p.y) for p in pos)
 finally:ev.to_mesh_clear()
def series(variant):
 sc=load(NAME);o,cloth=envelope(sc)
 o.modifiers[-1].show_viewport=False
 ids=pins(o);assert len(ids)>=7
 s=cloth.settings
 if variant=='off':s.use_pressure=False
 if variant=='reduced':curve(s,o['rest_volume_m3'],.75)
 rows=[];original=o.matrix_world.copy()
 for f in range(1,LAST+1):
  sc.frame_set(f);bpy.context.view_layer.update()
  assert o.matrix_world==original, 'Object transform changed'
  v,m,b,t,w=sample(o,ids)
  rows.append(dict(frame=f,time_s=(f-1)/24,volume_m3=v,target_m3=s.target_volume,pin_m=m,bottom_m=b,top_m=t,radius_m=w))
 with (E/(variant+'.csv')).open('w',newline='',encoding='utf8') as file:
  writer=csv.DictWriter(file,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
 return rows
def metrics(rows):
 vol=[r['volume_m3'] for r in rows]
 end=mean(vol[-6:])
 return {'growth':end/vol[0],'rest_m3':vol[0],'end_m3':end,'settling_range':(max(vol[-8:])-min(vol[-8:]))/end,'max_frame_delta':max(abs(a-b) for a,b in zip(vol,vol[1:]))/end,'peak_pin_m':max(r['pin_m'] for r in rows),'min_z':min(r['bottom_m'] for r in rows),'max_z':max(r['top_m'] for r in rows),'radius':max(r['radius_m'] for r in rows),'rise':rows[-1]['top_m']-rows[0]['top_m']}
def check():
 before=hashmodel()
 sc=load(NAME);o,c=envelope(sc);d=basics()
 assert d['meshes']>=130 and d['materials']>=9 and d['actions']>0
 assert len(d['cameras'])==2 and d['modifiers']['CLOTH']==1
 d['pinned_vertices']=len(pins(o));d['pressure_scale']=c.settings.pressure_factor
 d['quality_steps']=c.settings.quality;d['retained_stack']=[m.type for m in o.modifiers]
 normal=series('normal');a=metrics(normal)
 d['normal']=a;report('trial.json',d)
 def guard(cond,message):
  if not cond:raise ArithmeticError(message)
 guard(1.85<a['growth']<4.95,'Growth outside visual band')
 guard(a['max_frame_delta']<.095 and a['settling_range']<.075,'Excessive oscillation')
 guard(a['min_z']>.483 and a['max_z']<1.632 and a['radius']<.565,'Outside set')
 guard(a['peak_pin_m']<.002 and a['rise']>.079,'Lip drift or insufficient rise')
 assert max(abs(normal[f-1]['target_m3']/a['rest_m3']-k) for f,k in KEYS)<.002
 off=metrics(series('off'));reduced=metrics(series('reduced'))
 guard(.945<off['growth']<1.055,'Unexpected inflation without pressure')
 guard(1.10<reduced['growth']<.94*a['growth'] and reduced['peak_pin_m']<.002,'Lower target failed counterfactual test')
 d.update(disabled=off,reduced=reduced,frame_count=LAST,unchanged=before==hashmodel(),fps=24)
 assert d['unchanged']
 report('audit.json',d)
def render(preview):
 sc=load(NAME);o,c=envelope(sc);device=gpu()
 assert (E/'audit.json').is_file()
 audit=json.loads((E/'audit.json').read_text())
 sc.render.use_persistent_data=True
 # Keep the actual Cloth cache continuous, incl. unrendered frames during preview.
 poses=[]
 for f in range(1,LAST+1):
  sc.frame_set(f);bpy.context.view_layer.update()
  vol,_,low,high,rad=sample(o,[])
  poses.append(dict(frame=f,smoothed_m3=vol,low=low,high=high))
  if f in MARKS:
   cam,key=MARKS[f]
   res=704 if preview else 1600
   shot(cam,('preview/' if preview else '')+key,res,res,10 if preview else 96)
  if not preview:shot('Film','motion/%04d'%f,1080,1080,22)
 growth=mean(row['smoothed_m3'] for row in poses[-6:])/poses[0]['smoothed_m3']
 assert abs(growth/audit['normal']['growth']-1)<.08,'Render diverged from simulation'
 report('preview-device.json' if preview else 'render-device.json',dict(device=device,growth=growth,display_mesh=poses))
