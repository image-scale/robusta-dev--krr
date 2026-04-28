"""Result models."""

from typing import Any, Dict, List, Optional


class Result:
    """Result of a KRR scan."""

    def __init__(
        self,
        scans: List[Dict[str, Any]],
        score: int,
        resources: List[str],
        description: str,
        strategy: Dict[str, Any],
        errors: List[str],
        clusterSummary: Dict[str, Any],
        config: Any,
    ):
        raise NotImplementedError
