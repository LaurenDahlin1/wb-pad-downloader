"""
Main script for scraping World Bank project details and PAD links.
"""

import sys
import time
from pathlib import Path
import logging

import pandas as pd
from selenium import webdriver

from src.wb_pad_downloader.scraper import (
    get_project_details,
    get_pad_links,
    save_project_details,
    save_pad_links,
    combine_csvs_from_folder,
    download_pads_from_dataframe,
    create_project_summary
)


# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('scraping.log'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)


def get_already_processed(output_dir: Path) -> set:
    """Get set of project IDs that have already been processed."""
    processed = set()
    if output_dir.exists():
        for file in output_dir.glob("*.csv"):
            # Extract project ID from filename (e.g., P123456_detail.csv -> P123456)
            pid = file.stem.split('_')[0]
            processed.add(pid)
    return processed


def scrape_all_projects(
    input_csv: str = "data/bronze/target_pads/pads_to_scrape.csv",
    output_dir_details: str = "data/silver/project_details",
    output_dir_pads: str = "data/silver/pad_links",
    delay: int = 2
) -> None:
    """
    Scrape all projects from input CSV.
    
    Args:
        input_csv: Path to CSV with project list (must have 'Project ID' column)
        output_dir_details: Output directory for project details
        output_dir_pads: Output directory for PAD links
        delay: Delay in seconds between requests
    """
    # Set up paths
    project_root = Path(__file__).parent
    input_path = project_root / input_csv
    details_path = project_root / output_dir_details
    pads_path = project_root / output_dir_pads
    
    # Validate input file exists
    if not input_path.exists():
        logger.error(f"Input CSV file not found: {input_path}")
        logger.info(f"Please provide a CSV file with a 'Project ID' column")
        sys.exit(1)
    
    # Create output directories
    details_path.mkdir(parents=True, exist_ok=True)
    pads_path.mkdir(parents=True, exist_ok=True)
    
    # Load projects
    logger.info(f"Loading projects from {input_path}")
    try:
        projects = pd.read_csv(input_path, encoding='latin-1')
    except:
        # Try default UTF-8 encoding if latin-1 fails
        projects = pd.read_csv(input_path)
    
    # Validate 'Project ID' column exists
    if 'Project ID' not in projects.columns:
        logger.error(f"CSV file must contain a 'Project ID' column")
        logger.info(f"Found columns: {', '.join(projects.columns)}")
        sys.exit(1)
    
    total_projects = len(projects)
    logger.info(f"Found {total_projects} projects to process")
    
    # Check for already processed projects
    already_processed = get_already_processed(details_path)
    if already_processed:
        logger.info(f"Found {len(already_processed)} already processed projects - will skip these")
    
    # Initialize browser once for all projects
    logger.info("Initializing browser...")
    browser = webdriver.Firefox()
    
    # Track results
    successful = []
    failed = []
    skipped = []
    
    try:
        for idx, row in projects.iterrows():
            project_id = row['Project ID']
            project_name = row.get('Project name ', 'Unknown')
            
            # Skip if already processed
            if project_id in already_processed:
                skipped.append(project_id)
                logger.info(f"[{idx+1}/{total_projects}] Skipping {project_id} (already processed)")
                continue
            
            logger.info(f"[{idx+1}/{total_projects}] Processing {project_id} - {project_name}")
            project_url = f"https://projects.worldbank.org/en/projects-operations/project-detail/{project_id}"
            
            try:
                # Extract project details
                logger.info(f"  Extracting project details...")
                details_df = get_project_details(project_id, project_url, browser)
                save_project_details(details_df, project_id, str(details_path))
                logger.info(f"  ✓ Saved project details ({len(details_df.columns)} fields)")
                
                # Extract PAD links
                logger.info(f"  Extracting PAD links...")
                pads_df = get_pad_links(project_id, project_url, browser)
                save_pad_links(pads_df, project_id, str(pads_path))
                
                # Count actual PADs
                actual_pads = len(pads_df[pads_df['doc_type'] == 'Project Appraisal Document'])
                logger.info(f"  ✓ Saved PAD links ({len(pads_df)} documents, {actual_pads} PADs)")
                
                successful.append(project_id)
                
                # Delay between requests
                time.sleep(delay)
                
            except Exception as e:
                logger.error(f"  ✗ Error processing {project_id}: {str(e)}")
                failed.append({'project_id': project_id, 'error': str(e)})
                # Continue to next project even if this one fails
                time.sleep(delay)
                continue
    
    finally:
        # Always close browser
        logger.info("Closing browser...")
        browser.quit()
    
    # Log summary
    logger.info("\n" + "="*60)
    logger.info("SCRAPING SUMMARY")
    logger.info("="*60)
    logger.info(f"Total projects: {total_projects}")
    logger.info(f"Successful: {len(successful)}")
    logger.info(f"Failed: {len(failed)}")
    logger.info(f"Skipped (already processed): {len(skipped)}")
    
    if failed:
        logger.warning("\nFailed projects:")
        for item in failed:
            logger.warning(f"  {item['project_id']}: {item['error']}")
        
        # Save failed projects list
        failed_df = pd.DataFrame(failed)
        failed_path = project_root / "data/failed_projects.csv"
        failed_df.to_csv(failed_path, index=False)
        logger.info(f"\nFailed projects saved to {failed_path}")


def download_all_pad_pdfs(
    pads_dir: str = "data/silver/pad_links",
    output_dir: str = "data/bronze/pad_pdfs",
    delay: int = 2
) -> None:
    """
    Download all PAD PDFs from silver pad_links CSVs.
    
    Args:
        pads_dir: Directory with PAD links CSVs
        output_dir: Directory to save PDF files
        delay: Delay in seconds between downloads
    """
    project_root = Path(__file__).parent
    pads_path = project_root / pads_dir
    output_path = project_root / output_dir
    
    # Create output directory
    output_path.mkdir(parents=True, exist_ok=True)
    
    # Get all pad_links CSV files
    pad_files = list(pads_path.glob("*_pads.csv"))
    total_files = len(pad_files)
    
    if total_files == 0:
        logger.warning(f"No PAD link files found in {pads_path}")
        return
    
    logger.info(f"Found {total_files} PAD link files to process")
    
    # Check for already downloaded PDFs
    existing_pdfs = set()
    if output_path.exists():
        for pdf_file in output_path.glob("*.pdf"):
            # Extract project ID from filename (e.g., P123456_1.pdf -> P123456)
            pid = pdf_file.stem.split('_')[0]
            existing_pdfs.add(pid)
    
    if existing_pdfs:
        logger.info(f"Found {len(existing_pdfs)} projects with existing PDFs - will skip these")
    
    # Track results
    successful_projects = []
    failed_projects = []
    skipped_projects = []
    total_pads_downloaded = 0
    
    for idx, pad_file in enumerate(pad_files, start=1):
        # Extract project ID from filename
        project_id = pad_file.stem.split('_')[0]
        
        # Skip if PDFs already exist for this project
        if project_id in existing_pdfs:
            skipped_projects.append(project_id)
            logger.info(f"[{idx}/{total_files}] Skipping {project_id} (PDFs already downloaded)")
            continue
        
        logger.info(f"[{idx}/{total_files}] Processing {project_id}...")
        
        try:
            # Load PAD links
            pads_df = pd.read_csv(pad_file)
            
            # Filter for actual PADs
            actual_pads = pads_df[pads_df['doc_type'] == 'Project Appraisal Document']
            
            if len(actual_pads) == 0:
                logger.info(f"  No PAD documents found for {project_id}")
                continue
            
            logger.info(f"  Found {len(actual_pads)} PAD(s) to download")
            
            # Download PDFs
            download_results = download_pads_from_dataframe(
                pads_df=pads_df,
                download_dir=str(output_path),
                project_id=project_id,
                filter_pad_only=True,
                rename_files=True
            )
            
            # Count successful downloads
            num_downloaded = download_results['downloaded'].sum()
            total_pads_downloaded += num_downloaded
            
            if num_downloaded > 0:
                successful_projects.append(project_id)
                logger.info(f"  ✓ Downloaded {num_downloaded} PDF(s) for {project_id}")
            else:
                failed_projects.append(project_id)
                logger.warning(f"  ✗ Failed to download PDFs for {project_id}")
            
            # Delay between projects
            time.sleep(delay)
            
        except Exception as e:
            logger.error(f"  ✗ Error processing {project_id}: {str(e)}")
            failed_projects.append(project_id)
            time.sleep(delay)
            continue
    
    # Log summary
    logger.info("\n" + "="*60)
    logger.info("PDF DOWNLOAD SUMMARY")
    logger.info("="*60)
    logger.info(f"Total projects: {total_files}")
    logger.info(f"Successful: {len(successful_projects)}")
    logger.info(f"Failed: {len(failed_projects)}")
    logger.info(f"Skipped (already downloaded): {len(skipped_projects)}")
    logger.info(f"Total PADs downloaded: {total_pads_downloaded}")
    
    if failed_projects:
        logger.warning(f"\nFailed projects: {', '.join(failed_projects)}")


def create_gold_combined_files(
    input_csv: str = "data/bronze/target_pads/pads_to_scrape.csv",
    details_dir: str = "data/silver/project_details",
    pads_dir: str = "data/silver/pad_links",
    gold_dir: str = "data/gold"
) -> None:
    """
    Combine all silver CSV files into gold combined files.
    
    Args:
        input_csv: Path to input CSV with project IDs
        details_dir: Directory with project details CSVs
        pads_dir: Directory with PAD links CSVs
        gold_dir: Output directory for combined files
    """
    project_root = Path(__file__).parent
    details_path = project_root / details_dir
    pads_path = project_root / pads_dir
    gold_path = project_root / gold_dir
    
    # Create gold directory
    gold_path.mkdir(parents=True, exist_ok=True)
    
    logger.info("Creating combined files in gold layer...")
    
    # Combine project details
    logger.info(f"Combining project details from {details_path}...")
    details_output = gold_path / "all_project_details.csv"
    details_combined = combine_csvs_from_folder(str(details_path), str(details_output))
    logger.info(f"✓ Combined {len(details_combined)} project details -> {details_output}")
    
    # Combine PAD links
    logger.info(f"Combining PAD links from {pads_path}...")
    pads_output = gold_path / "all_pad_links.csv"
    pads_combined = combine_csvs_from_folder(str(pads_path), str(pads_output))
    logger.info(f"✓ Combined {len(pads_combined)} PAD records -> {pads_output}")
    
    # Create summary of PADs only
    actual_pads = pads_combined[pads_combined['doc_type'] == 'Project Appraisal Document']
    pads_only_output = gold_path / "all_pads_only.csv"
    actual_pads.to_csv(pads_only_output, index=False)
    logger.info(f"✓ Created PADs-only file with {len(actual_pads)} PADs -> {pads_only_output}")
    
    # Create project summary with PAD statistics
    logger.info(f"Creating project summary...")
    summary_output = gold_path / "project_summary.csv"
    summary_df = create_project_summary(
        input_csv=str(project_root / input_csv),
        details_dir=str(details_path),
        pads_dir=str(pads_path),
        pdf_dir=str(project_root / "data/bronze/pad_pdfs"),
        output_path=str(summary_output)
    )
    logger.info(f"✓ Created project summary with {len(summary_df)} projects -> {summary_output}")


def main():
    """Main entry point for the scraper."""
    import argparse
    
    parser = argparse.ArgumentParser(description='Scrape World Bank project data')
    parser.add_argument(
        '--mode',
        choices=['scrape', 'download', 'combine', 'all'],
        default='all',
        help='Mode: scrape (scrape projects), download (download PDFs), combine (create gold files), all (scrape + download + combine)'
    )
    parser.add_argument(
        '--input-csv',
        type=str,
        default='data/bronze/target_pads/pads_to_scrape.csv',
        help='Path to CSV file with project IDs (must have "Project ID" column). Default: data/bronze/target_pads/pads_to_scrape.csv'
    )
    parser.add_argument(
        '--delay',
        type=int,
        default=2,
        help='Delay in seconds between requests (default: 2)'
    )
    
    args = parser.parse_args()
    
    try:
        if args.mode in ['scrape', 'all']:
            logger.info("Starting scraping process...")
            scrape_all_projects(input_csv=args.input_csv, delay=args.delay)
        
        if args.mode in ['download', 'all']:
            logger.info("\nDownloading PAD PDFs...")
            download_all_pad_pdfs(delay=args.delay)
        
        if args.mode in ['combine', 'all']:
            logger.info("\nCreating combined gold files...")
            create_gold_combined_files(input_csv=args.input_csv)
        
        logger.info("\n✓ All done!")
        
    except KeyboardInterrupt:
        logger.warning("\n\nProcess interrupted by user")
        sys.exit(1)
    except Exception as e:
        logger.error(f"\nFatal error: {str(e)}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main()
