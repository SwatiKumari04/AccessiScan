import re
import requests
from bs4 import BeautifulSoup
import textstat

def fetch_page(url):
    try:
        headers = {"User-Agent": "Mozilla/5.0"}
        r = requests.get(url, timeout=8, headers=headers)
        if r.status_code != 200:
            return None, "Could not load page (status " + str(r.status_code) + ")"
        return r.text, None
    except requests.exceptions.Timeout:
        return None, "Page took too long to load"
    except Exception as e:
        return None, str(e)

def run_checks(html):
    soup = BeautifulSoup(html, "html.parser")
    issues = []

    # check all images for alt text
    for img in soup.find_all("img"):
        src = img.get("src", "unknown")
        if not img.get("alt"):
            issues.append({
                "severity": "Critical",
                "wcag": "1.1.1",
                "title": "Image missing alt text",
                "desc": f'{src} has no alt attribute',
                "fix": 'Add alt="description" to this image'
            })
        elif img.get("alt").strip().lower() in ["image", "photo", "picture"]:
            issues.append({
                "severity": "Major",
                "wcag": "1.1.1",
                "title": "Alt text is too generic",
                "desc": f'alt says "{img.get("alt")}" which is not helpful',
                "fix": "Write what the image actually shows"
            })

    # check if html tag has lang
    html_tag = soup.find("html")
    if html_tag and not html_tag.get("lang"):
        issues.append({
            "severity": "Critical",
            "wcag": "3.1.1",
            "title": "No language set on page",
            "desc": "html tag doesnt have lang attribute",
            "fix": 'Add lang="en" to your html tag'
        })

    # check heading order (h1 should come before h2 etc)
    headings = soup.find_all(re.compile(r"^h[1-6]$"))
    prev = 0
    for h in headings:
        level = int(h.name[1])
        if prev != 0 and level - prev > 1:
            issues.append({
                "severity": "Major",
                "wcag": "1.3.1",
                "title": f"Heading jumps from h{prev} to h{level}",
                "desc": "Screen readers use headings to navigate",
                "fix": f"Use h{prev+1} instead"
            })
        prev = level

    # check form inputs have labels
    for inp in soup.find_all(["input", "select", "textarea"]):
        if inp.get("type") in ["hidden", "submit", "button"]:
            continue
        name = inp.get("name", "unknown")
        has_label = False
        if inp.get("id"):
            has_label = soup.find("label", {"for": inp.get("id")}) is not None
        if not has_label:
            issues.append({
                "severity": "Critical",
                "wcag": "4.1.2",
                "title": f"No label for '{name}' input",
                "desc": "Screen reader users wont know what this field is",
                "fix": "Add a <label> for this input"
            })

    # check links have text
    for a in soup.find_all("a"):
        text = a.get_text(strip=True)
        if not text and not a.find("img"):
            issues.append({
                "severity": "Critical",
                "wcag": "2.4.4",
                "title": "Link has no text",
                "desc": f'Link to "{a.get("href", "")}" is empty',
                "fix": "Add text so users know where the link goes"
            })
        elif text.lower() in ["click here", "here", "read more"]:
            issues.append({
                "severity": "Minor",
                "wcag": "2.4.4",
                "title": "Link text is vague",
                "desc": f'"{text}" doesnt tell you where it goes',
                "fix": "Write something more descriptive"
            })

    # check tables have th headers
    for table in soup.find_all("table"):
        if not table.find("th"):
            issues.append({
                "severity": "Major",
                "wcag": "1.3.1",
                "title": "Table missing headers",
                "desc": "No <th> found in this table",
                "fix": "Use <th> for column headers instead of <td>"
            })

    # readability check using textstat
    page_text = soup.get_text(" ", strip=True)
    readability = None
    if len(page_text) > 100:
        flesch = textstat.flesch_reading_ease(page_text)
        grade = textstat.flesch_kincaid_grade(page_text)
        words = textstat.lexicon_count(page_text)

        if flesch >= 70:
            verdict = "Easy to read for most people"
        elif flesch >= 50:
            verdict = "Average difficulty"
        else:
            verdict = "Hard to read, try simpler words"

        readability = {
            "flesch_score": round(flesch, 1),
            "grade_level": round(grade, 1),
            "word_count": words,
            "verdict": verdict
        }

    # calculate overall score
    score = 100
    for i in issues:
        if i["severity"] == "Critical":
            score -= 15
        elif i["severity"] == "Major":
            score -= 8
        else:
            score -= 3
    if score < 0:
        score = 0

    # count issues by type
    crit = 0
    major = 0
    minor = 0
    for i in issues:
        if i["severity"] == "Critical": crit += 1
        elif i["severity"] == "Major": major += 1
        else: minor += 1

    return {
        "issues": issues,
        "readability": readability,
        "score": score,
        "summary": {
            "critical": crit,
            "major": major,
            "minor": minor,
            "total": len(issues)
        }
    }
