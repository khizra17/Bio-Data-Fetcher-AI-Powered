# src/fetchers/ensembl_fetcher.py
import requests
from typing import Dict

ENSEMBL_REST = "https://rest.ensembl.org"

class EnsemblFetcher:
    def get_sequence(self, ensembl_id: str, retries: int = 2, delay: float = 1.0) -> Dict:
        headers = {"Accept": "text/plain"}
        url = f"{ENSEMBL_REST}/sequence/id/{ensembl_id}"
        for attempt in range(retries + 1):
            try:
                r = requests.get(url, headers=headers, timeout=15)
                if r.status_code == 200:
                    seq = r.text.strip()
                    fasta = f">{ensembl_id}\n" + "\n".join([seq[i:i+80] for i in range(0, len(seq), 80)])
                    return {
                        "id": ensembl_id,
                        "fasta": fasta,
                        "sequence": seq,
                        "description": ensembl_id,
                        "organism": None,
                        "type": "nucleotide" if ensembl_id.startswith("ENS") else "unknown"
                    }
                elif r.status_code == 429:
                    retry_after = int(r.headers.get("Retry-After", delay))
                    import time
                    time.sleep(retry_after)
                else:
                    r.raise_for_status()
            except Exception:
                if attempt < retries:
                    import time
                    time.sleep(delay)
                else:
                    raise

