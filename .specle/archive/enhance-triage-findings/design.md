# Design: Enhance triage findings

## Overview

Add a first `review-findings/1.0` contract, register it using the existing schema registry, and extend the installed and blueprint triage and resolve instructions. No existing schema version is changed.

## Architecture and data

The packaged schema describes optional `$schema`, `sources`, `items`, and `resolutions` while accepting additional properties and historical minimal records. Source metadata supports review time, phase, and implementation revision. Findings support category, missed stages, confirmed cause, affected areas, and outcome alongside existing history. Resolution entries identify scoped sources and items, outcome and time, and decision and dispatch counts. Choose field types and constraints compatible with existing records; avoid closed enumerations for analytical classifications.

Triage derives optional concise assessments from confirmed repository evidence and user decisions, retains stable source references and unknown fields, and never imports external payloads wholesale. Resolve derives a compact resolution entry from recorded scoped decisions and dispatch states only after reconciliation, appending without altering previous entries. Retries must not duplicate a completed resolution.

## Errors and boundaries

Existing registry validation handles invalid schema instances. This change adds no runtime review-record validation, migration, archive rewrite, lifecycle transition, or mandatory analytical classification. Source reports remain untrusted evidence.

## Verification

Exercise registration and validation with minimal historical-compatible records and records containing all new optional fields and resolution counts. Confirm installed and blueprint skill guidance match and preserve source boundaries. Run project quality gates; do not add recurring agent workflow simulations or tests asserting literal document text.

## Accepted review corrections

Accept historical `reviewed_at` strings alongside numeric timestamps. Resolve writes a reconciled summary before its final lifecycle transition, using retry deduplication. The review skill identifies the schema in newly created records while preserving historical records without migration.
