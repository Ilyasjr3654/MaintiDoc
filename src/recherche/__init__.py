"""Text-to-text, text-to-image and photo-to-image retrieval with RRF."""
from __future__ import annotations

from acces import require_access


def rrf(lists, k=60):
    scores, payloads = {}, {}
    for results in lists:
        seen = set()
        for rank, result in enumerate(results, 1):
            key = result['element_id']
            if key in seen:
                continue
            seen.add(key)
            scores[key] = scores.get(key, 0) + 1 / (k + rank)
            payloads[key] = result
    return [dict(payloads[key], score=scores[key])
            for key in sorted(scores, key=lambda key: (-scores[key], key))]


class Search:
    def __init__(self, encoders, store):
        self.encoders, self.store = encoders, store

    def run(self, question, user, photo=None, mode='multimodal', limit=5):
        if mode not in {'text', 'multimodal'}:
            raise ValueError('Mode inconnu')
        text_vector = self.encoders.encode_text([question])[0]
        lists = [self.store.search(text_vector, user, limit=10)]
        if mode == 'multimodal':
            vector = self.encoders.encode_visual_text([question])[0]
            lists.append(self.store.search(vector, user, visual=True, limit=10))
            if photo is not None:
                vector = self.encoders.encode_images([photo])[0]
                lists.append(self.store.search(vector, user, visual=True, limit=10))
        fused = rrf(lists)
        # Fail closed if an index or adapter ever violates the pre-query filter.
        for item in fused:
            require_access(user, item)
        return fused[:limit]
