#!/usr/bin/env python3
"""
N8N Workflows API Generator
Generates a comprehensive JSON API for AI/IDE integration with rich metadata.
"""

import json
import os
import re
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Set, Optional
import hashlib

# Semantic tag mappings
USE_CASE_KEYWORDS = {
    'lead_generation': ['lead', 'prospect', 'contact', 'customer', 'crm', 'sales'],
    'data_sync': ['sync', 'import', 'export', 'transfer', 'migrate', 'backup'],
    'notification': ['notify', 'alert', 'email', 'sms', 'slack', 'teams'],
    'reporting': ['report', 'analytics', 'dashboard', 'metrics', 'kpi'],
    'automation': ['automate', 'schedule', 'trigger', 'workflow', 'process'],
    'integration': ['api', 'webhook', 'connect', 'integrate', 'bridge'],
    'data_transformation': ['transform', 'convert', 'parse', 'format', 'clean'],
    'monitoring': ['monitor', 'check', 'status', 'health', 'uptime'],
    'content_management': ['content', 'cms', 'blog', 'publish', 'media'],
    'ecommerce': ['shop', 'order', 'product', 'payment', 'cart', 'inventory']
}

INDUSTRY_KEYWORDS = {
    'marketing': ['marketing', 'campaign', 'social', 'seo', 'ads', 'mailchimp'],
    'sales': ['sales', 'crm', 'lead', 'deal', 'pipeline', 'hubspot'],
    'ecommerce': ['shopify', 'woocommerce', 'stripe', 'paypal', 'order'],
    'hr': ['hr', 'employee', 'recruitment', 'hiring', 'bamboohr'],
    'finance': ['finance', 'accounting', 'invoice', 'payment', 'quickbooks'],
    'support': ['support', 'ticket', 'zendesk', 'helpdesk', 'customer'],
    'development': ['github', 'gitlab', 'deploy', 'ci', 'cd', 'docker'],
    'productivity': ['calendar', 'task', 'project', 'notion', 'airtable']
}

COMPLEXITY_INDICATORS = {
    'simple': ['manual', 'trigger', 'webhook', 'single'],
    'moderate': ['conditional', 'loop', 'transform', 'multiple'],
    'advanced': ['ai', 'langchain', 'complex', 'enterprise', 'custom']
}

class WorkflowAnalyzer:
    def __init__(self, repo_path: str):
        self.repo_path = Path(repo_path)
        self.workflows_data = []
        
    def analyze_workflow(self, file_path: Path) -> Optional[Dict]:
        """Analyze a single workflow file and extract metadata."""
        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                workflow = json.load(f)
            
            # Extract basic metadata
            metadata = {
                'id': self._generate_id(file_path),
                'name': workflow.get('name', file_path.stem),
                'description': self._extract_description(workflow),
                'file_path': str(file_path.relative_to(self.repo_path)),
                'category': self._extract_category(file_path),
                'subcategory': self._extract_subcategory(file_path),
                'nodes': self._extract_nodes(workflow),
                'node_count': len(workflow.get('nodes', [])),
                'tags': self._generate_tags(workflow, file_path),
                'complexity': self._assess_complexity(workflow),
                'prerequisites': self._extract_prerequisites(workflow),
                'use_cases': self._extract_use_cases(workflow, file_path),
                'industry': self._extract_industry(workflow, file_path),
                'estimated_setup_time': self._estimate_setup_time(workflow),
                'last_modified': self._get_last_modified(file_path),
                'file_size_bytes': file_path.stat().st_size,
                'has_credentials': self._has_credentials(workflow),
                'has_webhooks': self._has_webhooks(workflow),
                'has_ai_nodes': self._has_ai_nodes(workflow),
                'integration_examples': self._generate_integration_examples(workflow)
            }
            
            return metadata
            
        except Exception as e:
            print(f"Error analyzing {file_path}: {e}")
            return None
    
    def _generate_id(self, file_path: Path) -> str:
        """Generate unique ID for workflow."""
        return hashlib.md5(str(file_path).encode()).hexdigest()[:12]
    
    def _extract_description(self, workflow: Dict) -> str:
        """Extract or generate workflow description."""
        # Try workflow meta description first
        if 'meta' in workflow and 'description' in workflow['meta']:
            return workflow['meta']['description']
        
        # Try sticky notes for descriptions
        nodes = workflow.get('nodes', [])
        for node in nodes:
            if node.get('type') == 'n8n-nodes-base.stickyNote':
                content = node.get('parameters', {}).get('content', '')
                if content and len(content) > 20:
                    # Extract first meaningful line
                    lines = content.split('\n')
                    for line in lines:
                        clean_line = re.sub(r'[#*\-\s]+', ' ', line).strip()
                        if len(clean_line) > 20:
                            return clean_line[:200] + ('...' if len(clean_line) > 200 else '')
        
        # Fallback to workflow name or generate from nodes
        name = workflow.get('name', 'Unnamed Workflow')
        nodes_summary = self._summarize_nodes(workflow)
        return f"{name} - {nodes_summary}"
    
    def _extract_category(self, file_path: Path) -> str:
        """Extract category from file path."""
        parts = file_path.parts
        for i, part in enumerate(parts):
            if part == 'n8n-docs' and i + 1 < len(parts):
                category = parts[i + 1]
                # Remove number prefix if present
                return re.sub(r'^\d+-', '', category)
        return 'uncategorized'
    
    def _extract_subcategory(self, file_path: Path) -> str:
        """Extract subcategory from file path."""
        parts = file_path.parts
        for i, part in enumerate(parts):
            if part == 'n8n-docs' and i + 2 < len(parts):
                return parts[i + 2]
        return 'general'
    
    def _extract_nodes(self, workflow: Dict) -> List[str]:
        """Extract unique node types from workflow."""
        nodes = workflow.get('nodes', [])
        node_types = set()
        
        for node in nodes:
            node_type = node.get('type', '')
            if node_type and not node_type.startswith('n8n-nodes-base.stickyNote'):
                # Clean up node type names
                clean_type = node_type.replace('n8n-nodes-base.', '').replace('@n8n/n8n-nodes-langchain.', 'langchain.')
                node_types.add(clean_type)
        
        return sorted(list(node_types))
    
    def _generate_tags(self, workflow: Dict, file_path: Path) -> List[str]:
        """Generate semantic tags based on content analysis."""
        tags = set()
        
        # Analyze workflow content
        content = json.dumps(workflow).lower()
        file_content = str(file_path).lower()
        
        # Add use case tags
        for use_case, keywords in USE_CASE_KEYWORDS.items():
            if any(keyword in content or keyword in file_content for keyword in keywords):
                tags.add(use_case)
        
        # Add industry tags
        for industry, keywords in INDUSTRY_KEYWORDS.items():
            if any(keyword in content or keyword in file_content for keyword in keywords):
                tags.add(industry)
        
        # Add technical tags based on nodes
        nodes = self._extract_nodes(workflow)
        if any('webhook' in node.lower() for node in nodes):
            tags.add('webhook_based')
        if any('ai' in node.lower() or 'langchain' in node.lower() for node in nodes):
            tags.add('ai_powered')
        if any('http' in node.lower() or 'api' in node.lower() for node in nodes):
            tags.add('api_integration')
        
        return sorted(list(tags))
    
    def _assess_complexity(self, workflow: Dict) -> str:
        """Assess workflow complexity based on structure."""
        nodes = workflow.get('nodes', [])
        node_count = len(nodes)
        
        # Count complex node types
        complex_nodes = 0
        for node in nodes:
            node_type = node.get('type', '').lower()
            if any(indicator in node_type for indicator in ['langchain', 'ai', 'code', 'function']):
                complex_nodes += 1
        
        # Analyze content for complexity indicators
        content = json.dumps(workflow).lower()
        
        if complex_nodes > 2 or node_count > 15:
            return 'advanced'
        elif any(keyword in content for keyword in COMPLEXITY_INDICATORS['advanced']):
            return 'advanced'
        elif complex_nodes > 0 or node_count > 8:
            return 'moderate'
        elif any(keyword in content for keyword in COMPLEXITY_INDICATORS['moderate']):
            return 'moderate'
        else:
            return 'simple'
    
    def _extract_prerequisites(self, workflow: Dict) -> List[str]:
        """Extract required credentials and APIs."""
        prerequisites = set()
        
        nodes = workflow.get('nodes', [])
        for node in nodes:
            # Check credentials
            credentials = node.get('credentials', {})
            for cred_type in credentials.keys():
                if 'api' in cred_type.lower():
                    service = cred_type.replace('Api', '').replace('OAuth2', '').replace('api', '')
                    prerequisites.add(f"{service} API")
                else:
                    prerequisites.add(f"{cred_type} credentials")
            
            # Check for specific service requirements
            node_type = node.get('type', '').lower()
            if 'google' in node_type:
                prerequisites.add('Google API')
            elif 'slack' in node_type:
                prerequisites.add('Slack API')
            elif 'webhook' in node_type:
                prerequisites.add('Webhook endpoint')
        
        return sorted(list(prerequisites))
    
    def _extract_use_cases(self, workflow: Dict, file_path: Path) -> List[str]:
        """Extract specific use cases from workflow."""
        use_cases = []
        content = json.dumps(workflow).lower()
        file_content = str(file_path).lower()
        
        for use_case, keywords in USE_CASE_KEYWORDS.items():
            if any(keyword in content or keyword in file_content for keyword in keywords):
                use_cases.append(use_case)
        
        return use_cases
    
    def _extract_industry(self, workflow: Dict, file_path: Path) -> List[str]:
        """Extract industry applications."""
        industries = []
        content = json.dumps(workflow).lower()
        file_content = str(file_path).lower()
        
        for industry, keywords in INDUSTRY_KEYWORDS.items():
            if any(keyword in content or keyword in file_content for keyword in keywords):
                industries.append(industry)
        
        return industries
    
    def _estimate_setup_time(self, workflow: Dict) -> str:
        """Estimate setup time based on complexity."""
        complexity = self._assess_complexity(workflow)
        node_count = len(workflow.get('nodes', []))
        has_creds = self._has_credentials(workflow)
        
        if complexity == 'simple' and not has_creds:
            return '2-5 minutes'
        elif complexity == 'simple' and has_creds:
            return '5-10 minutes'
        elif complexity == 'moderate':
            return '10-20 minutes'
        else:
            return '20-45 minutes'
    
    def _get_last_modified(self, file_path: Path) -> str:
        """Get last modified timestamp."""
        try:
            timestamp = file_path.stat().st_mtime
            return datetime.fromtimestamp(timestamp).isoformat()
        except:
            return datetime.now().isoformat()
    
    def _has_credentials(self, workflow: Dict) -> bool:
        """Check if workflow requires credentials."""
        nodes = workflow.get('nodes', [])
        return any(node.get('credentials') for node in nodes)
    
    def _has_webhooks(self, workflow: Dict) -> bool:
        """Check if workflow uses webhooks."""
        nodes = workflow.get('nodes', [])
        return any('webhook' in node.get('type', '').lower() for node in nodes)
    
    def _has_ai_nodes(self, workflow: Dict) -> bool:
        """Check if workflow uses AI/LangChain nodes."""
        nodes = workflow.get('nodes', [])
        return any('langchain' in node.get('type', '').lower() or 'ai' in node.get('type', '').lower() for node in nodes)
    
    def _summarize_nodes(self, workflow: Dict) -> str:
        """Generate a summary of workflow nodes."""
        nodes = self._extract_nodes(workflow)
        if not nodes:
            return "Basic workflow"
        
        # Group similar nodes
        node_summary = []
        if any('google' in node.lower() for node in nodes):
            node_summary.append('Google services')
        if any('webhook' in node.lower() for node in nodes):
            node_summary.append('webhooks')
        if any('langchain' in node.lower() for node in nodes):
            node_summary.append('AI/LangChain')
        if any('http' in node.lower() for node in nodes):
            node_summary.append('HTTP requests')
        
        if node_summary:
            return f"Integrates {', '.join(node_summary)}"
        else:
            return f"Uses {', '.join(nodes[:3])}" + ('...' if len(nodes) > 3 else '')
    
    def _generate_integration_examples(self, workflow: Dict) -> Dict[str, str]:
        """Generate basic integration examples."""
        examples = {}
        
        # Node.js example
        examples['nodejs'] = f'''
// Import and execute workflow
const n8n = require('n8n');

async function executeWorkflow() {{
    const workflow = await n8n.loadWorkflow('{workflow.get("name", "workflow")}');
    const result = await workflow.execute({{
        // Add your input data here
    }});
    return result;
}}
'''
        
        # Python example
        examples['python'] = f'''
# Execute workflow via n8n API
import requests

def execute_workflow(data):
    response = requests.post(
        'http://localhost:5678/webhook/{workflow.get("name", "workflow").lower().replace(" ", "-")}',
        json=data
    )
    return response.json()
'''
        
        # cURL example
        examples['curl'] = f'''
# Execute workflow via webhook
curl -X POST \\
  http://localhost:5678/webhook/{workflow.get("name", "workflow").lower().replace(" ", "-")} \\
  -H "Content-Type: application/json" \\
  -d '{{"key": "value"}}'
'''
        
        return examples

def find_workflow_files(repo_path: Path) -> List[Path]:
    """Find all workflow JSON files in the repository."""
    workflow_files = []
    
    # Search in both n8n-docs and n8n-workflows directories
    search_dirs = ['n8n-docs', 'n8n-workflows', 'workflows']
    
    for search_dir in search_dirs:
        search_path = repo_path / search_dir
        if search_path.exists():
            for json_file in search_path.rglob('*.json'):
                # Skip non-workflow files
                if any(skip in str(json_file).lower() for skip in ['package.json', 'config.json', 'settings.json']):
                    continue
                workflow_files.append(json_file)
    
    return workflow_files

def generate_api_index(repo_path: str, output_file: str = 'workflows.json'):
    """Generate comprehensive workflows API index."""
    analyzer = WorkflowAnalyzer(repo_path)
    repo_path_obj = Path(repo_path)
    
    print(f"Scanning for workflow files in {repo_path}...")
    workflow_files = find_workflow_files(repo_path_obj)
    print(f"Found {len(workflow_files)} workflow files")
    
    workflows_data = []
    
    for i, file_path in enumerate(workflow_files, 1):
        print(f"Analyzing {i}/{len(workflow_files)}: {file_path.name}")
        metadata = analyzer.analyze_workflow(file_path)
        if metadata:
            workflows_data.append(metadata)
    
    # Generate API structure
    api_data = {
        'metadata': {
            'generated_at': datetime.now().isoformat(),
            'total_workflows': len(workflows_data),
            'repository_path': repo_path,
            'version': '1.0.0',
            'api_version': 'v1'
        },
        'categories': list(set(w['category'] for w in workflows_data)),
        'tags': sorted(list(set(tag for w in workflows_data for tag in w['tags']))),
        'use_cases': sorted(list(set(uc for w in workflows_data for uc in w['use_cases']))),
        'industries': sorted(list(set(ind for w in workflows_data for ind in w['industry']))),
        'complexity_levels': ['simple', 'moderate', 'advanced'],
        'workflows': workflows_data,
        'statistics': {
            'by_category': {},
            'by_complexity': {},
            'by_use_case': {},
            'node_usage': {}
        }
    }
    
    # Generate statistics
    for workflow in workflows_data:
        # Category stats
        cat = workflow['category']
        api_data['statistics']['by_category'][cat] = api_data['statistics']['by_category'].get(cat, 0) + 1
        
        # Complexity stats
        comp = workflow['complexity']
        api_data['statistics']['by_complexity'][comp] = api_data['statistics']['by_complexity'].get(comp, 0) + 1
        
        # Use case stats
        for uc in workflow['use_cases']:
            api_data['statistics']['by_use_case'][uc] = api_data['statistics']['by_use_case'].get(uc, 0) + 1
        
        # Node usage stats
        for node in workflow['nodes']:
            api_data['statistics']['node_usage'][node] = api_data['statistics']['node_usage'].get(node, 0) + 1
    
    # Write API file
    output_path = repo_path_obj / output_file
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(api_data, f, indent=2, ensure_ascii=True)
    
    print(f"\n✅ Generated workflows API: {output_path}")
    print(f"📊 Total workflows: {len(workflows_data)}")
    print(f"📂 Categories: {len(api_data['categories'])}")
    print(f"🏷️ Unique tags: {len(api_data['tags'])}")
    print(f"💼 Use cases: {len(api_data['use_cases'])}")
    
    return api_data

if __name__ == '__main__':
    import sys
    
    repo_path = sys.argv[1] if len(sys.argv) > 1 else '.'
    output_file = sys.argv[2] if len(sys.argv) > 2 else 'workflows.json'
    
    generate_api_index(repo_path, output_file)
