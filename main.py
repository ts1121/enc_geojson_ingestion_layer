"""
main.py

Command-line entry point for enc_geojson_ingestion_layer.

Single file:
    python main.py --input data/input/raw_geojson/sample.geojson --output data/output/canonical_json/sample_canonical.json

Directory:
    python main.py --input-dir data/input/raw_geojson --output-dir data/output/canonical_json

Recursive directory:
    python main.py --input-dir data/input/raw_geojson --output-dir data/output/canonical_json --recursive
"""

import argparse

from enc_geojson_ingestion.ingestion_pipeline import IngestionPipeline


def main() -> None:
    parser = argparse.ArgumentParser(
        description=(
            "Ingest ENC parser GeoJSON output into canonical "
            "semantically grounded JSON."
        )
    )

    parser.add_argument(
        "--input",
        type=str,
        help="Path to a single raw GeoJSON input file.",
    )

    parser.add_argument(
        "--output",
        type=str,
        help="Path to a single canonical JSON output file.",
    )

    parser.add_argument(
        "--input-dir",
        type=str,
        help="Directory containing raw GeoJSON files.",
    )

    parser.add_argument(
        "--output-dir",
        type=str,
        help="Directory where canonical JSON files should be saved.",
    )

    parser.add_argument(
        "--recursive",
        action="store_true",
        help="Recursively process GeoJSON files inside nested folders.",
    )

    parser.add_argument(
        "--object-catalog",
        type=str,
        default="mappings/s57objectclasses.csv",
        help="Path to GDAL S-57 object classes CSV catalog.",
    )

    parser.add_argument(
        "--attribute-catalog",
        type=str,
        default="mappings/s57attributes.csv",
        help="Path to GDAL S-57 attributes CSV catalog.",
    )

    args = parser.parse_args()

    pipeline = IngestionPipeline(
        object_classes_csv_path=args.object_catalog,
        attributes_csv_path=args.attribute_catalog,
    )

    if args.input and args.output:
        exported_path = pipeline.run(
            input_geojson_path=args.input,
            output_json_path=args.output,
        )

        print(f"Canonical JSON exported to: {exported_path}")
        return

    if args.input_dir and args.output_dir:
        exported_paths = pipeline.run_directory(
            input_directory=args.input_dir,
            output_directory=args.output_dir,
            recursive=args.recursive,
        )

        print(f"Processed {len(exported_paths)} GeoJSON file(s).")

        for path in exported_paths:
            print(f"Exported: {path}")

        return

    parser.error(
        "Provide either --input and --output for single-file mode, "
        "or --input-dir and --output-dir for directory mode."
    )


if __name__ == "__main__":
    main()