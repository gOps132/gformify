class PDFQuizError(Exception):
    """Base class for all project exceptions"""
    pass

class PDFReadingError(PDFQuizError):
    """Failed to read/open the PDF (Corrupt, Password, Missing)"""
    pass

class OCRPlatformError(PDFQuizError):
    """Tesseract missing or failed"""
    pass

class AIProcessingError(PDFQuizError):
    """Gemini API failure (Rate limit, Auth, Safety, Quota)"""
    pass

class EmptyQuizResultError(PDFQuizError):
    """Parsing succeeded but found 0 questions"""
    pass

class GoogleIntegrationError(PDFQuizError):
    """Google Forms/Drive API failure"""
    pass
