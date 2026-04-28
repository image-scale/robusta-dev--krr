"""Result models."""

from typing import Any, Dict, List, Optional

from robusta_krr.core.models.config import Config


class ScanObject:
    """Object that was scanned."""

    def __init__(
        self,
        cluster: str,
        name: str,
        container: str,
        pods: List[Dict[str, Any]],
        namespace: str,
        kind: str,
        allocations: Dict[str, Any],
        hpa: Optional[Any] = None,
        warnings: Optional[List[str]] = None,
    ):
        self.cluster = cluster
        self.name = name
        self.container = container
        self.pods = pods
        self.namespace = namespace
        self.kind = kind
        self.allocations = allocations
        self.hpa = hpa
        self.warnings = warnings or []

    @property
    def active_pods_count(self) -> int:
        """Count of non-deleted pods."""
        return sum(1 for pod in self.pods if not pod.get("deleted", False))

    @property
    def deleted_pods_count(self) -> int:
        """Count of deleted pods."""
        return sum(1 for pod in self.pods if pod.get("deleted", False))


class ResourceRecommendation:
    """Resource recommendation with value and severity."""

    def __init__(self, value: Any, severity: str = "UNKNOWN"):
        self.value = value
        self.severity = severity


class Recommendation:
    """Full recommendation for an object."""

    def __init__(
        self,
        requests: Dict[str, Dict[str, Any]],
        limits: Dict[str, Dict[str, Any]],
        info: Optional[Dict[str, str]] = None,
    ):
        self.requests = {
            k: ResourceRecommendation(**v) if isinstance(v, dict) else v
            for k, v in requests.items()
        }
        self.limits = {
            k: ResourceRecommendation(**v) if isinstance(v, dict) else v
            for k, v in limits.items()
        }
        self.info = info or {}


class Scan:
    """A single scan result."""

    def __init__(
        self,
        object: Dict[str, Any],
        recommended: Dict[str, Any],
        severity: str,
    ):
        self.object = ScanObject(**object)
        self.recommended = Recommendation(**recommended)
        self.severity = severity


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
        """Initialize result.

        Args:
            scans: List of scan dictionaries
            score: Overall score
            resources: List of resource types
            description: Description of the result
            strategy: Strategy settings used
            errors: Any errors encountered
            clusterSummary: Summary by cluster
            config: Configuration used
        """
        self.scans = [Scan(**scan) for scan in scans]
        self.score = score
        self.resources = resources
        self.description = description
        self.strategy = strategy
        self.errors = errors
        self.clusterSummary = clusterSummary

        # Handle config - it can be a dict or Config object
        if isinstance(config, dict):
            self.config = Config(**config)
        else:
            self.config = config
