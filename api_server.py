#!/usr/bin/env python3
"""
N8N Workflows REST API Server
FastAPI server for programmatic workflow discovery and integration.
"""

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from typing import List, Optional, Dict, Any
import json
import uvicorn
from pathlib import Path
import re
from datetime import datetime

# Load workflows data
def load_workflows_data():
    try:
        with open('workflows.json', 'r', encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        return {"workflows": [], "metadata": {}, "categories": [], "tags": [], "use_cases": []}

app = FastAPI(
    title="N8N Workflows API",
    description="REST API for discovering and integrating n8n workflows",
    version="1.0.0"
)

# Enable CORS for web frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Load data
workflows_data = load_workflows_data()

class WorkflowSearchRequest(BaseModel):
    query: Optional[str] = None
    use_case: Optional[str] = None
    industry: Optional[str] = None
    complexity: Optional[str] = None
    category: Optional[str] = None
    nodes: Optional[List[str]] = None
    has_ai: Optional[bool] = None
    has_webhooks: Optional[bool] = None
    limit: int = 20
    offset: int = 0

class WorkflowResponse(BaseModel):
    id: str
    name: str
    description: str
    category: str
    complexity: str
    tags: List[str]
    use_cases: List[str]
    nodes: List[str]
    file_path: str

@app.get("/")
async def root():
    """API root with documentation."""
    return {
        "message": "N8N Workflows API",
        "version": "1.0.0",
        "total_workflows": workflows_data.get("metadata", {}).get("total_workflows", 0),
        "endpoints": {
            "search": "/api/v1/workflows/search",
            "workflow_by_id": "/api/v1/workflows/{id}",
            "categories": "/api/v1/categories",
            "use_cases": "/api/v1/use-cases",
            "statistics": "/api/v1/statistics",
            "integration_guide": "/api/v1/workflows/{id}/integration/{framework}"
        }
    }

@app.get("/api/v1/workflows/search")
async def search_workflows(
    q: Optional[str] = Query(None, description="Search query"),
    use_case: Optional[str] = Query(None, description="Filter by use case"),
    industry: Optional[str] = Query(None, description="Filter by industry"),
    complexity: Optional[str] = Query(None, description="Filter by complexity"),
    category: Optional[str] = Query(None, description="Filter by category"),
    nodes: Optional[str] = Query(None, description="Comma-separated node types"),
    has_ai: Optional[bool] = Query(None, description="Filter workflows with AI nodes"),
    has_webhooks: Optional[bool] = Query(None, description="Filter workflows with webhooks"),
    limit: int = Query(20, description="Maximum results"),
    offset: int = Query(0, description="Results offset for pagination")
):
    """Search workflows with filters."""
    
    workflows = workflows_data.get('workflows', [])
    results = []
    
    # Parse nodes filter
    node_filter = []
    if nodes:
        node_filter = [n.strip() for n in nodes.split(',')]
    
    for workflow in workflows:
        score = 0
        
        # Text search
        if q:
            q_lower = q.lower()
            if q_lower in workflow.get('name', '').lower():
                score += 10
            if q_lower in workflow.get('description', '').lower():
                score += 5
            if any(q_lower in tag.lower() for tag in workflow.get('tags', [])):
                score += 8
        
        # Apply filters
        if use_case and use_case.lower() not in [uc.lower() for uc in workflow.get('use_cases', [])]:
            continue
        if industry and industry.lower() not in [ind.lower() for ind in workflow.get('industry', [])]:
            continue
        if complexity and workflow.get('complexity', '').lower() != complexity.lower():
            continue
        if category and workflow.get('category', '').lower() != category.lower():
            continue
        if node_filter:
            workflow_nodes = [node.lower() for node in workflow.get('nodes', [])]
            if not any(node.lower() in workflow_nodes for node in node_filter):
                continue
        if has_ai is not None and workflow.get('has_ai_nodes', False) != has_ai:
            continue
        if has_webhooks is not None and workflow.get('has_webhooks', False) != has_webhooks:
            continue
        
        workflow['_score'] = score if q else 1
        results.append(workflow)
    
    # Sort and paginate
    if q:
        results.sort(key=lambda x: x['_score'], reverse=True)
    else:
        results.sort(key=lambda x: x.get('name', ''))
    
    total = len(results)
    paginated_results = results[offset:offset + limit]
    
    # Clean up scores
    for result in paginated_results:
        result.pop('_score', None)
    
    return {
        "results": paginated_results,
        "total": total,
        "limit": limit,
        "offset": offset,
        "has_more": offset + limit < total
    }

@app.get("/api/v1/workflows/{workflow_id}")
async def get_workflow(workflow_id: str):
    """Get specific workflow by ID."""
    workflows = workflows_data.get('workflows', [])
    
    for workflow in workflows:
        if workflow.get('id') == workflow_id:
            return workflow
    
    raise HTTPException(status_code=404, detail="Workflow not found")

@app.get("/api/v1/workflows/{workflow_id}/integration/{framework}")
async def get_integration_guide(workflow_id: str, framework: str):
    """Get integration guide for specific workflow and framework."""
    workflows = workflows_data.get('workflows', [])
    
    workflow = None
    for w in workflows:
        if w.get('id') == workflow_id:
            workflow = w
            break
    
    if not workflow:
        raise HTTPException(status_code=404, detail="Workflow not found")
    
    # Get integration examples
    examples = workflow.get('integration_examples', {})
    if framework in examples:
        return {"framework": framework, "code": examples[framework]}
    
    # Generate basic integration guide
    name = workflow.get('name', 'workflow')
    webhook_name = name.lower().replace(' ', '-').replace('_', '-')
    
    guides = {
        'nodejs': f'''const axios = require('axios');

async function execute{name.replace(' ', '').replace('-', '')}(data) {{
    const response = await axios.post(
        'http://localhost:5678/webhook/{webhook_name}',
        data,
        {{ headers: {{ 'Content-Type': 'application/json' }} }}
    );
    return response.data;
}}''',
        'python': f'''import requests

def execute_{webhook_name.replace('-', '_')}(data):
    response = requests.post(
        'http://localhost:5678/webhook/{webhook_name}',
        json=data
    )
    return response.json()''',
        'curl': f'''curl -X POST \\
  http://localhost:5678/webhook/{webhook_name} \\
  -H "Content-Type: application/json" \\
  -d '{{"key": "value"}}\''''
    }
    
    if framework not in guides:
        raise HTTPException(status_code=400, detail=f"Framework {framework} not supported")
    
    return {"framework": framework, "code": guides[framework]}

@app.get("/api/v1/categories")
async def get_categories():
    """Get all available categories."""
    return {"categories": workflows_data.get('categories', [])}

@app.get("/api/v1/use-cases")
async def get_use_cases():
    """Get all available use cases."""
    return {"use_cases": workflows_data.get('use_cases', [])}

@app.get("/api/v1/industries")
async def get_industries():
    """Get all available industries."""
    return {"industries": workflows_data.get('industries', [])}

@app.get("/api/v1/tags")
async def get_tags():
    """Get all available tags."""
    return {"tags": workflows_data.get('tags', [])}

@app.get("/api/v1/statistics")
async def get_statistics():
    """Get repository statistics."""
    return {
        "metadata": workflows_data.get('metadata', {}),
        "statistics": workflows_data.get('statistics', {})
    }

@app.get("/api/v1/workflows/{workflow_id}/file")
async def get_workflow_file(workflow_id: str):
    """Download the actual workflow JSON file."""
    workflows = workflows_data.get('workflows', [])
    
    for workflow in workflows:
        if workflow.get('id') == workflow_id:
            file_path = Path(workflow.get('file_path', ''))
            if file_path.exists():
                return FileResponse(
                    file_path,
                    media_type='application/json',
                    filename=file_path.name
                )
            else:
                raise HTTPException(status_code=404, detail="Workflow file not found")
    
    raise HTTPException(status_code=404, detail="Workflow not found")

@app.post("/api/v1/workflows/recommend")
async def recommend_workflows(request: Dict[str, Any]):
    """AI-powered workflow recommendations based on project context."""
    # Analyze project context
    project_description = request.get('description', '')
    tech_stack = request.get('tech_stack', [])
    use_cases = request.get('use_cases', [])
    
    # Simple recommendation logic (can be enhanced with ML)
    recommendations = []
    workflows = workflows_data.get('workflows', [])
    
    for workflow in workflows:
        score = 0
        
        # Match use cases
        for uc in use_cases:
            if uc.lower() in [wuc.lower() for wuc in workflow.get('use_cases', [])]:
                score += 10
        
        # Match tech stack
        for tech in tech_stack:
            if any(tech.lower() in node.lower() for node in workflow.get('nodes', [])):
                score += 5
        
        # Match description keywords
        if project_description:
            desc_words = re.findall(r'\w+', project_description.lower())
            workflow_text = (workflow.get('name', '') + ' ' + workflow.get('description', '')).lower()
            for word in desc_words:
                if len(word) > 3 and word in workflow_text:
                    score += 1
        
        if score > 0:
            workflow['_recommendation_score'] = score
            recommendations.append(workflow)
    
    # Sort by score and return top 10
    recommendations.sort(key=lambda x: x['_recommendation_score'], reverse=True)
    
    # Clean up scores
    for rec in recommendations[:10]:
        rec.pop('_recommendation_score', None)
    
    return {
        "recommendations": recommendations[:10],
        "total_analyzed": len(workflows),
        "context": {
            "description": project_description,
            "tech_stack": tech_stack,
            "use_cases": use_cases
        }
    }

# Serve the search interface
@app.get("/search", response_class=HTMLResponse)
async def serve_search_interface():
    """Serve the search interface."""
    search_index_path = Path('n8n-docs/search_index.html')
    if search_index_path.exists():
        with open(search_index_path, 'r', encoding='utf-8') as f:
            return f.read()
    return "<h1>Search interface not found</h1><p>Run search_index_generator.py to generate it.</p>"

if __name__ == '__main__':
    print("🚀 Starting N8N Workflows API Server...")
    print("📖 API Documentation: http://localhost:8000/docs")
    print("🔍 Search Interface: http://localhost:8000/search")
    print("📊 API Root: http://localhost:8000/")
    
    uvicorn.run(app, host="0.0.0.0", port=8000, reload=True)
