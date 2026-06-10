import json
import re
import requests
from bs4 import BeautifulSoup

URL = "https://site.infobric.com/Site/Panels/Reports/Parts/ReportsMainContent.aspx?id=97fc427b-8552-4106-960e-5964274539f0&title=Staff+List+Byggherreforskriften"



SITE_ID = "0ca36b1c-e963-475d-966b-f75d1bcab837"
FROM_DATE = "2026-05-18"
TO_DATE = "2026-05-25"

headers = {
    "Cookie": r"""ASP.NET_SessionId=md2or0wdmd0jbodt44wke1af; MIGR=Y; _gid=GA1.2.1993697008.1780573211; .ASPXAUTH=E3DDC56E40256B01AB29563AF69CD9D69AEB268C55B3FDFF7886C849FBB13E1CDEE78E24F5FE98CFC72B5801BE406556358DF3923CA25D8DF6822A35E7E07694F7748EAA93243FEEA0BF2A03CCE79C000C63E60838EB802352AE7384A6557B60F4F3189C1E38A7F43CD518678DBCFB1B34580C9A1174A59192DD8DA6F9C8936D; intercom-id-vh218ftc=643e561b-4a73-4ca0-ba10-9f38895eafe3; intercom-session-vh218ftc=; intercom-device-id-vh218ftc=af57fbc6-3222-44d4-bc8b-7acb90b95e24; JU3W=0; AA4B=1; U7ZBA528652C9F59=1; U7ZBC51D652C9F59=1; OV4A=0; U7ZBEAE6652C9F59=1; U7ZBED12652C9F59=1; U7ZB741A652C9F59=1; U7ZB97FC652C9F59=1; U7ZB2635652C9F59=1""",  
    "User-Agent": "Mozilla/5.0",
    "Referer": URL,
    "Origin": "https://site.infobric.com",
    "X-Requested-With": "XMLHttpRequest",
    "X-MicrosoftAjax": "Delta=true",
    "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
}

session = requests.Session()

# 1) First open the report page
get_response = session.get(URL, headers=headers, timeout=60)
print("GET Status:", get_response.status_code)

with open("01_initial_report_page.html", "w", encoding="utf-8") as f:
    f.write(get_response.text)

soup = BeautifulSoup(get_response.text, "html.parser")


def get_input_value(name):
    field = soup.find("input", {"name": name})
    return field.get("value", "") if field else ""


viewstate = get_input_value("__VIEWSTATE")
eventvalidation = get_input_value("__EVENTVALIDATION")
viewstategenerator = get_input_value("__VIEWSTATEGENERATOR")

print("__VIEWSTATE found:", bool(viewstate))
print("__EVENTVALIDATION found:", bool(eventvalidation))
print("__VIEWSTATEGENERATOR found:", bool(viewstategenerator))

criteria = {
    "SiteID": SITE_ID,
    "SiteName": None,
    "FromDateAsString": FROM_DATE,
    "ToDateAsString": TO_DATE,
    "CompanySearchString": None,
    "SiteWorkGroupName": "",
    "EmployeeSearchString": None,
    "HmsCardNumberSearchString": None,
    "ShowOnlyPresent": True,
    "IsTimeTrackingReport": False,
}

payload = {
    "ctl00$RadScScriptMng": "ctl00$ctl00$MC$reportMain$ctrlEmployeePresence$gridPresenceReportPanel|ctl00$MC$reportMain$ctrlEmployeePresence$gridPresenceReport",

    "ctl00$MC$hiddenReportID": "",
    "ctl00$MC$hiddenCaption": "",

    "ctl00$MC$reportMain$ctrlEmployeePresence$hiddenCriterias": json.dumps(criteria),

    "ctl00$MC$reportMain$ctrlEmployeePresence$dtpFrom": FROM_DATE,
    "ctl00$MC$reportMain$ctrlEmployeePresence$dtpFrom$dateInput": "18/05/2026",

    "ctl00$MC$reportMain$ctrlEmployeePresence$dtpTo": TO_DATE,
    "ctl00$MC$reportMain$ctrlEmployeePresence$dtpTo$dateInput": "25/05/2026",

    "ctl00$MC$reportMain$ctrlEmployeePresence$txtCompanyName": "",
    "ctl00$MC$reportMain$ctrlEmployeePresence$txtHmsCardNumber": "",
    "ctl00$MC$reportMain$ctrlEmployeePresence$txtName": "",
    "ctl00$MC$reportMain$ctrlEmployeePresence$cbShowOnlyPresent": "on",

    "ctl00$MC$reportMain$ctrlEmployeePresence$gridPresenceReport$ctl00$ctl03$ctl01$ctl00$cbPageSize": "200",
    "ctl00$MC$reportMain$ctrlEmployeePresence$gridPresenceReport$ctl00$ctl03$ctl01$ctl00$rntbCurrentPage": "1",

    "__EVENTTARGET": "ctl00$MC$reportMain$ctrlEmployeePresence$gridPresenceReport",
    "__EVENTARGUMENT": "FireCommand:ctl00$MC$reportMain$ctrlEmployeePresence$gridPresenceReport$ctl00;PageSize;200",

    "__VIEWSTATE": viewstate,
    "__EVENTVALIDATION": eventvalidation,
}

if viewstategenerator:
    payload["__VIEWSTATEGENERATOR"] = viewstategenerator

# 2) Request the grid/report content
post_response = session.post(URL, headers=headers, data=payload, timeout=60)

print("POST Status:", post_response.status_code)

with open("02_report_response.html", "w", encoding="utf-8") as f:
    f.write(post_response.text)

text = post_response.text

print("Response length:", len(text))
print("Contains table rows:", "<tr" in text.lower())
print("Contains LAND:", "LAND" in text)
print("Contains HMS:", "hms" in text.lower())

# 3) Parse possible HTML table rows
clean_text = text.replace("\\u003c", "<").replace("\\u003e", ">").replace("\\r", "").replace("\\n", "")

soup2 = BeautifulSoup(clean_text, "html.parser")

rows = []

for tr in soup2.find_all("tr"):
    cells = [c.get_text(" ", strip=True) for c in tr.find_all(["td", "th"])]
    cells = [c for c in cells if c]

    if len(cells) >= 3:
        rows.append(cells)

print("Rows found:", len(rows))

for row in rows[:20]:
    print(row)

# 4) Save parsed rows to CSV
if rows:
    import csv

    with open("03_parsed_infobric_rows.csv", "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        writer.writerows(rows)

    print("Saved: 03_parsed_infobric_rows.csv")
else:
    print("No rows parsed yet. Open 02_report_response.html and check if the data is inside.")
    
print("\nHEADERS")
print(post_response.headers)

print("\nCONTENT ENCODING")
print(post_response.headers.get("Content-Encoding"))

print("\nCONTENT TYPE")
print(post_response.headers.get("Content-Type"))

print("\nRAW CONTENT")
print(post_response.content[:500])

with open("02_report_response.bin", "wb") as f:
    f.write(post_response.content)
    
print(repr(post_response.text))