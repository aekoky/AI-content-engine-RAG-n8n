# Python Script to Export n8n Workflows

import requests
import json
import os
from typing import Optional
import argparse


class N8NWorkflowExporter:
    """Export workflows from n8n instance"""
    
    def __init__(self, base_url: str, api_key: Optional[str] = None):
        self.base_url = base_url.rstrip('/')
        self.api_key = api_key or os.getenv('N8N_API_KEY')
        
        if not self.api_key:
            raise ValueError("N8N_API_KEY environment variable or api_key parameter required")
        
        self.headers = {
            'X-N8N-API-KEY': self.api_key,
            'Content-Type': 'application/json'
        }
    
    def list_workflows(self):
        """List all workflows"""
        url = f"{self.base_url}/api/v1/workflows"
        response = requests.get(url, headers=self.headers)
        response.raise_for_status()
        
        workflows = response.json()['data']
        return workflows
    
    def export_workflow(self, workflow_id: str, output_path: str):
        """Export single workflow to JSON file"""
        url = f"{self.base_url}/api/v1/workflows/{workflow_id}"
        response = requests.get(url, headers=self.headers)
        response.raise_for_status()
        
        workflow = response.json()['data']
        
        # Sanitize credentials
        if 'nodes' in workflow:
            for node in workflow['nodes']:
                if 'credentials' in node:
                    # Keep structure but remove IDs
                    for cred_type in node['credentials']:
                        node['credentials'][cred_type] = {
                            'id': 'REPLACE_WITH_YOUR_CREDENTIAL_ID',
                            'name': node['credentials'][cred_type'].get('name', 'Replace with credential name')
                        }
        
        # Write to file
        with open(output_path, 'w') as f:
            json.dump(workflow, f, indent=2)
        
        print(f"Exported workflow '{workflow['name']}' to {output_path}")
        return workflow
    
    def export_all_workflows(self, output_dir: str):
        """Export all workflows to directory"""
        os.makedirs(output_dir, exist_ok=True)
        
        workflows = self.list_workflows()
        
        for workflow in workflows:
            filename = f"{workflow['name'].replace(' ', '-').lower()}.json"
            filepath = os.path.join(output_dir, filename)
            self.export_workflow(workflow['id'], filepath)
        
        print(f"\nExported {len(workflows)} workflows to {output_dir}")


def main():
    parser = argparse.ArgumentParser(description='Export n8n workflows')
    parser.add_argument(
        '--url',
        default='http://localhost:5678',
        help='n8n instance URL'
    )
    parser.add_argument(
        '--workflow-id',
        help='Specific workflow ID to export'
    )
    parser.add_argument(
        '--output',
        default='./workflows',
        help='Output directory or file path'
    )
    parser.add_argument(
        '--list',
        action='store_true',
        help='List all workflows'
    )
    
    args = parser.parse_args()
    
    exporter = N8NWorkflowExporter(args.url)
    
    if args.list:
        workflows = exporter.list_workflows()
        print("\nAvailable workflows:")
        for wf in workflows:
            print(f"  - {wf['name']} (ID: {wf['id']})")
    
    elif args.workflow_id:
        exporter.export_workflow(args.workflow_id, args.output)
    
    else:
        exporter.export_all_workflows(args.output)


if __name__ == '__main__':
    main()
