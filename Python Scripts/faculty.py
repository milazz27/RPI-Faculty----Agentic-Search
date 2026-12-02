"""
This file contains a class definition and methods that can be used during the scraping process to keep track of information
by faculty member.
"""

class Faculty:
    faculty_directory_page_url = None
    email = None
    personal_website = None
    phone_number = None
    office = None
    linkedIn_url = None
    youtube_url = None
    instagram_url = None
    bio = None
    research_summary = None
    primary_research_focus_areas = None
    other_focus_areas = None
    primary_department = None

    core_department = None
    research_areas = None
    research_centers = None
    title = None
    affiliated_departments_links = None

    def __init__(self, first_name, last_name, page_url):
        self.first_name = first_name
        self.last_name = last_name
        self.faculty_directory_page_url = page_url
        self.research_areas = []
        self.research_centers = []
        self.affiliated_departments_links = []

    def debug(self):
        print("\n" + "=" * 50)
        print(f"FACULTY OBJECT: {self.first_name} {self.last_name}")
        print("=" * 50)

        for attribute, value in vars(self).items():
            print(f"{attribute:30} : {value}")

        print("=" * 50 + "\n")

    