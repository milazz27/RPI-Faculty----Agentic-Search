"""
This file contains code related to the base functionality of the crawler at the base of the program.
It begins from a base URL and collects the department-specific links to crawl for faculty listing. From this point
it will visit each faculty page and invoke code to scrape the relevant information and continue onto the next.
"""

from bs4 import BeautifulSoup
import requests
from urllib.parse import urljoin, urlparse, urldefrag
from pathlib import Path
from tempfile import NamedTemporaryFile
from ExtractInfo import parse_page
import csv

# GLOBAL VARIABLES #
PROJECT_ROOT = Path(__file__).resolve().parent.parent
IGNORE_FILE = PROJECT_ROOT / "Data" / "base_links_to_ignore.txt"
FACULTY_IGNORE_FILE = PROJECT_ROOT / "Data" / "faculty_links_to_ignore.txt"
FACULTY_URLS = PROJECT_ROOT / "Data" / "faculty_urls.txt"
BASE_HTML = PROJECT_ROOT / "Data" / "base_html.html"
FACULTY_DATA = PROJECT_ROOT / "Data" / "faculty_scraped_data.csv"
FACULTY_DICTIONARY = dict() #key = faculty_profile url; value = Faculty object

def load_links_to_ignore(filepath):
    '''
    @brief: reads in banned links from a text file formatted as 1 link per line

    @param: filepath: the path to the file to read from
    '''
    banned_set = set()
    with open(filepath, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if(line == ""):
                continue
            banned_set.add(line)

    return list(banned_set)

def department_page_extract(page, url="https://faculty.rpi.edu/departments"):
    '''
    @brief: extracts outlinks from a scraped page.

    @param: url: base url to build off of
    @param: page: page that has already been scraped
    @return: list of outgoing links
    '''
    next_links = set()
    for a in page.find_all("a", href=True):
        href = a["href"].strip()
        if href.startswith(("mailto:", "tel:", "javascript:")):
            continue
        full_url = urljoin(url, href)
        full = urldefrag(full_url).url
        banned = load_links_to_ignore(IGNORE_FILE)
        if urlparse(full).scheme in ("http", "https"):
            if full not in banned:
                next_links.add(full)
    return next_links


def extract_faculty_pages(url, faculty_set):
    """
    @brief: Takes a department directory page and extracts faculty pages to extract information from

    @param: department url to process
    @param: faculty_links: set of faculty links to append to
    """
    try:
        page = requests.get(url)
        page.raise_for_status()
        soup = BeautifulSoup(page.text, "html.parser")
    except Exception as e:
        print("Error requesting department url: {e}")
        exit

    outlinks = []
    ignore = load_links_to_ignore(FACULTY_IGNORE_FILE)
    for a in soup.find_all("a", href=True):
        href = a["href"].strip()
        if href.startswith(("mailto:", "tel:", "javascript:")):
            continue
        full_url = urljoin(url, href)
        full = urldefrag(full_url).url
        parsed = urlparse(full)
        if parsed.scheme in ("http", "https"):
            # only want to save links in correct format for faculty
            if (parsed.netloc == "faculty.rpi.edu" and parsed.path.count("/") == 1 and parsed.path != "/" and not parsed.query):
                if full not in ignore:
                 faculty_set.add(full)
        
    

def init_crawl(url="https://faculty.rpi.edu/departments"):
    '''
    @brief: starts off crawling operations by defining a primary crawling space

    @param: url: base url for crawling, defaults to department page.
    @return: tuple of list of urls for the crawler to use, and list of visited urls
    '''

    # Initiate the crawl by grabbing base page
    try:
        page = requests.get(url)
        soup = BeautifulSoup(page.text, "html.parser")
    except Exception as e:
        print("Error requesting base url: {e}")
        exit #flag for unexpected termination of the function

    # Save result to output file:
    with open(BASE_HTML, "w", encoding="utf-8") as f:
        f.write(soup.prettify())

    print(f"Saved to {BASE_HTML}")
    return (department_page_extract(soup), set([url]))

def extraction_routine(faculty_set):
    """
    @brief: invokes the extraction function to take info from a faculty page and save it in a Faculty object

    @param: set of faculty urls
    @effects: adds entry to faculty dict indexed by the link
    """

    for f in faculty_set:
        # double check page has not already been extracted
        if f not in FACULTY_DICTIONARY.keys():
            obj = parse_page(f)
            if obj:
                print("Extacted Info For ==>", obj.first_name)
                FACULTY_DICTIONARY[f] = obj

def save_csv(faculty_dictionary):
    """
    @brief: Saves faculty dictionary contents into a CSV file.

    @param faculty_dictionary: Dictionary where keys are faculty URLs
                               and values are Faculty objects.
    @param filename: Output CSV file path.
    """

    if not faculty_dictionary:
        print("No faculty data to save.")
        return

    try:
        headers = ["faculty_profile_url"] + list(
            vars(next(iter(faculty_dictionary.values()))).keys()
        )

        with open(FACULTY_DATA, "w", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=headers)
            writer.writeheader()

            for url, faculty in faculty_dictionary.items():
                row = {
                    "faculty_profile_url": url,
                    **vars(faculty)
                }

                writer.writerow(row)

        print(f"Successfully saved {len(faculty_dictionary)} faculty members.")

    except (OSError, csv.Error) as e:
        print(f"Error saving CSV: {e}")


def save_faculty_urls(faculty_urls):
    if not faculty_urls:
        return

    try:
        cache = NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=FACULTY_URLS.parent, delete=False
        )
        temp_path = Path(cache.name)
        try:
            with cache:
                for url in sorted(faculty_urls):
                    cache.write(f"{url}\n")
            temp_path.replace(FACULTY_URLS)
        finally:
            temp_path.unlink(missing_ok=True)
    except OSError as error:
        print(f"Could not save faculty URLs to {FACULTY_URLS}: {error}")
    else:
        print(f"Saved {len(faculty_urls)} faculty URLs to {FACULTY_URLS}.")


def simple_crawl_routine(departments):
    """
    @brief: simple crawl routine that extracts info from the faculty dir pages

    @param: departments: department pages to collect faculty directory pages from
    """
    faculty_set = set()
    for u in departments:
        print("🫧 processing==>"+ u)
        extract_faculty_pages(u, faculty_set)

    print('='*100)
    print("collecting faculty links complete! 🔥")
    save_faculty_urls(faculty_set)
    extract_and_save(faculty_set)


def extract_and_save(faculty_urls):
    print("commencing faculty info extraction...")
    extraction_routine(faculty_urls)

    print("crawl + scrape complete! 👑🦄")
    print("writing data to csv file")
    save_csv(FACULTY_DICTIONARY)


def main():
    while True:
        mode = input("Choose a fresh or cached crawl [fresh/cached]: ").strip().lower()
        if mode in ("fresh", "cached"):
            break
        print("Enter 'fresh' or 'cached'.")

    if mode == "cached":
        try:
            with FACULTY_URLS.open(encoding="utf-8-sig") as cache:
                urls = (line.strip() for line in cache)
                faculty_urls = list(dict.fromkeys(url for url in urls if url))
        except FileNotFoundError:
            print("Data/faculty_urls.txt was not found. Starting a fresh crawl.")
        except (OSError, UnicodeError) as error:
            print(f"Could not read Data/faculty_urls.txt ({error}). Starting a fresh crawl.")
        else:
            if faculty_urls:
                print(f"Using {len(faculty_urls)} cached faculty URLs from Data/faculty_urls.txt.")
                extract_and_save(faculty_urls)
                return
            print("Data/faculty_urls.txt contains no URLs. Starting a fresh crawl.")

    departments, _ = init_crawl()
    simple_crawl_routine(departments)


if __name__ == "__main__":
    main()
