"""
provenance_manager.py

Creates standardized provenance metadata for canonical ENC feature records.

Provenance means:
    Where did this feature come from?
    What format was it ingested from?
    Which ingestion layer version processed it?
    Which upstream parser produced it?
"""

from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Optional


class ProvenanceManager:
    """
    Builds provenance dictionaries for canonical feature records.
    """

    def __init__(
        self,
        source_type: str = "S-57",
        source_format: str = "GeoJSON",
        source_system: str = "enc_parser_geojson",
        ingestion_layer: str = "enc_geojson_ingestion_layer",
        ingestion_version: str = "0.1.0",
    ) -> None:
        self.source_type = source_type
        self.source_format = source_format
        self.source_system = source_system
        self.ingestion_layer = ingestion_layer
        self.ingestion_version = ingestion_version

    def build_provenance(
        self,
        source_file: Optional[str] = None,
        source_layer: Optional[str] = None,
        source_cell: Optional[str] = None,
        extra_metadata: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """
        Build standardized provenance metadata.

        Args:
            source_file:
                Name or path of the GeoJSON file being ingested.

            source_layer:
                Optional ENC/S-57 layer name.

            source_cell:
                Optional ENC cell name.

            extra_metadata:
                Optional additional metadata to preserve.

        Returns:
            Provenance dictionary.
        """

        provenance = {
            "source_type": self.source_type,
            "source_format": self.source_format,
            "source_system": self.source_system,
            "ingestion_layer": self.ingestion_layer,
            "ingestion_version": self.ingestion_version,
            "source_file": source_file,
            "source_filename": self._extract_filename(source_file),
            "source_layer": source_layer,
            "source_cell": source_cell,
            "processed_at_utc": self._current_utc_timestamp(),
            "extra_metadata": extra_metadata or {},
        }

        return provenance

    def build_from_feature(
        self,
        raw_feature: Dict[str, Any],
        source_file: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Build provenance using both explicit source_file and available feature properties.

        This method attempts to infer common ENC/parser metadata from properties.
        """

        if not isinstance(raw_feature, dict):
            raise ValueError("raw_feature must be a dictionary.")

        properties = raw_feature.get("properties", {})

        if properties is None:
            properties = {}

        if not isinstance(properties, dict):
            raise ValueError("raw_feature properties must be a dictionary.")

        source_layer = (
            properties.get("layer")
            or properties.get("Layer")
            or properties.get("layer_name")
            or properties.get("source_layer")
        )

        source_cell = (
            properties.get("cell")
            or properties.get("Cell")
            or properties.get("cell_name")
            or properties.get("source_cell")
            or properties.get("DSNM")
        )

        extra_metadata = {}

        for key in ["RCID", "LNAM", "FID", "OBJL"]:
            if key in properties:
                extra_metadata[key] = properties[key]

        return self.build_provenance(
            source_file=source_file,
            source_layer=source_layer,
            source_cell=source_cell,
            extra_metadata=extra_metadata,
        )

    def _extract_filename(self, source_file: Optional[str]) -> Optional[str]:
        """
        Extract filename from a path-like string.
        """

        if source_file is None:
            return None

        return Path(source_file).name

    def _current_utc_timestamp(self) -> str:
        """
        Return current UTC timestamp in ISO 8601 format.
        """

        return datetime.now(timezone.utc).isoformat()