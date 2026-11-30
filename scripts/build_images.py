"""Build via a streamed tar context, supporting accented Windows paths."""
import _bootstrap
import argparse
import io
from pathlib import Path
import subprocess
import tarfile

ROOT=_bootstrap.ROOT
parser=argparse.ArgumentParser()
parser.add_argument('--component',choices=['app','minio','all'],default='all')
args=parser.parse_args()
allowed_dirs=['src','scripts','tests','config','corpus','eval','docs']
allowed_files=['Dockerfile','Dockerfile.minio','requirements-l2.txt','requirements.txt','api.py','streamlit_app.py','README_L2.md']
buffer=io.BytesIO()
with tarfile.open(fileobj=buffer,mode='w:gz') as tar:
    for name in allowed_files:
        tar.add(ROOT/name,arcname=name)
    for name in allowed_dirs:
        for path in (ROOT/name).rglob('*'):
            if path.is_file() and '__pycache__' not in path.parts and path.suffix!='.pyc':
                tar.add(path,arcname=path.relative_to(ROOT).as_posix())
context=buffer.getvalue()
targets=[('minio','Dockerfile.minio','maintidoc-minio:2025-10-15'),('app','Dockerfile','maintidoc-app:0.2')]
for component,file,tag in targets:
    if args.component not in [component,'all']:continue
    print(f'Building {tag} with streamed context ({len(context)} bytes)',flush=True)
    subprocess.run(['docker','build','--progress=plain','-f',file,'-t',tag,'-'],
                   input=context,cwd=ROOT.parent,check=True)
