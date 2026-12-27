import re
import html
import unicodedata
from typing import Optional


class TextPreprocessor:
    """
    Cleans raw news text before feeding into DistilBERT.

    Handles:
    - News articles (from URL scraping)
    - Tweets (from Twitter/X)
    - WhatsApp forwards
    - Facebook posts
    - Any raw text
    """

    def __init__(self):
        # Pattern to find URLs like https://example.com
        self.url_pattern = re.compile(r'https?://\S+|www\.\S+')

        # Pattern to find emails like user@example.com
        self.email_pattern = re.compile(r'\S+@\S+\.\S+')

        # Pattern to find HTML tags like <div>, <p>, <br>
        self.html_tag_pattern = re.compile(r'<[^>]+>')

        # Pattern to find multiple spaces/newlines
        self.whitespace_pattern = re.compile(r'\s+')

        # Pattern to find Twitter mentions like @elonmusk
        self.mention_pattern = re.compile(r'@\w+')

        # Pattern to find hashtags like #FakeNews
        self.hashtag_pattern = re.compile(r'#(\w+)')

        # Pattern to find emojis
        self.emoji_pattern = re.compile(
            "[\U00010000-\U0010ffff]", flags=re.UNICODE
        )

        # Pattern for excessive punctuation like "BREAKING!!!"
        # (sensationalist writing style common in fake news)
        self.excess_punct = re.compile(r'([!?.]){2,}')

    def clean(
        self,
        text: str,
        preserve_urls: bool = False,
        remove_mentions: bool = True,
        max_chars: int = 4000,
    ) -> str:
        """
        Main cleaning function.

        Args:
            text: Raw text to clean
            preserve_urls: If True, replace URLs with [URL] token
                          If False, remove URLs completely
            remove_mentions: Remove @username mentions
            max_chars: Maximum characters to keep
                      (prevents very long articles overloading model)
        """
        # Return empty string if text is None or empty
        if not text or not isinstance(text, str):
            return ""

        # Step 1: Decode HTML entities
        # &amp; → &, &lt; → <, &quot; → "
        text = html.unescape(text)

        # Step 2: Remove HTML tags
        # <p>Hello world</p> → Hello world
        text = self.html_tag_pattern.sub(' ', text)

        # Step 3: Handle URLs
        if preserve_urls:
            text = self.url_pattern.sub('[URL]', text)
        else:
            text = self.url_pattern.sub('', text)

        # Step 4: Remove emails
        text = self.email_pattern.sub('', text)

        # Step 5: Remove or keep mentions
        if remove_mentions:
            text = self.mention_pattern.sub('', text)

        # Step 6: Handle hashtags - keep the word, remove #
        # #FakeNews → FakeNews
        text = self.hashtag_pattern.sub(r'\1', text)

        # Step 7: Remove emojis (model can't understand them)
        text = self.emoji_pattern.sub(' ', text)

        # Step 8: Normalize excessive punctuation
        # "BREAKING!!!" → "BREAKING!"
        text = self.excess_punct.sub(r'\1', text)

        # Step 9: Unicode normalization
        # Converts fancy unicode characters to standard ASCII
        text = unicodedata.normalize('NFKD', text)
        text = text.encode('ascii', 'ignore').decode('ascii')

        # Step 10: Normalize whitespace
        # Multiple spaces/newlines → single space
        text = self.whitespace_pattern.sub(' ', text).strip()

        # Step 11: Truncate if too long
        return text[:max_chars]

    def prepare_input(
        self,
        text: str,
        title: Optional[str] = None,
        source: Optional[str] = None,
    ) -> str:
        """
        Combines title + source + text for the model.

        Why combine them?
        The model gets MORE context:
        - Title often reveals sensationalism
        - Source domain affects credibility
        - Body text contains the actual claims

        Example output:
        "[TITLE] NASA fakes moon landing [SOURCE] conspiracy.net
         [CONTENT] Scientists have revealed..."
        """
        parts = []

        if title:
            clean_title = self.clean(title)
            if clean_title:
                parts.append(f"[TITLE] {clean_title}")

        if source:
            # Lowercase source domain for consistency
            parts.append(f"[SOURCE] {source.lower().strip()}")

        clean_text = self.clean(text)
        if clean_text:
            parts.append(f"[CONTENT] {clean_text}")

        return " ".join(parts)

    @staticmethod
    def is_too_short(text: str, min_words: int = 10) -> bool:
        """
        Checks if text has enough words for the model to analyze.
        Less than 10 words = not enough context to make prediction.
        """
        return len(text.split()) < min_words