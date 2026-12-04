"""Run an independent three-source example using only synthetic names."""
import unittest

from merge_users import merge


class Priority(unittest.TestCase):
    def test_merge_by_field_after_normalization(self):
        sources = {
            "source_a": [{"id": 18, "full_name": "小林", "registration_date": "2024-01-09",
                          "status": "inactive"}],
            "source_b": [{"user_id": "18", "name": "林老师", "email_address": "lin@example.org",
                          "created_at": "2024-01-09T08:00:00", "is_active": "false"}],
            "source_c": [{"userId": 18, "userName": "小林", "email": "archive@example.org",
                          "joined": "2024-01-09", "active": False}],
        }
        rows, conflicts = merge(sources)
        self.assertEqual(rows, [{"user_id": 18, "name": "小林", "email": "lin@example.org",
                                 "created_date": "2024-01-09", "status": "inactive"}])
        self.assertEqual([item["field"] for item in conflicts], ["name", "email"])
        email = conflicts[1]
        self.assertEqual(email["selected"], "lin@example.org")
        self.assertEqual(list(email["values"]), ["source_b", "source_c"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
