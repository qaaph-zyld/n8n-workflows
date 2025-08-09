import os
import shutil
from pathlib import Path
import json

# Configuration
UTILITIES_DIR = "n8n-docs/9-utilities"
WORKFLOWS_DIR = os.path.join(UTILITIES_DIR, "workflows")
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

def get_workflow_nodes(workflow_path):
    """Extract node types from a workflow file."""
    try:
        with open(workflow_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        return {node.get('type', '').split('.')[-1] for node in data.get('nodes', [])}
    except Exception as e:
        print(f"Error reading {workflow_path}: {e}")
        return set()

def suggest_subcategory(nodes):
    """Suggest a subcategory based on node types."""
    scores = {category: 0 for category in SUBCATEGORIES}
    
    for category, patterns in SUBCATEGORIES.items():
        for pattern in patterns:
            if any(pattern in node.lower() for node in nodes):
                scores[category] += 1
    
    # Get the highest scoring category
    best_category = max(scores.items(), key=lambda x: x[1])
    return best_category[0] if best_category[1] > 0 else "other"

def create_subdirectories():
    """Create subdirectories for each subcategory."""
    # Create subdirectories
    for subcategory in list(SUBCATEGORIES.keys()) + ["other"]:
        subdir = os.path.join(UTILITIES_DIR, subcategory)
        os.makedirs(subdir, exist_ok=True)
        
        # Create README.md for each subdirectory
        readme_path = os.path.join(subdir, "README.md")
        if not os.path.exists(readme_path):
            with open(readme_path, 'w', encoding='utf-8') as f:
                f.write(f"# {subcategory.replace('-', ' ').title()}\n\n")
                f.write(f"Workflows related to {subcategory.replace('-', ' ')}.\n\n")
                f.write("## Workflows\n\n")
                f.write("| Workflow | Description |\n")
                f.write("|----------|-------------|\n")

def move_workflows():
    """Move workflows to appropriate subdirectories and update READMEs."""
    # Get all workflow files
    workflow_files = [f for f in os.listdir(WORKFLOWS_DIR) 
                     if f.endswith('.json') and os.path.isfile(os.path.join(WORKFLOWS_DIR, f))]
    
    # Track which workflows go where
    workflow_mapping = {}
    
    # Process each workflow
    for wf in workflow_files:
        wf_path = os.path.join(WORKFLOWS_DIR, wf)
        nodes = get_workflow_nodes(wf_path)
        subcategory = suggest_subcategory(nodes)
        
        # Track the mapping
        if subcategory not in workflow_mapping:
            workflow_mapping[subcategory] = []
        workflow_mapping[subcategory].append(wf)
        
        # Create subdirectory if it doesn't exist
        subdir = os.path.join(UTILITIES_DIR, subcategory)
        os.makedirs(subdir, exist_ok=True)
        
        # Move the workflow file
        dest_path = os.path.join(subdir, wf)
        if not os.path.exists(dest_path):  # Don't overwrite existing files
            shutil.move(wf_path, dest_path)
    
    # Update READMEs with workflow lists
    for subcategory, workflows in workflow_mapping.items():
        readme_path = os.path.join(UTILITIES_DIR, subcategory, "README.md")
        
        # Read existing README or create new one
        if os.path.exists(readme_path):
            with open(readme_path, 'r', encoding='utf-8') as f:
                content = f.readlines()
            
            # Keep only the header part (first 5 lines)
            content = content[:5]
        else:
            content = [
                f"# {subcategory.replace('-', ' ').title()}\n\n",
                f"Workflows related to {subcategory.replace('-', ' ')}.\n\n",
                "## Workflows\n\n",
                "| Workflow | Description |\n",
                "|----------|-------------|\n"
            ]
        
        # Add workflow list
        with open(readme_path, 'w', encoding='utf-8') as f:
            f.writelines(content)
            for wf in sorted(workflows):
                # Extract a simple description from the filename
                desc = wf.replace('.json', '').replace('_', ' ').title()
                f.write(f"| `{wf}` | {desc} |\n")

def main():
    print("Reorganizing utilities workflows...")
    
    # Create the workflows directory if it doesn't exist
    os.makedirs(WORKFLOWS_DIR, exist_ok=True)
    
    # Move all JSON files from utilities root to workflows directory
    for f in os.listdir(UTILITIES_DIR):
        if f.endswith('.json') and os.path.isfile(os.path.join(UTILITIES_DIR, f)):
            shutil.move(
                os.path.join(UTILITIES_DIR, f),
                os.path.join(WORKFLOWS_DIR, f)
            )
    
    # Create subdirectories and move workflows
    create_subdirectories()
    move_workflows()
    
    print("Reorganization complete. Workflows have been moved to subdirectories based on their functionality.")
    print("Please review the categorization and make any necessary adjustments.")

if __name__ == "__main__":
    main()
