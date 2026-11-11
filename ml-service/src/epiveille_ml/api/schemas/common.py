"""Classe mère des schémas : les champs JSON sont en camelCase dans toute l'API.

En Python on écrit default_value, le JSON contient defaultValue.
"""

from pydantic import BaseModel, ConfigDict
from pydantic.alias_generators import to_camel


class ApiModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)
