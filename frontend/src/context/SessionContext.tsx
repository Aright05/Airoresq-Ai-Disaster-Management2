import React, { createContext, useCallback, useContext, useEffect, useState } from 'react';
import { checkHealth } from '../services/detectionApi';
import type { HealthResponse, SessionActivityItem } from '../types/detection';

interface SessionContextValue {
  health: HealthResponse | null;
  backendOnline: boolean;
  healthLoading: boolean;
  healthError: string | null;
  refreshHealth: () => Promise<void>;
  activities: SessionActivityItem[];
  totalProcessedMedia: number;
  totalDetectedHumans: number;
  recordActivity: (item: Omit<SessionActivityItem, 'id' | 'timestampIso'>) => void;
}

const SessionContext = createContext<SessionContextValue | undefined>(undefined);

export function SessionProvider({ children }: { children: React.ReactNode }) {
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [backendOnline, setBackendOnline] = useState(false);
  const [healthLoading, setHealthLoading] = useState(true);
  const [healthError, setHealthError] = useState<string | null>(null);
  const [activities, setActivities] = useState<SessionActivityItem[]>([]);

  const refreshHealth = useCallback(async () => {
    setHealthLoading(true);
    try {
      const data = await checkHealth();
      setHealth(data);
      setBackendOnline(true);
      setHealthError(null);
    } catch (err) {
      setHealth(null);
      setBackendOnline(false);
      setHealthError(err instanceof Error ? err.message : 'Backend unreachable');
    } finally {
      setHealthLoading(false);
    }
  }, []);

  useEffect(() => {
    void refreshHealth();
    const timer = window.setInterval(() => {
      void refreshHealth();
    }, 30000);
    return () => window.clearInterval(timer);
  }, [refreshHealth]);

  const recordActivity = useCallback(
    (item: Omit<SessionActivityItem, 'id' | 'timestampIso'>) => {
      const entry: SessionActivityItem = {
        ...item,
        id: `${Date.now()}-${Math.random().toString(36).slice(2, 8)}`,
        timestampIso: new Date().toISOString(),
      };
      setActivities((prev) => [entry, ...prev].slice(0, 20));
    },
    [],
  );

  const totalProcessedMedia = activities.length;
  const totalDetectedHumans = activities.reduce((sum, item) => sum + item.humansCount, 0);

  return (
    <SessionContext.Provider
      value={{
        health,
        backendOnline,
        healthLoading,
        healthError,
        refreshHealth,
        activities,
        totalProcessedMedia,
        totalDetectedHumans,
        recordActivity,
      }}
    >
      {children}
    </SessionContext.Provider>
  );
}

export function useSession() {
  const ctx = useContext(SessionContext);
  if (!ctx) {
    throw new Error('useSession must be used within SessionProvider');
  }
  return ctx;
}
