import React, { useState, useEffect } from 'react';
import { uploadSubmission, startBenchmark } from '../api/client';
import { useWebSocket } from '../hooks/useWebSocket';

export const SubmissionForm: React.FC = () => {
  const [apiKey, setApiKey] = useState(localStorage.getItem('crucible_api_key') || '');
  const [file, setFile] = useState<File | null>(null);
  const [language, setLanguage] = useState('go');
  const [concurrency, setConcurrency] = useState(100);
  const [rps, setRps] = useState(200);
  const [duration, setDuration] = useState(60);

  const [status, setStatus] = useState<string>('');
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [uploadProgress, setUploadProgress] = useState(0);
  const [activeSubmissionId, setActiveSubmissionId] = useState<string | null>(null);

  const { lastMessage } = useWebSocket();

  // Watch for container events to update status if it matches our active submission
  useEffect(() => {
    if (activeSubmissionId && lastMessage) {
      if (lastMessage.type === 'container_event' && lastMessage.submission_id === activeSubmissionId) {
        setStatus(`Container: ${lastMessage.event}`);
      } else if (lastMessage.type === 'run_completed' && lastMessage.submission_id === activeSubmissionId) {
        setStatus(`Completed! Scored ${lastMessage.final_score.toLocaleString()}`);
        setIsSubmitting(false);
        setActiveSubmissionId(null);
      }
    }
  }, [lastMessage, activeSubmissionId]);

  const handleApiKeyChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const val = e.target.value;
    setApiKey(val);
    localStorage.setItem('crucible_api_key', val);
  };

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files.length > 0) {
      setFile(e.target.files[0]);
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!file || !apiKey) {
      setStatus('API Key and File are required');
      return;
    }

    setIsSubmitting(true);
    setUploadProgress(0);
    setStatus('Uploading...');

    try {
      // 1. Upload with progress
      const uploadResp = await uploadSubmission(file, language, (progressEvent) => {
        if (progressEvent.total) {
          const percentCompleted = Math.round((progressEvent.loaded * 100) / progressEvent.total);
          setUploadProgress(percentCompleted);
        }
      });
      const subId = uploadResp.id;
      setActiveSubmissionId(subId);
      setStatus('Building...');
      setUploadProgress(0); // Reset after upload

      // 2. Start benchmark
      setStatus('Starting benchmark...');

      await startBenchmark(subId, {
        concurrency,
        rps,
        duration_sec: duration
      });

      setStatus('Benchmark queued...');

    } catch (err: any) {
      setStatus(`Error: ${err.response?.data?.detail || err.message}`);
      setIsSubmitting(false);
      setUploadProgress(0);
      setActiveSubmissionId(null);
    }
  };

  return (
    <div className="bg-slate-800 rounded-lg shadow-lg border border-slate-700 p-5">
      <h2 className="text-lg font-semibold text-slate-100 mb-4">Submit Engine</h2>

      <form onSubmit={handleSubmit} className="space-y-4">
        <div>
          <label className="block text-xs font-medium text-slate-400 mb-1">API Key</label>
          <input
            type="password"
            value={apiKey}
            onChange={handleApiKeyChange}
            placeholder="Your contestant API key"
            className="w-full bg-slate-900 border border-slate-600 rounded px-3 py-2 text-sm text-slate-200 focus:outline-none focus:border-indigo-500 focus:ring-1 focus:ring-indigo-500"
          />
        </div>

        <div>
          <label className="block text-xs font-medium text-slate-400 mb-1">Engine Archive (.tar.gz / .zip)</label>
          <input
            type="file"
            accept=".tar.gz,.zip"
            onChange={handleFileChange}
            className="w-full text-sm text-slate-300 file:mr-4 file:py-2 file:px-4 file:rounded file:border-0 file:text-sm file:font-semibold file:bg-indigo-500/20 file:text-indigo-400 hover:file:bg-indigo-500/30"
          />
        </div>

        <div className="grid grid-cols-2 gap-3">
          <div>
            <label className="block text-xs font-medium text-slate-400 mb-1">Language</label>
            <select
              value={language}
              onChange={e => setLanguage(e.target.value)}
              className="w-full bg-slate-900 border border-slate-600 rounded px-3 py-2 text-sm text-slate-200 focus:outline-none focus:border-indigo-500"
            >
              <option value="go">Go</option>
              <option value="rust">Rust</option>
              <option value="cpp">C++</option>
            </select>
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-400 mb-1">Duration (sec)</label>
            <input
              type="number"
              value={duration}
              onChange={e => setDuration(Number(e.target.value))}
              className="w-full bg-slate-900 border border-slate-600 rounded px-3 py-2 text-sm text-slate-200 focus:outline-none focus:border-indigo-500"
            />
          </div>
        </div>

        <div>
          <div className="flex justify-between items-center mb-1">
            <label className="block text-xs font-medium text-slate-400">Concurrency: {concurrency}</label>
          </div>
          <input
            type="range"
            min="10"
            max="1000"
            step="10"
            value={concurrency}
            onChange={e => setConcurrency(Number(e.target.value))}
            className="w-full h-2 bg-slate-700 rounded-lg appearance-none cursor-pointer accent-indigo-500"
          />
        </div>

        <div>
          <label className="block text-xs font-medium text-slate-400 mb-1">Target RPS</label>
          <input
            type="number"
            value={rps}
            onChange={e => setRps(Number(e.target.value))}
            className="w-full bg-slate-900 border border-slate-600 rounded px-3 py-2 text-sm text-slate-200 focus:outline-none focus:border-indigo-500"
          />
        </div>

        <button
          type="submit"
          disabled={isSubmitting || !file || !apiKey}
          className="w-full bg-indigo-600 hover:bg-indigo-700 text-white font-medium py-2 px-4 rounded transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
        >
          {isSubmitting ? 'Processing...' : 'Upload & Benchmark'}
        </button>

        {uploadProgress > 0 && uploadProgress < 100 && (
          <div className="w-full bg-slate-700 rounded-full h-1.5 mt-2">
            <div className="bg-indigo-500 h-1.5 rounded-full" style={{ width: `${uploadProgress}%` }}></div>
          </div>
        )}

        {status && (
          <div className="mt-3 text-sm p-3 bg-slate-900/50 rounded border border-slate-700 text-slate-300">
            {status}
          </div>
        )}
      </form>
    </div>
  );
};
