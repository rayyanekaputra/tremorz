"""Themed word lists for ``--function-names`` (cosmetic mangling vocabularies).

Each list holds valid Python identifiers that are not builtins or keywords, so
they are safe to use as generated names. When a list is exhausted the mangler
appends a numeric suffix (``corgi``, ``pug``, ..., ``corgi2``), so uniqueness
never depends on the list being long enough.
"""

from __future__ import annotations

FOOD = [
    "apple", "bagel", "caper", "donut", "eclair", "fig", "gnocchi", "honey",
    "icing", "jam", "kiwi", "lychee", "mango", "nacho", "olive", "pecan",
    "quiche", "radish", "scone", "tofu", "udon", "vanilla", "waffle", "yam",
    "ziti",
]

DOGS = [
    "corgi", "pug", "husky", "beagle", "collie", "poodle", "spaniel", "boxer",
    "dachshund", "terrier", "shiba", "akita", "whippet", "setter", "pointer",
    "mastiff", "samoyed", "vizsla", "basenji", "malamute",
]

THEMES = {
    "food": FOOD,
    "dogs": DOGS,
}
