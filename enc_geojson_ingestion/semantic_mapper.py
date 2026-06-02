"""
semantic_mapper.py

Maps S-57 object classes and attributes using GDAL S-57 catalog CSV files.

Supports object lookup by:
    1. Object acronym, e.g. DEPARE, BOYLAT, BCNLAT
    2. Object numeric code, e.g. 43, 17, 5
    3. Fallback layer name, e.g. properties["layer"] = "DEPARE"
"""

import csv
from pathlib import Path
from typing import Any, Dict, List, Optional


class SemanticMapper:
    """
    Maps raw S-57/ENC GeoJSON properties into semantically enriched objects.
    """

    def __init__(
        self,
        object_classes_csv_path: str,
        attributes_csv_path: str,
    ) -> None:
        self.object_classes_csv_path = Path(object_classes_csv_path)
        self.attributes_csv_path = Path(attributes_csv_path)

        self.object_classes_by_acronym: Dict[str, Dict[str, Any]] = {}
        self.object_classes_by_code: Dict[str, Dict[str, Any]] = {}
        self.attributes_by_acronym: Dict[str, Dict[str, Any]] = {}

        self._load_object_classes()
        self._load_attributes()

    def _load_object_classes(self) -> None:
        if not self.object_classes_csv_path.exists():
            raise FileNotFoundError(
                f"S-57 object classes CSV not found: {self.object_classes_csv_path}"
            )

        with self.object_classes_csv_path.open(
            "r",
            encoding="utf-8-sig",
            newline="",
        ) as file:
            reader = csv.DictReader(file)

            for row in reader:
                code = self._clean_string(row.get("Code"))
                acronym = self._clean_string(row.get("Acronym"))
                label = self._clean_string(row.get("ObjectClass"))

                if not code and not acronym:
                    continue

                mapped_object = {
                    "code": code,
                    "acronym": acronym,
                    "label": label,
                    "definition": label,
                    "allowed_primitives": self._split_semicolon_list(
                        row.get("Primitives")
                    ),
                    "attributes": {
                        "A": self._split_semicolon_list(row.get("Attribute_A")),
                        "B": self._split_semicolon_list(row.get("Attribute_B")),
                        "C": self._split_semicolon_list(row.get("Attribute_C")),
                    },
                    "class": self._clean_string(row.get("Class")),
                    "is_mapped": True,
                }

                if acronym:
                    self.object_classes_by_acronym[acronym.upper()] = mapped_object

                if code:
                    self.object_classes_by_code[str(code)] = mapped_object

    def _load_attributes(self) -> None:
        if not self.attributes_csv_path.exists():
            raise FileNotFoundError(
                f"S-57 attributes CSV not found: {self.attributes_csv_path}"
            )

        with self.attributes_csv_path.open(
            "r",
            encoding="utf-8-sig",
            newline="",
        ) as file:
            reader = csv.DictReader(file)

            for row in reader:
                acronym = self._clean_string(row.get("Acronym"))

                if not acronym:
                    continue

                mapped_attribute = {
                    "code": self._clean_string(row.get("Code")),
                    "acronym": acronym,
                    "label": self._clean_string(row.get("Attribute")),
                    "attribute_type": self._clean_string(row.get("Attributetype")),
                    "class": self._clean_string(row.get("Class")),
                    "is_mapped": True,
                }

                self.attributes_by_acronym[acronym.upper()] = mapped_attribute

    def map_feature_properties(self, properties: Dict[str, Any]) -> Dict[str, Any]:
        if properties is None:
            properties = {}

        if not isinstance(properties, dict):
            raise ValueError("Feature properties must be a dictionary.")

        object_class = self.map_object_class_from_properties(properties)

        mapped_attributes: Dict[str, Dict[str, Any]] = {}

        for key, value in properties.items():
            if key == "OBJL":
                continue

            mapped_attributes[key] = self.map_attribute_value(key, value)

        return {
            "object_class": object_class,
            "attributes": mapped_attributes,
        }

    def map_object_class_from_properties(
        self,
        properties: Dict[str, Any],
    ) -> Dict[str, Any]:
        objl_value = properties.get("OBJL")

        mapped = self.map_object_class(objl_value)

        if mapped["is_mapped"]:
            return mapped

        layer_value = (
            properties.get("layer")
            or properties.get("Layer")
            or properties.get("layer_name")
            or properties.get("source_layer")
        )

        layer_mapped = self.map_object_class(layer_value)

        if layer_mapped["is_mapped"]:
            return layer_mapped

        return mapped

    def map_object_class(self, value: Any) -> Dict[str, Any]:
        if value is None:
            return self._unknown_object_class(None)

        cleaned_value = self._clean_string(value)

        if cleaned_value is None:
            return self._unknown_object_class(None)

        acronym_key = cleaned_value.upper()

        if acronym_key in self.object_classes_by_acronym:
            return self.object_classes_by_acronym[acronym_key]

        code_key = cleaned_value

        if code_key in self.object_classes_by_code:
            return self.object_classes_by_code[code_key]

        normalized_code = self._normalize_numeric_code(cleaned_value)

        if normalized_code in self.object_classes_by_code:
            return self.object_classes_by_code[normalized_code]

        return self._unknown_object_class(cleaned_value)

    def map_attribute(self, acronym: Any) -> Dict[str, Any]:
        cleaned_acronym = self._clean_string(acronym)

        if cleaned_acronym is None:
            return self._unknown_attribute(None)

        key = cleaned_acronym.upper()

        if key in self.attributes_by_acronym:
            return self.attributes_by_acronym[key]

        return self._unknown_attribute(cleaned_acronym)

    def map_attribute_definition(
        self,
        acronym: Any,
    ) -> Dict[str, Any]:
        """
        Backward-compatible wrapper used by existing tests.
        """

        return self.map_attribute(acronym)

    def map_attribute_value(
        self,
        attribute_acronym: Any,
        raw_value: Any,
    ) -> Dict[str, Any]:
        """
        Map attribute value while preserving raw value.

        Value enumeration lookup is not implemented yet.
        """

        return {
            "raw_value": raw_value,
            "attribute": self.map_attribute(attribute_acronym),
            "value_label": None,
            "value_is_mapped": False,
        }

    def _unknown_object_class(self, value: Optional[str]) -> Dict[str, Any]:
        return {
            "code": None,
            "acronym": value,
            "label": None,
            "definition": None,
            "allowed_primitives": [],
            "attributes": {
                "A": [],
                "B": [],
                "C": [],
            },
            "class": None,
            "is_mapped": False,
        }

    def _unknown_attribute(self, acronym: Optional[str]) -> Dict[str, Any]:
        return {
            "code": None,
            "acronym": acronym,
            "label": None,
            "attribute_type": None,
            "class": None,
            "is_mapped": False,
        }

    def _split_semicolon_list(self, value: Any) -> List[str]:
        cleaned_value = self._clean_string(value)

        if not cleaned_value:
            return []

        return [
            item.strip()
            for item in cleaned_value.split(";")
            if item.strip()
        ]

    def _clean_string(self, value: Any) -> Optional[str]:
        if value is None:
            return None

        value_string = str(value).strip()

        if value_string == "":
            return None

        return value_string

    def _normalize_numeric_code(self, value: str) -> str:
        try:
            numeric_value = float(value)

            if numeric_value.is_integer():
                return str(int(numeric_value))

            return value

        except ValueError:
            return value