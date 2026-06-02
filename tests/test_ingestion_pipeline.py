import csv
import json
import pytest

from enc_geojson_ingestion.ingestion_pipeline import IngestionPipeline


def create_test_s57_catalogs(tmp_path):
    object_classes_path = tmp_path / "s57objectclasses.csv"
    attributes_path = tmp_path / "s57attributes.csv"

    object_rows = [
        {
            "Code": "5",
            "ObjectClass": "Beacon, lateral",
            "Acronym": "BCNLAT",
            "Attribute_A": "BCNSHP;CATLAM;COLOUR;COLPAT;OBJNAM;STATUS;",
            "Attribute_B": "INFORM;NINFOM;SCAMIN;",
            "Attribute_C": "RECDAT;RECIND;SORDAT;SORIND;",
            "Class": "F",
            "Primitives": "Point;",
        },
        {
            "Code": "43",
            "ObjectClass": "Depth area",
            "Acronym": "DEPARE",
            "Attribute_A": "DRVAL1;DRVAL2;QUASOU;SOUACC;",
            "Attribute_B": "INFORM;NINFOM;SCAMIN;",
            "Attribute_C": "RECDAT;RECIND;SORDAT;SORIND;",
            "Class": "G",
            "Primitives": "Area;",
        },
    ]

    attribute_rows = [
        {
            "Code": "7",
            "Attribute": "Colour",
            "Acronym": "COLOUR",
            "Attributetype": "L",
            "Class": "F",
        },
        {
            "Code": "38",
            "Attribute": "Category of lateral mark",
            "Acronym": "CATLAM",
            "Attributetype": "E",
            "Class": "F",
        },
        {
            "Code": "87",
            "Attribute": "Object name",
            "Acronym": "OBJNAM",
            "Attributetype": "S",
            "Class": "F",
        },
        {
            "Code": "174",
            "Attribute": "Value 1 of depth range",
            "Acronym": "DRVAL1",
            "Attributetype": "F",
            "Class": "F",
        },
        {
            "Code": "175",
            "Attribute": "Value 2 of depth range",
            "Acronym": "DRVAL2",
            "Attributetype": "F",
            "Class": "F",
        },
    ]

    with object_classes_path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=[
                "Code",
                "ObjectClass",
                "Acronym",
                "Attribute_A",
                "Attribute_B",
                "Attribute_C",
                "Class",
                "Primitives",
            ],
        )
        writer.writeheader()
        writer.writerows(object_rows)

    with attributes_path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=[
                "Code",
                "Attribute",
                "Acronym",
                "Attributetype",
                "Class",
            ],
        )
        writer.writeheader()
        writer.writerows(attribute_rows)

    return object_classes_path, attributes_path


def create_sample_geojson_file(tmp_path, filename="sample.geojson"):
    geojson_data = {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "geometry": {
                    "type": "Point",
                    "coordinates": [-70.812, 43.071],
                },
                "properties": {
                    "OBJL": "BCNLAT",
                    "LNAM": "feature_001",
                    "COLOUR": "3",
                    "CATLAM": "1",
                    "OBJNAM": "Test beacon",
                },
            },
            {
                "type": "Feature",
                "geometry": {
                    "type": "Polygon",
                    "coordinates": [
                        [
                            [-70.0, 43.0],
                            [-70.1, 43.0],
                            [-70.1, 43.1],
                            [-70.0, 43.1],
                            [-70.0, 43.0],
                        ]
                    ],
                },
                "properties": {
                    "OBJL": "DEPARE",
                    "LNAM": "feature_002",
                    "DRVAL1": 0,
                    "DRVAL2": 10,
                },
            },
        ],
    }

    file_path = tmp_path / filename

    with file_path.open("w", encoding="utf-8") as file:
        json.dump(geojson_data, file)

    return file_path


def create_pipeline(tmp_path):
    object_path, attribute_path = create_test_s57_catalogs(tmp_path)

    return IngestionPipeline(
        object_classes_csv_path=str(object_path),
        attributes_csv_path=str(attribute_path),
    )


def test_run_to_dict_returns_canonical_collection(tmp_path):
    pipeline = create_pipeline(tmp_path)
    input_path = create_sample_geojson_file(tmp_path)

    result = pipeline.run_to_dict(str(input_path))

    assert result["type"] == "CanonicalFeatureCollection"
    assert result["feature_count"] == 2
    assert len(result["features"]) == 2

    assert result["features"][0]["feature_id"] == "feature_001"
    assert result["features"][0]["object_class"]["label"] == "Beacon, lateral"
    assert result["features"][0]["attributes"]["COLOUR"]["attribute"]["label"] == "Colour"

    assert result["features"][1]["feature_id"] == "feature_002"
    assert result["features"][1]["object_class"]["label"] == "Depth area"
    assert result["features"][1]["attributes"]["DRVAL1"]["attribute"]["label"] == "Value 1 of depth range"


def test_run_exports_canonical_json_file(tmp_path):
    pipeline = create_pipeline(tmp_path)

    input_path = create_sample_geojson_file(tmp_path)
    output_path = tmp_path / "output" / "sample_canonical.json"

    exported_path = pipeline.run(
        input_geojson_path=str(input_path),
        output_json_path=str(output_path),
    )

    assert exported_path.exists()

    with exported_path.open("r", encoding="utf-8") as file:
        loaded = json.load(file)

    assert loaded["type"] == "CanonicalFeatureCollection"
    assert loaded["feature_count"] == 2
    assert loaded["features"][0]["feature_id"] == "feature_001"


def test_run_directory_processes_multiple_geojson_files(tmp_path):
    pipeline = create_pipeline(tmp_path)

    input_dir = tmp_path / "input"
    output_dir = tmp_path / "output"

    input_dir.mkdir()

    create_sample_geojson_file(input_dir, filename="sample_1.geojson")
    create_sample_geojson_file(input_dir, filename="sample_2.geojson")

    output_paths = pipeline.run_directory(
        input_directory=str(input_dir),
        output_directory=str(output_dir),
    )

    assert len(output_paths) == 2

    for path in output_paths:
        assert path.exists()
        assert path.name.endswith("_canonical.json")


def test_run_directory_empty_directory_returns_empty_list(tmp_path):
    pipeline = create_pipeline(tmp_path)

    input_dir = tmp_path / "empty_input"
    output_dir = tmp_path / "output"

    input_dir.mkdir()

    output_paths = pipeline.run_directory(
        input_directory=str(input_dir),
        output_directory=str(output_dir),
    )

    assert output_paths == []


def test_run_directory_missing_directory_raises_file_not_found_error(tmp_path):
    pipeline = create_pipeline(tmp_path)

    missing_dir = tmp_path / "missing_input"
    output_dir = tmp_path / "output"

    with pytest.raises(FileNotFoundError):
        pipeline.run_directory(
            input_directory=str(missing_dir),
            output_directory=str(output_dir),
        )


def test_run_directory_rejects_file_as_input_directory(tmp_path):
    pipeline = create_pipeline(tmp_path)

    input_file = create_sample_geojson_file(tmp_path)
    output_dir = tmp_path / "output"

    with pytest.raises(ValueError, match="Input path is not a directory"):
        pipeline.run_directory(
            input_directory=str(input_file),
            output_directory=str(output_dir),
        )