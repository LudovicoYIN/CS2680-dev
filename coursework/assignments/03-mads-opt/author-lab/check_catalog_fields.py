"""Check stored aliases, identical dates, explicit surnames, and numeric-key tie breaking."""
import unittest
from unittest.mock import patch

import web
from openlibrary.catalog.add_book import load_book
from openlibrary.mocks.mock_infobase import MockSite


class CatalogFields(unittest.TestCase):
    def setUp(self):
        self.site = MockSite()
        current = patch.dict(web.ctx, site=self.site)
        current.start()
        self.addCleanup(current.stop)

    def save(self, key, name, **fields):
        self.site.quicksave(key, "/type/author", name=name, **fields)

    def test_alias_after_same_name_with_wrong_dates(self):
        self.save("/authors/OL13A", "Rowan Lane", birth_date="1900", death_date="1918")
        self.save("/authors/OL75A", "Elaine Ford", alternate_names=["Rowan Lane"],
                  birth_date="1911", death_date="1999")
        result = load_book.find_entity({"name": "rowan lane", "birth_date": "1911", "death_date": "1999"})
        self.assertIsNotNone(result)
        self.assertEqual(result["key"], "/authors/OL75A")

    def test_surname_with_both_dates(self):
        self.save("/authors/OL82A", "Mira Reed", surname="Reed", birth_date="1912", death_date="1998")
        result = load_book.find_entity({"name": "Moira Reed", "surname": "reed",
                                        "birth_date": "1912", "death_date": "1998"})
        self.assertIsNotNone(result)
        self.assertEqual(result["key"], "/authors/OL82A")

    def test_surname_with_one_date_does_not_identify_an_author(self):
        self.save("/authors/OL82A", "Mira Reed", surname="Reed", birth_date="1912", death_date="1998")
        result = load_book.find_entity({"name": "Moira Reed", "surname": "Reed", "birth_date": "1912"})
        self.assertIsNone(result)

    def test_wildcard_prefers_lower_numeric_key(self):
        self.save("/authors/OL129A", "Mira Reed")
        self.save("/authors/OL23A", "Miles Arden")
        result = load_book.find_entity({"name": "mi*"})
        self.assertIsNotNone(result)
        self.assertEqual(result["key"], "/authors/OL23A")


if __name__ == "__main__":
    unittest.main(verbosity=2)
