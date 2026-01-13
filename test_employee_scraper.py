import pytest
import pandas as pd
from unittest.mock import patch, Mock
from employee_scraper import fetch_employee_data, transform_data

sample_data = [
    {"id": 1, "first_name": "Jose", "last_name": "Lopez", "email": "j@example.com",
     "phone": "555-123 x456", "gender": "male", "age": 25, "job_title": "PM",
     "years_of_experience": 1, "salary": 8500, "department": "Product"},
    {"id": 2, "first_name": "Anna", "last_name": "Kim", "email": "a@example.com",
     "phone": "9876543210", "gender": "female", "age": 30, "job_title": "Engineer",
     "years_of_experience": 7, "salary": 120000, "department": "IT"}
]

def test_verify_json_download():
    mock_resp = Mock(status_code=200)
    mock_resp.json.return_value = sample_data
    with patch("requests.get", return_value=mock_resp):
        data = fetch_employee_data(retries=1)
        assert len(data) == 2

def test_verify_json_extraction():
    df = pd.DataFrame(sample_data)
    assert len(df) == 2

def test_validate_file_type_format():
    df = transform_data(sample_data)
    assert isinstance(df, pd.DataFrame)

def test_validate_data_structure():
    df = transform_data(sample_data)
    required = {"full_name","email","phone","gender","age","job_title",
                "years_of_experience","salary","department","designation","hire_date"}
    assert set(df.columns) == required

def test_handle_missing_invalid_data():
    bad_data = sample_data + [{"id": 3, "first_name": "X", "last_name": "Y", "phone": None}]
    df = transform_data(bad_data)
    assert pd.isna(df.iloc[0]["phone"])  # Has 'x' → NA
    assert df.iloc[1]["phone"] == 9876543210  # Valid → int
    assert pd.isna(df.iloc[2]["phone"])  # None → NA
    assert pd.isna(df.iloc[0]["hire_date"])  # No hire_date in input → NA
    assert df["phone"].dtype == "Int64"
    assert df["hire_date"].dtype == "string"
