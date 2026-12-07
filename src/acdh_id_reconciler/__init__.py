import json
import os
import re
from collections.abc import Mapping
from importlib.metadata import version
from typing import Any

import requests
from AcdhArcheAssets.uri_norm_rules import get_norm_id

from .utils import normalize_wikidata_id

USER_AGENT = (
    f"acdh-id-reconciler/{version('acdh-id-reconciler')} "
    "(https://github.com/acdh-oeaw/acdh-id-reconciler/issues)"
)
WIKIAPI_BASE = "https://www.wikidata.org/w/api.php"
WIKIDATA_SPARQL_URL = "https://query.wikidata.org/sparql"
WIKIDATA_SPARQL_BATCH_SIZE = 100
WIKIAPI_URL = (
    f"{WIKIAPI_BASE}?action=wbgetentities&format=json&props=sitelinks/urls&ids="
)

REQUEST_TIMEOUT_SECONDS = float(
    os.getenv("ACDH_ID_RECONCILER_REQUEST_TIMEOUT_SECONDS", "30")
)
DEBUG = os.getenv("ACDH_ID_RECONCILER_DEBUG")
ReconciliationResult = dict[str, str]


def _qid_to_uri(qid: str) -> str:
    return f"http://www.wikidata.org/entity/{qid}"


def _run_wikidata_api_query(
    params: Mapping[str, Any], user_agent: str = USER_AGENT
) -> dict[str, Any]:
    headers = {"User-Agent": user_agent, "Accept-Encoding": "gzip"}
    response = requests.get(
        WIKIAPI_BASE,
        params=params,
        headers=headers,
        timeout=REQUEST_TIMEOUT_SECONDS,
    )
    response.raise_for_status()
    if DEBUG:
        print(response.url)
    return response.json()


def _first_qid_for_claim(
    wiki_property: str, value: str, user_agent: str = USER_AGENT
) -> str | None:
    data = _run_wikidata_api_query(
        {
            "action": "query",
            "format": "json",
            "list": "search",
            "srsearch": f"haswbstatement:{wiki_property}={value}",
            "srlimit": 5,
        },
        user_agent=user_agent,
    )
    results = data.get("query", {}).get("search", [])
    for item in results:
        qid = item.get("title", "")
        if qid.startswith("Q"):
            return qid
    return None


def _entity_by_qid(
    qid: str, user_agent: str = USER_AGENT, props: str = "claims"
) -> dict[str, Any]:
    data = _run_wikidata_api_query(
        {
            "action": "wbgetentities",
            "format": "json",
            "ids": qid,
            "props": props,
        },
        user_agent=user_agent,
    )
    return data.get("entities", {}).get(qid, {})


def _claim_value_to_string(value: Any) -> str | None:
    if isinstance(value, (str, int, float)):
        return str(value)

    if isinstance(value, dict):
        if "id" in value:
            return _qid_to_uri(value["id"])
        if "numeric-id" in value:
            entity_type = value.get("entity-type", "item")
            prefix = "Q" if entity_type == "item" else "P"
            return _qid_to_uri(f"{prefix}{value['numeric-id']}")
        if "text" in value:
            return str(value["text"])
        if "time" in value:
            return str(value["time"])

    return None


def _first_claim(entity: Mapping[str, Any], wiki_property: str) -> str | None:
    claims = entity.get("claims", {}).get(wiki_property, [])
    for statement in claims:
        mainsnak = statement.get("mainsnak", {})
        datavalue = mainsnak.get("datavalue")
        if not datavalue:
            continue
        parsed = _claim_value_to_string(datavalue.get("value"))
        if parsed is not None:
            return parsed
    return None


def gnd_to_wikidata(gnd: str, user_agent: str = USER_AGENT) -> ReconciliationResult:
    norm_id = get_norm_id(gnd)
    qid = _first_qid_for_claim("P227", norm_id, user_agent=user_agent)
    if not qid:
        return {}

    return {"wikidata": _qid_to_uri(qid), "gnd": norm_id}


def gnd_to_geonames(gnd: str, user_agent: str = USER_AGENT) -> ReconciliationResult:
    norm_id = get_norm_id(gnd)
    qid = _first_qid_for_claim("P227", norm_id, user_agent=user_agent)
    if not qid:
        return {}

    entity = _entity_by_qid(qid, user_agent=user_agent, props="claims")
    geonames_value = _first_claim(entity, "P1566")
    if geonames_value is None:
        return {}

    gnd_value = _first_claim(entity, "P227") or norm_id
    return {
        "wikidata": _qid_to_uri(qid),
        "gnd": gnd_value,
        "geonames": geonames_value,
    }


def geonames_to_gnd(
    geonames: str, user_agent: str = USER_AGENT
) -> ReconciliationResult:
    norm_id = get_norm_id(geonames)
    qid = _first_qid_for_claim("P1566", norm_id, user_agent=user_agent)
    if not qid:
        return {}

    entity = _entity_by_qid(qid, user_agent=user_agent, props="claims")
    gnd_value = _first_claim(entity, "P227")
    if gnd_value is None:
        return {}

    geonames_value = _first_claim(entity, "P1566") or norm_id
    return {
        "wikidata": _qid_to_uri(qid),
        "geonames": geonames_value,
        "gnd": gnd_value,
    }


def geonames_to_wikidata(
    geonames: str, user_agent: str = USER_AGENT
) -> ReconciliationResult:
    norm_id = get_norm_id(geonames)
    qid = _first_qid_for_claim("P1566", norm_id, user_agent=user_agent)
    if not qid:
        return {}

    return {"wikidata": _qid_to_uri(qid), "geonames": norm_id}


def wikidata_to_wikipedia(
    wikidata_uri: str, user_agent: str = USER_AGENT, wiki_lang: str = "dewiki"
) -> str:
    wiki_id = normalize_wikidata_id(wikidata_uri)
    query_url = f"{WIKIAPI_URL}{wiki_id}&sitefilter={wiki_lang}"
    r = requests.get(
        query_url,
        headers={"User-Agent": user_agent, "Accept-Encoding": "gzip"},
        timeout=REQUEST_TIMEOUT_SECONDS,
    )
    r.raise_for_status()
    result = r.json()
    wikipedia_url = result["entities"][wiki_id]["sitelinks"][wiki_lang]["url"]
    return wikipedia_url


def gnd_to_wikidata_custom(
    gnd: str, wiki_property: str, user_agent: str = USER_AGENT
) -> ReconciliationResult:
    norm_id = get_norm_id(gnd)
    qid = _first_qid_for_claim("P227", norm_id, user_agent=user_agent)
    if not qid:
        return {}

    entity = _entity_by_qid(qid, user_agent=user_agent, props="claims")
    result = {
        "wikidata": _qid_to_uri(qid),
        "gnd": _first_claim(entity, "P227") or norm_id,
    }
    custom_value = _first_claim(entity, wiki_property)
    if custom_value is not None:
        result["custom"] = custom_value
    return result


def batch_reconcile(
    ids: list[str], provided_id_type: str = "gnd", user_agent: str = USER_AGENT
) -> dict[str, dict[str, str | None]]:
    """Reconcile GND, GeoNames or Wikidata IDs via the Wikidata SPARQL endpoint."""
    if provided_id_type not in {"gnd", "geonames", "wikidata"}:
        raise ValueError(f"Unsupported identifier type: {provided_id_type}")

    results: dict[str, dict[str, str | None]] = {
        identifier: {"gnd": None, "wikidata": None, "geonames": None}
        for identifier in ids
    }
    if not ids:
        return results

    normalized_ids: dict[str, list[str]] = {}
    for identifier in ids:
        if not identifier:
            raise ValueError("Identifiers must not be empty")
        if provided_id_type == "wikidata":
            normalized = normalize_wikidata_id(identifier)
            if not re.fullmatch(r"Q[1-9][0-9]*", normalized):
                raise ValueError(f"Invalid Wikidata identifier: {identifier}")
        else:
            normalized = get_norm_id(identifier) or identifier
        normalized_ids.setdefault(normalized, []).append(identifier)

    unique_ids = list(normalized_ids)
    for offset in range(0, len(unique_ids), WIKIDATA_SPARQL_BATCH_SIZE):
        batch = unique_ids[offset : offset + WIKIDATA_SPARQL_BATCH_SIZE]
        if provided_id_type == "wikidata":
            values = " ".join(f"wd:{identifier}" for identifier in batch)
            match = f"""
            VALUES ?item {{ {values} }}
            ?item schema:version ?version .
            BIND(STRAFTER(STR(?item), "http://www.wikidata.org/entity/") AS ?input)
            OPTIONAL {{ ?item wdt:P227 ?gnd }}
            OPTIONAL {{ ?item wdt:P1566 ?geonames }}
            """
        else:
            values = " ".join(json.dumps(identifier) for identifier in batch)
            prop = "P227" if provided_id_type == "gnd" else "P1566"
            other = "geonames" if provided_id_type == "gnd" else "gnd"
            other_prop = "P1566" if provided_id_type == "gnd" else "P227"
            match = f"""
            VALUES ?input {{ {values} }}
            ?item wdt:{prop} ?input .
            BIND(?input AS ?{provided_id_type})
            OPTIONAL {{ ?item wdt:{other_prop} ?{other} }}
            """

        query = f"""
        PREFIX wd: <http://www.wikidata.org/entity/>
        PREFIX wdt: <http://www.wikidata.org/prop/direct/>
        PREFIX schema: <http://schema.org/>
        SELECT ?input ?item ?gnd ?geonames WHERE {{
            {match}
        }}
        ORDER BY ?input ?item ?gnd ?geonames
        """
        response = requests.post(
            WIKIDATA_SPARQL_URL,
            data={"query": query},
            headers={
                "User-Agent": user_agent,
                "Accept": "application/sparql-results+json",
            },
            timeout=REQUEST_TIMEOUT_SECONDS,
        )
        response.raise_for_status()
        bindings = response.json()["results"]["bindings"]
        matched: set[str] = set()
        for binding in bindings:
            normalized = binding["input"]["value"]
            if normalized in matched:
                continue
            matched.add(normalized)
            gnd = binding.get("gnd", {}).get("value")
            geonames = binding.get("geonames", {}).get("value")
            for identifier in normalized_ids[normalized]:
                results[identifier] = {
                    "gnd": f"https://d-nb.info/gnd/{gnd}" if gnd is not None else None,
                    "wikidata": binding["item"]["value"],
                    "geonames": (
                        f"https://www.geonames.org/{geonames}"
                        if geonames is not None
                        else None
                    ),
                }
    return results
