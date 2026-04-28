"""Kubernetes integration loader."""

from dataclasses import dataclass
from typing import Any, List, Literal, Optional, Union


@dataclass
class LightweightJobInfo:
    """Lightweight job information for grouped jobs."""

    name: str
    namespace: str


class KubernetesLoader:
    """Loader for Kubernetes resources."""

    @staticmethod
    async def list_clusters() -> List[str]:
        raise NotImplementedError

    @staticmethod
    async def list_scannable_objects() -> List[Any]:
        raise NotImplementedError


class ClusterLoader:
    """Loader for cluster resources."""

    def __init__(self):
        raise NotImplementedError

    @property
    def namespaces(self) -> Union[Literal["*"], List[str]]:
        raise NotImplementedError

    async def _list_all_groupedjobs(self) -> List[Any]:
        raise NotImplementedError
