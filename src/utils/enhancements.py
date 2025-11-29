# src/utils/enhancements.py
import re, time
from typing import Callable, Any, Tuple

def extract_gene_name(description: str) -> str:
    if not description:
        return ""
    # common tags: GN=GENE, gene=GENE, or plain codes like BRCA2
    m = re.search(r"GN=([A-Za-z0-9_\-]+)", description)
    if m:
        return m.group(1)
    m = re.search(r"gene=([A-Za-z0-9_\-]+)", description)
    if m:
        return m.group(1)
    # find uppercase token
    tokens = re.findall(r"[A-Za-z0-9_]+", description)
    for t in tokens:
        if t.isupper() and 2 <= len(t) <= 8:
            return t
    return description.split()[0] if description else ""

def calc_sequence_length(seq: str) -> int:
    if not seq:
        return 0
    return len(re.sub(r"\s+", "", seq))

def retry_request(fn: Callable[..., Any], retries: int = 3, delay: float = 1.0, *args, **kwargs) -> Tuple[Any, int]:
    attempts = 0
    last_exc = None
    for i in range(1, retries + 1):
        attempts = i
        try:
            return fn(*args, **kwargs), attempts
        except Exception as e:
            last_exc = e
            if i < retries:
                time.sleep(delay)
            else:
                raise
    raise last_exc
