# src/pipeline.py
import csv
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
from tqdm import tqdm

from src.fetchers.ncbi_fetcher import NCBIFetcher
from src.fetchers.ensembl_fetcher import EnsemblFetcher
from src.fetchers.uniprot_fetcher import UniProtFetcher
from src.db.cache import init_db


from src.utils.enhancements import extract_gene_name, calc_sequence_length, retry_request

from src.ai.ai_summary import generate_functional_summary

ncbi = NCBIFetcher()
ensembl = EnsemblFetcher()
uniprot = UniProtFetcher()

FETCHERS = [
    ("Ensembl", ensembl.get_sequence),
    ("UniProt", uniprot.fetch),
    ("NCBI", ncbi.fetch),
]

def process_single(acc: str, out_dir: Path, retries: int = 3, delay: float = 1.0):
    out_dir.mkdir(parents=True, exist_ok=True)
    result = {
        "ID": acc,
        "Status": "Error",
        "Source": "",
        "File Path": "",
        "Description": "",
        "Gene_Name": "",
        "Length": "",
        "AI_Summary": "",
        "Attempts": 0,
        "Error": ""
    }

    for source_name, fetch_fn in FETCHERS:
        try:
            data, attempts = retry_request(lambda: fetch_fn(acc), retries=retries, delay=delay)
            result["Attempts"] = attempts
            if not data:
                continue

            fasta = data.get("fasta") if isinstance(data, dict) else ""
            seq = data.get("sequence") if isinstance(data, dict) else ""
            desc = data.get("description", "") if isinstance(data, dict) else ""

            if not seq and fasta:
                seq = "".join([l.strip() for l in fasta.splitlines() if not l.startswith(">")])

            if not seq:
                continue

            filename = f"{acc.replace('|','_')}.fasta"
            out_path = out_dir / filename
            with open(out_path, "w", encoding="utf-8") as fh:
                if fasta:
                    fh.write(fasta)
                else:
                    fh.write(f">{acc} {desc}\n")
                    for i in range(0, len(seq), 80):
                        fh.write(seq[i:i+80] + "\n")

            result.update({
                "Status": "Downloaded",
                "Source": source_name,
                "File Path": str(out_path),
                "Description": desc or acc,
                "Gene_Name": extract_gene_name(desc),
                "Length": calc_sequence_length(seq)
            })

            # AI summary best-effort
            ai = generate_functional_summary(sequence=seq, seq_type=data.get("type","unknown"), gene_name=result["Gene_Name"])
            result["AI_Summary"] = ai or ""
            return result

        except Exception as e:
            result["Error"] = str(e)
            continue

    if not result["Error"]:
        result["Error"] = "All fetchers failed"
    return result

def run_batch(input_file: str, outdir: str = "outputs", workers: int = 4):
    input_path = Path(input_file)
    out_dir = Path(outdir)
    ids = [line.strip() for line in input_path.read_text(encoding="utf-8").splitlines() if line.strip()]

    results = []
    with ThreadPoolExecutor(max_workers=workers) as ex:
        futures = {ex.submit(process_single, acc, out_dir): acc for acc in ids}
        for fut in tqdm(as_completed(futures), total=len(futures), desc="Processing"):
            try:
                results.append(fut.result())
            except Exception as e:
                acc = futures[fut]
                results.append({"ID": acc, "Status": "Error", "Error": str(e)})

    # write summary
    header = ["ID","Status","Source","File Path","Description","Gene_Name","Length","AI_Summary","Attempts","Error"]
    summary_file = out_dir / "summary.csv"
    with open(summary_file, "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=header)
        writer.writeheader()
        writer.writerows(results)

    return results

class Pipeline:
    def __init__(self, outdir="outputs", workers=4):
        self.outdir = Path(outdir)
        self.workers = workers

    def fetch_and_process(self, acc):
        return process_single(acc, self.outdir)

    def run(self, input_file):
        return run_batch(input_file, self.outdir, self.workers)


if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument("--input", required=True)
    p.add_argument("--outdir", default="outputs")
    p.add_argument("--workers", type=int, default=4)
    args = p.parse_args()
    res = run_batch(args.input, args.outdir, args.workers)
    print("Done. Summary saved to:", args.outdir + "/summary.csv")


