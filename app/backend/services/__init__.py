"""Service layer: PII redaction, retrieval, LLM, audit log, metrics, pipeline.

A path bootstrap lets these modules work whether imported as a top-level
``services`` package (uvicorn / standalone server / tests) or from the repo root.
"""
import os
import sys

_BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _BACKEND_DIR not in sys.path:
    sys.path.insert(0, _BACKEND_DIR)
