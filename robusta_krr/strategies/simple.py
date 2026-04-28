"""Simple strategy for resource recommendations."""

from typing import List, Any, Type


class CPUMetric:
    """CPU metric class."""

    __name__ = "CPUMetric"


class MemoryMetric:
    """Memory metric class."""

    __name__ = "MemoryMetric"


class SimpleStrategySettings:
    """Settings for the simple strategy."""

    def __init__(
        self,
        history_duration: float = 336.0,
        timeframe_duration: float = 1.25,
        cpu_percentile: float = 95.0,
        memory_buffer_percentage: float = 15.0,
        points_required: int = 100,
        allow_hpa: bool = False,
        use_oomkill_data: bool = False,
        oom_memory_buffer_percentage: float = 25.0,
    ):
        """Initialize simple strategy settings.

        Args:
            history_duration: Duration of history to consider (in hours)
            timeframe_duration: Duration of timeframe for analysis (in hours)
            cpu_percentile: CPU percentile for recommendations
            memory_buffer_percentage: Memory buffer percentage
            points_required: Minimum data points required
            allow_hpa: Whether to allow HPA recommendations
            use_oomkill_data: Whether to use OOMKill data
            oom_memory_buffer_percentage: OOM memory buffer percentage
        """
        self.history_duration = history_duration
        self.timeframe_duration = timeframe_duration
        self.cpu_percentile = cpu_percentile
        self.memory_buffer_percentage = memory_buffer_percentage
        self.points_required = points_required
        self.allow_hpa = allow_hpa
        self.use_oomkill_data = use_oomkill_data
        self.oom_memory_buffer_percentage = oom_memory_buffer_percentage


class SimpleStrategy:
    """Simple strategy for resource recommendations."""

    def __init__(self, settings: SimpleStrategySettings):
        """Initialize simple strategy.

        Args:
            settings: Strategy settings
        """
        self.settings = settings
        self._metrics: List[Type] = [CPUMetric, MemoryMetric]

    @property
    def metrics(self) -> List[Type]:
        """Get list of metric classes used by this strategy."""
        return self._metrics
