# ENC GeoJSON Ingestion Layer

This package converts raw GeoJSON outputs from `enc_parser_geojson` into canonical, semantically grounded ENC feature records.

## Purpose

The upstream parser extracts S-57 ENC features into GeoJSON.

This ingestion layer converts those raw GeoJSON features into a normalized structure suitable for downstream graph-based world modeling.

```text
enc_parser_geojson
    ↓
raw GeoJSON
    ↓
enc_geojson_ingestion_layer
    ↓
canonical JSON
    ↓
graph_world_model