"""CSV formatter for results."""

from robusta_krr.core.models.result import Result


def csv_exporter(result: Result) -> str:
    """Export a result to CSV format."""
    raise NotImplementedError
