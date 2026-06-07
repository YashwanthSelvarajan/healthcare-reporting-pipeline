"""
Unit Tests - Healthcare Reporting Pipeline
Tests RCM transformation logic, ADS layer rules, and data validation checks.
Run with: pytest tests/test_pipeline.py -v
"""

import pytest
import pandas as pd
from datetime import date


# ---------------------------------------------------------------------------
# Helpers — mirrors transformation logic from the pipeline
# ---------------------------------------------------------------------------

def deduplicate(df: pd.DataFrame) -> pd.DataFrame:
    return df.drop_duplicates(subset=["claim_id"])


def normalize(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["claim_amount"] = df["claim_amount"].clip(lower=0)
    df["department"] = df["department"].str.upper().str.strip()
    df["claim_status"] = df["claim_status"].str.upper().str.strip()
    df["payer_type"] = df["payer_type"].str.upper().str.strip()
    valid_statuses = {"SUBMITTED", "APPROVED", "DENIED", "PENDING", "PAID"}
    df = df[df["claim_status"].isin(valid_statuses)]
    return df


def add_kpi_columns(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()

    df["claim_outcome"] = df["claim_status"].map({
        "APPROVED": "Collected", "PAID": "Collected",
        "DENIED": "Denied", "PENDING": "Pending", "SUBMITTED": "Submitted"
    })

    df["billing_tier"] = pd.cut(
        df["claim_amount"],
        bins=[-1, 2999.99, 9999.99, float("inf")],
        labels=["Low", "Medium", "High"]
    )

    return df


def validate(df: pd.DataFrame) -> list:
    issues = []
    if df["claim_id"].isnull().any():
        issues.append("NULL claim_id values found.")
    if (df["claim_amount"] < 0).any():
        issues.append("Negative claim amounts found.")
    if df.duplicated(subset=["claim_id"]).any():
        issues.append("Duplicate claim IDs found.")
    return issues


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def clean_df():
    return pd.DataFrame({
        "claim_id":      ["CLM001", "CLM002", "CLM003"],
        "patient_id":    ["P001", "P002", "P003"],
        "department":    ["cardiology", "orthopedics", "neurology"],
        "claim_amount":  [1500.0, 5000.0, 12000.0],
        "claim_status":  ["approved", "denied", "paid"],
        "payer_type":    ["medicare", "medicaid", "private"],
        "service_date":  [date(2025, 1, 1)] * 3,
    })


@pytest.fixture
def dirty_df():
    return pd.DataFrame({
        "claim_id":      ["CLM001", "CLM001", None,     "CLM004"],
        "patient_id":    ["P001",   "P001",   "P003",   "P004"],
        "department":    [" cardiology ", "cardiology", "ORTHO", "neurology"],
        "claim_amount":  [1500.0, 1500.0, -200.0, 8000.0],
        "claim_status":  ["approved", "approved", "UNKNOWN", "pending"],
        "payer_type":    ["medicare", "medicare", "private", "medicaid"],
        "service_date":  [date(2025, 1, 1)] * 4,
    })


# ---------------------------------------------------------------------------
# Tests: Deduplication
# ---------------------------------------------------------------------------

class TestDeduplication:

    def test_removes_duplicate_claim_ids(self, dirty_df):
        result = deduplicate(dirty_df)
        assert result["claim_id"].duplicated().sum() == 0

    def test_clean_data_unchanged(self, clean_df):
        result = deduplicate(clean_df)
        assert len(result) == len(clean_df)


# ---------------------------------------------------------------------------
# Tests: Normalization
# ---------------------------------------------------------------------------

class TestNormalization:

    def test_negative_claim_amounts_clipped(self, dirty_df):
        result = normalize(dirty_df)
        assert (result["claim_amount"] >= 0).all()

    def test_invalid_status_removed(self, dirty_df):
        result = normalize(dirty_df)
        valid = {"SUBMITTED", "APPROVED", "DENIED", "PENDING", "PAID"}
        assert set(result["claim_status"].unique()).issubset(valid)

    def test_department_uppercased(self, dirty_df):
        result = normalize(dirty_df)
        assert result["department"].str.isupper().all()

    def test_department_stripped(self, dirty_df):
        result = normalize(dirty_df)
        assert not result["department"].str.startswith(" ").any()


# ---------------------------------------------------------------------------
# Tests: KPI Columns
# ---------------------------------------------------------------------------

class TestKPIColumns:

    def test_approved_maps_to_collected(self, clean_df):
        df = normalize(clean_df)
        result = add_kpi_columns(df)
        assert result.loc[result["claim_status"] == "APPROVED", "claim_outcome"].values[0] == "Collected"

    def test_denied_maps_to_denied(self, clean_df):
        df = normalize(clean_df)
        result = add_kpi_columns(df)
        assert result.loc[result["claim_status"] == "DENIED", "claim_outcome"].values[0] == "Denied"

    def test_billing_tier_low(self, clean_df):
        df = normalize(clean_df)
        result = add_kpi_columns(df)
        assert result.loc[result["claim_amount"] == 1500.0, "billing_tier"].values[0] == "Low"

    def test_billing_tier_high(self, clean_df):
        df = normalize(clean_df)
        result = add_kpi_columns(df)
        assert result.loc[result["claim_amount"] == 12000.0, "billing_tier"].values[0] == "High"


# ---------------------------------------------------------------------------
# Tests: Validation
# ---------------------------------------------------------------------------

class TestValidation:

    def test_clean_data_passes(self, clean_df):
        issues = validate(clean_df)
        assert issues == []

    def test_null_claim_id_caught(self):
        df = pd.DataFrame({
            "claim_id": [None], "claim_amount": [500.0], "service_date": [date(2025, 1, 1)]
        })
        issues = validate(df)
        assert any("NULL claim_id" in i for i in issues)

    def test_negative_amount_caught(self):
        df = pd.DataFrame({
            "claim_id": ["C001"], "claim_amount": [-100.0], "service_date": [date(2025, 1, 1)]
        })
        issues = validate(df)
        assert any("Negative" in i for i in issues)

    def test_duplicate_claim_id_caught(self, dirty_df):
        issues = validate(dirty_df)
        assert any("Duplicate" in i for i in issues)
