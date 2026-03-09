# InfoCuria Scraper

Project goal: download and prepare data from InfoCuria (Court of Justice of the European Union) for later analysis.

Website: [https://infocuria.curia.europa.eu/tabs/tout?lang=EN](https://infocuria.curia.europa.eu/tabs/tout?lang=EN)

Advanced search (used in the script): [https://juris.curia.europa.eu/juris/recherche.jsf?language=en](https://juris.curia.europa.eu/juris/recherche.jsf?language=en) 

## Script

- `01_dataset_downloader.py`: downloads InfoCuria listing pages, extracts the main case fields, and saves the results to a CSV file.

- `02_eurlex_country.py`: reads the CSV from the previous step, visits Eur-Lex links, and adds the country code (`EurLex_Country`).

- `03_dataset_analyser.ipynb`: cleans and reorders the dataset, then generates the final `curia_log_en.csv` file for analysis.

- `utils.py`: contains reusable utility functions (for example, directory creation and `.gitkeep` handling).

---

For support and contact, please email `roberto.nai@unito.it`.
