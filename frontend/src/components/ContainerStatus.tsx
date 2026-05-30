import React, { useEffect, useState } from 'react';
import { useWebSocket } from '../hooks/useWebSocket';

interface ActiveContainer {
  submissionId: string;
  contestant?: string;
  status: string;
  updatedAt: Date;
}

export const ContainerStatus: React.FC = () => {
  const [containers, setContainers] = useState<Record<string, ActiveContainer>>({});
  const { lastMessage } = useWebSocket();

  useEffect(() => {
    if (lastMessage && lastMessage.type === 'container_event') {
      setContainers(prev => ({
        ...prev,
        [lastMessage.submission_id]: {
          submissionId: lastMessage.submission_id,
          contestant: lastMessage.contestant || prev[lastMessage.submission_id]?.contestant || 'Unknown',
          status: lastMessage.event,
          updatedAt: new Date(lastMessage.timestamp || Date.now())
        }
      }));
    } else if (lastMessage && lastMessage.type === 'run_completed') {
      // Mark as scored
      setContainers(prev => {
        const existing = prev[lastMessage.submission_id];
        if (!existing) return prev;
        return {
          ...prev,
          [lastMessage.submission_id]: {
            ...existing,
            status: 'scored',
            updatedAt: new Date()
          }
        };
      });
    }
  }, [lastMessage]);

  const activeContainers = Object.values(containers).sort((a, b) => b.updatedAt.getTime() - a.updatedAt.getTime());

  if (activeContainers.length === 0) {
    return (
      <div className="bg-slate-800 rounded-lg shadow-lg border border-slate-700 p-4">
        <h3 className="text-sm font-semibold text-slate-300 mb-2">Active Containers</h3>
        <p className="text-xs text-slate-500">No active jobs</p>
      </div>
    );
  }

  const getStatusBadge = (status: string) => {
    const s = status.toLowerCase();
    if (s.includes('build') || s.includes('start')) {
      return <span className="px-2 py-0.5 text-[10px] uppercase font-bold bg-yellow-500/20 text-yellow-500 rounded-full border border-yellow-500/30">Building</span>;
    }
    if (s.includes('run')) {
      return <span className="px-2 py-0.5 text-[10px] uppercase font-bold bg-green-500/20 text-green-400 rounded-full border border-green-500/30">Running</span>;
    }
    if (s.includes('crash') || s.includes('fail') || s.includes('error')) {
      return <span className="px-2 py-0.5 text-[10px] uppercase font-bold bg-red-500/20 text-red-400 rounded-full border border-red-500/30">Crashed</span>;
    }
    if (s.includes('score') || s.includes('complete')) {
      return <span className="px-2 py-0.5 text-[10px] uppercase font-bold bg-blue-500/20 text-blue-400 rounded-full border border-blue-500/30">Scored</span>;
    }
    return <span className="px-2 py-0.5 text-[10px] uppercase font-bold bg-slate-500/20 text-slate-400 rounded-full border border-slate-500/30">{status}</span>;
  };

  return (
    <div className="bg-slate-800 rounded-lg shadow-lg border border-slate-700 p-4">
      <h3 className="text-sm font-semibold text-slate-300 mb-3">Active Containers</h3>
      <div className="space-y-2 max-h-40 overflow-y-auto pr-1">
        {activeContainers.map(container => (
          <div key={container.submissionId} className="flex items-center justify-between bg-slate-700/30 p-2 rounded border border-slate-700/50">
            <div className="flex flex-col">
              <span className="text-xs font-medium text-slate-200">{container.contestant}</span>
              <span className="text-[10px] text-slate-500 font-mono">{container.submissionId.substring(0, 8)}</span>
            </div>
            {getStatusBadge(container.status)}
          </div>
        ))}
      </div>
    </div>
  );
};
