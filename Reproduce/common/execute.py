"""Blender entrypoint. The host owns the per-attempt directory."""
from pathlib import Path
import os,sys,traceback,json
if os.environ.get("GT_COLAB_T4")!="1" or sys.platform!="linux" or not Path('/content').is_dir():
 raise RuntimeError('Colab T4 execution only')
base=Path(os.environ['GT_JOB']).resolve()
sys.path[:0]=[str(base),str(Path(__file__).resolve().parent)]
import studio,generate,accept,bpy
stage=sys.argv[-1]
try:
 if stage=='build':generate.build()
 elif stage=='check':accept.check()
 elif stage in ('draft','final'):accept.render(stage=='draft')
 else:raise ValueError('unsupported stage')
 print('GT_OK',base.name,stage)
except Exception as exc:
 (base/'failure.json').write_text(json.dumps({'stage':stage,'type':type(exc).__name__,'message':str(exc)[:200]}))
 traceback.print_exc()
 raise
