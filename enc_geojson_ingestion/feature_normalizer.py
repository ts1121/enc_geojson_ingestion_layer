"""
feature_normalizer.py

Converts one raw GeoJSON feature into one canonical ENC feature record.

Input:
    Raw GeoJSON Feature produced by enc_parser_geojson

Output:
    Canonical semantically enriched feature dictionary

This module uses:
    - schema.py for canonical structure validation
    - semantic_mapper.py for S-57 object/attribute mapping
"""

import hashlib
import json
from typing import Any, Dict, Optional

from enc_geojson_ingestion.schema import validate_canonical_feature
from enc_geojson_ingestion.semantic_mapper import SemanticMapper


class FeatureNormalizer:
    """
    Normalizes raw GeoJSON features into canonical ENC feature records.
    """

    def __init__(
        self,
        semantic_mapper: SemanticMapper,
        source: str = "ENC",
        ingestion_version: str = "0.1.0",
    ) -> None:
        self.semantic_mapper = semantic_mapper
        self.source = source
        self.ingestion_version = ingestion_version

    def normalize_feature(
        self,
        raw_feature: Dict[str, Any],
        source_file: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Normalize a single raw GeoJSON feature.

        Args:
            raw_feature:
                A GeoJSON Feature dictionary.

            source_file:
                Optional source GeoJSON filename for provenance.

        Returns:
            Canonical feature dictionary.

        Raises:
            ValueError:
                If the raw feature is structurally invalid.
        """

        self._validate_raw_feature(raw_feature)

        properties = raw_feature.get("properties", {})
        geometry = raw_feature.get("geometry")

        feature_id = self._extract_feature_id(raw_feature)
        mapped_properties = self.semantic_mapper.map_feature_properties(properties)

        canonical_feature = {
            "feature_id": feature_id,
            "source": self.source,
            "object_class": mapped_properties["object_class"],
            "geometry": geometry,
            "attributes": mapped_properties["attributes"],
            "provenance": {
                "source_type": "S-57",
                "source_format": "GeoJSON",
                "source_file": source_file,
                "ingestion_version": self.ingestion_version,
            },
        }

        if not validate_canonical_feature(canonical_feature):
            raise ValueError(
                "Normalized feature does not match canonical schema. "
                f"feature_id={feature_id}, "
                f"source_file={source_file}, "
                f"geometry_type={type(geometry).__name__}"
            )

        return canonical_feature

    def normalize_features(
        self,
        raw_features: list[Dict[str, Any]],
        source_file: Optional[str] = None,
    ) -> list[Dict[str, Any]]:
        """
        Normalize a list of raw GeoJSON features.
        """

        if not isinstance(raw_features, list):
            raise ValueError("raw_features must be a list.")

        return [
            self.normalize_feature(feature, source_file=source_file)
            for feature in raw_features
        ]

    def _validate_raw_feature(self, raw_feature: Dict[str, Any]) -> None:
        """
        Validate minimum raw GeoJSON Feature structure.
        """

        if not isinstance(raw_feature, dict):
            raise ValueError("Raw feature must be a dictionary.")

        if raw_feature.get("type") != "Feature":
            raise ValueError("Raw feature must have type 'Feature'.")

        if "geometry" not in raw_feature:
            raise ValueError("Raw feature must contain 'geometry'.")

        if "properties" not in raw_feature:
            raise ValueError("Raw feature must contain 'properties'.")

        if not isinstance(raw_feature["properties"], dict):
            raise ValueError("Raw feature properties must be a dictionary.")

    def _extract_feature_id(self, raw_feature: Dict[str, Any]) -> str:
        """
        Extract a stable feature identifier.

        Priority:
            1. feature["id"]
            2. properties["LNAM"]
            3. properties["RCID"]
            4. properties["FID"]
            5. deterministic hash of full feature
        """

        properties = raw_feature.get("properties", {})

        candidate_ids = [
            raw_feature.get("id"),
            properties.get("LNAM"),
            properties.get("RCID"),
            properties.get("FID"),
            properties.get("fid"),
        ]

        for candidate in candidate_ids:
            if candidate is not None and str(candidate).strip() != "":
                return str(candidate).strip()

        return self._generate_deterministic_feature_id(raw_feature)

    def _generate_deterministic_feature_id(self, raw_feature: Dict[str, Any]) -> str:
        """
        Generate a deterministic fallback ID based on feature content.
        """

        feature_string = json.dumps(
            raw_feature,
            sort_keys=True,
            default=str,
        )

        digest = hashlib.sha1(feature_string.encode("utf-8")).hexdigest()

        return f"generated_{digest[:16]}"