import os
import logging
import numpy as np
import torch
from pathlib import Path
from transformers import (
    DistilBertForSequenceClassification,
    DistilBertTokenizerFast,
    TrainingArguments,
    Trainer,
    EarlyStoppingCallback,
    DataCollatorWithPadding,
)
from sklearn.metrics import (
    accuracy_score,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
    classification_report,
)
from .config import ModelConfig
from .dataset import DataManager, FakeNewsDataset

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s',
)
logger = logging.getLogger(__name__)


def compute_metrics(eval_pred):
    """
    Calculates accuracy metrics during training.
    HuggingFace Trainer calls this after each epoch.

    Metrics explained:
    - accuracy:  % of predictions that were correct
    - f1:        Balance between precision and recall
                 (better metric than accuracy for imbalanced data)
    - precision: Of articles labeled FAKE, how many were actually FAKE?
    - recall:    Of actually FAKE articles, how many did we catch?
    - roc_auc:   Overall model performance score (0.5=random, 1.0=perfect)
    """
    logits, labels = eval_pred

    # Convert logits to probabilities using softmax
    probs = torch.softmax(torch.tensor(logits), dim=-1).numpy()

    # Get predicted class (0 or 1)
    predictions = np.argmax(logits, axis=-1)

    return {
        "accuracy":  accuracy_score(labels, predictions),
        "f1":        f1_score(labels, predictions, average='weighted'),
        "precision": precision_score(labels, predictions,
                                   average='weighted', zero_division=0),
        "recall":    recall_score(labels, predictions,
                                 average='weighted', zero_division=0),
        "roc_auc":   roc_auc_score(labels, probs[:, 1]),
    }


class FakeNewsTrainer:
    """
    Complete training pipeline.

    Flow:
    1. Download base DistilBERT (already knows English)
    2. Load our fake news datasets
    3. Fine-tune DistilBERT on fake news data
       (teach it specifically about fake vs real news)
    4. Evaluate accuracy on unseen test data
    5. Save the trained model to ml_models/saved/
    """

    def __init__(self):
        ModelConfig.print_config()
        self.config    = ModelConfig
        self.tokenizer = None
        self.model     = None

    def _load_base_model(self):
        """
        Downloads and loads the base DistilBERT model.
        First run downloads ~250MB from HuggingFace.
        Subsequent runs load from local cache (fast).
        """
        logger.info(f"Loading base model: {self.config.BASE_MODEL_NAME}")
        logger.info("(First run downloads ~250MB - please wait...)")

        # Load tokenizer
        # Tokenizer converts words to numbers the model understands
        self.tokenizer = DistilBertTokenizerFast.from_pretrained(
            self.config.BASE_MODEL_NAME
        )

        # Add our special tokens to vocabulary
        # These help model understand structure of input
        special_tokens = ['[TITLE]', '[CONTENT]', '[SOURCE]']
        self.tokenizer.add_tokens(special_tokens)
        logger.info(f"Added special tokens: {special_tokens}")

        # Load the model with classification head
        # num_labels=2 adds a layer on top that outputs
        # probabilities for REAL and FAKE
        self.model = DistilBertForSequenceClassification.from_pretrained(
            self.config.BASE_MODEL_NAME,
            num_labels=self.config.NUM_LABELS,
            id2label=self.config.ID2LABEL,
            label2id=self.config.LABEL2ID,
        )

        # Resize model embeddings to include our new special tokens
        self.model.resize_token_embeddings(len(self.tokenizer))

        # Move model to GPU if available, otherwise CPU
        self.model.to(self.config.DEVICE)
        logger.info(f"Model loaded on {self.config.DEVICE}")

    def train(
        self,
        welfake_csv_path: str = None,
        use_liar: bool = True,
        output_dir: str = None,
    ):
        """
        Main training function.

        Args:
            welfake_csv_path: Path to WELFake CSV file (optional)
                             If provided, adds 72K more samples
            use_liar:        Use LIAR dataset (recommended, auto-downloads)
            output_dir:      Where to save trained model
        """

        # Load base model
        self._load_base_model()

        # ── Load Training Data ────────────────────────────────
        manager = DataManager()
        all_texts, all_labels = [], []

        if use_liar:
            t, l = manager.load_liar()
            all_texts  += t
            all_labels += l
            logger.info(f"After LIAR: {len(all_texts)} total samples")

        if welfake_csv_path and Path(welfake_csv_path).exists():
            t, l = manager.load_welfake(welfake_csv_path)
            all_texts  += t
            all_labels += l
            logger.info(f"After WELFake: {len(all_texts)} total samples")
        elif welfake_csv_path:
            logger.warning(f"WELFake file not found at: {welfake_csv_path}")
            logger.warning("Training with LIAR dataset only")

        if not all_texts:
            raise ValueError(
                "No data loaded! Enable use_liar=True or provide WELFake CSV path"
            )

        # Show class balance
        fake_count = sum(all_labels)
        real_count = len(all_labels) - fake_count
        logger.info(f"Total: {len(all_texts)} | Fake: {fake_count} | Real: {real_count}")

        # ── Split Data ────────────────────────────────────────
        (X_train, y_train), (X_val, y_val), (X_test, y_test) = \
            manager.prepare_splits(
                all_texts, all_labels,
                val_size=self.config.VAL_SIZE,
                test_size=self.config.TEST_SIZE,
                seed=self.config.RANDOM_SEED,
            )

        # ── Create PyTorch Datasets ───────────────────────────
        train_dataset = FakeNewsDataset(
            X_train, y_train, self.tokenizer, self.config.MAX_LENGTH
        )
        val_dataset = FakeNewsDataset(
            X_val, y_val, self.tokenizer, self.config.MAX_LENGTH
        )
        test_dataset = FakeNewsDataset(
            X_test, y_test, self.tokenizer, self.config.MAX_LENGTH
        )

        # DataCollator handles padding efficiently in batches
        data_collator = DataCollatorWithPadding(tokenizer=self.tokenizer)

        # ── Configure Training ────────────────────────────────
        save_path = output_dir or self.config.FINE_TUNED_PATH

        training_args = TrainingArguments(
            output_dir=save_path,

            # How many times to go through all training data
            num_train_epochs=self.config.NUM_EPOCHS,

            # Batch sizes
            per_device_train_batch_size=self.config.BATCH_SIZE,
            per_device_eval_batch_size=self.config.BATCH_SIZE * 2,

            # Learning settings
            learning_rate=self.config.LEARNING_RATE,
            weight_decay=self.config.WEIGHT_DECAY,
            warmup_ratio=self.config.WARMUP_RATIO,
            gradient_accumulation_steps=self.config.GRADIENT_ACCUMULATION_STEPS,

            # Evaluation: check accuracy after each epoch
            evaluation_strategy="epoch",
            save_strategy="epoch",

            # Keep the best model (not necessarily the last epoch)
            load_best_model_at_end=True,
            metric_for_best_model="f1",
            greater_is_better=True,

            # Logging
            logging_dir=f"{save_path}/logs",
            logging_steps=100,
            report_to="none",

            # Use mixed precision on GPU (trains 2x faster)
            fp16=torch.cuda.is_available(),

            # Reproducibility
            seed=self.config.RANDOM_SEED,
        )

        # ── Create HuggingFace Trainer ────────────────────────
        trainer = Trainer(
            model=self.model,
            args=training_args,
            train_dataset=train_dataset,
            eval_dataset=val_dataset,
            tokenizer=self.tokenizer,
            data_collator=data_collator,
            compute_metrics=compute_metrics,
            callbacks=[
                # Stop early if no improvement for 2 epochs
                EarlyStoppingCallback(
                    early_stopping_patience=self.config.EARLY_STOPPING_PATIENCE
                )
            ],
        )

        # ── Train! ────────────────────────────────────────────
        logger.info("Starting training...")
        logger.info("This will take 10-30 mins on CPU, 3-5 mins on GPU")
        trainer.train()

        # ── Evaluate on Test Set ──────────────────────────────
        logger.info("Evaluating on test set...")
        test_results = trainer.evaluate(test_dataset)
        logger.info(f"Test Results: {test_results}")

        # Full classification report
        predictions = trainer.predict(test_dataset)
        pred_labels = np.argmax(predictions.predictions, axis=-1)

        print("\n" + "=" * 55)
        print("          FINAL CLASSIFICATION REPORT")
        print("=" * 55)
        print(classification_report(
            y_test, pred_labels,
            target_names=["REAL", "FAKE"]
        ))

        # ── Save Model ────────────────────────────────────────
        logger.info(f"Saving trained model to: {save_path}")
        trainer.save_model(save_path)
        self.tokenizer.save_pretrained(save_path)
        logger.info("Model saved successfully!")
        logger.info("Training complete!")

        return test_results