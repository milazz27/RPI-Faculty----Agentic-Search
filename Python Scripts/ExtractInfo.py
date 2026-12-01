
"""
This file holds functionality to collect faculty information
from their RPI directory pages.
"""

from faculty import Faculty
from bs4 import BeautifulSoup
import requests

from urllib.parse import urlparse
from pathlib import Path


TEST_URL = "https://faculty.rpi.edu/lydia-manikonda"

PROJECT_ROOT = Path(__file__).resolve().parent.parent
REQUEST_HTML = PROJECT_ROOT / "Testing" / "test_extract.html"

# Request settings
REQUEST_TIMEOUT = 15
SAVE_HTML = False


def get_string(soup, selector):
    """
    @brief: Extracts the desired string from the full HTML page.

    @param soup: Page to search.
    @param selector: CSS selector to look for.
    @returns: String when found, otherwise None.
    """
    try:
        s = soup.select_one(selector)
        return s.get_text(strip=True) if s else None

    except Exception as e:
        print(f"Error extracting selector '{selector}': {e}")
        return None


def collect_page(url):
    """
    @brief: Collects the HTML of a faculty page for processing.

    @param url: Link to the page to request.
    @returns: BeautifulSoup object, or None if unsuccessful.
    """
    try:
        page = requests.get(url, timeout=REQUEST_TIMEOUT)
        page.raise_for_status()

        soup = BeautifulSoup(page.text, "html.parser")

        # Optional: save HTML for debugging
        if SAVE_HTML:
            try:
                REQUEST_HTML.parent.mkdir(parents=True, exist_ok=True)

                with open(REQUEST_HTML, "w", encoding="utf-8") as f:
                    f.write(soup.prettify())

            except OSError as e:
                print(f"Warning: Could not save HTML: {e}")

        return soup

    except requests.exceptions.Timeout:
        print(f"Request timed out: {url}")

    except requests.exceptions.HTTPError as e:
        print(f"HTTP error requesting {url}: {e}")

    except requests.exceptions.RequestException as e:
        print(f"Error requesting URL {url}: {e}")

    return None


def parse_research(soup):
    """
    @brief: Extracts research areas and affiliated research centers.

    @param soup: BeautifulSoup object to parse.
    @returns: Dictionary containing research areas and centers.
    """
    ret = {
        "Research Areas": [],
        "Research Centers": []
    }

    window = soup.select_one("#v-pills-research")

    if window is None:
        return ret

    # Extract research areas
    for f in window.select(".field"):
        label = f.select_one(".field__label")
        item = f.select_one(".field__item")

        if not label or not item:
            continue

        # Only collect fields specifically labeled research areas
        if "research area" not in label.get_text(strip=True).lower():
            continue

        items = [
            i.get_text(strip=True)
            for i in item.select("li")
            if i.get_text(strip=True)
        ]

        # Handle comma-separated values when no list exists
        if not items:
            items = [
                s.strip()
                for s in item.get_text().split(",")
                if s.strip()
            ]

        ret["Research Areas"].extend(items)

    # Extract affiliated research centers
    for l in window.select("div.fw-bold"):
        ul = l.find_next_sibling("ul")

        if ul:
            for i in ul.select("li"):
                center = i.get_text(strip=True)

                if center:
                    ret["Research Centers"].append(center)

    return ret


def parse_page(url):
    """
    @brief: Orchestrates the extraction of key information from each faculty page.

    @param url: URL for the page to process.
    @returns: Faculty object, or None if processing fails.
    """

    # Validate URL before making a request
    parsed_url = urlparse(url)

    if parsed_url.scheme not in ("http", "https") or parsed_url.netloc != "faculty.rpi.edu":
        print(f"Invalid faculty URL: {url}")
        return None

    soup = collect_page(url)

    if soup is None:
        return None

    try:
        # Extract name
        name = get_string(soup, "h1.page-title span")

        if not name:
            print(f"Could not find faculty name: {url}")
            return None

        name_parts = name.split(maxsplit=1)

        if len(name_parts) < 2:
            print(f"Unexpected faculty name format: {name}")
            return None

        firstname = name_parts[0]
        lastname = name_parts[1]

        # Initialize faculty object
        faculty_obj = Faculty(firstname, lastname, url)

        # Main department
        faculty_obj.core_department = get_string(
            soup, ".field--name-field-primary-department a"
        )

        # Email
        faculty_obj.email = get_string(
            soup, ".field--name-field-email"
        )

        # Personal website
        faculty_obj.personal_website = get_string(
            soup, ".field--name-field-website a"
        )

        # Bio
        faculty_obj.bio = get_string(
            soup, ".field--name-field-bio"
        )

        # Research Summary
        faculty_obj.research_summary = get_string(
            soup, ".field--name-field-research-summary"
        )

        faculty_obj.primary_research_focus_areas = get_string(
            soup, ".field--name-field-primary-research-focus"
        )

        faculty_obj.other_focus_areas = get_string(
            soup, ".field--name-field-focus-area"
        )

        # Primary Department
        faculty_obj.primary_department = get_string(
            soup, ".field--name-field-primary-department"
        )

        # Title
        faculty_obj.title = get_string(
            soup, ".field--name-field-alternate-title"
        )

        # Research areas and centers
        research_tags = parse_research(soup)

        faculty_obj.research_areas.extend(
            research_tags.get("Research Areas", [])
        )

        faculty_obj.research_centers.extend(
            research_tags.get("Research Centers", [])
        )

        # Office
        faculty_obj.office = get_string(
            soup, ".field--name-field-location"
        )

        # Phone number
        faculty_obj.phone_number = get_string(
            soup, ".field--name-field-phone-number"
        )

        return faculty_obj

    except Exception as e:
        print(f"Error processing faculty page {url}: {e}")
        return None


if __name__ == "__main__":
    faculty = parse_page(TEST_URL)

    if faculty:
        print("Faculty extraction successful!")
    else:
        print("Faculty extraction failed.")
