"""
    02_eurlex_country.py
    Extract country codes from EurLex links in the CSV produced by 01_dataset_downloader.py.
"""

import requests
from bs4 import BeautifulSoup
import pandas as pd
import datetime
from datetime import datetime

## GLOBALS ###
DATA_DIR = "data"
CSV_INPUT = f"{DATA_DIR}/curia_scraping_en.csv"
COL_ID = "CaseID"
COL_EURLEX = "EurLex_Link"
CSV_SEP = ";"

def extract_language_codes(url: str):
    """
        Extract language codes from the EurLex page at the given URL.
    """
    try:
        # Send an HTTP GET request to the given URL with a 20-second timeout
        r = requests.get(url, timeout=20)
        r.raise_for_status()
    except requests.RequestException:
        # Return an empty string if the URL is unreachable or invalid
        return ""

    # Parse the HTML content using BeautifulSoup
    soup = BeautifulSoup(r.text, "html.parser")

    # Check if the page contains a warning alert (e.g., page not found or restricted content)
    if soup.find("div", class_="alert alert-warning", role="alert"):
        return ""

    codes = []
    # Select all <sup class="languageAsterisk"> elements
    for sup in soup.select("sup.languageAsterisk"):
        # Find the parent <span> element that contains the language code
        span = sup.find_parent("span")
        if not span:
            continue

        # Extract the direct text of the <span> (ignoring child tags like <sup>)
        direct_text = span.find(string=True, recursive=False)
        code = (direct_text or "").strip().replace("\xa0", "")

        # Add the code to the result list if not empty
        if code:
            codes.append(code)

    # Return the list of codes if found, otherwise return an empty string
    return codes if codes else ""

def main() -> None:
    """Read the fixed CSV `curia_log_en.csv`, extract `EurLex_Link` values and run
    `extract_language_codes` once per distinct CASEID. The result is applied to all
    rows with the same CASEID. Results are saved to `curia_log_en_with_country_codes.csv`.
    """
    df = pd.read_csv(CSV_INPUT, sep=";", dtype=str)
    df_len = len(df)
    df_cases = df[COL_ID].nunique()
    print(f"Loaded CSV '{CSV_INPUT}' with {df_len} rows and {df_cases} distinct cases.")

    if COL_EURLEX not in df.columns:
        print(f"Column '{COL_EURLEX}' not found in CSV. Available columns: {list(df.columns)}")
        return
    print()

    # Build a mapping: CaseID -> extracted language codes (computed once per CaseID)
    case_map = {}
    processed = 0   # number of distinct cases for which we tried a request
    found = 0       # number of distinct cases with codes found

    # iterate per distinct CaseID
    for i, (caseid, group) in enumerate(df.groupby(COL_ID), start=1):
        print(f"[{i} / {df_cases}] Processing CaseID: {caseid}")
        # pick first non-empty/valid EurLex_Link in the group (if any)
        urls = group[COL_EURLEX].dropna().astype(str).str.strip()
        urls = urls[urls != ""]
        if urls.empty:
            case_map[caseid] = ""
            print(f"Case {caseid}: no URL available.")
            continue

        url = urls.iloc[0]
        processed += 1
        codes = extract_language_codes(url)
        if isinstance(codes, list) and codes:
            # join the found codes into a single string
            # case_map[caseid] = ";".join(codes) # more than one code per case is possible
            # but we pick only the first one for simplicity
            case_map[caseid] = codes[0]
            found += 1
            print(f"Case {caseid}: found codes {codes}.")
        else:
            case_map[caseid] = ""
            print(f"Case {caseid}: NO found codes.")
        print()

    # Apply the mapping to all rows (same result for all rows with the same CaseID)
    df["EurLex_Country"] = df[COL_ID].map(case_map)

    print(f"Distinct cases: {len(case_map)}")
    print(f"Cases with links processed: {processed}")
    print(f"Cases with country codes found: {found}")

    out_path = CSV_INPUT.replace(".csv", "") + "_countries_.csv"
    try:
        df.to_csv(out_path, sep=CSV_SEP, index=False)
        print(f"Augmented CSV saved to: {out_path}")
    except Exception as e:
        print(f"Failed to save augmented CSV: {e}")


if __name__ == "__main__":
    print()
    print("*** PROGRAM START ***")
    time_start = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"Start time: {time_start}")

    print()
    main()
    print()

    time_end = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"End time: {time_end}")
    print("*** PROGRAM END ***")
    print()