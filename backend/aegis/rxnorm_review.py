"""Offline, read-only candidate matching against an operator-supplied NLM RRF release.

Never consumed as an approval. RXNREL describes the relationship of CUI2 to CUI1.
"""
from collections import defaultdict
from hashlib import file_digest
from zipfile import ZipFile


def product_candidates(path, expected_digest, codes):
    """Return restricted review material for exact codes, including incomplete mappings."""
    with path.open("rb") as source:
        if file_digest(source, "sha256").hexdigest() != expected_digest:
            raise ValueError("release_digest")
        with ZipFile(source) as release:
            names = {}
            with release.open("rrf/RXNCONSO.RRF") as terms:
                for line in terms:
                    row = line.decode("utf-8").split("|")
                    if row[11] == "RXNORM" and row[16] == "N" and row[12] in {
                        "SCD", "SBD", "IN", "SCDC", "PIN",
                    }:
                        names[row[0]] = (row[12], row[14])
            edges = defaultdict(set)
            with release.open("rrf/RXNREL.RRF") as relations:
                for line in relations:
                    row = line.split(b"|")
                    if row[7] not in (b"consists_of", b"has_ingredient", b"has_precise_ingredient",
                                      b"form_of", b"tradename_of"):
                        continue
                    if row[10] != b"RXNORM" or row[14] not in (b"", b"N"):
                        continue
                    edges[row[4].decode(), row[7].decode()].add(row[0].decode())

    def kind(code):
        return names.get(code, (None,))[0]

    result = {}
    for code in codes:
        if kind(code) not in ("SCD", "SBD"):
            continue
        components = edges.get((code, "consists_of"), ())
        ingredients = set()
        complete = bool(components)
        for component in components:
            links = set(edges.get((component, "has_ingredient"), ()))
            for precise in edges.get((component, "has_precise_ingredient"), ()):
                base = edges.get((precise, "form_of"), ())
                if kind(precise) != "PIN" or len(base) != 1:
                    complete = False
                links.update(base)
            if kind(component) != "SCDC" or len(links) != 1 or any(kind(i) != "IN" for i in links):
                complete = False
            ingredients.update(links)
        generic = {code} if kind(code) == "SCD" else edges.get((code, "tradename_of"), ())
        result[code] = {
            "label": names[code][1],
            "generic_codes": sorted(i for i in generic if kind(i) == "SCD"),
            "ingredients": {i: names[i][1] for i in sorted(ingredients)} if complete else {},
        }
    return result
