from enc_geojson_ingestion.provenance_manager import ProvenanceManager


def test_build_provenance_defaults():
    manager = ProvenanceManager()

    result = manager.build_provenance()

    assert result["source_type"] == "S-57"
    assert result["source_format"] == "GeoJSON"
    assert result["source_system"] == "enc_parser_geojson"
    assert result["ingestion_layer"] == "enc_geojson_ingestion_layer"
    assert result["ingestion_version"] == "0.1.0"
    assert result["source_file"] is None
    assert result["source_filename"] is None
    assert result["source_layer"] is None
    assert result["source_cell"] is None
    assert result["extra_metadata"] == {}
    assert "processed_at_utc" in result


def test_build_provenance_with_source_file():
    manager = ProvenanceManager()

    result = manager.build_provenance(
        source_file="data/input/raw_geojson/sample.geojson"
    )

    assert result["source_file"] == "data/input/raw_geojson/sample.geojson"
    assert result["source_filename"] == "sample.geojson"


def test_build_provenance_with_layer_and_cell():
    manager = ProvenanceManager()

    result = manager.build_provenance(
        source_file="sample.geojson",
        source_layer="BCNLAT",
        source_cell="US5NH02M",
    )

    assert result["source_layer"] == "BCNLAT"
    assert result["source_cell"] == "US5NH02M"


def test_build_provenance_with_extra_metadata():
    manager = ProvenanceManager()

    result = manager.build_provenance(
        extra_metadata={
            "LNAM": "022608A12345",
            "RCID": 123,
        }
    )

    assert result["extra_metadata"]["LNAM"] == "022608A12345"
    assert result["extra_metadata"]["RCID"] == 123


def test_custom_provenance_manager_values():
    manager = ProvenanceManager(
        source_type="Custom",
        source_format="CustomFormat",
        source_system="custom_parser",
        ingestion_layer="custom_ingestion_layer",
        ingestion_version="9.9.9",
    )

    result = manager.build_provenance()

    assert result["source_type"] == "Custom"
    assert result["source_format"] == "CustomFormat"
    assert result["source_system"] == "custom_parser"
    assert result["ingestion_layer"] == "custom_ingestion_layer"
    assert result["ingestion_version"] == "9.9.9"


def test_build_from_feature_infers_metadata():
    manager = ProvenanceManager()

    raw_feature = {
        "type": "Feature",
        "geometry": {
            "type": "Point",
            "coordinates": [-70.812, 43.071],
        },
        "properties": {
            "OBJL": "BCNLAT",
            "LNAM": "022608A12345",
            "RCID": 1001,
            "layer": "BCNLAT",
            "cell": "US5NH02M",
        },
    }

    result = manager.build_from_feature(
        raw_feature,
        source_file="sample.geojson",
    )

    assert result["source_filename"] == "sample.geojson"
    assert result["source_layer"] == "BCNLAT"
    assert result["source_cell"] == "US5NH02M"
    assert result["extra_metadata"]["OBJL"] == "BCNLAT"
    assert result["extra_metadata"]["LNAM"] == "022608A12345"
    assert result["extra_metadata"]["RCID"] == 1001


def test_build_from_feature_handles_missing_properties():
    manager = ProvenanceManager()

    raw_feature = {
        "type": "Feature",
        "geometry": {
            "type": "Point",
            "coordinates": [-70.812, 43.071],
        },
    }

    result = manager.build_from_feature(raw_feature)

    assert result["source_layer"] is None
    assert result["source_cell"] is None
    assert result["extra_metadata"] == {}


def test_build_from_feature_rejects_non_dict():
    manager = ProvenanceManager()

    try:
        manager.build_from_feature(["not", "a", "dict"])
        assert False
    except ValueError as exc:
        assert "raw_feature must be a dictionary" in str(exc)


def test_build_from_feature_rejects_non_dict_properties():
    manager = ProvenanceManager()

    raw_feature = {
        "type": "Feature",
        "properties": ["not", "a", "dict"],
    }

    try:
        manager.build_from_feature(raw_feature)
        assert False
    except ValueError as exc:
        assert "raw_feature properties must be a dictionary" in str(exc)