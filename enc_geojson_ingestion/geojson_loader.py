"""
geojson_loader.py

Loads GeoJSON files produced by the upstream enc_parser_geojson package.

This module only handles file loading and basic GeoJSON structure validation.
It does not perform semantic mapping or feature normalization.
"""

import json
from pathlib import Path
from typing import Any, Dict, List


class GeoJSONLoader:
    """
    Loads and validates GeoJSON files.
    """

    def load(self, filepath: str) -> Dict[str, Any]:
        """
        Load a GeoJSON file from disk.

        Args:
            filepath: Path to the GeoJSON file.

        Returns:
            GeoJSON content as a Python dictionary.

        Raises:
            FileNotFoundError: If the file does not exist.
            ValueError: If the file is not valid JSON or not valid GeoJSON.
        """

        path = Path(filepath)

        if not path.exists():
            raise FileNotFoundError(f"GeoJSON file not found: {filepath}")

        if not path.is_file():
            raise ValueError(f"Path is not a file: {filepath}")

        try:
            with path.open("r", encoding="utf-8") as file:
                data = json.load(file)
        except json.JSONDecodeError as exc:
            raise ValueError(f"Invalid JSON file: {filepath}") from exc

        self.validate_geojson(data)

        return data

    def validate_geojson(self, data: Dict[str, Any]) -> bool:
        """
        Validate that the loaded object follows minimum GeoJSON FeatureCollection structure.

        Args:
            data: Loaded GeoJSON dictionary.

        Returns:
            True if valid.

        Raises:
            ValueError: If required GeoJSON fields are missing or invalid.
        """

        if not isinstance(data, dict):
            raise ValueError("GeoJSON data must be a dictionary.")

        if data.get("type") != "FeatureCollection":
            raise ValueError("GeoJSON must have type 'FeatureCollection'.")

        if "features" not in data:
            raise ValueError("GeoJSON must contain a 'features' key.")

        if not isinstance(data["features"], list):
            raise ValueError("GeoJSON 'features' must be a list.")

        for index, feature in enumerate(data["features"]):
            self.validate_feature(feature, index)

        return True

    def validate_feature(self, feature: Dict[str, Any], index: int = 0) -> bool:
        """
        Validate a single GeoJSON feature.

        Args:
            feature: A GeoJSON feature dictionary.
            index: Feature index, used for error messages.

        Returns:
            True if valid.

        Raises:
            ValueError: If the feature is invalid.
        """

        if not isinstance(feature, dict):
            raise ValueError(f"Feature at index {index} must be a dictionary.")

        if feature.get("type") != "Feature":
            raise ValueError(f"Feature at index {index} must have type 'Feature'.")

        if "geometry" not in feature:
            raise ValueError(f"Feature at index {index} must contain 'geometry'.")

        if "properties" not in feature:
            raise ValueError(f"Feature at index {index} must contain 'properties'.")

        if not isinstance(feature["properties"], dict):
            raise ValueError(f"Feature properties at index {index} must be a dictionary.")

        return True

    def get_features(self, geojson_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Extract the feature list from valid GeoJSON data.

        Args:
            geojson_data: A valid GeoJSON dictionary.

        Returns:
            List of GeoJSON feature dictionaries.
        """

        self.validate_geojson(geojson_data)
        return geojson_data["features"]