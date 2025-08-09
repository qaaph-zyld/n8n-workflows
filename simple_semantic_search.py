#!/usr/bin/env python3
"""
Simple Semantic Search for N8N Workflows
Lightweight workflow discovery using text similarity without external ML dependencies.
"""

import json
import re
from typing import Dict, List, Tuple, Optional
from pathlib import Path
from datetime import datetime
from collections import defaultdict, Counter
import math

class SimpleSemanticSearch:
    def __init__(self, workflows_json_path: str = 'workflows.json'):
        self.workflows_data = self._load_workflows(workflows_json_path)
        self.workflows = self.workflows_data.get('workflows', [])
        self.word_index = self._build_word_index()
        
    def _load_workflows(self, path: str) -> Dict:
        """Load workflows data."""
        try:
            with open(path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except FileNotFoundError:
            return {"workflows": []}
    
    def _build_word_index(self) -> Dict[str, List[int]]:
        """Build inverted word index for fast text search."""
        word_index = defaultdict(list)
        
        for i, workflow in enumerate(self.workflows):
            # Combine searchable text
            text_parts = [
                workflow.get('name', ''),
                workflow.get('description', ''),
                ' '.join(workflow.get('tags', [])),
                ' '.join(workflow.get('use_cases', [])),
                ' '.join(workflow.get('nodes', []))
            ]
            
            combined_text = ' '.join(text_parts).lower()
            words = re.findall(r'\b\w+\b', combined_text)
            
            # Index words to workflow
            for word in set(words):
                if len(word) > 2:  # Skip very short words
                    word_index[word].append(i)
        
        return dict(word_index)
    
    def semantic_search(self, query: str, limit: int = 10) -> List[Tuple[Dict, float]]:
        """Perform semantic search using word matching and scoring."""
        query_words = set(re.findall(r'\b\w+\b', query.lower()))
        query_words = {word for word in query_words if len(word) > 2}
        
        if not query_words:
            return []
        
        # Score workflows
        workflow_scores = defaultdict(float)
        
        for word in query_words:
            # Exact word matches
            if word in self.word_index:
                for workflow_idx in self.word_index[word]:
                    workflow_scores[workflow_idx] += 1.0
            
            # Partial word matches (contains)
            for indexed_word, workflow_indices in self.word_index.items():
                if word in indexed_word or indexed_word in word:
                    similarity = min(len(word), len(indexed_word)) / max(len(word), len(indexed_word))
                    if similarity > 0.6:  # Threshold for partial matches
                        for workflow_idx in workflow_indices:
                            workflow_scores[workflow_idx] += similarity * 0.5
        
        # Convert to results with workflows
        results = []
        for workflow_idx, score in workflow_scores.items():
            if score > 0:
                workflow = self.workflows[workflow_idx]
                # Normalize score
                normalized_score = min(score / len(query_words), 1.0)
                results.append((workflow, normalized_score))
        
        # Sort by score and return top results
        results.sort(key=lambda x: x[1], reverse=True)
        return results[:limit]
    
    def find_similar_workflows(self, workflow_id: str, limit: int = 5) -> List[Tuple[Dict, float]]:
        """Find workflows similar to a given workflow."""
        target_workflow = None
        for workflow in self.workflows:
            if workflow.get('id') == workflow_id:
                target_workflow = workflow
                break
        
        if not target_workflow:
            return []
        
        # Calculate similarity based on shared attributes
        results = []
        target_nodes = set(target_workflow.get('nodes', []))
        target_tags = set(target_workflow.get('tags', []))
        target_use_cases = set(target_workflow.get('use_cases', []))
        
        for workflow in self.workflows:
            if workflow.get('id') == workflow_id:
                continue
            
            similarity = 0.0
            
            # Node similarity
            workflow_nodes = set(workflow.get('nodes', []))
            if target_nodes and workflow_nodes:
                node_overlap = len(target_nodes.intersection(workflow_nodes))
                similarity += 0.4 * (node_overlap / max(len(target_nodes), len(workflow_nodes)))
            
            # Tag similarity
            workflow_tags = set(workflow.get('tags', []))
            if target_tags and workflow_tags:
                tag_overlap = len(target_tags.intersection(workflow_tags))
                similarity += 0.3 * (tag_overlap / max(len(target_tags), len(workflow_tags)))
            
            # Use case similarity
            workflow_use_cases = set(workflow.get('use_cases', []))
            if target_use_cases and workflow_use_cases:
                uc_overlap = len(target_use_cases.intersection(workflow_use_cases))
                similarity += 0.3 * (uc_overlap / max(len(target_use_cases), len(workflow_use_cases)))
            
            if similarity > 0.1:
                results.append((workflow, similarity))
        
        results.sort(key=lambda x: x[1], reverse=True)
        return results[:limit]
    
    def recommend_by_context(self, project_context: Dict) -> List[Tuple[Dict, float]]:
        """Recommend workflows based on project context."""
        description = project_context.get('description', '')
        tech_stack = project_context.get('tech_stack', [])
        use_cases = project_context.get('use_cases', [])
        industry = project_context.get('industry', '')
        
        # Create context query
        context_parts = [description, ' '.join(tech_stack), ' '.join(use_cases), industry]
        context_query = ' '.join(filter(None, context_parts))
        
        if not context_query.strip():
            return []
        
        # Get initial results from semantic search
        results = self.semantic_search(context_query, limit=20)
        
        # Boost scores based on specific context matches
        boosted_results = []
        for workflow, score in results:
            boost = 0.0
            
            # Tech stack boost
            workflow_nodes = [node.lower() for node in workflow.get('nodes', [])]
            for tech in tech_stack:
                if any(tech.lower() in node for node in workflow_nodes):
                    boost += 0.3
            
            # Use case boost
            workflow_use_cases = [uc.lower() for uc in workflow.get('use_cases', [])]
            for uc in use_cases:
                if uc.lower() in workflow_use_cases:
                    boost += 0.4
            
            # Industry boost
            workflow_industries = [ind.lower() for ind in workflow.get('industry', [])]
            if industry and industry.lower() in workflow_industries:
                boost += 0.2
            
            final_score = min(score + boost, 1.0)
            boosted_results.append((workflow, final_score))
        
        # Re-sort and return top results
        boosted_results.sort(key=lambda x: x[1], reverse=True)
        return boosted_results[:10]

def main():
    """CLI interface for simple semantic search."""
    import argparse
    
    parser = argparse.ArgumentParser(description='Simple semantic search for n8n workflows')
    parser.add_argument('query', help='Search query')
    parser.add_argument('--limit', '-l', type=int, default=5, help='Number of results')
    parser.add_argument('--similar', help='Find workflows similar to this workflow ID')
    
    args = parser.parse_args()
    
    engine = SimpleSemanticSearch()
    
    if args.similar:
        results = engine.find_similar_workflows(args.similar, args.limit)
        print(f"🔗 Workflows similar to {args.similar}:")
    else:
        results = engine.semantic_search(args.query, args.limit)
        print(f"🔍 Search results for '{args.query}':")
    
    if not results:
        print("❌ No results found.")
        return
    
    for i, (workflow, score) in enumerate(results, 1):
        name = workflow.get('name', 'Unknown')
        description = workflow.get('description', 'No description')
        if len(description) > 100:
            description = description[:97] + '...'
        
        print(f"\n{i}. {name} (score: {score:.3f})")
        print(f"   📝 {description}")
        print(f"   📂 {workflow.get('category', 'unknown')} | ⚡ {workflow.get('complexity', 'unknown')}")
        print(f"   🆔 {workflow.get('id', 'unknown')}")

if __name__ == '__main__':
    main()
