# acdh-id-reconciler

python package to reconcile GND and GeoNames IDs via WikiData.

[![Test](https://github.com/acdh-oeaw/acdh-id-reconciler/actions/workflows/test.yml/badge.svg)](https://github.com/acdh-oeaw/acdh-id-reconciler/actions/workflows/test.yml)
[![PyPI version](https://badge.fury.io/py/acdh-id-reconciler.svg)](https://badge.fury.io/py/acdh-id-reconciler)
[![codecov](https://codecov.io/gh/acdh-oeaw/acdh-id-reconciler/branch/main/graph/badge.svg?token=WY0Q1GRIG1)](https://codecov.io/gh/acdh-oeaw/acdh-id-reconciler)
[![flake8 Lint](https://github.com/acdh-oeaw/acdh-id-reconciler/actions/workflows/lint.yml/badge.svg)](https://github.com/acdh-oeaw/acdh-id-reconciler/actions/workflows/lint.yml)

## install

```shell
pip install acdh-id-reconciler
```

```shell
uv add acdh-id-reconciler
```

## use

Requests to Wikidata use a User-Agent identifying this package and its issue
tracker. Applications can pass `user_agent` to any reconciliation function to
identify themselves instead, for example
`user_agent="MyApp/1.0 (https://example.org/contact)"`. Use a real contact URL
or email address so Wikimedia can reach the application's operator.

### Batch reconciliation

`batch_reconcile` accepts a list of IDs or URIs and a `provided_id_type` of
`"gnd"` (the default), `"geonames"`, or `"wikidata"`. It queries the
Wikidata SPARQL endpoint and returns a dictionary keyed by the original input.
Values are URIs; unavailable identifiers are `None`. An unmatched input has
`None` for all three fields. If there are multiple matches, the first ordered
SPARQL result is returned. Large inputs are sent in batches of up to 100 unique
normalized IDs; a failed request raises an error rather than returning partial
results.

```python
from acdh_id_reconciler import batch_reconcile

results = batch_reconcile(["4074255-6", "https://d-nb.info/gnd/4010858-2"])
# {
#     "4074255-6": {
#         "gnd": "https://d-nb.info/gnd/4074255-6",
#         "wikidata": "http://www.wikidata.org/entity/Q41329",
#         "geonames": "https://www.geonames.org/2772400",
#     },
#     ...
# }
```

### from GND to WikiData and GeoNames ID

```python
from acdh_id_reconciler import gnd_to_geonames

test = "https://d-nb.info/gnd/4010858-2"
results = gnd_to_geonames(test)
print(results)
# {'wikidata': 'http://www.wikidata.org/entity/Q261664', 'gnd': '4010858-2', 'geonames': '2781124'}
```

### from GND to WikiData

```python
from acdh_id_reconciler import gnd_to_wikidata

test = "https://d-nb.info/gnd/4074255-6"
results = gnd_to_wikidata(test)
print(results)
# {'wikidata': 'http://www.wikidata.org/entity/Q41329', 'gnd': '4074255-6'}
```

### from GND to WikiData plus Custom-ID

   ```python
from acdh_id_reconciler import gnd_to_wikidata_custom

test = "https://d-nb.info/gnd/118634712"
custom = "P6194" # https://www.wikidata.org/wiki/Property:P6194
results = gnd_to_wikidata_custom(test, custom)
print(results)
# {'wikidata': 'http://www.wikidata.org/entity/Q215747', 'gnd': '118634712', 'custom': 'W/Wolf_Hugo_1860_1903'}
```

### from Geonames to WikiData

```python
from acdh_id_reconciler import geonames_to_wikidata

test = "https://www.geonames.org/2761369"
results = geonames_to_wikidata(test)
print(results)
# {'wikidata': 'http://www.wikidata.org/entity/Q1741', 'geonames': '2761369'}
```

### from Geonames to GND

```python
from acdh_id_reconciler import geonames_to_gnd

test = "https://www.geonames.org/2761369"
results = geonames_to_gnd(test)
print(results)
# {'wikidata': 'http://www.wikidata.org/entity/Q1741', 'geonames': '2761369', 'gnd': '4066009-6'}
```

### from Wikidata to Wikipedia

```python
from acdh_id_reconciler import wikidata_to_wikipedia

test = "https://www.wikidata.org/wiki/Q1186567/"
result = wikidata_to_wikipedia(test)
print(result)
# 'https://de.wikipedia.org/wiki/Alexandrinski-Theater'

# default language is set to german, can be changed by settings param result e.g. `wiki_lang='enwiki'`
result = wikidata_to_wikipedia(test, wiki_lang='enwiki')
print(result)
# 'https://en.wikipedia.org/wiki/Alexandrinsky_Theatre'
