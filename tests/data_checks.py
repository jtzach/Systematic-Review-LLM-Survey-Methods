"""Validate public provenance, count semantics, graph integrity and search basics.

Run with: python tests/data_checks.py
"""
import importlib.util
import json
from pathlib import Path
import re
import unittest
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("build_data", ROOT / "scripts/build_data.py")
builder = importlib.util.module_from_spec(spec)
spec.loader.exec_module(builder)


class PublicEvidenceChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = json.loads((ROOT / "data/evidence.json").read_text(encoding="utf8"))
        cls.graph = json.loads((ROOT / "data/graph.json").read_text(encoding="utf8"))
        cls.snapshot = json.loads((ROOT / "data/source_assessments.json").read_text(encoding="utf8"))
        cls.years = json.loads((ROOT / "data/year_metadata.json").read_text(encoding="utf8"))
        cls.records = cls.catalog["records"]

    def test_counts_are_catalogue_recommendations_not_study_counts(self):
        self.assertEqual(len(self.records), 181)
        ids = [r["id"] for r in self.records]
        self.assertEqual(len(ids), len(set(ids)))
        counts = self.catalog["metadata"]["counts"]
        self.assertEqual(counts["catalogueEntries"], len(ids))
        self.assertEqual(counts["eligibleRecommendations"], 64)
        self.assertEqual(counts["eligibleRecommendations"], sum(r["eligibleRecommendation"] for r in self.records))
        self.assertEqual(counts["humanVerified"], 0)
        for field in ("byStatus", "byScope", "byDomain"):
            self.assertEqual(sum(counts[field].values()), len(ids))
        self.assertIn("not final included studies", self.catalog["metadata"]["countWarning"])
        progress = self.catalog["metadata"]["reviewProgress"]
        self.assertEqual(progress["unit"], "normalized-title groups")
        self.assertEqual(progress["screened"], 14815)
        self.assertEqual(progress["excluded"], 13873)
        self.assertEqual(progress["advanced"], 274)
        self.assertEqual(progress["uncertain"], 668)
        self.assertEqual(progress["retained"], 942)
        self.assertEqual(progress["eligibilityUnresolvedAfterLinkage"], 683)
        self.assertEqual(progress["excluded"] + progress["retained"], progress["screened"])
        self.assertEqual(progress["advanced"] + progress["uncertain"], progress["retained"])
        self.assertTrue(progress["countsAreNotCatalogueEntries"])
        self.assertTrue(progress["provenance"]["recordCountsVerified"])
        self.assertTrue(progress["provenance"]["retainedGroupIdentitiesVerified"])

    def test_decisions_are_preserved(self):
        original = {r["id"]: r for r in self.snapshot["records"]}
        for record in self.records:
            self.assertEqual(record["originalDecision"], original[record["id"]]["originalDecision"])
            self.assertEqual(record["eligibleRecommendation"], original[record["id"]]["eligibleRecommendation"])
            self.assertEqual(record["verificationStatus"], "human-review-pending")
            self.assertIsNone(record["humanDecision"])
        pilot = {r["id"]: r for r in self.records}
        self.assertEqual(pilot["TRAVEL07"]["status"], "awaiting-fulltext")
        self.assertFalse(pilot["REC007486"]["eligibleRecommendation"])
        self.assertEqual(pilot["REC001566"]["status"], "uncertain")
        self.assertNotIn("own-agent-memory", pilot["TRAVEL09"]["personaSources"])
        self.assertEqual(pilot["ROAD07"]["personaSources"], ["own-agent-memory"])
        self.assertNotIn("profile-prompting", pilot["ROAD07"]["methods"])

    def test_taxonomy_and_unknown_years(self):
        mapping = {"domain": "domains", "methods": "methods", "personaSources": "personaSources", "status": "statuses", "scope": "scopes"}
        for record in self.records:
            for field, collection in mapping.items():
                allowed = {x["id"] for x in self.catalog["taxonomy"][collection]}
                values = record[field] if isinstance(record[field], list) else [record[field]]
                self.assertTrue(set(values) <= allowed, (record["id"], field))
            self.assertTrue(record["classification"]["reviewPending"])
            self.assertTrue(record["year"] is None or isinstance(record["year"], int))
        self.assertGreater(sum(r["year"] is None for r in self.records), 100)

    def test_explicit_version_years_not_identifier_or_later_publication_years(self):
        records = {r["id"]: r for r in self.records}
        self.assertEqual(sum(r["year"] is not None for r in self.records), 65)
        self.assertEqual(records["TRAVEL10"]["year"], 2025)  # assessed preprint, not the later journal article
        self.assertEqual(records["ROAD08"]["year"], 2024)  # v2 year, despite the arXiv identifier beginning 2309
        self.assertEqual(records["REC003140"]["year"], 2025)  # v2 year, despite identifier beginning 2409
        self.assertIsNone(records["ROAD09"]["year"])
        self.assertNotEqual(builder.source_identity("https://arxiv.org/pdf/2505.23262v1"), builder.source_identity("https://arxiv.org/html/2505.23262v2"))
        self.assertEqual(builder.source_identity("https://arxiv.org/pdf/2505.23262v2"), builder.source_identity("https://arxiv.org/html/2505.23262", "v2; assessed preprint"))
        for record in self.records:
            reference = record["provenance"]["yearMetadata"]
            if reference:
                self.assertEqual(reference["year"], record["year"])
                self.assertTrue(reference["humanVerificationPending"])

    def test_explicit_wrong_domain_rationales_override_generic_transport_words(self):
        records = {r["id"]: r for r in self.records}
        for id in ("REC000141", "NEW004192", "NEW003447", "REC009014", "REC005241"):
            self.assertEqual(records[id]["domain"], "other-unresolved")
            self.assertEqual(records[id]["status"], "excluded-recommendation")
        self.assertEqual(records["REC007486"]["domain"], "travel-activity")  # excluded mechanism, but a transportation task

    def test_no_local_paths_secrets_or_fulltext_payload_fields(self):
        denied_keys = {"local_file", "source_metadata_file", "cached_files", "abstract", "abstract_inverted_index", "full_text", "pdf_bytes", "api_key", "password", "access_token"}
        def walk(value):
            if isinstance(value, dict):
                self.assertFalse(set(value) & denied_keys)
                for v in value.values():
                    walk(v)
            elif isinstance(value, list):
                for v in value:
                    walk(v)
            elif isinstance(value, str):
                self.assertIsNone(re.search(r"\b[A-Za-z]:[\\/]|file://|\\\\Users\\|Bearer\s+[A-Za-z0-9._-]+", value))
        for payload in (self.catalog, self.graph, self.snapshot, self.years):
            walk(payload)
        for record in self.records:
            for url in record["sourceUrls"]:
                parts = urlsplit(url)
                self.assertIn(parts.scheme, {"http", "https"})
                self.assertTrue(parts.netloc)
                self.assertIsNone(parts.username)

    def test_graph_is_closed_and_does_not_assert_method_effectiveness(self):
        nodes = {n["id"]: n for n in self.graph["nodes"]}
        self.assertEqual(len(nodes), len(self.graph["nodes"]))
        self.assertEqual(sum(n["type"] == "report" for n in nodes.values()), len(self.records))
        self.assertFalse(self.graph["metadata"]["isGraphRAG"])
        for edge in self.graph["edges"]:
            self.assertIn(edge["source"], nodes)
            self.assertIn(edge["target"], nodes)
            self.assertIn(edge["relation"], {"tagged_as", "documented_source"})
            if edge["relation"] == "tagged_as":
                self.assertTrue(edge["inferred"])
            else:
                self.assertEqual(nodes[edge["target"]]["type"], "source")
                self.assertFalse(edge["inferred"])

    def test_search_empty_no_results_and_status_filter(self):
        self.assertEqual(len(builder.search_records(self.records, "")), 181)
        self.assertEqual(len(builder.search_records(self.records, "   ")), 181)
        self.assertEqual(builder.search_records(self.records, "no-such-record-983172"), [])
        self.assertEqual(len(builder.search_records(self.records, "", status="eligible-recommendation")), 64)
        self.assertEqual([r["id"] for r in builder.search_records(self.records, "TRAVEL01")], ["TRAVEL01"])
        self.assertEqual(builder.search_records(self.records, "sapa"), builder.search_records(self.records, "SAPA"))

    def test_build_is_reproducible_without_network_or_original_workspace(self):
        expected = {name: (ROOT / "data" / name).read_bytes() for name in ("evidence.json", "graph.json")}
        builder.build()
        for name, content in expected.items():
            self.assertEqual((ROOT / "data" / name).read_bytes(), content)


if __name__ == "__main__":
    unittest.main(verbosity=2)
