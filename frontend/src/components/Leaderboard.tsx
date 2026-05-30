import React, { useEffect, useState } from 'react';
import { LeaderboardEntry } from '../types';

interface LeaderboardProps {
  entries: LeaderboardEntry[];
  loading: boolean;
  error: string | null;
}

export const Leaderboard: React.FC<LeaderboardProps> = ({ entries, loading, error }) => {
  const [flashingRows, setFlashingRows] = useState<Set<string>>(new Set());

  // Watch for score changes to flash rows
  useEffect(() => {
    const newlyFlashed = new Set<string>();
    entries.forEach(entry => {
       // Ideally we'd compare with previous score here, but since the hook always sends a new reference
       // on update, we could just flash the ones that have LIVE or changed. For simplicity, we can
       // flash rows that have delta_rank changed or just whenever a run completes.
       // Without deep previous state, we'll keep it simple or use a ref in the hook.
       // Let's rely on delta_rank for now or if we just want a visual cue.
       if (entry.delta_rank !== 0) {
         newlyFlashed.add(entry.submission_id);
       }
    });

    if (newlyFlashed.size > 0) {
      setFlashingRows(newlyFlashed);
      const timer = setTimeout(() => {
        setFlashingRows(new Set());
      }, 1000);
      return () => clearTimeout(timer);
    }
  }, [entries]);

  if (loading) {
    return (
      <div className="bg-slate-800 rounded-lg shadow-lg border border-slate-700 p-6 flex flex-col items-center justify-center h-full animate-pulse">
        <div className="text-slate-400">Loading leaderboard...</div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="bg-slate-800 rounded-lg shadow-lg border border-slate-700 p-6 text-red-400">
        Error loading leaderboard: {error}
      </div>
    );
  }

  if (entries.length === 0) {
    return (
      <div className="bg-slate-800 rounded-lg shadow-lg border border-slate-700 p-6 flex flex-col items-center justify-center h-full">
        <div className="text-slate-400">No submissions yet. Upload your engine to get started.</div>
      </div>
    );
  }

  return (
    <div className="bg-slate-800 rounded-lg shadow-lg border border-slate-700 overflow-hidden flex flex-col h-full">
      <div className="p-4 border-b border-slate-700 bg-slate-800">
        <h2 className="text-lg font-semibold text-slate-100">Global Leaderboard</h2>
      </div>
      <div className="overflow-x-auto flex-1">
        <table className="w-full text-left text-sm text-slate-300">
          <thead className="text-xs uppercase bg-slate-700/50 text-slate-400 sticky top-0">
            <tr>
              <th className="px-4 py-3">Rank</th>
              <th className="px-4 py-3">Contestant</th>
              <th className="px-4 py-3 min-w-[150px]">Score</th>
              <th className="px-4 py-3 text-right">p99 (ms)</th>
              <th className="px-4 py-3 text-right">TPS</th>
              <th className="px-4 py-3 text-right">Errors</th>
              <th className="px-4 py-3 text-right">Valid</th>
              <th className="px-4 py-3">Status</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-700/50">
            {entries.map((entry) => {
              const isFlashing = flashingRows.has(entry.submission_id);
              const rankDelta = entry.delta_rank || 0;
              const scorePercent = Math.min(100, Math.max(0, (entry.score / 1000) * 100));

              return (
                <tr
                  key={entry.submission_id}
                  className={`hover:bg-slate-700/30 transition-colors duration-300 ${isFlashing ? 'bg-yellow-500/20' : ''}`}
                >
                  <td className="px-4 py-3 font-mono">
                    <div className="flex items-center gap-2">
                      <span className="font-bold text-slate-200">#{entry.rank}</span>
                      {rankDelta > 0 && <span className="text-green-400 text-xs">↑{rankDelta}</span>}
                      {rankDelta < 0 && <span className="text-red-400 text-xs">↓{Math.abs(rankDelta)}</span>}
                      {rankDelta === 0 && <span className="text-slate-500 text-xs">—</span>}
                    </div>
                  </td>
                  <td className="px-4 py-3 font-medium text-indigo-300">{entry.contestant}</td>
                  <td className="px-4 py-3">
                    <div className="flex flex-col gap-1">
                      <span className="font-mono text-slate-200">{entry.score.toLocaleString(undefined, { maximumFractionDigits: 1 })}</span>
                      <div className="w-full bg-slate-700 h-1.5 rounded-full overflow-hidden">
                        <div
                          className="bg-indigo-500 h-full rounded-full"
                          style={{ width: `${scorePercent}%` }}
                        />
                      </div>
                    </div>
                  </td>
                  <td className="px-4 py-3 text-right font-mono">{entry.p99_ms.toFixed(2)}</td>
                  <td className="px-4 py-3 text-right font-mono">{Math.round(entry.tps).toLocaleString()}</td>
                  <td className="px-4 py-3 text-right font-mono">
                    <span className={entry.error_rate > 0.05 ? 'text-red-400' : 'text-slate-300'}>
                      {(entry.error_rate * 100).toFixed(2)}%
                    </span>
                  </td>
                  <td className="px-4 py-3 text-right font-mono text-green-400">
                    {(entry.valid_rate * 100).toFixed(2)}%
                  </td>
                  <td className="px-4 py-3">
                    {entry.status === 'LIVE' ? (
                      <span className="px-2 py-1 text-xs font-semibold bg-indigo-500/20 text-indigo-400 rounded-full border border-indigo-500/30 animate-pulse">
                        LIVE
                      </span>
                    ) : (
                      <span className="px-2 py-1 text-xs font-medium text-slate-500">
                        SCORED
                      </span>
                    )}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  );
};
