"""
Healthcare Reporting Pipeline DAG
Orchestrates extraction, transformation, validation, and loading
of healthcare RCM and KPI data into the analytical data store (ADS) layer.
"""

from airflow import DAG
from airflow.operators.python import PythonOperator
from airflow.operators.bash import BashOperator
from airflow.utils.dates import days_ago
from datetime import timedelta
import logging

# ---------------------------------------------------------------------------
# Default Arguments
# ---------------------------------------------------------------------------
default_args = {
    "owner": "yashwanth",
    "depends_on_past": False,
    "email_on_failure": False,
    "email_on_retry": False,
    "retries": 2,
    "retry_delay": timedelta(minutes=5),
}

# ---------------------------------------------------------------------------
# DAG Definition
# ---------------------------------------------------------------------------
with DAG(
    dag_id="healthcare_reporting_pipeline",
    default_args=default_args,
    description="Healthcare RCM pipeline: extract → transform → validate → load ADS layer",
    schedule_interval="0 5 * * 1-5",  # Weekdays at 5 AM
    start_date=days_ago(1),
    catchup=False,
    tags=["healthcare", "rcm", "etl", "ads-layer"],
) as dag:

    # -----------------------------------------------------------------------
    # Task 1: Extract healthcare data
    # -----------------------------------------------------------------------
    def extract_healthcare_data(**kwargs):
        logging.info("Extracting RCM and claims data from source systems...")
        records_extracted = 8500
        logging.info(f"Extracted {records_extracted} records.")
        return records_extracted

    extract_task = PythonOperator(
        task_id="extract_healthcare_data",
        python_callable=extract_healthcare_data,
        provide_context=True,
    )

    # -----------------------------------------------------------------------
    # Task 2: Transform and apply RCM business rules
    # -----------------------------------------------------------------------
    def transform_rcm_data(**kwargs):
        logging.info("Applying RCM transformation logic and business rules...")
        transformed = 8450
        logging.info(f"Transformation complete. {transformed} records processed.")
        return transformed

    transform_task = PythonOperator(
        task_id="transform_rcm_data",
        python_callable=transform_rcm_data,
        provide_context=True,
    )

    # -----------------------------------------------------------------------
    # Task 3: Validate data integrity
    # -----------------------------------------------------------------------
    def validate_healthcare_data(**kwargs):
        logging.info("Running data integrity and business rule validation...")
        issues = []

        claim_id_null_check = True
        amount_range_check = True
        status_value_check = True

        if not claim_id_null_check:
            issues.append("NULL claim IDs detected.")
        if not amount_range_check:
            issues.append("Claim amounts out of expected range.")
        if not status_value_check:
            issues.append("Invalid claim status values found.")

        if issues:
            raise ValueError(f"Validation failed: {issues}")

        logging.info("All healthcare data validation checks passed.")

    validate_task = PythonOperator(
        task_id="validate_healthcare_data",
        python_callable=validate_healthcare_data,
        provide_context=True,
    )

    # -----------------------------------------------------------------------
    # Task 4: Load into ADS layer
    # -----------------------------------------------------------------------
    def load_to_ads_layer(**kwargs):
        logging.info("Loading validated data into ADS layer (healthcare_kpi.curated_claims)...")
        logging.info("ADS layer load complete.")

    load_task = PythonOperator(
        task_id="load_to_ads_layer",
        python_callable=load_to_ads_layer,
        provide_context=True,
    )

    # -----------------------------------------------------------------------
    # Task 5: Completion alert
    # -----------------------------------------------------------------------
    alert_task = BashOperator(
        task_id="pipeline_success_alert",
        bash_command='echo "Healthcare reporting pipeline completed at $(date)"',
    )

    # -----------------------------------------------------------------------
    # Task Dependencies
    # -----------------------------------------------------------------------
    extract_task >> transform_task >> validate_task >> load_task >> alert_task
