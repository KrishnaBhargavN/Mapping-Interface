import React from 'react';
import { Target } from 'lucide-react';

const Header = () => {
  return (
    <header className="bg-gradient-primary text-white shadow-lg">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex items-center justify-between h-16">
          <div className="flex items-center space-x-3">
            <Target className="h-8 w-8" />
            <div>
              <h1 className="text-xl font-bold">GroqY JSON Mapper</h1>
              <p className="text-sm text-blue-100">AI-Powered JSON Data Transformation</p>
            </div>
          </div>
          
          <div className="flex items-center space-x-4">
            <div className="text-sm">
              <span className="text-blue-100">Powered by</span>
              <span className="font-semibold ml-1">Groq AI</span>
            </div>
          </div>
        </div>
      </div>
    </header>
  );
};

export default Header; 