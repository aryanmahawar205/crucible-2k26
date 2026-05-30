import { useMemo } from 'react';
import { useWebSocket } from './hooks/useWebSocket';
import { useLeaderboard } from './hooks/useLeaderboard';
import { Leaderboard } from './components/Leaderboard';
import { MetricChart } from './components/MetricChart';
import { ContainerStatus } from './components/ContainerStatus';
import { SubmissionForm } from './components/SubmissionForm';

function App() {
  const { connectionStatus, lastMessage } = useWebSocket();
  const { entries, loading, error } = useLeaderboard();

  // Find the currently active run to show in the chart
  const activeRunData = useMemo(() => {
    if (lastMessage?.type === 'metric_pulse') {
      return {
        runId: lastMessage.run_id,
        label: `${lastMessage.contestant} - Active Run`
      };
    }
    return { runId: null, label: 'Waiting for metrics...' };
  }, [lastMessage]);

  return (
    <div className="min-h-screen bg-slate-900 text-slate-200 p-6 font-sans">
      <div className="max-w-[1600px] mx-auto h-full flex flex-col">
        {/* Header */}
        <header className="flex justify-between items-center mb-6">
          <div>
            <h1 className="text-3xl font-bold bg-clip-text text-transparent bg-gradient-to-r from-indigo-400 to-cyan-400">
              Crucible
            </h1>
            <p className="text-slate-400 text-sm mt-1">Trading Infrastructure Benchmark Platform</p>
          </div>

          <div className="flex items-center gap-2 bg-slate-800 px-3 py-1.5 rounded-full border border-slate-700 shadow-sm">
            <div className={`w-2.5 h-2.5 rounded-full ${
              connectionStatus === 'connected' ? 'bg-green-500 shadow-[0_0_8px_rgba(34,197,94,0.6)]' :
              connectionStatus === 'connecting' ? 'bg-yellow-500 animate-pulse' : 'bg-red-500'
            }`} />
            <span className="text-xs font-medium text-slate-300 uppercase tracking-wider">
              {connectionStatus}
            </span>
          </div>
        </header>

        {/* 3-Column Layout */}
        <main className="grid grid-cols-1 lg:grid-cols-12 gap-6 flex-1 min-h-[700px]">

          {/* Left Sidebar (25% -> 3 cols) */}
          <div className="lg:col-span-3 flex flex-col gap-6">
            <SubmissionForm />
            <div className="flex-1">
              <ContainerStatus />
            </div>
          </div>

          {/* Main Area (50% -> 6 cols) */}
          <div className="lg:col-span-6 h-full min-h-[500px]">
            <Leaderboard entries={entries} loading={loading} error={error} />
          </div>

          {/* Right Sidebar (25% -> 3 cols) */}
          <div className="lg:col-span-3 h-full min-h-[500px]">
            <MetricChart
              runId={activeRunData.runId}
              submissionLabel={activeRunData.label}
            />
          </div>

        </main>
      </div>
    </div>
  );
}

export default App;
