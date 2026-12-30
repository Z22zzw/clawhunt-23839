from pathlib import Path
import os,sys,subprocess as sp,shutil,json,zipfile,fcntl,time,uuid,statistics
from PIL import Image,ImageStat,ImageChops
from bootstrap import ready,prepare,digest,SHA,URL
C=Path(__file__).resolve().parent
ROOT=C.parent
def jread(path):return json.loads(path.read_text(encoding='utf8'))
def jwrite(path,data):path.write_text(json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False),encoding='utf8')
def blender(w,stage,exe,scale):
 log=w.parent/(stage+'.log')
 environment={**os.environ,'GT_JOB':str(w),'GT_COLAB_T4':'1','GT_PRESSURE':str(scale),'OMP_NUM_THREADS':'2','BLENDER_USER_CONFIG':str(w.parent/'cfg'),'PYTHONDONTWRITEBYTECODE':'1'}
 with log.open('w') as f:
  cmd=[exe,'-b','--factory-startup','--disable-autoexec','--offline-mode','-t','2','--python-exit-code','37','-P',str(C/'execute.py'),'--',stage]
  p=sp.run(cmd,env=environment,cwd=w,stdout=f,stderr=sp.STDOUT,timeout=7200)
 tail=log.read_text(errors='replace')[-3500:]
 if p.returncode!=0 or 'GT_OK '+w.name+' '+stage not in tail:
  if stage=='check' and w.name=='23839' and (w/'failure.json').is_file() and jread(w/'failure.json')['type']=='ArithmeticError':
   return False
  raise RuntimeError(stage+' failed with '+str(p.returncode)+'\n'+tail)
 return True
def dimensions(path,wh):
 with Image.open(path) as im:
  im.load()
  if im.size!=wh:raise ValueError('bad resolution '+str(path))
  stat=ImageStat.Stat(im.convert('RGB'))
  if max(stat.stddev)<10 or max(stat.mean)<13 or min(stat.mean)>245:raise ValueError('blank image '+str(path))
  return dict(resolution=list(im.size),rgb_mean=stat.mean,sha256=digest(path))
def screens(folder,lodge,draft):
 names=['01-exterior','02-interior','03-section','04-breakfast'] if lodge else ['01-rest','02-inflating','03-full']
 wh=((896,560) if draft else (1920,1200)) if lodge else ((704,704) if draft else (1600,1600))
 results={x:dimensions(folder/(x+'.png'),wh) for x in names}
 if len(set(row['sha256'] for row in results.values()))!=len(names):raise ValueError('Repeated view')
 return results
def movie(e):
 seq=e/'motion';files=sorted(seq.glob('*.png'))
 if [f.name for f in files]!=['%04d.png'%i for i in range(1,97)]:raise ValueError('Missing or unordered animation frames')
 frames={};prev=None;deltas=[]
 for idx,f in enumerate(files,1):
  frames[idx]=dimensions(f,(1080,1080))
  with Image.open(f) as im:small=im.convert('L').resize((180,180))
  if prev is not None:deltas.append(ImageStat.Stat(ImageChops.difference(small,prev)).mean[0])
  prev=small
 if max(deltas)<.12 or len({a['sha256'] for a in frames.values()})<60:raise ValueError('Insufficient variation in render sequence')
 out=e/'Inflation.mp4'
 sp.run(['ffmpeg','-nostdin','-hide_banner','-loglevel','error','-y','-framerate','24','-start_number','1','-i',str(seq/'%04d.png'),'-frames:v','96','-an','-c:v','libx264','-crf','16','-pix_fmt','yuv420p','-threads','2','-movflags','+faststart',str(out)],check=True)
 a=json.loads(sp.check_output(['ffprobe','-v','error','-count_frames','-show_streams','-print_format','json',str(out)]))['streams']
 if len(a)!=1:raise ValueError('Expected silent video only')
 rec={k:a[0][k] for k in ['codec_name','width','height','r_frame_rate','avg_frame_rate','nb_read_frames','duration','pix_fmt']}
 assert rec['codec_name']=='h264' and rec['width']==1080 and rec['height']==1080 and rec['avg_frame_rate']=='24/1'
 assert int(rec['nb_read_frames'])==96 and abs(float(rec['duration'])-4)<.001
 sp.run(['ffmpeg','-nostdin','-xerror','-v','error','-threads','2','-i',str(out),'-f','null','-'],check=True)
 jwrite(e/'sequence.json',dict(frames=frames,delta_mean=deltas,video=rec,decoded=True))
 return rec
def choose(n,exe,run):
 lodge=n=='23713'
 trials=[]
 for k,scale in enumerate(([0] if lodge else [36,105,12,300,4,760,1.2]),1):
  w=run/('trial-%02d'%k)/n;w.mkdir(parents=True)
  for file in ('generate.py','accept.py'):shutil.copy2(ROOT/n/file,w/file)
  print('Trial',k,'order',n,'pressure scale',scale,flush=True)
  blender(w,'build',exe,scale)
  r=w/'Result';e=r/'Evidence'
  ok=blender(w,'check',exe,scale)
  record=dict(pressure_scale=scale,passed=ok)
  if not lodge and (e/'trial.json').exists():record.update(jread(e/'trial.json')['normal'])
  if not ok:record['reason']=jread(w/'failure.json')['message']
  trials.append(record);jwrite(run/'trials.json',trials)
  if not ok:continue
  if not lodge:jwrite(e/'calibration.json',trials)
  for f in ('AC.md','RIGHTS.md','Original.md','Source.json'):shutil.copy2(ROOT/n/f,r/f)
  shutil.copytree(C,r/'Reproduce/common',ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
  for file in ('generate.py','accept.py','AC.md','RIGHTS.md','Original.md','Source.json'):
   dst=r/'Reproduce'/n/file;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(ROOT/n/file,dst)
  return w,scale
 raise RuntimeError('No trial passed. Inspect '+str(run/'trials.json')+'. No substitute motion and no release.')
def process(n,phase):
 assert n in ('23713','23839') and phase in ('preview','finish') and __debug__
 device=ready();lodge=n=='23713'
 if not lodge and not all(shutil.which(x) for x in ('ffmpeg','ffprobe')):raise RuntimeError('Need ffmpeg and ffprobe in this runtime')
 marker=ROOT/n/'CURRENT.json'
 src={str(x.relative_to(ROOT)):digest(x) for folder in [C,ROOT/n] for x in folder.iterdir() if x.suffix in ['.py','.md','.json'] and x.name!='CURRENT.json'}
 if phase=='preview':
  run=ROOT/'runs'/(n+'-'+time.strftime('%H%M%S')+'-'+uuid.uuid4().hex[:7]);run.mkdir(parents=True)
  exe=prepare();w,scale=choose(n,exe,run)
  r=w/'Result';e=r/'Evidence';model=next(r.glob('*.blend'))
  before=digest(model);blender(w,'draft',exe,scale)
  assert before==digest(model)
  screens(e/'preview',lodge,True)
  jwrite(marker,dict(folder=str(w),scale=scale,model=before,source=src,exe=exe,exe_sha256=digest(exe),backend=jread(e/'preview-device.json')))
  print('PREVIEW READY',e/'preview');return
 m=jread(marker);w=Path(m['folder']);exe=m['exe'];r=w/'Result';e=r/'Evidence'
 if not w.is_relative_to(ROOT/'runs') or n!=w.name or m['source']!=src:raise RuntimeError('Source changed; rerun preview first')
 model=next(r.glob('*.blend'))
 assert digest(model)==m['model'] and digest(exe)==m['exe_sha256']
 blender(w,'final',exe,m['scale'])
 assert digest(model)==m['model']
 pictures=screens(e,lodge,False);clip=None if lodge else movie(e)
 device_report=jread(e/'render-device.json');audit=jread(e/'audit.json')
 for log in [*w.parent.glob('*.log'),*(w.parent.parent.glob('trials.json')),*ROOT.glob('*-gpu.csv')]:shutil.copy2(log,e/log.name)
 files=[p for p in r.rglob('*') if p.is_file() and p.name!='Delivery.json' and not set(p.relative_to(r).parts)&{'motion','preview','__pycache__'}]
 inventory={p.relative_to(r).as_posix():dict(sha256=digest(p),bytes=p.stat().st_size) for p in files}
 assert sum(k.endswith('.blend') for k in inventory)==1
 assert lodge or 'Evidence/Inflation.mp4' in inventory
 delivery={'order':n,'state':'LOCAL_COLAB_CANDIDATE_REVIEW_REQUIRED','source':src,'model':model.name,'sha256':m['model'],'renderer':device_report,'gpu':device,'tool':{'url':URL,'sha256':SHA},'stills':pictures,'video':clip,'audit':audit,'artifacts':inventory,'manual':['composition and visual quality','rights and scope review','independent reopen and edit']}
 jwrite(r/'Delivery.json',delivery)
 out=w.parent/(n+'-review.zip')
 with zipfile.ZipFile(out,'w',compression=zipfile.ZIP_STORED) as z:
  for f in files+[r/'Delivery.json']:z.write(f,arcname=f.relative_to(r).as_posix())
 with zipfile.ZipFile(out) as z:
  assert z.testzip() is None
 print('CANDIDATE FOR REVIEW',out,'SHA256',digest(out))
if __name__=='__main__':
 if sys.platform!='linux' or not Path('/content').is_dir():raise RuntimeError('Colab only')
 with Path('/content/gt-render.lock').open('a') as lock:
  fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
  with (ROOT/(sys.argv[2]+'-gpu.csv')).open('w') as m:
   mon=sp.Popen(['nvidia-smi','--query-gpu=timestamp,name,driver_version,memory.used,utilization.gpu','--format=csv','-l','1'],stdout=m)
   try:process(*sys.argv[1:])
   finally:mon.terminate();mon.wait()
