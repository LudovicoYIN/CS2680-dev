"""Independent classroom examples for the public author lookup contract."""
import unittest
from unittest.mock import patch

import web
from openlibrary.catalog.add_book import load_book
from openlibrary.mocks.mock_infobase import MockSite


class AuthorLookup(unittest.TestCase):
    def setUp(self):
        self.site = MockSite()
        self.sites = patch.dict(web.ctx, site=self.site)
        self.sites.start()
        self.addCleanup(self.sites.stop)

    def author(self, number, name, **fields):
        key = f"/authors/OL{number}A"
        self.site.quicksave(key, "/type/author", name=name, **fields)
        return key

    def test_name_only_ignores_case_even_if_database_has_dates(self):
        key = self.author(402, "Mira Reed", birth_date="1912", death_date="1998")
        result = load_book.find_entity({"name": "mira reed"})
        self.assertIsNotNone(result)
        self.assertEqual(result["key"], key)

    def test_both_years_choose_between_identical_names(self):
        self.author(402, "Mira Reed", birth_date="1912", death_date="1998")
        key = self.author(611, "Mira Reed", birth_date="1912", death_date="2002")
        result = load_book.find_entity({"name": "Mira Reed", "birth_date": "1912", "death_date": "2002"})
        self.assertIsNotNone(result)
        self.assertEqual(result["key"], key)

    def test_unknown_name_returns_none(self):
        self.author(402, "Mira Reed")
        self.assertIsNone(load_book.find_entity({"name": "Una Brook"}))

    def test_wildcard_compares_full_string(self):
        self.assertTrue(self.site.regex_ilike("mi*a", "MIRA"))
        self.assertFalse(self.site.regex_ilike("mi*a", "a MIRA record"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
