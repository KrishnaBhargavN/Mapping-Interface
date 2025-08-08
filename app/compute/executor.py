import numpy as np
import pandas as pd
from typing import Dict, Any, List
import json
import ast
import operator
from app.models.schemas import FieldMapping, MappingResponse

class FormulaExecutor:
    
    def __init__(self):
        self.safe_operators = {
            ast.Add: operator.add,
            ast.Sub: operator.sub,
            ast.Mult: operator.mul,
            ast.Div: operator.truediv,
            ast.USub: operator.neg,
            ast.UAdd: operator.pos,
        }
        
        self.numpy_functions = {
            'sum': np.sum,
            'mean': np.mean,
            'average': np.mean,
            'max': np.max,
            'min': np.min,
            'std': np.std,
            'var': np.var,
            'median': np.median,
            'round': np.round,
            'abs': np.abs,
            'sqrt': np.sqrt,
            'log': np.log,
            'exp': np.exp
        }
    
    def get_nested_value(self, data: Dict[str, Any], key: str) -> Any:
        """
        Get value from nested dictionary using dot notation
        e.g., 'contact_info.email_address' -> data['contact_info']['email_address']
        """
        if '.' not in key:
            return data.get(key)
        
        keys = key.split('.')
        current = data
        for k in keys:
            if isinstance(current, dict) and k in current:
                current = current[k]
            else:
                return None
        return current
    
    def set_nested_value(self, data: Dict[str, Any], key: str, value: Any) -> None:
        """
        Set value in nested dictionary using dot notation
        e.g., 'employee.personal_info.first_name' creates nested structure
        """
        if '.' not in key:
            data[key] = value
            return
        
        keys = key.split('.')
        current = data
        
        # Navigate/create nested structure
        for k in keys[:-1]:
            if k not in current:
                current[k] = {}
            current = current[k]
        
        # Set the final value
        current[keys[-1]] = value
    
    def execute_mappings(self, input_data: Dict[str, Any], mappings: List[FieldMapping]) -> Dict[str, Any]:
        output_data = {}
        
        for mapping in mappings:
            try:
                if mapping.formula == "None" or not mapping.formula:
                    self.set_nested_value(output_data, mapping.output_field, None)
                    continue
                
                result = self._evaluate_formula(mapping.formula, input_data)
                self.set_nested_value(output_data, mapping.output_field, result)
                
            except Exception as e:
                self.set_nested_value(output_data, mapping.output_field, None)
                print(f"Error executing formula for {mapping.output_field}: {str(e)}")
        
        return output_data
    
    def _evaluate_formula(self, formula: str, input_data: Dict[str, Any]) -> Any:
        formula = formula.strip()
        
        # Check for direct field reference (including dot notation)
        if formula in input_data:
            return input_data[formula]
        
        # Check for nested field access
        if '.' in formula and self.get_nested_value(input_data, formula) is not None:
            return self.get_nested_value(input_data, formula)
        
        # Handle COMPLEX_ARRAY_TRANSFORM
        if formula.startswith('COMPLEX_ARRAY_TRANSFORM('):
            return self._evaluate_complex_array_transform(formula, input_data)
        
        if formula.startswith('np.'):
            return self._evaluate_numpy_formula(formula, input_data)
        
        if self._is_simple_field_reference(formula, input_data):
            return input_data.get(formula, self.get_nested_value(input_data, formula))
        
        return self._safe_eval(formula, input_data)
    
    def _evaluate_complex_array_transform(self, formula: str, input_data: Dict[str, Any]) -> Any:
        """
        Handle COMPLEX_ARRAY_TRANSFORM(array_field, transformation_function)
        Examples:
        - COMPLEX_ARRAY_TRANSFORM(friends, lambda item, index: {'id': index, 'name': item})
        - COMPLEX_ARRAY_TRANSFORM(contacts, lambda item, index: {'id': index, 'name': item['fullName']})
        """
        try:
            # Extract the array field and transformation function
            inner_content = formula[len('COMPLEX_ARRAY_TRANSFORM('):-1]
            
            # Find the comma that separates array_field from lambda function
            # We need to be careful with nested commas in lambda
            paren_count = 0
            lambda_start = -1
            
            for i, char in enumerate(inner_content):
                if char == '(':
                    paren_count += 1
                elif char == ')':
                    paren_count -= 1
                elif char == ',' and paren_count == 0:
                    array_field = inner_content[:i].strip()
                    lambda_part = inner_content[i+1:].strip()
                    lambda_start = i
                    break
            
            if lambda_start == -1:
                raise ValueError("Could not parse COMPLEX_ARRAY_TRANSFORM arguments")
            
            # Get the array data
            array_data = self.get_nested_value(input_data, array_field) or input_data.get(array_field)
            
            if not isinstance(array_data, list):
                return None
            
            # Parse and execute the lambda transformation
            return self._execute_lambda_transform(array_data, lambda_part)
            
        except Exception as e:
            print(f"Error in COMPLEX_ARRAY_TRANSFORM: {str(e)}")
            return None
    
    def _execute_lambda_transform(self, array_data: List[Any], lambda_expression: str) -> List[Dict[str, Any]]:
        """
        Execute lambda transformation on array data
        """
        try:
            result = []
            
            # Handle common transformation patterns
            if "lambda item, index: {'id': index, 'name': item}" in lambda_expression:
                # Simple array to object with id and name
                for index, item in enumerate(array_data):
                    result.append({'id': index, 'name': str(item)})
                    
            elif "lambda item, index: {'id': index, 'name': item['name']}" in lambda_expression:
                # Extract name from object array
                for index, item in enumerate(array_data):
                    if isinstance(item, dict) and 'name' in item:
                        result.append({'id': index, 'name': item['name']})
                    else:
                        result.append({'id': index, 'name': str(item)})
                        
            elif "lambda item, index: {'id': index, 'name': item['fullName']}" in lambda_expression:
                # Extract fullName as name
                for index, item in enumerate(array_data):
                    if isinstance(item, dict) and 'fullName' in item:
                        result.append({'id': index, 'name': item['fullName']})
                    else:
                        result.append({'id': index, 'name': str(item)})
                        
            else:
                # Try to parse more complex lambda expressions
                result = self._parse_custom_lambda(array_data, lambda_expression)
            
            return result
            
        except Exception as e:
            print(f"Error executing lambda transform: {str(e)}")
            # Fallback: simple array to object conversion
            return [{'id': i, 'name': str(item)} for i, item in enumerate(array_data)]
    
    def _parse_custom_lambda(self, array_data: List[Any], lambda_expression: str) -> List[Dict[str, Any]]:
        """
        Parse more complex lambda expressions
        """
        result = []
        
        try:
            # Extract the lambda body (everything after ':')
            if ':' not in lambda_expression:
                raise ValueError("Invalid lambda expression")
            
            lambda_body = lambda_expression.split(':', 1)[1].strip()
            
            for index, item in enumerate(array_data):
                # Create a safe execution context
                context = {
                    'item': item,
                    'index': index,
                    'str': str,
                    'int': int,
                    'float': float,
                    'len': len
                }
                
                try:
                    # Try to evaluate the lambda body
                    transformed_item = eval(lambda_body, {"__builtins__": {}}, context)
                    if isinstance(transformed_item, dict):
                        result.append(transformed_item)
                    else:
                        result.append({'id': index, 'value': transformed_item})
                except:
                    # Fallback for failed evaluation
                    result.append({'id': index, 'name': str(item)})
            
            return result
            
        except Exception as e:
            print(f"Error parsing custom lambda: {str(e)}")
            # Ultimate fallback
            return [{'id': i, 'name': str(item)} for i, item in enumerate(array_data)]
    
    def _evaluate_numpy_formula(self, formula: str, input_data: Dict[str, Any]) -> Any:
        try:
            formula = formula.replace('np.', '')
            
            if formula.startswith('sum('):
                return self._execute_numpy_function('sum', formula, input_data)
            elif formula.startswith('mean('):
                return self._execute_numpy_function('mean', formula, input_data)
            elif formula.startswith('max('):
                return self._execute_numpy_function('max', formula, input_data)
            elif formula.startswith('min('):
                return self._execute_numpy_function('min', formula, input_data)
            elif formula.startswith('std('):
                return self._execute_numpy_function('std', formula, input_data)
            else:
                for func_name in self.numpy_functions:
                    if formula.startswith(f'{func_name}('):
                        return self._execute_numpy_function(func_name, formula, input_data)
            
            return self._safe_eval(f"np.{formula}", input_data)
            
        except Exception as e:
            raise ValueError(f"Error evaluating NumPy formula '{formula}': {str(e)}")
    
    def _execute_numpy_function(self, func_name: str, formula: str, input_data: Dict[str, Any]) -> Any:
        func = self.numpy_functions.get(func_name)
        if not func:
            raise ValueError(f"Unsupported NumPy function: {func_name}")
        
        args_str = formula[len(func_name)+1:-1]
        
        if args_str.startswith('[') and args_str.endswith(']'):
            field_names = [name.strip().strip('"\'') for name in args_str[1:-1].split(',')]
            values = []
            for field_name in field_names:
                val = input_data.get(field_name) or self.get_nested_value(input_data, field_name)
                if val is not None:
                    try:
                        values.append(float(val))
                    except (ValueError, TypeError):
                        values.append(0)
            
            if values:
                return func(values)
            else:
                return None
        else:
            field_name = args_str.strip().strip('"\'')
            val = input_data.get(field_name) or self.get_nested_value(input_data, field_name)
            if val is not None:
                try:
                    if isinstance(val, (list, tuple)):
                        return func([float(x) for x in val if x is not None])
                    else:
                        return func([float(val)])
                except (ValueError, TypeError):
                    return None
            return None
    
    def _is_simple_field_reference(self, formula: str, input_data: Dict[str, Any]) -> bool:
        return formula in input_data or ('.' in formula and self.get_nested_value(input_data, formula) is not None)
    
    def _safe_eval(self, expression: str, input_data: Dict[str, Any]) -> Any:
        try:
            # Convert field names with dots to Python-compatible variable names
            safe_input_data = {}
            expression_mapping = {}
            
            for key, value in input_data.items():
                # Convert "customer.name.first" to "customer_name_first"
                safe_key = key.replace('.', '_').replace('[', '_').replace(']', '').replace('-', '_')
                safe_input_data[safe_key] = value
                expression_mapping[key] = safe_key
                # Also keep original key for backwards compatibility
                safe_input_data[key] = value
            
            # Update expression to use safe field names
            safe_expression = expression
            for original_key, safe_key in expression_mapping.items():
                if original_key in safe_expression:
                    safe_expression = safe_expression.replace(original_key, safe_key)
            
            allowed_names = dict(safe_input_data)
            allowed_names.update({
                'np': np,
                'sum': sum,
                'max': max,
                'min': min,
                'abs': abs,
                'round': round,
                'float': float,
                'int': int,
                'str': str,
                'len': len,
                'next': next,  # For generator expressions
                'list': list,
                'dict': dict,
                'enumerate': enumerate,
                'range': range
            })
            
            # Add nested field access to allowed names
            for key, value in safe_input_data.items():
                if isinstance(value, (int, float)):
                    allowed_names[key] = float(value)
                else:
                    allowed_names[key] = value
            
            # Handle string method calls (e.g., "field.split(' ')[0]")
            if '.' in safe_expression and any(method in safe_expression for method in ['.split(', '.strip(', '.lower(', '.upper(', '.replace(']):
                return self._evaluate_string_expression(safe_expression, safe_input_data)
            
            node = ast.parse(safe_expression, mode='eval')
            return self._eval_node(node.body, allowed_names, safe_input_data)
            
        except Exception as e:
            raise ValueError(f"Error evaluating expression '{expression}': {str(e)}")
    
    def _evaluate_string_expression(self, expression: str, input_data: Dict[str, Any]) -> Any:
        """
        Handle string method calls like field.split(' ')[0] for name splitting
        """
        try:
            # Create a safe environment for evaluation
            safe_dict = {}
            for key, value in input_data.items():
                safe_dict[key.replace('.', '_DOT_')] = value
            
            # Replace dot notation in field names for safe evaluation
            safe_expression = expression
            for key in input_data.keys():
                if '.' in key:
                    safe_expression = safe_expression.replace(key, key.replace('.', '_DOT_'))
            
            # Add safety checks for common string operations
            allowed_names = {
                'len': len,
                'str': str,
                'int': int,
                'float': float,
                **safe_dict
            }
            
            # Use eval with restricted scope
            result = eval(safe_expression, {"__builtins__": {}}, allowed_names)
            return result
            
        except Exception as e:
            # Fallback to simpler parsing for basic operations
            try:
                return self._simple_string_parse(expression, input_data)
            except:
                raise ValueError(f"Error evaluating string expression '{expression}': {str(e)}")
    
    def _simple_string_parse(self, expression: str, input_data: Dict[str, Any]) -> Any:
        """
        Simple parser for basic string operations
        """
        # Handle name.full.split(' ')[0] type expressions
        if '.split(' in expression and '[' in expression and ']' in expression:
            # Extract field name
            field_part = expression.split('.split(')[0]
            field_value = input_data.get(field_part) or self.get_nested_value(input_data, field_part)
            
            if field_value is None:
                return None
                
            # Extract split parameters
            split_part = expression.split('.split(')[1]
            delimiter_end = split_part.find(')')
            delimiter = split_part[1:delimiter_end-1]  # Remove quotes
            
            # Extract index
            index_start = split_part.find('[') + 1
            index_end = split_part.find(']')
            index = int(split_part[index_start:index_end])
            
            # Perform split operation
            split_result = str(field_value).split(delimiter)
            if index < len(split_result):
                return split_result[index].strip()
            else:
                return ""
        
        # Handle other string methods as needed
        return None
    
    def _get_full_attribute_name(self, node):
        """
        Reconstruct the full attribute name from an AST node
        e.g., employee.personal_info.first_name
        """
        if isinstance(node, ast.Name):
            return node.id
        elif isinstance(node, ast.Attribute):
            base = self._get_full_attribute_name(node.value)
            return f"{base}.{node.attr}"
        else:
            return None

    def _eval_node(self, node, context, input_data=None):
        if isinstance(node, ast.Constant):
            return node.value
        elif isinstance(node, ast.Name):
            if node.id in context:
                return context[node.id]
            elif input_data and self.get_nested_value(input_data, node.id) is not None:
                return self.get_nested_value(input_data, node.id)
            else:
                raise NameError(f"Name '{node.id}' is not defined")
        elif isinstance(node, ast.Attribute):
            # Reconstruct the full attribute name
            full_name = self._get_full_attribute_name(node)
            
            if full_name:
                # Check if the full field name exists in input_data
                if input_data and full_name in input_data:
                    return input_data[full_name]
                elif input_data and self.get_nested_value(input_data, full_name) is not None:
                    return self.get_nested_value(input_data, full_name)
                elif full_name in context:
                    return context[full_name]
            
            # Fallback to original attribute handling
            if isinstance(node.value, ast.Name):
                obj_name = node.value.id
                attr_name = node.attr
                full_name_fallback = f"{obj_name}.{attr_name}"
                
                # Try to find the value in context or input_data
                if full_name_fallback in context:
                    return context[full_name_fallback]
                elif input_data and self.get_nested_value(input_data, full_name_fallback) is not None:
                    return self.get_nested_value(input_data, full_name_fallback)
                elif obj_name in context:
                    obj = context[obj_name]
                    if hasattr(obj, attr_name):
                        return getattr(obj, attr_name)
                    elif isinstance(obj, dict) and attr_name in obj:
                        return obj[attr_name]
                
                raise NameError(f"Attribute '{full_name or full_name_fallback}' is not defined")
            else:
                # Handle nested attribute access
                obj = self._eval_node(node.value, context, input_data)
                if hasattr(obj, node.attr):
                    return getattr(obj, node.attr)
                elif isinstance(obj, dict) and node.attr in obj:
                    return obj[node.attr]
                else:
                    raise AttributeError(f"Object has no attribute '{node.attr}'")
        elif isinstance(node, ast.BinOp):
            left = self._eval_node(node.left, context, input_data)
            right = self._eval_node(node.right, context, input_data)
            op_func = self.safe_operators.get(type(node.op))
            if op_func:
                return op_func(left, right)
            else:
                raise ValueError(f"Unsupported operation: {type(node.op)}")
        elif isinstance(node, ast.UnaryOp):
            operand = self._eval_node(node.operand, context, input_data)
            op_func = self.safe_operators.get(type(node.op))
            if op_func:
                return op_func(operand)
            else:
                raise ValueError(f"Unsupported unary operation: {type(node.op)}")
        elif isinstance(node, ast.Call):
            # Handle both function calls and method calls
            if isinstance(node.func, ast.Name):
                # Regular function call like sum(...)
                func_name = node.func.id
                if func_name in context:
                    func = context[func_name]
                    args = [self._eval_node(arg, context, input_data) for arg in node.args]
                    return func(*args)
                else:
                    raise NameError(f"Function '{func_name}' is not defined")
            elif isinstance(node.func, ast.Attribute):
                # Method call like obj.get(...) or obj.method(...)
                obj = self._eval_node(node.func.value, context, input_data)
                method_name = node.func.attr
                args = [self._eval_node(arg, context, input_data) for arg in node.args]
                
                if hasattr(obj, method_name):
                    method = getattr(obj, method_name)
                    return method(*args)
                else:
                    raise AttributeError(f"Object has no method '{method_name}'")
            else:
                raise NameError(f"Unsupported function call type: {type(node.func)}")
        elif isinstance(node, ast.Subscript):
            # Handle array/dict subscripting like obj[0] or obj['key']
            obj = self._eval_node(node.value, context, input_data)
            # Python 3.9+ simplified slice handling - just access slice directly
            index = self._eval_node(node.slice, context, input_data)
            
            try:
                return obj[index]
            except (KeyError, IndexError, TypeError):
                raise ValueError(f"Cannot access index/key '{index}' on object")
        elif isinstance(node, ast.IfExp):
            # Handle conditional expressions like: a if condition else b
            test_result = self._eval_node(node.test, context, input_data)
            if test_result:
                return self._eval_node(node.body, context, input_data)
            else:
                return self._eval_node(node.orelse, context, input_data)
        elif isinstance(node, ast.Compare):
            # Handle comparisons like: len(x) > 1
            left = self._eval_node(node.left, context, input_data)
            for op, comparator in zip(node.ops, node.comparators):
                right = self._eval_node(comparator, context, input_data)
                if isinstance(op, ast.Gt):
                    if not (left > right):
                        return False
                elif isinstance(op, ast.Lt):
                    if not (left < right):
                        return False
                elif isinstance(op, ast.GtE):
                    if not (left >= right):
                        return False
                elif isinstance(op, ast.LtE):
                    if not (left <= right):
                        return False
                elif isinstance(op, ast.Eq):
                    if not (left == right):
                        return False
                elif isinstance(op, ast.NotEq):
                    if not (left != right):
                        return False
                else:
                    raise ValueError(f"Unsupported comparison operator: {type(op)}")
                left = right  # For chained comparisons
            return True
        elif isinstance(node, ast.ListComp):
            # Handle list comprehensions like: [item['price'] for item in items]
            return self._eval_list_comprehension(node, context, input_data)
        elif isinstance(node, ast.GeneratorExp):
            # Handle generator expressions like: (item for item in items)
            return self._eval_generator_expression(node, context, input_data)
        elif isinstance(node, ast.List):
            # Handle list literals like: [1, 2, 3]
            return [self._eval_node(elt, context, input_data) for elt in node.elts]
        elif isinstance(node, ast.Dict):
            # Handle dict literals like: {'key': 'value'}
            result = {}
            for key_node, value_node in zip(node.keys, node.values):
                key = self._eval_node(key_node, context, input_data)
                value = self._eval_node(value_node, context, input_data)
                result[key] = value
            return result
        else:
            raise ValueError(f"Unsupported AST node type: {type(node)}")

    def _eval_list_comprehension(self, node, context, input_data):
        """
        Handle list comprehensions like: [item['price'] for item in items]
        Also handles nested generators like: [item['price'] for order in orders for item in order['items']]
        """
        try:
            # Get the element expression
            elt = node.elt
            
            # Handle multiple generators (nested for loops)
            def _process_generators(generators, current_context, generator_index=0):
                if generator_index >= len(generators):
                    # Base case: evaluate the element expression
                    return [self._eval_node(elt, current_context, input_data)]
                
                generator = generators[generator_index]
                result = []
                
                # Get the iterable
                iter_value = self._eval_node(generator.iter, current_context, input_data)
                if not iter_value:
                    return []
                    
                # Get the target variable name
                if isinstance(generator.target, ast.Name):
                    target_name = generator.target.id
                else:
                    return []
                
                # Iterate through the values
                for item in iter_value:
                    # Create new context with the loop variable
                    new_context = dict(current_context)
                    new_context[target_name] = item
                    
                    # Check conditions (if any)
                    conditions_pass = True
                    for if_clause in generator.ifs:
                        if not self._eval_node(if_clause, new_context, input_data):
                            conditions_pass = False
                            break
                    
                    if conditions_pass:
                        # Recursively process remaining generators
                        sub_results = _process_generators(generators, new_context, generator_index + 1)
                        result.extend(sub_results)
                
                return result
            
            return _process_generators(node.generators, context)
            
        except Exception as e:
            raise ValueError(f"Error in list comprehension: {str(e)}")

    def _eval_generator_expression(self, node, context, input_data):
        """
        Handle generator expressions like: (item for item in items if condition)
        """
        try:
            # For generator expressions, we need to return an actual iterator
            # Create a list comprehension equivalent and return its iterator
            list_comp = ast.ListComp(
                elt=node.elt,
                generators=node.generators
            )
            result_list = self._eval_list_comprehension(list_comp, context, input_data)
            return iter(result_list)
            
        except Exception as e:
            raise ValueError(f"Error in generator expression: {str(e)}")

class DataProcessor:
    
    def __init__(self):
        self.executor = FormulaExecutor()
    
    def process_data(self, input_data: Dict[str, Any], mapping_response: MappingResponse) -> Dict[str, Any]:
        try:
            return self.executor.execute_mappings(input_data, mapping_response.mappings)
        except Exception as e:
            raise ValueError(f"Error processing data with mappings: {str(e)}")
    
    def validate_mappings(self, mappings: List[FieldMapping], input_data: Dict[str, Any]) -> Dict[str, Any]:
        validation_results = {}
        
        for mapping in mappings:
            try:
                if mapping.formula != "None" and mapping.formula:
                    result = self.executor._evaluate_formula(mapping.formula, input_data)
                    validation_results[mapping.output_field] = {
                        "valid": True,
                        "result": result,
                        "error": None
                    }
                else:
                    validation_results[mapping.output_field] = {
                        "valid": False,
                        "result": None,
                        "error": "No formula provided"
                    }
            except Exception as e:
                validation_results[mapping.output_field] = {
                    "valid": False,
                    "result": None,
                    "error": str(e)
                }
        
        return validation_results 