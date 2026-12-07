import unittest
from importlib.metadata import version
from unittest.mock import patch

from acdh_id_reconciler import (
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
