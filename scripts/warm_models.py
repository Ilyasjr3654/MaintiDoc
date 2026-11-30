"""Download pinned weights into the shared work cache before timed benchmarks."""
import _bootstrap
import os
from pathlib import Path
import json
import time

os.environ.setdefault('HF_HOME',str(_bootstrap.ROOT/'work'/'hf'))
os.environ.setdefault('HF_HUB_DISABLE_XET','1')
os.environ.setdefault('TOKENIZERS_PARALLELISM','false')
os.environ.setdefault('OMP_NUM_THREADS','4')
import yaml
from indexation import Encoders,OpenClipEncoder

config=yaml.safe_load(Path('config/modeles.lock.yaml').read_text(encoding='utf-8'))
start=time.perf_counter()
print('Loading BGE-M3 and multilingual CLIP into shared cache',flush=True)
encoders=Encoders(config)
print('Text/image encoders loaded',flush=True)
del encoders
import gc
gc.collect()
print('Loading independent OpenCLIP baseline',flush=True)
visual=OpenClipEncoder(config['xlm_clip'])
print('All pinned models ready',flush=True)
Path('work/model_warmup.json').write_text(json.dumps({'models':config,'seconds':time.perf_counter()-start},indent=2),encoding='utf-8')
