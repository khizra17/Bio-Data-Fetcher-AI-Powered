# src/fetchers/uniprot_fetcher.py
import requests
from typing import Dict

UNIPROT_REST = "https://rest.uniprot.org/uniprotkb"

class UniProtFetcher:
    def fetch(self, uniprot_id: str, retries: int = 2, delay: float = 1.0) -> Dict:
        # Use UniProt text fasta endpoint
        url = f"https://rest.uniprot.org/uniprotkb/{uniprot_id}.fasta"
        for attempt in range(retries + 1):
            try:
                r = requests.get(url, timeout=15)
                if r.status_code == 200:
                    fasta = r.text
                    seq = "".join([l.strip() for l in fasta.splitlines() if not l.startswith(">")])
                    header = fasta.splitlines()[0] if fasta.splitlines() else uniprot_id
                    return {
                        "id": uniprot_id,
                        "fasta": fasta,
                        "sequence": seq,
                        "description": header,
                        "organism": None,
                        "type": "protein"
                    }
                elif r.status_code == 404:
                    return None
                else:
                    r.raise_for_status()
            except Exception:
                if attempt < retries:
                    import time
                    time.sleep(delay)
                else:
                    raise



