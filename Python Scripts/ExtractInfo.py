"""
This file holds functionality to collect faculty information from their RPI directory pages.
"""

from faculty import Faculty #custom class definition import
from bs4 import BeautifulSoup
import requests
from urllib.parse import urljoin, urlparse, urldefrag
from pathlib import Path

TEST_URL = "https://faculty.rpi.edu/ali-tajer"
PROJECT_ROOT = Path(__file__).resolve().parent.parent
REQUEST_HTML = PROJECT_ROOT / "Testing" / "test_extract.html"

def get_string(soup, selector):
    """
    @brief: extracts the string desired from the full html page

    @param: soup: page to search
    @param: selector: tag to look for 
    @returns: string when found and None when not found
    """
    s = soup.select_one(selector)
    return s.get_text(strip=True) if s else None

def collect_page(url):
    """
    @brief: This function collects the html of the faculty page for processing

    @param: url: link to the page to request
    @returns: the html of the page
    """
    try:
        page = requests.get(url)
        soup = BeautifulSoup(page.text, "html.parser")
    except Exception as e:
        print(f"Error requesting url: {e}")
        exit

    with open(REQUEST_HTML, "w", encoding="utf-8") as f:
        f.write(soup.prettify())

    return soup

def parse_research(soup):
    """
    @brief: goes through page and collects all research areas and affiliated research
        centers.
    
    @param: soup: page to parse
    @returns: dict containing research areas and centers
    """
    window = soup.select_one("#v-pills-research")
    if window is None:
        return {} # no research information displayed

    ret = {}

    # other focus areas extractions
    for f in window.select(".field"):
        label = f.select_one(".field__label")
        item = f.select_one(".field__item")
        if label and item:
            items = []
            for i in item.select("li"):
                items.append(i.get_text(strip=True))
            if not items:
                for s in item.get_text().split(","):
                    if s.strip():
                        items.append(s.strip())
            ret["Research Areas"] = items

    # extracting the affiliated research centers
    for l in window.select("div.fw-bold"):
        ul = l.find_next_sibling("ul")
        if ul:
            research_centers = []
            for i in ul.select("li"):
                research_centers.append(i.get_text(strip=True))

            ret["Research Centers"] = research_centers

    return ret

def parse_page(url):
    """
    @brief: orchestrates the extraction of key information from each faculty page
    @param: url: url for the page to process
    """
    soup = collect_page(url)

    #extracting the name
    name = get_string(soup, "h1.page-title span")
    firstname = name.split()[0]
    lastname = name.split()[1]

    #main department
    dept = get_string(soup, ".field--name-field-primary-department a")

    # email
    email = get_string(soup, ".field--name-field-email")

    # personal website
    website = get_string(soup, ".field--name-field-website a")

    # bio
    bio = get_string(soup, ".field--name-field-bio")

    # title
    title = get_string(soup, ".field--name-field-alternate-title")

    # extract research areas + centers
    research_tags = parse_research(soup)

    office = get_string(soup, ".field--name-field-location")

    phone_number = get_string(soup, ".field--name-field-phone-number")

    # Print Debugging Code (temp)
    print("First Name:", firstname)
    print("Last Name:", lastname)
    print("Email:", email)
    print("Phone Number:", phone_number)
    print("Office:", office)
    print("Website:", website)
    print("Bio:", bio)
    print("Title:", title)
    print("Research Areas:")
    for ele in research_tags["Research Areas"]:
        print("\t"+ele)
    print("Affiliated Research Areas:")
    for ele in research_tags["Research Areas"]:
        print("\t"+ele)
    


if __name__ == "__main__":
    parse_page(TEST_URL)