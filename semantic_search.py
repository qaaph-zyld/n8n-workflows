#!/usr/bin/env python3
"""
N8N Workflows Semantic Search Engine
Advanced AI-powered workflow discovery using vector embeddings and similarity matching.
"""

import json
import numpy as np
from typing import List, Dict, Tuple, Optional
from pathlib import Path
import re
from datetime import datetime
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import pickle

class SemanticSearchEngine:
    def __init__(self, workflows_json_path: str = 'workflows.json'):
        self.workflows_data = self._load_workflows(workflows_json_path)
        self.vectorizer = None
        self.workflow_vectors = None
        self.workflow_texts = []
        self.workflows = self._dedupe(self.workflows_data.get('workflows', []))
        
        # Initialize search engine
        self._build_search_index()
    
    def _load_workflows(self, path: str) -> Dict:
        """Load workflows data."""
        try:
            with open(path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except FileNotFoundError:
            print(f"❌ Error: {path} not found. Run generate_workflows_api.py first.")
            return {"workflows": []}
    
    def _path_score(self, p: str) -> int:
        p = (p or '').replace('\\', '/').lower()
        if '/n8n-workflows/' in p or p.endswith('/n8n-workflows'):
            return 3
        if '/workflows/' in p or p.endswith('/workflows'):
            return 2
        if '/n8n-docs/' in p or p.endswith('/n8n-docs'):
            return 1
        return 0
    
    def _dedupe(self, workflows: List[Dict]) -> List[Dict]:
        by_hash: Dict[str, Dict] = {}
        for w in workflows or []:
            key = w.get('content_hash') or w.get('id')
            if not key:
                continue
            if key not in by_hash:
                by_hash[key] = w
            else:
                cand_score = self._path_score(w.get('file_path') or w.get('path', ''))
                cur = by_hash[key]
                cur_score = self._path_score(cur.get('file_path') or cur.get('path', ''))
                if cand_score > cur_score:
                    by_hash[key] = w
        return list(by_hash.values())
    
    def _build_search_index(self):
        """Build TF-IDF search index for semantic search."""
        print("🔍 Building semantic search index...")
        
        # Create searchable text for each workflow
        self.workflow_texts = []
        for workflow in self.workflows:
            text_parts = [
                workflow.get('name', ''),
                workflow.get('description', ''),
                workflow.get('category', ''),
                workflow.get('subcategory', ''),
                ' '.join(workflow.get('tags', [])),
                ' '.join(workflow.get('use_cases', [])),
                ' '.join(workflow.get('industry', [])),
                ' '.join(workflow.get('nodes', [])),
                ' '.join(workflow.get('prerequisites', []))
            ]
            
            # Clean and combine text
            combined_text = ' '.join(text_parts).lower()
            combined_text = re.sub(r'[^\w\s]', ' ', combined_text)
            combined_text = re.sub(r'\s+', ' ', combined_text).strip()
            
            self.workflow_texts.append(combined_text)
        
        # Build TF-IDF vectors
        self.vectorizer = TfidfVectorizer(
            max_features=5000,
            stop_words='english',
            ngram_range=(1, 2),
            min_df=1,
            max_df=0.8
        )
        
        if self.workflow_texts:
            self.workflow_vectors = self.vectorizer.fit_transform(self.workflow_texts)
            print(f"✅ Search index built with {len(self.workflow_texts)} workflows")
        else:
            print("⚠️ No workflows found for indexing")
    
    def semantic_search(self, query: str, limit: int = 10, threshold: float = 0.1) -> List[Tuple[Dict, float]]:
        """Perform semantic search using vector similarity."""
        if not self.vectorizer or not self.workflow_vectors:
            return []
        
        # Vectorize query
        query_clean = re.sub(r'[^\w\s]', ' ', query.lower())
        query_clean = re.sub(r'\s+', ' ', query_clean).strip()
        
        try:
            query_vector = self.vectorizer.transform([query_clean])
        except:
            return []
        
        # Calculate similarities
        similarities = cosine_similarity(query_vector, self.workflow_vectors).flatten()
        
        # Get top results above threshold
        results = []
        for i, similarity in enumerate(similarities):
            if similarity > threshold:
                results.append((self.workflows[i], similarity))
        
        # Sort by similarity and return top results
        results.sort(key=lambda x: x[1], reverse=True)
        return results[:limit]
    
    def recommend_by_context(self, project_context: Dict) -> List[Tuple[Dict, float]]:
        """Recommend workflows based on project context analysis."""
        # Extract context features
        description = project_context.get('description', '')
        tech_stack = project_context.get('tech_stack', [])
        goals = project_context.get('goals', [])
        industry = project_context.get('industry', '')
        
        # Create context query
        context_parts = [description, ' '.join(tech_stack), ' '.join(goals), industry]
        context_query = ' '.join(filter(None, context_parts))
        
        if not context_query.strip():
            return []
        
        # Perform semantic search
        results = self.semantic_search(context_query, limit=15, threshold=0.05)
        
        # Boost scores based on specific matches
        boosted_results = []
        for workflow, score in results:
            boost = 0
            
            # Boost for tech stack matches
            for tech in tech_stack:
                if any(tech.lower() in node.lower() for node in workflow.get('nodes', [])):
                    boost += 0.2
            
            # Boost for industry matches
            if industry and industry.lower() in [ind.lower() for ind in workflow.get('industry', [])]:
                boost += 0.3
            
            # Boost for goal/use case matches
            for goal in goals:
                if any(goal.lower() in uc.lower() for uc in workflow.get('use_cases', [])):
                    boost += 0.25
            
            final_score = min(score + boost, 1.0)
            boosted_results.append((workflow, final_score))
        
        # Re-sort by boosted scores
        boosted_results.sort(key=lambda x: x[1], reverse=True)
        return boosted_results[:10]
    
    def find_similar_workflows(self, workflow_id: str, limit: int = 5) -> List[Tuple[Dict, float]]:
        """Find workflows similar to a given workflow."""
        # Find the target workflow
        target_workflow = None
        target_index = None
        
        for i, workflow in enumerate(self.workflows):
            if workflow.get('id') == workflow_id:
                target_workflow = workflow
                target_index = i
                break
        
        if not target_workflow or self.workflow_vectors is None:
            return []
        
        # Get similarity scores
        target_vector = self.workflow_vectors[target_index]
        similarities = cosine_similarity(target_vector, self.workflow_vectors).flatten()
        
        # Get top similar workflows (excluding the target itself)
        results = []
        for i, similarity in enumerate(similarities):
            if i != target_index and similarity > 0.1:
                results.append((self.workflows[i], similarity))
        
        results.sort(key=lambda x: x[1], reverse=True)
        return results[:limit]
    
    def get_workflow_composition_suggestions(self, query: str) -> List[Dict]:
        """Suggest workflow compositions for complex use cases."""
        # Find relevant workflows
        primary_results = self.semantic_search(query, limit=20, threshold=0.05)
        
        if len(primary_results) < 2:
            return []
        
        # Group workflows by category and use case
        compositions = []
        
        # Simple composition: data collection + processing + notification
        data_workflows = [w for w, s in primary_results if 'data' in w.get('description', '').lower()]
        notification_workflows = [w for w, s in primary_results if any(tag in ['notification', 'communication'] for tag in w.get('tags', []))]
        
        if data_workflows and notification_workflows:
            compositions.append({
                'type': 'data_pipeline',
                'description': 'Data collection and notification pipeline',
                'workflows': [data_workflows[0], notification_workflows[0]],
                'flow': 'Data Collection → Processing → Notification'
            })
        
        # CRM integration composition
        crm_workflows = [w for w, s in primary_results if any('crm' in tag.lower() for tag in w.get('tags', []))]
        lead_workflows = [w for w, s in primary_results if 'lead_generation' in w.get('use_cases', [])]
        
        if crm_workflows and lead_workflows:
            compositions.append({
                'type': 'crm_automation',
                'description': 'Lead generation and CRM integration',
                'workflows': [lead_workflows[0], crm_workflows[0]],
                'flow': 'Lead Generation → CRM Integration → Follow-up'
            })
        
        return compositions
    
    def save_search_index(self, output_path: str = 'search_index.pkl'):
        """Save the search index for faster loading."""
        index_data = {
            'vectorizer': self.vectorizer,
            'workflow_vectors': self.workflow_vectors,
            'workflow_texts': self.workflow_texts,
            'generated_at': datetime.now().isoformat()
        }
        
        with open(output_path, 'wb') as f:
            pickle.dump(index_data, f)
        
        print(f"💾 Search index saved to {output_path}")
    
    def load_search_index(self, index_path: str = 'search_index.pkl') -> bool:
        """Load pre-built search index."""
        try:
            with open(index_path, 'rb') as f:
                index_data = pickle.load(f)
            
            self.vectorizer = index_data['vectorizer']
            self.workflow_vectors = index_data['workflow_vectors']
            self.workflow_texts = index_data['workflow_texts']
            
            print(f"✅ Search index loaded from {index_path}")
            return True
        except FileNotFoundError:
            print(f"⚠️ Search index {index_path} not found, building new index...")
            return False

def main():
    """CLI interface for semantic search."""
    import argparse
    
    parser = argparse.ArgumentParser(description='Semantic search for n8n workflows')
    parser.add_argument('query', help='Search query')
    parser.add_argument('--limit', '-l', type=int, default=5, help='Number of results')
    parser.add_argument('--threshold', '-t', type=float, default=0.1, help='Similarity threshold')
    parser.add_argument('--similar', help='Find workflows similar to this workflow ID')
    parser.add_argument('--compose', action='store_true', help='Suggest workflow compositions')
    parser.add_argument('--save-index', action='store_true', help='Save search index to disk')
    
    args = parser.parse_args()
    
    # Initialize search engine
    engine = SemanticSearchEngine()
    
    if args.save_index:
        engine.save_search_index()
        return
    
    if args.similar:
        results = engine.find_similar_workflows(args.similar, args.limit)
        print(f"🔗 Workflows similar to {args.similar}:")
    elif args.compose:
        compositions = engine.get_workflow_composition_suggestions(args.query)
        print(f"🧩 Workflow composition suggestions for '{args.query}':")
        for comp in compositions:
            print(f"\n📋 {comp['type']}: {comp['description']}")
            print(f"   Flow: {comp['flow']}")
            for i, workflow in enumerate(comp['workflows'], 1):
                print(f"   {i}. {workflow.get('name', 'Unknown')}")
        return
    else:
        results = engine.semantic_search(args.query, args.limit, args.threshold)
        print(f"🔍 Semantic search results for '{args.query}':")
    
    if not results:
        print("❌ No results found.")
        return
    
    for i, (workflow, score) in enumerate(results, 1):
        name = workflow.get('name', 'Unknown')
        description = workflow.get('description', 'No description')
        if len(description) > 100:
            description = description[:97] + '...'
        
        print(f"\n{i}. {name} (similarity: {score:.3f})")
        print(f"   📝 {description}")
        print(f"   📂 {workflow.get('category', 'unknown')} | ⚡ {workflow.get('complexity', 'unknown')}")
        print(f"   🆔 {workflow.get('id', 'unknown')}")

if __name__ == '__main__':
    main()
