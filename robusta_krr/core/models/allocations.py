"""Resource allocation models."""

import re
from enum import Enum
from typing import Any, Dict, Optional, Union


class ResourceType(str, Enum):
    """Type of resource (CPU or Memory)."""

    CPU = "cpu"
    Memory = "memory"


def parse_cpu_value(value: Optional[Union[str, int, float]]) -> Optional[float]:
    """Parse a CPU value to cores (float).

    Args:
        value: CPU value in various formats (e.g., "500m", "0.5", 0.5)

    Returns:
        CPU value in cores as float, or None if value is None
    """
    if value is None:
        return None

    if isinstance(value, (int, float)):
        return float(value)

    value_str = str(value).strip()
    if not value_str:
        return None

    # Handle millicore format (e.g., "500m" = 0.5 cores)
    if value_str.endswith("m"):
        try:
            return float(value_str[:-1]) / 1000
        except ValueError:
            return None

    # Try to parse as float directly
    try:
        return float(value_str)
    except ValueError:
        return None


def parse_memory_value(value: Optional[Union[str, int, float]]) -> Optional[float]:
    """Parse a memory value to bytes (float).

    Args:
        value: Memory value in various formats (e.g., "128Mi", "1G", 1024)

    Returns:
        Memory value in bytes as float, or None if value is None
    """
    if value is None:
        return None

    if isinstance(value, (int, float)):
        return float(value)

    value_str = str(value).strip()
    if not value_str:
        return None

    # Define unit multipliers
    # Binary units (powers of 1024)
    binary_units = {
        "Ki": 1024,
        "Mi": 1024**2,
        "Gi": 1024**3,
        "Ti": 1024**4,
        "Pi": 1024**5,
        "Ei": 1024**6,
    }

    # Decimal units (powers of 1000)
    decimal_units = {
        "k": 1000,
        "K": 1000,
        "M": 1000**2,
        "G": 1000**3,
        "T": 1000**4,
        "P": 1000**5,
        "E": 1000**6,
    }

    # Handle milli-units (e.g., "128974848000m" = 128974848 bytes)
    if value_str.endswith("m"):
        try:
            return float(value_str[:-1]) / 1000
        except ValueError:
            pass

    # Try binary units first (they are longer and more specific)
    for unit, multiplier in binary_units.items():
        if value_str.endswith(unit):
            try:
                return float(value_str[: -len(unit)]) * multiplier
            except ValueError:
                return None

    # Try decimal units
    for unit, multiplier in decimal_units.items():
        if value_str.endswith(unit):
            try:
                return float(value_str[: -len(unit)]) * multiplier
            except ValueError:
                return None

    # Try to parse as float directly (handles scientific notation like "128974848e0")
    try:
        return float(value_str)
    except ValueError:
        return None


def parse_resource_value(
    resource_type: ResourceType, value: Optional[Union[str, int, float]]
) -> Optional[float]:
    """Parse a resource value based on its type.

    Args:
        resource_type: Type of resource (CPU or Memory)
        value: Resource value to parse

    Returns:
        Parsed value as float, or None if value is None
    """
    if resource_type == ResourceType.CPU:
        return parse_cpu_value(value)
    else:
        return parse_memory_value(value)


class ResourceAllocations:
    """Resource allocations container."""

    def __init__(
        self,
        requests: Dict[Any, Optional[Union[str, int, float]]],
        limits: Dict[Any, Optional[Union[str, int, float]]],
        info: Optional[Dict] = None,
    ):
        """Initialize resource allocations.

        Args:
            requests: Dictionary mapping resource types to request values
            limits: Dictionary mapping resource types to limit values
            info: Optional additional info dictionary
        """
        self._requests: Dict[ResourceType, Optional[float]] = {}
        self._limits: Dict[ResourceType, Optional[float]] = {}
        self.info = info or {}

        # Parse requests
        for resource_type, value in requests.items():
            if isinstance(resource_type, str):
                resource_type = ResourceType(resource_type)
            self._requests[resource_type] = parse_resource_value(resource_type, value)

        # Parse limits
        for resource_type, value in limits.items():
            if isinstance(resource_type, str):
                resource_type = ResourceType(resource_type)
            self._limits[resource_type] = parse_resource_value(resource_type, value)

    @property
    def requests(self) -> Dict[ResourceType, Optional[float]]:
        """Get parsed request values."""
        return self._requests

    @property
    def limits(self) -> Dict[ResourceType, Optional[float]]:
        """Get parsed limit values."""
        return self._limits
