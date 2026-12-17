"""Meteorological drought indices and event extraction (independent of vegetation response)."""

from .events import DroughtEvent, extract_events, forecast_origin
from .spi import LookAheadError, fit_gamma_reference, spi, spi_origin_safe, spi_rolling_origin_safe

__all__ = ["spi", "fit_gamma_reference", "spi_origin_safe", "spi_rolling_origin_safe", "LookAheadError",
           "DroughtEvent", "extract_events", "forecast_origin"]
