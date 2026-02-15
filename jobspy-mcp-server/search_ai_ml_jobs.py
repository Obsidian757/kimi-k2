#!/usr/bin/env python3
"""Search for AI/ML jobs and save results to CSV.

Usage:
    pip install "python-jobspy>=1.1.80"
    python search_ai_ml_jobs.py
"""

import csv
import sys
from jobspy import scrape_jobs

def main():
    print("Searching for AI/ML jobs across Indeed, LinkedIn, and Glassdoor...")

    jobs = scrape_jobs(
        site_name=["indeed", "linkedin", "glassdoor"],
        search_term="AI ML machine learning artificial intelligence",
        location="USA",
        results_wanted=25,
        hours_old=72,
        description_format="markdown",
        country_indeed="USA",
        linkedin_fetch_description=True,
        verbose=2,
    )

    print(f"Found {len(jobs)} jobs")

    if jobs.empty:
        print("No jobs found. Try broadening your search.", file=sys.stderr)
        sys.exit(1)

    # Map raw columns to desired CSV output columns
    column_map = {
        "company_name": "Employer Name",
        "title": "Position Title",
        "date_posted": "Date Posted",
        "company_url": "Company URL",
        "emails": "Contact Email",
        "location": "Location",
        "job_url": "Job URL",
    }

    available = {k: v for k, v in column_map.items() if k in jobs.columns}
    result = jobs[list(available.keys())].rename(columns=available)

    output_file = "ai_ml_jobs.csv"
    result.to_csv(output_file, index=False, quoting=csv.QUOTE_ALL)
    print(f"Saved {len(result)} jobs to {output_file}")


if __name__ == "__main__":
    main()
