"""Create local demo secrets once, without printing them."""
import _bootstrap
from pathlib import Path
import secrets

path=Path('.env')
if path.exists():
    raise SystemExit('.env existe deja ; aucune valeur modifiee')
postgres=secrets.token_hex(24)
values={
 'TOKEN_TECH_BATTERIE':secrets.token_hex(24),
 'TOKEN_TECH_RECHARGE':secrets.token_hex(24),
 'TOKEN_RESPONSABLE':secrets.token_hex(24),
 'POSTGRES_USER':'maintidoc','POSTGRES_PASSWORD':postgres,'POSTGRES_DB':'maintidoc',
 'POSTGRES_DSN':f'postgresql://maintidoc:{postgres}@postgres:5432/maintidoc',
 'MINIO_ENDPOINT':'minio:9000','MINIO_ROOT_USER':'maintidoc',
 'MINIO_ROOT_PASSWORD':secrets.token_hex(24),'MINIO_BUCKET':'maintidoc',
 'MINIO_SECURE':'false','QDRANT_URL':'http://qdrant:6333',
 'MODEL_DEVICE':'cpu','API_URL':'http://api:8000'}
path.write_text(''.join(f'{key}={value}\n' for key,value in values.items()),encoding='utf-8')
print('.env local cree ; les jetons restent dans ce fichier ignore par Git.')
