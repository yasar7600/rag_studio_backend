from django.test import TestCase
from core.utils import clean_text

class TextCleaningTestCase(TestCase):
    def test_unicode_normalization(self):
        # NFKC normalizes fullwidth text and math alphanumeric variables to standard Latin
        input_text = "Ｔｈｉｓ  ｉｓ  𝖥𝗎𝗅𝗅𝗐𝗂𝖽𝗍𝗁  𝖳𝖾𝗑𝗍."
        cleaned = clean_text(input_text)
        self.assertEqual("This is Fullwidth Text.", cleaned)

    def test_remove_page_numbers(self):
        # Verify page number blocks are stripped and spacing normalized
        input_text = "First Paragraph\n\nPage 12\n\nSecond Paragraph\n\npg. 1 of 5\n\nThird Paragraph\n\n[24]\n\nFourth Paragraph"
        cleaned = clean_text(input_text)
        expected = "First Paragraph\n\nSecond Paragraph\n\nThird Paragraph\n\nFourth Paragraph"
        self.assertEqual(cleaned, expected)

    def test_remove_headers_footers_separators(self):
        input_text = "Header Title\n\nCONFIDENTIAL\n\nContent text here.\n\n---\n\nAll rights reserved.\n\nFooter info"
        cleaned = clean_text(input_text)
        expected = "Header Title\n\nContent text here.\n\nFooter info"
        self.assertEqual(cleaned, expected)

    def test_whitespace_collapsing_and_paragraph_preservation(self):
        # Tabulations and multiple spaces should collapse into a single space, but double returns should maintain paragraph block separations.
        input_text = "Paragraph   one\thas spaces.\n\n\n\nParagraph   two \r has spaces."
        cleaned = clean_text(input_text)
        expected = "Paragraph one has spaces.\n\nParagraph two has spaces."
        self.assertEqual(cleaned, expected)
