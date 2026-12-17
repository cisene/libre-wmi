import unittest

import libre_wmi


class LibreWmiTests(unittest.TestCase):
    def test_lookup_wmi_prefix(self):
        manufacturer = libre_wmi.lookup("100")
        self.assertIsNotNone(manufacturer)
        self.assertEqual(manufacturer.name, "MO Trailer Corp")

    def test_lookup_extended_manufacturer(self):
        manufacturer = libre_wmi.lookup("109001")
        self.assertIsNotNone(manufacturer)
        self.assertEqual(manufacturer.extension, "001")
        self.assertEqual(manufacturer.name, "Schien Body & Equipment Company")

    def test_lookup_extended_wmi_from_vin(self):
        manufacturer = libre_wmi.lookup_vin("1L9ABCDEFGH550XYZ")
        self.assertIsNotNone(manufacturer)
        self.assertEqual(manufacturer.manufacturer, "1L9550")

    def test_vpic_manufacturer_id_resolves(self):
        wmi = libre_wmi.lookup_wmi("1L9550")
        self.assertIsNotNone(wmi)
        self.assertEqual(wmi.manufacturer_id, 13864)
        manufacturer = libre_wmi.lookup_manufacturer_id(wmi.manufacturer_id)
        self.assertIsNotNone(manufacturer)
        self.assertEqual(manufacturer.name, "LIQUID PARTNERS OF AMERICA LLC")

    def test_unmatched_wmi_has_no_vpic_manufacturer_id(self):
        wmi = libre_wmi.lookup_wmi("100")
        self.assertIsNotNone(wmi)
        self.assertIsNone(wmi.manufacturer_id)
        self.assertIsNone(libre_wmi.lookup_manufacturer_id(-1))

    def test_exact_six_character_vpic_wmis_are_added(self):
        expected = {
            "1G9000": (11829, "GREEN ELEC-MOTOR INC."),
            "3P9000": (11213, "OPERBUS S.A. DE C.V."),
            "1F9000": (9940, "HEAT INNOVATIONS INC."),
        }
        for wmi_code, (manufacturer_id, name) in expected.items():
            with self.subTest(wmi=wmi_code):
                wmi = libre_wmi.lookup_wmi(wmi_code)
                self.assertIsNotNone(wmi)
                self.assertEqual(wmi.manufacturer_id, manufacturer_id)
                manufacturer = libre_wmi.lookup_manufacturer_id(manufacturer_id)
                self.assertIsNotNone(manufacturer)
                self.assertEqual(manufacturer.name, name)

    def test_incomplete_low_volume_wmi_is_not_guessed(self):
        self.assertIsNone(libre_wmi.lookup_wmi("KL9"))

    def test_imported_manufacturer_has_provenance(self):
        manufacturer = libre_wmi.lookup("7F7")
        self.assertIsNotNone(manufacturer)
        self.assertEqual(manufacturer.name, "ARCIMOTO INC.")
        self.assertEqual(manufacturer.source, "NHTSA vPIC")
        self.assertEqual(manufacturer.created_on, "2016-02-08 09:44:25.983")

    def test_lookup_vin_uses_prefix(self):
        manufacturer = libre_wmi.lookup_vin("100ABC123")
        self.assertIsNotNone(manufacturer)
        self.assertEqual(manufacturer.prefix, "100")

    def test_country_lookup(self):
        country = libre_wmi.lookup_country("WBA...")
        self.assertIsNotNone(country)
        self.assertEqual(country.country, "Germany")

    def test_country_lookup_full_vin(self):
        country = libre_wmi.lookup_country("WBA00000000000000")
        self.assertIsNotNone(country)
        self.assertEqual(country.country, "Germany")

    def test_empty_country_is_filled_from_prefix_rules(self):
        manufacturer = libre_wmi.lookup("6AJ")
        self.assertIsNotNone(manufacturer)
        self.assertEqual(manufacturer.country, "Australia")

    def test_vehicle_type_translation(self):
        manufacturer = libre_wmi.lookup("3A0")
        self.assertIsNotNone(manufacturer)
        self.assertEqual(manufacturer.vehicle_types, ("Semi-Trailers",))

    def test_manufacturers_are_sorted_by_prefix(self):
        prefixes = [item.prefix for item in libre_wmi.iter_manufacturers()]
        self.assertEqual(prefixes, sorted(prefixes))

    def test_search(self):
        matches = libre_wmi.search(prefix="100")
        self.assertGreaterEqual(len(matches), 1)


if __name__ == "__main__":
    unittest.main()
