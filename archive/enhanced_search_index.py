import os
import json
import hashlib
from pathlib import Path
from datetime import datetime

# Configuration
DOCS_DIR = "n8n-docs"
OUTPUT_FILE = os.path.join(DOCS_DIR, "search_index.html")
CACHE_FILE = os.path.join(DOCS_DIR, ".workflow_cache.json")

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

def get_workflow_metadata(workflow_path):
    """Extract metadata from a workflow file."""
    try:
        with open(workflow_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
            
        nodes = set()
        node_categories = set()
        
        # Extract node information
        for node in data.get('nodes', []):
            node_type = node.get('type', '').split('.')[-1]
            nodes.add(node_type)
            
            # Categorize node
            for category, types in NODE_CATEGORIES.items():
                if any(t in node_type.lower() for t in types):
                    node_categories.add(category)
        
        # Extract description from sticky notes
        description = next((node.get('parameters', {}).get('content', '') 
                          for node in data.get('nodes', []) 
                          if node.get('type') == 'n8n-nodes-base.stickyNote'), '')
        
        # Get file stats
        stat = os.stat(workflow_path)
        
        return {
            'name': Path(workflow_path).stem,
            'path': str(workflow_path),
            'nodes': list(nodes),
            'node_categories': list(node_categories),
            'description': description[:200] + '...' if description else 'No description',
            'node_count': len(nodes),
            'created': datetime.fromtimestamp(stat.st_ctime).strftime('%Y-%m-%d'),
            'updated': datetime.fromtimestamp(stat.st_mtime).strftime('%Y-%m-%d'),
            'size': f"{stat.st_size / 1024:.1f} KB"
        }
    except Exception as e:
        print(f"Error processing {workflow_path}: {e}")
        return None

def generate_search_page(workflows):
    """Generate an enhanced HTML search page."""
    # Sort workflows by last updated
    workflows.sort(key=lambda x: x.get('updated', ''), reverse=True)
    
    # Generate category options
    category_options = '\n'.join(
        f'<option value="{cat}">{name}</option>'
        for cat, name in CATEGORIES.items()
    )
    
    # Generate workflow cards
    workflow_cards = '\n'.join(generate_workflow_card(wf) for wf in workflows)
    
    # Current timestamp
    current_time = datetime.now().strftime('%Y-%m-%d %H:%M')
    workflow_count = len(workflows)
    
    # Generate HTML using string formatting
    html = f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>n8n Workflows Search</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
    <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.10.0/font/bootstrap-icons.css">
    <style>
        body {{ padding: 20px; background: #f8f9fa; }}
        .workflow-card {{ margin-bottom: 20px; transition: all 0.2s; }}
        .workflow-card:hover {{ transform: translateY(-2px); box-shadow: 0 4px 8px rgba(0,0,0,0.1); }}
        .node-badge {{ margin: 2px; font-size: 0.7rem; }}
        .category-badge {{ margin-right: 5px; }}
        .highlight {{ background: #fff3cd; }}
        #searchResults {{ display: none; }}
    </style>
</head>
<body>
    <div class="container">
        <h1 class="mb-4">n8n Workflows</h1>
        
        <div class="row mb-4">
            <div class="col-md-6">
                <input type="text" id="searchInput" class="form-control" placeholder="Search workflows...">
            </div>
            <div class="col-md-3">
                <select id="categoryFilter" class="form-select">
                    <option value="">All Categories</option>
                    {category_options}
                </select>
            </div>
            <div class="col-md-3">
                <select id="nodeFilter" class="form-select">
                    <option value="">All Node Types</option>
                </select>
            </div>
        </div>
        
        <div class="row" id="workflowList">
            {workflow_cards}
        </div>
        
        <div id="noResults" class="text-center py-5" style="display: none;">
            <i class="bi bi-search" style="font-size: 3rem; opacity: 0.3;"></i>
            <h4 class="mt-3">No workflows found</h4>
            <p class="text-muted">Try adjusting your search or filters</p>
        </div>
        
        <div class="text-muted text-center mt-4">
            <small>Last updated: {current_time} • 
            <span id="resultCount">{workflow_count}</span> workflows</small>
        </div>
    </div>
    """.format(
        category_options=category_options,
        workflow_cards=workflow_cards,
        current_time=current_time,
        workflow_count=workflow_count
    )

    html += """
    <script>
        // Search and filter functionality
        document.addEventListener('DOMContentLoaded', function() {
            const searchInput = document.getElementById('searchInput');
            const categoryFilter = document.getElementById('categoryFilter');
            const nodeFilter = document.getElementById('nodeFilter');
            const workflowList = document.getElementById('workflowList');
            const noResults = document.getElementById('noResults');
            
            // Populate node filter
            const allNodes = new Set();
            document.querySelectorAll('.node-badge').forEach(badge => {
                allNodes.add(badge.textContent);
            });
            
            Array.from(allNodes).sort().forEach(node => {
                const option = document.createElement('option');
                option.value = node;
                option.textContent = node;
                nodeFilter.appendChild(option);
            });
            
            // Filter function
            function filterWorkflows() {
                const searchTerm = searchInput.value.toLowerCase();
                const category = categoryFilter.value;
                const nodeType = nodeFilter.value;
                
                let visibleCount = 0;
                
                document.querySelectorAll('.workflow-card').forEach(card => {
                    const name = card.dataset.name.toLowerCase();
                    const desc = card.dataset.description.toLowerCase();
                    const nodes = card.dataset.nodes.toLowerCase();
                    const cardCategory = card.dataset.category;
                    
                    const matchesSearch = !searchTerm || 
                        name.includes(searchTerm) || 
                        desc.includes(searchTerm) ||
                        nodes.includes(searchTerm);
                        
                    const matchesCategory = !category || cardCategory === category;
                    const matchesNode = !nodeType || nodes.includes(nodeType.toLowerCase());
                    
                    if (matchesSearch && matchesCategory && matchesNode) {
                        card.style.display = '';
                        visibleCount++;
                        
                        // Highlight search term
                        if (searchTerm) {
                            const regex = new RegExp(`(${searchTerm})`, 'gi');
                            const title = card.querySelector('.card-title');
                            title.innerHTML = title.textContent.replace(regex, '<span class="highlight">$1</span>');
                        }
                    } else {
                        card.style.display = 'none';
                    }
                });
                
                // Show/hide no results message
                noResults.style.display = visibleCount ? 'none' : 'block';
                document.getElementById('resultCount').textContent = visibleCount;
            }
            
            // Event listeners
            searchInput.addEventListener('input', filterWorkflows);
            categoryFilter.addEventListener('change', filterWorkflows);
            nodeFilter.addEventListener('change', filterWorkflows);
        });
    </script>
</body>
</html>
    """
    
    # Write to file
    with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
        f.write(html)

def generate_workflow_card(workflow):
    """Generate HTML for a workflow card."""
    node_badges = ''.join(f'<span class="badge bg-secondary node-badge">{node}</span>' 
                         for node in workflow['nodes'][:5])
    
    if len(workflow['nodes']) > 5:
        node_badges += f'<span class="badge bg-light text-dark">+{len(workflow["nodes"])-5} more</span>'
    
    category_badges = ''.join(f'<span class="badge bg-info text-dark category-badge">{cat}</span>'
                            for cat in workflow.get('node_categories', []))
    
    return f"""
    <div class="col-md-6 col-lg-4">
        <div class="card workflow-card" 
             data-name="{workflow['name']}" 
             data-description="{workflow['description']}"
             data-nodes="{' '.join(workflow['nodes'])}"
             data-category="{workflow.get('category_name', '')}">
            <div class="card-body">
                <h5 class="card-title">{workflow['name']}</h5>
                <div class="mb-2">
                    <span class="badge bg-primary">{workflow['category_name']}</span>
                    {category_badges}
                </div>
                <p class="card-text text-muted small">{workflow['description']}</p>
                <div class="mb-2">
                    <span class="badge bg-light text-dark">{workflow['node_count']} nodes</span>
                    <span class="text-muted small ms-2">Updated: {workflow['updated']}</span>
                </div>
                <div class="mb-2">
                    <small class="text-muted">Nodes:</small><br>
                    {node_badges}
                </div>
                <a href="{workflow['path']}" class="btn btn-sm btn-outline-primary mt-2">View Workflow</a>
            </div>
        </div>
    </div>
    """

def main():
    import sys; print("DEPRECATED: This script is deprecated. Use search_index_generator.py. Delegating...", file=sys.stderr); import search_index_generator as new; new.main(); return
    
    # Find all workflow files
    workflows = []
    for category_dir in os.listdir(DOCS_DIR):
        category_path = os.path.join(DOCS_DIR, category_dir)
        
        # Skip files and non-category directories
        if not os.path.isdir(category_path) or category_dir not in CATEGORIES:
            continue
            
        # Get workflow files
        workflow_dir = os.path.join(category_path, 'workflows')
        if not os.path.exists(workflow_dir):
            continue
            
        # Process each workflow file
        for root, _, files in os.walk(workflow_dir):
            for file in files:
                if file.endswith('.json'):
                    workflow_path = os.path.join(root, file)
                    workflow = get_workflow_metadata(workflow_path)
                    
                    if workflow:
                        workflow['category_name'] = CATEGORIES[category_dir]
                        workflows.append(workflow)
    
    # Generate search page
    generate_search_page(workflows)
    print(f"Search index generated at {OUTPUT_FILE}")
    print(f"Total workflows indexed: {len(workflows)}")

if __name__ == "__main__":
    main()
