import React, { useState } from 'react';
import toast from 'react-hot-toast';
import { Play, Download, FileText, Database } from 'lucide-react';
import JSONPretty from 'react-json-pretty';
import ApiService from '../services/ApiService';

const ExecutionSection = ({ inputData, mappings, isLoading, setLoading, showTaskProgress, hideTaskProgress }) => {
  const [transformedData, setTransformedData] = useState(null);
  const [transformationTime, setTransformationTime] = useState(null);

  // Prompt user to complete prerequisites
  if (!mappings) {
    return (
      <div className="text-center py-12">
        <div className="text-6xl mb-4">⚡</div>
        <h3 className="text-xl font-semibold text-gray-900 mb-2">Mappings Required</h3>
        <p className="text-gray-600">Please generate mappings first to execute the transformation.</p>
      </div>
    );
  }

  const executeTransformation = async () => {
    const startTime = Date.now();
    
    try {
      // Show task progress modal
      const tracker = showTaskProgress('Transforming Data...');
      
      // Use async API with task polling
      const result = await ApiService.transformDataWithPolling(inputData.data, mappings.mappings, (status) => {
        tracker.update(status);
      });
      
      if (result.success) {
        setTransformedData(result.data.transformed_data);
        const endTime = Date.now();
        setTransformationTime(endTime - startTime);
        toast.success('🎉 Data transformation completed successfully!');
        hideTaskProgress();
      } else {
        toast.error(result.message || 'Transformation failed');
        hideTaskProgress();
      }
    } catch (error) {
      console.error('Transformation error:', error);
      toast.error('Failed to transform data: ' + (error.message || 'Unknown error'));
      hideTaskProgress();
    }
  };

  const downloadJSON = () => {
    if (!transformedData) return;
    
    const dataStr = JSON.stringify(transformedData, null, 2);
    const dataBlob = new Blob([dataStr], { type: 'application/json' });
    const url = URL.createObjectURL(dataBlob);
    
    const link = document.createElement('a');
    link.href = url;
    link.download = 'transformed_output.json';
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    URL.revokeObjectURL(url);
    
    toast.success('JSON file downloaded!');
  };

  const downloadCSV = () => {
    if (!transformedData) return;
    
    try {
      // Convert JSON to CSV
      const flattenObject = (obj, prefix = '') => {
        const flattened = {};
        for (const key in obj) {
          if (obj[key] && typeof obj[key] === 'object' && !Array.isArray(obj[key])) {
            Object.assign(flattened, flattenObject(obj[key], `${prefix}${key}.`));
          } else {
            flattened[`${prefix}${key}`] = obj[key];
          }
        }
        return flattened;
      };

      const flatData = flattenObject(transformedData);
      const headers = Object.keys(flatData);
      const values = Object.values(flatData);
      
      const csvContent = [
        headers.join(','),
        values.map(value => 
          typeof value === 'string' && value.includes(',') 
            ? `"${value}"` 
            : value
        ).join(',')
      ].join('\n');
      
      const dataBlob = new Blob([csvContent], { type: 'text/csv' });
      const url = URL.createObjectURL(dataBlob);
      
      const link = document.createElement('a');
      link.href = url;
      link.download = 'transformed_output.csv';
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
      URL.revokeObjectURL(url);
      
      toast.success('CSV file downloaded!');
    } catch (error) {
      console.error('CSV conversion error:', error);
      toast.error('Failed to convert to CSV');
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold text-gray-900 mb-2">⚡ Execute Transformation</h2>
        <p className="text-gray-600">
          Apply the generated mappings to transform your input data to the desired output format.
        </p>
      </div>

      {/* Execution Controls */}
      <div className="bg-gradient-purple rounded-lg p-6 text-white">
        <div className="flex items-center justify-between">
          <div>
            <h3 className="text-lg font-semibold mb-2">Ready to Transform</h3>
            <p className="text-purple-100">
              Click the button below to apply {mappings.mappings.length} mappings to your data.
            </p>
          </div>
          <button
            onClick={executeTransformation}
            disabled={isLoading}
            className="bg-white text-purple-600 px-6 py-3 rounded-lg font-medium hover:bg-purple-50 disabled:opacity-50 disabled:cursor-not-allowed flex items-center space-x-2 transition-colors"
          >
            <Play className="h-5 w-5" />
            <span>Transform Data</span>
          </button>
        </div>
      </div>

      {/* Transformation Results */}
      {transformedData && (
        <div className="space-y-6">
          {/* Success Message */}
          <div className="bg-green-50 border border-green-200 rounded-lg p-4">
            <div className="flex items-center justify-between">
              <div className="flex items-center space-x-2">
                <div className="h-8 w-8 bg-green-100 rounded-full flex items-center justify-center">
                  ✅
                </div>
                <div>
                  <h4 className="font-medium text-green-900">Transformation Completed</h4>
                  <p className="text-sm text-green-700">
                    {transformationTime && `Completed in ${transformationTime}ms`}
                  </p>
                </div>
              </div>
              <div className="text-sm text-green-600">
                {mappings.mappings.length} mappings applied
              </div>
            </div>
          </div>

          {/* Data Comparison */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            {/* Input Data */}
            <div className="bg-gray-50 rounded-lg p-4">
              <div className="flex items-center space-x-2 mb-3">
                <Database className="h-5 w-5 text-gray-600" />
                <h4 className="font-semibold text-gray-900">Input Data</h4>
              </div>
              <div className="bg-white rounded border max-h-96 overflow-auto p-3">
                <JSONPretty 
                  data={inputData.data}
                  theme="monokaiSublime"
                  style={{ fontSize: '12px' }}
                />
              </div>
            </div>

            {/* Transformed Output */}
            <div className="bg-green-50 rounded-lg p-4">
              <div className="flex items-center space-x-2 mb-3">
                <div className="h-5 w-5 text-green-600">📤</div>
                <h4 className="font-semibold text-green-900">Transformed Output</h4>
              </div>
              <div className="bg-white rounded border max-h-96 overflow-auto p-3">
                <JSONPretty 
                  data={transformedData}
                  theme="monokaiSublime"
                  style={{ fontSize: '12px' }}
                />
              </div>
            </div>
          </div>

          {/* Download Section */}
          <div className="bg-white border border-gray-200 rounded-lg p-6">
            <div className="flex items-center space-x-2 mb-4">
              <Download className="h-5 w-5 text-gray-600" />
              <h4 className="font-semibold text-gray-900">Download Results</h4>
            </div>
            
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <button
                onClick={downloadJSON}
                className="flex items-center justify-center space-x-2 bg-blue-600 text-white px-4 py-3 rounded-lg hover:bg-blue-700 transition-colors"
              >
                <FileText className="h-5 w-5" />
                <span>Download JSON</span>
              </button>
              
              <button
                onClick={downloadCSV}
                className="flex items-center justify-center space-x-2 bg-green-600 text-white px-4 py-3 rounded-lg hover:bg-green-700 transition-colors"
              >
                <div className="h-5 w-5">📊</div>
                <span>Download CSV</span>
              </button>
            </div>
            
            <p className="text-sm text-gray-500 mt-3">
              Download your transformed data in JSON or CSV format for further use.
            </p>
          </div>

          {/* Transformation Summary */}
          <div className="bg-blue-50 border border-blue-200 rounded-lg p-4">
            <h4 className="font-medium text-blue-900 mb-3">Transformation Summary</h4>
            <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-sm">
              <div>
                <div className="text-blue-700 font-medium">Input File:</div>
                <div className="text-blue-600">{inputData.file_name}</div>
              </div>
              <div>
                <div className="text-blue-700 font-medium">Mappings Applied:</div>
                <div className="text-blue-600">{mappings.mappings.length}</div>
              </div>
              <div>
                <div className="text-blue-700 font-medium">Processing Time:</div>
                <div className="text-blue-600">{transformationTime}ms</div>
              </div>
              <div>
                <div className="text-blue-700 font-medium">Output Fields:</div>
                <div className="text-blue-600">{Object.keys(transformedData).length}</div>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default ExecutionSection; 