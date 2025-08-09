#!/usr/bin/env python3
"""
AI-Powered Workflow Analyzer
Advanced analysis and recommendation engine for n8n workflows.
"""

import json
import re
from typing import Dict, List, Tuple, Optional
from pathlib import Path
from datetime import datetime
import numpy as np
from collections import defaultdict

class AIWorkflowAnalyzer:
    def __init__(self, workflows_json_path: str = 'workflows.json'):
        self.workflows_data = self._load_workflows(workflows_json_path)
        self.workflows = self.workflows_data.get('workflows', [])
        
        # Build knowledge graphs
        self.dependency_graph = self._build_dependency_graph()
        self.similarity_matrix = self._build_similarity_matrix()
        self.use_case_patterns = self._extract_use_case_patterns()
    
    def _load_workflows(self, path: str) -> Dict:
        """Load workflows data."""
        try:
            with open(path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except FileNotFoundError:
            return {"workflows": []}
    
    def _build_dependency_graph(self) -> Dict[str, List[str]]:
        """Build workflow dependency graph based on shared nodes and data flow."""
        graph = defaultdict(list)
        
        # Group workflows by common node patterns
        node_groups = defaultdict(list)
        for workflow in self.workflows:
            nodes = set(workflow.get('nodes', []))
            for other_workflow in self.workflows:
                if workflow['id'] == other_workflow['id']:
                    continue
                
                other_nodes = set(other_workflow.get('nodes', []))
                overlap = len(nodes.intersection(other_nodes))
                
                # If significant overlap, consider them related
                if overlap >= 2:
                    graph[workflow['id']].append({
                        'workflow_id': other_workflow['id'],
                        'relationship': 'similar_nodes',
                        'strength': overlap / max(len(nodes), len(other_nodes))
                    })
        
        return dict(graph)
    
    def _build_similarity_matrix(self) -> np.ndarray:
        """Build workflow similarity matrix for recommendations."""
        n_workflows = len(self.workflows)
        similarity_matrix = np.zeros((n_workflows, n_workflows))
        
        for i, workflow1 in enumerate(self.workflows):
            for j, workflow2 in enumerate(self.workflows):
                if i != j:
                    similarity = self._calculate_workflow_similarity(workflow1, workflow2)
                    similarity_matrix[i][j] = similarity
        
        return similarity_matrix
    
    def _calculate_workflow_similarity(self, w1: Dict, w2: Dict) -> float:
        """Calculate similarity between two workflows."""
        score = 0.0
        
        # Category similarity
        if w1.get('category') == w2.get('category'):
            score += 0.3
        
        # Use case overlap
        use_cases1 = set(w1.get('use_cases', []))
        use_cases2 = set(w2.get('use_cases', []))
        if use_cases1 and use_cases2:
            overlap = len(use_cases1.intersection(use_cases2))
            score += 0.25 * (overlap / max(len(use_cases1), len(use_cases2)))
        
        # Node overlap
        nodes1 = set(w1.get('nodes', []))
        nodes2 = set(w2.get('nodes', []))
        if nodes1 and nodes2:
            overlap = len(nodes1.intersection(nodes2))
            score += 0.25 * (overlap / max(len(nodes1), len(nodes2)))
        
        # Tag overlap
        tags1 = set(w1.get('tags', []))
        tags2 = set(w2.get('tags', []))
        if tags1 and tags2:
            overlap = len(tags1.intersection(tags2))
            score += 0.2 * (overlap / max(len(tags1), len(tags2)))
        
        return score
    
    def _extract_use_case_patterns(self) -> Dict[str, Dict]:
        """Extract patterns for each use case."""
        patterns = defaultdict(lambda: {
            'common_nodes': defaultdict(int),
            'common_tags': defaultdict(int),
            'complexity_distribution': defaultdict(int),
            'typical_flow': []
        })
        
        for workflow in self.workflows:
            for use_case in workflow.get('use_cases', []):
                # Count common nodes
                for node in workflow.get('nodes', []):
                    patterns[use_case]['common_nodes'][node] += 1
                
                # Count common tags
                for tag in workflow.get('tags', []):
                    patterns[use_case]['common_tags'][tag] += 1
                
                # Track complexity
                complexity = workflow.get('complexity', 'unknown')
                patterns[use_case]['complexity_distribution'][complexity] += 1
        
        return dict(patterns)
    
    def analyze_project_requirements(self, project_context: Dict) -> Dict:
        """Analyze project and suggest workflow architecture."""
        description = project_context.get('description', '')
        tech_stack = project_context.get('tech_stack', [])
        goals = project_context.get('goals', [])
        
        analysis = {
            'recommended_workflows': [],
            'workflow_architecture': [],
            'integration_complexity': 'unknown',
            'estimated_setup_time': 'unknown',
            'required_credentials': set(),
            'suggested_flow': []
        }
        
        # Identify primary use cases from description
        identified_use_cases = self._identify_use_cases_from_text(description + ' ' + ' '.join(goals))
        
        # Find workflows for each use case
        for use_case in identified_use_cases:
            use_case_workflows = [w for w in self.workflows if use_case in w.get('use_cases', [])]
            
            # Score workflows based on tech stack compatibility
            scored_workflows = []
            for workflow in use_case_workflows[:10]:  # Limit for performance
                score = 0
                
                # Tech stack compatibility
                for tech in tech_stack:
                    if any(tech.lower() in node.lower() for node in workflow.get('nodes', [])):
                        score += 5
                
                # Complexity preference (prefer simpler for new projects)
                if workflow.get('complexity') == 'simple':
                    score += 3
                elif workflow.get('complexity') == 'moderate':
                    score += 1
                
                scored_workflows.append((workflow, score))
            
            # Get best workflow for this use case
            if scored_workflows:
                best_workflow = max(scored_workflows, key=lambda x: x[1])[0]
                analysis['recommended_workflows'].append({
                    'use_case': use_case,
                    'workflow': best_workflow,
                    'reason': f"Best match for {use_case} with your tech stack"
                })
        
        # Build suggested architecture
        if analysis['recommended_workflows']:
            analysis['workflow_architecture'] = self._suggest_workflow_architecture(
                analysis['recommended_workflows']
            )
            
            # Calculate overall complexity and setup time
            complexities = [w['workflow']['complexity'] for w in analysis['recommended_workflows']]
            analysis['integration_complexity'] = self._aggregate_complexity(complexities)
            analysis['estimated_setup_time'] = self._estimate_total_setup_time(
                analysis['recommended_workflows']
            )
            
            # Collect required credentials
            for rec in analysis['recommended_workflows']:
                analysis['required_credentials'].update(rec['workflow'].get('prerequisites', []))
        
        return analysis
    
    def _identify_use_cases_from_text(self, text: str) -> List[str]:
        """Identify use cases from project description."""
        text_lower = text.lower()
        identified = []
        
        use_case_keywords = {
            'lead_generation': ['lead', 'prospect', 'customer acquisition', 'sales funnel'],
            'data_sync': ['sync', 'synchronize', 'import', 'export', 'migrate', 'backup'],
            'notification': ['notify', 'alert', 'email', 'sms', 'notification', 'messaging'],
            'reporting': ['report', 'analytics', 'dashboard', 'metrics', 'kpi', 'tracking'],
            'automation': ['automate', 'schedule', 'trigger', 'workflow', 'process'],
            'integration': ['api', 'webhook', 'connect', 'integrate', 'third party'],
            'ecommerce': ['shop', 'store', 'order', 'product', 'cart', 'payment'],
            'content_management': ['content', 'cms', 'blog', 'publish', 'media'],
            'monitoring': ['monitor', 'check', 'status', 'health', 'uptime'],
            'data_transformation': ['transform', 'convert', 'parse', 'format', 'clean']
        }
        
        for use_case, keywords in use_case_keywords.items():
            if any(keyword in text_lower for keyword in keywords):
                identified.append(use_case)
        
        return identified
    
    def _suggest_workflow_architecture(self, recommended_workflows: List[Dict]) -> List[Dict]:
        """Suggest how workflows should be connected."""
        architecture = []
        
        # Group by logical flow
        data_workflows = []
        processing_workflows = []
        output_workflows = []
        
        for rec in recommended_workflows:
            workflow = rec['workflow']
            use_case = rec['use_case']
            
            if use_case in ['data_sync', 'lead_generation']:
                data_workflows.append(rec)
            elif use_case in ['data_transformation', 'automation']:
                processing_workflows.append(rec)
            elif use_case in ['notification', 'reporting']:
                output_workflows.append(rec)
        
        # Suggest flow
        if data_workflows:
            architecture.append({
                'stage': 'data_collection',
                'workflows': data_workflows,
                'description': 'Collect and import data from external sources'
            })
        
        if processing_workflows:
            architecture.append({
                'stage': 'processing',
                'workflows': processing_workflows,
                'description': 'Transform and process collected data'
            })
        
        if output_workflows:
            architecture.append({
                'stage': 'output',
                'workflows': output_workflows,
                'description': 'Deliver results via notifications or reports'
            })
        
        return architecture
    
    def _aggregate_complexity(self, complexities: List[str]) -> str:
        """Aggregate complexity levels."""
        if 'advanced' in complexities:
            return 'advanced'
        elif 'moderate' in complexities:
            return 'moderate'
        else:
            return 'simple'
    
    def _estimate_total_setup_time(self, recommended_workflows: List[Dict]) -> str:
        """Estimate total setup time for all workflows."""
        time_estimates = {
            'simple': 10,
            'moderate': 20,
            'advanced': 40
        }
        
        total_minutes = 0
        for rec in recommended_workflows:
            complexity = rec['workflow'].get('complexity', 'moderate')
            total_minutes += time_estimates.get(complexity, 20)
        
        if total_minutes < 30:
            return f"{total_minutes} minutes"
        elif total_minutes < 120:
            return f"{total_minutes // 60}h {total_minutes % 60}m"
        else:
            return f"{total_minutes // 60}+ hours"
    
    def generate_project_integration_guide(self, project_context: Dict) -> str:
        """Generate comprehensive integration guide for a project."""
        analysis = self.analyze_project_requirements(project_context)
        
        guide_parts = [
            "# N8N Workflow Integration Guide",
            f"**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M')}",
            "",
            "## Project Analysis",
            f"**Description:** {project_context.get('description', 'Not provided')}",
            f"**Tech Stack:** {', '.join(project_context.get('tech_stack', []))}",
            f"**Estimated Setup Time:** {analysis['estimated_setup_time']}",
            f"**Integration Complexity:** {analysis['integration_complexity']}",
            "",
            "## Recommended Workflows"
        ]
        
        for i, rec in enumerate(analysis['recommended_workflows'], 1):
            workflow = rec['workflow']
            guide_parts.extend([
                f"### {i}. {workflow['name']}",
                f"**Use Case:** {rec['use_case']}",
                f"**Complexity:** {workflow['complexity']}",
                f"**Description:** {workflow['description']}",
                f"**Nodes:** {', '.join(workflow['nodes'][:5])}{'...' if len(workflow['nodes']) > 5 else ''}",
                f"**File:** `{workflow['file_path']}`",
                ""
            ])
        
        # Add architecture suggestions
        if analysis['workflow_architecture']:
            guide_parts.extend([
                "## Suggested Architecture",
                ""
            ])
            
            for stage in analysis['workflow_architecture']:
                guide_parts.extend([
                    f"### {stage['stage'].title().replace('_', ' ')}",
                    stage['description'],
                    ""
                ])
                
                for rec in stage['workflows']:
                    guide_parts.append(f"- **{rec['workflow']['name']}** - {rec['reason']}")
                
                guide_parts.append("")
        
        # Add prerequisites
        if analysis['required_credentials']:
            guide_parts.extend([
                "## Required Setup",
                "Before implementing these workflows, ensure you have:",
                ""
            ])
            
            for cred in sorted(analysis['required_credentials']):
                guide_parts.append(f"- {cred}")
            
            guide_parts.append("")
        
        # Add integration examples
        guide_parts.extend([
            "## Integration Examples",
            "",
            "### Node.js Integration",
            "```javascript",
            "const axios = require('axios');",
            "",
            "// Execute workflow via webhook",
            "async function executeWorkflow(workflowName, data) {",
            "  const response = await axios.post(",
            "    `http://localhost:5678/webhook/${workflowName}`,",
            "    data,",
            "    { headers: { 'Content-Type': 'application/json' } }",
            "  );",
            "  return response.data;",
            "}",
            "```",
            "",
            "### Python Integration",
            "```python",
            "import requests",
            "",
            "def execute_workflow(workflow_name, data):",
            "    response = requests.post(",
            "        f'http://localhost:5678/webhook/{workflow_name}',",
            "        json=data",
            "    )",
            "    return response.json()",
            "```",
            ""
        ])
        
        return '\n'.join(guide_parts)
    
    def detect_workflow_patterns(self) -> Dict[str, any]:
        """Detect common patterns across workflows."""
        patterns = {
            'most_used_nodes': defaultdict(int),
            'common_combinations': defaultdict(int),
            'complexity_by_category': defaultdict(list),
            'setup_time_by_complexity': defaultdict(list),
            'credential_requirements': defaultdict(int)
        }
        
        for workflow in self.workflows:
            # Count node usage
            for node in workflow.get('nodes', []):
                patterns['most_used_nodes'][node] += 1
            
            # Track node combinations (pairs)
            nodes = workflow.get('nodes', [])
            for i in range(len(nodes)):
                for j in range(i + 1, len(nodes)):
                    combo = tuple(sorted([nodes[i], nodes[j]]))
                    patterns['common_combinations'][combo] += 1
            
            # Complexity by category
            category = workflow.get('category', 'unknown')
            complexity = workflow.get('complexity', 'unknown')
            patterns['complexity_by_category'][category].append(complexity)
            
            # Setup time by complexity
            setup_time = workflow.get('estimated_setup_time', 'unknown')
            patterns['setup_time_by_complexity'][complexity].append(setup_time)
            
            # Credential requirements
            for prereq in workflow.get('prerequisites', []):
                patterns['credential_requirements'][prereq] += 1
        
        # Convert to regular dicts and sort
        return {
            'most_used_nodes': dict(sorted(patterns['most_used_nodes'].items(), 
                                         key=lambda x: x[1], reverse=True)[:20]),
            'common_combinations': dict(sorted(patterns['common_combinations'].items(), 
                                             key=lambda x: x[1], reverse=True)[:10]),
            'complexity_by_category': dict(patterns['complexity_by_category']),
            'credential_requirements': dict(sorted(patterns['credential_requirements'].items(), 
                                                 key=lambda x: x[1], reverse=True)[:15])
        }
    
    def generate_workflow_recommendations_report(self, output_file: str = 'workflow_analysis_report.md'):
        """Generate comprehensive analysis report."""
        patterns = self.detect_workflow_patterns()
        
        report_parts = [
            "# N8N Workflows Analysis Report",
            f"**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M')}",
            f"**Total Workflows Analyzed:** {len(self.workflows)}",
            "",
            "## Repository Overview",
            f"- **Categories:** {len(self.workflows_data.get('categories', []))}",
            f"- **Use Cases:** {len(self.workflows_data.get('use_cases', []))}",
            f"- **Unique Tags:** {len(self.workflows_data.get('tags', []))}",
            f"- **Industries:** {len(self.workflows_data.get('industries', []))}",
            "",
            "## Most Popular Nodes",
            ""
        ]
        
        for node, count in list(patterns['most_used_nodes'].items())[:10]:
            percentage = (count / len(self.workflows)) * 100
            report_parts.append(f"- **{node}**: {count} workflows ({percentage:.1f}%)")
        
        report_parts.extend([
            "",
            "## Common Node Combinations",
            ""
        ])
        
        for combo, count in list(patterns['common_combinations'].items())[:5]:
            report_parts.append(f"- **{combo[0]} + {combo[1]}**: {count} workflows")
        
        report_parts.extend([
            "",
            "## Most Required Credentials",
            ""
        ])
        
        for cred, count in list(patterns['credential_requirements'].items())[:10]:
            report_parts.append(f"- **{cred}**: {count} workflows")
        
        report_parts.extend([
            "",
            "## AI/IDE Integration Recommendations",
            "",
            "### For Maximum Discoverability:",
            "1. **Semantic Tags**: Add industry-specific and use-case tags",
            "2. **Integration Examples**: Include framework-specific code samples",
            "3. **Dependency Mapping**: Document workflow relationships",
            "4. **Setup Automation**: Create one-click setup scripts",
            "5. **Performance Metrics**: Add execution time and resource estimates",
            "",
            "### For AI Coding Assistants:",
            "1. **Natural Language Descriptions**: Rewrite descriptions for AI comprehension",
            "2. **Context Awareness**: Add project type and tech stack compatibility",
            "3. **Code Generation**: Auto-generate integration boilerplate",
            "4. **Workflow Chaining**: Suggest multi-workflow solutions",
            "",
            "### For IDE Integration:",
            "1. **Language Server Protocol**: Enable real-time workflow suggestions",
            "2. **IntelliSense**: Provide workflow parameter auto-completion",
            "3. **Debugging Support**: Add workflow execution tracing",
            "4. **Version Control**: Track workflow changes and dependencies"
        ])
        
        # Write report
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write('\n'.join(report_parts))
        
        print(f"📊 Analysis report generated: {output_file}")
        return '\n'.join(report_parts)

def main():
    """CLI interface for AI workflow analysis."""
    import argparse
    
    parser = argparse.ArgumentParser(description='AI-powered workflow analysis')
    parser.add_argument('--analyze-project', help='Analyze project context (JSON file)')
    parser.add_argument('--generate-report', action='store_true', help='Generate analysis report')
    parser.add_argument('--patterns', action='store_true', help='Show workflow patterns')
    
    args = parser.parse_args()
    
    analyzer = AIWorkflowAnalyzer()
    
    if args.generate_report:
        analyzer.generate_workflow_recommendations_report()
        return
    
    if args.patterns:
        patterns = analyzer.detect_workflow_patterns()
        print("🔍 Workflow Patterns Analysis:")
        print(f"\nTop 5 Most Used Nodes:")
        for node, count in list(patterns['most_used_nodes'].items())[:5]:
            print(f"  • {node}: {count} workflows")
        
        print(f"\nTop 5 Node Combinations:")
        for combo, count in list(patterns['common_combinations'].items())[:5]:
            print(f"  • {combo[0]} + {combo[1]}: {count} workflows")
        return
    
    if args.analyze_project:
        try:
            with open(args.analyze_project, 'r') as f:
                project_context = json.load(f)
            
            analysis = analyzer.analyze_project_requirements(project_context)
            guide = analyzer.generate_project_integration_guide(project_context)
            
            print(guide)
            
            # Save guide
            output_file = f"integration_guide_{datetime.now().strftime('%Y%m%d_%H%M')}.md"
            with open(output_file, 'w', encoding='utf-8') as f:
                f.write(guide)
            print(f"\n💾 Integration guide saved: {output_file}")
            
        except FileNotFoundError:
            print(f"❌ Project context file not found: {args.analyze_project}")
        except json.JSONDecodeError:
            print(f"❌ Invalid JSON in project context file")

if __name__ == '__main__':
    main()
