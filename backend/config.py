from __future__ import annotations

import os

from dotenv import load_dotenv

load_dotenv()


CHROMA_PERSIST_DIR: str = os.getenv("CHROMA_PERSIST_DIR", "./chroma_data")
GOSSIP_INTERVAL_SECONDS: int = int(os.getenv("GOSSIP_INTERVAL_SECONDS", "60"))
MAX_MEMORY_RESULTS: int = int(os.getenv("MAX_MEMORY_RESULTS", "10"))
