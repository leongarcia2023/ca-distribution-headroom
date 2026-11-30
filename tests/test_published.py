import copy
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("published", ROOT / "pipeline/run_published.py")
p = importlib.util.module_from_spec(spec)
spec.loader.exec_module(p)


class PublishedEvidenceTests(unittest.TestCase):
    def setUp(self):
        self.config = json.loads((ROOT / "manifest/CA.json").read_text())
        self.row = {"attributes": {"OBJECTID": 1, "idnumber": "00101", "substationid": "001",
            "substationname": "Example", "bankname": "Example Bank 1", "facilitytype": "BANK",
            "facilityratingmw": 50, "facilityloadingmw2026": 10, "facilityloadingmw2027": 12,
            "last_update_on_map": "08/21/2026"}, "geometry": {"x": -121, "y": 37}}
        self.data = {"pge_loading": [self.row], "pge_needs": [{"attributes": {
            "substationid": "001", "primarydriver": "N/A", "distributionservicerequired": "N/A",
            "anticipatedneeddate": "None"}}]}

    def records(self):
        return p.pge_records(self.config, self.data, [2026, 2027])

    def test_sentinel_cannot_create_headroom(self):
        self.row["attributes"]["facilityloadingmw2026"] = -99.99
        records = self.records()
        self.assertIsNone(records[0]["planning_margin_mw"])
        self.assertEqual(p.shortlist(p.screen_assets(records, [2026, 2027]), 20, 1.25), [])

    def test_real_negative_load_retained_but_held(self):
        self.row["attributes"]["facilityloadingmw2026"] = -3.09
        records = self.records()
        self.assertEqual(records[0]["forecast_load_mw"], -3.09)
        self.assertTrue(p.screen_assets(records, [2026, 2027])[0]["issues"])

    def test_missing_year_is_not_zero(self):
        assets = p.screen_assets(self.records()[:1], [2026, 2027])
        self.assertIn("incomplete_forecast_horizon", assets[0]["issues"])
        self.assertEqual(p.shortlist(assets, 20, 1.25), [])

    def test_same_bank_must_work_in_every_year(self):
        a = self.records()
        b = copy.deepcopy(a)
        for r in b:
            r["asset_id"] = "PG&E:00102"
        a[0]["planning_margin_mw"], a[1]["planning_margin_mw"] = 40, 5
        b[0]["planning_margin_mw"], b[1]["planning_margin_mw"] = 5, 40
        self.assertEqual(p.shortlist(p.screen_assets(a+b, [2026, 2027]), 20, 1.25), [])

    def test_banks_do_not_sum_and_station_count_deduplicates(self):
        a = self.records()
        b = copy.deepcopy(a)
        for r in b:
            r["asset_id"] = "PG&E:00102"
        for r in a+b:
            r["planning_margin_mw"] = 15
        assets = p.screen_assets(a+b, [2026, 2027])
        self.assertEqual(p.shortlist(assets, 20, 1.25), [])
        self.assertEqual(len(p.shortlist(assets, 5, 1.25)), 1)

    def test_other_asset_grid_need_travels_with_site(self):
        self.data["pge_needs"][0]["attributes"].update(
            facilityid="other_feeder", distributionservicerequired="Voltage")
        screen = p.shortlist(p.screen_assets(self.records(), [2026, 2027]), 20, 1.25)
        self.assertTrue(screen[0]["site_grid_need_flag"])

    def test_duplicate_bank_identity_fails(self):
        duplicate = copy.deepcopy(self.row)
        duplicate["attributes"]["facilityratingmw"] = 500
        self.data["pge_loading"].append(duplicate)
        with self.assertRaisesRegex(p.EvidenceError, "Duplicate source identity"):
            self.records()

    def test_missing_location_kept_for_review(self):
        self.row["geometry"] = None
        assets = p.screen_assets(self.records(), [2026, 2027])
        self.assertEqual(len(assets), 1)
        self.assertIn("missing_location", assets[0]["issues"])

    def test_count_without_identity_coverage_is_insufficient(self):
        meta = {"object_id_field": "OBJECTID", "object_ids": [1, 2], "count_reported": 2}
        with self.assertRaises(p.EvidenceError):
            p.validate_rows([self.row, self.row], meta)
        with self.assertRaises(p.EvidenceError):
            p.validate_rows([self.row], meta)

    def test_offline_snapshot_tamper_is_detected(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp)
            p.write_json(dest / "rows.json", [self.row])
            p.write_json(dest / "schema.json", {})
            p.write_json(dest / "meta.json", {"endpoint": "https://example.invalid/layer",
                "object_id_field": "OBJECTID", "object_ids": [1], "count_reported": 1,
                "rows_sha256": p.digest(dest / "rows.json"), "schema_sha256": p.digest(dest / "schema.json")})
            self.row["attributes"]["facilityratingmw"] = 9999
            p.write_json(dest / "rows.json", [self.row])
            with self.assertRaisesRegex(p.EvidenceError, "checksum"):
                p.fetch("https://example.invalid/layer", dest, offline=True)

    def sce_data(self, margin=-5, rating=50, load=55):
        return {"sce_planning": [{"attributes": {"objectid": 1, "substation_name": "Example 66/12",
            "year_value": "2026", "fac_load_limit": rating, "cumulative_demand": load, "subst_capacity": margin}}],
            "sce_locations": [{"attributes": {"objectid": 2, "substation_name": "Example 66/12",
                "year": "2026", "subst_capacity_y1": max(margin, 0), "grid_need": "NA", "deficiency_year": "NA"},
                "geometry": {"x": -118, "y": 34}}],
            "sce_publication": [{"attributes": {"extract_name": "GNA", "fgdb_date": "08-27-2026"}}]}

    def test_sce_negative_margin_survives_map_zero_floor(self):
        records = p.sce_records(self.config, self.sce_data(), [2026])
        self.assertEqual(records[0]["planning_margin_mw"], -5)
        self.assertEqual(records[0]["map_crosscheck"], "zero_floor")

    def test_sce_withheld_components_do_not_replace_published_margin(self):
        records = p.sce_records(self.config, self.sce_data(35, -9999, -9999), [2026])
        self.assertEqual(records[0]["planning_margin_mw"], 35)
        self.assertIsNone(records[0]["rating_mw"])
        self.assertEqual(records[0]["crosscheck"], "components_withheld")

    def test_sce_cross_source_disagreement_fails(self):
        data = self.sce_data()
        data["sce_locations"][0]["attributes"]["subst_capacity_y1"] = 30
        with self.assertRaisesRegex(p.EvidenceError, "map/table mismatch"):
            p.sce_records(self.config, data, [2026])

    def test_sce_wrong_arithmetic_fails(self):
        with self.assertRaisesRegex(p.EvidenceError, "component arithmetic"):
            p.sce_records(self.config, self.sce_data(30, 50, 55), [2026])

    def test_supporting_layer_only_asset_is_not_silently_dropped(self):
        data = self.sce_data()
        data.update(pge_loading=[], pge_needs=[])
        data["sce_planning"] = []
        gaps = p.coverage_gaps(data)
        self.assertEqual(len(gaps), 1)
        self.assertEqual(gaps[0]["asset"], "Example 66/12")
        self.assertIsNone(gaps[0]["planning_margin_mw"])

    def test_mva_is_not_accepted_as_mw(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.config["unit"] = "MVA"
            config_path = Path(tmp) / "config.json"
            p.write_json(config_path, self.config)
            with self.assertRaisesRegex(p.EvidenceError, "Unsupported source semantics"):
                p.build(config_path, Path(tmp) / "out", offline=True)

    def test_nonfinite_numbers_fail(self):
        for n in (float("nan"), float("inf"), "-Infinity"):
            with self.assertRaises(p.EvidenceError):
                p.number(n)


if __name__ == "__main__":
    unittest.main()
