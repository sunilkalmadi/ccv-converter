"""Small, editable settings shared by the PDF and DOCX outputs.

Edit this file for labels, numbering prefixes and which supervision fields
are shown. Page layout lives in cv_tmpl.html (PDF) and render_docx.py (DOCX).
"""

# --- Publications -----------------------------------------------------------
# Categories listed here are numbered in reverse: with N entries, the first
# displayed entry is PREFIX N and the last is PREFIX 1. Display order is the
# XML order (newest first). Categories not listed are numbered 1., 2., 3., ...
PUBLICATION_PREFIXES = {
    "Journal Articles": "J",
    "Conference Publications": "C",
    "Book Chapters": "BC",
    "Magazine Entries": "M",
    "Reports": "R",
}

# Publication categories shown, in this order (same order as the upstream CV).
PUBLICATION_ORDER = [
    "Journal Articles",
    "Book Chapters",
    "Encyclopedia Entries",
    "Magazine Entries",
    "Reports",
    "Conference Publications",
]

# --- Student/Postdoctoral Supervision -----------------------------------------
# Group headings come from the XML field below, shown as "<value> [n=<count>]".
SUPERVISION_GROUP_FIELD = "Degree Type or Postdoctoral Status"
SUPERVISION_GROUP_MISSING = "Level Not Specified"

# Groups listed here are shown first, in this order (matching ignores case and
# straight vs curly apostrophes). Any other group found in the XML (Diploma,
# Research Associate, ...) follows in the order it first appears.
SUPERVISION_GROUP_ORDER = [
    "Bachelor's",
    "Master's Thesis",
    "Master's non-Thesis",
    "Doctorate",
    "Post-doctorate",
    "Intern",
]

# Optional extra lines under each student's name. Blank fields are skipped.
SUPERVISION_TITLE_FIELD = "Thesis/Project Title"      # 2nd line, indented
SUPERVISION_POSITION_FIELD = "Present Position"       # 3rd line, indented
SUPERVISION_ORG_FIELD = "Present Organization"        # appended to 3rd line
SUPERVISION_SHOW_ORGANIZATION = True
SUPERVISION_POSITION_MARKER = ">> "

# --- Research funding ----------------------------------------------------------
# Grants are grouped by the CCV "Funding Status" field, in this order, with these headings.
FUNDING_STATUS_ORDER = ["Awarded", "Under Review", "Completed", "Declined", "Withdrawn"]
FUNDING_STATUS_TITLES = {"Awarded": "Awarded (active)"}

# --- Other -------------------------------------------------------------------
# Employment records with these position titles are left out (upstream rule).
EMPLOYMENT_HIDE_TITLES = ["Consultant"]

# =============================================================================
# "Reviewer" style (python xml2html_cv.py --style reviewer). Content rules are in
# style_reviewer.py; layout in cv_tmpl_reviewer.html (PDF) and render_docx.py (Word).
# =============================================================================

# Funding roles counted as "principal" (everything else is listed as co-investigator etc.).
REVIEWER_PI_ROLES = ["Principal Investigator", "Principal Applicant"]

# The CV owner's name is bolded in author lists. Forms such as "Alex Testman",
# "A. Testman" and "Testman A" are found automatically from the CCV name; add any
# other spellings here (regular expressions), e.g. [r"Testman, Alexander"].
REVIEWER_EXTRA_NAME_PATTERNS = []

# Legend printed above the publications.
REVIEWER_PUBLICATION_LEGEND = ("Bold: CV holder. (*): trainee co-author, as marked in the CCV. "
                               "Numbers (J214 … J1) match the full CV.")

# Long lists get small year dividers.
REVIEWER_YEAR_DIVIDERS = ["Journal Articles", "Conference Publications"]

# Publishing statuses shown as a tag after the citation (others, e.g. "Published", are not).
REVIEWER_STATUS_TAGS = ["Accepted", "In Press", "Submitted", "Revision Requested"]

# Count after every group heading, e.g. "Doctorate [n = 37]".
REVIEWER_COUNT_FORMAT = "[n = {n}]"

# Awards and Recognitions are grouped by the CCV "Recognition Type", in this order;
# any other type follows in the order it first appears.
REVIEWER_RECOGNITION_TYPE_ORDER = ["Honor", "Distinction", "Prize / Award"]

# Publication badges ("medals"), shown in the left margin beside the paper's number.
# To give a paper a badge, type the term (capitals ignored) into that paper's
# "Description of Contribution Role" field in the CCV. Other text in that field is ignored.
# Looks (colours) are set in cv_tmpl_reviewer.html (PDF) and render_docx.py (Word).
REVIEWER_BADGE_FIELD = "Description of Contribution Role"
REVIEWER_PUBLICATION_BADGES = [
    # (term typed in the CCV, badge text, look, meaning shown in the key)
    (">1000 citations", "1000+", "dark", "cited over 1,000 times"),
    (">500 citations", "500+", "mid", "cited over 500 times"),
    (">100 citations", "100+", "light", "cited over 100 times"),
    ("Best Paper", "★", "award", "best paper award"),
]

# Trainee notes: if a student's "Project Description" in the CCV contains one of these terms
# (capitals ignored), the term is shown after the student's name. Other text there is ignored.
REVIEWER_TRAINEE_NOTE_FIELD = "Project Description"
REVIEWER_TRAINEE_NOTES = ["Nominated for Best Thesis"]
# A "(*)" typed after a student's name means the same as this note (older convention);
# the "(*)" is removed from the name. Set to None to show names exactly as in the CCV.
REVIEWER_STAR_NAME_NOTE = "Nominated for Best Thesis"

# =============================================================================
# "Enriched" reviewer version (python xml2html_cv.py --style enriched): the reviewer style plus
# automatic trainee co-author marks and Google Scholar citation badges. Code: enrich.py.
# Writes <name>-reviewer-enriched.pdf/.docx and CSV reports to check every match.
# =============================================================================

# Legend above the publications in the enriched version (replaces REVIEWER_PUBLICATION_LEGEND).
ENRICHED_PUBLICATION_LEGEND = ("Bold: CV holder. *: trainee co-author (supervised student or "
                               "postdoc, matched automatically to the supervision list). "
                               "Numbers (J214 … J1) match the full CV.")

# Google Scholar citation counts -> badge (the terms of REVIEWER_PUBLICATION_BADGES above).
# A paper cited more than N times gets the term; the first that fits is used.
ENRICHED_CITATION_BADGES = [(1000, ">1000 citations"), (500, ">500 citations"),
                            (100, ">100 citations")]
# How alike a CCV title and a Scholar title must be (0-1) when they are not identical.
ENRICHED_TITLE_SIMILARITY = 0.9
# ... or at least this alike, when the year is within 1 and they share a co-author.
ENRICHED_TITLE_SIMILARITY_LOW = 0.8

# Surnames shared by many people: an "initial + surname" match (e.g. "B Smith") with one of
# these is only listed for review, never marked. A full-name match is still marked.
ENRICHED_COMMON_SURNAMES = [
    "Wang", "Li", "Zhang", "Liu", "Chen", "Yang", "Huang", "Zhao", "Wu", "Zhou", "Xu", "Sun",
    "Ma", "Zhu", "Hu", "Guo", "He", "Lin", "Gao", "Luo", "Liang", "Song", "Tang", "Han", "Feng",
    "Kim", "Lee", "Park", "Choi", "Nguyen", "Tran", "Singh", "Kumar", "Shah", "Patel", "Khan",
    "Ali", "Ahmed", "Hassan", "Smith", "Brown", "Jones", "Johnson", "Williams", "Miller",
    "Davis", "Wilson", "Taylor", "Anderson", "Thomas", "Martin", "Lu", "Qi", "Yu", "Xie",
]
