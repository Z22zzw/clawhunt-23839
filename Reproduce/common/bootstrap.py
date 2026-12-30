"""Run as plain Python in Colab. Uses only the assigned T4; no authentication or Drive operations."""
import os,sys,subprocess as sp,hashlib,shutil,urllib.request,fcntl
from pathlib import Path
URL='https://download.blender.org/release/Blender4.5/blender-4.5.3-linux-x64.tar.xz'
SHA='975c58fcb244273838534bba771e64ad87739216b0f9b39a888531a49a72d845'
def digest(f):
 h=hashlib.sha256()
 with open(f,'rb') as src:
  for part in iter(lambda:src.read(1024*256),b''):h.update(part)
 return h.hexdigest()
def ready():
 if not sys.platform.startswith('linux') or not Path('/content').is_dir():raise RuntimeError('Use a Colab GPU runtime')
 from google.colab import output
 if not shutil.which('nvidia-smi'):raise RuntimeError('No GPU, no automatic fallback')
 dev=sp.check_output(['nvidia-smi','--query-gpu=name,memory.free,driver_version','--format=csv,noheader,nounits'],text=True).strip().splitlines()
 if len(dev)!=1 or 'T4' not in dev[0] or int(dev[0].split(',')[1])<3600:raise RuntimeError('Expected one available T4 with >3.6 GB free VRAM')
 if shutil.disk_usage('/content').free<6*1024**3:raise RuntimeError('Need 6 GiB free in Colab')
 print('GPU',dev[0])
 return dev[0]
def prepare():
 ready()
 directory=Path('/content/gt-tools');directory.mkdir(exist_ok=True)
 tar=directory/URL.split('/')[-1]
 exe=directory/'blender-4.5.3-linux-x64'/'blender'
 with (directory/'setup.lock').open('a') as handle:
  fcntl.flock(handle,fcntl.LOCK_EX)
  if not tar.is_file() or digest(tar)!=SHA:
   candidate=directory/'blender4.5.3.partial'
   with urllib.request.urlopen(URL,timeout=90) as response,candidate.open('wb') as f:
    if not response.url.startswith('https://'):raise ValueError('TLS required')
    shutil.copyfileobj(response,f,1024*512)
   if digest(candidate)!=SHA:raise ValueError('Archive digest mismatch, refusing to extract')
   candidate.replace(tar)
  # Unpack the verified official archive. Do not use an unverified system binary.
  if not exe.is_file():sp.run(['tar','-xJf',str(tar),'-C',str(directory)],check=True)
  version=sp.check_output([str(exe),'--version'],text=True).splitlines()[0]
  if version!='Blender 4.5.3 LTS' and not version.startswith('Blender 4.5.3'):raise RuntimeError(version)
  print(version,'verified',SHA)
  return str(exe)
