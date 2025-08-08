from langchain_groq import ChatGroq
from langchain.schema import HumanMessage, SystemMessage
from langchain.output_parsers import PydanticOutputParser
from langgraph.graph import Graph, StateGraph, START, END
from typing import Dict, Any, List
import json
import config
from app.models.schemas import MappingResponse, MappingRequest, FieldMapping

class MappingAgent:
    def __init__(self):
        self.llm = ChatGroq(
            api_key=config.GROQ_API_KEY,
            model="llama-3.3-70b-versatile",
            temperature=0.1
        )
        self.parser = PydanticOutputParser(pydantic_object=MappingResponse)
        
    def create_system_prompt(self) -> str:
        return """You are an expert data mapping specialist. Your task is to create EXECUTABLE Python formulas that map INPUT fields to OUTPUT fields.

🚨 CRITICAL RULES:
1. ONLY use field names that exist in the provided input fields list
2. Use VALID Python syntax - no custom notation
3. Do NOT invent functions that don't exist
4. Use only standard Python operations and built-in functions

AVAILABLE OPERATIONS:
✅ ALLOWED:
- String operations: field1 + ' ' + field2, field.split(' ')[0]
- Math operations: sum(), len(), max(), min(), int(), float()
- List operations: [item for item in list], list[0], list[-1]
- Conditional: value if condition else other_value
- Date parsing: Use existing date strings as-is (no age calculation unless date math is simple)

❌ FORBIDDEN:
- calculate_age() - DOES NOT EXIST
- avg() - Use sum(list)/len(list) instead
- customer.orders[] - INVALID SYNTAX
- np.anything - NumPy not available in execution
- Complex lambda functions in execution

CORRECT ARRAY ACCESS PATTERNS:
Instead of: customer.orders[].items[].price
Use: [item['price'] for order in customer.orders for item in order['items']]

Instead of: customer.addresses[].city  
Use: customer.addresses[0]['city'] (for first) or [addr['city'] for addr in customer.addresses]

WORKING EXAMPLES:
✅ Full name: customer_name_first + ' ' + customer_name_last
✅ Total orders: len(customer_orders)
✅ First city: customer_addresses[0]['city'] if customer_addresses else None
✅ All cities: [addr['city'] for addr in customer_addresses]
✅ Total spent: sum([item['price'] * item['quantity'] for order in customer_orders for item in order['items']])
✅ Order count: len(customer_orders)
✅ Max price: max([item['price'] for order in customer_orders for item in order['items']]) if customer_orders else 0

AGGREGATION FORMULAS:
- Sum quantities: sum([item['quantity'] for order in customer_orders for item in order['items']])
- Average order value: sum([sum([item['price'] * item['quantity'] for item in order['items']]) for order in customer_orders]) / len(customer_orders) if customer_orders else 0
- Highest order value: max([sum([item['price'] * item['quantity'] for item in order['items']]) for order in customer_orders]) if customer_orders else 0

IMPORTANT: Test your formulas mentally - they must be valid Python that can execute with eval()."""

    def create_user_prompt(self, request: MappingRequest) -> str:
        # Try to get enhanced field paths if available
        input_fields = self._extract_input_fields(request.input_schema)
        
        prompt = f"""
🔍 AVAILABLE INPUT FIELDS (use ONLY these in your formulas):
{input_fields}

INPUT SCHEMA STRUCTURE:
{json.dumps(request.input_schema, indent=2)}

OUTPUT SCHEMA REQUIREMENTS:
{json.dumps(request.output_schema, indent=2)}

🎯 TASK: Create formulas for each output field using ONLY the input fields listed above.

IMPORTANT: The input fields list shows ALL available paths including:
- Direct fields: customer.id, customer.email
- Nested object fields: customer.name.first, customer.name.last
- Array access: customer.addresses[], customer.orders[]
- Array item fields: customer.addresses[].city, customer.orders[].items[].price
- Indexed access: customer.addresses[0].city

Use these paths in your formulas to access the data you need.
"""
        
        if request.field_descriptions:
            prompt += f"\nFIELD DESCRIPTIONS:\n{json.dumps(request.field_descriptions, indent=2)}"
        
        if request.user_modifications:
            prompt += f"\nUSER MODIFICATIONS:\n{request.user_modifications}"
        
        prompt += """

Create mappings now. Remember to use the exact field paths from the input fields list above."""
        
        return prompt

    def _extract_all_fields(self, schema: Dict[str, Any], prefix: str = '') -> List[str]:
        """
        Extract all field names from a schema, including nested ones with dot notation
        """
        fields = []
        
        if "properties" in schema:
            properties = schema["properties"]
        else:
            properties = schema
        
        for key, value in properties.items():
            current_key = f"{prefix}.{key}" if prefix else key
            fields.append(current_key)
            
            # If this is a nested object, extract its fields too
            if isinstance(value, dict) and "properties" in value:
                nested_fields = self._extract_all_fields(value, current_key)
                fields.extend(nested_fields)
            elif isinstance(value, dict) and "type" in value and value["type"] == "object":
                # Handle nested objects
                if "properties" in value:
                    nested_fields = self._extract_all_fields(value, current_key)
                    fields.extend(nested_fields)
        
        return fields

    def generate_mappings(self, request: MappingRequest) -> MappingResponse:
        system_prompt = self.create_system_prompt()
        user_prompt = self.create_user_prompt(request)
        
        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=user_prompt + f"\n\n{self.parser.get_format_instructions()}")
        ]
        
        try:
            response = self.llm.invoke(messages)
            parsed_response = self.parser.parse(str(response.content))
            
            validated_mappings = []
            input_fields = self._extract_input_fields(request.input_schema)
            output_fields = self._extract_all_fields(request.output_schema)
            
            # Filter out parent fields if child fields exist to avoid conflicts
            filtered_output_fields = self._filter_conflicting_fields(output_fields)
            
            # Create mappings for each output field
            existing_output_fields = [m.output_field for m in parsed_response.mappings]
            
            for mapping in parsed_response.mappings:
                # Only include mappings for fields we actually want
                if mapping.output_field in filtered_output_fields:
                    if self._validate_mapping(mapping, input_fields):
                        validated_mappings.append(mapping)
                    else:
                        # Try to find a reasonable fallback mapping
                        fallback_mapping = self._find_fallback_mapping(mapping.output_field, input_fields)
                        validated_mappings.append(fallback_mapping)
            
            # Add any missing output fields (but only from filtered list)
            for output_field in filtered_output_fields:
                if output_field not in existing_output_fields:
                    fallback_mapping = self._find_fallback_mapping(output_field, input_fields)
                    validated_mappings.append(fallback_mapping)
            
            return MappingResponse(
                mappings=validated_mappings,
                explanation=parsed_response.explanation
            )
            
        except Exception as e:
            fallback_mappings = self._create_fallback_mappings(request)
            return MappingResponse(
                mappings=fallback_mappings,
                explanation=f"Error generating mappings: {str(e)}. Provided fallback mappings."
            )
    
    def _extract_input_fields(self, schema: Dict[str, Any]) -> List[str]:
        """Enhanced input field extraction that handles nested structures properly"""
        
        def extract_paths_from_schema(schema_part: Dict[str, Any], prefix: str = '') -> List[str]:
            paths = []
            
            if "properties" in schema_part:
                properties = schema_part["properties"]
            else:
                properties = schema_part
                
            for key, value in properties.items():
                current_path = f"{prefix}.{key}" if prefix else key
                paths.append(current_path)
                
                if isinstance(value, dict):
                    if "type" in value:
                        if value["type"] == "object" and "properties" in value:
                            # Nested object
                            nested_paths = extract_paths_from_schema(value, current_path)
                            paths.extend(nested_paths)
                        elif value["type"] == "array" and "items" in value:
                            # Array field
                            paths.append(f"{current_path}[]")
                            
                            # Check if array contains objects
                            items = value["items"]
                            if isinstance(items, dict) and items.get("type") == "object" and "properties" in items:
                                # Array of objects - add field access patterns
                                for item_key in items["properties"].keys():
                                    paths.append(f"{current_path}[].{item_key}")
                                    
                                    # Handle nested objects within array items
                                    item_prop = items["properties"][item_key]
                                    if (isinstance(item_prop, dict) and 
                                        item_prop.get("type") == "object" and 
                                        "properties" in item_prop):
                                        for nested_key in item_prop["properties"].keys():
                                            paths.append(f"{current_path}[].{item_key}.{nested_key}")
                                
                                # Add indexed access for first few items
                                for i in range(3):
                                    paths.append(f"{current_path}[{i}]")
                                    for item_key in items["properties"].keys():
                                        paths.append(f"{current_path}[{i}].{item_key}")
                    elif "properties" in value:
                        # Direct nested object
                        nested_paths = extract_paths_from_schema(value, current_path)
                        paths.extend(nested_paths)
            
            return paths
        
        return extract_paths_from_schema(schema)
    
    def _find_fallback_mapping(self, output_field: str, input_fields: List[str]) -> FieldMapping:
        """Enhanced fallback mapping with better field matching"""
        
        # Direct field name match
        if output_field in input_fields:
            return FieldMapping(
                output_field=output_field,
                formula=output_field,
                input_fields=[output_field],
                description=f"Direct mapping from {output_field}"
            )
        
        # Enhanced pattern matching for your specific use case
        output_lower = output_field.lower()
        
        # Handle common transformations
        if output_field == "full_name":
            first_fields = [f for f in input_fields if 'first' in f.lower()]
            last_fields = [f for f in input_fields if 'last' in f.lower()]
            if first_fields and last_fields:
                return FieldMapping(
                    output_field=output_field,
                    formula=f"{first_fields[0]} + ' ' + {last_fields[0]}",
                    input_fields=[first_fields[0], last_fields[0]],
                    description=f"Concatenate {first_fields[0]} and {last_fields[0]} for full name"
                )
        
        elif output_field == "primary_city":
            # Look for address-related fields
            address_fields = [f for f in input_fields if 'addresses' in f.lower()]
            if address_fields:
                return FieldMapping(
                    output_field=output_field,
                    formula=f"{address_fields[0]}[0]['city'] if {address_fields[0]} else None",
                    input_fields=[address_fields[0]],
                    description=f"Get primary city from first address"
                )
        
        elif output_field == "preferred_shipping_zip":
            # Look for address-related fields
            address_fields = [f for f in input_fields if 'addresses' in f.lower()]
            if address_fields:
                return FieldMapping(
                    output_field=output_field,
                    formula=f"next((addr['zip'] for addr in {address_fields[0]} if addr.get('type') == 'shipping'), {address_fields[0]}[0]['zip'] if {address_fields[0]} else None)",
                    input_fields=[address_fields[0]],
                    description=f"Get shipping zip or first address zip"
                )
        
        elif output_field == "total_orders":
            # Look for orders array
            order_fields = [f for f in input_fields if 'orders' in f.lower() and not '[]' in f]
            if order_fields:
                return FieldMapping(
                    output_field=output_field,
                    formula=f"len({order_fields[0]}) if {order_fields[0]} else 0",
                    input_fields=[order_fields[0]],
                    description=f"Count total orders"
                )
        
        elif output_field == "total_items_ordered":
            # Look for orders array
            order_fields = [f for f in input_fields if 'orders' in f.lower() and not '[]' in f]
            if order_fields:
                return FieldMapping(
                    output_field=output_field,
                    formula=f"sum([item['quantity'] for order in {order_fields[0]} for item in order['items']]) if {order_fields[0]} else 0",
                    input_fields=[order_fields[0]],
                    description=f"Sum all item quantities across orders"
                )
        
        elif output_field == "total_spent":
            # Look for orders array
            order_fields = [f for f in input_fields if 'orders' in f.lower() and not '[]' in f]
            if order_fields:
                return FieldMapping(
                    output_field=output_field,
                    formula=f"sum([item['price'] * item['quantity'] for order in {order_fields[0]} for item in order['items']]) if {order_fields[0]} else 0",
                    input_fields=[order_fields[0]],
                    description=f"Calculate total spent across all orders"
                )
        
        elif output_field == "average_order_value":
            # Look for orders array
            order_fields = [f for f in input_fields if 'orders' in f.lower() and not '[]' in f]
            if order_fields:
                return FieldMapping(
                    output_field=output_field,
                    formula=f"sum([sum([item['price'] * item['quantity'] for item in order['items']]) for order in {order_fields[0]}]) / len({order_fields[0]}) if {order_fields[0]} else 0",
                    input_fields=[order_fields[0]],
                    description=f"Calculate average order value"
                )
        
        elif output_field == "highest_order_value":
            # Look for orders array
            order_fields = [f for f in input_fields if 'orders' in f.lower() and not '[]' in f]
            if order_fields:
                return FieldMapping(
                    output_field=output_field,
                    formula=f"max([sum([item['price'] * item['quantity'] for item in order['items']]) for order in {order_fields[0]}]) if {order_fields[0]} else 0",
                    input_fields=[order_fields[0]],
                    description=f"Calculate highest order value"
                )
        
        elif output_field == "age":
            dob_fields = [f for f in input_fields if 'dob' in f.lower()]
            if dob_fields:
                return FieldMapping(
                    output_field=output_field,
                    formula=f"None  # Age calculation requires date math - use {dob_fields[0]} directly",
                    input_fields=[dob_fields[0]],
                    description=f"Age calculation not implemented - date of birth available as {dob_fields[0]}"
                )
        
        elif "order_summary" in output_field:
            # Look for orders array
            order_fields = [f for f in input_fields if 'orders' in f.lower() and not '[]' in f]
            if order_fields:
                return FieldMapping(
                    output_field=output_field,
                    formula=f"[{{'order_id': order['order_id'], 'order_total': sum([item['price'] * item['quantity'] for item in order['items']]), 'item_count': len(order['items'])}} for order in {order_fields[0]}] if {order_fields[0]} else []",
                    input_fields=[order_fields[0]],
                    description=f"Transform orders into summary format"
                )
        
        # Try to find similar field names (case-insensitive, partial matches)
        output_parts = output_lower.replace('_', ' ').replace('.', ' ').split()
        
        best_match = None
        best_score = 0
        
        for input_field in input_fields:
            input_lower = input_field.lower()
            input_parts = input_lower.replace('_', ' ').replace('.', ' ').split()
            
            # Calculate similarity score
            score = 0
            for part in output_parts:
                if part in input_parts:
                    score += 1
                elif any(part in inp for inp in input_parts):
                    score += 0.5
            
            if score > best_score:
                best_score = score
                best_match = input_field
        
        if best_match:
            return FieldMapping(
                output_field=output_field,
                formula=best_match,
                input_fields=[best_match],
                description=f"Best match mapping from {best_match} to {output_field}"
            )
        
        # Default fallback
        return FieldMapping(
            output_field=output_field,
            formula="None",
            input_fields=[],
            description=f"No suitable mapping found for {output_field}"
        )

    def _validate_mapping(self, mapping: FieldMapping, input_fields: List[str]) -> bool:
        """Validate that mapping uses only available input fields"""
        if mapping.formula == "None":
            return True
        
        # Check if the fields used in the formula exist in input_fields
        for field in mapping.input_fields:
            # Allow for array notation and complex expressions
            base_field = field.replace('[]', '').replace('[0]', '').replace('[1]', '').replace('[2]', '')
            if base_field not in input_fields and field not in input_fields:
                # Check if any input field starts with this base field (for nested access)
                if not any(inp.startswith(base_field) for inp in input_fields):
                    return False
        return True
    
    def _create_fallback_mappings(self, request: MappingRequest) -> List[FieldMapping]:
        """Create fallback mappings when AI fails"""
        mappings = []
        input_fields = self._extract_input_fields(request.input_schema)
        output_fields = self._extract_all_fields(request.output_schema)
        
        for output_field in output_fields:
            fallback = self._find_fallback_mapping(output_field, input_fields)
            mappings.append(fallback)
        
        return mappings
    
    def _filter_conflicting_fields(self, output_fields: List[str]) -> List[str]:
        """Filter out parent fields if child fields exist to avoid conflicts"""
        filtered = []
        
        for field in output_fields:
            # Check if this field is a parent of any other field
            is_parent = any(other.startswith(field + '.') for other in output_fields if other != field)
            
            if not is_parent:
                filtered.append(field)
        
        return filtered

def create_mapping_graph():
    def mapping_node(state: Dict[str, Any]) -> Dict[str, Any]:
        agent = MappingAgent()
        request = MappingRequest(**state["request"])
        response = agent.generate_mappings(request)
        
        return {
            "mappings": response.mappings,
            "explanation": response.explanation,
            "status": "completed"
        }
    
    # Create the graph
    workflow = StateGraph(dict)
    
    # Add nodes
    workflow.add_node("mapping", mapping_node)
    
    # Define the flow
    workflow.add_edge(START, "mapping")
    workflow.add_edge("mapping", END)
    
    return workflow.compile() 