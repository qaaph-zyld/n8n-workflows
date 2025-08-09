# n8n Workflows Organization Guide

This guide explains how to use the provided scripts to organize your n8n workflow files into a structured directory system.

## Prerequisites

- Python 3.7 or higher
- pip (Python package manager)

## Setup

1. Install the required Python packages:
   ```bash
   pip install -r requirements.txt
   ```

2. Ensure your n8n workflow files are in the `n8n-workflows/workflows` directory.

## Running the Organization Script

To organize all workflow files:

```bash
python organize_workflows.py
```

## What the Script Does

1. **Scans** all JSON files in the source directory
2. **Analyzes** each workflow to determine its category based on:
   - File name patterns
   - Node types used in the workflow
   - Workflow description (if available)
3. **Organizes** workflows into the following categories:
   - `1-cloud-storage/`: Cloud storage services (S3, Google Drive, etc.)
   - `2-communication/`: Email, chat, and messaging platforms
   - `3-data-processing/`: ETL and data transformation
   - `4-database/`: Database operations
   - `5-devops/`: CI/CD and infrastructure
   - `6-ecommerce/`: Online store and payment processing
   - `7-marketing/`: Marketing and social media
   - `8-productivity/`: Task and project management
   - `9-utilities/`: General utility workflows
4. **Generates** a detailed report in `n8n-docs/WORKFLOW_CATALOG.md`

## Output

- Workflow files are copied to their respective category folders
- A catalog file is created with a summary of all workflows
- Each workflow's nodes and description are included in the catalog

## Customization

You can modify the `CATEGORY_MAPPING` in `organize_workflows.py` to adjust how workflows are categorized.

## Notes

- The script creates a copy of each workflow file in the new structure
- Original files are not modified or deleted
- The script skips any files that can't be processed and logs errors

## Troubleshooting

- **Missing files**: Check if the source directory is correct
- **Permission errors**: Ensure you have write access to the destination
- **JSON errors**: The script will skip any malformed JSON files
