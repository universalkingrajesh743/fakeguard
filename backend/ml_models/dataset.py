import logging
import pandas as pd
import torch
from torch.utils.data import Dataset
from datasets import load_dataset
from sklearn.model_selection import train_test_split
from typing import List, Tuple, Optional
from .preprocessor import TextPreprocessor

logger = logging.getLogger(__name__)


class FakeNewsDataset(Dataset):
    """
    PyTorch Dataset class.

    PyTorch needs data in a specific format to train models.
    This class converts our text+labels into that format.

    Think of it like a container that:
    1. Holds all our training articles
    2. Converts each article to numbers (tokenization)
    3. Gives them to the model one batch at a time
    """

    def __init__(
        self,
        texts: List[str],
        labels: List[int],
        tokenizer,
        max_length: int = 512
    ):
        self.texts      = texts
        self.labels     = labels
        self.tokenizer  = tokenizer
        self.max_length = max_length

    def __len__(self):
        # Returns total number of articles
        return len(self.texts)

    def __getitem__(self, idx):
        """
        Returns one article as numbers the model understands.

        Tokenization = converting words to numbers
        Example: "Fake news spreads" → [101, 7fake, 2739, 22459, 102]

        input_ids: The numbered tokens
        attention_mask: 1 = real token, 0 = padding
                       (articles are padded to same length)
        labels: 0 = REAL, 1 = FAKE
        """
        encoding = self.tokenizer(
            str(self.texts[idx]),
            max_length=self.max_length,
            padding='max_length',   # Pad short articles to max_length
            truncation=True,        # Cut long articles to max_length
            return_tensors='pt',    # Return PyTorch tensors
        )
        return {
            'input_ids':      encoding['input_ids'].squeeze(0),
            'attention_mask': encoding['attention_mask'].squeeze(0),
            'labels':         torch.tensor(self.labels[idx], dtype=torch.long),
        }


class DataManager:
    """
    Loads and prepares training datasets.

    We use TWO datasets combined for better accuracy:

    1. LIAR Dataset:
       - 12,836 political statements from PolitiFact.com
       - Each statement fact-checked by humans
       - Auto-downloads from HuggingFace (no manual download needed)

    2. WELFake Dataset (optional but recommended):
       - 72,134 real + fake news articles
       - Combination of 4 datasets (Kaggle, McIntire, Reuters, BuzzFeed)
       - Download from Kaggle (free account needed)
       - Gives much better accuracy when combined with LIAR
    """

    def __init__(self, preprocessor: Optional[TextPreprocessor] = None):
        self.preprocessor = preprocessor or TextPreprocessor()

    def load_liar(self) -> Tuple[List[str], List[int]]:
        """
        Loads LIAR dataset from HuggingFace.
        Auto-downloads ~5MB on first run.

        LIAR has 6 labels, we simplify to 2:
        FAKE = pants-fire (completely false)
               false (false)
               barely-true (mostly false)
        REAL = half-true (somewhat true)
               mostly-true (mostly true)
               true (completely true)
        """
        logger.info("Downloading LIAR dataset from HuggingFace...")
        logger.info("(This downloads ~5MB, only happens first time)")

        dataset = load_dataset("liar")

        # These labels mean FAKE news
        FAKE_LABELS = {"false", "pants-fire", "barely-true"}

        texts, labels = [], []

        # Go through all 3 splits (train, validation, test)
        for split in ["train", "validation", "test"]:
            for item in dataset[split]:
                raw_text = item.get("statement", "")
                clean_text = self.preprocessor.clean(raw_text)

                # Skip empty or very short texts
                if clean_text and not self.preprocessor.is_too_short(clean_text):
                    label = 1 if item["label"] in FAKE_LABELS else 0
                    texts.append(clean_text)
                    labels.append(label)

        fake_count = sum(labels)
        real_count = len(labels) - fake_count
        logger.info(f"LIAR loaded: {len(texts)} samples")
        logger.info(f"  Fake: {fake_count} | Real: {real_count}")

        return texts, labels

    def load_welfake(self, csv_path: str) -> Tuple[List[str], List[int]]:
        """
        Loads WELFake dataset from CSV file.

        How to get this file:
        1. Go to: https://www.kaggle.com/datasets/saurabhshahane/fake-news-classification
        2. Create free Kaggle account
        3. Download WELFake_Dataset.csv
        4. Put it in: backend/data/WELFake_Dataset.csv

        CSV columns:
        - title: Article headline
        - text: Article body
        - label: 0 = Real, 1 = Fake
        """
        logger.info(f"Loading WELFake dataset from {csv_path}...")

        df = pd.read_csv(csv_path)

        # Remove rows with missing text
        df = df.dropna(subset=['text'])
        df['label'] = df['label'].astype(int)

        texts, labels = [], []

        for _, row in df.iterrows():
            # Combine title + text for better context
            combined = self.preprocessor.prepare_input(
                text=str(row.get('text', '')),
                title=str(row.get('title', '')),
            )
            if not self.preprocessor.is_too_short(combined):
                texts.append(combined)
                labels.append(int(row['label']))

        logger.info(f"WELFake loaded: {len(texts)} samples")
        return texts, labels

    def prepare_splits(
        self,
        texts: List[str],
        labels: List[int],
        val_size:  float = 0.10,
        test_size: float = 0.15,
        seed:      int   = 42,
    ):
        """
        Splits data into train / validation / test sets.

        Why 3 splits?
        - Train (75%):      Model learns from this
        - Validation (10%): Check accuracy DURING training
                           (model never trains on this)
        - Test (15%):       Final accuracy check AFTER training
                           (completely unseen data)

        stratify=labels means:
        Each split has same ratio of FAKE/REAL
        Prevents one split having mostly FAKE and another mostly REAL
        """
        # First split: separate test set
        X_train, X_test, y_train, y_test = train_test_split(
            texts, labels,
            test_size=test_size,
            random_state=seed,
            stratify=labels     # Keep same FAKE/REAL ratio
        )

        # Second split: separate validation from train
        val_ratio = val_size / (1.0 - test_size)
        X_train, X_val, y_train, y_val = train_test_split(
            X_train, y_train,
            test_size=val_ratio,
            random_state=seed,
            stratify=y_train
        )

        logger.info(f"Data split complete:")
        logger.info(f"  Train:      {len(X_train)} samples")
        logger.info(f"  Validation: {len(X_val)} samples")
        logger.info(f"  Test:       {len(X_test)} samples")

        return (X_train, y_train), (X_val, y_val), (X_test, y_test)