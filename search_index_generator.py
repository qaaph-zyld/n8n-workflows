import os
import json
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Set, Optional

# Configuration
DOCS_DIR = "n8n-docs"
OUTPUT_FILE = os.path.join(DOCS_DIR, "search_index.html")

# Categories and their display names
CATEGORIES = {
    "1-cloud-storage": "Cloud Storage",
    "2-communication": "Communication",
    "3-data-processing": "Data Processing",
    "4-database": "Database",
    "5-devops": "DevOps",
    "6-ecommerce": "E-commerce",
    "7-marketing": "Marketing",
    "8-productivity": "Productivity",
    "9-utilities": "Utilities",
    "templates": "Templates"
}

# Node type categories for better filtering
NODE_CATEGORIES = {
    "core": ["start", "if", "code", "function", "wait"],
    "data": ["spreadsheet", "csv", "json", "xml"],
    "file": ["readBinaryFile", "writeBinaryFile", "ftp"],
    "http": ["httpRequest", "webhook", "api"],
    "database": ["postgres", "mysql", "mongo"],
    "ai": ["openAi", "huggingFace", "ai"]
}

def get_workflow_metadata(workflow_path: str) -> Optional[Dict]:
    """Extract metadata from a workflow file."""
    try:
        with open(workflow_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
            
        nodes = set()
        node_categories = set()
        description = ""
        
        # Extract node information
        for node in data.get('nodes', []):
            node_type = node.get('type', '').split('.')[-1]
            nodes.add(node_type)
            
            # Categorize node
            for category, types in NODE_CATEGORIES.items():
                if any(t.lower() in node_type.lower() for t in types):
                    node_categories.add(category)
        
        # Extract description from sticky notes
        for node in data.get('nodes', []):
            if node.get('type') == 'n8n-nodes-base.stickyNote':
                description = node.get('parameters', {}).get('content', '')
                break
        
        # Get file stats
        stat = os.stat(workflow_path)
        # Compute relative path for display/links
        rel_path = str(workflow_path).replace('\\', '/').split('n8n-docs/')[-1]
        
        return {
            'name': Path(workflow_path).stem,
            'path': str(workflow_path),
            'relative_path': rel_path,
            'nodes': sorted(list(nodes)),
            'node_categories': sorted(list(node_categories)),
            'description': (description[:200] + '...') if description else 'No description',
            'node_count': len(nodes),
            'created': datetime.fromtimestamp(stat.st_ctime).strftime('%Y-%m-%d'),
            'updated': datetime.fromtimestamp(stat.st_mtime).strftime('%Y-%m-%d'),
            'size': f"{stat.st_size / 1024:.1f} KB"
        }
    except Exception as e:
        print(f"Error processing {workflow_path}: {e}")
        return None

def generate_workflow_card(workflow: Dict) -> str:
    """Generate HTML for a workflow card with enhanced information."""
    # Limit nodes displayed initially
    max_nodes_show = 5
    node_badges = ''.join(f'<span class="badge bg-secondary node-badge" data-node="{node.lower()}">{node}</span>' 
                         for node in workflow['nodes'][:max_nodes_show])
    
    # Add "+X more" badge if there are more nodes
    extra_nodes = len(workflow['nodes']) - max_nodes_show
    if extra_nodes > 0:
        node_badges += f'<span class="badge bg-light text-dark" title="Click to show all nodes">+{extra_nodes} more</span>'
    
    # Format category badges
    category_badges = ''.join(f'<span class="badge bg-info text-dark category-badge">{cat}</span>'
                            for cat in workflow.get('node_categories', []))
    
    # Format last modified date
    last_modified = workflow.get('updated', 'Unknown')
    if last_modified != 'Unknown':
        last_modified = datetime.strptime(last_modified, '%Y-%m-%d').strftime('%b %d, %Y')
    
    # Get relative path for display
    rel_path = workflow['path'].replace('\\', '/').split('n8n-docs/')[-1]
    
    return f"""
    <div class="col-md-6 col-lg-4 mb-4">
        <div class="card h-100 workflow-card" 
             data-name="{workflow['name'].lower()}" 
             data-description="{workflow['description'].lower()}"
             data-nodes="{' '.join(workflow['nodes']).lower()}"
             data-category="{workflow.get('category_name', '').lower()}"
             data-updated="{workflow.get('updated', '')}"
             data-nodes-count="{len(workflow['nodes'])}">
            <div class="card-body d-flex flex-column">
                <div class="d-flex justify-content-between align-items-start mb-2">
                    <h5 class="card-title mb-0">{workflow['name']}</h5>
                    <button class="btn btn-sm btn-outline-secondary copy-path" 
                            data-path="{workflow['path']}"
                            title="Copy workflow path to clipboard">
                        <i class="bi bi-clipboard"></i>
                    </button>
                </div>
                
                <div class="mb-2">
                    <span class="badge bg-primary">{workflow['category_name']}</span>
                    {category_badges}
                </div>
                
                <p class="card-text text-muted small flex-grow-1">
                    {workflow['description']}
                </p>
                
                <div class="workflow-meta mt-auto">
                    <div class="d-flex justify-content-between align-items-center mb-2">
                        <span class="badge bg-light text-dark">
                            <i class="bi bi-diagram-3"></i> {len(workflow['nodes'])} nodes
                        </span>
                        <small class="text-muted">
                            <i class="bi bi-calendar3"></i> {last_modified}
                        </small>
                    </div>
                    
                    <div class="node-list">
                        <small class="text-muted d-block mb-1">Key nodes:</small>
                        <div class="d-flex flex-wrap">{node_badges}</div>
                    </div>
                    
                    <div class="file-path mt-2 small text-truncate text-muted" 
                         title="{rel_path}">
                        <i class="bi bi-folder"></i> {rel_path[:40]}{'...' if len(rel_path) > 40 else ''}
                    </div>
                </div>
                
                <div class="d-flex justify-content-between align-items-center mt-3 pt-2 border-top">
                    <a href="{workflow['path']}" class="btn btn-sm btn-outline-primary" target="_blank">
                        <i class="bi bi-box-arrow-up-right"></i> Open
                    </a>
                    <button class="btn btn-sm btn-outline-secondary show-full-path" 
                            data-path="{rel_path}">
                        <i class="bi bi-files"></i> Copy Path
                    </button>
                </div>
            </div>
        </div>
    </div>
    """

def generate_workflow_pages(workflows: List[Dict], workflows_per_page: int = 50) -> List[Dict]:
    """Split workflows into pages and generate HTML for each page."""
    # Sort workflows by last updated
    workflows.sort(key=lambda x: x.get('updated', ''), reverse=True)
    
    # Split workflows into pages
    pages = []
    for i in range(0, len(workflows), workflows_per_page):
        page_workflows = workflows[i:i + workflows_per_page]
        page_num = (i // workflows_per_page) + 1
        pages.append({
            'number': page_num,
            'workflows': page_workflows,
            'start': i + 1,
            'end': min(i + len(page_workflows), len(workflows))
        })
    return pages

def generate_search_page(workflows: List[Dict]) -> str:
    """Generate the searchable HTML page with pagination."""
    # Generate pagination
    pages = generate_workflow_pages(workflows)
    
    # For now, we'll just use the first page to generate the initial view
    # The JavaScript will handle loading other pages as needed
    workflow_cards = ""
    for workflow in pages[0]['workflows']:
        workflow_cards += generate_workflow_card(workflow)
    
    # Generate category options
    category_options = ""
    for category_id, category_name in CATEGORIES.items():
        category_options += f'<option value="{category_id}">{category_name}</option>\n'
    # Read the template
    with open('search_template.html', 'r', encoding='utf-8') as f:
        template = f.read()
    
    # Replace placeholders
    html = template.replace('{{WORKFLOW_CARDS}}', workflow_cards)
    html = html.replace('{{CATEGORY_OPTIONS}}', category_options)
    
    # Add workflow count and pagination info
    html = html.replace('{{TOTAL_WORKFLOWS}}', str(len(workflows)))
    html = html.replace('{{TOTAL_PAGES}}', str(len(pages)))
    html = html.replace('{{CURRENT_PAGE}}', '1')
    
    # Add last updated time
    last_updated = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    html = html.replace('{{LAST_UPDATED}}', last_updated)
    
    # Add workflow data as JSON for client-side pagination
    data_obj = {
        'total': len(workflows),
        'perPage': 50,
        'currentPage': 1,
        'totalPages': len(pages),
        'workflows': [
            {
                'name': wf.get('name'),
                'description': wf.get('description'),
                'nodes': wf.get('nodes', []),
                'node_count': wf.get('node_count', 0),
                'updated': wf.get('updated'),
                'category_name': wf.get('category_name', 'Uncategorized'),
                'category_id': wf.get('category_id', ''),
                'path': wf.get('path'),
                'relative_path': wf.get('relative_path')
            }
            for wf in workflows
        ]
    }
    html = html.replace('{{WORKFLOW_DATA}}', json.dumps(data_obj))
    
    # Write to file
    with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
        f.write(html)

def find_workflow_files() -> List[Dict]:
    """Find all workflow files and extract their metadata."""
    workflows = []
    processed_files = set()
    
    def process_workflow_file(file_path: str, category_id: str = None):
        """Process a single workflow file and add it to the workflows list if valid."""
        # Skip already processed files
        if file_path in processed_files:
            return
            
        processed_files.add(file_path)
        
        try:
            workflow = get_workflow_metadata(file_path)
            if workflow:
                if category_id:
                    workflow['category_id'] = category_id
                    workflow['category_name'] = CATEGORIES.get(category_id, 'Uncategorized')
                else:
                    # Try to determine category from path
                    path_parts = file_path.split(os.sep)
                    for part in path_parts:
                        if part in CATEGORIES:
                            workflow['category_id'] = part
                            workflow['category_name'] = CATEGORIES[part]
                            break
                    else:
                        workflow['category_name'] = 'Uncategorized'
                        workflow['category_id'] = ''
                
                workflows.append(workflow)
        except Exception as e:
            print(f"Error processing {file_path}: {str(e)}")
    
    # 1. First, process files in the n8n-docs/<category>/workflows structure
    for category_dir in os.listdir(DOCS_DIR):
        category_path = os.path.join(DOCS_DIR, category_dir)
        
        # Skip files and non-category directories
        if not os.path.isdir(category_path) or category_dir not in CATEGORIES:
            continue
            
        # Look for workflow files in category directory and subdirectories
        for root, _, files in os.walk(category_path):
            for file in files:
                if file.endswith('.json'):
                    workflow_path = os.path.join(root, file)
                    process_workflow_file(workflow_path, category_dir)
    
    # 2. Also check the root workflows directory if it exists
    root_workflows_dir = os.path.join(os.path.dirname(os.path.abspath(DOCS_DIR)), 'workflows')
    if os.path.exists(root_workflows_dir):
        for root, _, files in os.walk(root_workflows_dir):
            for file in files:
                if file.endswith('.json'):
                    workflow_path = os.path.join(root, file)
                    process_workflow_file(workflow_path)
    
    # 3. Check for workflow files in the root directory
    root_dir = os.path.dirname(os.path.abspath(DOCS_DIR))
    if os.path.exists(root_dir):
        for file in os.listdir(root_dir):
            if file.endswith('.json'):
                workflow_path = os.path.join(root_dir, file)
                process_workflow_file(workflow_path)
    
    return workflows

def main():
    print("Generating search index...")
    
    # Find and process all workflow files
    workflows = find_workflow_files()
    
    # Generate the search page
    generate_search_page(workflows)
    
    print(f"Search index generated at {OUTPUT_FILE}")
    print(f"Total workflows indexed: {len(workflows)}")

if __name__ == "__main__":
    main()
