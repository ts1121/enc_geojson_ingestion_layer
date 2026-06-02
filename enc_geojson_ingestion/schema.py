"""
schema.py

Defines the canonical schema used by the ENC GeoJSON ingestion layer.

This module does not load files, transform GeoJSON, or perform semantic mapping.
Its only responsibility is to define and validate the expected structure of
canonical ENC feature records.
"""

from dataclasses import dataclass, field, asdict
from typing import Any, Dict, Optional


@dataclass
class ObjectClass:
    """
    Represents the S-57 object class of an ENC feature.

    Example:
        code = "BOYLAT"
        label = "Lateral buoy"
    """

    code: Optional[str]
    label: Optional[str]

    def to_dict(self) -> Dict[str, Optional[str]]:
        return asdict(self)


@dataclass
class AttributeValue:
    """
    Represents a single ENC attribute after semantic grounding.

    Example:
        raw_value = "3"
        label = "Red"
    """

    raw_value: Any
    label: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class Provenance:
    """
    Stores metadata about where the feature came from and how it was processed.
    """

    source_type: str = "S-57"
    source_format: str = "GeoJSON"
    ingestion_version: str = "0.1.0"
    source_file: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class CanonicalFeature:
    """
    Canonical representation of a single ENC feature.

    This is the main output schema of the ingestion layer.
    """

    feature_id: str
    source: str
    object_class: ObjectClass
    geometry: Dict[str, Any]
    attributes: Dict[str, AttributeValue] = field(default_factory=dict)
    provenance: Provenance = field(default_factory=Provenance)

    def to_dict(self) -> Dict[str, Any]:
        """
        Convert the canonical feature into a regular Python dictionary.

        This is useful before exporting to JSON.
        """

        return {
            "feature_id": self.feature_id,
            "source": self.source,
            "object_class": self.object_class.to_dict(),
            "geometry": self.geometry,
            "attributes": {
                key: value.to_dict()
                for key, value in self.attributes.items()
            },
            "provenance": self.provenance.to_dict(),
        }


def validate_canonical_feature(feature: Dict[str, Any]) -> bool:
    """
    Validate whether a dictionary follows the minimum canonical feature schema.

    This is intentionally lightweight. More advanced validation can be added later.
    """

    required_keys = {
        "feature_id",
        "source",
        "object_class",
        "geometry",
        "attributes",
        "provenance",
    }

    if not isinstance(feature, dict):
        return False

    if not required_keys.issubset(feature.keys()):
        return False

    if not isinstance(feature["feature_id"], str):
        return False

    if not isinstance(feature["source"], str):
        return False

    if not isinstance(feature["object_class"], dict):
        return False

    if (
        feature["geometry"] is not None
        and not isinstance(feature["geometry"], dict)
    ):
        return False

    if not isinstance(feature["attributes"], dict):
        return False

    if not isinstance(feature["provenance"], dict):
        return False

    return True