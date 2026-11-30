"""Resolve model revisions; no weights are downloaded by this command."""
import _bootstrap
from pathlib import Path
import yaml
from huggingface_hub import model_info

path = Path('config/modeles.yaml')
data = yaml.safe_load(path.read_text(encoding='utf-8'))
data['text']['revision'] = model_info(data['text']['id']).sha
for name in ['text', 'image']:
    model = data['multilingual_clip'][f'{name}_id']
    data['multilingual_clip'][f'{name}_revision'] = model_info(model).sha
data['xlm_clip']['revision'] = model_info(data['xlm_clip']['repo_id']).sha
Path('config/modeles.lock.yaml').write_text(yaml.safe_dump(data), encoding='utf-8')
print('Model revisions locked in config/modeles.lock.yaml')
