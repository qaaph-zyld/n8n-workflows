#!/usr/bin/env python3
"""
AI Integration Setup Script
One-click setup for complete AI/IDE workflow integration.
"""

import subprocess
import sys
import json
from pathlib import Path
import os

def run_command(cmd, cwd=None):
    """Run shell command and return result."""
    try:
        result = subprocess.run(cmd, shell=True, cwd=cwd, capture_output=True, text=True)
        return result.returncode == 0, result.stdout, result.stderr
    except Exception as e:
        return False, "", str(e)

def setup_ai_integration():
    """Complete setup for AI/IDE integration."""
    print("🚀 Setting up N8N Workflows AI/IDE Integration...")
    
    # Step 1: Generate workflows API
    print("\n📊 Step 1: Generating workflows API...")
    success, stdout, stderr = run_command("python generate_workflows_api.py . workflows.json")
    if success:
        print("✅ Workflows API generated successfully")
    else:
        print(f"❌ Failed to generate workflows API: {stderr}")
        return False
    
    # Step 2: Generate search index
    print("\n🔍 Step 2: Generating search index...")
    success, stdout, stderr = run_command("python search_index_generator.py")
    if success:
        print("✅ Search index generated successfully")
    else:
        print(f"❌ Failed to generate search index: {stderr}")
    
    # Step 3: Test CLI tool
    print("\n🛠️ Step 3: Testing CLI tool...")
    success, stdout, stderr = run_command("python n8n_workflow_finder.py --stats")
    if success:
        print("✅ CLI tool working correctly")
        print(stdout.strip())
    else:
        print(f"❌ CLI tool test failed: {stderr}")
    
    # Step 4: Test semantic search
    print("\n🧠 Step 4: Testing semantic search...")
    success, stdout, stderr = run_command('python simple_semantic_search.py "automation" --limit 2')
    if success:
        print("✅ Semantic search working correctly")
    else:
        print(f"❌ Semantic search test failed: {stderr}")
    
    # Step 5: Generate analysis report
    print("\n📈 Step 5: Generating analysis report...")
    success, stdout, stderr = run_command("python ai_workflow_analyzer.py --generate-report")
    if success:
        print("✅ Analysis report generated")
    else:
        print(f"❌ Failed to generate analysis report: {stderr}")
    
    # Step 6: Create example project analysis
    print("\n📋 Step 6: Creating example project analysis...")
    example_project = {
        "description": "E-commerce platform with customer management and automated marketing",
        "tech_stack": ["nodejs", "react", "stripe", "mongodb"],
        "use_cases": ["ecommerce", "lead_generation", "automation"],
        "industry": "ecommerce"
    }
    
    with open('example_project_context.json', 'w') as f:
        json.dump(example_project, f, indent=2)
    
    success, stdout, stderr = run_command("python project_analyzer.py . --output example_recommendations.md")
    if success:
        print("✅ Example project analysis completed")
    else:
        print(f"❌ Project analysis failed: {stderr}")
    
    print("\n🎉 AI/IDE Integration Setup Complete!")
    print("\n📚 Available Tools:")
    print("  • CLI Search: python n8n_workflow_finder.py --search 'your query'")
    print("  • Semantic Search: python simple_semantic_search.py 'your query'")
    print("  • Project Analysis: python project_analyzer.py /path/to/project")
    print("  • REST API: python api_server.py (then visit http://localhost:8000)")
    print("  • Search Interface: Open n8n-docs/search_index.html")
    
    print("\n🔧 Integration Examples:")
    print("  • Search workflows: n8n_workflow_finder.py --use-case lead_generation")
    print("  • Get integration code: n8n_workflow_finder.py --integration-guide WORKFLOW_ID --framework python")
    print("  • Analyze project: python project_analyzer.py /path/to/your/project")
    
    return True

if __name__ == '__main__':
    setup_ai_integration()
