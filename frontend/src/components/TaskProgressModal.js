import React from 'react';

const TaskProgressModal = ({ 
  isOpen, 
  onClose, 
  taskStatus, 
  onCancel,
  title = "Processing..."
}) => {
  if (!isOpen) return null;

  const getProgressColor = () => {
    if (taskStatus.state === 'FAILURE') return 'bg-red-500';
    if (taskStatus.state === 'SUCCESS') return 'bg-green-500';
    return 'bg-blue-500';
  };

  const getStateIcon = () => {
    switch (taskStatus.state) {
      case 'SUCCESS':
        return '✅';
      case 'FAILURE':
        return '❌';
      case 'PROGRESS':
        return '⏳';
      default:
        return '⏳';
    }
  };

  const formatElapsedTime = (milliseconds) => {
    const seconds = Math.floor(milliseconds / 1000);
    const minutes = Math.floor(seconds / 60);
    const remainingSeconds = seconds % 60;
    
    if (minutes > 0) {
      return `${minutes}m ${remainingSeconds}s`;
    }
    return `${remainingSeconds}s`;
  };

  return (
    <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
      <div className="bg-white rounded-lg p-6 w-96 max-w-md mx-4">
        {/* Header */}
        <div className="flex items-center justify-between mb-4">
          <h3 className="text-lg font-semibold text-gray-900 flex items-center">
            <span className="text-2xl mr-2">{getStateIcon()}</span>
            {title}
          </h3>
          {taskStatus.state !== 'PROGRESS' && (
            <button
              onClick={onClose}
              className="text-gray-400 hover:text-gray-600 text-xl"
            >
              ✕
            </button>
          )}
        </div>

        {/* Progress Bar */}
        <div className="mb-4">
          <div className="flex justify-between text-sm text-gray-600 mb-1">
            <span>Progress</span>
            <span>{Math.round(taskStatus.progress || 0)}%</span>
          </div>
          <div className="w-full bg-gray-200 rounded-full h-2">
            <div
              className={`h-2 rounded-full transition-all duration-300 ${getProgressColor()}`}
              style={{ width: `${taskStatus.progress || 0}%` }}
            ></div>
          </div>
        </div>

        {/* Status Message */}
        <div className="mb-4">
          <p className="text-sm text-gray-700 bg-gray-50 p-3 rounded">
            {taskStatus.status || 'Initializing...'}
          </p>
        </div>

        {/* Task Details */}
        <div className="mb-4 text-xs text-gray-500 space-y-1">
          <div className="flex justify-between">
            <span>State:</span>
            <span className="font-mono">{taskStatus.state}</span>
          </div>
          <div className="flex justify-between">
            <span>Elapsed Time:</span>
            <span className="font-mono">
              {formatElapsedTime(taskStatus.getElapsedTime ? taskStatus.getElapsedTime() : 0)}
            </span>
          </div>
        </div>

        {/* Action Buttons */}
        <div className="flex space-x-3">
          {taskStatus.state === 'PROGRESS' && onCancel && (
            <button
              onClick={onCancel}
              className="flex-1 px-4 py-2 bg-red-500 text-white rounded hover:bg-red-600 transition-colors"
            >
              Cancel Task
            </button>
          )}
          
          {taskStatus.state !== 'PROGRESS' && (
            <button
              onClick={onClose}
              className="flex-1 px-4 py-2 bg-gray-500 text-white rounded hover:bg-gray-600 transition-colors"
            >
              Close
            </button>
          )}
        </div>

        {/* Error Details */}
        {taskStatus.state === 'FAILURE' && taskStatus.error && (
          <div className="mt-4 p-3 bg-red-50 border border-red-200 rounded">
            <h4 className="text-sm font-medium text-red-800 mb-1">Error Details:</h4>
            <p className="text-sm text-red-700 font-mono">{taskStatus.error}</p>
          </div>
        )}

        {/* Loading Animation */}
        {taskStatus.state === 'PROGRESS' && (
          <div className="mt-4 flex justify-center">
            <div className="animate-spin rounded-full h-6 w-6 border-b-2 border-blue-600"></div>
          </div>
        )}
      </div>
    </div>
  );
};

export default TaskProgressModal; 