# Bio-Data Fetcher — AI Powered

Bio-Data Fetcher is a Python desktop application to fetch DNA and protein sequences from NCBI, Ensembl, and UniProt, generate AI summaries, and export reports.

![App Screenshot](bio.png)  

## Features

- Fetch sequences by single ID or batch file (CSV/TXT)
- Supports NCBI, Ensembl, and UniProt
- AI-powered summary generation using GROQ LLaMA
- Save sequences in FASTA format
- Export AI summaries & sequences as PDF
- Copy fetched data and summaries
- Dark mode toggle

## Installation

1. Clone the repository:

```bash
git clone https://github.com/khizra17/Bio-Data-Fetcher-AI-Powered.git
cd bio-data-fetcher
```

2. Create & activate a virtual environment:

```bash
python -m venv venv
# Windows
venv\Scripts\activate
# macOS/Linux
source venv/bin/activate
```

3. Install dependencies:

```bash
pip install -r requirements.txt
```

4. Add your GROQ API key in `.env`:

```
GROQ_API_KEY=your_api_key_here
```

5. Run the application:

```bash
python src/gui.py
```

## Usage

1. Enter a sequence ID and click **Fetch**.
2. Generate AI summary with **Generate Summary**.
3. Save data using **Save FASTA**, **Save Summary**, or **Export PDF**.
4. Load multiple IDs using **Batch Fetch**.
5. Toggle Dark Mode for UI.

## Folder Structure

```
bio-data-fetcher/
├── src/
│   ├── gui.py
│   └── fetchers/
├── outputs/
├── .env
├── requirements.txt
└── README.md
```

## Contributing

Contributions are welcome! Open issues or submit pull requests.

## License

MIT License


🧪 Author

Khizra Nasir
Bioinformatics Automation Engineer
Project: Bio Data Fetcher – Professional Automation Suite