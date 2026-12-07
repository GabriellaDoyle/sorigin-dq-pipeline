"""
S.Origin Customer Data Quality Pipeline
----------------------------------------
A medallion-architecture (Bronze -> Silver -> Gold) data quality pipeline
built to clean and validate free-text customer registration data collected
at SAP NOW events.

Modules:
    ingest  -> Bronze layer: raw ingestion
    quality -> Data quality assessment against DAMA dimensions
    clean   -> Silver layer: cleaning, standardisation, validation
    publish -> Gold layer: business-ready output + metrics
"""

__version__ = "1.0.0"
