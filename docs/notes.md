# Misc notes on this project
Some of these will end up in the Readme

## Setup
Project uses `uv` for dependency management.

### Install
```bash
uv sync
```

### Dependencies
- **pandas**: Data manipulation and CSV handling
- **beautifulsoup4**: HTML parsing for web scraping
- **selenium**: Browser automation for navigating WB project pages
- **requests**: HTTP requests
- **openpyxl**: Reading Excel files (input project lists)

## Project Structure
- `src/wb_pad_downloader/`: Core scraping logic
  - `scraper.py`: Functions for extracting project details and PAD links
- `notebooks/`: Exploratory analysis and prototyping
- `reference_code2/`: Original working code (childcare project)
- `data/`: Data outputs organized in bronze/silver/gold layers

