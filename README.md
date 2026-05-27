# Academia Downloader (academiadl-py)

> Simple tool to save Academia.edu papers as high-quality PDF files.

![Version](https://img.shields.io/badge/version-2.0.0-magenta.svg)
![Python](https://img.shields.io/badge/python-3.8+-blue.svg)
![License](https://img.shields.io/badge/license-MIT-green.svg)

**academiadl-py** is a CLI tool that helps you save research papers and documents from Academia.edu. It uses a browser engine to bypass pop-ups and captures each page accurately into a clean PDF.

---

### ⚠️ Legal Disclaimer

This tool is intended for personal archival of papers you already have legal access to. Please respect the authors and Academia's rules. The developers are not responsible for any misuse of this tool.

---

### Key Features

- **Smart Loading**: Automatically detects and loads every page, skipping annoying banners.
- **Auto-Organized Output**: Downloaded PDFs are neatly saved into the `output/` folder by default.
- **Safe Naming**: Automatically sanitizes filenames so they work flawlessly across Windows, Mac, and Linux.
- **Reliable Cleanup**: Temporary files are handled safely and automatically cleaned up, even if you stop the script midway.
- **Pick Pages**: Download the whole paper or just specific pages (e.g., `1-10`).
- **Auto-Retry**: Tries again if a page is slow to load for perfect captures.
- **High Quality**: Captures pages in HD for better reading and printing.
- **Join PDF**: Combines all captured pages into a single, clean PDF file.

---

### Installation

1. **Clone & Setup Environment**

   ```bash
   git clone https://github.com/coflyn/academiadl-py.git
   cd academiadl-py
   python3 -m venv venv
   source venv/bin/activate
   ```

2. **Install Requirements**
   ```bash
   pip install -r requirements.txt
   playwright install chromium
   ```

---

### Usage

Simply run the script with the document link:

```bash
python main.py "ACADEMIA_URL"
or
python main.py <enter>
```

**Custom Settings:**
All default settings (output, width, delay) can be configured in `config.ini`:

- `output` : Custom name for the final PDF file.
- `width` : Viewport width (higher = more resolution).
- `delay` : Delay to allow the page to settle before capture.
- `headless`: Set to `False` to watch the browser in action.
- `user_agent`: User agent to use for the browser.

---

### Supported Contents

- [x] Academia.edu Research Papers
- [x] Academia.edu Public Documents

---

### 📄 License

This project is licensed under the **MIT License**. See the `LICENSE` file for details.
