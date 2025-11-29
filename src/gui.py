# src/gui.py

import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from tkinter import scrolledtext
import threading
from pathlib import Path
from dotenv import load_dotenv
import os
from datetime import datetime

from PIL import Image, ImageTk
from fpdf import FPDF

# Load environment variables
load_dotenv()

# Fetchers
try:
    from src.fetchers.ncbi_fetcher import NCBIFetcher
    from src.fetchers.ensembl_fetcher import EnsemblFetcher
    from src.fetchers.uniprot_fetcher import UniProtFetcher
except Exception:
    NCBIFetcher = EnsemblFetcher = UniProtFetcher = None

# GROQ AI
from groq import Groq
API_KEY = os.getenv("GROQ_API_KEY")
client = Groq(api_key=API_KEY) if API_KEY else None

MODEL_NAME = "llama-3.1-8b-instant"
OUTPUT_DIR = Path("outputs"); OUTPUT_DIR.mkdir(exist_ok=True)
ASSETS_DIR = Path("assets")
LOGO_PATH = ASSETS_DIR / "logo.png"

# -------------------- helper functions --------------------

def auto_fetch(sequence_id: str):
    sid = sequence_id.strip()
    if not sid: return None
    try:
        if UniProtFetcher and sid[0].isalpha() and any(c.isdigit() for c in sid):
            return UniProtFetcher().fetch(sid)
    except Exception: pass
    try:
        if EnsemblFetcher and sid.startswith("ENS"):
            seq = EnsemblFetcher().get_sequence(sid)
            return {"id": sid, "type": "ensembl", "description": "", "sequence": seq, "fasta": f">{sid}\n{seq}\n"}
    except Exception: pass
    try:
        if NCBIFetcher: return NCBIFetcher().fetch(sid)
    except Exception: pass
    return None

def generate_ai_summary_groq(text: str) -> str:
    if client is None: return "[AI disabled] GROQ_API_KEY not set in .env."
    try:
        resp = client.chat.completions.create(
            model=MODEL_NAME,
            messages=[
                {"role": "system", "content": "You are an expert bioinformatics summarizer."},
                {"role": "user", "content": "Summarize the following metadata in 4 concise bullet points:\n\n" + text}
            ],
            max_tokens=300,
            temperature=0.2,
        )
        return resp.choices[0].message.content
    except Exception as e:
        return f"[AI error] {e}"

def export_summary_pdf(out_pdf_path: Path, summary_text: str, fasta_path: Path = None, logo_path: Path | None = None):
    pdf = FPDF(); pdf.set_auto_page_break(auto=True, margin=12); pdf.add_page()
    if logo_path and logo_path.exists():
        try: pdf.image(str(logo_path), x=10, y=8, w=50); pdf.ln(30)
        except Exception: pdf.ln(8)
    pdf.set_font("Arial", size=12)
    pdf.multi_cell(0, 6, "Bio-Data Fetcher Report", align="L"); pdf.ln(4)
    pdf.set_font("Arial", size=10)
    pdf.cell(0, 6, f"Generated: {datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC')}", ln=True); pdf.ln(6)
    pdf.set_font("Arial", "B", 11); pdf.cell(0, 6, "AI Summary:", ln=True)
    pdf.set_font("Arial", size=10); pdf.multi_cell(0, 6, summary_text); pdf.ln(6)
    if fasta_path and fasta_path.exists():
        pdf.set_font("Arial", "B", 11); pdf.cell(0, 6, "FASTA:", ln=True); pdf.set_font("Courier", size=9)
        with open(fasta_path, "r", encoding="utf-8") as fh: fasta_content = fh.read()
        for line in fasta_content.splitlines(): pdf.multi_cell(0, 5, line)
    pdf.output(str(out_pdf_path))

# -------------------- GUI App --------------------

class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Bio-Data Fetcher — AI Powered")
        self.geometry("1000x780"); self.minsize(900, 600)
        self.latest_data = None
        self.build_top(); self.build_main()
        self.status_var = tk.StringVar(value="Ready.")
        self.status = ttk.Label(self, textvariable=self.status_var, anchor="w", padding=6)
        self.status.pack(fill="x", side="bottom")

    def build_top(self):
        top = ttk.Frame(self, padding=6); top.pack(fill="x", side="top")
        if LOGO_PATH.exists():
            try:
                img = Image.open(LOGO_PATH); img.thumbnail((220, 80))
                self.logo_img = ImageTk.PhotoImage(img)
                ttk.Label(top, image=self.logo_img).pack(side="left", padx=8)
            except Exception: ttk.Label(top, text="Bio-Data Fetcher", font=("Arial", 16, "bold")).pack(side="left", padx=8)
        else: ttk.Label(top, text="Bio-Data Fetcher", font=("Arial", 16, "bold")).pack(side="left", padx=8)
        ttk.Label(top, text="AI-powered sequence retrieval (NCBI, Ensembl, UniProt)", font=("Arial", 10)).pack(side="left", padx=12)

    def build_main(self):
        main = ttk.Frame(self); main.pack(fill="both", expand=True, padx=8, pady=8)
        sidebar = ttk.Frame(main, width=220); sidebar.pack(side="left", fill="y", padx=(0,8)); self.build_sidebar(sidebar)
        content = ttk.Frame(main); content.pack(side="left", fill="both", expand=True); self.build_content(content)

    def build_sidebar(self, parent):
        ttk.Label(parent, text="Quick Actions", font=("Arial", 12, "bold")).pack(anchor="w", pady=(6,8))
        ttk.Button(parent, text="Load IDs File", command=self.load_ids_file).pack(fill="x", pady=4)
        ttk.Button(parent, text="Batch Fetch (CSV)", command=self.batch_fetch_dialog).pack(fill="x", pady=4)
        ttk.Separator(parent).pack(fill="x", pady=8)
        ttk.Button(parent, text="Save Summary as TXT", command=self.save_summary_txt).pack(fill="x", pady=4)
        ttk.Button(parent, text="Export PDF Report", command=self.export_pdf_dialog).pack(fill="x", pady=4)
        ttk.Button(parent, text="Open outputs folder", command=self.open_outputs).pack(fill="x", pady=4)
        ttk.Separator(parent).pack(fill="x", pady=8)
        ttk.Label(parent, text=f"Model: {MODEL_NAME}", wraplength=200).pack(anchor="w", pady=6)
        ttk.Label(parent, text="Tips:", font=("Arial", 10, "bold")).pack(anchor="w", pady=(8,2))
        tips = ("• Paste single ID above and click Fetch\n• Use Batch for many IDs\n• Save report or export PDF")
        ttk.Label(parent, text=tips, wraplength=200).pack(anchor="w")

    def build_content(self, parent):
        top_row = ttk.Frame(parent); top_row.pack(fill="x")
        ttk.Label(top_row, text="Enter ID:").pack(side="left")
        self.id_var = tk.StringVar()
        ttk.Entry(top_row, textvariable=self.id_var, width=40).pack(side="left", padx=8)
        ttk.Button(top_row, text="Fetch", command=self.start_fetch).pack(side="left", padx=6)
        ttk.Button(top_row, text="Generate Summary", command=self.start_summary).pack(side="left", padx=6)
        ttk.Button(top_row, text="Save FASTA", command=self.save_fasta).pack(side="left", padx=6)
        ttk.Button(top_row, text="Toggle Dark", command=self.toggle_dark).pack(side="right", padx=6)
        mid = ttk.Frame(parent); mid.pack(fill="both", expand=True, pady=8)
        left = ttk.Frame(mid); left.pack(side="left", fill="both", expand=True)
        ttk.Label(left, text="Fetched Data:").pack(anchor="w")
        self.fetched_text = scrolledtext.ScrolledText(left, height=20); self.fetched_text.pack(fill="both", expand=True, padx=4, pady=4)
        ttk.Button(left, text="Copy Fetched", command=self.copy_fetched).pack(anchor="w", padx=4, pady=(0,6))
        right = ttk.Frame(mid); right.pack(side="left", fill="both", expand=True, padx=(8,0))
        ttk.Label(right, text="AI Summary:").pack(anchor="w")
        self.summary_text = scrolledtext.ScrolledText(right, height=20); self.summary_text.pack(fill="both", expand=True, padx=4, pady=4)
        btn_row = ttk.Frame(right); btn_row.pack(fill="x", pady=(4,0))
        ttk.Button(btn_row, text="Copy Summary", command=self.copy_summary).pack(side="left")
        ttk.Button(btn_row, text="Save Summary TXT", command=self.save_summary_txt).pack(side="left", padx=6)

    def load_ids_file(self):
        path = filedialog.askopenfilename(filetypes=[("Text files","*.txt"), ("CSV files","*.csv"), ("All files","*.*")])
        if not path: return
        try:
            ids = []
            with open(path, "r", encoding="utf-8") as f:
                for line in f:
                    v = line.strip().split(",")[0]
                    if v: ids.append(v)
            messagebox.showinfo("IDs loaded", f"Loaded {len(ids)} IDs.")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load file: {e}")

    def start_fetch(self):
        sid = self.id_var.get().strip()
        if not sid: messagebox.showerror("Error", "Enter an ID first."); return
        threading.Thread(target=self.run_fetch, args=(sid,), daemon=True).start()

    def run_fetch(self, sid):
        self.set_status("Fetching data..."); self.fetched_text.delete("1.0", "end"); self.summary_text.delete("1.0", "end")
        data = auto_fetch(sid)
        if not data:
            self.fetched_text.insert("end", "❌ No data found for this ID.\n"); self.set_status("Fetch failed."); return
        fid = data.get("id", sid); ftype = data.get("type", data.get("source", "unknown"))
        fdesc = data.get("description", data.get("desc", "")); fasta = data.get("fasta") or f">{fid}\n{data.get('sequence','')}\n"
        seq = data.get("sequence", "".join([ln.strip() for ln in fasta.splitlines() if not ln.startswith(">")]))
        display = f"ID: {fid}\nType: {ftype}\nDescription: {fdesc}\nSequence length: {len(seq)}\n\nFASTA:\n{fasta}"
        self.fetched_text.insert("end", display)
        out_path = OUTPUT_DIR / f"{fid}.fasta"; out_path.write_text(fasta, encoding="utf-8")
        self.latest_data = {"id": fid, "type": ftype, "description": fdesc, "sequence": seq, "fasta": fasta, "fasta_path": out_path}
        self.set_status("Fetch complete.")

    def start_summary(self):
        if not getattr(self, "latest_data", None): messagebox.showinfo("Info", "Fetch a sequence first."); return
        threading.Thread(target=self.run_summary, args=(self.latest_data,), daemon=True).start()

    def run_summary(self, data):
        self.set_status("Generating AI summary..."); self.summary_text.delete("1.0", "end")
        text = f"Description: {data['description']}\nSequence length: {len(data['sequence'])}\nType: {data['type']}\nFASTA:\n{data['fasta']}"
        summary = generate_ai_summary_groq(text); self.summary_text.insert("end", summary); self.set_status("Summary ready.")

    def save_fasta(self):
        if not getattr(self, "latest_data", None): messagebox.showinfo("Info", "Fetch a sequence first."); return
        path = filedialog.asksaveasfilename(defaultextension=".fasta", filetypes=[("FASTA","*.fasta"),("All","*.*")])
        if not path: return; Path(path).write_text(self.latest_data["fasta"], encoding="utf-8")
        self.set_status(f"FASTA saved: {path}")

    def save_summary_txt(self):
        text = self.summary_text.get("1.0", "end").strip()
        if not text: messagebox.showinfo("Info", "No summary to save."); return
        path = filedialog.asksaveasfilename(defaultextension=".txt", filetypes=[("Text","*.txt")])
        if not path: return; Path(path).write_text(text, encoding="utf-8"); self.set_status(f"Summary saved: {path}")

    def export_pdf_dialog(self):
        if not getattr(self, "latest_data", None): messagebox.showinfo("Info", "Fetch a sequence first."); return
        out = filedialog.asksaveasfilename(defaultextension=".pdf", filetypes=[("PDF","*.pdf")])
        if not out: return
        summary = self.summary_text.get("1.0", "end").strip(); fasta_path = self.latest_data.get("fasta_path")
        logo = LOGO_PATH if LOGO_PATH.exists() else None
        try: export_summary_pdf(Path(out), summary or "[No summary]", Path(fasta_path) if fasta_path else None, logo)
        except Exception as e: messagebox.showerror("Error", f"PDF export failed: {e}"); return
        self.set_status(f"PDF exported: {out}"); messagebox.showinfo("Exported", f"Saved PDF to {out}")

    def open_outputs(self):
        try: os.startfile(str(OUTPUT_DIR.resolve()))
        except Exception: messagebox.showinfo("Info", f"Outputs folder: {OUTPUT_DIR.resolve()}")

    def batch_fetch_dialog(self):
        path = filedialog.askopenfilename(filetypes=[("CSV","*.csv"),("Text","*.txt"),("All","*.*")])
        if not path: return; threading.Thread(target=self.run_batch, args=(Path(path),), daemon=True).start()

    def run_batch(self, path: Path):
        self.set_status("Running batch fetch..."); ids=[]
        try:
            text = path.read_text(encoding="utf-8")
            for line in text.splitlines(): v=line.strip().split(",")[0].strip(); v and ids.append(v)
        except Exception as e: self.set_status("Batch read failed."); messagebox.showerror("Error", f"Failed reading batch file: {e}"); return
        for sid in ids: self.run_fetch(sid)
        self.set_status("Batch fetch finished.")

    def copy_fetched(self): txt=self.fetched_text.get("1.0","end").strip(); self.clipboard_clear(); self.clipboard_append(txt); self.set_status("Fetched data copied to clipboard.")
    def copy_summary(self): txt=self.summary_text.get("1.0","end").strip(); self.clipboard_clear(); self.clipboard_append(txt); self.set_status("Summary copied to clipboard.")

    def toggle_dark(self):
        cur_bg = self.cget("bg"); self.configure(bg="#1e1e1e" if cur_bg=="SystemButtonFace" else "SystemButtonFace"); self.set_status("Toggled theme (basic).")

    def set_status(self, msg): self.status_var.set(msg); self.update_idletasks()

def launch_gui(): App().mainloop()

if __name__ == "__main__": launch_gui()