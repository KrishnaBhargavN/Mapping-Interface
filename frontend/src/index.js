import React from 'react';
import ReactDOM from 'react-dom/client';
import './index.css';
import App from './App';
import { Toaster } from 'react-hot-toast';

const root = ReactDOM.createRoot(document.getElementById('root'));
root.render(
  <React.StrictMode>
    <App />
    <Toaster 
      position="top-right"
      toastOptions={{
        duration: 4000,
        style: {
          background: '#363636',
          color: '#fff',
        },
        success: {
          duration: 3000,
          theme: {
            primary: '#22c55e',
            secondary: '#dcfce7',
          },
        },
        error: {
          duration: 5000,
          theme: {
            primary: '#ef4444',
            secondary: '#fef2f2',
          },
        },
      }}
    />
  </React.StrictMode>
); 