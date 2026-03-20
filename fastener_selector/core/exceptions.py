"""
Domain-specific exceptions for the fastener selection engine.
"""

from __future__ import annotations


class FastenerSelectorError(Exception):
    """Base exception for the fastener_selector package."""


class InvalidDiameterError(FastenerSelectorError):
    """Raised when the requested nominal diameter is not available in the series."""

    def __init__(self, diameter: float, series: str) -> None:
        super().__init__(
            f"Nominal diameter {diameter} mm is not available in the '{series}' thread series."
        )


class InvalidGradeError(FastenerSelectorError):
    """Raised when the requested property class or grade is not recognised."""

    def __init__(self, grade: str, standard: str) -> None:
        super().__init__(
            f"Property class / grade '{grade}' is not defined in standard '{standard}'."
        )


class InsufficientCapacityError(FastenerSelectorError):
    """Raised when no candidate fastener meets the specified load requirements."""

    def __init__(self, load_description: str) -> None:
        super().__init__(
            f"No fastener candidate satisfies the required load: {load_description}"
        )


class IncompatibleMaterialError(FastenerSelectorError):
    """Raised when the bolt and nut materials are not compatible (e.g., galling risk)."""

    def __init__(self, bolt_material: str, nut_material: str) -> None:
        super().__init__(
            f"Material combination bolt={bolt_material} / nut={nut_material} "
            "presents unacceptable galling or corrosion risk."
        )


class CorrosionEnvironmentError(FastenerSelectorError):
    """Raised when the selected material / coating is inadequate for the environment."""

    def __init__(self, material: str, corrosion_category: str) -> None:
        super().__init__(
            f"Material '{material}' is not suitable for corrosion category '{corrosion_category}'."
        )


class ThreadMismatchError(FastenerSelectorError):
    """Raised when bolt and nut thread specifications do not match."""

    def __init__(self, bolt_thread: str, nut_thread: str) -> None:
        super().__init__(
            f"Thread mismatch: bolt '{bolt_thread}' cannot be paired with nut '{nut_thread}'."
        )


class NegativeOrZeroValueError(FastenerSelectorError):
    """Raised when a physically meaningless non-positive value is supplied."""

    def __init__(self, parameter: str, value: float) -> None:
        super().__init__(
            f"Parameter '{parameter}' must be positive; received {value}."
        )
