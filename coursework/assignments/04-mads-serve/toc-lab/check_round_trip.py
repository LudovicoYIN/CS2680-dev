"""Classroom cases for preserving a catalog's contents while editing its Markdown."""
import unittest

from openlibrary.plugins.upstream.table_of_contents import TocEntry


class TestEditableContents(unittest.TestCase):
    def test_missing_columns_keep_their_places(self):
        self.assertEqual(TocEntry(level=0, title="序章").to_markdown(), " | 序章 | ")
        self.assertEqual(TocEntry(level=2, title="地图", pagenum="8").to_markdown(), "** | 地图 | 8")

    def test_edit_title_preserves_metadata(self):
        entry = TocEntry(level=1, title="闽南", pagenum="9", authors=[{"name": "周宁"}],
                         subtitle="田野笔记", description="地图 | 附录")
        original = entry.to_markdown()
        edited = original.replace("闽南", "闽南访谈")
        recovered = TocEntry.from_markdown(edited)
        self.assertEqual(recovered.title, "闽南访谈")
        self.assertEqual(recovered.authors, entry.authors)
        self.assertEqual(recovered.subtitle, entry.subtitle)
        self.assertEqual(recovered.description, entry.description)
        self.assertEqual(recovered.to_markdown(), edited)

    def test_empty_metadata_value_is_preserved(self):
        entry = TocEntry(level=0, title="后记", authors=[], description="")
        recovered = TocEntry.from_markdown(entry.to_markdown())
        self.assertEqual(recovered.authors, [])
        self.assertEqual(recovered.description, "")


if __name__ == "__main__":
    unittest.main(verbosity=2)
