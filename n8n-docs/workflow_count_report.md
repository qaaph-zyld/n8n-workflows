# Workflow Count Report

Generated: 2025-08-09 12:13:46 +02:00

This report explains why the current repository indexes ~4090 workflows vs ~2,0xx in the original Zie619/n8n-workflows.

## Summary
- Raw workflow-like JSON files (content-based detection): **4090**
- Unique workflows by content (SHA1): **1990**
- Duplicate content groups: **1988** (extra files due to duplicates: **2100**)
- Under workflows/: **0** | Outside workflows/: **4090**

## Top-level Directory Breakdown (top 12)
| Directory | Count |
|---|---|
| `C:` | 4090 |

## Why higher than the original (~2,0xx)
- We index workflow files by content across the entire repo (not just workflows/).
- Documentation, curation, and archived copies exist in 
8n-docs/ and other folders.
- Some files are duplicates (same basename or identical content).
- The original public repo had a narrower scope and fewer curated copies.

## Notes
- Tools (CLI/API/UI) can optionally de-duplicate by content hash for clean user results.
