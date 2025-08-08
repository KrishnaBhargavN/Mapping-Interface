import React, { useState, useEffect, useCallback } from 'react';
import { useDropzone } from 'react-dropzone';
import toast from 'react-hot-toast';
import { Upload, Target, Save, RefreshCw, Plus, FileText } from 'lucide-react';
import JSONPretty from 'react-json-pretty';
import ApiService from '../services/ApiService';

const OutputSchemaSection = ({ inputData, outputSchema, onOutputSchema, isLoading, setLoading }) => {
  const [schemaOption, setSchemaOption] = useState('existing');
  const [availableSchemas, setAvailableSchemas] = useState([]);
  const [selectedSchema, setSelectedSchema] = useState('');
  const [newSchemaFile, setNewSchemaFile] = useState(null);
  const [nickname, setNickname] = useState('');
  const [fieldDescriptions, setFieldDescriptions] = useState({});
  const [detectedFields, setDetectedFields] = useState([]);
  const [uploadedSchemaData, setUploadedSchemaData] = useState(null);

  // All hooks must be called before any early returns
  const loadAvailableSchemas = async () => {
    try {
      const response = await ApiService.getSchemas();
      setAvailableSchemas(response.nicknames || []);
    } catch (error) {
      console.error('Failed to load schemas:', error);
      toast.error('Failed to load available schemas');
    }
  };

  const handleSchemaSelection = async (nickname) => {
    if (!nickname) return;
    
    setLoading(true);
    try {
      const response = await ApiService.getSchemaByNickname(nickname);
      if (response.success) {
        onOutputSchema(response.data);
        toast.success('Schema loaded successfully!');
      }
    } catch (error) {
      console.error('Failed to load schema:', error);
      toast.error('Failed to load selected schema');
    } finally {
      setLoading(false);
    }
  };

  const onDrop = useCallback((acceptedFiles) => {
    if (acceptedFiles.length === 0) return;
    
    const file = acceptedFiles[0];
    if (file.type !== 'application/json') {
      toast.error('Please upload a JSON file');
      return;
    }
    
    setNewSchemaFile(file);
    
    // Read and parse the file
    const reader = new FileReader();
    reader.onload = (e) => {
      try {
        const schemaData = JSON.parse(e.target.result);
        setUploadedSchemaData(schemaData);
        
        // Extract fields for descriptions
        const fields = extractAllFields(schemaData);
        setDetectedFields(fields);
        setFieldDescriptions({});
        
        toast.success('Schema file loaded successfully!');
      } catch (error) {
        toast.error('Invalid JSON file');
        setNewSchemaFile(null);
        setUploadedSchemaData(null);
      }
    };
    reader.readAsText(file);
  }, []);

  const extractAllFields = (schema, prefix = '') => {
    const fields = [];
    
    if (schema.properties) {
      Object.keys(schema.properties).forEach(key => {
        const currentKey = prefix ? `${prefix}.${key}` : key;
        fields.push(currentKey);
        
        if (schema.properties[key].properties) {
          fields.push(...extractAllFields(schema.properties[key], currentKey));
        }
      });
    } else if (typeof schema === 'object' && schema !== null) {
      Object.keys(schema).forEach(key => {
        const currentKey = prefix ? `${prefix}.${key}` : key;
        fields.push(currentKey);
        
        if (typeof schema[key] === 'object' && schema[key] !== null && !Array.isArray(schema[key])) {
          fields.push(...extractAllFields(schema[key], currentKey));
        }
      });
    }
    
    return fields;
  };

  const handleSaveSchema = async () => {
    if (!newSchemaFile || !nickname.trim()) {
      toast.error('Please provide both a schema file and nickname');
      return;
    }
    
    setLoading(true);
    try {
      const response = await ApiService.uploadOutputSchema(
        newSchemaFile, 
        nickname.trim(), 
        fieldDescriptions
      );
      
      if (response.success) {
        onOutputSchema(response.data.schema);
        toast.success('Schema saved successfully!');
        await loadAvailableSchemas(); // Refresh the list
        
        // Reset form
        setNewSchemaFile(null);
        setUploadedSchemaData(null);
        setNickname('');
        setFieldDescriptions({});
        setDetectedFields([]);
      }
    } catch (error) {
      console.error('Failed to save schema:', error);
      toast.error(error.response?.data?.detail || 'Failed to save schema');
    } finally {
      setLoading(false);
    }
  };

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: {
      'application/json': ['.json'],
    },
    multiple: false,
    disabled: isLoading,
  });

  // Load available schemas on component mount
  useEffect(() => {
    loadAvailableSchemas();
  }, []);

  // Prompt user to upload input first if not available
  if (!inputData) {
    return (
      <div className="text-center py-12">
        <div className="text-6xl mb-4">📤</div>
        <h3 className="text-xl font-semibold text-gray-900 mb-2">Input Required</h3>
        <p className="text-gray-600">Please upload an input file first to configure the output schema.</p>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold text-gray-900 mb-2">🎯 Output Schema Configuration</h2>
        <p className="text-gray-600">Configure your desired output structure by selecting an existing schema or uploading a new one.</p>
      </div>

      {/* Schema Option Selection */}
      <div className="bg-gray-50 rounded-lg p-4">
        <div className="flex space-x-4">
          <label className="flex items-center">
            <input
              type="radio"
              name="schemaOption"
              value="existing"
              checked={schemaOption === 'existing'}
              onChange={(e) => setSchemaOption(e.target.value)}
              className="h-4 w-4 text-primary-600 focus:ring-primary-500 border-gray-300"
            />
            <span className="ml-2 text-sm font-medium text-gray-700">Select from existing schemas</span>
          </label>
          
          <label className="flex items-center">
            <input
              type="radio"
              name="schemaOption"
              value="new"
              checked={schemaOption === 'new'}
              onChange={(e) => setSchemaOption(e.target.value)}
              className="h-4 w-4 text-primary-600 focus:ring-primary-500 border-gray-300"
            />
            <span className="ml-2 text-sm font-medium text-gray-700">Upload new schema</span>
          </label>
        </div>
      </div>

      {/* Existing Schema Selection */}
      {schemaOption === 'existing' && (
        <div className="space-y-4">
          {availableSchemas.length > 0 ? (
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Select a schema:
              </label>
              <div className="flex space-x-2">
                <select
                  value={selectedSchema}
                  onChange={(e) => setSelectedSchema(e.target.value)}
                  className="flex-1 rounded-md border-gray-300 shadow-sm focus:border-primary-500 focus:ring-primary-500"
                >
                  <option value="">Choose from previously saved schemas...</option>
                  {availableSchemas.map((nickname) => (
                    <option key={nickname} value={nickname}>
                      {nickname}
                    </option>
                  ))}
                </select>
                <button
                  onClick={() => handleSchemaSelection(selectedSchema)}
                  disabled={!selectedSchema || isLoading}
                  className="px-4 py-2 bg-primary-600 text-white rounded-md hover:bg-primary-700 disabled:opacity-50 disabled:cursor-not-allowed flex items-center space-x-2"
                >
                  <Target className="h-4 w-4" />
                  <span>Load</span>
                </button>
              </div>
            </div>
          ) : (
            <div className="text-center py-8 bg-gray-50 rounded-lg">
              <FileText className="h-12 w-12 text-gray-400 mx-auto mb-4" />
              <p className="text-gray-600">No existing schemas found.</p>
              <p className="text-sm text-gray-500 mt-1">Upload a new schema to get started.</p>
            </div>
          )}
        </div>
      )}

      {/* New Schema Upload */}
      {schemaOption === 'new' && (
        <div className="space-y-6">
          {/* File Upload */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              Upload schema file (JSON):
            </label>
            <div
              {...getRootProps()}
              className={`${
                isDragActive
                  ? 'border-primary-500 bg-primary-50'
                  : 'border-gray-300 hover:border-gray-400'
              } ${
                isLoading ? 'opacity-50 cursor-not-allowed' : 'cursor-pointer'
              } border-2 border-dashed rounded-lg p-6 text-center transition-colors`}
            >
              <input {...getInputProps()} />
              <Upload className={`h-8 w-8 mx-auto mb-2 ${isDragActive ? 'text-primary-500' : 'text-gray-400'}`} />
              <p className="text-sm text-gray-600">
                {isDragActive ? 'Drop JSON file here' : 'Drag & drop JSON file or click to browse'}
              </p>
              {newSchemaFile && (
                <p className="text-sm text-green-600 mt-2">✅ {newSchemaFile.name}</p>
              )}
            </div>
          </div>

          {/* Nickname Input */}
          {uploadedSchemaData && (
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Schema nickname:
              </label>
              <input
                type="text"
                value={nickname}
                onChange={(e) => setNickname(e.target.value)}
                placeholder="e.g., customer_profile_v1"
                className="w-full rounded-md border-gray-300 shadow-sm focus:border-primary-500 focus:ring-primary-500"
              />
              <p className="text-xs text-gray-500 mt-1">This nickname will be used to identify the schema</p>
            </div>
          )}

          {/* Field Descriptions */}
          {detectedFields.length > 0 && (
            <div>
              <h4 className="text-sm font-medium text-gray-700 mb-3">
                Add Field Descriptions (Optional)
              </h4>
              <p className="text-xs text-gray-500 mb-4">
                Provide descriptions for output fields to help the AI generate better mappings
              </p>
              <p className="text-sm text-gray-600 mb-3">
                <strong>Found {detectedFields.length} output fields:</strong> {detectedFields.join(', ')}
              </p>
              
              <div className="space-y-3 max-h-60 overflow-y-auto">
                {detectedFields.map((field) => (
                  <div key={field}>
                    <label className="block text-xs font-medium text-gray-600 mb-1">
                      Description for '{field}':
                    </label>
                    <input
                      type="text"
                      value={fieldDescriptions[field] || ''}
                      onChange={(e) => setFieldDescriptions(prev => ({
                        ...prev,
                        [field]: e.target.value
                      }))}
                      placeholder="Optional description to guide mapping logic"
                      className="w-full text-sm rounded-md border-gray-300 shadow-sm focus:border-primary-500 focus:ring-primary-500"
                    />
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Save Button */}
          {uploadedSchemaData && nickname && (
            <button
              onClick={handleSaveSchema}
              disabled={isLoading}
              className="w-full bg-primary-600 text-white py-2 px-4 rounded-md hover:bg-primary-700 disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center space-x-2"
            >
              <Save className="h-4 w-4" />
              <span>Save Output Schema</span>
            </button>
          )}
        </div>
      )}

      {/* Schema Preview */}
      {uploadedSchemaData && (
        <div className="bg-gray-50 rounded-lg p-4">
          <h4 className="font-medium text-gray-900 mb-3">Schema Preview</h4>
          <div className="bg-white rounded border max-h-96 overflow-auto p-3">
            <JSONPretty 
              data={uploadedSchemaData}
              theme="monokaiSublime"
              style={{ fontSize: '12px' }}
            />
          </div>
        </div>
      )}

      {/* Current Schema Display */}
      {outputSchema && (
        <div className="space-y-4">
          <div className="bg-green-50 border border-green-200 rounded-lg p-4">
            <h4 className="font-medium text-green-900 mb-2">✅ Active Output Schema</h4>
            <p className="text-green-700"><strong>Nickname:</strong> {outputSchema.nickname}</p>
          </div>
          
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
            <div className="bg-gray-50 rounded-lg p-4">
              <h4 className="font-medium text-gray-900 mb-3">Schema Structure</h4>
              <div className="bg-white rounded border max-h-60 overflow-auto p-3">
                <JSONPretty 
                  data={outputSchema.schema_data}
                  theme="monokaiSublime"
                  style={{ fontSize: '12px' }}
                />
              </div>
            </div>
            
            {outputSchema.field_descriptions && (
              <div className="bg-gray-50 rounded-lg p-4">
                <h4 className="font-medium text-gray-900 mb-3">Field Descriptions</h4>
                <div className="bg-white rounded border max-h-60 overflow-auto p-3">
                  <JSONPretty 
                    data={outputSchema.field_descriptions}
                    theme="monokaiSublime"
                    style={{ fontSize: '12px' }}
                  />
                </div>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
};

export default OutputSchemaSection; 