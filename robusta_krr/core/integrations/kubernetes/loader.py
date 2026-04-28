"""Kubernetes integration loader."""

import re
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from typing import Any, List, Literal, Optional, Tuple, Union


def _get_settings():
    """Get settings, allowing for patching in tests.

    This uses late binding to access settings from the kubernetes package
    namespace, which allows tests to patch robusta_krr.core.integrations.kubernetes.settings.
    """
    import robusta_krr.core.integrations.kubernetes as k8s_pkg

    return k8s_pkg.settings


@dataclass
class LightweightJobInfo:
    """Lightweight job information for grouped jobs."""

    name: str
    namespace: str


class GroupedJobResource:
    """Resource representing a group of jobs."""

    def __init__(self, name: str, namespace: str, grouped_jobs: List[LightweightJobInfo]):
        self.name = name
        self.namespace = namespace
        self._grouped_jobs = grouped_jobs
        self._label_filter = name


class ScannableObject:
    """A scannable Kubernetes object."""

    def __init__(
        self,
        name: str,
        namespace: str,
        container: str,
        kind: str,
        api_resource: Any,
    ):
        self.name = name
        self.namespace = namespace
        self.container = container
        self.kind = kind
        self._api_resource = api_resource


class KubernetesLoader:
    """Loader for Kubernetes resources."""

    @staticmethod
    async def list_clusters() -> List[str]:
        """List available clusters."""
        return ["default"]

    @staticmethod
    async def list_scannable_objects() -> List[Any]:
        """List scannable objects."""
        return []


class ClusterLoader:
    """Loader for cluster resources."""

    def __init__(self):
        """Initialize cluster loader."""
        settings = _get_settings()
        try:
            from kubernetes import client

            self.batch = client.BatchV1Api()
            self.core = client.CoreV1Api()
        except Exception:
            self.batch = None
            self.core = None

        self.executor = ThreadPoolExecutor(max_workers=settings.max_workers)
        self.__hpa_list: dict = {}

    @property
    def namespaces(self) -> Union[Literal["*"], List[str]]:
        """Get list of namespaces to scan.

        Returns "*" for all namespaces, or a list of specific namespaces.
        Supports regex patterns in namespace specifications.
        """
        settings = _get_settings()
        if settings.namespaces == "*":
            return "*"

        # If namespaces is a list, potentially with regex patterns
        if isinstance(settings.namespaces, list):
            # Get all namespaces from cluster
            try:
                all_ns_response = self.core.list_namespace()
                all_namespaces = [
                    item.metadata.name for item in all_ns_response.items
                ]
            except Exception:
                return settings.namespaces

            # Filter namespaces based on patterns
            matched_namespaces = set()
            for pattern in settings.namespaces:
                # Check if it's a regex pattern
                try:
                    regex = re.compile(f"^{pattern}$")
                    for ns in all_namespaces:
                        if regex.match(ns):
                            matched_namespaces.add(ns)
                except re.error:
                    # If not a valid regex, treat as literal
                    if pattern in all_namespaces:
                        matched_namespaces.add(pattern)

            return sorted(list(matched_namespaces))

        return settings.namespaces

    async def _list_namespaced_or_global_objects_batched(
        self,
        namespace: str = None,
        limit: int = 1000,
        continue_token: str = None,
    ) -> Tuple[List[Any], Optional[str]]:
        """List objects with batching support."""
        try:
            if namespace and namespace != "*":
                response = self.batch.list_namespaced_job(
                    namespace=namespace,
                    limit=limit,
                    _continue=continue_token,
                )
            else:
                response = self.batch.list_job_for_all_namespaces(
                    limit=limit,
                    _continue=continue_token,
                )

            items = response.items
            next_continue = getattr(response.metadata, "_continue", None)
            return items, next_continue
        except Exception:
            return [], None

    def __build_scannable_object(
        self, item: Any, container: Any, kind: str
    ) -> ScannableObject:
        """Build a scannable object from a Kubernetes resource."""
        api_resource = type("APIResource", (), {})()
        api_resource._grouped_jobs = []

        return ScannableObject(
            name=item.metadata.name,
            namespace=item.metadata.namespace,
            container=container.name,
            kind=kind,
            api_resource=api_resource,
        )

    async def _list_all_groupedjobs(self) -> List[ScannableObject]:
        """List all grouped jobs based on grouping labels.

        Jobs are grouped by label key=value combinations and organized
        by namespace and container.
        """
        settings = _get_settings()
        if not settings.job_grouping_labels:
            return []

        # Groups structure: {(namespace, label_group, container): [jobs]}
        groups: dict[tuple, list] = {}
        batch_count = 0

        # Determine namespaces to scan
        namespaces_to_scan = settings.namespaces
        if namespaces_to_scan == "*":
            namespaces_to_scan = ["*"]
        elif isinstance(namespaces_to_scan, list):
            namespaces_to_scan = list(namespaces_to_scan)
        else:
            namespaces_to_scan = [namespaces_to_scan]

        for namespace in namespaces_to_scan:
            continue_token = None

            while True:
                if batch_count >= settings.discovery_job_max_batches:
                    break

                jobs, continue_token = await self._list_namespaced_or_global_objects_batched(
                    namespace=namespace if namespace != "*" else None,
                    limit=settings.discovery_job_batch_size,
                    continue_token=continue_token,
                )

                if jobs:
                    batch_count += 1

                for job in jobs:
                    # Skip jobs owned by CronJobs
                    owner_refs = getattr(job.metadata, "owner_references", []) or []
                    if any(ref.kind == "CronJob" for ref in owner_refs):
                        continue

                    labels = job.metadata.labels or {}
                    job_namespace = job.metadata.namespace

                    # Get containers from job spec
                    containers = job.spec.template.spec.containers or []

                    for label_key in settings.job_grouping_labels:
                        if label_key in labels:
                            label_value = labels[label_key]
                            group_name = f"{label_key}={label_value}"

                            for container in containers:
                                key = (job_namespace, group_name, container.name)

                                if key not in groups:
                                    groups[key] = []

                                # Respect the job grouping limit
                                if len(groups[key]) < settings.job_grouping_limit:
                                    groups[key].append(
                                        LightweightJobInfo(
                                            name=job.metadata.name,
                                            namespace=job_namespace,
                                        )
                                    )

                if not continue_token:
                    break

        # Convert groups to ScannableObjects
        result = []
        for (namespace, group_name, container_name), job_infos in groups.items():
            if not job_infos:
                continue

            # Create a mock item for building the scannable object
            mock_item = type("MockItem", (), {})()
            mock_item.metadata = type("Metadata", (), {})()
            mock_item.metadata.name = group_name
            mock_item.metadata.namespace = namespace

            mock_container = type("Container", (), {})()
            mock_container.name = container_name

            obj = self.__build_scannable_object(mock_item, mock_container, "GroupedJob")
            # Ensure essential properties are set even if __build_scannable_object is mocked
            obj.name = group_name
            obj.namespace = namespace
            obj.container = container_name
            obj._api_resource._grouped_jobs = job_infos
            obj._api_resource._label_filter = group_name

            result.append(obj)

        return result
