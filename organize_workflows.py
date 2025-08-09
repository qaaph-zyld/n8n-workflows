import os
import shutil
import json
from pathlib import Path
from typing import Dict, List, Optional

# Configuration
SOURCE_DIR = "n8n-workflows/workflows"
DEST_DIR = "n8n-docs"

# Category mapping (service name patterns to category)
CATEGORY_MAPPING = {
    # Cloud Storage
    's3': '1-cloud-storage',
    'google.*drive': '1-cloud-storage',
    'dropbox': '1-cloud-storage',
    'onedrive': '1-cloud-storage',
    'box': '1-cloud-storage',
    
    # Communication
    'email': '2-communication',
    'gmail': '2-communication',
    'outlook': '2-communication',
    'slack': '2-communication',
    'discord': '2-communication',
    'teams': '2-communication',
    'telegram': '2-communication',
    'whatsapp': '2-communication',
    
    # Data Processing
    'etl': '3-data-processing',
    'transform': '3-data-processing',
    'convert': '3-data-processing',
    'process': '3-data-processing',
    'data.*process': '3-data-processing',
    
    # Database
    'mysql': '4-database',
    'postgres': '4-database',
    'mongodb': '4-database',
    'sql': '4-database',
    'firebase': '4-database',
    'dynamodb': '4-database',
    
    # DevOps
    'github': '5-devops',
    'gitlab': '5-devops',
    'docker': '5-devops',
    'kubernetes': '5-devops',
    'ci/cd': '5-devops',
    'deploy': '5-devops',
    
    # E-commerce
    'shopify': '6-ecommerce',
    'woocommerce': '6-ecommerce',
    'stripe': '6-ecommerce',
    'paypal': '6-ecommerce',
    'order': '6-ecommerce',
    'inventory': '6-ecommerce',
    
    # Marketing
    'mailchimp': '7-marketing',
    'hubspot': '7-marketing',
    'marketing': '7-marketing',
    'campaign': '7-marketing',
    'social': '7-marketing',
    'facebook': '7-marketing',
    'twitter': '7-marketing',
    'linkedin': '7-marketing',
    
    # Productivity
    'todoist': '8-productivity',
    'trello': '8-productivity',
    'asana': '8-productivity',
    'jira': '8-productivity',
    'notion': '8-productivity',
    'calendar': '8-productivity',
    'schedule': '8-productivity',
    
    # Default category for uncategorized workflows
    'default': '9-utilities'
}

def get_category(workflow_name: str) -> str:
    """Determine the category for a workflow based on its name."""
    workflow_name = workflow_name.lower()
    
    # Check for exact matches first
    for key, category in CATEGORY_MAPPING.items():
        if key in workflow_name:
            return category
    
    # If no match found, return default category
    return CATEGORY_MAPPING['default']

def extract_workflow_info(workflow_path: str) -> Dict:
    """Extract information from a workflow JSON file."""
    try:
        with open(workflow_path, 'r', encoding='utf-8') as f:
            workflow_data = json.load(f)
            
        # Extract basic information
        info = {
            'name': Path(workflow_path).stem,
            'path': str(workflow_path),
            'nodes': [],
            'description': workflow_data.get('description', ''),
            'category': '9-utilities'  # Default category
        }
        
        # Extract node types
        if 'nodes' in workflow_data:
            for node in workflow_data['nodes']:
                node_type = node.get('type', '').split('.')[-1]  # Get the last part of the type
                info['nodes'].append(node_type)
        
        return info
    except Exception as e:
        print(f"Error processing {workflow_path}: {str(e)}")
        return None

def organize_workflows():
    """Organize workflow files into categories based on their content."""
    # Ensure destination directories exist
    for category in set(CATEGORY_MAPPING.values()):
        os.makedirs(os.path.join(DEST_DIR, category, 'workflows'), exist_ok=True)
    
    # Create a report of all workflows and their categories
    report = []
    
    # Process each workflow file
    workflow_count = 0
    for root, _, files in os.walk(SOURCE_DIR):
        for file in files:
            if file.endswith('.json'):
                workflow_path = os.path.join(root, file)
                workflow_info = extract_workflow_info(workflow_path)
                
                if not workflow_info:
                    continue
                
                # Determine category based on nodes and filename
                category = get_category(workflow_info['name'])
                workflow_info['category'] = category
                
                # Add to report
                report.append(workflow_info)
                
                # Copy file to appropriate category
                dest_path = os.path.join(DEST_DIR, category, 'workflows', file)
                shutil.copy2(workflow_path, dest_path)
                
                workflow_count += 1
                if workflow_count % 100 == 0:
                    print(f"Processed {workflow_count} workflows...")
    
    # Generate a summary report
    generate_report(report)
    
    print(f"\nSuccessfully organized {workflow_count} workflow files.")

def generate_report(workflows: List[Dict]):
    """Generate a report of all workflows and their categories."""
    # Count workflows per category
    category_counts = {}
    for workflow in workflows:
        category = workflow['category']
        category_counts[category] = category_counts.get(category, 0) + 1
    
    # Generate markdown report
    report_path = os.path.join(DEST_DIR, 'WORKFLOW_CATALOG.md')
    with open(report_path, 'w', encoding='utf-8') as f:
        f.write("# n8n Workflow Catalog\n\n")
        f.write(f"Total workflows: {len(workflows)}\n\n")
        
        # Summary by category
        f.write("## Categories\n")
        for category, count in sorted(category_counts.items()):
            f.write(f"- `{category}`: {count} workflows\n")
        
        # Detailed list
        f.write("\n## All Workflows\n")
        for workflow in sorted(workflows, key=lambda x: (x['category'], x['name'])):
            f.write(f"- `{workflow['category']}/{workflow['name']}`: {workflow.get('description', 'No description')}\n")
            if workflow['nodes']:
                f.write(f"  - Nodes: {', '.join(sorted(set(workflow['nodes'])))}\n")
    
    print(f"\nGenerated workflow catalog: {report_path}")

if __name__ == "__main__":
    print("Starting workflow organization...")
    organize_workflows()
