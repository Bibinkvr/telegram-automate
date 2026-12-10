import unittest
from app.filters import eligible

class FilterTests(unittest.TestCase):
    def test_allowed(self):
        self.assertTrue(eligible("https://example.com/file", {"example.com"}))
    def test_promotion(self):
        self.assertFalse(eligible("Sponsored https://example.com/file", {"example.com"}))
    def test_domain_spoof(self):
        self.assertFalse(eligible("https://example.com.evil.test/file", {"example.com"}))
    def test_no_link(self):
        self.assertFalse(eligible("hello", {"example.com"}))

if __name__ == "__main__":
    unittest.main()
