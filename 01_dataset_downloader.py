""" 
    01_dataset_downloader.py
    Simple scraper for InfoCuria document listing.
    This script fetches the listing page, saves the raw HTML to a file, parses the documents table and writes selected fields into a CSV file encoded in UTF-8. Comments and messages use UK English.
"""

import datetime
from datetime import datetime
from pathlib import Path
import requests
from bs4 import BeautifulSoup
import csv
from typing import List
import re
from urllib.parse import urljoin
from utils import create_directory_with_gitkeep

### GLOBALS ###

# Language
LANGUAGE = "en" # it, en, fr, de, es, ...

DEFAULT_URL = (
    # without dates filter:
    # "https://curia.europa.eu/juris/documents.jsf?page=1&nat=or&mat=or&pcs=Oor&jur=C%2CT%2CF&for=&jge=&dates=&language=it&pro=&etat=clot&cit=none%252CC%252CCJ%252CR%252C2008E%252C%252C%252C%252C%252C%252C%252C%252C%252C%252Ctrue%252Cfalse%252Cfalse&oqp=&td=%3BALL&avg=&lgrec=it&lg="
    # with dates filter, etat=clot (closed clauses), language=en
    f"https://curia.europa.eu/juris/documents.jsf?nat=or&mat=or&pcs=Oor&jur=C%2CT%2CF&for=&jge=&dates=%2524type%253Dpro%2524mode%253DfromTo%2524from%253D2025.01.01%2524to%253D2025.12.31&language={LANGUAGE}&pro=&etat=clot&cit=none%252CC%252CCJ%252CR%252C2008E%252C%252C%252C%252C%252C%252C%252C%252C%252C%252Ctrue%252Cfalse%252Cfalse&oqp=&td=%3BALL&avg=&lgrec=it&page=1"
    # Avoid using &cid=13813033 (token expring)
)

# Global filenames
DATA_DIR = "data"
CREATE_GITKEEP = True
curia_results = f"{DATA_DIR}/curia_scraping_{LANGUAGE}.csv"
# Initial page number to start scraping from (inclusive)
INITIAL_PAGE = 1
# Final page number to iterate to (inclusive)
FINAL_PAGE = 237
BASE_URL = "https://curia.europa.eu"

# CSV header as a single semicolon-delimited string (add ECLI column)
# header from Curia: "Causa;Documento;Data;Nome delle parti;Materia;ECLI"
# CSV_HEADER = "CaseID;Activity;Timestamp;Party_Names;Area_of_Law;ECLI;EurLexLink"
CSV_HEADER = "CaseID;Activity;Timestamp;Party_Names;Area_of_Law;EurLex_Link"

### FUNCTIONS ###

def build_page_url(page: int) -> str:
    """Return the listing URL for the given page number."""
    # DEFAULT_URL already contains a page=1 parameter; replace or append safely
    if "page=" in DEFAULT_URL:
        # Simple replace of the page parameter
        return DEFAULT_URL.replace("page=1", f"page={page}")
    sep = "&" if "?" in DEFAULT_URL else "?"
    return f"{DEFAULT_URL}{sep}page={page}"


def fetch_page(url: str) -> str:
    """Fetch the page at `url` and return its HTML text.

    Raises requests.HTTPError for non-success responses.
    """
    resp = requests.get(url)
    resp.raise_for_status()
    return resp.text


def parse_table(html: str) -> List[List[str]]:
    """Parse the HTML and extract rows from the documents table.

    Returns a list of rows where each row is [case, document, date, parties, subject].
    """
    soup = BeautifulSoup(html, "html.parser")
    table = soup.find("table", {"class": "detail_table_documents"})
    if not table:
        return []

    tbody = table.find("tbody")
    if not tbody:
        return []

    rows: List[List[str]] = []
    for tr in tbody.find_all("tr", class_="table_document_ligne"):
        def get_text(td_class: str) -> str:
            td = tr.find("td", {"class": td_class})
            return td.get_text(strip=True) if td else ""

        # Extract CaseID, Document, Date, Party Names, Area of Law
        case_id = get_text("table_cell_aff")
        
        document = get_text("table_cell_doc")
        
        date = get_text("table_cell_date")
        # Normalize date to YYYY-MM-DD when possible
        date = normalize_date(date)

        parties = get_text("table_cell_nom_usuel")

        materia_td = tr.find("td", {"class": "table_cell_links_curia"})
        subject = " ".join(materia_td.stripped_strings) if materia_td else ""

        """
        # Extract ECLI if present in the document string.
        ecli = ""
        # Match any prefix and an ECLI:... suffix
        m = re.match(r"^(.*?)(ECLI:.*)$", document)
        if m:
            prefix, ecli_part = m.groups()
            # Document becomes the prefix concatenated with 'ECLI' (no suffix)
            document = (prefix + " (ECLI)").strip()
            ecli = ecli_part.strip()
        """
        # EurLex Link (table_cell_aff)
        eurlex_link = ""
        a_tag = tr.select_one('td.table_cell_aff a[href*="eur-lex.europa.eu"]')
        if not a_tag:
            case_td = tr.select_one('td.table_cell_aff')
            if case_td:
                a_tag = case_td.find('a', href=True)
        if not a_tag:
            a_tag = tr.find('a', href=re.compile(r'eur-lex\.europa\.eu'))
        if a_tag:
            eurlex_link = urljoin(BASE_URL, a_tag.get('href', '').strip())
        
        # print(f"Found EurLex link: {eurlex_link}")

        # rows.append([case_id, document, date, parties, subject, ecli, eurlex_link])
        rows.append([case_id, document, date, parties, subject, eurlex_link])

    return rows


def normalize_date(date_str: str) -> str:
    """Try to normalise a date string into ISO format YYYY-MM-DD.

    If parsing fails, return the original string unchanged.
    The function recognises formats like:
    - DD/MM/YYYY or D/M/YYYY
    - DD.MM.YYYY
    - YYYY-MM-DD
    - D MonthName YYYY (Italian month names accepted)
    """
    if not date_str:
        return ""

    date_str = date_str.strip()

    # Already ISO-like
    iso_match = re.match(r"^(\d{4})-(\d{1,2})-(\d{1,2})$", date_str)
    if iso_match:
        y, m, d = iso_match.groups()
        try:
            return datetime(int(y), int(m), int(d)).strftime("%Y-%m-%d")
        except ValueError:
            return date_str

    # Common separators
    for fmt in ("%d/%m/%Y", "%d.%m.%Y", "%d-%m-%Y", "%d %m %Y"):
        try:
            return datetime.strptime(date_str, fmt).strftime("%Y-%m-%d")
        except ValueError:
            pass

    # Try with month names in Italian (e.g. '1 gennaio 2020')
    italian_months = {
        "gennaio": "01", "febbraio": "02", "marzo": "03", "aprile": "04",
        "maggio": "05", "giugno": "06", "luglio": "07", "agosto": "08",
        "settembre": "09", "ottobre": "10", "novembre": "11", "dicembre": "12",
    }

    m = re.match(r"^(\d{1,2})\s+([A-Za-zÀ-ÿ]+)\s+(\d{4})$", date_str)
    if m:
        day, month_name, year = m.groups()
        month_name_l = month_name.lower()
        if month_name_l in italian_months:
            month = italian_months[month_name_l]
            try:
                return datetime(int(year), int(month), int(day)).strftime("%Y-%m-%d")
            except ValueError:
                return date_str

    # Fallback: return original
    return date_str

def main() -> int:
    """Main entry point: fetch DEFAULT_URL, save page, parse table and write CSV."""
    # Iterate pages from INITIAL_PAGE to FINAL_PAGE (inclusive) and accumulate rows.
    all_rows: List[List[str]] = []
    for page in range(INITIAL_PAGE, FINAL_PAGE + 1):
        page_url = build_page_url(page)
        print(f"Fetching page {page}/{FINAL_PAGE}: {page_url} \n")
        try:
            html = fetch_page(page_url)
        except requests.HTTPError as exc:
            print(f"Failed to fetch page {page}: {exc}")
            # continue to next page rather than aborting the whole run
            continue
        except requests.RequestException as exc:
            print(f"Network error while fetching page {page}: {exc}")
            continue

        # Save the raw HTML for this page
        """
        page_filename = f"curia_page_{page}.html"
        try:
            with open(page_filename, "w", encoding="utf-8") as f:
                f.write(html)
        except OSError as exc:
            print(f"Failed to save HTML page to {page_filename}: {exc}")
            # proceed but do not abort
        """

        rows = parse_table(html)
        if not rows:
            print(f"No rows found on page {page}.")
            # proceed to next page
            continue

        all_rows.extend(rows)

    if not all_rows:
        print("No rows collected from any page.")
        return 4

    # Write all collected rows to CSV in append mode. If the file does not
    # exist yet, write the header first.
    write_header = not Path(curia_results).exists()
    try:
        with open(curia_results, "a", newline="", encoding="utf-8") as csvfile:
            writer = csv.writer(csvfile, delimiter=";")
            if write_header:
                writer.writerow(CSV_HEADER.split(";"))
            for row in all_rows:
                writer.writerow(row)
    except OSError as exc:
        print(f"Failed to write CSV file: {exc}")
        return 5

    print(f"Table saved to '{curia_results}' (collected from pages {INITIAL_PAGE}..{FINAL_PAGE})")
    return 0

### MAIN ###
if __name__ == "__main__":
    print()
    print("*** PROGRAM START ***")
    time_start = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"Start time: {time_start}")
    print("InfoCuria scraper started.")
    print()
    print(f"Ensuring downloads directory exists at '{DATA_DIR}'...")
    create_directory_with_gitkeep(DATA_DIR, create_gitkeep=CREATE_GITKEEP)
    print()
    print()
    print(f"Fetching from page {INITIAL_PAGE} to {FINAL_PAGE}.")
    main()
    time_end = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"InfoCuria scraper finished.")
    print()
    print(f"End time: {time_end}")
    print("*** PROGRAM END ***")
    print()
