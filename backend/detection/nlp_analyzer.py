import re
import logging
import spacy
from typing import Dict, List
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class NLPAnalysis:
    """
    Complete NLP analysis of an article.
    Extracted before ML prediction for better accuracy.
    """
    claims:           List[str]   # Key claims made in article
    named_entities:   Dict        # People, places, organizations found
    sentiment_score:  float       # -1 (negative) to +1 (positive)
    sensationalism:   float       # 0 to 1 (higher = more sensationalist)
    key_phrases:      List[str]   # Most important phrases
    language:         str         # Detected language
    word_count:       int
    fake_indicators:  List[str]   # Linguistic fake news signals


class NLPAnalyzer:
    """
    Performs NLP analysis on news articles before ML prediction.

    Features:
    1. Named Entity Recognition (NER)
       - Finds: People, Organizations, Locations, Dates
       - Example: "Elon Musk" → PERSON, "NASA" → ORG

    2. Claim Extraction
       - Identifies factual claims that can be verified
       - Example: "Scientists proved X" → extractable claim

    3. Sensationalism Detection
       - Counts: ALL CAPS words, excessive punctuation,
         emotional trigger words
       - High score = likely fake news writing style

    4. Language Detection
       - Identifies if article is Hindi, Odia, Bengali etc.
       - Routes to appropriate ML model
    """

    # Words commonly used in fake news headlines
    SENSATIONALIST_WORDS = {
        'shocking', 'explosive', 'breaking', 'secret', 'hidden',
        'exposed', 'leaked', 'revealed', 'conspiracy', 'bombshell',
        'urgent', 'alert', 'warning', 'danger', 'crisis', 'hoax',
        'fraud', 'scam', 'lies', 'fake', 'scandal', 'outrage',
        'unbelievable', 'incredible', 'amazing', 'stunning',
        'must see', 'share this', 'spread the word', 'wake up',
        'they dont want you to know', 'mainstream media',
        'deep state', 'new world order', 'illuminati',
        'proof', 'proves', 'confirmed', 'admit', 'confess',
    }

    # Claim indicator phrases - sentences with these
    # likely contain verifiable claims
    CLAIM_INDICATORS = [
        r'\b(scientists? (say|said|claim|found|discovered|proved?|proven))',
        r'\b(studies? (show|suggest|found|prove))',
        r'\b(research (shows?|suggests?|found|proves?))',
        r'\b(according to)',
        r'\b(experts? (say|claim|warn|predict))',
        r'\b(report(s|ed)?)',
        r'\b(data shows?)',
        r'\b(statistics (show|reveal))',
        r'\b(government (says?|confirms?|admits?))',
        r'\b(\d+\s*%)',  # percentage claims
        r'\b(\d+ (people|deaths?|cases?))',  # number claims
    ]

    def __init__(self):
        self._nlp = None
        self._loaded = False

    def _load_model(self):
        """Load spaCy model lazily (only when needed)."""
        if self._loaded:
            return
        try:
            self._nlp = spacy.load('en_core_web_sm')
            self._loaded = True
            logger.info("spaCy model loaded")
        except OSError:
            logger.warning("spaCy model not found. Run: python -m spacy download en_core_web_sm")
            self._nlp = None

    def analyze(self, text: str, title: str = '') -> NLPAnalysis:
        """
        Main analysis function.
        Runs all NLP checks on the article.
        """
        self._load_model()

        full_text = f"{title} {text}" if title else text

        return NLPAnalysis(
            claims=self._extract_claims(full_text),
            named_entities=self._extract_entities(full_text),
            sentiment_score=self._analyze_sentiment(full_text),
            sensationalism=self._detect_sensationalism(full_text),
            key_phrases=self._extract_key_phrases(full_text),
            language=self._detect_language(full_text),
            word_count=len(full_text.split()),
            fake_indicators=self._find_fake_indicators(full_text),
        )

    def _extract_claims(self, text: str) -> List[str]:
        """
        Extracts verifiable claims from text.
        Looks for sentences with claim indicator patterns.
        """
        claims = []
        sentences = re.split(r'[.!?]+', text)

        for sentence in sentences:
            sentence = sentence.strip()
            if len(sentence.split()) < 5:
                continue

            for pattern in self.CLAIM_INDICATORS:
                if re.search(pattern, sentence.lower()):
                    claims.append(sentence[:200])
                    break

        return claims[:5]  # Return top 5 claims

    def _extract_entities(self, text: str) -> Dict:
        """
        Uses spaCy NER to find named entities.
        Returns dict grouped by entity type.
        """
        if not self._nlp:
            return self._fallback_entity_extraction(text)

        try:
            # Process first 5000 chars (spaCy limit)
            doc = self._nlp(text[:5000])

            entities = {
                'PERSON':  [],  # People names
                'ORG':     [],  # Organizations
                'GPE':     [],  # Geopolitical (countries, cities)
                'LOC':     [],  # Locations
                'DATE':    [],  # Dates
                'MONEY':   [],  # Money amounts
                'PERCENT': [],  # Percentages
            }

            for ent in doc.ents:
                if ent.label_ in entities:
                    name = ent.text.strip()
                    if name and name not in entities[ent.label_]:
                        entities[ent.label_].append(name)

            # Remove empty categories
            return {k: v[:5] for k, v in entities.items() if v}

        except Exception as e:
            logger.error(f"NER error: {e}")
            return {}

    def _fallback_entity_extraction(self, text: str) -> Dict:
        """Simple regex-based entity extraction if spaCy fails."""
        entities = {}
        # Find capitalized sequences (likely named entities)
        caps = re.findall(r'\b[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*\b', text)
        if caps:
            from collections import Counter
            common = [w for w, c in Counter(caps).most_common(10)]
            entities['ENTITIES'] = common
        return entities

    def _analyze_sentiment(self, text: str) -> float:
        """
        Simple rule-based sentiment.
        Fake news often has extreme negative sentiment.

        Returns: -1.0 (very negative) to +1.0 (very positive)
        """
        positive_words = {
            'good', 'great', 'excellent', 'wonderful', 'positive',
            'success', 'achieve', 'improve', 'benefit', 'growth',
            'hope', 'peace', 'safe', 'healthy', 'happy',
        }
        negative_words = {
            'bad', 'terrible', 'horrible', 'dangerous', 'deadly',
            'crisis', 'disaster', 'attack', 'kill', 'die', 'death',
            'fraud', 'corrupt', 'evil', 'toxic', 'threat', 'war',
        }

        words      = text.lower().split()
        pos_count  = sum(1 for w in words if w in positive_words)
        neg_count  = sum(1 for w in words if w in negative_words)
        total      = pos_count + neg_count

        if total == 0:
            return 0.0
        return round((pos_count - neg_count) / total, 3)

    def _detect_sensationalism(self, text: str) -> float:
        """
        Scores how sensationalist the writing is.
        High score = likely fake news style.

        Returns: 0.0 (neutral) to 1.0 (very sensationalist)
        """
        score = 0.0
        text_lower = text.lower()
        words = text.split()

        if not words:
            return 0.0

        # Check for ALL CAPS words (SHOCKING!!!)
        caps_words = [w for w in words if w.isupper() and len(w) > 3]
        score += min(len(caps_words) / len(words) * 10, 0.3)

        # Check for excessive punctuation (!!!, ???)
        excess_punct = len(re.findall(r'[!?]{2,}', text))
        score += min(excess_punct * 0.05, 0.2)

        # Check for sensationalist words
        sens_found = sum(
            1 for word in self.SENSATIONALIST_WORDS
            if word in text_lower
        )
        score += min(sens_found * 0.05, 0.3)

        # Check for ALL CAPS title (common in fake news)
        if text[:100].isupper():
            score += 0.2

        return round(min(score, 1.0), 3)

    def _extract_key_phrases(self, text: str, max_phrases: int = 5) -> List[str]:
        """
        Extracts key noun phrases from text.
        Used for search queries in verification step.
        """
        if not self._nlp:
            # Fallback: return first few meaningful words
            words = [w for w in text.split() if len(w) > 4]
            return list(dict.fromkeys(words))[:max_phrases]

        try:
            doc = self._nlp(text[:3000])
            # Get noun chunks (noun phrases)
            phrases = [
                chunk.text.strip()
                for chunk in doc.noun_chunks
                if len(chunk.text.split()) >= 2
                and len(chunk.text) > 5
            ]
            # Deduplicate
            seen = set()
            unique = []
            for p in phrases:
                if p.lower() not in seen:
                    seen.add(p.lower())
                    unique.append(p)

            return unique[:max_phrases]
        except Exception:
            return []

    def _detect_language(self, text: str) -> str:
        """
        Detects if text is in a non-English language.
        Checks for Hindi, Odia, Bengali scripts.

        Returns language code: 'en', 'hi', 'or', 'bn', etc.
        """
        # Check Unicode ranges for Indian scripts
        char_counts = {
            'hi': 0,  # Devanagari (Hindi)
            'or': 0,  # Odia script
            'bn': 0,  # Bengali script
        }

        for char in text:
            code = ord(char)
            # Devanagari: U+0900 to U+097F (Hindi)
            if 0x0900 <= code <= 0x097F:
                char_counts['hi'] += 1
            # Odia: U+0B00 to U+0B7F
            elif 0x0B00 <= code <= 0x0B7F:
                char_counts['or'] += 1
            # Bengali: U+0980 to U+09FF
            elif 0x0980 <= code <= 0x09FF:
                char_counts['bn'] += 1

        # If >5% non-ASCII chars, it's a non-English script
        total_chars = len(text)
        for lang, count in char_counts.items():
            if count / max(total_chars, 1) > 0.05:
                return lang

        return 'en'

    def _find_fake_indicators(self, text: str) -> List[str]:
        """
        Finds specific linguistic patterns common in fake news.
        Returns list of indicators found.
        """
        indicators = []
        text_lower = text.lower()

        checks = [
            ('ALL CAPS WORDS', bool(re.search(r'\b[A-Z]{4,}\b', text))),
            ('Excessive exclamation', bool(re.search(r'!{2,}', text))),
            ('Conspiracy language', any(w in text_lower for w in
                ['deep state', 'new world order', 'they dont want',
                 'mainstream media hiding', 'wake up sheeple'])),
            ('Share urgency', any(w in text_lower for w in
                ['share this', 'spread the word', 'before deleted',
                 'before they remove'])),
            ('Unverified claims', bool(re.search(
                r'(scientists? proved?|studies? confirm|experts? reveal)',
                text_lower
            ))),
            ('Emotional manipulation', any(w in text_lower for w in
                ['you wont believe', 'shocking truth', 'they lied',
                 'government hiding'])),
            ('Missing sources', not bool(re.search(
                r'(according to|reported by|source:|citation|reference)',
                text_lower
            ))),
        ]

        for indicator, found in checks:
            if found:
                indicators.append(indicator)

        return indicators