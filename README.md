# Libre-WMI
LibreWMI - Free WMI (World Manufacturers Identifiers)

There is about 33000 allocated WMI's and this is an attempt to expose them as data items, to be transformed into usable structures.



The source of this data is somewhat dated but the nature of WMI's is that once they are allocated, they live on for years and do not change much. As  WMI's indicate a global use, they are issued for anything that moves on wheels, bands or floats on water even and are manufactured in greater numbers than 500 units per year.



The data as it currently sits are missing details and has not been transformed into usable structures, yet. Some entries/issues might be missing all together and some needs translations to English.

## Python library

Install the library locally:

```console
pip install .
```

Look up a manufacturer by WMI or VIN:

```python
import libre_wmi

manufacturer = libre_wmi.lookup("1G1...")
print(manufacturer.name)
print(manufacturer.country)

# 6-character WMIs with extensions are supported as well
manufacturer = libre_wmi.lookup("109001")
```

For WMI records linked to NHTSA vPIC, resolve the official `ManufacturerId`:

```python
wmi = libre_wmi.lookup_wmi("1L9550")
if wmi is not None and wmi.manufacturer_id is not None:
    manufacturer = libre_wmi.lookup_manufacturer_id(wmi.manufacturer_id)
    if manufacturer is not None:
        print(manufacturer.name)
```

Infer a country from a VIN:

```python
country = libre_wmi.lookup_country("WBA...")
print(country.country)
# or
print(libre_wmi.country_for_vin("WBA..."))
```

Search the dataset:

```python
for item in libre_wmi.search(country="United States", name="Trailer"):
    print(item.manufacturer, item.name)
```

### Data coverage and sources

The original records are retained. The dataset also includes WMI records absent
from the original list that were created in NHTSA's vPIC database from 2015
through November 2025. These additions include trailers, motorcycles, trucks,
buses, passenger vehicles, and other vehicle types. Each imported record exposes
`source` and `created_on` fields. `created_on` is the vPIC database entry date;
it does not establish when the identifier was first allocated.

The vPIC additions were taken from the pinned
[WMI table snapshot](https://raw.githubusercontent.com/way-platform/vin-go/9620f2fe5982730683cc61a4eb882f84099488ba/data/vpic/wmi.csv)
in [way-platform/vin-go](https://github.com/way-platform/vin-go), which
identifies NHTSA vPIC as its data source. This improves coverage but is not a
complete global allocation registry. Identified French, German, Portuguese,
and Spanish vehicle-type descriptions have been translated to English.
Manufacturer names remain in their source form. Missing country values are
filled only when the repository's existing WMI country rules identify a match;
unmatched values remain empty.

WMI records are linked to vPIC `ManufacturerId` values only when the pinned
vPIC WMI table contains an exact matching WMI. Records without a direct match
have `manufacturer_id=None`; the bundled `vpic-manufacturers.csv` resolves IDs
present on matched records. The pinned vPIC manufacturer table is at
[`data/vpic/manufacturer.csv`](https://raw.githubusercontent.com/way-platform/vin-go/9620f2fe5982730683cc61a4eb882f84099488ba/data/vpic/manufacturer.csv).

For European coverage, the German Federal Motor Transport Authority (KBA) is
another useful source; its WMI data is included in the pinned
[vin-go snapshot](https://github.com/way-platform/vin-go/tree/9620f2fe5982730683cc61a4eb882f84099488ba/data/kba).
The pinned vPIC data does not provide complete coverage of Asian WMI
assignments, so unmatched records are not assigned inferred manufacturer IDs.

### Regional WMI candidates for investigation

`source/wmi-investigation.yaml` is a separate, non-runtime list of prefixes found
in the pinned
[Wikibooks](https://github.com/way-platform/vin-go/blob/9620f2fe5982730683cc61a4eb882f84099488ba/data/wikibooks/wmi.csv)
and
[Wikipedia](https://github.com/way-platform/vin-go/blob/9620f2fe5982730683cc61a4eb882f84099488ba/data/wikipedia/wmi.csv)
lists but absent from this dataset by three-character prefix. It contains 150
Africa-range, 16 Oceania-range, and 39 South America-range candidate prefixes.
These are unverified leads, not confirmed new allocations or evidence of
allocation dates; names and source links are retained separately for review.
Wikibooks and Wikipedia content is subject to its applicable attribution and
share-alike terms, which should be reviewed before redistributing derived data.

The initial structured-source screening of the 48 prefixes listed by both
sites is recorded in `source/wmi-crosslisted-review.yaml`: 39 remain
unverified against the pinned vPIC and KBA tables; eight occur as KBA `WMI2`
values paired with another `WMI1` (including ambiguous or conflicting
manufacturer labels); and `6G3` has an exact vPIC record dated in 2015. The
vPIC date is a database-entry date, not proof of allocation timing. No
post-2015 allocation was confirmed by this screening.

A matching structured-source screen for the 157 candidates present in only one
secondary list is recorded in `source/wmi-single-source-review.yaml`. Two
prefixes (`HA7` and `HES`) occur exactly as KBA `WMI1` records, for Jinan
Qingqi KR in China and smart Automobile in China respectively; the table gives
no allocation dates. Another 55 appear only in KBA `WMI2` fields paired with a
different `WMI1`, and 100 were not found in either structured table. None of
these checks alone confirms a post-2015 allocation.
