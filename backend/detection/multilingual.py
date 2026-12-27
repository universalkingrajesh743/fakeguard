import logging
from typing import Optional
from .nlp_analyzer import NLPAnalyzer

logger = logging.getLogger(__name__)


class MultilingualDetector:
    """
    Handles fake news detection in multiple languages.

    Supported:
    - English (en)  → Full DistilBERT support
    - Hindi   (hi)  → Translated + analyzed
    - Odia    (or)  → Translated + analyzed
    - Bengali (bn)  → Translated + analyzed
    - Telugu  (te)  → Translated + analyzed
    - Tamil   (ta)  → Translated + analyzed

    Strategy for non-English:
    1. Detect language
    2. Translate to English using Google Translate (free)
    3. Run English DistilBERT on translated text
    4. Return result with language info
    """

    LANGUAGE_NAMES = {
        'en': 'English',
        'hi': 'Hindi',
        'or': 'Odia',
        'bn': 'Bengali',
        'te': 'Telugu',
        'ta': 'Tamil',
        'mr': 'Marathi',
        'gu': 'Gujarati',
    }

    def __init__(self):
        self.analyzer = NLPAnalyzer()

    def translate_to_english(self, text: str, source_lang: str) -> str:
        """
        Translates non-English text to English.
        Uses deep_translator (free, no API key needed).
        """
        if source_lang == 'en':
            return text

        try:
            from deep_translator import GoogleTranslator

            # Translate in chunks (API limit)
            max_chars = 4500
            if len(text) <= max_chars:
                translated = GoogleTranslator(
                    source=source_lang,
                    target='en'
                ).translate(text)
                logger.info(f"Translated {source_lang} → English")
                return translated or text

            # For long texts: translate chunks
            chunks = [
                text[i:i+max_chars]
                for i in range(0, len(text), max_chars)
            ]
            translator = GoogleTranslator(source=source_lang, target='en')
            translated_chunks = [translator.translate(c) for c in chunks[:3]]
            return ' '.join(filter(None, translated_chunks))

        except ImportError:
            logger.warning("deep_translator not installed. Run: pip install deep-translator")
            return text
        except Exception as e:
            logger.error(f"Translation failed: {e}")
            return text

    def process(
        self,
        text: str,
        title: str = '',
    ) -> dict:
        """
        Process text in any language.

        Returns:
        {
            "original_language": "hi",
            "language_name": "Hindi",
            "translated_text": "English translation...",
            "was_translated": True,
        }
        """
        # Detect language
        detected_lang = self.analyzer._detect_language(text)

        # Translate if not English
        if detected_lang != 'en':
            translated = self.translate_to_english(text, detected_lang)
            was_translated = True
        else:
            translated = text
            was_translated = False

        return {
            'original_language': detected_lang,
            'language_name':     self.LANGUAGE_NAMES.get(detected_lang, 'Unknown'),
            'translated_text':   translated,
            'was_translated':    was_translated,
        }