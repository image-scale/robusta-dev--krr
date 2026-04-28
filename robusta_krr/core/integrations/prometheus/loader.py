"""Prometheus metrics loader."""

from datetime import datetime, timedelta
from typing import Any, Dict, List


class PrometheusMetricsLoader:
    """Loader for Prometheus metrics."""

    def __init__(self):
        raise NotImplementedError

    async def gather_data(self, *args, **kwargs) -> Dict[str, Dict[str, Any]]:
        raise NotImplementedError

    async def load_pods(self, *args, **kwargs) -> List[Any]:
        raise NotImplementedError

    async def get_history_range(
        self, history_duration: timedelta
    ) -> tuple[datetime, datetime]:
        raise NotImplementedError
