import json
import pytest

from enc_geojson_ingestion.geojson_loader import GeoJSONLoader


def test_load_valid_geojson(tmp_path):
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
                    "OBJL": "BOYLAT",
                    "COLOUR": "3",
                },
            }
        ],
    }

    file_path = tmp_path / "sample.geojson"

    with file_path.open("w", encoding="utf-8") as file:
        json.dump(geojson_data, file)

    loader = GeoJSONLoader()
    loaded_data = loader.load(str(file_path))

    assert loaded_data == geojson_data


def test_load_missing_file_raises_file_not_found_error():
    loader = GeoJSONLoader()

    with pytest.raises(FileNotFoundError):
        loader.load("nonexistent_file.geojson")


def test_load_invalid_json_raises_value_error(tmp_path):
    file_path = tmp_path / "invalid.geojson"

    with file_path.open("w", encoding="utf-8") as file:
        file.write("{ invalid json }")

    loader = GeoJSONLoader()

    with pytest.raises(ValueError, match="Invalid JSON file"):
        loader.load(str(file_path))


def test_validate_geojson_rejects_non_dict():
    loader = GeoJSONLoader()

    with pytest.raises(ValueError, match="GeoJSON data must be a dictionary"):
        loader.validate_geojson(["not", "a", "dict"])


def test_validate_geojson_rejects_wrong_type():
    loader = GeoJSONLoader()

    data = {
        "type": "Feature",
        "features": [],
    }

    with pytest.raises(ValueError, match="FeatureCollection"):
        loader.validate_geojson(data)


def test_validate_geojson_rejects_missing_features_key():
    loader = GeoJSONLoader()

    data = {
        "type": "FeatureCollection",
    }

    with pytest.raises(ValueError, match="features"):
        loader.validate_geojson(data)


def test_validate_geojson_rejects_features_not_list():
    loader = GeoJSONLoader()

    data = {
        "type": "FeatureCollection",
        "features": "not_a_list",
    }

    with pytest.raises(ValueError, match="features"):
        loader.validate_geojson(data)


def test_validate_feature_rejects_missing_geometry():
    loader = GeoJSONLoader()

    feature = {
        "type": "Feature",
        "properties": {},
    }

    with pytest.raises(ValueError, match="geometry"):
        loader.validate_feature(feature)


def test_validate_feature_rejects_missing_properties():
    loader = GeoJSONLoader()

    feature = {
        "type": "Feature",
        "geometry": {
            "type": "Point",
            "coordinates": [0, 0],
        },
    }

    with pytest.raises(ValueError, match="properties"):
        loader.validate_feature(feature)


def test_get_features_returns_feature_list():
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
                    "OBJL": "BOYLAT",
                },
            },
            {
                "type": "Feature",
                "geometry": {
                    "type": "LineString",
                    "coordinates": [
                        [-70.812, 43.071],
                        [-70.813, 43.072],
                    ],
                },
                "properties": {
                    "OBJL": "DEPCNT",
                },
            },
        ],
    }

    loader = GeoJSONLoader()
    features = loader.get_features(geojson_data)

    assert len(features) == 2
    assert features[0]["properties"]["OBJL"] == "BOYLAT"
    assert features[1]["properties"]["OBJL"] == "DEPCNT"