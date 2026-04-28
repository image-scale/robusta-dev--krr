"""API models for the KRR application."""

from typing import List, Optional

from robusta_krr.core.models.allocations import ResourceAllocations


class PodData:
    """Data class for pod information."""

    def __init__(self, name: str, deleted: bool = False):
        """Initialize pod data.

        Args:
            name: Pod name
            deleted: Whether the pod has been deleted
        """
        self.name = name
        self.deleted = deleted


class K8sObjectData:
    """Data class for Kubernetes object information."""

    def __init__(
        self,
        cluster: str,
        name: str,
        container: str,
        pods: List[PodData],
        namespace: str,
        kind: str,
        allocations: ResourceAllocations,
        hpa=None,
        warnings: Optional[List[str]] = None,
    ):
        """Initialize Kubernetes object data.

        Args:
            cluster: Cluster name
            name: Object name
            container: Container name
            pods: List of pod data
            namespace: Namespace name
            kind: Object kind (e.g., Deployment, StatefulSet)
            allocations: Resource allocations
            hpa: HPA information if applicable
            warnings: List of warnings
        """
        self.cluster = cluster
        self.name = name
        self.container = container
        self.pods = pods
        self.namespace = namespace
        self.kind = kind
        self.allocations = allocations
        self.hpa = hpa
        self.warnings = warnings or []


__all__ = ["K8sObjectData", "PodData", "ResourceAllocations"]
