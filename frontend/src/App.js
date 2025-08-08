import React, { useState, useEffect } from 'react';
import { BrowserRouter as Router, Routes, Route } from 'react-router-dom';
import axios from 'axios';
import toast from 'react-hot-toast';

// Components
import Header from './components/Header';
import Sidebar from './components/Sidebar';
import InputSection from './components/InputSection';
import OutputSchemaSection from './components/OutputSchemaSection';
import MappingSection from './components/MappingSection';
import ExecutionSection from './components/ExecutionSection';
import TaskProgressModal from './components/TaskProgressModal';
import ApiService from './services/ApiService';

function App() {
  // Application state
  const [appState, setAppState] = useState({
    inputData: null,
    outputSchema: null,
    mappings: null,
    isLoading: false,
    apiConfigured: false
  });

  const [activeTab, setActiveTab] = useState('input');
  
  // Task progress state
  const [taskProgress, setTaskProgress] = useState({
    isVisible: false,
    taskId: null,
    title: 'Processing...',
    tracker: null
  });

  // Check API configuration on load
  useEffect(() => {
    checkApiConfig();
  }, []);

  const checkApiConfig = async () => {
    try {
      const response = await ApiService.getConfig();
      setAppState(prev => ({
        ...prev,
        apiConfigured: response.groq_api_configured
      }));
      
      if (!response.groq_api_configured) {
        toast.error('GROQ API Key not configured! Please set your GROQ_API_KEY in environment variables.');
      }
    } catch (error) {
      toast.error('Failed to check API configuration');
      console.error('API config check failed:', error);
      // Set apiConfigured to false on error
      setAppState(prev => ({
        ...prev,
        apiConfigured: false
      }));
    }
  };

  const updateAppState = (updates) => {
    setAppState(prev => ({ ...prev, ...updates }));
  };

  const setLoading = (loading) => {
    setAppState(prev => ({ ...prev, isLoading: loading }));
  };

  // Task progress management
  const showTaskProgress = (title, taskId = null) => {
    const tracker = ApiService.createTaskProgressTracker();
    setTaskProgress({
      isVisible: true,
      taskId,
      title,
      tracker
    });
    return tracker;
  };

  const hideTaskProgress = () => {
    setTaskProgress(prev => ({ ...prev, isVisible: false }));
  };

  const cancelCurrentTask = async () => {
    if (taskProgress.taskId) {
      try {
        await ApiService.cancelTask(taskProgress.taskId);
        toast.success('Task cancelled successfully');
        hideTaskProgress();
      } catch (error) {
        toast.error('Failed to cancel task: ' + error.message);
      }
    }
  };

  // Calculate session status
  const sessionStatus = {
    inputData: !!appState.inputData,
    outputSchema: !!appState.outputSchema,
    mappings: !!appState.mappings,
    readyToExecute: !!(appState.inputData && appState.outputSchema && appState.mappings)
  };

  const tabs = [
    { id: 'input', label: 'Input', icon: '📁', enabled: true },
    { id: 'schema', label: 'Output Schema', icon: '🎯', enabled: true },
    { id: 'mappings', label: 'Mappings', icon: '🗺️', enabled: !!appState.inputData && !!appState.outputSchema },
    { id: 'execute', label: 'Execute', icon: '⚡', enabled: !!appState.mappings }
  ];

  return (
    <Router>
      <div className="min-h-screen bg-gray-50">
        <Header />
        
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
          <div className="grid grid-cols-1 lg:grid-cols-4 gap-8">
            
            {/* Sidebar */}
            <div className="lg:col-span-1">
              <Sidebar 
                sessionStatus={sessionStatus}
                apiConfigured={appState.apiConfigured}
                activeTab={activeTab}
                tabs={tabs}
                onTabChange={setActiveTab}
              />
            </div>

            {/* Main Content */}
            <div className="lg:col-span-3">
              <div className="bg-white rounded-lg shadow-sm border border-gray-200">
                
                {/* Tab Navigation */}
                <div className="border-b border-gray-200">
                  <nav className="flex space-x-8 px-6" aria-label="Tabs">
                    {tabs.map((tab) => (
                      <button
                        key={tab.id}
                        onClick={() => tab.enabled && setActiveTab(tab.id)}
                        className={`${
                          activeTab === tab.id
                            ? 'border-primary-500 text-primary-600'
                            : tab.enabled 
                              ? 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'
                              : 'border-transparent text-gray-300 cursor-not-allowed'
                        } whitespace-nowrap py-4 px-1 border-b-2 font-medium text-sm flex items-center space-x-2 transition-colors`}
                        disabled={!tab.enabled}
                      >
                        <span className="text-lg">{tab.icon}</span>
                        <span>{tab.label}</span>
                      </button>
                    ))}
                  </nav>
                </div>

                {/* Tab Content */}
                <div className="p-6">
                  {activeTab === 'input' && (
                    <InputSection 
                      inputData={appState.inputData}
                      onInputData={(data) => updateAppState({ inputData: data })}
                      isLoading={appState.isLoading}
                      setLoading={setLoading}
                    />
                  )}
                  
                  {activeTab === 'schema' && (
                    <OutputSchemaSection 
                      inputData={appState.inputData}
                      outputSchema={appState.outputSchema}
                      onOutputSchema={(schema) => updateAppState({ outputSchema: schema })}
                      isLoading={appState.isLoading}
                      setLoading={setLoading}
                    />
                  )}
                  
                  {activeTab === 'mappings' && (
                    <MappingSection 
                      inputData={appState.inputData}
                      outputSchema={appState.outputSchema}
                      mappings={appState.mappings}
                      onMappings={(mappings) => updateAppState({ mappings })}
                      isLoading={appState.isLoading}
                      setLoading={setLoading}
                      showTaskProgress={showTaskProgress}
                      hideTaskProgress={hideTaskProgress}
                    />
                  )}
                  
                  {activeTab === 'execute' && (
                    <ExecutionSection 
                      inputData={appState.inputData}
                      mappings={appState.mappings}
                      isLoading={appState.isLoading}
                      setLoading={setLoading}
                      showTaskProgress={showTaskProgress}
                      hideTaskProgress={hideTaskProgress}
                    />
                  )}
                </div>
              </div>
            </div>
          </div>
        </div>

        {/* Task Progress Modal */}
        <TaskProgressModal
          isOpen={taskProgress.isVisible}
          onClose={hideTaskProgress}
          taskStatus={taskProgress.tracker || { state: 'PENDING', progress: 0, status: 'Initializing...' }}
          onCancel={taskProgress.taskId ? cancelCurrentTask : null}
          title={taskProgress.title}
        />

        {/* Loading Overlay */}
        {appState.isLoading && (
          <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
            <div className="bg-white rounded-lg p-6 flex items-center space-x-3">
              <div className="animate-spin rounded-full h-6 w-6 border-b-2 border-primary-600"></div>
              <span className="text-gray-700 font-medium">Processing...</span>
            </div>
          </div>
        )}
      </div>
    </Router>
  );
}

export default App; 