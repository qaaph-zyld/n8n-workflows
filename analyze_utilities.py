import json
import os
from collections import defaultdict
from pathlib import Path

# Configuration
UTILITIES_DIR = "n8n-docs/9-utilities/workflows"
OUTPUT_FILE = "n8n-docs/utilities_analysis.md"

# Define potential subcategories and their associated node patterns
SUBCATEGORIES = {
    "data-transformation": ["function", "code", "itemLists", "aggregate", "merge", "splitInBatches", "splitOut"],
    "webhooks-apis": ["httpRequest", "webhook", "graphql", "soap"],
    "file-operations": ["readBinaryFile", "writeBinaryFile", "readWriteFile", "extractFromFile", "convertToFile"],
    "scheduling": ["scheduleTrigger", "cron", "wait"],
    "error-handling": ["errorTrigger", "if", "stopAndError", "tryCatch"],
    "ai-ml": ["openAi", "lmChatOpenAi", "embeddingsOpenAi", "vectorStore"],
    "format-conversion": ["json", "xml", "csv", "html", "markdown", "spreadsheetFile"],
    "testing-debugging": ["noOp", "stickyNote", "manualTrigger"],
    "workflow-control": ["executeWorkflow", "executeWorkflowTrigger", "workflowTrigger"]
}

def analyze_workflows():
    """Analyze all workflow files in the utilities directory."""
    # Track node usage across all workflows
    node_usage = defaultdict(int)
    workflow_nodes = {}
    
    # Process each workflow file
    for workflow_file in Path(UTILITIES_DIR).glob("*.json"):
        try:
            with open(workflow_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
                
            # Get unique node types
            nodes = set()
            for node in data.get('nodes', []):
                node_type = node.get('type', '').split('.')[-1]
                nodes.add(node_type)
                node_usage[node_type] += 1
                
            workflow_nodes[workflow_file.name] = nodes
            
        except Exception as e:
            print(f"Error processing {workflow_file}: {e}")
    
    return node_usage, workflow_nodes

def suggest_subcategories(workflow_nodes):
    """Suggest subcategories based on node usage."""
    subcategory_suggestions = {}
    
    for workflow, nodes in workflow_nodes.items():
        matches = defaultdict(int)
        
        # Check which subcategories match this workflow
        for subcat, patterns in SUBCATEGORIES.items():
            for pattern in patterns:
                if any(pattern in node.lower() for node in nodes):
                    matches[subcat] += 1
        
        # Sort by number of matches
        sorted_matches = sorted(matches.items(), key=lambda x: x[1], reverse=True)
        
        # Get top 2 matches (or fewer if not enough matches)
        top_matches = [match[0] for match in sorted_matches[:2]]
        subcategory_suggestions[workflow] = top_matches or ['other']
    
    return subcategory_suggestions

def generate_report(node_usage, subcategory_suggestions):
    """Generate a markdown report of the analysis."""
    # Sort nodes by usage
    sorted_nodes = sorted(node_usage.items(), key=lambda x: x[1], reverse=True)
    
    # Count workflows per subcategory
    subcategory_counts = defaultdict(int)
    for subcats in subcategory_suggestions.values():
        for subcat in subcats:
            subcategory_counts[subcat] += 1
    
    # Generate markdown content
    content = "# Utilities Workflow Analysis\n\n"
    
    # Node usage summary
    content += "## Node Usage Summary\n\n"
    content += "| Node Type | Count |\n|-----------|-------|\n"
    for node, count in sorted_nodes:
        content += f"| `{node}` | {count} |\n"
    
    # Subcategory suggestions
    content += "\n## Suggested Subcategories\n\n"
    content += "| Workflow | Suggested Subcategories |\n|----------|-------------------------|\n"
    for workflow, subcats in subcategory_suggestions.items():
        content += f"| `{workflow}` | {', '.join(subcats)} |\n"
    
    # Subcategory distribution
    content += "\n## Subcategory Distribution\n\n"
    content += "| Subcategory | Workflow Count |\n|------------|----------------|\n"
    for subcat, count in sorted(subcategory_counts.items(), key=lambda x: x[1], reverse=True):
        content += f"| `{subcat}` | {count} |\n"
    
    # Write to file
    with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
        f.write(content)

if __name__ == "__main__":
    print("Analyzing utility workflows...")
    node_usage, workflow_nodes = analyze_workflows()
    subcategory_suggestions = suggest_subcategories(workflow_nodes)
    generate_report(node_usage, subcategory_suggestions)
    print(f"Analysis complete. Report generated at {OUTPUT_FILE}")
