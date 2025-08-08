import json
import pandas as pd
import numpy as np
from typing import Dict, Any, Tuple, List, Set
import io
from jsonschema import validate, ValidationError
from app.models.schemas import InputData

class FileProcessor:
    
    @staticmethod
    def flatten_data(data: Dict[str, Any], parent_key: str = '', separator: str = '.') -> Dict[str, Any]:
        """
        Flatten nested dictionary to create dot-notation field names
        """
        items = []
        for key, value in data.items():
            new_key = f"{parent_key}{separator}{key}" if parent_key else key
            if isinstance(value, dict):
                items.extend(FileProcessor.flatten_data(value, new_key, separator).items())
            elif isinstance(value, list) and value and isinstance(value[0], dict):
                # For arrays of objects, take the first object as representative
                items.extend(FileProcessor.flatten_data(value[0], new_key, separator).items())
                # Also add the array itself
                items.append((new_key, value))
            else:
                items.append((new_key, value))
        return dict(items)
    
    @staticmethod
    def extract_all_field_paths(data: Dict[str, Any], prefix: str = '') -> List[str]:
        """
        Extract all possible field paths from nested data structure
        This is what the AI will see as available input fields
        """
        paths = []
        
        for key, value in data.items():
            current_path = f"{prefix}.{key}" if prefix else key
            paths.append(current_path)
            
            if isinstance(value, dict):
                # Recursively get nested paths
                nested_paths = FileProcessor.extract_all_field_paths(value, current_path)
                paths.extend(nested_paths)
            elif isinstance(value, list) and value:
                # For arrays, add array access patterns
                paths.append(f"{current_path}[]")
                
                if isinstance(value[0], dict):
                    # If array contains objects, extract their field paths
                    for field_key in value[0].keys():
                        paths.append(f"{current_path}[].{field_key}")
                        # Also support nested objects within array objects
                        if isinstance(value[0][field_key], dict):
                            nested_array_paths = FileProcessor.extract_all_field_paths(
                                value[0][field_key], f"{current_path}[].{field_key}"
                            )
                            paths.extend(nested_array_paths)
                        elif isinstance(value[0][field_key], list) and value[0][field_key] and isinstance(value[0][field_key][0], dict):
                            # Handle nested arrays of objects
                            for nested_key in value[0][field_key][0].keys():
                                paths.append(f"{current_path}[].{field_key}[].{nested_key}")
                
                # Add indexed access for first few items
                for i in range(min(3, len(value))):
                    paths.append(f"{current_path}[{i}]")
                    if isinstance(value[i], dict):
                        for field_key in value[i].keys():
                            paths.append(f"{current_path}[{i}].{field_key}")
        
        return list(set(paths))  # Remove duplicates
    
    @staticmethod
    def extract_schema_from_flattened_data(flattened_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Extract schema from flattened data
        """
        schema = {"type": "object", "properties": {}}
        
        for key, value in flattened_data.items():
            if isinstance(value, str):
                schema["properties"][key] = {"type": "string"}
            elif isinstance(value, int):
                schema["properties"][key] = {"type": "integer"}
            elif isinstance(value, float):
                schema["properties"][key] = {"type": "number"}
            elif isinstance(value, bool):
                schema["properties"][key] = {"type": "boolean"}
            elif isinstance(value, list):
                if value and isinstance(value[0], dict):
                    # Create proper array schema with items
                    item_schema = FileProcessor.extract_schema_from_data(value[0])
                    schema["properties"][key] = {
                        "type": "array",
                        "items": item_schema
                    }
                else:
                    schema["properties"][key] = {"type": "array"}
            else:
                schema["properties"][key] = {"type": "string"}
        
        return schema
    
    @staticmethod
    def extract_schema_from_data(data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Enhanced schema extraction that properly handles nested structures
        """
        schema = {"type": "object", "properties": {}}
        
        for key, value in data.items():
            if isinstance(value, str):
                schema["properties"][key] = {"type": "string"}
            elif isinstance(value, int):
                schema["properties"][key] = {"type": "integer"}
            elif isinstance(value, float):
                schema["properties"][key] = {"type": "number"}
            elif isinstance(value, bool):
                schema["properties"][key] = {"type": "boolean"}
            elif isinstance(value, list):
                if value:
                    if isinstance(value[0], dict):
                        # For arrays of objects, create proper schema
                        item_schema = FileProcessor.extract_schema_from_data(value[0])
                        schema["properties"][key] = {
                            "type": "array",
                            "items": item_schema
                        }
                    elif isinstance(value[0], list):
                        # Handle arrays of arrays
                        schema["properties"][key] = {
                            "type": "array",
                            "items": {"type": "array"}
                        }
                    else:
                        # Array of primitives
                        item_type = "string"
                        if isinstance(value[0], int):
                            item_type = "integer"
                        elif isinstance(value[0], float):
                            item_type = "number"
                        elif isinstance(value[0], bool):
                            item_type = "boolean"
                        
                        schema["properties"][key] = {
                            "type": "array",
                            "items": {"type": item_type}
                        }
                else:
                    schema["properties"][key] = {"type": "array"}
            elif isinstance(value, dict):
                schema["properties"][key] = FileProcessor.extract_schema_from_data(value)
            else:
                schema["properties"][key] = {"type": "string"}
        
        return schema
    
    @staticmethod
    def process_json_file(file_content: bytes, file_name: str) -> InputData:
        try:
            content = file_content.decode('utf-8')
            data = json.loads(content)
            
            if isinstance(data, list) and data:
                data = data[0]
            
            # Extract comprehensive schema (preserving nested structure) 
            schema = FileProcessor.extract_schema_from_data(data)
            
            # Keep original data structure but also provide flattened version
            flattened_data = FileProcessor.flatten_data(data)
            
            # Extract all possible field paths for AI mapping
            all_field_paths = FileProcessor.extract_all_field_paths(data)
            
            return InputData(
                file_name=file_name,
                file_type="json",
                data=data,  # Keep original structure
                schema=schema,
                # Add custom fields for enhanced mapping
                flattened_data=flattened_data,
                all_field_paths=all_field_paths
            )
        except json.JSONDecodeError as e:
            raise ValueError(f"Invalid JSON format: {str(e)}")
        except Exception as e:
            raise ValueError(f"Error processing JSON file: {str(e)}")
    
    @staticmethod
    def process_csv_file(file_content: bytes, file_name: str) -> InputData:
        try:
            content = io.StringIO(file_content.decode('utf-8'))
            df = pd.read_csv(content)
            
            if df.empty:
                raise ValueError("CSV file is empty")
            
            data = df.iloc[0].to_dict()
            
            for key, value in data.items():
                if pd.isna(value):
                    data[key] = None
                elif isinstance(value, np.integer):
                    data[key] = int(value)
                elif isinstance(value, np.floating):
                    data[key] = float(value)
            
            # CSV is typically flat, so flattened data is same as original
            flattened_data = data.copy()
            schema = FileProcessor.extract_schema_from_data(data)
            all_field_paths = list(data.keys())
            
            return InputData(
                file_name=file_name,
                file_type="csv",
                data=data,
                schema=schema,
                flattened_data=flattened_data,
                all_field_paths=all_field_paths
            )
        except Exception as e:
            raise ValueError(f"Error processing CSV file: {str(e)}")
    
    @staticmethod
    def process_excel_file(file_content: bytes, file_name: str) -> InputData:
        try:
            df = pd.read_excel(io.BytesIO(file_content))
            
            if df.empty:
                raise ValueError("Excel file is empty")
            
            data = df.iloc[0].to_dict()
            
            for key, value in data.items():
                if pd.isna(value):
                    data[key] = None
                elif isinstance(value, np.integer):
                    data[key] = int(value)
                elif isinstance(value, np.floating):
                    data[key] = float(value)
            
            # Excel is typically flat, so flattened data is same as original
            flattened_data = data.copy()
            schema = FileProcessor.extract_schema_from_data(data)
            all_field_paths = list(data.keys())
            
            return InputData(
                file_name=file_name,
                file_type="excel",
                data=data,
                schema=schema,
                flattened_data=flattened_data,
                all_field_paths=all_field_paths
            )
        except Exception as e:
            raise ValueError(f"Error processing Excel file: {str(e)}")
    
    @staticmethod
    def process_txt_file(file_content: bytes, file_name: str) -> InputData:
        try:
            content = file_content.decode('utf-8').strip()
            
            try:
                data = json.loads(content)
                if isinstance(data, list) and data:
                    data = data[0]
                
                # If it's JSON, treat it like JSON
                schema = FileProcessor.extract_schema_from_data(data)
                flattened_data = FileProcessor.flatten_data(data)
                all_field_paths = FileProcessor.extract_all_field_paths(data)
                
            except json.JSONDecodeError:
                lines = content.split('\n')
                data = {}
                for i, line in enumerate(lines):
                    if ':' in line:
                        key, value = line.split(':', 1)
                        key = key.strip()
                        value = value.strip()
                        try:
                            data[key] = json.loads(value)
                        except:
                            data[key] = value
                    else:
                        data[f"field_{i+1}"] = line.strip()
                
                # Plain text processing
                flattened_data = data.copy()
                schema = FileProcessor.extract_schema_from_data(data)
                all_field_paths = list(data.keys())
            
            return InputData(
                file_name=file_name,
                file_type="txt",
                data=data,
                schema=schema,
                flattened_data=flattened_data,
                all_field_paths=all_field_paths
            )
        except Exception as e:
            raise ValueError(f"Error processing TXT file: {str(e)}")
    
    @staticmethod
    def process_file(file_content: bytes, file_name: str, file_type: str) -> InputData:
        processors = {
            'json': FileProcessor.process_json_file,
            'csv': FileProcessor.process_csv_file,
            'xlsx': FileProcessor.process_excel_file,
            'xls': FileProcessor.process_excel_file,
            'txt': FileProcessor.process_txt_file
        }
        
        if file_type not in processors:
            raise ValueError(f"Unsupported file type: {file_type}")
        
        return processors[file_type](file_content, file_name) 