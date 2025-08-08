import React, { useCallback } from 'react';
import { useDropzone } from 'react-dropzone';
import toast from 'react-hot-toast';
import { Upload, File, Check } from 'lucide-react';
import JSONPretty from 'react-json-pretty';
import ApiService from '../services/ApiService';

const InputSection = ({ inputData, onInputData, isLoading, setLoading }) => {
  const onDrop = useCallback(async (acceptedFiles) => {
    if (acceptedFiles.length === 0) return;
    
    const file = acceptedFiles[0];
    const allowedTypes = ['json', 'csv', 'xlsx', 'xls', 'txt'];
    const fileExtension = file.name.split('.').pop().toLowerCase();
    
    if (!allowedTypes.includes(fileExtension)) {
      toast.error(`Unsupported file type: ${fileExtension}. Please upload JSON, CSV, Excel, or TXT files.`);
      return;
    }
    
    setLoading(true);
    try {
      const response = await ApiService.uploadInputFile(file);
      
      if (response.success) {
        onInputData(response.data);
        toast.success('File processed successfully!');
      } else {
        toast.error(response.message || 'Failed to process file');
      }
    } catch (error) {
      console.error('File upload error:', error);
      toast.error(error.response?.data?.detail || 'Failed to process file');
    } finally {
      setLoading(false);
    }
  }, [onInputData, setLoading]);

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: {
      'application/json': ['.json'],
      'text/csv': ['.csv'],
      'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet': ['.xlsx'],
      'application/vnd.ms-excel': ['.xls'],
      'text/plain': ['.txt'],
    },
    multiple: false,
    disabled: isLoading,
  });

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold text-gray-900 mb-2">📁 Input Data Upload</h2>
        <p className="text-gray-600">Upload your input file (JSON, CSV, Excel, TXT) to begin the transformation process.</p>
      </div>

      {/* File Upload Area */}
      <div
        {...getRootProps()}
        className={`${
          isDragActive
            ? 'border-primary-500 bg-primary-50'
            : 'border-gray-300 hover:border-gray-400'
        } ${
          isLoading ? 'opacity-50 cursor-not-allowed' : 'cursor-pointer'
        } border-2 border-dashed rounded-lg p-8 text-center transition-colors`}
      >
        <input {...getInputProps()} />
        
        <div className="space-y-4">
          <div className="flex justify-center">
            <Upload className={`h-12 w-12 ${isDragActive ? 'text-primary-500' : 'text-gray-400'}`} />
          </div>
          
          <div>
            <p className="text-lg font-medium text-gray-900">
              {isDragActive ? 'Drop your file here' : 'Drag & drop your file here'}
            </p>
            <p className="text-sm text-gray-500 mt-1">
              or click to browse files
            </p>
          </div>
          
          <div className="flex justify-center space-x-2 text-xs text-gray-500">
            <span className="px-2 py-1 bg-gray-100 rounded">JSON</span>
            <span className="px-2 py-1 bg-gray-100 rounded">CSV</span>
            <span className="px-2 py-1 bg-gray-100 rounded">Excel</span>
            <span className="px-2 py-1 bg-gray-100 rounded">TXT</span>
          </div>
        </div>
      </div>

      {/* Success Message */}
      {inputData && (
        <div className="bg-green-50 border border-green-200 rounded-lg p-4">
          <div className="flex items-center space-x-2">
            <Check className="h-5 w-5 text-green-600" />
            <span className="text-green-800 font-medium">
              Successfully processed {inputData.file_name}
            </span>
          </div>
        </div>
      )}

      {/* Data Preview */}
      {inputData && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          {/* Sample Data */}
          <div className="bg-gray-50 rounded-lg p-4">
            <div className="flex items-center space-x-2 mb-3">
              <File className="h-5 w-5 text-gray-600" />
              <h3 className="font-semibold text-gray-900">Sample Data</h3>
            </div>
            
            <div className="bg-white rounded border max-h-96 overflow-auto p-3">
              <JSONPretty 
                data={inputData.data}
                theme="monokaiSublime"
                style={{ fontSize: '12px' }}
              />
            </div>
          </div>

          {/* Extracted Schema */}
          <div className="bg-gray-50 rounded-lg p-4">
            <div className="flex items-center space-x-2 mb-3">
              <div className="h-5 w-5 text-gray-600">🏗️</div>
              <h3 className="font-semibold text-gray-900">Extracted Schema</h3>
            </div>
            
            <div className="bg-white rounded border max-h-96 overflow-auto p-3">
              <JSONPretty 
                data={inputData.schema_data}
                theme="monokaiSublime"
                style={{ fontSize: '12px' }}
              />
            </div>
          </div>
        </div>
      )}

      {/* File Info */}
      {inputData && (
        <div className="bg-blue-50 border border-blue-200 rounded-lg p-4">
          <h4 className="font-medium text-blue-900 mb-2">File Information</h4>
          <div className="grid grid-cols-2 gap-4 text-sm">
            <div>
              <span className="text-blue-700 font-medium">File Name:</span>
              <span className="text-blue-600 ml-2">{inputData.file_name}</span>
            </div>
            <div>
              <span className="text-blue-700 font-medium">File Type:</span>
              <span className="text-blue-600 ml-2 uppercase">{inputData.file_type}</span>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default InputSection; 