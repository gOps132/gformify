
import unittest
import os
from src.core.extractor import PDFExtractor
from src.core.exceptions import PDFReadingError

class TestErrorHandling(unittest.TestCase):
    def test_missing_pdf(self):
        extractor = PDFExtractor()
        with self.assertRaises(PDFReadingError):
            extractor.extract_content("non_existent_file.pdf")

if __name__ == '__main__':
    unittest.main()
