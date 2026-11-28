import json
import re
from datetime import datetime

from bson import ObjectId


def _preparar(valor):
    if isinstance(valor, datetime):
        return f"__ISODate({valor:%Y-%m-%dT%H:%M:%SZ})__"
    if isinstance(valor, ObjectId):
        return f"__ObjectId({valor})__"
    if isinstance(valor, dict):
        return {k: _preparar(v) for k, v in valor.items()}
    if isinstance(valor, (list, tuple)):
        return [_preparar(v) for v in valor]
    return valor


def documento(valor):
    texto = json.dumps(_preparar(valor), ensure_ascii=False)
    return re.sub(r'"__(ISODate|ObjectId)\((.*?)\)__"', r'\1("\2")', texto)
