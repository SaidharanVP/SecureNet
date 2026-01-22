import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# PATHS
DB_FILE = os.path.join(BASE_DIR, "firewall_policies.db")
LOG_FILE = os.path.join(BASE_DIR, "kernel_audit.log")

MODEL_DIR = os.path.join(BASE_DIR, "ml", "models")
ANOMALY_MODEL = os.path.join(MODEL_DIR, "anomaly_kernel.pkl")
CLASSIFIER_MODEL = os.path.join(MODEL_DIR, "classifier_kernel.pkl")

RAW_DATA_DIR = os.path.join(BASE_DIR, "ml", "data", "raw")
PROCESSED_DATA_FILE = os.path.join(BASE_DIR, "ml", "data", "processed", "master_dataset.csv")

# --- CRITICAL: MATCHING YOUR CSV COLUMNS ---
# The AI will look for EXACTLY these columns in your data.
FEATURES = [
    'Destination Port', 
    'Flow Duration', 
    'Total Fwd Packets', 
    'Total Length of Fwd Packets', 
    'Flow IAT Mean'
]