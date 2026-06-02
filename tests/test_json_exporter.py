import json
import pytest

from enc_geojson_ingestion.json_exporter import JSONExporter


def test_export_single_dictionary(tmp_path):
    exporter = JSONExporter()

    data = {
        "feature_id": "feature_001",
        "source": "ENC",
    }

    output_path = tmp_path / "feature.json"

    result_path = exporter.export(data, str(output_path))

    assert result_path.exists()

    with result_path.open("r", encoding="utf-8") as file:
        loaded = json.load(file)

    assert loaded == data


def test_export_list_of_dictionaries(tmp_path):
    exporter = JSONExporter()

    data = [
        {
            "feature_id": "feature_001",
            "source": "ENC",
        },
        {
            "feature_id": "feature_002",
            "source": "ENC",
        },
    ]

    output_path = tmp_path / "features.json"

    result_path = exporter.export(data, str(output_path))

    assert result_path.exists()

    with result_path.open("r", encoding="utf-8") as file:
        loaded = json.load(file)

    assert loaded == data


def test_export_creates_parent_directory(tmp_path):
    exporter = JSONExporter()

    data = {
        "feature_id": "feature_001",
    }

    output_path = tmp_path / "nested" / "directory" / "feature.json"

    result_path = exporter.export(data, str(output_path))

    assert result_path.exists()
    assert result_path.parent.exists()


def test_export_rejects_invalid_data_type(tmp_path):
    exporter = JSONExporter()

    output_path = tmp_path / "invalid.json"

    with pytest.raises(ValueError, match="Export data must be a dictionary or a list"):
        exporter.export("not valid export data", str(output_path))


def test_export_feature_collection(tmp_path):
    exporter = JSONExporter()

    features = [
        {
            "feature_id": "feature_001",
            "source": "ENC",
        },
        {
            "feature_id": "feature_002",
            "source": "ENC",
        },
    ]

    output_path = tmp_path / "canonical_feature_collection.json"

    result_path = exporter.export_feature_collection(features, str(output_path))

    assert result_path.exists()

    with result_path.open("r", encoding="utf-8") as file:
        loaded = json.load(file)

    assert loaded["type"] == "CanonicalFeatureCollection"
    assert loaded["feature_count"] == 2
    assert loaded["features"] == features


def test_export_feature_collection_rejects_non_list(tmp_path):
    exporter = JSONExporter()

    output_path = tmp_path / "collection.json"

    with pytest.raises(ValueError, match="features must be a list"):
        exporter.export_feature_collection({"not": "a list"}, str(output_path))


def test_load_exported_json(tmp_path):
    exporter = JSONExporter()

    data = {
        "feature_id": "feature_001",
        "source": "ENC",
    }

    output_path = tmp_path / "feature.json"

    exporter.export(data, str(output_path))

    loaded = exporter.load_exported_json(str(output_path))

    assert loaded == data


def test_load_exported_json_missing_file_raises_file_not_found_error():
    exporter = JSONExporter()

    with pytest.raises(FileNotFoundError):
        exporter.load_exported_json("missing_file.json")