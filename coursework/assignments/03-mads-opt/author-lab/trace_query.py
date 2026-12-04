"""Trace which catalog fields a lookup actually queries using two fictional records."""
import json

import web
from openlibrary.catalog.add_book import load_book
from openlibrary.mocks.mock_infobase import MockSite


def main():
    site = MockSite()
    web.ctx.site = site
    site.quicksave("/authors/OL13A", "/type/author", name="Rowan Lane",
                   birth_date="1900", death_date="1918")
    site.quicksave("/authors/OL75A", "/type/author", name="Elaine Ford",
                   alternate_names=["Rowan Lane"], birth_date="1911", death_date="1999")
    observed = []
    original_query = site.things

    def record(query):
        submitted = dict(query)
        found = list(original_query(query))
        observed.append({"query": submitted, "returned_keys": found})
        return found

    site.things = record
    result = load_book.find_entity({"name": "rowan lane", "birth_date": "1911", "death_date": "1999"})
    alias_keys = list(original_query({"type": "/type/author", "alternate_names~": "rowan lane"}))
    print(json.dumps({
        "observed_queries": observed,
        "lookup_key": result["key"] if result else None,
        "direct_stored_alias_query": alias_keys,
    }, indent=2))


if __name__ == "__main__":
    main()
