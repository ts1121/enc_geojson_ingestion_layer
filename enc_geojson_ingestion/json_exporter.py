"""
json_exporter.py

Exports canonical ENC feature records to JSON files.

This module is responsible only for writing already-normalized data
to disk. It does not perform loading, semantic mapping, or normalization.
"""

import json
from pathlib import Path
from typing import Any, Dict, List, Union


class JSONExporter:
    """
    Saves canonical feature records to local JSON files.
    """

    def export(
        self,
        data: Union[Dict[str, Any], List[Dict[str, Any]]],
        output_path: str,
        indent: int = 2,
    ) -> Path:
        """
        Export a dictionary or list of dictionaries to a JSON file.

        Args:
            data:
                Canonical feature dictionary or list of canonical feature dictionaries.

            output_path:
                Destination JSON file path.

            indent:
                JSON indentation level.

        Returns:
            Path to the exported JSON file.
        """

        self._validate_export_data(data)

        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)

        with path.open("w", encoding="utf-8") as file:
            json.dump(data, file, indent=indent, ensure_ascii=False)

        return path

    def export_feature_collection(
        self,
        features: List[Dict[str, Any]],
        output_path: str,
        indent: int = 2,
    ) -> Path:
        """
        Export normalized features wrapped in a canonical collection object.
        """

        if not isinstance(features, list):
            raise ValueError("features must be a list.")

        collection = {
            "type": "CanonicalFeatureCollection",
            "feature_count": len(features),
            "features": features,
        }

        return self.export(collection, output_path, indent=indent)

    def load_exported_json(self, filepath: str) -> Any:
        """
        Load an exported JSON file back from disk.

        Useful for testing and validation.
        """

        path = Path(filepath)

        if not path.exists():
            raise FileNotFoundError(f"JSON file not found: {filepath}")

        with path.open("r", encoding="utf-8") as file:
            return json.load(file)

    def _validate_export_data(
        self,
        data: Union[Dict[str, Any], List[Dict[str, Any]]],
    ) -> None:
        """
        Validate that export data is JSON-object-like.
        """

        if not isinstance(data, (dict, list)):
            raise ValueError("Export data must be a dictionary or a list.")