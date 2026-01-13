import requests
import pandas as pd
import logging
from typing import Optional

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

API_URL = "https://api.slingacademy.com/v1/sample-data/files/employees.json"

def fetch_employee_data(url: str = API_URL, retries: int = 3) -> Optional[list]:
    for attempt in range(1, retries + 1):
        try:
            response = requests.get(url, timeout=10)
            if response.status_code == 200:
                data = response.json()
                if isinstance(data, list):
                    return data
                elif isinstance(data, dict) and "employees" in data:
                    return data["employees"]
                else:
                    logger.error("Unexpected JSON structure")
                    return None
            else:
                logger.error(f"HTTP {response.status_code}: {response.text}")
        except Exception as e:
            logger.warning(f"Attempt {attempt} failed: {e}")

    logger.error("All retries failed")
    return None

def transform_data(raw_data: list) -> pd.DataFrame:
    if not raw_data:
        return pd.DataFrame()

    df = pd.DataFrame(raw_data)

    # 3.1 Full Name
    df["full_name"] = df["first_name"] + " " + df["last_name"]

    # 3.2 Designation
    def get_designation(years):
        if pd.isna(years):
            return "Unknown"
        years = int(years)
        if years < 3:
            return "System Engineer"
        elif 3 <= years <= 5:
            return "Data Engineer"
        elif 5 < years <= 10:
            return "Senior Data Engineer"
        else:
            return "Lead"
    df["designation"] = df["years_of_experience"].apply(get_designation)

    # 3.3 Phone → Clean digits only, 'x' → pd.NA, then Int64
    df["phone_clean"] = df["phone"].astype(str).str.replace(r'\D+', '', regex=True)  # Remove non-digits
    # If original had 'x' → invalid
    has_x = df["phone"].astype(str).str.contains('x', case=False, na=False)
    df.loc[has_x, "phone_clean"] = pd.NA
    # Handle empty/None
    df["phone_clean"] = df["phone_clean"].replace('', pd.NA)
    df["phone"] = pd.to_numeric(df["phone_clean"], errors='coerce').astype('Int64')

    # 3.4 Hire Date → Always include, format if exists
    if "hire_date" in df.columns:
        df["hire_date"] = pd.to_datetime(df["hire_date"], errors="coerce").dt.strftime("%Y-%m-%d")
    else:
        df["hire_date"] = pd.NA  # Preserve as NA

    # Final columns (hire_date included)
    columns = [
        "full_name", "email", "phone", "gender", "age",
        "job_title", "years_of_experience", "salary",
        "department", "designation", "hire_date"
    ]
    final_df = df[columns].copy()

    # 3.5 Enforce EXACT data types from spec
    final_df = final_df.astype({
        "full_name": "string",
        "email": "string",
        "phone": "Int64",           # Now correctly Int64 with pd.NA for invalid
        "gender": "string",
        "age": "Int64",
        "job_title": "string",
        "years_of_experience": "Int64",
        "salary": "Int64",
        "department": "string",
        "designation": "string",
        "hire_date": "string"       # String with formatted date or NA
    })

    return final_df

def run_pipeline() -> pd.DataFrame:
    raw = fetch_employee_data()
    cleaned = transform_data(raw)
    if not cleaned.empty:
        cleaned.to_csv("employees_cleaned.csv", index=False)
        logger.info("Saved to employees_cleaned.csv")
    return cleaned
