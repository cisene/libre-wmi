"""Loading and lookup helpers for Libre-WMI data."""

from __future__ import annotations

import ast
import csv
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
import re
from typing import Iterator, Optional


@dataclass(frozen=True)
class Manufacturer:
    manufacturer: str
    prefix: str
    extension: Optional[str]
    name: str
    country: Optional[str] = None
    region: Optional[str] = None
    vehicle_types: tuple[str, ...] = ()
    comment: Optional[str] = None
    web: Optional[str] = None
    source: Optional[str] = None
    created_on: Optional[str] = None
    manufacturer_id: Optional[int] = None

    @property
    def wmi(self) -> str:
        return self.prefix

    @property
    def wmiext(self) -> Optional[str]:
        return self.extension

    @property
    def vehicleTypes(self) -> tuple[str, ...]:
        return self.vehicle_types


@dataclass(frozen=True)
class VpicManufacturer:
    manufacturer_id: int
    name: str


@dataclass(frozen=True)
class Country:
    country: str
    cc: Optional[str]
    re: str


def _scalar(value: str) -> object:
    value = value.strip()
    if value == "null" or value == "~" or value == "":
        return None
    if value.startswith(("'", '"')):
        if value.startswith('"'):
            try:
                return ast.literal_eval(value)
            except (SyntaxError, ValueError):
                return value[1:-1]
        return ast.literal_eval(value)
    return value


def _optional_int(value: object, field: str) -> Optional[int]:
    if value is None:
        return None
    if isinstance(value, str) and value.isdecimal():
        return int(value)
    raise ValueError(f"{field} must be a non-negative integer")


def _yaml_text() -> tuple[Path, Path]:
    data_dir = Path(__file__).with_name("data")
    return data_dir / "wmi.yaml", data_dir / "entities.countries.yaml"


@lru_cache(maxsize=1)
def _manufacturers() -> tuple[Manufacturer, ...]:
    yaml_path, _ = _yaml_text()
    records: list[dict[str, object]] = []
    current: Optional[dict[str, object]] = None

    with yaml_path.open("r", encoding="utf-8-sig") as source:
        for raw_line in source:
            line = raw_line.rstrip("\n")
            if line.startswith("- manufacturer:"):
                if current is not None:
                    records.append(current)
                current = {
                    "manufacturer": str(_scalar(line.split(":", 1)[1])).upper()
                }
            elif current is not None and line.startswith("  ") and ":" in line:
                key, value = line.strip().split(":", 1)
                if key == "vehicleTypes":
                    current[key] = [] if value.strip() else []
                elif key not in ("vehicleTypes",):
                    current[key] = _scalar(value)
            elif current is not None and line.startswith("  - "):
                vehicle_types = current.setdefault("vehicleTypes", [])
                if isinstance(vehicle_types, list):
                    vehicle_types.append(str(_scalar(line.strip()[2:])))

    if current is not None:
        records.append(current)

    result: list[Manufacturer] = []
    for record in records:
        raw_types = record.get("vehicleTypes")
        vehicle_types = (
            tuple(str(item) for item in raw_types)
            if isinstance(raw_types, (list, tuple))
            else ()
        )
        result.append(
            Manufacturer(
                manufacturer=str(record["manufacturer"]),
                prefix=str(record["prefix"]).upper(),
                extension=record["extension"] if isinstance(record["extension"], str) else None,
                name=str(record["name"]),
                country=record["country"] if isinstance(record["country"], str) else None,
                region=record["region"] if isinstance(record["region"], str) else None,
                vehicle_types=vehicle_types,
                comment=record["comment"] if isinstance(record["comment"], str) else None,
                web=record["web"] if isinstance(record["web"], str) else None,
                manufacturer_id=_optional_int(
                    record.get("manufacturerId"), "manufacturerId"
                ),
                source=(
                    record["source"]
                    if isinstance(record.get("source"), str)
                    else None
                ),
                created_on=(
                    record["createdOn"]
                    if isinstance(record.get("createdOn"), str)
                    else None
                ),
            )
        )
    return tuple(result)


@lru_cache(maxsize=1)
def _vpic_manufacturers() -> dict[int, VpicManufacturer]:
    path = Path(__file__).with_name("data") / "vpic-manufacturers.csv"
    manufacturers: dict[int, VpicManufacturer] = {}
    with path.open("r", encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source)
        if reader.fieldnames != ["Id", "Name"]:
            raise ValueError(f"unexpected vPIC manufacturer CSV header in {path}")
        for row in reader:
            raw_id = row["Id"]
            name = row["Name"]
            if not raw_id or not raw_id.isdecimal() or not name:
                raise ValueError(f"invalid vPIC manufacturer row in {path}: {row!r}")
            manufacturer_id = int(raw_id)
            if manufacturer_id in manufacturers:
                raise ValueError(
                    f"duplicate vPIC ManufacturerId {manufacturer_id} in {path}"
                )
            manufacturers[manufacturer_id] = VpicManufacturer(
                manufacturer_id=manufacturer_id,
                name=name,
            )
    return manufacturers


@lru_cache(maxsize=1)
def _countries() -> tuple[Country, ...]:
    _, yaml_path = _yaml_text()
    records: list[dict[str, object]] = []
    current: Optional[dict[str, object]] = None

    with yaml_path.open("r", encoding="utf-8-sig") as source:
        for raw_line in source:
            line = raw_line.rstrip("\n")
            if line.startswith("- country:"):
                if current is not None:
                    records.append(current)
                current = {"country": str(_scalar(line.split(":", 1)[1]))}
            elif current is not None and line.startswith("  ") and ":" in line:
                key, value = line.strip().split(":", 1)
                current[key] = _scalar(value)
    if current is not None:
        records.append(current)

    return tuple(
        Country(
            country=str(record["country"]),
            cc=record["cc"] if isinstance(record["cc"], str) else None,
            re=str(record["re"]),
        )
        for record in records
    )


def normalize_wmi(value: str) -> str:
    """Normalize a WMI or VIN for lookup."""
    if not isinstance(value, str):
        raise TypeError("value must be a string")
    normalized = re.sub(r"[^A-Z0-9]", "", value.upper())
    if not normalized:
        raise ValueError("value must contain a WMI")
    return normalized


def get_manufacturer(value: str) -> Optional[Manufacturer]:
    """Return the manufacturer record matching a WMI or VIN."""
    normalized = normalize_wmi(value)
    records = _manufacturers()

    if len(normalized) >= 17 and normalized[2] == "9":
        extended_wmi = normalized[:3] + normalized[11:14]
        for record in records:
            if record.manufacturer == extended_wmi:
                return record
    elif len(normalized) == 6:
        for record in records:
            if record.manufacturer == normalized:
                return record

    prefix = normalized[:3]
    for record in records:
        if record.prefix == prefix and record.extension is None:
            return record
    return None


def lookup_wmi(wmi: str) -> Optional[Manufacturer]:
    return get_manufacturer(wmi)


def lookup_vin(vin: str) -> Optional[Manufacturer]:
    return get_manufacturer(vin)


def lookup_manufacturer_id(manufacturer_id: int) -> Optional[VpicManufacturer]:
    """Resolve an NHTSA vPIC ManufacturerId to its manufacturer record."""
    if not isinstance(manufacturer_id, int) or isinstance(manufacturer_id, bool):
        raise TypeError("manufacturer_id must be an integer")
    return _vpic_manufacturers().get(manufacturer_id)


def lookup(value: str) -> Optional[Manufacturer]:
    return get_manufacturer(value)


def lookup_country(value: str) -> Optional[Country]:
    """Return the country record matching a VIN or country-code pattern."""
    normalized = normalize_wmi(value)
    if len(normalized) <= 2:
        for country in _countries():
            if country.cc and country.cc.upper() == normalized:
                return country

    wmi = normalized[:3]
    for country in _countries():
        if country.cc and country.cc.upper() == normalized:
            return country
        try:
            if re.match(country.re, wmi):
                return country
        except re.error:
            continue
    return None


def country_for_vin(vin: str) -> Optional[str]:
    """Return the country name inferred from a VIN."""
    country = lookup_country(vin)
    return country.country if country else None


def iter_manufacturers() -> Iterator[Manufacturer]:
    return iter(_manufacturers())


def search(
    name: Optional[str] = None,
    country: Optional[str] = None,
    prefix: Optional[str] = None,
) -> tuple[Manufacturer, ...]:
    """Search by case-insensitive manufacturer name, country, or WMI prefix."""
    name_fold = name.casefold() if name is not None else None
    country_fold = country.casefold() if country is not None else None
    prefix_fold = prefix.upper() if prefix is not None else None
    matches = []
    for record in _manufacturers():
        if name_fold is not None and name_fold not in record.name.casefold():
            continue
        if country_fold is not None and (
            record.country is None or country_fold not in record.country.casefold()
        ):
            continue
        if prefix_fold is not None and record.prefix != prefix_fold:
            continue
        matches.append(record)
    return tuple(matches)
