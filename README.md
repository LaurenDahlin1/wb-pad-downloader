# World Bank PAD Downloader

A tool to scrape World Bank project details, PAD (Project Appraisal Document) links, and download PAD PDFs from the World Bank project website.

## Features

- **Scrape project details**: Extract project information from World Bank project pages
- **Extract PAD links**: Get all document links including PADs for each project
- **Download PDFs**: Automatically download PAD documents with organized naming
- **Resume capability**: Skip already-processed projects automatically
- **Flexible input**: Use any CSV file with project IDs
- **Data organization**: Outputs structured in bronze/silver/gold data layers

## Prerequisites

### Required Software

1. **Python 3.11+** 
2. **uv** - Fast Python package installer
   - Installation: https://docs.astral.sh/uv/getting-started/installation/
3. **Firefox browser** and **Selenium geckodriver**
   - Installation: https://www.selenium.dev/documentation/webdriver/getting_started/install_drivers/
   - Note: A Firefox browser window will open during scraping/downloading operations

## Installation

1. Clone this repository:
```bash
git clone <repository-url>
cd wb-pad-downloader
```

2. Install dependencies:
```bash
uv sync
```

## Usage

### Input Requirements

Your CSV file must have a column named `Project ID` containing World Bank project IDs (e.g., P123456).

Default location: `data/bronze/target_pads/pads_to_scrape.csv`

### Running the Script

#### Basic Usage

```bash
# Run everything: scrape → download PDFs → combine
uv run python main.py
```

#### Mode Options

```bash
# Scrape project details and PAD links only
uv run python main.py --mode scrape

# Download PDFs only (requires existing scrape data)
uv run python main.py --mode download

# Combine CSVs into gold files only
uv run python main.py --mode combine

# Do everything (default)
uv run python main.py --mode all
```

#### Custom Input CSV

```bash
# Use a different CSV file
uv run python main.py --input-csv path/to/your/projects.csv

# Example
uv run python main.py --input-csv data/bronze/target_pads/education_pads.csv
```

#### Adjust Request Delay

```bash
# Set delay between requests (in seconds, default is 2)
uv run python main.py --delay 5
```

#### Combined Options

```bash
# Scrape only with custom CSV and longer delay
uv run python main.py --mode scrape --input-csv my_projects.csv --delay 3

# Download PDFs with 5-second delay
uv run python main.py --mode download --delay 5
```

### Help

```bash
# See all options
uv run python main.py --help
```

## Data Structure

```
data/
├── bronze/
│   ├── target_pads/          # Input CSV files
│   │   └── pads_to_scrape.csv
│   └── pad_pdfs/             # Downloaded PDF files (renamed)
├── silver/
│   ├── project_details/      # Individual project detail CSVs
│   └── pad_links/            # Individual PAD link CSVs
└── gold/
    ├── all_project_details.csv   # Combined project details
    ├── all_pad_links.csv         # Combined all documents
    └── all_pads_only.csv         # Combined PADs only
```

## How It Works

### Scraping Process

1. Reads project IDs from input CSV
2. Opens Firefox browser (automated via Selenium)
3. For each project:
   - Navigates to project page
   - Extracts project details
   - Navigates to documents tab
   - Extracts all document links
   - Saves individual CSVs to silver layer
4. Skips projects already processed

### PDF Download Process

1. Reads PAD link CSVs from silver layer
2. Opens Firefox browser configured for downloads
3. For each project with PADs:
   - Navigates to document page
   - Clicks "Official PDF" link
   - Downloads and renames PDF as `{project_id}_{pad_number}.pdf`
4. Skips projects with existing PDFs

### Gold Layer Creation

Combines all individual CSVs from silver layer into unified files in gold layer.

## Interrupting and Resuming

The script is designed to be interruptible:

- Press `Ctrl+C` to stop at any time
- Re-run the same command to resume
- Already-processed projects are automatically skipped
- Already-downloaded PDFs are automatically skipped

Progress is logged to both console and `scraping.log`.

**Note on failures**: If some projects fail during a run (logged in `data/failed_projects.csv`), consider running the script a second time. Failures are often due to slow-loading pages or temporary network issues, and a second attempt usually succeeds for these projects.

## Testing

A Jupyter notebook is provided for testing the scraping functions on individual projects:

```bash
# Open the notebook
jupyter notebook notebooks/test_scraper.ipynb
```

## Troubleshooting

### Browser Issues

- **Firefox not found**: Ensure Firefox is installed and accessible
- **Geckodriver not found**: Install geckodriver and add to PATH ([instructions](https://www.selenium.dev/documentation/webdriver/getting_started/install_drivers/))
- **Browser opens but hangs**: Check your internet connection and World Bank website availability

### Import Errors

If you see import errors after making changes, restart your Python environment or notebook kernel.

### Rate Limiting

If you encounter rate limiting or blocks:
- Increase the delay: `--delay 5` or higher
- Run in smaller batches by splitting your input CSV

## Project Structure

```
.
├── main.py                   # Main script
├── src/
│   └── wb_pad_downloader/
│       ├── __init__.py
│       └── scraper.py        # Core scraping functions
├── notebooks/
│   └── test_scraper.ipynb    # Testing notebook
├── data/                     # Data directory (bronze/silver/gold)
├── docs/
│   └── notes.md             # Development notes
└── README.md                # This file
```

## Contributing

See [.github/instructions/project_overview.instructions.md](.github/instructions/project_overview.instructions.md) for development guidelines.

## License

This project is licensed under the [Creative Commons Attribution-NonCommercial-ShareAlike 4.0 International License](https://creativecommons.org/licenses/by-nc-sa/4.0/).

**You are free to:**
- **Share** — copy and redistribute the material in any medium or format
- **Adapt** — remix, transform, and build upon the material

**Under the following terms:**
- **Attribution** — You must give appropriate credit, provide a link to the license, and indicate if changes were made
- **NonCommercial** — You may not use the material for commercial purposes
- **ShareAlike** — If you remix, transform, or build upon the material, you must distribute your contributions under the same license

See the [LICENSE](LICENSE) file for full details.
