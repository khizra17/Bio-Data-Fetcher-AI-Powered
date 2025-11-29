# src/fetchers/ncbi_fetcher.py
from Bio import Entrez, SeqIO
import io
import time
from typing import Dict
from dotenv import load_dotenv
import os

load_dotenv()
Entrez.email = os.getenv("NCBI_EMAIL", "example@example.com")

class NCBIFetcher:
    def fetch(self, accession: str, retries: int = 2, delay: float = 1.0) -> Dict:
        for attempt in range(retries + 1):
            try:
                handle = Entrez.efetch(db="nucleotide", id=accession, rettype="fasta", retmode="text")
                fasta = handle.read()
                handle.close()
                if not fasta or ">" not in fasta:
                    raise ValueError("Empty FASTA or invalid accession")
                # parse sequence
                seq = "".join([line.strip() for line in fasta.splitlines() if not line.startswith(">")])
                header = fasta.splitlines()[0] if fasta.splitlines() else ""
                return {
                    "id": accession,
                    "fasta": fasta,
                    "sequence": seq,
                    "description": header,
                    "organism": None,
                    "type": "nucleotide"
                }
            except Exception as e:
                if attempt < retries:
                    time.sleep(delay)
                else:
                    raise

