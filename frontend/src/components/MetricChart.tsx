import React, { useEffect, useState } from 'react';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts';
import { useWebSocket } from '../hooks/useWebSocket';

interface MetricChartProps {
  runId: string | null;
  submissionLabel: string;
}

interface DataPoint {
  time: number;
  p50: number;
  p99: number;
}

export const MetricChart: React.FC<MetricChartProps> = ({ runId, submissionLabel }) => {
  const [data, setData] = useState<DataPoint[]>([]);
  const [currentTps, setCurrentTps] = useState(0);
  const [errorRate, setErrorRate] = useState(0);
  const { lastMessage } = useWebSocket();

  useEffect(() => {
    // Reset data when runId changes
    setData([]);
    setCurrentTps(0);
    setErrorRate(0);
  }, [runId]);

  useEffect(() => {
    if (lastMessage && lastMessage.type === 'metric_pulse') {
      if (lastMessage.run_id === runId) {
        setCurrentTps(lastMessage.current_tps);
        setErrorRate(lastMessage.error_rate);

        setData(prev => {
          const newPoint = {
            time: lastMessage.elapsed_sec,
            p50: lastMessage.p50_ms,
            p99: lastMessage.p99_ms
          };
          const newData = [...prev, newPoint];
          // Keep only last 60 points
          if (newData.length > 60) {
            return newData.slice(newData.length - 60);
          }
          return newData;
        });
      }
    }
  }, [lastMessage, runId]);

  if (!runId) {
    return (
      <div className="bg-slate-800 rounded-lg shadow-lg border border-slate-700 p-6 flex flex-col items-center justify-center h-full min-h-[300px]">
        <div className="text-slate-500 text-sm">Select an active run to view metrics</div>
      </div>
    );
  }

  return (
    <div className="bg-slate-800 rounded-lg shadow-lg border border-slate-700 p-4 flex flex-col h-full min-h-[300px]">
      <div className="flex justify-between items-start mb-4">
        <div>
          <h3 className="text-slate-200 font-semibold">{submissionLabel}</h3>
          <div className="text-xs text-slate-400 font-mono mt-1">Live Metrics</div>
        </div>
        <div className="flex flex-col items-end">
          <div className="text-2xl font-mono font-bold text-indigo-400">
            {Math.round(currentTps).toLocaleString()} <span className="text-sm font-normal text-slate-500">TPS</span>
          </div>
          <div className={`text-xs font-mono px-2 py-0.5 rounded mt-1 ${errorRate > 0.05 ? 'bg-red-500/20 text-red-400' : 'bg-green-500/20 text-green-400'}`}>
            ERR: {(errorRate * 100).toFixed(1)}%
          </div>
        </div>
      </div>

      <div className="flex-1 w-full min-h-[200px]">
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={data} margin={{ top: 5, right: 5, left: -20, bottom: 5 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#334155" vertical={false} />
            <XAxis
              dataKey="time"
              stroke="#64748b"
              fontSize={10}
              tickFormatter={(val) => `${val}s`}
            />
            <YAxis
              stroke="#64748b"
              fontSize={10}
              tickFormatter={(val) => `${val}ms`}
            />
            <Tooltip
              contentStyle={{ backgroundColor: '#1e293b', border: '1px solid #334155', borderRadius: '4px' }}
              itemStyle={{ fontSize: '12px' }}
              labelStyle={{ color: '#94a3b8', fontSize: '12px', marginBottom: '4px' }}
              labelFormatter={(label) => `${label}s`}
            />
            <Line
              type="monotone"
              dataKey="p50"
              name="p50 Latency"
              stroke="#3b82f6"
              strokeWidth={2}
              dot={false}
              isAnimationActive={false}
            />
            <Line
              type="monotone"
              dataKey="p99"
              name="p99 Latency"
              stroke="#ef4444"
              strokeWidth={2}
              dot={false}
              isAnimationActive={false}
            />
          </LineChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
};
