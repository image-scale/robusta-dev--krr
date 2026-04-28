"""Configuration models."""

from typing import Any, Dict, List, Literal, Optional, Union


class Config:
    """Application configuration."""

    _instance: Optional["Config"] = None

    def __init__(
        self,
        quiet: bool = False,
        verbose: bool = False,
        clusters: List[str] = None,
        kubeconfig: Optional[str] = None,
        impersonate_user: Optional[str] = None,
        impersonate_group: Optional[str] = None,
        namespaces: Union[Literal["*"], List[str]] = "*",
        resources: List[str] = None,
        selector: Optional[str] = None,
        cpu_min_value: int = 10,
        memory_min_value: int = 100,
        prometheus_url: Optional[str] = None,
        prometheus_auth_header: Optional[str] = None,
        prometheus_other_headers: Dict[str, str] = None,
        prometheus_ssl_enabled: bool = False,
        prometheus_cluster_label: Optional[str] = None,
        prometheus_label: Optional[str] = None,
        eks_managed_prom: bool = False,
        eks_managed_prom_profile_name: Optional[str] = None,
        eks_access_key: Optional[str] = None,
        eks_secret_key: Optional[str] = None,
        eks_service_name: str = "aps",
        eks_managed_prom_region: Optional[str] = None,
        coralogix_token: Optional[str] = None,
        openshift: bool = False,
        max_workers: int = 10,
        format: str = "table",
        show_cluster_name: bool = False,
        strategy: str = "simple",
        log_to_stderr: bool = False,
        width: Optional[int] = None,
        file_output: Optional[str] = None,
        slack_output: Optional[str] = None,
        other_args: Dict[str, Any] = None,
        inside_cluster: bool = False,
        file_output_dynamic: bool = False,
        show_severity: bool = True,
        job_grouping_labels: Optional[List[str]] = None,
        job_grouping_limit: int = 500,
        discovery_job_batch_size: int = 1000,
        discovery_job_max_batches: int = 50,
    ):
        """Initialize configuration.

        Args:
            All configuration options for the KRR application.
        """
        self.quiet = quiet
        self.verbose = verbose
        self.clusters = clusters or []
        self.kubeconfig = kubeconfig
        self.impersonate_user = impersonate_user
        self.impersonate_group = impersonate_group
        self.namespaces = namespaces
        self.resources = resources or []
        self.selector = selector
        self.cpu_min_value = cpu_min_value
        self.memory_min_value = memory_min_value
        self.prometheus_url = prometheus_url
        self.prometheus_auth_header = prometheus_auth_header
        self.prometheus_other_headers = prometheus_other_headers or {}
        self.prometheus_ssl_enabled = prometheus_ssl_enabled
        self.prometheus_cluster_label = prometheus_cluster_label
        self.prometheus_label = prometheus_label
        self.eks_managed_prom = eks_managed_prom
        self.eks_managed_prom_profile_name = eks_managed_prom_profile_name
        self.eks_access_key = eks_access_key
        self.eks_secret_key = eks_secret_key
        self.eks_service_name = eks_service_name
        self.eks_managed_prom_region = eks_managed_prom_region
        self.coralogix_token = coralogix_token
        self.openshift = openshift
        self.max_workers = max_workers
        self.format = format
        self.show_cluster_name = show_cluster_name
        self.strategy = strategy
        self.log_to_stderr = log_to_stderr
        self.width = width
        self.file_output = file_output
        self.slack_output = slack_output
        self.other_args = other_args or {}
        self.inside_cluster = inside_cluster
        self.file_output_dynamic = file_output_dynamic
        self.show_severity = show_severity
        self.job_grouping_labels = job_grouping_labels
        self.job_grouping_limit = job_grouping_limit
        self.discovery_job_batch_size = discovery_job_batch_size
        self.discovery_job_max_batches = discovery_job_max_batches

    @staticmethod
    def set_config(config: "Config") -> None:
        """Set the global configuration instance."""
        global settings
        Config._instance = config
        settings = config
        # Also update the kubernetes module's settings reference to stay in sync
        try:
            import robusta_krr.core.integrations.kubernetes as k8s
            k8s.settings = config
        except ImportError:
            pass

    @staticmethod
    def load_kubeconfig() -> None:
        """Load the Kubernetes configuration."""
        try:
            from kubernetes import config as k8s_config

            try:
                k8s_config.load_incluster_config()
            except k8s_config.ConfigException:
                k8s_config.load_kube_config()
        except Exception:
            pass

    def get_kube_client(self):
        """Get a Kubernetes client."""
        from kubernetes import client

        return client.ApiClient()


# Global settings instance - will be set when Config.set_config is called
settings: Config = Config()
