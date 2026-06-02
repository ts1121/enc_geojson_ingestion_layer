import csv
import pytest

from enc_geojson_ingestion.semantic_mapper import SemanticMapper
from enc_geojson_ingestion.feature_normalizer import FeatureNormalizer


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


def create_normalizer(tmp_path):
    object_path, attribute_path = create_test_s57_catalogs(tmp_path)

    mapper = SemanticMapper(
        object_classes_csv_path=str(object_path),
        attributes_csv_path=str(attribute_path),
    )

    return FeatureNormalizer(semantic_mapper=mapper)


def test_normalize_feature_with_lnam_id(tmp_path):
    normalizer = create_normalizer(tmp_path)

    raw_feature = {
        "type": "Feature",
        "geometry": {
            "type": "Point",
            "coordinates": [-70.812, 43.071],
        },
        "properties": {
            "OBJL": "BCNLAT",
            "LNAM": "022608A12345",
            "COLOUR": "3",
            "CATLAM": "1",
            "OBJNAM": "Test lateral beacon",
        },
    }

    result = normalizer.normalize_feature(
        raw_feature,
        source_file="sample.geojson",
    )

    assert result["feature_id"] == "022608A12345"
    assert result["source"] == "ENC"

    assert result["object_class"]["acronym"] == "BCNLAT"
    assert result["object_class"]["label"] == "Beacon, lateral"
    assert result["object_class"]["is_mapped"] is True

    assert result["geometry"]["type"] == "Point"
    assert result["attributes"]["COLOUR"]["raw_value"] == "3"
    assert result["attributes"]["COLOUR"]["attribute"]["label"] == "Colour"
    assert result["attributes"]["CATLAM"]["attribute"]["label"] == "Category of lateral mark"
    assert result["provenance"]["source_file"] == "sample.geojson"


def test_normalize_feature_with_feature_id_field(tmp_path):
    normalizer = create_normalizer(tmp_path)

    raw_feature = {
        "type": "Feature",
        "id": "feature_001",
        "geometry": {
            "type": "Point",
            "coordinates": [-70.812, 43.071],
        },
        "properties": {
            "OBJL": "BCNLAT",
            "COLOUR": "3",
        },
    }

    result = normalizer.normalize_feature(raw_feature)

    assert result["feature_id"] == "feature_001"


def test_normalize_feature_with_rcid_fallback(tmp_path):
    normalizer = create_normalizer(tmp_path)

    raw_feature = {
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
            "RCID": 12345,
            "DRVAL1": 0,
            "DRVAL2": 10,
        },
    }

    result = normalizer.normalize_feature(raw_feature)

    assert result["feature_id"] == "12345"
    assert result["object_class"]["label"] == "Depth area"
    assert result["attributes"]["DRVAL1"]["raw_value"] == 0
    assert result["attributes"]["DRVAL2"]["raw_value"] == 10


def test_normalize_feature_generates_id_when_no_id_exists(tmp_path):
    normalizer = create_normalizer(tmp_path)

    raw_feature = {
        "type": "Feature",
        "geometry": {
            "type": "Point",
            "coordinates": [-70.812, 43.071],
        },
        "properties": {
            "OBJL": "BCNLAT",
            "COLOUR": "3",
        },
    }

    result = normalizer.normalize_feature(raw_feature)

    assert result["feature_id"].startswith("generated_")
    assert len(result["feature_id"]) > len("generated_")


def test_generated_id_is_deterministic(tmp_path):
    normalizer = create_normalizer(tmp_path)

    raw_feature = {
        "type": "Feature",
        "geometry": {
            "type": "Point",
            "coordinates": [-70.812, 43.071],
        },
        "properties": {
            "OBJL": "BCNLAT",
            "COLOUR": "3",
        },
    }

    result_1 = normalizer.normalize_feature(raw_feature)
    result_2 = normalizer.normalize_feature(raw_feature)

    assert result_1["feature_id"] == result_2["feature_id"]


def test_normalize_feature_handles_unknown_object_class(tmp_path):
    normalizer = create_normalizer(tmp_path)

    raw_feature = {
        "type": "Feature",
        "geometry": {
            "type": "Point",
            "coordinates": [-70.812, 43.071],
        },
        "properties": {
            "OBJL": "UNKNOWN_OBJECT",
            "COLOUR": "3",
        },
    }

    result = normalizer.normalize_feature(raw_feature)

    assert result["object_class"]["acronym"] == "UNKNOWN_OBJECT"
    assert result["object_class"]["label"] is None
    assert result["object_class"]["is_mapped"] is False


def test_normalize_feature_handles_unknown_attribute(tmp_path):
    normalizer = create_normalizer(tmp_path)

    raw_feature = {
        "type": "Feature",
        "geometry": {
            "type": "Point",
            "coordinates": [-70.812, 43.071],
        },
        "properties": {
            "OBJL": "BCNLAT",
            "UNKNOWN_ATTR": "some_value",
        },
    }

    result = normalizer.normalize_feature(raw_feature)

    assert result["attributes"]["UNKNOWN_ATTR"]["raw_value"] == "some_value"
    assert result["attributes"]["UNKNOWN_ATTR"]["attribute"]["is_mapped"] is False


def test_normalize_features_list(tmp_path):
    normalizer = create_normalizer(tmp_path)

    raw_features = [
        {
            "type": "Feature",
            "geometry": {
                "type": "Point",
                "coordinates": [-70.812, 43.071],
            },
            "properties": {
                "OBJL": "BCNLAT",
                "LNAM": "feature_1",
                "COLOUR": "3",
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
                "LNAM": "feature_2",
                "DRVAL1": 0,
                "DRVAL2": 10,
            },
        },
    ]

    result = normalizer.normalize_features(raw_features)

    assert len(result) == 2
    assert result[0]["feature_id"] == "feature_1"
    assert result[1]["feature_id"] == "feature_2"


def test_normalize_feature_rejects_non_dict(tmp_path):
    normalizer = create_normalizer(tmp_path)

    with pytest.raises(ValueError, match="Raw feature must be a dictionary"):
        normalizer.normalize_feature(["not", "a", "dict"])


def test_normalize_feature_rejects_wrong_type(tmp_path):
    normalizer = create_normalizer(tmp_path)

    raw_feature = {
        "type": "FeatureCollection",
        "geometry": {},
        "properties": {},
    }

    with pytest.raises(ValueError, match="Raw feature must have type 'Feature'"):
        normalizer.normalize_feature(raw_feature)


def test_normalize_feature_rejects_missing_geometry(tmp_path):
    normalizer = create_normalizer(tmp_path)

    raw_feature = {
        "type": "Feature",
        "properties": {},
    }

    with pytest.raises(ValueError, match="geometry"):
        normalizer.normalize_feature(raw_feature)


def test_normalize_feature_rejects_missing_properties(tmp_path):
    normalizer = create_normalizer(tmp_path)

    raw_feature = {
        "type": "Feature",
        "geometry": {},
    }

    with pytest.raises(ValueError, match="properties"):
        normalizer.normalize_feature(raw_feature)


def test_normalize_features_rejects_non_list(tmp_path):
    normalizer = create_normalizer(tmp_path)

    with pytest.raises(ValueError, match="raw_features must be a list"):
        normalizer.normalize_features({"not": "a list"})