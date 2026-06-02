"""
ingestion_pipeline.py

Orchestrates the full ENC GeoJSON ingestion workflow.

Input:
    Raw GeoJSON file from enc_parser_geojson

Output:
    Canonical semantically enriched JSON feature collection
"""

from pathlib import Path
from typing import Any, Dict, List, Optional

from enc_geojson_ingestion.geojson_loader import GeoJSONLoader
from enc_geojson_ingestion.semantic_mapper import SemanticMapper
from enc_geojson_ingestion.feature_normalizer import FeatureNormalizer
from enc_geojson_ingestion.json_exporter import JSONExporter


class IngestionPipeline:
    """
    End-to-end ingestion pipeline.

    Steps:
        1. Load raw GeoJSON
        2. Extract raw features
        3. Normalize each feature
        4. Export canonical feature collection
    """

    def __init__(
        self,
        object_classes_csv_path: str = "mappings/s57objectclasses.csv",
        attributes_csv_path: str = "mappings/s57attributes.csv",
        ingestion_version: str = "0.1.0",
    ) -> None:
        self.loader = GeoJSONLoader()

        self.semantic_mapper = SemanticMapper(
            object_classes_csv_path=object_classes_csv_path,
            attributes_csv_path=attributes_csv_path,
        )

        self.normalizer = FeatureNormalizer(
            semantic_mapper=self.semantic_mapper,
            ingestion_version=ingestion_version,
        )

        self.exporter = JSONExporter()

    def run(
        self,
        input_geojson_path: str,
        output_json_path: str,
    ) -> Path:
        """
        Run the full ingestion pipeline on one GeoJSON file.

        Args:
            input_geojson_path:
                Path to raw GeoJSON file.

            output_json_path:
                Path where canonical output JSON should be saved.

        Returns:
            Path to exported canonical JSON file.
        """

        geojson_data = self.loader.load(input_geojson_path)
        raw_features = self.loader.get_features(geojson_data)

        normalized_features = self.normalizer.normalize_features(
            raw_features,
            source_file=input_geojson_path,
        )

        return self.exporter.export_feature_collection(
            features=normalized_features,
            output_path=output_json_path,
        )

    def run_to_dict(
        self,
        input_geojson_path: str,
    ) -> Dict[str, Any]:
        """
        Run the ingestion pipeline but return the canonical collection as a dict
        instead of writing it to disk.

        Useful for testing, debugging, and notebooks.
        """

        geojson_data = self.loader.load(input_geojson_path)
        raw_features = self.loader.get_features(geojson_data)

        normalized_features = self.normalizer.normalize_features(
            raw_features,
            source_file=input_geojson_path,
        )

        return {
            "type": "CanonicalFeatureCollection",
            "feature_count": len(normalized_features),
            "features": normalized_features,
        }

    def run_directory(
        self,
        input_directory: str,
        output_directory: str,
        input_suffix: str = ".geojson",
        recursive: bool = False,
    ) -> List[Path]:
        """
        Run the ingestion pipeline on GeoJSON files inside a directory.

        If recursive=False:
            Processes only files directly inside input_directory.

        If recursive=True:
            Processes GeoJSON files inside nested case folders and preserves
            the relative folder structure in output_directory.
        """

        input_dir = Path(input_directory)
        output_dir = Path(output_directory)

        if not input_dir.exists():
            raise FileNotFoundError(f"Input directory not found: {input_directory}")

        if not input_dir.is_dir():
            raise ValueError(f"Input path is not a directory: {input_directory}")

        output_dir.mkdir(parents=True, exist_ok=True)

        output_paths: List[Path] = []

        if recursive:
            input_paths = sorted(input_dir.rglob(f"*{input_suffix}"))
        else:
            input_paths = sorted(input_dir.glob(f"*{input_suffix}"))

        for input_path in input_paths:
            relative_path = input_path.relative_to(input_dir)
            relative_parent = relative_path.parent

            case_output_dir = output_dir / relative_parent
            case_output_dir.mkdir(parents=True, exist_ok=True)

            output_path = case_output_dir / f"{input_path.stem}_canonical.json"

            exported_path = self.run(
                input_geojson_path=str(input_path),
                output_json_path=str(output_path),
            )

            output_paths.append(exported_path)

        return output_paths