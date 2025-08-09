import * as vscode from 'vscode';
import axios from 'axios';

interface Workflow {
    id: string;
    name: string;
    description: string;
    category: string;
    complexity: string;
    tags: string[];
    use_cases: string[];
    nodes: string[];
    file_path: string;
    integration_examples: { [key: string]: string };
}

interface SearchResponse {
    results: Workflow[];
    total: number;
    has_more: boolean;
}

export function activate(context: vscode.ExtensionContext) {
    console.log('N8N Workflow Finder extension is now active!');

    // Register commands
    const searchCommand = vscode.commands.registerCommand('n8nWorkflowFinder.search', async () => {
        await showWorkflowSearch();
    });

    const recommendCommand = vscode.commands.registerCommand('n8nWorkflowFinder.recommend', async () => {
        await showWorkflowRecommendations();
    });

    const insertCodeCommand = vscode.commands.registerCommand('n8nWorkflowFinder.insertCode', async () => {
        await insertWorkflowCode();
    });

    const openSearchCommand = vscode.commands.registerCommand('n8nWorkflowFinder.openSearch', async () => {
        await openSearchInterface();
    });

    context.subscriptions.push(searchCommand, recommendCommand, insertCodeCommand, openSearchCommand);

    // Auto-recommend on file open (if enabled)
    const autoRecommend = vscode.workspace.getConfiguration('n8nWorkflowFinder').get('autoRecommend', true);
    if (autoRecommend) {
        vscode.window.onDidChangeActiveTextEditor(async (editor) => {
            if (editor) {
                await suggestWorkflowsForContext(editor);
            }
        });
    }
}

async function showWorkflowSearch() {
    const query = await vscode.window.showInputBox({
        prompt: 'Search for n8n workflows',
        placeHolder: 'e.g., "google sheets automation", "lead generation", "slack notification"'
    });

    if (!query) return;

    try {
        const workflows = await searchWorkflows(query);
        await showWorkflowPicker(workflows, `Search results for "${query}"`);
    } catch (error) {
        vscode.window.showErrorMessage(`Search failed: ${error}`);
    }
}

async function showWorkflowRecommendations() {
    const editor = vscode.window.activeTextEditor;
    if (!editor) {
        vscode.window.showWarningMessage('No active editor found');
        return;
    }

    try {
        const context = analyzeCodeContext(editor);
        const recommendations = await getRecommendations(context);
        await showWorkflowPicker(recommendations, 'Workflow recommendations for your project');
    } catch (error) {
        vscode.window.showErrorMessage(`Recommendations failed: ${error}`);
    }
}

async function insertWorkflowCode() {
    const editor = vscode.window.activeTextEditor;
    if (!editor) {
        vscode.window.showWarningMessage('No active editor found');
        return;
    }

    // First, let user search for a workflow
    const query = await vscode.window.showInputBox({
        prompt: 'Search for workflow to integrate',
        placeHolder: 'e.g., "google sheets", "slack notification"'
    });

    if (!query) return;

    try {
        const workflows = await searchWorkflows(query);
        if (workflows.length === 0) {
            vscode.window.showInformationMessage('No workflows found');
            return;
        }

        // Show workflow picker
        const selected = await showWorkflowPicker(workflows, 'Select workflow to integrate');
        if (!selected) return;

        // Detect language and get integration code
        const language = editor.document.languageId;
        const framework = getFrameworkFromLanguage(language);
        
        const integrationCode = await getIntegrationCode(selected.id, framework);
        
        // Insert code at cursor position
        const position = editor.selection.active;
        await editor.edit(editBuilder => {
            editBuilder.insert(position, integrationCode);
        });

        vscode.window.showInformationMessage(`Integrated ${selected.name} workflow code`);
    } catch (error) {
        vscode.window.showErrorMessage(`Integration failed: ${error}`);
    }
}

async function openSearchInterface() {
    const apiUrl = vscode.workspace.getConfiguration('n8nWorkflowFinder').get('apiUrl', 'http://localhost:8000');
    const searchUrl = `${apiUrl}/search`;
    
    // Open in external browser
    vscode.env.openExternal(vscode.Uri.parse(searchUrl));
}

async function searchWorkflows(query: string, filters?: any): Promise<Workflow[]> {
    const apiUrl = vscode.workspace.getConfiguration('n8nWorkflowFinder').get('apiUrl', 'http://localhost:8000');
    
    const params = new URLSearchParams();
    params.append('q', query);
    if (filters?.use_case) params.append('use_case', filters.use_case);
    if (filters?.complexity) params.append('complexity', filters.complexity);
    if (filters?.category) params.append('category', filters.category);
    
    const response = await axios.get<SearchResponse>(`${apiUrl}/api/v1/workflows/search?${params}`);
    return response.data.results;
}

async function getRecommendations(context: any): Promise<Workflow[]> {
    const apiUrl = vscode.workspace.getConfiguration('n8nWorkflowFinder').get('apiUrl', 'http://localhost:8000');
    
    const response = await axios.post<{recommendations: Workflow[]}>(`${apiUrl}/api/v1/workflows/recommend`, context);
    return response.data.recommendations;
}

async function getIntegrationCode(workflowId: string, framework: string): Promise<string> {
    const apiUrl = vscode.workspace.getConfiguration('n8nWorkflowFinder').get('apiUrl', 'http://localhost:8000');
    
    const response = await axios.get<{code: string}>(`${apiUrl}/api/v1/workflows/${workflowId}/integration/${framework}`);
    return response.data.code;
}

function analyzeCodeContext(editor: vscode.TextEditor): any {
    const document = editor.document;
    const text = document.getText();
    
    // Analyze imports and dependencies
    const imports = extractImports(text, document.languageId);
    const techStack = detectTechStack(text, document.languageId);
    
    // Analyze selected text or current function
    const selection = editor.selection;
    const selectedText = document.getText(selection);
    
    // Extract project context
    const workspaceFolder = vscode.workspace.getWorkspaceFolder(document.uri);
    const projectDescription = selectedText || extractProjectDescription(text);
    
    return {
        description: projectDescription,
        tech_stack: techStack,
        use_cases: inferUseCases(text, selectedText),
        industry: inferIndustry(text),
        language: document.languageId,
        imports: imports
    };
}

function extractImports(text: string, language: string): string[] {
    const imports: string[] = [];
    
    switch (language) {
        case 'javascript':
        case 'typescript':
            const jsImports = text.match(/import.*from\s+['"]([^'"]+)['"]/g);
            const requires = text.match(/require\(['"]([^'"]+)['"]\)/g);
            if (jsImports) imports.push(...jsImports);
            if (requires) imports.push(...requires);
            break;
        case 'python':
            const pyImports = text.match(/(?:from\s+\w+\s+)?import\s+[\w,\s]+/g);
            if (pyImports) imports.push(...pyImports);
            break;
    }
    
    return imports;
}

function detectTechStack(text: string, language: string): string[] {
    const stack: string[] = [];
    const textLower = text.toLowerCase();
    
    // Common frameworks and services
    const techKeywords = {
        'react': ['react', 'jsx', 'usestate', 'useeffect'],
        'express': ['express', 'app.get', 'app.post', 'middleware'],
        'fastapi': ['fastapi', '@app.get', '@app.post', 'uvicorn'],
        'django': ['django', 'models.model', 'views.py', 'urls.py'],
        'flask': ['flask', '@app.route', 'request.json'],
        'nextjs': ['next', 'getstaticprops', 'getserversideprops'],
        'vue': ['vue', 'v-if', 'v-for', 'computed'],
        'angular': ['angular', '@component', '@injectable', 'ngmodule'],
        'docker': ['dockerfile', 'docker-compose', 'container'],
        'kubernetes': ['kubectl', 'deployment.yaml', 'service.yaml'],
        'aws': ['aws', 'lambda', 's3', 'dynamodb', 'ec2'],
        'google': ['google', 'gcp', 'firebase', 'bigquery'],
        'mongodb': ['mongodb', 'mongoose', 'collection'],
        'postgresql': ['postgresql', 'postgres', 'psql'],
        'redis': ['redis', 'cache', 'session'],
        'stripe': ['stripe', 'payment', 'checkout'],
        'shopify': ['shopify', 'storefront', 'admin api']
    };
    
    for (const [tech, keywords] of Object.entries(techKeywords)) {
        if (keywords.some(keyword => textLower.includes(keyword))) {
            stack.push(tech);
        }
    }
    
    return stack;
}

function inferUseCases(text: string, selectedText: string): string[] {
    const useCases: string[] = [];
    const content = (text + ' ' + selectedText).toLowerCase();
    
    const useCasePatterns = {
        'lead_generation': ['lead', 'prospect', 'contact', 'customer acquisition'],
        'data_sync': ['sync', 'synchronize', 'import', 'export', 'migrate'],
        'notification': ['notify', 'alert', 'email', 'sms', 'push notification'],
        'reporting': ['report', 'analytics', 'dashboard', 'metrics', 'kpi'],
        'automation': ['automate', 'schedule', 'trigger', 'workflow'],
        'integration': ['api', 'webhook', 'connect', 'integrate', 'third party'],
        'ecommerce': ['order', 'product', 'cart', 'payment', 'inventory']
    };
    
    for (const [useCase, patterns] of Object.entries(useCasePatterns)) {
        if (patterns.some(pattern => content.includes(pattern))) {
            useCases.push(useCase);
        }
    }
    
    return useCases;
}

function inferIndustry(text: string): string {
    const content = text.toLowerCase();
    
    const industryPatterns = {
        'ecommerce': ['shop', 'store', 'product', 'cart', 'order'],
        'marketing': ['campaign', 'social media', 'seo', 'ads', 'marketing'],
        'sales': ['sales', 'crm', 'lead', 'deal', 'pipeline'],
        'finance': ['payment', 'invoice', 'accounting', 'finance'],
        'hr': ['employee', 'recruitment', 'hiring', 'hr'],
        'support': ['support', 'ticket', 'helpdesk', 'customer service']
    };
    
    for (const [industry, patterns] of Object.entries(industryPatterns)) {
        if (patterns.some(pattern => content.includes(pattern))) {
            return industry;
        }
    }
    
    return '';
}

function extractProjectDescription(text: string): string {
    // Look for README content, comments, or docstrings
    const lines = text.split('\n');
    
    for (const line of lines) {
        const trimmed = line.trim();
        // Look for meaningful comments or descriptions
        if (trimmed.startsWith('//') || trimmed.startsWith('#') || trimmed.startsWith('*')) {
            const content = trimmed.replace(/^[\/\/#\*\s]+/, '').trim();
            if (content.length > 20 && !content.startsWith('TODO') && !content.startsWith('FIXME')) {
                return content;
            }
        }
    }
    
    return 'Code analysis for workflow recommendations';
}

function getFrameworkFromLanguage(language: string): string {
    const frameworkMap: { [key: string]: string } = {
        'javascript': 'nodejs',
        'typescript': 'nodejs',
        'python': 'python',
        'shellscript': 'curl',
        'bash': 'curl',
        'powershell': 'curl'
    };
    
    return frameworkMap[language] || 'nodejs';
}

async function showWorkflowPicker(workflows: Workflow[], title: string): Promise<Workflow | undefined> {
    if (workflows.length === 0) {
        vscode.window.showInformationMessage('No workflows found');
        return;
    }

    const items = workflows.map(workflow => ({
        label: workflow.name,
        description: `${workflow.category} | ${workflow.complexity}`,
        detail: workflow.description,
        workflow: workflow
    }));

    const selected = await vscode.window.showQuickPick(items, {
        placeHolder: title,
        matchOnDescription: true,
        matchOnDetail: true
    });

    if (selected) {
        // Show workflow details and actions
        const action = await vscode.window.showQuickPick([
            { label: '📋 Copy Integration Code', action: 'copy' },
            { label: '📝 Insert Integration Code', action: 'insert' },
            { label: '📁 Open Workflow File', action: 'open' },
            { label: 'ℹ️ Show Details', action: 'details' }
        ], {
            placeHolder: `Actions for ${selected.workflow.name}`
        });

        if (action) {
            await handleWorkflowAction(selected.workflow, action.action);
        }

        return selected.workflow;
    }
}

async function handleWorkflowAction(workflow: Workflow, action: string) {
    const editor = vscode.window.activeTextEditor;
    
    switch (action) {
        case 'copy':
            const language = editor ? editor.document.languageId : 'javascript';
            const framework = getFrameworkFromLanguage(language);
            const code = await getIntegrationCode(workflow.id, framework);
            await vscode.env.clipboard.writeText(code);
            vscode.window.showInformationMessage('Integration code copied to clipboard');
            break;
            
        case 'insert':
            if (!editor) {
                vscode.window.showWarningMessage('No active editor found');
                return;
            }
            const insertLanguage = editor.document.languageId;
            const insertFramework = getFrameworkFromLanguage(insertLanguage);
            const insertCode = await getIntegrationCode(workflow.id, insertFramework);
            
            const position = editor.selection.active;
            await editor.edit(editBuilder => {
                editBuilder.insert(position, '\n' + insertCode + '\n');
            });
            vscode.window.showInformationMessage(`Inserted ${workflow.name} integration code`);
            break;
            
        case 'open':
            const workflowsPath = vscode.workspace.getConfiguration('n8nWorkflowFinder').get('workflowsPath', '');
            if (workflowsPath) {
                const fullPath = `${workflowsPath}/${workflow.file_path}`;
                const uri = vscode.Uri.file(fullPath);
                await vscode.window.showTextDocument(uri);
            } else {
                vscode.window.showWarningMessage('Workflows path not configured. Set n8nWorkflowFinder.workflowsPath in settings.');
            }
            break;
            
        case 'details':
            const details = `
**${workflow.name}**

📝 **Description:** ${workflow.description}

📂 **Category:** ${workflow.category}
⚡ **Complexity:** ${workflow.complexity}
🏷️ **Tags:** ${workflow.tags.join(', ')}
🎯 **Use Cases:** ${workflow.use_cases.join(', ')}
🔗 **Nodes:** ${workflow.nodes.slice(0, 10).join(', ')}${workflow.nodes.length > 10 ? '...' : ''}

📁 **File:** ${workflow.file_path}
🆔 **ID:** ${workflow.id}
            `;
            
            const panel = vscode.window.createWebviewPanel(
                'workflowDetails',
                `Workflow: ${workflow.name}`,
                vscode.ViewColumn.Beside,
                {}
            );
            
            panel.webview.html = `
                <!DOCTYPE html>
                <html>
                <head>
                    <meta charset="UTF-8">
                    <style>
                        body { font-family: var(--vscode-font-family); padding: 20px; }
                        h1 { color: var(--vscode-foreground); }
                        .section { margin: 15px 0; }
                        .label { font-weight: bold; color: var(--vscode-textLink-foreground); }
                    </style>
                </head>
                <body>
                    ${details.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>').replace(/\n/g, '<br>')}
                </body>
                </html>
            `;
            break;
    }
}

async function suggestWorkflowsForContext(editor: vscode.TextEditor) {
    // Only suggest for certain file types
    const supportedLanguages = ['javascript', 'typescript', 'python', 'json'];
    if (!supportedLanguages.includes(editor.document.languageId)) {
        return;
    }

    try {
        const context = analyzeCodeContext(editor);
        if (context.tech_stack.length > 0 || context.use_cases.length > 0) {
            const recommendations = await getRecommendations(context);
            
            if (recommendations.length > 0) {
                const message = `Found ${recommendations.length} workflow recommendations for your project`;
                const action = await vscode.window.showInformationMessage(
                    message,
                    'Show Recommendations',
                    'Dismiss'
                );
                
                if (action === 'Show Recommendations') {
                    await showWorkflowPicker(recommendations, 'Recommended workflows');
                }
            }
        }
    } catch (error) {
        // Silently fail for auto-suggestions
        console.log('Auto-suggestion failed:', error);
    }
}

async function searchWorkflows(query: string, filters?: any): Promise<Workflow[]> {
    const apiUrl = vscode.workspace.getConfiguration('n8nWorkflowFinder').get('apiUrl', 'http://localhost:8000');
    
    const params = new URLSearchParams();
    params.append('q', query);
    if (filters?.use_case) params.append('use_case', filters.use_case);
    if (filters?.complexity) params.append('complexity', filters.complexity);
    if (filters?.category) params.append('category', filters.category);
    
    const response = await axios.get<SearchResponse>(`${apiUrl}/api/v1/workflows/search?${params}`);
    return response.data.results;
}

async function getRecommendations(context: any): Promise<Workflow[]> {
    const apiUrl = vscode.workspace.getConfiguration('n8nWorkflowFinder').get('apiUrl', 'http://localhost:8000');
    
    const response = await axios.post<{recommendations: Workflow[]}>(`${apiUrl}/api/v1/workflows/recommend`, context);
    return response.data.recommendations;
}

async function getIntegrationCode(workflowId: string, framework: string): Promise<string> {
    const apiUrl = vscode.workspace.getConfiguration('n8nWorkflowFinder').get('apiUrl', 'http://localhost:8000');
    
    const response = await axios.get<{code: string}>(`${apiUrl}/api/v1/workflows/${workflowId}/integration/${framework}`);
    return response.data.code;
}

export function deactivate() {}
