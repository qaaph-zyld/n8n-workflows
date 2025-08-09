import os
import json
from pathlib import Path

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

def get_workflow_metadata(workflow_path):
    """Extract metadata from a workflow file."""
    try:
        with open(workflow_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
            
        # Get basic info
        workflow_name = Path(workflow_path).stem
        nodes = set(node.get('type', '').split('.')[-1] for node in data.get('nodes', []))
        
        # Extract description if available
        description = ""
        for node in data.get('nodes', []):
            if node.get('type') == 'n8n-nodes-base.stickyNote':
                description = node.get('parameters', {}).get('content', '')
                break
                
        return {
            'name': workflow_name,
            'path': str(workflow_path),
            'nodes': list(nodes),
            'description': description[:200] + '...' if description else 'No description available',
            'node_count': len(nodes)
        }
    except Exception as e:
        print(f"Error processing {workflow_path}: {e}")
        return None

def generate_search_page(workflows):
    """Generate an HTML search page with all workflows."""
    # Sort workflows by category and name
    sorted_workflows = sorted(workflows, key=lambda x: (x['category_name'], x['name']))
    
    # Generate HTML
    html = """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>n8n Workflows Search</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
    <style>
        body { padding: 20px; }
        .workflow-card { 
            margin-bottom: 20px; 
            transition: transform 0.2s;
        }
        .workflow-card:hover {
            transform: translateY(-5px);
            box-shadow: 0 4px 8px rgba(0,0,0,0.1);
        }
        .node-badge {
            margin-right: 5px;
            margin-bottom: 5px;
        }
        .category-header {
            margin-top: 30px;
            margin-bottom: 20px;
            padding-bottom: 10px;
            border-bottom: 2px solid #eee;
        }
        #searchBox {
            margin-bottom: 20px;
        }
        .highlight {
            background-color: yellow;
            font-weight: bold;
        }
    </style>
</head>
<body>
    <div class="container">
        <h1 class="mb-4">n8n Workflows Search</h1>
        
        <div class="row mb-4">
            <div class="col-md-6">
                <input type="text" id="searchBox" class="form-control" placeholder="Search workflows...">
            </div>
            <div class="col-md-3">
                <select id="categoryFilter" class="form-select">
                    <option value="">All Categories</option>
                    """
    
    # Add category options
    categories = sorted(set(w['category_name'] for w in workflows))
    for category in categories:
        html += f'<option value="{category}">{category}</option>\n'
    
    html += """
                </select>
            </div>
            <div class="col-md-3">
                <select id="nodeFilter" class="form-select">
                    <option value="">All Node Types</option>
                </select>
            </div>
        </div>
        
        <div id="workflowList">
    """
    
    # Add workflow cards
    current_category = ""
    for workflow in sorted_workflows:
        if workflow['category_name'] != current_category:
            current_category = workflow['category_name']
            html += f'<h3 class="category-header">{current_category} <small class="text-muted">({len([w for w in workflows if w["category_name"] == current_category])} workflows)</small></h3>\n'
        html += f"""
        <div class="card workflow-card" data-category="{workflow['category_name']}" data-nodes="{' '.join(workflow['nodes'])}">
            <div class="card-body">
                <h5 class="card-title">{workflow['name']}</h5>
                <h6 class="card-subtitle mb-2 text-muted">
                    <span class="badge bg-primary">{workflow['node_count']} nodes</span>
                    <span class="badge bg-secondary">{workflow['category_name']}</span>
                </h6>
                <p class="card-text">{workflow['description']}</p>
                <div class="mb-2">
                    <strong>Nodes:</strong> 
        """
        
        # Add node badges (first 5 nodes)
        for node in workflow['nodes'][:5]:
            html += f'<span class="badge bg-info text-dark node-badge" title="{node}">{node}</span>\n'
        if len(workflow['nodes']) > 5:
            html += f'<span class="badge bg-light text-dark">+{len(workflow["nodes"])-5} more</span>'
            
        html += f"""
                </div>
                <a href="{workflow['path']}" class="btn btn-sm btn-outline-primary">View Workflow</a>
            </div>
        </div>
        """
    
    # Add JavaScript for search and filtering
    html += """
        </div>
    </div>

    <script>
        // Get all workflows
        const workflowCards = Array.from(document.querySelectorAll('.workflow-card'));
        
        // Get unique node types for filter
        const allNodes = new Set();
        workflowCards.forEach(card => {
            const nodes = card.dataset.nodes.split(' ');
            nodes.forEach(node => allNodes.add(node));
        });
        
        // Populate node filter
        const nodeFilter = document.getElementById('nodeFilter');
        Array.from(allNodes).sort().forEach(node => {
            const option = document.createElement('option');
            option.value = node;
            option.textContent = node;
            nodeFilter.appendChild(option);
        });
        
        // Search and filter function
        function filterWorkflows() {
            const searchTerm = document.getElementById('searchBox').value.toLowerCase();
            const category = document.getElementById('categoryFilter').value;
            const nodeType = document.getElementById('nodeFilter').value;
            
            workflowCards.forEach(card => {
                const name = card.querySelector('.card-title').textContent.toLowerCase();
                const description = card.querySelector('.card-text').textContent.toLowerCase();
                const nodes = card.dataset.nodes.toLowerCase();
                const cardCategory = card.dataset.category;
                
                const matchesSearch = !searchTerm || 
                    name.includes(searchTerm) || 
                    description.includes(searchTerm) ||
                    nodes.includes(searchTerm);
                    
                const matchesCategory = !category || cardCategory === category;
                const matchesNode = !nodeType || nodes.includes(nodeType.toLowerCase());
                
                if (matchesSearch && matchesCategory && matchesNode) {
                    card.style.display = '';
                    
                    // Highlight search term in text
                    if (searchTerm) {
                        const regex = new RegExp(`(${searchTerm})`, 'gi');
                        
                        // Highlight in title
                        const title = card.querySelector('.card-title');
                        title.innerHTML = title.textContent.replace(regex, '<span class="highlight">$1</span>');
                        
                        // Highlight in description
                        const desc = card.querySelector('.card-text');
                        desc.innerHTML = desc.textContent.replace(regex, '<span class="highlight">$1</span>');
                    }
                } else {
                    card.style.display = 'none';
                }
            });
            
            // Show/hide category headers
            document.querySelectorAll('.category-header').forEach(header => {
                const category = header.textContent.split(' (')[0];
                const hasVisibleWorkflows = Array.from(header.parentNode.querySelectorAll('.workflow-card'))
                    .some(card => card.style.display !== 'none');
                
                header.style.display = hasVisibleWorkflows ? '' : 'none';
            });
        }
        
        // Add event listeners
        document.getElementById('searchBox').addEventListener('input', filterWorkflows);
        document.getElementById('categoryFilter').addEventListener('change', filterWorkflows);
        document.getElementById('nodeFilter').addEventListener('change', filterWorkflows);
        
        // Initial filter
        filterWorkflows();
    </script>
</body>
</html>
    """
    
    # Write to file
    with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
        f.write(html)

def main():
    import sys; print("DEPRECATED: This script is deprecated. Use search_index_generator.py. Delegating...", file=sys.stderr); import search_index_generator as new; new.main(); return
    
    # Find all workflow files
    workflows = []
    for category_dir in os.listdir(DOCS_DIR):
        category_path = os.path.join(DOCS_DIR, category_dir)
        
        # Skip files and non-category directories
        if not os.path.isdir(category_path) or category_dir not in CATEGORIES:
            continue
            
        # Skip the utilities subdirectories (already processed)
        if category_dir == '9-utilities' and os.path.isdir(os.path.join(category_path, 'workflows')):
            continue
            
        # Check if this is a utilities subcategory
        is_utilities_subcategory = category_dir.startswith('9-utilities/')
        
        # Get workflow files
        if is_utilities_subcategory:
            workflow_dir = category_path
            category_name = f"Utilities: {category_dir.split('/')[-1].title()}"
        else:
            workflow_dir = os.path.join(category_path, 'workflows')
            category_name = CATEGORIES.get(category_dir, category_dir)
            
            if not os.path.exists(workflow_dir):
                continue
        
        # Process each workflow file
        for root, _, files in os.walk(workflow_dir):
            for file in files:
                if file.endswith('.json'):
                    workflow_path = os.path.join(root, file)
                    workflow = get_workflow_metadata(workflow_path)
                    
                    if workflow:
                        workflow['category_name'] = category_name
                        workflows.append(workflow)
    
    # Generate search page
    generate_search_page(workflows)
    print(f"Search index generated at {OUTPUT_FILE}")
    print(f"Total workflows indexed: {len(workflows)}")

if __name__ == "__main__":
    main()
