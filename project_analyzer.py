#!/usr/bin/env python3
"""
Project Context Analyzer
Analyzes project codebases to recommend relevant n8n workflows.
"""

import json
import os
import re
from pathlib import Path
from typing import Dict, List, Set
from simple_semantic_search import SimpleSemanticSearch

class ProjectAnalyzer:
    def __init__(self, workflows_json_path: str = 'workflows.json'):
        self.search_engine = SimpleSemanticSearch(workflows_json_path)
        
    def analyze_project_directory(self, project_path: str) -> Dict:
        """Analyze a project directory and extract context."""
        project_path = Path(project_path)
        
        context = {
            'description': '',
            'tech_stack': [],
            'use_cases': [],
            'industry': '',
            'files_analyzed': [],
            'confidence': 0.0
        }
        
        # Analyze key files
        key_files = [
            'README.md', 'README.txt', 'package.json', 'requirements.txt',
            'setup.py', 'Dockerfile', 'docker-compose.yml', '.env.example'
        ]
        
        for file_name in key_files:
            file_path = project_path / file_name
            if file_path.exists():
                context['files_analyzed'].append(file_name)
                self._analyze_file(file_path, context)
        
        # Analyze source code files
        source_extensions = ['.py', '.js', '.ts', '.jsx', '.tsx', '.java', '.go', '.php']
        source_files = []
        
        for ext in source_extensions:
            source_files.extend(list(project_path.rglob(f'*{ext}'))[:10])  # Limit for performance
        
        for file_path in source_files:
            context['files_analyzed'].append(str(file_path.relative_to(project_path)))
            self._analyze_source_file(file_path, context)
        
        # Calculate confidence based on amount of data extracted
        context['confidence'] = min(
            (len(context['tech_stack']) * 0.2 + 
             len(context['use_cases']) * 0.3 + 
             (1.0 if context['description'] else 0.0) * 0.3 +
             (1.0 if context['industry'] else 0.0) * 0.2), 1.0
        )
        
        return context
    
    def _analyze_file(self, file_path: Path, context: Dict):
        """Analyze a specific file for project context."""
        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()
            
            if file_path.name.lower() in ['readme.md', 'readme.txt']:
                self._extract_from_readme(content, context)
            elif file_path.name == 'package.json':
                self._extract_from_package_json(content, context)
            elif file_path.name in ['requirements.txt', 'setup.py']:
                self._extract_from_python_deps(content, context)
            elif 'docker' in file_path.name.lower():
                self._extract_from_docker(content, context)
                
        except Exception as e:
            print(f"Error analyzing {file_path}: {e}")
    
    def _analyze_source_file(self, file_path: Path, context: Dict):
        """Analyze source code file for tech stack and patterns."""
        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()
            
            # Extract imports and dependencies
            if file_path.suffix in ['.py']:
                self._extract_python_patterns(content, context)
            elif file_path.suffix in ['.js', '.ts', '.jsx', '.tsx']:
                self._extract_javascript_patterns(content, context)
                
        except Exception as e:
            print(f"Error analyzing source {file_path}: {e}")
    
    def _extract_from_readme(self, content: str, context: Dict):
        """Extract information from README files."""
        lines = content.split('\n')
        
        # Look for project description (usually first few paragraphs)
        description_lines = []
        for line in lines[:20]:  # First 20 lines
            clean_line = re.sub(r'[#*\-\s]+', ' ', line).strip()
            if len(clean_line) > 20 and not clean_line.startswith('http'):
                description_lines.append(clean_line)
                if len(description_lines) >= 3:
                    break
        
        if description_lines:
            context['description'] = ' '.join(description_lines)
        
        # Extract tech stack mentions
        content_lower = content.lower()
        tech_keywords = [
            'react', 'vue', 'angular', 'express', 'fastapi', 'django', 'flask',
            'nodejs', 'python', 'java', 'go', 'php', 'docker', 'kubernetes',
            'aws', 'azure', 'gcp', 'mongodb', 'postgresql', 'redis', 'stripe'
        ]
        
        for tech in tech_keywords:
            if tech in content_lower:
                context['tech_stack'].append(tech)
        
        # Extract use cases and industry
        self._extract_use_cases_from_text(content, context)
        self._extract_industry_from_text(content, context)
    
    def _extract_from_package_json(self, content: str, context: Dict):
        """Extract information from package.json."""
        try:
            package_data = json.loads(content)
            
            # Extract description
            if 'description' in package_data and not context['description']:
                context['description'] = package_data['description']
            
            # Extract dependencies
            deps = {}
            deps.update(package_data.get('dependencies', {}))
            deps.update(package_data.get('devDependencies', {}))
            
            # Map dependencies to tech stack
            dep_mapping = {
                'react': 'react', 'vue': 'vue', 'angular': 'angular',
                'express': 'express', 'fastify': 'fastify', 'koa': 'koa',
                'next': 'nextjs', 'nuxt': 'nuxtjs', 'gatsby': 'gatsby',
                'stripe': 'stripe', 'axios': 'http_client', 'socket.io': 'websockets'
            }
            
            for dep in deps.keys():
                for pattern, tech in dep_mapping.items():
                    if pattern in dep.lower():
                        context['tech_stack'].append(tech)
                        
        except json.JSONDecodeError:
            pass
    
    def _extract_from_python_deps(self, content: str, context: Dict):
        """Extract information from Python dependency files."""
        content_lower = content.lower()
        
        python_mapping = {
            'fastapi': 'fastapi', 'django': 'django', 'flask': 'flask',
            'requests': 'http_client', 'aiohttp': 'async_http',
            'sqlalchemy': 'orm', 'pymongo': 'mongodb',
            'redis': 'redis', 'celery': 'task_queue',
            'stripe': 'stripe', 'boto3': 'aws'
        }
        
        for pattern, tech in python_mapping.items():
            if pattern in content_lower:
                context['tech_stack'].append(tech)
    
    def _extract_javascript_patterns(self, content: str, context: Dict):
        """Extract patterns from JavaScript/TypeScript files."""
        content_lower = content.lower()
        
        # Look for API calls and integrations
        if 'fetch(' in content or 'axios.' in content:
            context['use_cases'].append('api_integration')
        
        if 'webhook' in content_lower:
            context['use_cases'].append('webhook_based')
        
        # Look for specific service integrations
        services = ['stripe', 'paypal', 'shopify', 'google', 'facebook', 'twitter']
        for service in services:
            if service in content_lower:
                context['tech_stack'].append(service)
    
    def _extract_python_patterns(self, content: str, context: Dict):
        """Extract patterns from Python files."""
        content_lower = content.lower()
        
        # Look for common patterns
        if 'requests.' in content or 'httpx.' in content:
            context['use_cases'].append('api_integration')
        
        if 'schedule' in content_lower or 'cron' in content_lower:
            context['use_cases'].append('automation')
        
        if 'pandas' in content_lower or 'dataframe' in content_lower:
            context['use_cases'].append('data_transformation')
    
    def _extract_use_cases_from_text(self, text: str, context: Dict):
        """Extract use cases from text content."""
        text_lower = text.lower()
        
        use_case_patterns = {
            'lead_generation': ['lead', 'prospect', 'customer acquisition', 'sales'],
            'ecommerce': ['shop', 'store', 'order', 'product', 'cart', 'payment'],
            'automation': ['automate', 'schedule', 'trigger', 'workflow'],
            'data_sync': ['sync', 'import', 'export', 'migrate', 'backup'],
            'notification': ['notify', 'alert', 'email', 'sms', 'notification'],
            'reporting': ['report', 'analytics', 'dashboard', 'metrics']
        }
        
        for use_case, patterns in use_case_patterns.items():
            if any(pattern in text_lower for pattern in patterns):
                context['use_cases'].append(use_case)
    
    def _extract_industry_from_text(self, text: str, context: Dict):
        """Extract industry from text content."""
        text_lower = text.lower()
        
        industry_patterns = {
            'ecommerce': ['ecommerce', 'e-commerce', 'online store', 'shop'],
            'marketing': ['marketing', 'campaign', 'social media', 'seo'],
            'finance': ['finance', 'fintech', 'banking', 'payment'],
            'healthcare': ['health', 'medical', 'patient', 'clinic'],
            'education': ['education', 'learning', 'student', 'course'],
            'real_estate': ['real estate', 'property', 'rental', 'listing']
        }
        
        for industry, patterns in industry_patterns.items():
            if any(pattern in text_lower for pattern in patterns):
                context['industry'] = industry
                break
    
    def get_workflow_recommendations(self, project_path: str) -> Dict:
        """Get workflow recommendations for a project."""
        context = self.analyze_project_directory(project_path)
        recommendations = self.search_engine.recommend_by_context(context)
        
        return {
            'project_context': context,
            'recommendations': [
                {
                    'workflow': workflow,
                    'relevance_score': score,
                    'integration_reason': self._explain_recommendation(workflow, context)
                }
                for workflow, score in recommendations
            ]
        }
    
    def _explain_recommendation(self, workflow: Dict, context: Dict) -> str:
        """Explain why a workflow is recommended."""
        reasons = []
        
        # Tech stack matches
        workflow_nodes = [node.lower() for node in workflow.get('nodes', [])]
        for tech in context['tech_stack']:
            if any(tech.lower() in node for node in workflow_nodes):
                reasons.append(f"Integrates with {tech}")
        
        # Use case matches
        for uc in context['use_cases']:
            if uc in workflow.get('use_cases', []):
                reasons.append(f"Supports {uc.replace('_', ' ')}")
        
        # Industry match
        if context['industry'] and context['industry'] in workflow.get('industry', []):
            reasons.append(f"Relevant for {context['industry']} industry")
        
        return '; '.join(reasons) if reasons else 'General compatibility'

def main():
    """CLI interface for project analysis."""
    import argparse
    
    parser = argparse.ArgumentParser(description='Analyze project for workflow recommendations')
    parser.add_argument('project_path', help='Path to project directory')
    parser.add_argument('--output', '-o', help='Output file for recommendations')
    parser.add_argument('--format', choices=['json', 'markdown'], default='markdown', help='Output format')
    
    args = parser.parse_args()
    
    analyzer = ProjectAnalyzer()
    result = analyzer.get_workflow_recommendations(args.project_path)
    
    if args.format == 'json':
        output = json.dumps(result, indent=2)
    else:
        # Generate markdown report
        context = result['project_context']
        recommendations = result['recommendations']
        
        report_parts = [
            f"# Workflow Recommendations for {Path(args.project_path).name}",
            f"**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M')}",
            f"**Analysis Confidence:** {context['confidence']:.1%}",
            "",
            "## Project Analysis",
            f"**Description:** {context['description'] or 'Not detected'}",
            f"**Tech Stack:** {', '.join(context['tech_stack']) or 'Not detected'}",
            f"**Use Cases:** {', '.join(context['use_cases']) or 'Not detected'}",
            f"**Industry:** {context['industry'] or 'Not detected'}",
            f"**Files Analyzed:** {len(context['files_analyzed'])}",
            "",
            "## Recommended Workflows",
            ""
        ]
        
        for i, rec in enumerate(recommendations[:10], 1):
            workflow = rec['workflow']
            report_parts.extend([
                f"### {i}. {workflow['name']}",
                f"**Relevance:** {rec['relevance_score']:.3f}",
                f"**Reason:** {rec['integration_reason']}",
                f"**Complexity:** {workflow['complexity']}",
                f"**Setup Time:** {workflow.get('estimated_setup_time', 'Unknown')}",
                f"**Description:** {workflow['description']}",
                f"**File:** `{workflow['file_path']}`",
                ""
            ])
        
        output = '\n'.join(report_parts)
    
    if args.output:
        with open(args.output, 'w', encoding='utf-8') as f:
            f.write(output)
        print(f"📄 Recommendations saved to {args.output}")
    else:
        print(output)

if __name__ == '__main__':
    main()
