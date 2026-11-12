"""Description des algorithmes, telle que lue par le backend et l'interface."""

from typing import Any

from epiveille_ml.api.schemas.common import ApiModel
from epiveille_ml.core.registry import AlgorithmInfo, Family, ParamType


class ParamOut(ApiModel):
    name: str
    type: ParamType
    default_value: Any
    label: str
    min: float | None
    max: float | None
    choices: list[str]
    help: str


class AlgorithmOut(ApiModel):
    family: Family
    key: str
    label: str
    description: str
    params: list[ParamOut]
    implemented: bool

    @classmethod
    def from_info(cls, info: AlgorithmInfo) -> "AlgorithmOut":
        return cls(
            family=info.family,
            key=info.key,
            label=info.label,
            description=info.description,
            implemented=info.implemented,
            params=[
                ParamOut(
                    name=p.name,
                    type=p.type,
                    default_value=p.default,
                    label=p.label,
                    min=p.min,
                    max=p.max,
                    choices=list(p.choices),
                    help=p.help,
                )
                for p in info.params
            ],
        )
