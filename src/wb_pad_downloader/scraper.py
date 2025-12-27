"""
Core scraping functionality for extracting project info and PAD links from WB website.
"""

from typing import Dict, List, Optional, Tuple
from time import sleep
from random import randint
import os
from pathlib import Path

import pandas as pd
from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.firefox.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC


def get_project_details(pid: str, url: str, browser: webdriver.Firefox) -> pd.DataFrame:
    """
    Extract project details from a World Bank project page.
    
    Args:
        pid: Project ID
        url: Project URL
        browser: Selenium Firefox webdriver instance
        
    Returns:
        DataFrame with project details
    """
    browser.get(url)
    sleep(randint(2, 5))
    
    page = browser.page_source
    page_soup = BeautifulSoup(page, 'html.parser')
    
    # Extract div that contains project info
    table_div = page_soup.find(class_="main-detail")
    list_elements = table_div.find_all("li")
    
    # Add text inside list elements to data frame
    header = []
    data_row = []
    for li in list_elements:
        try:
            header.append(li.find("label").text)
            data_row.append(li.find("p").text)
        except:
            pass
    
    # Create data frame from extracted elements
    df = pd.DataFrame(data_row).T
    df.columns = header
    
    sleep(randint(1, 3))
    
    return df


def get_pad_links(pid: str, url: str, browser: webdriver.Firefox) -> pd.DataFrame:
    """
    Extract PAD document links from a World Bank project page.
    
    Args:
        pid: Project ID
        url: Project URL
        browser: Selenium Firefox webdriver instance
        
    Returns:
        DataFrame with PAD links and document info
    """
    # Get initial page that loads in URL
    browser.get(url)
    sleep(randint(2, 5))
    
    # Click on documents tab
    doc_tab = browser.find_element(By.ID, "documents_top")
    doc_tab.click()
    sleep(randint(1, 3))
    
    page_initial = browser.page_source
    page_initial_soup = BeautifulSoup(page_initial, 'html.parser')
    
    # Check if initial page contains the >> indicating multiple pages
    find_angles = page_initial_soup.find_all(class_="fa fa-angle-right")
    
    # If there are multiple pages, iterate through looking for a page with the pad
    if len(find_angles) > 0:
        multi_page = 1
        
        # Get the load bar element and its text contents
        load_bar = page_initial_soup.find(class_="table_tab1").find_next(class_="col-lg-12")
        load_bar_txt = load_bar.text
        
        # Get the last page of the load bar
        if len(load_bar_txt) <= 9:
            last_page = load_bar_txt[-1]
        else:
            last_page = load_bar_txt[-2] + load_bar_txt[-1]
        last_page_num = int(last_page)
        
        # Iterate through pages until PAD is found
        for i in range(last_page_num, 0, -1):
            xpath_search = f"//*[text()='{i}']"
            last_page_element = browser.find_element(By.XPATH, xpath_search)
            last_page_element.click()
            sleep(2)
            page = browser.page_source
            page_soup = BeautifulSoup(page, 'html.parser')
            # Check for Project Appraisal Document
            pad_list = page_soup.findAll(text="Project Appraisal Document")
            if len(pad_list) > 0:
                break
    else:
        multi_page = 0
        page_soup = page_initial_soup
    
    # Get the table div
    table_div = page_soup.find("table")
    
    # Convert table div to pandas df
    table_pd = pd.read_html(str(table_div))[0]
    
    # Add url (empty) and project ID columns
    table_pd['url'] = ''
    table_pd['project_id'] = pid
    table_pd['multi_page'] = multi_page
    table_pd.columns = ['doc_title', 'doc_date', 'report_no', 'doc_type', 'url', 'pid', 'multi_page']
    
    # Add URLs to pandas table
    rows_data = table_div.find_all("tr")
    for r in range(1, len(rows_data)):
        row_data = rows_data[r]
        try:
            row_url = row_data.find('a')['href']
        except:
            row_url = ""
        df_r = r - 1
        table_pd.loc[df_r, 'url'] = row_url
    
    sleep(randint(1, 3))
    
    return table_pd


def save_project_details(df: pd.DataFrame, pid: str, output_dir: str = "data/project_details") -> None:
    """
    Save project details DataFrame to CSV.
    
    Args:
        df: DataFrame with project details
        pid: Project ID
        output_dir: Output directory path
    """
    os.makedirs(output_dir, exist_ok=True)
    filepath = os.path.join(output_dir, f"{pid}_detail.csv")
    df.to_csv(filepath, encoding='utf-8', index=False)


def save_pad_links(df: pd.DataFrame, pid: str, output_dir: str = "data/pad_links") -> None:
    """
    Save PAD links DataFrame to CSV.
    
    Args:
        df: DataFrame with PAD links
        pid: Project ID
        output_dir: Output directory path
    """
    os.makedirs(output_dir, exist_ok=True)
    filepath = os.path.join(output_dir, f"{pid}_pads.csv")
    df.to_csv(filepath, encoding='utf-8', index=False)


def combine_csvs_from_folder(folder_path: str, output_path: str) -> pd.DataFrame:
    """
    Combine all CSV files from a folder into a single DataFrame.
    
    Args:
        folder_path: Path to folder containing CSV files
        output_path: Path to save combined CSV
        
    Returns:
        Combined DataFrame
    """
    df_list = []
    
    for filename in os.listdir(folder_path):
        if filename.endswith('.csv'):
            file_path = os.path.join(folder_path, filename)
            df = pd.read_csv(file_path)
            df_list.append(df)
    
    combined_df = pd.concat(df_list, ignore_index=True)
    combined_df.to_csv(output_path, index=False)
    
    return combined_df


def create_project_summary(
    input_csv: str,
    details_dir: str = "data/silver/project_details",
    pads_dir: str = "data/silver/pad_links",
    pdf_dir: str = "data/bronze/pad_pdfs",
    output_path: str = "data/gold/project_summary.csv"
) -> pd.DataFrame:
    """
    Create a project-level summary with PAD statistics.
    
    Creates a summary file with all projects from the input CSV, including:
    - Project ID
    - Whether project details were found (1/0)
    - Number of PADs found (including 0s)
    - Number of PADs downloaded (including 0s)
    
    Args:
        input_csv: Path to input CSV with project IDs
        details_dir: Directory with project details CSVs
        pads_dir: Directory with PAD links CSVs
        pdf_dir: Directory with downloaded PDFs
        output_path: Path to save summary CSV
        
    Returns:
        Summary DataFrame
    """
    # Read input project IDs
    input_df = pd.read_csv(input_csv, encoding='latin-1')
    project_ids = input_df['Project ID'].tolist()
    
    summary_data = []
    
    for pid in project_ids:
        # Check if project details were found
        detail_file = Path(details_dir) / f"{pid}_detail.csv"
        details_found = 1 if detail_file.exists() else 0
        
        # Count PADs found
        pads_file = Path(pads_dir) / f"{pid}_pads.csv"
        pads_found = 0
        if pads_file.exists():
            pads_df = pd.read_csv(pads_file)
            # Filter to only Project Appraisal Documents
            pads_found = len(pads_df[pads_df['doc_type'] == 'Project Appraisal Document'])
        
        # Count PADs downloaded
        pads_downloaded = 0
        pdf_path = Path(pdf_dir)
        if pdf_path.exists():
            # Count files matching pattern {pid}_*.pdf
            pads_downloaded = len(list(pdf_path.glob(f"{pid}_*.pdf")))
        
        summary_data.append({
            'project_id': pid,
            'details_found': details_found,
            'pads_found': pads_found,
            'pads_downloaded': pads_downloaded
        })
    
    # Create DataFrame
    summary_df = pd.DataFrame(summary_data)
    
    # Ensure output directory exists
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    
    # Save to CSV
    summary_df.to_csv(output_path, index=False)
    
    return summary_df


def create_download_browser(download_dir: str) -> webdriver.Firefox:
    """
    Create a Firefox browser configured for PDF downloads.
    
    Args:
        download_dir: Directory path where PDFs should be downloaded
        
    Returns:
        Configured Firefox webdriver instance
    """
    # Ensure download directory exists
    os.makedirs(download_dir, exist_ok=True)
    
    # Configure Firefox options for PDF downloads
    options = Options()
    options.set_preference("browser.download.folderList", 2)
    options.set_preference("browser.download.manager.showWhenStarting", False)
    options.set_preference("browser.download.dir", str(Path(download_dir).absolute()))
    options.set_preference("browser.helperApps.neverAsk.saveToDisk", "application/pdf")
    options.set_preference("pdfjs.disabled", True)
    options.set_preference("plugin.scan.Acrobat", "99.0")
    options.set_preference("plugin.scan.plid.all", False)
    
    browser = webdriver.Firefox(options=options)
    return browser


def download_pad_pdf(
    url: str, 
    browser: webdriver.Firefox,
    wait_time: int = 5
) -> Tuple[bool, str]:
    """
    Download a PAD PDF from a document URL.
    
    Args:
        url: URL of the document page (not direct PDF link)
        browser: Firefox webdriver instance configured for downloads
        wait_time: Seconds to wait after clicking download
        
    Returns:
        Tuple of (success: bool, pdf_name: str or error_message: str)
    """
    try:
        # Navigate to document page
        browser.get(url)

         # Additional delay to ensure full page load
        sleep(2)

        # Wait up to 30 seconds for elements to load
        wait = WebDriverWait(browser, 30)
        
        # Additional delay to ensure full page load
        sleep(2)
        
        # Close cookie popup if it appears
        try:
            close_cookie = browser.find_element(By.CLASS_NAME, "close")
            close_cookie.click()
            sleep(1)
        except:
            pass
        
        # Wait up to 30 seconds for "Official PDF" link to be present and clickable
        xpath_search = "//*[text()='Official PDF']"
        pdf_link_element = wait.until(
            EC.element_to_be_clickable((By.XPATH, xpath_search))
        )
        
        # Additional delay after element is found
        sleep(2)
        
        # Get the PDF link and extract filename
        pdf_link = pdf_link_element.get_attribute('href')
        pdf_link_name = pdf_link.split("/")[-1].split(".")[0]
        
        # Click to download
        pdf_link_element.click()
        
        # Wait for download to complete
        sleep(wait_time)
        
        return True, pdf_link_name
        
    except Exception as e:
        return False, str(e)


def download_pads_from_dataframe(
    pads_df: pd.DataFrame,
    download_dir: str,
    project_id: str,
    filter_pad_only: bool = True,
    rename_files: bool = True
) -> pd.DataFrame:
    """
    Download all PAD PDFs from a DataFrame of PAD links.
    
    Args:
        pads_df: DataFrame with PAD links (output from get_pad_links)
        download_dir: Directory to save PDFs
        project_id: Project ID (used for naming)
        filter_pad_only: If True, only download "Project Appraisal Document" types
        rename_files: If True, rename files to {project_id}_{pad_num}.pdf format
        
    Returns:
        DataFrame with download results added
    """
    # Filter for PADs only if requested
    if filter_pad_only:
        download_df = pads_df[pads_df['doc_type'] == 'Project Appraisal Document'].copy()
    else:
        download_df = pads_df.copy()
    
    if len(download_df) == 0:
        print(f"No PAD documents found for {project_id}")
        return download_df
    
    # Create browser for downloads
    browser = create_download_browser(download_dir)
    
    # Add columns to track download status
    download_df['downloaded'] = False
    download_df['pdf_filename'] = ''
    download_df['renamed_filename'] = ''
    download_df['download_error'] = ''
    
    download_dir_path = Path(download_dir)
    
    try:
        for pad_num, (idx, row) in enumerate(download_df.iterrows(), start=1):
            doc_url = row['url']
            doc_title = row['doc_title']
            
            print(f"  Downloading PAD {pad_num}/{len(download_df)}: {doc_title}")
            
            # Capture PDF files BEFORE download
            pdf_files_before = set(download_dir_path.glob("*.pdf"))
            
            success, result = download_pad_pdf(doc_url, browser)
            
            download_df.at[idx, 'downloaded'] = success
            if success:
                original_filename = result
                download_df.at[idx, 'pdf_filename'] = original_filename
                print(f"    ✓ Downloaded: {original_filename}")
                
                # Rename file if requested
                if rename_files:
                    try:
                        
                        # Wait for new PDF file to appear with retry logic
                        max_wait = 10  # Maximum 10 seconds
                        wait_interval = 0.5  # Check every 0.5 seconds
                        elapsed = 0
                        
                        new_pdf_file = None
                        while elapsed < max_wait:
                            # Get current PDF files
                            pdf_files_now = set(download_dir_path.glob("*.pdf"))
                            # Find newly added files (or check for expected filename)
                            new_files = pdf_files_now - pdf_files_before
                            
                            if new_files:
                                # Get the most recently modified file
                                new_pdf_file = max(new_files, key=lambda p: p.stat().st_mtime)
                                break
                            
                            # Also check if expected filename exists
                            expected_path = download_dir_path / f"{original_filename}.pdf"
                            if expected_path.exists():
                                new_pdf_file = expected_path
                                break
                            
                            sleep(wait_interval)
                            elapsed += wait_interval
                        
                        # Additional delay to ensure file is completely written
                        sleep(2)
                        
                        if new_pdf_file and new_pdf_file.exists():
                            # Create new filename: project_id_pad_number.pdf
                            new_filename = f"{project_id}_{pad_num}.pdf"
                            new_path = download_dir_path / new_filename
                            
                            # Rename the file
                            new_pdf_file.rename(new_path)
                            download_df.at[idx, 'renamed_filename'] = new_filename
                            print(f"    ✓ Renamed to: {new_filename}")
                        else:
                            print(f"    ⚠ Could not find newly downloaded file after {max_wait}s")
                    except Exception as e:
                        print(f"    ⚠ Error renaming file: {e}")
            else:
                download_df.at[idx, 'download_error'] = result
                print(f"    ✗ Failed: {result}")
            
            # Small delay between downloads
            sleep(randint(1, 2))
    
    finally:
        browser.quit()
    
    return download_df
