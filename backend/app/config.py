import os
from pathlib import Path

DATABASE_URL = os.getenv(
    'DATABASE_URL',
    'postgresql://postgres@127.0.0.1:5432/ethioguard',
)
MODEL_VERSION = os.getenv('ETHIOGUARD_MODEL_VERSION', '2.0.0')
MODEL_DIR = Path(
    os.getenv(
        'ETHIOGUARD_MODEL_DIR',
        str(Path(__file__).resolve().parents[2] / 'ml' / 'exports' / 'retrained'),
    )
)
