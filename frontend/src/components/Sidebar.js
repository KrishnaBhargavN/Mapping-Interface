import React from 'react';
import { CheckCircle, XCircle, Settings, List } from 'lucide-react';

const Sidebar = ({ sessionStatus, apiConfigured, activeTab, tabs, onTabChange }) => {
  const StatusIcon = ({ status }) => {
    return status ? (
      <CheckCircle className="h-5 w-5 text-green-500" />
    ) : (
      <XCircle className="h-5 w-5 text-red-500" />
    );
  };

  return (
    <div className="space-y-6">
      {/* Configuration Status */}
      <div className="bg-white rounded-lg shadow-sm border border-gray-200 p-4">
        <div className="flex items-center space-x-2 mb-3">
          <Settings className="h-5 w-5 text-gray-600" />
          <h3 className="font-medium text-gray-900">Configuration</h3>
        </div>
        
        <div className="flex items-center space-x-2">
          <StatusIcon status={apiConfigured} />
          <span className="text-sm text-gray-600">
            {apiConfigured ? 'GROQ API Key configured' : 'GROQ API Key not found'}
          </span>
        </div>
        
        {!apiConfigured && (
          <div className="mt-2 p-2 bg-red-50 border border-red-200 rounded text-xs text-red-700">
            Please set your GROQ_API_KEY in environment variables
          </div>
        )}
      </div>

      {/* Process Steps */}
      <div className="bg-white rounded-lg shadow-sm border border-gray-200 p-4">
        <div className="flex items-center space-x-2 mb-3">
          <List className="h-5 w-5 text-gray-600" />
          <h3 className="font-medium text-gray-900">Process Steps</h3>
        </div>
        
        <div className="space-y-2">
          {[
            { key: 'inputData', label: 'Upload Input File' },
            { key: 'outputSchema', label: 'Select/Upload Output Schema' },
            { key: 'mappings', label: 'Generate Mappings' },
            { key: 'readyToExecute', label: 'Execute Transformation' }
          ].map((step, index) => (
            <div key={step.key} className="flex items-center space-x-2">
              <span className="flex-shrink-0 w-6 h-6 rounded-full bg-gray-100 text-gray-600 text-xs flex items-center justify-center font-medium">
                {index + 1}
              </span>
              <StatusIcon status={sessionStatus[step.key]} />
              <span className="text-sm text-gray-600">{step.label}</span>
            </div>
          ))}
        </div>
      </div>

      {/* Session Status */}
      <div className="bg-white rounded-lg shadow-sm border border-gray-200 p-4">
        <h3 className="font-medium text-gray-900 mb-3">Session Status</h3>
        
        <div className="grid grid-cols-2 gap-3 text-center">
          <div className="p-2 bg-gray-50 rounded">
            <div className="text-xs text-gray-500">Input Data</div>
            <div className="font-medium text-sm">
              {sessionStatus.inputData ? '✅' : '❌'}
            </div>
          </div>
          
          <div className="p-2 bg-gray-50 rounded">
            <div className="text-xs text-gray-500">Output Schema</div>
            <div className="font-medium text-sm">
              {sessionStatus.outputSchema ? '✅' : '❌'}
            </div>
          </div>
          
          <div className="p-2 bg-gray-50 rounded">
            <div className="text-xs text-gray-500">Mappings</div>
            <div className="font-medium text-sm">
              {sessionStatus.mappings ? '✅' : '❌'}
            </div>
          </div>
          
          <div className="p-2 bg-gray-50 rounded">
            <div className="text-xs text-gray-500">Ready to Execute</div>
            <div className="font-medium text-sm">
              {sessionStatus.readyToExecute ? '✅' : '❌'}
            </div>
          </div>
        </div>
      </div>

      {/* Quick Navigation */}
      <div className="bg-white rounded-lg shadow-sm border border-gray-200 p-4">
        <h3 className="font-medium text-gray-900 mb-3">Quick Navigation</h3>
        
        <div className="space-y-1">
          {tabs.map((tab) => (
            <button
              key={tab.id}
              onClick={() => tab.enabled && onTabChange(tab.id)}
              className={`${
                activeTab === tab.id
                  ? 'bg-primary-50 text-primary-700 border-primary-200'
                  : tab.enabled
                    ? 'text-gray-600 hover:bg-gray-50 hover:text-gray-900'
                    : 'text-gray-300 cursor-not-allowed'
              } w-full text-left px-3 py-2 rounded-md text-sm border transition-colors flex items-center space-x-2`}
              disabled={!tab.enabled}
            >
              <span>{tab.icon}</span>
              <span>{tab.label}</span>
            </button>
          ))}
        </div>
      </div>
    </div>
  );
};

export default Sidebar; 