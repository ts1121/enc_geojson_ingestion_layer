from enc_geojson_ingestion.schema import (
    ObjectClass,
    AttributeValue,
    Provenance,
    CanonicalFeature,
    validate_canonical_feature,
)


def test_object_class_to_dict():
    obj_class = ObjectClass(code="BOYLAT", label="Lateral buoy")

    expected = {
        "code": "BOYLAT",
        "label": "Lateral buoy",
    }

    assert obj_class.to_dict() == expected


def test_attribute_value_to_dict():
    attr = AttributeValue(raw_value="3", label="Red")

    expected = {
        "raw_value": "3",
        "label": "Red",
    }

    assert attr.to_dict() == expected


def test_provenance_to_dict():
    provenance = Provenance(
        source_type="S-57",
        source_format="GeoJSON",
        ingestion_version="0.1.0",
        source_file="sample.geojson",
    )

    expected = {
        "source_type": "S-57",
        "source_format": "GeoJSON",
        "ingestion_version": "0.1.0",
        "source_file": "sample.geojson",
    }

    assert provenance.to_dict() == expected


def test_canonical_feature_to_dict():
    feature = CanonicalFeature(
        feature_id="022608A12345",
        source="ENC",
        object_class=ObjectClass(
            code="BOYLAT",
            label="Lateral buoy",
        ),
        geometry={
            "type": "Point",
            "coordinates": [-70.812, 43.071],
        },
        attributes={
            "COLOUR": AttributeValue(
                raw_value="3",
                label="Red",
            )
        },
        provenance=Provenance(
            source_file="sample.geojson",
        ),
    )

    feature_dict = feature.to_dict()

    assert feature_dict["feature_id"] == "022608A12345"
    assert feature_dict["source"] == "ENC"
    assert feature_dict["object_class"]["code"] == "BOYLAT"
    assert feature_dict["object_class"]["label"] == "Lateral buoy"
    assert feature_dict["geometry"]["type"] == "Point"
    assert feature_dict["attributes"]["COLOUR"]["raw_value"] == "3"
    assert feature_dict["attributes"]["COLOUR"]["label"] == "Red"
    assert feature_dict["provenance"]["source_file"] == "sample.geojson"


def test_validate_canonical_feature_valid():
    feature = {
        "feature_id": "022608A12345",
        "source": "ENC",
        "object_class": {
            "code": "BOYLAT",
            "label": "Lateral buoy",
        },
        "geometry": {
            "type": "Point",
            "coordinates": [-70.812, 43.071],
        },
        "attributes": {
            "COLOUR": {
                "raw_value": "3",
                "label": "Red",
            }
        },
        "provenance": {
            "source_type": "S-57",
            "source_format": "GeoJSON",
            "ingestion_version": "0.1.0",
            "source_file": "sample.geojson",
        },
    }

    assert validate_canonical_feature(feature) is True


def test_validate_canonical_feature_missing_key():
    feature = {
        "feature_id": "022608A12345",
        "source": "ENC",
    }

    assert validate_canonical_feature(feature) is False


def test_validate_canonical_feature_wrong_type():
    feature = {
        "feature_id": 12345,
        "source": "ENC",
        "object_class": {},
        "geometry": {},
        "attributes": {},
        "provenance": {},
    }

    assert validate_canonical_feature(feature) is False