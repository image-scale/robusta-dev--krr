"""CSV formatter for results."""

import csv
import io
import math
from typing import Any, List, Optional, Union

from robusta_krr.core.models.result import Result, Scan


def format_cpu_value(value: Optional[Union[float, str, int]]) -> str:
    """Format CPU value as millicores string.

    Args:
        value: CPU value in cores or string format

    Returns:
        Formatted string (e.g., "50m", "1.5")
    """
    if value is None:
        return "?"

    if isinstance(value, str):
        if value == "?":
            return "?"
        # Already formatted
        return value

    # Convert to millicores if small enough
    if value < 1:
        millicores = int(round(value * 1000))
        return f"{millicores}m"
    else:
        return str(value)


def format_memory_value(value: Optional[Union[float, str, int]]) -> str:
    """Format memory value as human-readable string.

    Args:
        value: Memory value in bytes

    Returns:
        Formatted string (e.g., "2048Mi", "500m")
    """
    if value is None:
        return "?"

    if isinstance(value, str):
        if value == "?":
            return "?"
        return value

    # For very small values, use milli format
    if value < 1024:
        millibytes = int(round(value * 1000))
        return f"{millibytes}m"

    # For larger values, use Mi
    mebibytes = value / (1024 * 1024)
    if mebibytes >= 1:
        return f"{int(round(mebibytes))}Mi"

    # Use bytes for medium values
    return f"{int(round(value))}"


def parse_cpu_to_cores(value: Optional[Union[str, float, int]]) -> Optional[float]:
    """Parse CPU value to cores."""
    if value is None:
        return None

    if isinstance(value, (int, float)):
        return float(value)

    if isinstance(value, str):
        if value.endswith("m"):
            return float(value[:-1]) / 1000
        return float(value)

    return None


def parse_memory_to_bytes(value: Optional[Union[str, float, int]]) -> Optional[float]:
    """Parse memory value to bytes."""
    if value is None:
        return None

    if isinstance(value, (int, float)):
        return float(value)

    if isinstance(value, str):
        if value.endswith("Mi"):
            return float(value[:-2]) * 1024 * 1024
        if value.endswith("Gi"):
            return float(value[:-2]) * 1024 * 1024 * 1024
        if value.endswith("Ki"):
            return float(value[:-2]) * 1024
        if value.endswith("m"):
            return float(value[:-1]) / 1000
        if value.endswith("M"):
            return float(value[:-1]) * 1000000
        if value.endswith("G"):
            return float(value[:-1]) * 1000000000
        return float(value)

    return None


def format_cpu_diff(current: Optional[float], recommended: Optional[float], pods: int) -> str:
    """Format CPU difference for pods."""
    if current is None or recommended is None:
        return "?"

    if isinstance(recommended, str) and recommended == "?":
        return "?"

    try:
        rec_val = float(recommended) if not isinstance(recommended, str) else parse_cpu_to_cores(recommended)
        if rec_val is None:
            return "?"

        diff = (rec_val - current) * pods
        millicores = int(round(diff * 1000))
        if millicores >= 0:
            return f"{millicores}m"
        else:
            return f"{millicores}m"
    except (ValueError, TypeError):
        return "?"


def format_memory_diff(current: Optional[float], recommended: Optional[float], pods: int) -> str:
    """Format memory difference for pods."""
    if current is None or recommended is None:
        return "?"

    if isinstance(recommended, str) and recommended == "?":
        return "?"

    try:
        rec_val = float(recommended) if not isinstance(recommended, str) else parse_memory_to_bytes(recommended)
        if rec_val is None:
            return "?"

        diff = (rec_val - current) * pods
        mebibytes = int(round(diff / (1024 * 1024)))
        if mebibytes >= 0:
            return f"{mebibytes}Mi"
        else:
            return f"{mebibytes}Mi"
    except (ValueError, TypeError):
        return "?"


def format_cpu_change(current: Optional[str], recommended: Any, pods: int) -> str:
    """Format CPU request/limit change string."""
    current_cores = parse_cpu_to_cores(current)
    rec_val = recommended.value if hasattr(recommended, 'value') else recommended

    if rec_val == "?" or rec_val is None:
        return f"{current} -> ?"

    try:
        rec_cores = float(rec_val)
    except (ValueError, TypeError):
        return f"{current} -> {rec_val}"

    # Calculate per-pod diff (use floor for negative, ceil for positive to match expected behavior)
    if current_cores is not None:
        diff_per_pod = rec_cores - current_cores
        diff_millicores = int(diff_per_pod * 1000)  # truncate, don't round
        if diff_millicores >= 0:
            diff_str = f"(+{diff_millicores}m)"
        else:
            diff_str = f"({diff_millicores}m)"
    else:
        diff_str = ""

    # Format current and recommended
    current_str = current if current else "?"
    rec_str = format_cpu_value(rec_cores)

    if diff_str:
        return f"{diff_str} {current_str} -> {rec_str}"
    return f"{current_str} -> {rec_str}"


def format_memory_change(current: Optional[str], recommended: Any, pods: int) -> str:
    """Format memory request/limit change string."""
    current_bytes = parse_memory_to_bytes(current)
    rec_val = recommended.value if hasattr(recommended, 'value') else recommended

    if rec_val == "?" or rec_val is None:
        return f"{current} -> ?"

    try:
        rec_bytes = float(rec_val)
    except (ValueError, TypeError):
        return f"{current} -> {rec_val}"

    # Calculate per-pod diff
    if current_bytes is not None:
        diff_per_pod = rec_bytes - current_bytes
        diff_mebibytes = int(round(diff_per_pod / (1024 * 1024)))
        if diff_mebibytes >= 0:
            diff_str = f"(+{diff_mebibytes}Mi)"
        else:
            diff_str = f"({diff_mebibytes}Mi)"
    else:
        diff_str = ""

    # Format current and recommended
    current_str = current if current else "?"
    rec_str = format_memory_value(rec_bytes)

    if diff_str:
        return f"{diff_str} {current_str} -> {rec_str}"
    return f"{current_str} -> {rec_str}"


def format_limit_change(current: Any, recommended: Any, is_memory: bool = False) -> str:
    """Format limit change string (no diff calculation).

    Args:
        current: Current limit value
        recommended: Recommended limit value
        is_memory: Whether this is a memory value (affects formatting)
    """
    rec_val = recommended.value if hasattr(recommended, 'value') else recommended

    current_str = str(current) if current is not None else "?"

    if rec_val is None:
        rec_str = "?"
    elif rec_val == "?":
        rec_str = "?"
    elif is_memory:
        try:
            rec_str = format_memory_value(float(rec_val))
        except (ValueError, TypeError):
            rec_str = str(rec_val)
    else:
        rec_str = str(rec_val)

    return f"{current_str} -> {rec_str}"


def csv_exporter(result: Result) -> str:
    """Export a result to CSV format.

    Args:
        result: The Result object to export

    Returns:
        CSV formatted string
    """
    output = io.StringIO()

    # Build headers based on config
    headers = []
    if result.config.show_cluster_name:
        headers.append("Cluster")
    headers.extend(["Namespace", "Name", "Pods", "Old Pods", "Type", "Container"])
    if getattr(result.config, 'show_severity', True):
        headers.append("Severity")
    headers.extend([
        "CPU Diff", "CPU Requests", "CPU Limits",
        "Memory Diff", "Memory Requests", "Memory Limits"
    ])

    writer = csv.DictWriter(output, fieldnames=headers)
    writer.writeheader()

    # Write rows
    for scan in result.scans:
        obj = scan.object
        rec = scan.recommended
        pods = obj.active_pods_count

        # Parse current allocations
        alloc = obj.allocations
        cpu_req = alloc.get("requests", {}).get("cpu")
        cpu_lim = alloc.get("limits", {}).get("cpu")
        mem_req = alloc.get("requests", {}).get("memory")
        mem_lim = alloc.get("limits", {}).get("memory")

        # Parse current values
        cpu_req_cores = parse_cpu_to_cores(cpu_req)
        mem_req_bytes = parse_memory_to_bytes(mem_req)

        # Get recommendations
        cpu_rec = rec.requests.get("cpu")
        mem_rec = rec.requests.get("memory")
        cpu_lim_rec = rec.limits.get("cpu")
        mem_lim_rec = rec.limits.get("memory")

        # Calculate diffs (total for all pods)
        cpu_diff = format_cpu_diff(
            cpu_req_cores,
            cpu_rec.value if cpu_rec else None,
            pods
        )
        mem_diff = format_memory_diff(
            mem_req_bytes,
            mem_rec.value if mem_rec else None,
            pods
        )

        row = {}
        if result.config.show_cluster_name:
            row["Cluster"] = obj.cluster
        row["Namespace"] = obj.namespace
        row["Name"] = obj.name
        row["Pods"] = str(pods)
        row["Old Pods"] = str(obj.deleted_pods_count)
        row["Type"] = obj.kind
        row["Container"] = obj.container

        if getattr(result.config, 'show_severity', True):
            row["Severity"] = scan.severity

        row["CPU Diff"] = cpu_diff
        row["CPU Requests"] = format_cpu_change(cpu_req, cpu_rec, pods)
        row["CPU Limits"] = format_limit_change(cpu_lim, cpu_lim_rec)
        row["Memory Diff"] = mem_diff
        row["Memory Requests"] = format_memory_change(mem_req, mem_rec, pods)
        row["Memory Limits"] = format_limit_change(mem_lim, mem_lim_rec, is_memory=True)

        writer.writerow(row)

    return output.getvalue()
