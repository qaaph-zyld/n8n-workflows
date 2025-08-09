#!/usr/bin/env python3
"""
N8N Workflow Finder CLI Tool
Command-line interface for discovering and integrating n8n workflows.
"""

import json
import argparse
import sys
from pathlib import Path
from typing import List, Dict, Optional
import re
from datetime import datetime

class WorkflowFinder:
    def __init__(self, workflows_json_path: str = 'workflows.json'):
        self.workflows_json_path = Path(workflows_json_path)
        self.workflows_data = self._load_workflows()
    
    def _load_workflows(self) -> Dict:
        """Load workflows data from JSON file."""
        try:
            with open(self.workflows_json_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except FileNotFoundError:
            print(f"❌ Error: {self.workflows_json_path} not found. Run generate_workflows_api.py first.")
            sys.exit(1)
        except json.JSONDecodeError as e:
            print(f"❌ Error: Invalid JSON in {self.workflows_json_path}: {e}")
            sys.exit(1)
    
    def search(self, 
               query: Optional[str] = None,
               use_case: Optional[str] = None,
               industry: Optional[str] = None,
               complexity: Optional[str] = None,
               nodes: Optional[List[str]] = None,
               category: Optional[str] = None,
               has_ai: Optional[bool] = None,
               has_webhooks: Optional[bool] = None,
               limit: int = 10) -> List[Dict]:
        """Search workflows based on criteria."""
        
        workflows = self.workflows_data.get('workflows', [])
        results = []
        
        for workflow in workflows:
            score = 0
            
            # Text search in name and description
            if query:
                query_lower = query.lower()
                if query_lower in workflow.get('name', '').lower():
                    score += 10
                if query_lower in workflow.get('description', '').lower():
                    score += 5
                # Search in tags and use cases
                if any(query_lower in tag.lower() for tag in workflow.get('tags', [])):
                    score += 8
                if any(query_lower in uc.lower() for uc in workflow.get('use_cases', [])):
                    score += 8
            
            # Use case filter
            if use_case and use_case.lower() not in [uc.lower() for uc in workflow.get('use_cases', [])]:
                continue
            
            # Industry filter
            if industry and industry.lower() not in [ind.lower() for ind in workflow.get('industry', [])]:
                continue
            
            # Complexity filter
            if complexity and workflow.get('complexity', '').lower() != complexity.lower():
                continue
            
            # Category filter
            if category and workflow.get('category', '').lower() != category.lower():
                continue
            
            # Node filter
            if nodes:
                workflow_nodes = [node.lower() for node in workflow.get('nodes', [])]
                if not any(node.lower() in workflow_nodes for node in nodes):
                    continue
            
            # AI nodes filter
            if has_ai is not None and workflow.get('has_ai_nodes', False) != has_ai:
                continue
            
            # Webhooks filter
            if has_webhooks is not None and workflow.get('has_webhooks', False) != has_webhooks:
                continue
            
            # Add to results with score
            workflow['_search_score'] = score if query else 1
            results.append(workflow)
        
        # Sort by score (if query provided) or by name
        if query:
            results.sort(key=lambda x: x['_search_score'], reverse=True)
        else:
            results.sort(key=lambda x: x.get('name', ''))
        
        return results[:limit]
    
    def get_integration_guide(self, workflow_id: str, framework: str = 'nodejs') -> str:
        """Get integration guide for a specific workflow."""
        workflow = self._find_workflow_by_id(workflow_id)
        if not workflow:
            return f"❌ Workflow with ID {workflow_id} not found."
        
        examples = workflow.get('integration_examples', {})
        if framework in examples:
            return examples[framework]
        
        # Generate basic integration guide
        name = workflow.get('name', 'workflow')
        webhook_name = name.lower().replace(' ', '-').replace('_', '-')
        
        guides = {
            'nodejs': f'''
// {name} Integration Guide
const axios = require('axios');

async function execute{name.replace(' ', '')}(data) {{
    try {{
        const response = await axios.post(
            'http://localhost:5678/webhook/{webhook_name}',
            data,
            {{ headers: {{ 'Content-Type': 'application/json' }} }}
        );
        return response.data;
    }} catch (error) {{
        console.error('Workflow execution failed:', error.message);
        throw error;
    }}
}}

// Example usage:
// const result = await execute{name.replace(' ', '')}({{ key: 'value' }});
''',
            'python': f'''
# {name} Integration Guide
import requests
import json

def execute_{webhook_name.replace('-', '_')}(data):
    """Execute {name} workflow."""
    try:
        response = requests.post(
            'http://localhost:5678/webhook/{webhook_name}',
            json=data,
            headers={{'Content-Type': 'application/json'}}
        )
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        print(f"Workflow execution failed: {{e}}")
        raise

# Example usage:
# result = execute_{webhook_name.replace('-', '_')}({{"key": "value"}})
''',
            'curl': f'''
# {name} Integration Guide

# Execute workflow via webhook
curl -X POST \\
  http://localhost:5678/webhook/{webhook_name} \\
  -H "Content-Type: application/json" \\
  -d '{{"key": "value"}}'

# With authentication (if required)
curl -X POST \\
  http://localhost:5678/webhook/{webhook_name} \\
  -H "Content-Type: application/json" \\
  -H "Authorization: Bearer YOUR_TOKEN" \\
  -d '{{"key": "value"}}'
'''
        }
        
        return guides.get(framework, f"Integration guide for {framework} not available.")
    
    def _find_workflow_by_id(self, workflow_id: str) -> Optional[Dict]:
        """Find workflow by ID."""
        workflows = self.workflows_data.get('workflows', [])
        for workflow in workflows:
            if workflow.get('id') == workflow_id:
                return workflow
        return None
    
    def list_categories(self) -> List[str]:
        """List all available categories."""
        return self.workflows_data.get('categories', [])
    
    def list_use_cases(self) -> List[str]:
        """List all available use cases."""
        return self.workflows_data.get('use_cases', [])
    
    def list_industries(self) -> List[str]:
        """List all available industries."""
        return self.workflows_data.get('industries', [])
    
    def get_statistics(self) -> Dict:
        """Get repository statistics."""
        return self.workflows_data.get('statistics', {})

def format_workflow_result(workflow: Dict, show_details: bool = False) -> str:
    """Format workflow for display."""
    name = workflow.get('name', 'Unnamed')
    description = workflow.get('description', 'No description')
    category = workflow.get('category', 'uncategorized')
    complexity = workflow.get('complexity', 'unknown')
    setup_time = workflow.get('estimated_setup_time', 'unknown')
    
    # Truncate description
    if len(description) > 80:
        description = description[:77] + '...'
    
    result = f"""
🔧 {name}
   📝 {description}
   📂 {category} | ⚡ {complexity} | ⏱️ {setup_time}
   🆔 {workflow.get('id', 'unknown')}"""
    
    if show_details:
        tags = ', '.join(workflow.get('tags', []))
        nodes = ', '.join(workflow.get('nodes', [])[:5])
        if len(workflow.get('nodes', [])) > 5:
            nodes += '...'
        
        result += f"""
   🏷️ Tags: {tags}
   🔗 Nodes: {nodes}
   📁 Path: {workflow.get('file_path', 'unknown')}"""
    
    return result

def main():
    parser = argparse.ArgumentParser(
        description='Find and integrate n8n workflows',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog='''
Examples:
  n8n-workflow-finder --search "google sheets automation"
  n8n-workflow-finder --use-case lead_generation --complexity simple
  n8n-workflow-finder --nodes googleSheets webhook --industry marketing
  n8n-workflow-finder --category utilities --limit 5
  n8n-workflow-finder --list-categories
  n8n-workflow-finder --integration-guide WORKFLOW_ID --framework python
        '''
    )
    
    # Search options
    parser.add_argument('--search', '-s', help='Search query for workflow name/description')
    parser.add_argument('--use-case', '-u', help='Filter by use case')
    parser.add_argument('--industry', '-i', help='Filter by industry')
    parser.add_argument('--complexity', '-c', choices=['simple', 'moderate', 'advanced'], help='Filter by complexity')
    parser.add_argument('--category', help='Filter by category')
    parser.add_argument('--nodes', nargs='+', help='Filter by node types (space-separated)')
    parser.add_argument('--has-ai', action='store_true', help='Filter workflows with AI nodes')
    parser.add_argument('--has-webhooks', action='store_true', help='Filter workflows with webhooks')
    parser.add_argument('--limit', '-l', type=int, default=10, help='Limit number of results (default: 10)')
    
    # Display options
    parser.add_argument('--details', '-d', action='store_true', help='Show detailed information')
    parser.add_argument('--json', action='store_true', help='Output results as JSON')
    
    # Info commands
    parser.add_argument('--list-categories', action='store_true', help='List all categories')
    parser.add_argument('--list-use-cases', action='store_true', help='List all use cases')
    parser.add_argument('--list-industries', action='store_true', help='List all industries')
    parser.add_argument('--stats', action='store_true', help='Show repository statistics')
    
    # Integration
    parser.add_argument('--integration-guide', help='Get integration guide for workflow ID')
    parser.add_argument('--framework', default='nodejs', choices=['nodejs', 'python', 'curl'], 
                       help='Framework for integration guide (default: nodejs)')
    
    # Configuration
    parser.add_argument('--workflows-json', default='workflows.json', help='Path to workflows.json file')
    
    args = parser.parse_args()
    
    # Initialize finder
    finder = WorkflowFinder(args.workflows_json)
    
    # Handle info commands
    if args.list_categories:
        print("📂 Available Categories:")
        for cat in finder.list_categories():
            print(f"   • {cat}")
        return
    
    if args.list_use_cases:
        print("🎯 Available Use Cases:")
        for uc in finder.list_use_cases():
            print(f"   • {uc}")
        return
    
    if args.list_industries:
        print("🏢 Available Industries:")
        for ind in finder.list_industries():
            print(f"   • {ind}")
        return
    
    if args.stats:
        stats = finder.get_statistics()
        metadata = finder.workflows_data.get('metadata', {})
        print(f"📊 Repository Statistics:")
        print(f"   Total workflows: {metadata.get('total_workflows', 0)}")
        print(f"   Categories: {len(finder.list_categories())}")
        print(f"   Use cases: {len(finder.list_use_cases())}")
        print(f"   Industries: {len(finder.list_industries())}")
        print(f"   Generated: {metadata.get('generated_at', 'unknown')}")
        
        if 'by_complexity' in stats:
            print(f"\n   By Complexity:")
            for comp, count in stats['by_complexity'].items():
                print(f"     {comp}: {count}")
        return
    
    if args.integration_guide:
        guide = finder.get_integration_guide(args.integration_guide, args.framework)
        print(guide)
        return
    
    # Perform search
    results = finder.search(
        query=args.search,
        use_case=args.use_case,
        industry=args.industry,
        complexity=args.complexity,
        nodes=args.nodes,
        category=args.category,
        has_ai=args.has_ai if args.has_ai else None,
        has_webhooks=args.has_webhooks if args.has_webhooks else None,
        limit=args.limit
    )
    
    if args.json:
        # Clean up search scores for JSON output
        clean_results = []
        for result in results:
            clean_result = {k: v for k, v in result.items() if not k.startswith('_')}
            clean_results.append(clean_result)
        print(json.dumps(clean_results, indent=2))
        return
    
    # Display results
    if not results:
        print("❌ No workflows found matching your criteria.")
        print("\n💡 Try:")
        print("   • Broader search terms")
        print("   • Different use cases: --list-use-cases")
        print("   • Different categories: --list-categories")
        return
    
    print(f"🔍 Found {len(results)} workflow(s):")
    print("=" * 60)
    
    for i, workflow in enumerate(results, 1):
        print(f"{i}.{format_workflow_result(workflow, args.details)}")
        print()
    
    if len(results) == args.limit:
        print(f"💡 Showing first {args.limit} results. Use --limit to see more.")
    
    # Show integration hint for first result
    if results and not args.details:
        first_id = results[0].get('id')
        print(f"💻 Get integration guide: n8n-workflow-finder --integration-guide {first_id} --framework python")

if __name__ == '__main__':
    main()
