import React, { useState, useEffect } from 'react';
import toast from 'react-hot-toast';
import { Brain, RefreshCw, CheckCircle, XCircle, AlertCircle } from 'lucide-react';
import ApiService from '../services/ApiService';

const MappingSection = ({ inputData, outputSchema, mappings, onMappings, isLoading, setLoading, showTaskProgress, hideTaskProgress }) => {
  const [userModifications, setUserModifications] = useState('');
  const [validationResults, setValidationResults] = useState(null);
  const [isValidating, setIsValidating] = useState(false);

  // Auto-validate mappings when they change
  useEffect(() => {
    if (mappings && inputData) {
      validateMappings();
    }
  }, [mappings, inputData]);

  // Prompt user to complete prerequisites
  if (!inputData || !outputSchema) {
    return (
      <div className="text-center py-12">
        <div className="text-6xl mb-4">🗺️</div>
        <h3 className="text-xl font-semibold text-gray-900 mb-2">Prerequisites Required</h3>
        <p className="text-gray-600 mb-4">
          Please complete the input and output schema configuration first.
        </p>
        <div className="space-y-2 text-sm text-gray-500">
          <div className="flex items-center justify-center space-x-2">
            {inputData ? (
              <CheckCircle className="h-4 w-4 text-green-500" />
            ) : (
              <XCircle className="h-4 w-4 text-red-500" />
            )}
            <span>Input Data</span>
          </div>
          <div className="flex items-center justify-center space-x-2">
            {outputSchema ? (
              <CheckCircle className="h-4 w-4 text-green-500" />
            ) : (
              <XCircle className="h-4 w-4 text-red-500" />
            )}
            <span>Output Schema</span>
          </div>
        </div>
      </div>
    );
  }

  const generateMappings = async () => {
    try {
      const request = {
        input_schema: inputData.schema_data,
        output_schema: outputSchema.schema_data,
        field_descriptions: outputSchema.field_descriptions,
        user_modifications: userModifications.trim() || null,
      };

      // Show task progress modal
      const tracker = showTaskProgress('Generating AI Mappings...');
      
      // Use async API with task polling
      const result = await ApiService.generateMappingsWithPolling(request, (status) => {
        tracker.update(status);
      });
      
      if (result.success) {
        onMappings(result.data);
        toast.success('🎉 AI Mappings generated successfully!');
        hideTaskProgress();
      } else {
        toast.error(result.message || 'Failed to generate mappings');
        hideTaskProgress();
      }
    } catch (error) {
      console.error('Mapping generation error:', error);
      toast.error('Failed to generate mappings: ' + (error.message || 'Unknown error'));
      hideTaskProgress();
    }
  };

  const validateMappings = async () => {
    if (!mappings || !inputData) return;
    
    setIsValidating(true);
    try {
      // Use async validation with polling
      const result = await ApiService.validateMappingsWithPolling(mappings.mappings, inputData.data);
      
      if (result.success) {
        setValidationResults(result.data);
        toast.success('Mappings validated successfully!');
      }
    } catch (error) {
      console.error('Validation error:', error);
      toast.error('Failed to validate mappings: ' + (error.message || 'Unknown error'));
    } finally {
      setIsValidating(false);
    }
  };

  const regenerateMappings = async () => {
    onMappings(null);
    await generateMappings();
  };

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold text-gray-900 mb-2">🤖 AI Mapping Generation</h2>
        <p className="text-gray-600">
          Generate intelligent field mappings between your input and output schemas using AI.
        </p>
      </div>

      {/* Generation Controls */}
      <div className="bg-gray-50 rounded-lg p-6 space-y-4">
        <div>
          <label className="block text-sm font-medium text-gray-700 mb-2">
            Additional instructions for mapping (Optional):
          </label>
          <textarea
            value={userModifications}
            onChange={(e) => setUserModifications(e.target.value)}
            placeholder="e.g., 'Use total_amount as sum of price and tax', 'Convert dates to ISO format'"
            className="w-full h-24 rounded-md border-gray-300 shadow-sm focus:border-primary-500 focus:ring-primary-500"
          />
          <p className="text-xs text-gray-500 mt-1">
            Provide specific instructions to guide the AI mapping process
          </p>
        </div>

        <div className="flex space-x-3">
          <button
            onClick={generateMappings}
            disabled={isLoading}
            className="flex-1 bg-primary-600 text-white py-2 px-4 rounded-md hover:bg-primary-700 disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center space-x-2"
          >
            <Brain className="h-4 w-4" />
            <span>Generate Mappings</span>
          </button>

          {mappings && (
            <button
              onClick={regenerateMappings}
              disabled={isLoading}
              className="px-4 py-2 bg-gray-600 text-white rounded-md hover:bg-gray-700 disabled:opacity-50 disabled:cursor-not-allowed flex items-center space-x-2"
            >
              <RefreshCw className="h-4 w-4" />
              <span>Regenerate</span>
            </button>
          )}
        </div>
      </div>

      {/* Generated Mappings */}
      {mappings && (
        <div className="space-y-6">
          {/* Strategy Explanation */}
          <div className="bg-blue-50 border border-blue-200 rounded-lg p-4">
            <h4 className="font-medium text-blue-900 mb-2">🧠 AI Strategy</h4>
            <p className="text-blue-800">{mappings.explanation}</p>
          </div>

          {/* Mappings Table */}
          <div className="bg-white border border-gray-200 rounded-lg overflow-hidden">
            <div className="px-6 py-4 bg-gray-50 border-b border-gray-200">
              <h4 className="font-medium text-gray-900">Generated Mappings</h4>
            </div>
            
            <div className="overflow-x-auto">
              <table className="min-w-full divide-y divide-gray-200">
                <thead className="bg-gray-50">
                  <tr>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                      Output Field
                    </th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                      Formula
                    </th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                      Input Fields
                    </th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                      Description
                    </th>
                  </tr>
                </thead>
                <tbody className="bg-white divide-y divide-gray-200">
                  {mappings.mappings.map((mapping, index) => (
                    <tr key={index} className="hover:bg-gray-50">
                      <td className="px-6 py-4 whitespace-nowrap">
                        <div className="text-sm font-medium text-gray-900">
                          {mapping.output_field}
                        </div>
                      </td>
                      <td className="px-6 py-4">
                        <div className="text-sm text-gray-900 font-mono bg-gray-100 px-2 py-1 rounded">
                          {mapping.formula}
                        </div>
                      </td>
                      <td className="px-6 py-4">
                        <div className="text-sm text-gray-900">
                          {mapping.input_fields.join(', ')}
                        </div>
                      </td>
                      <td className="px-6 py-4">
                        <div className="text-sm text-gray-500">
                          {mapping.description || 'No description'}
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          {/* Validation Results */}
          {validationResults && (
            <div className="space-y-4">
              <div className="flex items-center justify-between">
                <h4 className="font-medium text-gray-900">✅ Validation Results</h4>
                {isValidating && (
                  <div className="flex items-center space-x-2 text-sm text-gray-500">
                    <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-primary-600"></div>
                    <span>Validating...</span>
                  </div>
                )}
              </div>

              {/* Validation Metrics */}
              <div className="grid grid-cols-3 gap-4">
                <div className="bg-green-50 border border-green-200 rounded-lg p-4 text-center">
                  <div className="text-2xl font-bold text-green-600">
                    {validationResults.valid_count}
                  </div>
                  <div className="text-sm text-green-700">Valid Mappings</div>
                </div>
                
                <div className="bg-blue-50 border border-blue-200 rounded-lg p-4 text-center">
                  <div className="text-2xl font-bold text-blue-600">
                    {validationResults.total_count}
                  </div>
                  <div className="text-sm text-blue-700">Total Mappings</div>
                </div>
                
                <div className="bg-purple-50 border border-purple-200 rounded-lg p-4 text-center">
                  <div className="text-2xl font-bold text-purple-600">
                    {validationResults.success_rate.toFixed(1)}%
                  </div>
                  <div className="text-sm text-purple-700">Success Rate</div>
                </div>
              </div>

              {/* Individual Validation Results */}
              <div className="space-y-2">
                {Object.entries(validationResults.results).map(([field, result]) => (
                  <div
                    key={field}
                    className={`p-3 rounded-lg border ${
                      result.valid
                        ? 'bg-green-50 border-green-200'
                        : 'bg-red-50 border-red-200'
                    }`}
                  >
                    <div className="flex items-start space-x-2">
                      {result.valid ? (
                        <CheckCircle className="h-5 w-5 text-green-600 mt-0.5" />
                      ) : (
                        <XCircle className="h-5 w-5 text-red-600 mt-0.5" />
                      )}
                      <div className="flex-1">
                        <div className={`font-medium ${
                          result.valid ? 'text-green-800' : 'text-red-800'
                        }`}>
                          {field}
                        </div>
                        <div className={`text-sm ${
                          result.valid ? 'text-green-700' : 'text-red-700'
                        }`}>
                          {result.valid ? (
                            <span>✅ Result: {JSON.stringify(result.result)}</span>
                          ) : (
                            <span>❌ Error: {result.error}</span>
                          )}
                        </div>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Success Message */}
          {validationResults && validationResults.success_rate > 80 && (
            <div className="bg-green-50 border border-green-200 rounded-lg p-4">
              <div className="flex items-center space-x-2">
                <CheckCircle className="h-5 w-5 text-green-600" />
                <span className="text-green-800 font-medium">
                  Excellent! Your mappings have a high success rate. Ready to proceed to execution.
                </span>
              </div>
            </div>
          )}

          {/* Warning Message */}
          {validationResults && validationResults.success_rate < 50 && (
            <div className="bg-yellow-50 border border-yellow-200 rounded-lg p-4">
              <div className="flex items-center space-x-2">
                <AlertCircle className="h-5 w-5 text-yellow-600" />
                <span className="text-yellow-800 font-medium">
                  Warning: Low success rate detected. Consider regenerating mappings or providing more specific instructions.
                </span>
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
};

export default MappingSection; 