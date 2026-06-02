"""
examples/run_ingestion.py

Example script showing how to run the ingestion pipeline from Python.
"""

from enc_geojson_ingestion.ingestion_pipeline import IngestionPipeline


def main() -> None:
    input_geojson_path = "data/input/raw_geojson/sample.geojson"
    output_json_path = "data/output/canonical_json/sample_canonical.json"

    pipeline = IngestionPipeline(
        object_classes_csv_path="mappings/s57objectclasses.csv",
        attributes_csv_path="mappings/s57attributes.csv",
    )

    exported_path = pipeline.run(
        input_geojson_path=input_geojson_path,
        output_json_path=output_json_path,
    )

    print(f"Canonical JSON exported to: {exported_path}")


if __name__ == "__main__":
    main()