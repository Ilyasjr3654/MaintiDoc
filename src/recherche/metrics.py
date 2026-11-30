"""Metrics use document/page relevance, per the L2 specification."""


def parse_expected(value):
    if value.strip().startswith('aucun'):
        return set()
    import re
    result = set()
    for part in value.split(';'):
        match = re.fullmatch(r'\s*([a-z0-9_]+)\s+p\.(\d+)\s*', part)
        if not match:
            raise ValueError(f'Attendu invalide : {part}')
        result.add((match.group(1), int(match.group(2))))
    return result


def score_question(results, expected):
    if not expected:
        # ACL negatives have their own metric; they must not inflate retrieval scores.
        return {'hit_at_5': None, 'rr_at_10': None, 'access_ok': not results}
    rank = next((i for i, r in enumerate(results[:10], 1)
                 if (r['document_id'], r['page']) in expected), None)
    return {'hit_at_5': bool(rank and rank <= 5),
            'rr_at_10': 1 / rank if rank else 0, 'access_ok': None}
