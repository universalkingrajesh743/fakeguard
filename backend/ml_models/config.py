import torch
from pathlib import Path

# Points to ml_models/ folder
BASE_DIR = Path(__file__).resolve().parent

# Points to ml_models/saved/ folder (where trained model is stored)
SAVED_DIR = BASE_DIR / "saved"
SAVED_DIR.mkdir(exist_ok=True)  # Create folder if it doesn't exist


class ModelConfig:

    # ── Which AI model to use as base ──────────────────────
    # distilbert-base-uncased:
    # - 'distil' = smaller/faster version of BERT
    # - 'base' = medium size (good balance of speed vs accuracy)
    # - 'uncased' = treats "Fake" and "fake" as same word
    BASE_MODEL_NAME = "distilbert-base-uncased"

    # Where to save our trained model after training
    FINE_TUNED_PATH = str(SAVED_DIR / "fakenews_distilbert")
    TOKENIZER_PATH  = str(SAVED_DIR / "fakenews_distilbert")

    # ── Training Settings ───────────────────────────────────
    # MAX_LENGTH: Maximum words the model reads at once
    # 512 = DistilBERT's maximum capacity
    MAX_LENGTH = 512

    # BATCH_SIZE: How many articles processed at once during training
    # 16 = good for most laptops with 8GB RAM
    # If you get memory error, change to 8
    BATCH_SIZE = 16

    # NUM_EPOCHS: How many times model reads ALL training data
    # 4 times is usually enough for good accuracy
    NUM_EPOCHS = 4

    # LEARNING_RATE: How fast model learns
    # 2e-5 = 0.00002 (small = stable learning, won't overshoot)
    LEARNING_RATE = 2e-5

    # WARMUP_RATIO: Start with very small learning rate, 
    # gradually increase to LEARNING_RATE
    # Prevents model from making big mistakes early in training
    WARMUP_RATIO = 0.1

    # WEIGHT_DECAY: Prevents model from memorizing training data
    # (called "overfitting" - model works on training data but fails on new data)
    WEIGHT_DECAY = 0.01

    # GRADIENT_ACCUMULATION_STEPS: 
    # If BATCH_SIZE=16 is too big for your RAM,
    # process 8 articles × 2 steps = same effect as 16
    GRADIENT_ACCUMULATION_STEPS = 2

    # EARLY_STOPPING_PATIENCE:
    # Stop training if accuracy doesn't improve for 2 epochs
    # Saves time and prevents overfitting
    EARLY_STOPPING_PATIENCE = 2

    # ── Output Labels ───────────────────────────────────────
    NUM_LABELS = 2                        # Only 2 classes: FAKE or REAL
    LABEL2ID   = {"REAL": 0, "FAKE": 1}  # Text label → number
    ID2LABEL   = {0: "REAL", 1: "FAKE"}  # Number → text label

    # ── Prediction Confidence Settings ──────────────────────
    # If model is less than 65% sure → say UNCERTAIN instead of guessing
    CONFIDENCE_THRESHOLD = 0.65

    # ── Data Split Ratios ───────────────────────────────────
    # Out of all training data:
    # 75% used for training the model
    # 10% used for validation (check during training)
    # 15% used for final testing (never seen during training)
    TEST_SIZE   = 0.15
    VAL_SIZE    = 0.10
    RANDOM_SEED = 42  # Makes random splits reproducible

    # ── Device: GPU or CPU ──────────────────────────────────
    # torch.cuda.is_available() checks if you have NVIDIA GPU
    # GPU = 10x faster training
    # CPU = slower but still works (will take longer)
    DEVICE = "cuda" if torch.cuda.is_available() else "cpu"

    @classmethod
    def print_config(cls):
        print("=" * 50)
        print("       ML MODEL CONFIGURATION")
        print("=" * 50)
        print(f"  Base Model    : {cls.BASE_MODEL_NAME}")
        print(f"  Device        : {cls.DEVICE}")
        print(f"  Max Length    : {cls.MAX_LENGTH} tokens")
        print(f"  Batch Size    : {cls.BATCH_SIZE}")
        print(f"  Epochs        : {cls.NUM_EPOCHS}")
        print(f"  Learning Rate : {cls.LEARNING_RATE}")
        print(f"  Save Path     : {cls.FINE_TUNED_PATH}")
        print("=" * 50)