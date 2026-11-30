"""Server-side identities and fail-closed document access."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import hmac
import os
import yaml


class AccessDenied(PermissionError):
    pass


@dataclass(frozen=True)
class User:
    name: str
    groups: tuple[str, ...]


def authenticate(token: str, config: Path = Path('config/utilisateurs.yaml')) -> User:
    """Groups come from the server config, never from the search request."""
    settings = yaml.safe_load(config.read_text(encoding='utf-8'))
    for name, record in settings['users'].items():
        secret = os.environ.get(record['token_env'], '')
        if secret and token and hmac.compare_digest(token, secret):
            return User(name, tuple(record['groups']))
    raise AccessDenied('Authentification requise')


def require_access(user: User, payload: dict) -> None:
    if not user.groups or not set(user.groups).intersection(payload.get('groupes_acces', [])):
        raise AccessDenied('Acces refuse')


def group_filter(user: User):
    from qdrant_client import models
    if not user.groups:
        raise AccessDenied('Aucun groupe autorise')
    return models.Filter(must=[models.FieldCondition(
        key='groupes_acces', match=models.MatchAny(any=list(user.groups)))])
