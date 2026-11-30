import _bootstrap
import argparse
import csv
import json
import os
import time
from pathlib import Path
from PIL import Image
from acces import User
from recherche.metrics import parse_expected, score_question


def main():
    import yaml
    from qdrant_client import QdrantClient
    from indexation import Encoders, Store
    from recherche import Search
    parser = argparse.ArgumentParser()
    parser.add_argument('--questions', type=Path, default=Path('eval/questions_test.csv'))
    parser.add_argument('--output', type=Path, default=Path('eval'))
    args = parser.parse_args()
    config = yaml.safe_load(Path('config/modeles.lock.yaml').read_text(encoding='utf-8'))
    users = yaml.safe_load(Path('config/utilisateurs.yaml').read_text(encoding='utf-8'))['users']
    manifest = json.loads(Path('work/index_manifest.json').read_text(encoding='utf-8'))
    names = manifest['collections']
    search = Search(Encoders(config), Store(QdrantClient(url=os.environ['QDRANT_URL']), names['text'], names['image']))
    with args.questions.open(encoding='utf-8', newline='') as f:
        questions = list(csv.DictReader(f))
    results = []
    for q in questions:
        user = User(q['utilisateur'], tuple(users[q['utilisateur']]['groups']))
        photo = Image.open(args.questions.parent / q['photo']).convert('RGB') if q['photo'] else None
        for mode in ['text', 'multimodal']:
            start = time.perf_counter()
            ranked = search.run(q['question'], user, photo, mode, limit=10)
            score = score_question(ranked, parse_expected(q['elements_attendus']))
            results.append(dict(question_id=q['question_id'], configuration=mode,
                                **score, seconds=time.perf_counter() - start,
                                top10=json.dumps(ranked, ensure_ascii=False)))
    args.output.mkdir(parents=True, exist_ok=True)
    with (args.output / 'resultats_evaluation.csv').open('w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(results[0]))
        writer.writeheader()
        writer.writerows(results)
    summary = {}
    for mode in ['text', 'multimodal']:
        rows = [r for r in results if r['configuration'] == mode and r['hit_at_5'] is not None]
        summary[mode] = {'recall_at_5': sum(r['hit_at_5'] for r in rows) / len(rows),
                         'mrr_at_10': sum(r['rr_at_10'] for r in rows) / len(rows),
                         'n_retrieval': len(rows)}
    (args.output / 'metriques.json').write_text(json.dumps(summary, indent=2), encoding='utf-8')
    print(json.dumps(summary, indent=2))


if __name__ == '__main__':
    main()
