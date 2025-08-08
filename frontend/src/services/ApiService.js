import axios from 'axios';

// Configure axios defaults
const API_BASE_URL = process.env.REACT_APP_API_URL || 'http://localhost:5000';

const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Add request interceptor for debugging
api.interceptors.request.use(
  (config) => {
    console.log('API Request:', config.method?.toUpperCase(), config.url);
    return config;
  },
  (error) => Promise.reject(error)
);

// Add response interceptor for error handling
api.interceptors.response.use(
  (response) => response,
  (error) => {
    console.error('API Error:', error.response?.data || error.message);
    return Promise.reject(error);
  }
);

class ApiService {
  // Health and Configuration
  static async healthCheck() {
    const response = await api.get('/api/health');
    return response.data;
  }

  static async getConfig() {
    const response = await api.get('/api/config');
    return response.data;
  }

  // Schemas
  static async getSchemas() {
    const response = await api.get('/api/schemas');
    return response.data;
  }

  static async getSchemaByNickname(nickname) {
    const response = await api.get(`/api/schemas/${nickname}`);
    return response.data;
  }

  // File uploads
  static async uploadInputFile(file) {
    const formData = new FormData();
    formData.append('file', file);
    
    const response = await api.post('/api/upload-input', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    });
    return response.data;
  }

  static async uploadOutputSchema(file, nickname, fieldDescriptions = {}) {
    const formData = new FormData();
    formData.append('file', file);
    formData.append('nickname', nickname);
    formData.append('field_descriptions', JSON.stringify(fieldDescriptions));
    
    const response = await api.post('/api/upload-schema', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    });
    return response.data;
  }

  // Async Mappings with Task Tracking
  static async generateMappings(request) {
    const response = await api.post('/api/generate-mappings', request);
    return response.data;
  }

  static async validateMappings(mappings, inputData) {
    const response = await api.post('/api/validate-mappings', {
      mappings,
      input_data: inputData,
    });
    return response.data;
  }

  // Async Data transformation with Task Tracking
  static async transformData(inputData, mappings) {
    const response = await api.post('/api/transform-data', {
      input_data: inputData,
      mappings,
    });
    return response.data;
  }

  // Task Management
  static async getTaskStatus(taskId) {
    const response = await api.get(`/api/task-status/${taskId}`);
    return response.data;
  }

  static async cancelTask(taskId) {
    const response = await api.post(`/api/cancel-task/${taskId}`);
    return response.data;
  }

  // Task Status Polling Utility
  static async pollTaskStatus(taskId, onProgress = null, maxAttempts = 120, interval = 2000) {
    return new Promise((resolve, reject) => {
      let attempts = 0;
      
      const poll = async () => {
        try {
          attempts++;
          const status = await this.getTaskStatus(taskId);
          
          // Call progress callback if provided
          if (onProgress) {
            onProgress(status);
          }
          
          // Check if task is complete
          if (status.state === 'SUCCESS') {
            resolve(status.result);
          } else if (status.state === 'FAILURE') {
            reject(new Error(status.error || 'Task failed'));
          } else if (attempts >= maxAttempts) {
            reject(new Error('Task polling timeout'));
          } else {
            // Continue polling
            setTimeout(poll, interval);
          }
        } catch (error) {
          if (attempts >= maxAttempts) {
            reject(error);
          } else {
            // Retry on error
            setTimeout(poll, interval);
          }
        }
      };
      
      poll();
    });
  }

  // Enhanced API methods with automatic task polling
  static async generateMappingsWithPolling(request, onProgress = null) {
    try {
      // Start the task
      const taskResponse = await this.generateMappings(request);
      
      if (!taskResponse.success) {
        throw new Error(taskResponse.message || 'Failed to start mapping generation');
      }
      
      // Poll for completion
      const result = await this.pollTaskStatus(taskResponse.task_id, onProgress);
      return result;
    } catch (error) {
      throw error;
    }
  }

  static async validateMappingsWithPolling(mappings, inputData, onProgress = null) {
    try {
      // Start the task
      const taskResponse = await this.validateMappings(mappings, inputData);
      
      if (!taskResponse.success) {
        throw new Error(taskResponse.message || 'Failed to start mapping validation');
      }
      
      // Poll for completion
      const result = await this.pollTaskStatus(taskResponse.task_id, onProgress);
      return result;
    } catch (error) {
      throw error;
    }
  }

  static async transformDataWithPolling(inputData, mappings, onProgress = null) {
    try {
      // Start the task
      const taskResponse = await this.transformData(inputData, mappings);
      
      if (!taskResponse.success) {
        throw new Error(taskResponse.message || 'Failed to start data transformation');
      }
      
      // Poll for completion
      const result = await this.pollTaskStatus(taskResponse.task_id, onProgress);
      return result;
    } catch (error) {
      throw error;
    }
  }

  // Batch operations
  static async batchTransform(batchData, onProgress = null) {
    const response = await api.post('/api/batch-transform', { batch_data: batchData });
    
    if (!response.data.success) {
      throw new Error(response.data.message || 'Failed to start batch transformation');
    }
    
    // Poll for completion
    const result = await this.pollTaskStatus(response.data.task_id, onProgress);
    return result;
  }

  // Utility methods
  static createTaskProgressTracker() {
    return {
      progress: 0,
      status: 'Initializing...',
      state: 'PENDING',
      startTime: Date.now(),
      
      update(taskStatus) {
        this.progress = taskStatus.progress || 0;
        this.status = taskStatus.status || 'Processing...';
        this.state = taskStatus.state || 'PENDING';
      },
      
      getElapsedTime() {
        return Date.now() - this.startTime;
      },
      
      isComplete() {
        return this.state === 'SUCCESS' || this.state === 'FAILURE';
      }
    };
  }
}

export default ApiService; 