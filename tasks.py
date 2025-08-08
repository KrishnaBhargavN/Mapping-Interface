import os
import sys
from typing import Dict, Any, List
import importlib

# Add current directory to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from celery_app import celery
from app.models.schemas import MappingRequest, MappingResponse, FieldMapping
from app.agents.mapping_agent import MappingAgent
from app.compute.executor import DataProcessor
import config

# Force reload of executor module to ensure latest fixes are used
if 'app.compute.executor' in sys.modules:
    importlib.reload(sys.modules['app.compute.executor'])
    from app.compute.executor import DataProcessor

# Initialize components
mapping_agent = MappingAgent()
data_processor = DataProcessor()

@celery.task(bind=True)
def generate_mappings_task(self, request_data: Dict[str, Any]):
    """
    Generate AI mappings between input and output schemas
    """
    try:
        print(f"🚀 Starting mapping generation task with data: {request_data}")
        
        # Update task state
        self.update_state(
            state='PROGRESS',
            meta={'status': 'Initializing mapping generation...', 'progress': 10}
        )
        
        # Create MappingRequest object
        mapping_request = MappingRequest(**request_data)
        print(f"📋 Created mapping request: {mapping_request}")
        
        # Update progress
        self.update_state(
            state='PROGRESS',
            meta={'status': 'Analyzing schemas...', 'progress': 30}
        )
        
        # Generate mappings using AI
        self.update_state(
            state='PROGRESS',
            meta={'status': 'Generating AI mappings...', 'progress': 60}
        )
        
        print(f"🤖 Calling AI mapping agent with GROQ...")
        mappings_response = mapping_agent.generate_mappings(mapping_request)
        print(f"✅ AI mapping response: {mappings_response}")
        
        # Final update
        self.update_state(
            state='PROGRESS',
            meta={'status': 'Finalizing mappings...', 'progress': 90}
        )
        
        return {
            'success': True,
            'message': 'Mappings generated successfully',
            'data': mappings_response.dict()
        }
        
    except Exception as e:
        self.update_state(
            state='FAILURE',
            meta={'status': f'Error generating mappings: {str(e)}', 'progress': 0}
        )
        raise e

@celery.task(bind=True)
def validate_mappings_task(self, request_data: Dict[str, Any]):
    """
    Validate generated mappings
    """
    try:
        # Update task state
        self.update_state(
            state='PROGRESS',
            meta={'status': 'Starting validation...', 'progress': 10}
        )
        
        mappings = request_data.get('mappings', [])
        input_data = request_data.get('input_data', {})
        
        # Convert dict mappings to FieldMapping objects if needed
        if mappings and isinstance(mappings[0], dict):
            mappings = [FieldMapping(**mapping) for mapping in mappings]
        
        self.update_state(
            state='PROGRESS',
            meta={'status': 'Validating field mappings...', 'progress': 50}
        )
        
        # Validate mappings
        validation_results = data_processor.validate_mappings(mappings, input_data)
        
        # Calculate statistics
        valid_count = sum(1 for result in validation_results.values() if result.get('valid', False))
        total_count = len(validation_results)
        success_rate = (valid_count / total_count) * 100 if total_count > 0 else 0
        
        self.update_state(
            state='PROGRESS',
            meta={'status': 'Finalizing validation results...', 'progress': 90}
        )
        
        return {
            'success': True,
            'message': 'Validation completed',
            'data': {
                'valid_count': valid_count,
                'total_count': total_count,
                'success_rate': success_rate,
                'results': validation_results
            }
        }
        
    except Exception as e:
        self.update_state(
            state='FAILURE',
            meta={'status': f'Error validating mappings: {str(e)}', 'progress': 0}
        )
        raise e

@celery.task(bind=True)
def transform_data_task(self, request_data: Dict[str, Any]):
    """
    Transform data using validated mappings
    """
    try:
        # Update task state
        self.update_state(
            state='PROGRESS',
            meta={'status': 'Starting data transformation...', 'progress': 10}
        )
        
        input_data = request_data.get('input_data', {})
        mappings = request_data.get('mappings', [])
        
        # Convert dict mappings to FieldMapping objects if needed
        if mappings and isinstance(mappings[0], dict):
            mappings = [FieldMapping(**mapping) for mapping in mappings]
        
        self.update_state(
            state='PROGRESS',
            meta={'status': 'Processing data transformations...', 'progress': 50}
        )
        
        # Transform the data
        transformed_data = data_processor.process_data(input_data, 
                                                     MappingResponse(mappings=mappings, explanation=""))
        
        self.update_state(
            state='PROGRESS',
            meta={'status': 'Finalizing transformation...', 'progress': 90}
        )
        
        return {
            'success': True,
            'message': 'Data transformation completed',
            'data': {
                'transformed_data': transformed_data,
                'input_count': len(input_data) if isinstance(input_data, (list, dict)) else 1,
                'mapping_count': len(mappings)
            }
        }
        
    except Exception as e:
        self.update_state(
            state='FAILURE',
            meta={'status': f'Error transforming data: {str(e)}', 'progress': 0}
        )
        raise e

@celery.task(bind=True)
def health_check_task(self):
    """
    Health check task to verify Celery is working
    """
    try:
        self.update_state(
            state='PROGRESS',
            meta={'status': 'Running health check...', 'progress': 50}
        )
        
        import time
        time.sleep(1)  # Simulate some work
        
        return {
            'success': True,
            'message': 'Celery is working correctly',
            'timestamp': str(time.time())
        }
        
    except Exception as e:
        self.update_state(
            state='FAILURE',
            meta={'status': f'Health check failed: {str(e)}', 'progress': 0}
        )
        raise e

# Additional utility tasks

@celery.task
def cleanup_old_results():
    """
    Clean up old task results (can be scheduled to run periodically)
    """
    try:
        # This would clean up old results from Redis
        # Implementation depends on your cleanup requirements
        return {'success': True, 'message': 'Cleanup completed'}
    except Exception as e:
        return {'success': False, 'error': str(e)}

@celery.task(bind=True)
def batch_transform_task(self, batch_data: List[Dict[str, Any]]):
    """
    Process multiple transformations in batch
    """
    try:
        results = []
        total_items = len(batch_data)
        
        for i, item_data in enumerate(batch_data):
            # Update progress
            progress = int((i / total_items) * 100)
            self.update_state(
                state='PROGRESS',
                meta={'status': f'Processing item {i+1} of {total_items}...', 'progress': progress}
            )
            
            # Process individual item
            result = transform_data_task.apply_async(args=[item_data])
            results.append({
                'item_index': i,
                'task_id': result.id,
                'status': 'submitted'
            })
        
        return {
            'success': True,
            'message': f'Batch processing started for {total_items} items',
            'data': {
                'batch_size': total_items,
                'results': results
            }
        }
        
    except Exception as e:
        self.update_state(
            state='FAILURE',
            meta={'status': f'Batch processing failed: {str(e)}', 'progress': 0}
        )
        raise e 