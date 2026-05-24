from flask import Flask, jsonify
import requests
from bs4 import BeautifulSoup
import re

app = Flask(__name__)

# ==========================================
# SUBJECT SHORT NAME
# ==========================================

def short_name(subject):

    ignore = {
        "AND",
        "OF",
        "THE",
        "FOR",
        "TO",
        "WITH",
        "IN"
    }

    words = subject.upper().split()

    result = ""

    for w in words:

        w = re.sub(r'[^A-Z]', '', w)

        if w and w not in ignore:
            result += w[0]

    return result


# ==========================================
# COMMON SCRAPER FUNCTION
# ==========================================

def scrape_result(seat_no):

    url = f"https://ums.cvmu.ac.in/GenerateResultHTML/4808/{seat_no}.html"

    headers = {
        "User-Agent": "Mozilla/5.0"
    }

    response = requests.get(
        url,
        headers=headers,
        timeout=20
    )

    if response.status_code != 200:
        return None

    soup = BeautifulSoup(
        response.text,
        "html.parser"
    )

    rows = soup.find_all("tr")

    details = {}

    for row in rows:

        cols = row.find_all("td")

        if len(cols) == 2:

            key = cols[0].get_text(
                " ",
                strip=True
            )

            value = cols[1].get_text(
                " ",
                strip=True
            )

            details[key] = value

    # ==========================================
    # CHECK GCET
    # ==========================================

    if "GCET" not in details.get(
        "College Name:",
        ""
    ):
        return None

    # ==========================================
    # PERFORMANCE
    # ==========================================

    performance = []

    table = soup.find(
        "table",
        {"id": "mytbl"}
    )

    if table:

        subject_rows = table.find_all("tr")[1:]

        for row in subject_rows:

            cols = row.find_all("td")

            if len(cols) >= 4:

                subject = cols[1].get_text(
                    " ",
                    strip=True
                )

                gp = cols[3].get_text(
                    " ",
                    strip=True
                )

                performance.append({
                    "subject": short_name(subject),
                    "gp": gp
                })

    # ==========================================
    # PAGE TEXT
    # ==========================================

    page_text = soup.get_text(
        " ",
        strip=True
    )

    sgpa = re.search(
        r"SGPA\s*:\s*([\d.]+)",
        page_text
    )

    cgpa = re.search(
        r"CGPA\s*:\s*([\d.]+)",
        page_text
    )

    result = re.search(
        r"Result\s*:\s*([A-Z]+)",
        page_text
    )

    data = {
        "seat_no": seat_no,
        "name": details.get(
            "Student Name:",
            ""
        ),
        "enrollment": details.get(
            "Enrolment / PG Registration No:",
            ""
        ),
        "sgpa": sgpa.group(1) if sgpa else "",
        "cgpa": cgpa.group(1) if cgpa else "",
        "result": result.group(1) if result else "",
        "performance": performance
    }

    return data


# ==========================================
# HOME ROUTE
# ==========================================

@app.route('/')

def home():

    return "GCET Result API Running"


# ==========================================
# SINGLE RESULT API
# ==========================================

@app.route('/result/<seat_no>')

def get_result(seat_no):

    data = scrape_result(seat_no)

    if not data:

        return jsonify({
            "error": "Result not found"
        })

    return jsonify(data)


# ==========================================
# ALL RESULTS API
# ==========================================

@app.route('/all-results')

def all_results():

    all_students = []

    fail_count = 0

    seat_no = 1

    prefix = "5204"

    while True:

        current_seat = f"{prefix}{seat_no:03d}"

        print(f"Checking {current_seat}")

        try:

            data = scrape_result(current_seat)

            if not data:

                fail_count += 1

                if fail_count >= 5:
                    break

                seat_no += 1
                continue

            fail_count = 0

            all_students.append(data)

            print(f"Saved {current_seat}")

        except Exception as e:

            print(e)

        seat_no += 1

    return jsonify(all_students)


# ==========================================
# RUN
# ==========================================

if __name__ == "__main__":

    app.run(debug=True)
