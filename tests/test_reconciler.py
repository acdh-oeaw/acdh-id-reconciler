import unittest
from importlib.metadata import version
from unittest.mock import Mock, patch

from acdh_id_reconciler import (
    batch_reconcile,
    gnd_to_geonames,
    gnd_to_wikidata,
    gnd_to_wikidata_custom,
    geonames_to_gnd,
    geonames_to_wikidata,
    wikidata_to_wikipedia,
)
from acdh_id_reconciler.utils import normalize_wikidata_id


WIKIDATA_IDS = [
    {
        "wikidata": "https://www.wikidata.org/wiki/Q1186567",
        "wikidata_norm": "Q1186567",
        "wikipedia_de": "https://de.wikipedia.org/wiki/Alexandrinski-Theater",
    },
    {
        "wikidata": "https://www.wikidata.org/wiki/Q1186567/",
        "wikidata_norm": "Q1186567",
        "wikipedia_de": "https://de.wikipedia.org/wiki/Alexandrinski-Theater",
    },
]

DATA = [
    (
        "http://d-nb.info/gnd/4074255-6/",
        {
            "wikidata": "http://www.wikidata.org/entity/Q41329",
            "gnd": "4074255-6",
            "geonames": "2772400",
        },
    ),
    (
        "https://d-nb.info/gnd/4010858-2",
        {
            "wikidata": "http://www.wikidata.org/entity/Q261664",
            "gnd": "4010858-2",
            "geonames": "2781124",
        },
    ),
]

DATA_GND_TO_WIKIDATA = [
    (
        "http://d-nb.info/gnd/4074255-6/",
        {
            "wikidata": "http://www.wikidata.org/entity/Q41329",
            "gnd": "4074255-6",
        },
    ),
    (
        "https://d-nb.info/gnd/4010858-2",
        {
            "wikidata": "http://www.wikidata.org/entity/Q261664",
            "gnd": "4010858-2",
        },
    ),
]

DATA_GND_TO_WIKIDATA_CUSTOM = [
    (
        "https://d-nb.info/gnd/118634712",
        {
            "wikidata": "http://www.wikidata.org/entity/Q215747",
            "gnd": "118634712",
            "custom": "W/Wolf_Hugo_1860_1903"
        },
    ),
    (
        "https://d-nb.info/gnd/118634712",
        {
            "wikidata": "http://www.wikidata.org/entity/Q215747",
            "gnd": "118634712",
            "custom": "W/Wolf_Hugo_1860_1903"
        },
    ),
]

DATA_GEONAMES_WIKI = [
    (
        "https://www.geonames.org/2761369",
        {
            "wikidata": "http://www.wikidata.org/entity/Q1741",
            "geonames": "2761369",
        },
    ),
    (
        "https://www.geonames.org/2633352",
        {
            "wikidata": "http://www.wikidata.org/entity/Q42462",
            "geonames": "2633352",
        },
    ),
]

DATA_GEONAMES_GND = [
    (
        "https://www.geonames.org/2761369",
        {
            "wikidata": "http://www.wikidata.org/entity/Q1741",
            "geonames": "2761369",
            "gnd": "4066009-6",
        },
    ),
    (
        "https://www.geonames.org/2633352",
        {
            "wikidata": "http://www.wikidata.org/entity/Q42462",
            "geonames": "2633352",
            "gnd": "4067205-0",
        },
    ),
]


class TestTestTest(unittest.TestCase):
    """Tests for `acdh_id_reconciler` package."""

    def setUp(self):
        """Set up test fixtures, if any."""

    def tearDown(self):
        """Tear down test fixtures, if any."""

    @patch("acdh_id_reconciler.requests.get")
    def test_wikidata_user_agent(self, get):
        response = get.return_value
        response.json.side_effect = [
            {"query": {"search": [{"title": "Q41329"}]}},
            {
                "entities": {
                    "Q1186567": {
                        "sitelinks": {
                            "dewiki": {"url": "https://de.wikipedia.org/wiki/Test"}
                        }
                    }
                }
            },
        ]
        gnd_to_wikidata("4074255-6")
        wikidata_to_wikipedia("Q1186567")
        for call in get.call_args_list:
            user_agent = call.kwargs["headers"]["User-Agent"]
            self.assertIn(f"acdh-id-reconciler/{version('acdh-id-reconciler')}", user_agent)
            self.assertIn("https://github.com/acdh-oeaw/acdh-id-reconciler/issues", user_agent)

    @patch("acdh_id_reconciler.requests.get")
    def test_custom_user_agent_is_preserved(self, get):
        get.return_value.json.side_effect = [
            {"query": {"search": []}},
            {
                "entities": {
                    "Q1186567": {
                        "sitelinks": {
                            "dewiki": {"url": "https://de.wikipedia.org/wiki/Test"}
                        }
                    }
                }
            },
        ]
        gnd_to_wikidata("4074255-6", user_agent="Example/1.0 (contact@example.org)")
        wikidata_to_wikipedia("Q1186567", user_agent="Example/1.0 (contact@example.org)")
        for call in get.call_args_list:
            self.assertEqual(
                call.kwargs["headers"]["User-Agent"], "Example/1.0 (contact@example.org)"
            )

    def test_001_gnd_to_geonames(self):
        for x in DATA:
            result = gnd_to_geonames(x[0])
            self.assertEqual(result, x[1])

    def test_002_gnd_to_wikidata(self):
        for x in DATA_GND_TO_WIKIDATA:
            result = gnd_to_wikidata(x[0])
            self.assertEqual(result, x[1])

    def test_003_geonames_to_wikidata(self):
        for x in DATA_GEONAMES_WIKI:
            result = geonames_to_wikidata(x[0])
            self.assertEqual(result, x[1])

    def test_004_geonames_to_gnd(self):
        for x in DATA_GEONAMES_GND:
            result = geonames_to_gnd(x[0])
            self.assertEqual(result, x[1])

    def test_005_wikidata_normlalizer(self):
        for x in WIKIDATA_IDS:
            normalized_id = normalize_wikidata_id(x["wikidata"])
            self.assertEqual(normalized_id, x["wikidata_norm"])

    def test_006_wikidata_to_wikipedia(self):
        for x in WIKIDATA_IDS:
            wikipedia = wikidata_to_wikipedia(x["wikidata"])
            self.assertEqual(wikipedia, x["wikipedia_de"])

    def test_007_wikidata_to_geonames_custom(self):
        gnd = "https://d-nb.info/gnd/118566512"
        custom_prop = "P21"
        results = gnd_to_wikidata_custom(gnd, custom_prop)
        self.assertEqual(results["custom"], "http://www.wikidata.org/entity/Q6581097")

    def test_008_gnd_to_wikidata_custom(self):
        for x in DATA_GND_TO_WIKIDATA_CUSTOM:
            custom = "P6194"
            result = gnd_to_wikidata_custom(x[0], custom)
            self.assertEqual(result, x[1])

    @patch("acdh_id_reconciler.requests.post")
    def test_batch_reconcile_gnd(self, post):
        post.return_value.json.return_value = {
            "results": {
                "bindings": [
                    {
                        "input": {"value": "4074255-6"},
                        "item": {"value": "http://www.wikidata.org/entity/Q41329"},
                        "gnd": {"value": "4074255-6"},
                        "geonames": {"value": "2772400"},
                    },
                    {
                        "input": {"value": "4074255-6"},
                        "item": {"value": "http://www.wikidata.org/entity/Q999"},
                        "gnd": {"value": "4074255-6"},
                    },
                ]
            }
        }
        uri = "http://d-nb.info/gnd/4074255-6/"
        result = batch_reconcile([uri, "4074255-6", "missing"])
        expected = {
            "gnd": "https://d-nb.info/gnd/4074255-6",
            "wikidata": "http://www.wikidata.org/entity/Q41329",
            "geonames": "https://www.geonames.org/2772400",
        }
        self.assertEqual(result[uri], expected)
        self.assertEqual(result["4074255-6"], expected)
        self.assertEqual(
            result["missing"], {"gnd": None, "wikidata": None, "geonames": None}
        )
        kwargs = post.call_args.kwargs
        self.assertIn('VALUES ?input { "4074255-6" "missing" }', kwargs["data"]["query"])
        self.assertIn("?item wdt:P227 ?input", kwargs["data"]["query"])
        self.assertIn("OPTIONAL { ?item wdt:P1566 ?geonames }", kwargs["data"]["query"])
        self.assertEqual(kwargs["headers"]["Accept"], "application/sparql-results+json")
        post.return_value.raise_for_status.assert_called_once()

    @patch("acdh_id_reconciler.requests.post")
    def test_batch_reconcile_geonames_and_wikidata(self, post):
        cases = [
            (
                "geonames",
                "https://www.geonames.org/2761369",
                "2761369",
                'VALUES ?input { "2761369" }',
                "?item wdt:P1566 ?input",
                {"geonames": {"value": "2761369"}},
                {"gnd": None, "wikidata": "http://www.wikidata.org/entity/Q1741",
                 "geonames": "https://www.geonames.org/2761369"},
            ),
            (
                "wikidata",
                "https://www.wikidata.org/wiki/Q1741/",
                "Q1741",
                "VALUES ?item { wd:Q1741 }",
                "?item schema:version ?version",
                {"gnd": {"value": "4066009-6"}},
                {"gnd": "https://d-nb.info/gnd/4066009-6",
                 "wikidata": "http://www.wikidata.org/entity/Q1741", "geonames": None},
            ),
        ]
        for id_type, identifier, normalized, values, match, claims, expected in cases:
            with self.subTest(id_type=id_type):
                post.return_value.json.return_value = {
                    "results": {
                        "bindings": [{
                            "input": {"value": normalized},
                            "item": {"value": "http://www.wikidata.org/entity/Q1741"},
                            **claims,
                        }]
                    }
                }
                self.assertEqual(
                    batch_reconcile([identifier], id_type, user_agent="Test/1.0"),
                    {identifier: expected},
                )
                kwargs = post.call_args.kwargs
                self.assertIn(values, kwargs["data"]["query"])
                self.assertIn(match, kwargs["data"]["query"])
                self.assertEqual(kwargs["headers"]["User-Agent"], "Test/1.0")

    @patch("acdh_id_reconciler.requests.post")
    def test_batch_reconcile_empty_invalid_and_escaped(self, post):
        self.assertEqual(batch_reconcile([]), {})
        with self.assertRaises(ValueError):
            batch_reconcile([], "other")
        with self.assertRaises(ValueError):
            batch_reconcile([""], "gnd")
        with self.assertRaises(ValueError):
            batch_reconcile(["Q1 } ?s ?p ?o"], "wikidata")
        post.assert_not_called()
        post.return_value.json.return_value = {"results": {"bindings": []}}
        batch_reconcile(['a"b\nc'])
        self.assertIn(r'"a\"b\nc"', post.call_args.kwargs["data"]["query"])

    @patch("acdh_id_reconciler.requests.post")
    def test_batch_reconcile_surfaces_request_errors(self, post):
        post.return_value.raise_for_status.side_effect = RuntimeError("request failed")
        with self.assertRaisesRegex(RuntimeError, "request failed"):
            batch_reconcile(["Q1"], "wikidata")

    @patch("acdh_id_reconciler.requests.post")
    def test_batch_reconcile_splits_unique_ids(self, post):
        first = Mock()
        second = Mock()
        first.json.return_value = {"results": {"bindings": [{
            "input": {"value": "1000"},
            "item": {"value": "http://www.wikidata.org/entity/Q1"},
            "gnd": {"value": "1000"},
        }]}}
        second.json.return_value = {"results": {"bindings": [{
            "input": {"value": "1100"},
            "item": {"value": "http://www.wikidata.org/entity/Q2"},
            "gnd": {"value": "1100"},
        }]}}
        post.side_effect = [first, second]
        ids = [str(number) for number in range(1000, 1101)]
        alias = "https://d-nb.info/gnd/1000"
        result = batch_reconcile([*ids, alias])
        self.assertEqual(post.call_count, 2)
        first_query = post.call_args_list[0].kwargs["data"]["query"]
        second_query = post.call_args_list[1].kwargs["data"]["query"]
        self.assertIn('"1000"', first_query)
        self.assertIn('"1099"', first_query)
        self.assertNotIn('"1100"', first_query)
        self.assertIn('VALUES ?input { "1100" }', second_query)
        self.assertEqual(result[alias], result["1000"])
        self.assertEqual(result["1100"]["wikidata"], "http://www.wikidata.org/entity/Q2")
        self.assertEqual(result["1099"]["wikidata"], None)

    @patch("acdh_id_reconciler.requests.post")
    def test_batch_reconcile_surfaces_later_batch_failure(self, post):
        first = Mock()
        first.json.return_value = {"results": {"bindings": []}}
        second = Mock()
        second.raise_for_status.side_effect = RuntimeError("second batch failed")
        post.side_effect = [first, second]
        with self.assertRaisesRegex(RuntimeError, "second batch failed"):
            batch_reconcile([f"Q{number}" for number in range(1, 102)], "wikidata")
