import csv
import pytest

from enc_geojson_ingestion.semantic_mapper import SemanticMapper


def create_test_s57_catalogs(tmp_path):
    object_classes_path = tmp_path / "s57objectclasses.csv"
    attributes_path = tmp_path / "s57attributes.csv"

    object_rows = [
        {
            "Code": "1",
            "ObjectClass": "Administration area (Named)",
            "Acronym": "ADMARE",
            "Attribute_A": "JRSDTN;NATION;NOBJNM;OBJNAM;",
            "Attribute_B": "INFORM;NINFOM;SCAMIN;",
            "Attribute_C": "RECDAT;RECIND;SORDAT;SORIND;",
            "Class": "G",
            "Primitives": "Area;",
        },
        {
            "Code": "5",
            "ObjectClass": "Beacon, lateral",
            "Acronym": "BCNLAT",
            "Attribute_A": "BCNSHP;CATLAM;COLOUR;COLPAT;HEIGHT;OBJNAM;STATUS;",
            "Attribute_B": "INFORM;NINFOM;SCAMIN;",
            "Attribute_C": "RECDAT;RECIND;SORDAT;SORIND;",
            "Class": "F",
            "Primitives": "Point;",
        },
    ]

    attribute_rows = [
        {
            "Code": "2",
            "Attribute": "Beacon shape",
            "Acronym": "BCNSHP",
            "Attributetype": "E",
            "Class": "F",
        },
        {
            "Code": "7",
            "Attribute": "Colour",
            "Acronym": "COLOUR",
            "Attributetype": "L",
            "Class": "F",
        },
        {
            "Code": "8",
            "Attribute": "Colour pattern",
            "Acronym": "COLPAT",
            "Attributetype": "E",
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


def test_semantic_mapper_loads_s57_catalogs(tmp_path):
    object_path, attribute_path = create_test_s57_catalogs(tmp_path)

    mapper = SemanticMapper(str(object_path), str(attribute_path))

    assert "BCNLAT" in mapper.object_classes_by_acronym
    assert "COLOUR" in mapper.attributes_by_acronym


def test_map_known_object_class(tmp_path):
    object_path, attribute_path = create_test_s57_catalogs(tmp_path)

    mapper = SemanticMapper(str(object_path), str(attribute_path))

    result = mapper.map_object_class("BCNLAT")

    assert result["code"] == "5"
    assert result["acronym"] == "BCNLAT"
    assert result["label"] == "Beacon, lateral"
    assert result["allowed_primitives"] == ["Point"]
    assert "CATLAM" in result["attributes"]["A"]
    assert result["is_mapped"] is True


def test_map_unknown_object_class(tmp_path):
    object_path, attribute_path = create_test_s57_catalogs(tmp_path)

    mapper = SemanticMapper(str(object_path), str(attribute_path))

    result = mapper.map_object_class("UNKNOWN")

    assert result["acronym"] == "UNKNOWN"
    assert result["label"] is None
    assert result["is_mapped"] is False


def test_map_none_object_class(tmp_path):
    object_path, attribute_path = create_test_s57_catalogs(tmp_path)

    mapper = SemanticMapper(str(object_path), str(attribute_path))

    result = mapper.map_object_class(None)

    assert result["acronym"] is None
    assert result["label"] is None
    assert result["is_mapped"] is False


def test_map_known_attribute_definition(tmp_path):
    object_path, attribute_path = create_test_s57_catalogs(tmp_path)

    mapper = SemanticMapper(str(object_path), str(attribute_path))

    result = mapper.map_attribute_definition("COLOUR")

    assert result["code"] == "7"
    assert result["acronym"] == "COLOUR"
    assert result["label"] == "Colour"
    assert result["attribute_type"] == "L"
    assert result["class"] == "F"
    assert result["is_mapped"] is True


def test_map_unknown_attribute_definition(tmp_path):
    object_path, attribute_path = create_test_s57_catalogs(tmp_path)

    mapper = SemanticMapper(str(object_path), str(attribute_path))

    result = mapper.map_attribute_definition("UNKNOWN_ATTR")

    assert result["acronym"] == "UNKNOWN_ATTR"
    assert result["label"] is None
    assert result["is_mapped"] is False


def test_map_attribute_value_preserves_raw_value(tmp_path):
    object_path, attribute_path = create_test_s57_catalogs(tmp_path)

    mapper = SemanticMapper(str(object_path), str(attribute_path))

    result = mapper.map_attribute_value("COLOUR", "3")

    assert result["raw_value"] == "3"
    assert result["attribute"]["label"] == "Colour"
    assert result["value_label"] is None
    assert result["value_is_mapped"] is False


def test_map_feature_properties(tmp_path):
    object_path, attribute_path = create_test_s57_catalogs(tmp_path)

    mapper = SemanticMapper(str(object_path), str(attribute_path))

    properties = {
        "OBJL": "BCNLAT",
        "COLOUR": "3",
        "COLPAT": "1",
        "LNAM": "022608A12345",
    }

    result = mapper.map_feature_properties(properties)

    assert result["object_class"]["label"] == "Beacon, lateral"
    assert result["attributes"]["COLOUR"]["attribute"]["label"] == "Colour"
    assert result["attributes"]["COLPAT"]["attribute"]["label"] == "Colour pattern"
    assert result["attributes"]["LNAM"]["attribute"]["is_mapped"] is False


def test_map_feature_properties_rejects_non_dict(tmp_path):
    object_path, attribute_path = create_test_s57_catalogs(tmp_path)

    mapper = SemanticMapper(str(object_path), str(attribute_path))

    with pytest.raises(ValueError, match="Feature properties must be a dictionary"):
        mapper.map_feature_properties(["not", "a", "dict"])


def test_missing_object_catalog_file_raises_file_not_found_error(tmp_path):
    object_path, attribute_path = create_test_s57_catalogs(tmp_path)

    missing_path = tmp_path / "missing_s57objectclasses.csv"

    with pytest.raises(FileNotFoundError):
        SemanticMapper(str(missing_path), str(attribute_path))


def test_missing_attribute_catalog_file_raises_file_not_found_error(tmp_path):
    object_path, attribute_path = create_test_s57_catalogs(tmp_path)

    missing_path = tmp_path / "missing_s57attributes.csv"

    with pytest.raises(FileNotFoundError):
        SemanticMapper(str(object_path), str(missing_path))