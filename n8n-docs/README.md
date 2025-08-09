# n8n Workflows Documentation

Welcome to the organized documentation for n8n workflows. This directory contains comprehensive documentation for various workflow categories to help you understand and implement them effectively.

## Directory Structure

```
n8n-docs/
├── 1-cloud-storage/         # Cloud storage and file management workflows
├── 2-communication/        # Communication platform integrations
├── 3-data-processing/      # Data transformation and ETL workflows
├── 4-database/             # Database operations and syncs
├── 5-devops/               # DevOps and monitoring workflows
├── 6-ecommerce/            # E-commerce and order processing
├── 7-marketing/            # Marketing automation
├── 8-productivity/         # Productivity tools and integrations
├── 9-utilities/            # Utility and helper workflows
└── templates/              # Workflow templates
```

## How to Use

1. Navigate to the category that matches your needs
2. Each workflow has its own markdown file with detailed documentation
3. Follow the setup instructions in each workflow's documentation

## Search Index

- Regenerate the searchable index HTML:
  - Run: `python search_index_generator.py`
  - Output: `n8n-docs/search_index.html`
- Deprecated scripts:
  - `generate_search_index.py` and `enhanced_search_index.py` are deprecated and delegate to `search_index_generator.py`. These have been archived under `archive/`.

## Automation

- Pre-commit hook (local):
  - Enable once per repo: `git config core.hooksPath .githooks`
  - On commit, if workflow JSONs or template/generator change, the hook regenerates `n8n-docs/search_index.html` and stages it.
  - Windows users: run Git from Git Bash or WSL so the Bash hook executes.

- GitHub Actions (CI):
  - Workflow: `.github/workflows/generate-search-index.yml`
  - Triggers on changes to workflows JSONs, `search_template.html`, or `search_index_generator.py`.
  - On push: commits regenerated `n8n-docs/search_index.html` back to the branch when it changes.
  - On PR: uploads the generated HTML as an artifact for review.

## Contributing

Please follow the contribution guidelines when adding or modifying workflows.

## License

[Specify your license here]
