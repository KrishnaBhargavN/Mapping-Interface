from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
from werkzeug.utils import secure_filename
import os
import sys
import json
from typing import Dict, Any, List, Optional

# Add current directory to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.models.schemas import OutputSchema, MappingRequest, MappingResponse, InputData
from app.database.chroma_manager import ChromaManager
from app.utils.file_processor import FileProcessor
from celery_app import celery
import config

def create_app():
    app = Flask(__name__)
    
    # Configuration
    app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'dev-secret-key-change-in-production')
    app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size
    
    # CORS setup
    CORS(app, origins=[f"http://localhost:{config.REACT_PORT}"])
    
    # Initialize components
    chroma_manager = ChromaManager()
    file_processor = FileProcessor()
    
    @app.route('/')
    def home():
        return jsonify({
            "message": "GroqY JSON Mapper Flask API",
            "version": "2.0.0",
            "status": "running"
        })
    
    @app.route('/api/health')
    def health_check():
        return jsonify({
            "status": "healthy",
            "celery": "connected",
            "redis": "connected"
        })
    
    @app.route('/api/config', methods=['GET'])
    def get_config():
        """Get API configuration status"""
        return jsonify({
            "groq_api_configured": bool(config.GROQ_API_KEY),
            "redis_connected": True,
            "celery_active": True
        })
    
    @app.route('/api/schemas', methods=['GET'])
    def get_schemas():
        """Get list of available output schemas"""
        try:
            nicknames = chroma_manager.get_all_schema_nicknames()
            return jsonify({"nicknames": nicknames})
        except Exception as e:
            return jsonify({"error": str(e)}), 500
    
    @app.route('/api/schemas/<nickname>', methods=['GET'])
    def get_schema_by_nickname(nickname):
        """Get a specific schema by nickname"""
        try:
            schema = chroma_manager.get_schema_by_nickname(nickname)
            if not schema:
                return jsonify({"error": "Schema not found"}), 404
            return jsonify({
                "success": True,
                "message": "Schema retrieved",
                "data": schema.dict()
            })
        except Exception as e:
            return jsonify({"error": str(e)}), 500
    
    @app.route('/api/upload-input', methods=['POST'])
    def upload_input_file():
        """Upload and process input file"""
        try:
            if 'file' not in request.files:
                return jsonify({"error": "No file provided"}), 400
            
            file = request.files['file']
            if file.filename == '':
                return jsonify({"error": "No file selected"}), 400
            
            filename = secure_filename(file.filename)
            file_type = filename.split('.')[-1].lower()
            
            if file_type not in config.SUPPORTED_FILE_TYPES:
                return jsonify({"error": f"Unsupported file type: {file_type}"}), 400
            
            file_content = file.read()
            input_data = file_processor.process_file(file_content, filename, file_type)
            
            # For the response, include enhanced field information
            response_data = input_data.dict()
            
            # If we have enhanced field paths, include them in the response
            if hasattr(input_data, 'all_field_paths') and input_data.all_field_paths:
                response_data['available_fields'] = input_data.all_field_paths
            
            return jsonify({
                "success": True,
                "message": "File processed successfully",
                "data": response_data
            })
        except Exception as e:
            return jsonify({"error": str(e)}), 500
    
    @app.route('/api/upload-schema', methods=['POST'])
    def upload_output_schema():
        """Upload and save output schema"""
        try:
            if 'file' not in request.files:
                return jsonify({"error": "No file provided"}), 400
            
            file = request.files['file']
            nickname = request.form.get('nickname', '').strip()
            field_descriptions = request.form.get('field_descriptions', '{}')
            
            if not nickname:
                return jsonify({"error": "Nickname is required"}), 400
            
            if chroma_manager.nickname_exists(nickname):
                return jsonify({"error": f"Nickname '{nickname}' already exists"}), 400
            
            file_content = file.read()
            schema_data = json.loads(file_content.decode('utf-8'))
            
            # Parse field descriptions
            descriptions = json.loads(field_descriptions) if field_descriptions != "{}" else {}
            
            # Detect if uploaded JSON is sample data or schema
            is_json_schema = isinstance(schema_data, dict) and (
                'type' in schema_data and 'properties' in schema_data or
                'properties' in schema_data
            )
            
            if not is_json_schema:
                # Convert sample data to schema
                schema_data = FileProcessor.extract_schema_from_data(schema_data)
            
            # Create and save schema
            output_schema = OutputSchema(
                nickname=nickname,
                schema_data=schema_data,
                field_descriptions=descriptions if descriptions else None
            )
            
            schema_id = chroma_manager.store_output_schema(output_schema)
            
            return jsonify({
                "success": True,
                "message": "Schema saved successfully",
                "data": {"schema_id": schema_id, "schema": output_schema.dict()}
            })
        except json.JSONDecodeError:
            return jsonify({"error": "Invalid JSON format"}), 400
        except Exception as e:
            return jsonify({"error": str(e)}), 500
    
    @app.route('/api/generate-mappings', methods=['POST'])
    def generate_mappings():
        """Generate AI mappings between input and output schemas (async with Celery)"""
        try:
            data = request.get_json()
            
            # Validate required fields
            required_fields = ['input_schema', 'output_schema']
            for field in required_fields:
                if field not in data:
                    return jsonify({"error": f"Missing required field: {field}"}), 400
            
            # Submit task to Celery
            task = celery.send_task('tasks.generate_mappings_task', args=[data])
            
            return jsonify({
                "success": True,
                "message": "Mapping generation started",
                "task_id": task.id
            })
        except Exception as e:
            return jsonify({"error": str(e)}), 500
    
    @app.route('/api/validate-mappings', methods=['POST'])
    def validate_mappings():
        """Validate generated mappings (async with Celery)"""
        try:
            data = request.get_json()
            
            # Submit task to Celery
            task = celery.send_task('tasks.validate_mappings_task', args=[data])
            
            return jsonify({
                "success": True,
                "message": "Mapping validation started",
                "task_id": task.id
            })
        except Exception as e:
            return jsonify({"error": str(e)}), 500
    
    @app.route('/api/transform-data', methods=['POST'])
    def transform_data():
        """Transform data using mappings (async with Celery)"""
        try:
            data = request.get_json()
            
            # Validate required fields
            required_fields = ['input_data', 'mappings']
            for field in required_fields:
                if field not in data:
                    return jsonify({"error": f"Missing required field: {field}"}), 400
            
            # Submit task to Celery
            task = celery.send_task('tasks.transform_data_task', args=[data])
            
            return jsonify({
                "success": True,
                "message": "Data transformation started",
                "task_id": task.id
            })
        except Exception as e:
            return jsonify({"error": str(e)}), 500
    
    @app.route('/api/task-status/<task_id>', methods=['GET'])
    def get_task_status(task_id):
        """Get status of a Celery task"""
        try:
            task = celery.AsyncResult(task_id)
            
            if task.state == 'PENDING':
                response = {
                    'state': task.state,
                    'status': 'Task is waiting to be processed',
                    'progress': 0
                }
            elif task.state == 'PROGRESS':
                response = {
                    'state': task.state,
                    'status': task.info.get('status', ''),
                    'progress': task.info.get('progress', 0)
                }
            elif task.state == 'SUCCESS':
                response = {
                    'state': task.state,
                    'status': 'Task completed successfully',
                    'progress': 100,
                    'result': task.result
                }
            else:  # FAILURE
                response = {
                    'state': task.state,
                    'status': 'Task failed',
                    'progress': 0,
                    'error': str(task.info)
                }
            
            return jsonify(response)
        except Exception as e:
            return jsonify({"error": str(e)}), 500
    
    @app.route('/api/cancel-task/<task_id>', methods=['POST'])
    def cancel_task(task_id):
        """Cancel a running Celery task"""
        try:
            celery.control.revoke(task_id, terminate=True)
            return jsonify({
                "success": True,
                "message": f"Task {task_id} cancelled"
            })
        except Exception as e:
            return jsonify({"error": str(e)}), 500
    
    # Serve React static files (for production)
    @app.route('/<path:filename>')
    def serve_static(filename):
        return send_from_directory('frontend/build', filename)
    
    @app.route('/static/<path:filename>')
    def serve_react_static(filename):
        return send_from_directory('frontend/build/static', filename)
    
    # Catch-all route for React Router
    @app.errorhandler(404)
    def not_found(error):
        if request.path.startswith('/api/'):
            return jsonify({"error": "API endpoint not found"}), 404
        return send_from_directory('frontend/build', 'index.html')
    
    return app

if __name__ == '__main__':
    app = create_app()
    app.run(
        host='0.0.0.0',
        port=config.FLASK_PORT,
        debug=config.FLASK_DEBUG
    ) 