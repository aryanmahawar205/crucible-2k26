import { useState, useEffect, useCallback, useRef } from 'react';
import { LeaderboardEntry } from '../types';
import { getLeaderboard } from '../api/client';
import { useWebSocket } from './useWebSocket';

export const useLeaderboard = () => {
  const [entries, setEntries] = useState<LeaderboardEntry[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const { lastMessage } = useWebSocket();
  const previousRanksRef = useRef<Record<string, number>>({});

  const fetchInitialLeaderboard = useCallback(async () => {
    try {
      setLoading(true);
      const data = await getLeaderboard();

      const initialEntries = data.entries.map((entry: LeaderboardEntry) => {
        previousRanksRef.current[entry.submission_id] = entry.rank;
        return { ...entry, delta_rank: 0 };
      });

      setEntries(initialEntries);
      setError(null);
    } catch (err: any) {
      setError(err.message || 'Failed to fetch leaderboard');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchInitialLeaderboard();
  }, [fetchInitialLeaderboard]);

  useEffect(() => {
    if (lastMessage && lastMessage.type === 'leaderboard_update') {
      setEntries((prevEntries) => {
        const newEntries = lastMessage.entries.map((newEntry) => {
          const prevRank = previousRanksRef.current[newEntry.submission_id];
          const delta_rank = prevRank !== undefined ? prevRank - newEntry.rank : 0;

          return {
            ...newEntry,
            delta_rank,
            status: prevEntries.find(e => e.submission_id === newEntry.submission_id)?.status
          };
        });

        // Update previous ranks for next time
        newEntries.forEach(entry => {
          previousRanksRef.current[entry.submission_id] = entry.rank;
        });

        return newEntries;
      });
    } else if (lastMessage && lastMessage.type === 'run_completed') {
       // Optional: force a refresh or wait for leaderboard_update
    } else if (lastMessage && lastMessage.type === 'container_event') {
       setEntries((prevEntries) => {
         return prevEntries.map(entry => {
           if (entry.submission_id === lastMessage.submission_id) {
             return { ...entry, status: lastMessage.event === 'benchmark_starting' || lastMessage.event === 'benchmark_running' ? 'LIVE' : undefined };
           }
           return entry;
         });
       });
    }
  }, [lastMessage]);

  return { entries, loading, error };
};
