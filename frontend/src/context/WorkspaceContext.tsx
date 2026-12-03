import React, { createContext, useContext, useEffect, useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { api } from "../services/api";
import { useAuth } from "./AuthContext";
import type { ProjectRecord } from "../types";

interface WorkspaceContextValue {
  projects: ProjectRecord[];
  activeProjectId: string | null;
  activeProject: ProjectRecord | null;
  setActiveProjectId: (id: string | null) => void;
  isLoadingProjects: boolean;
  refetchProjects: () => Promise<void>;
}

const WorkspaceContext = createContext<WorkspaceContextValue | null>(null);
const ACTIVE_PROJECT_KEY = "veriflow_active_project_id";

export function WorkspaceProvider({ children }: { children: React.ReactNode }) {
  const { user } = useAuth();
  const queryClient = useQueryClient();
  const [activeProjectId, setActiveProjectIdState] = useState<string | null>(
    () => localStorage.getItem(ACTIVE_PROJECT_KEY)
  );

  const { data: projects = [], isLoading, refetch } = useQuery({
    queryKey: ["projects", user?.uid],
    queryFn: () => api.listProjects(),
    enabled: Boolean(user),
  });

  useEffect(() => {
    if (!user) {
      queryClient.removeQueries({ queryKey: ["projects"] });
      return;
    }
    if (projects.length > 0 && (!activeProjectId || !projects.some((p) => p.id === activeProjectId))) {
      const next = projects[0].id;
      setActiveProjectIdState(next);
      localStorage.setItem(ACTIVE_PROJECT_KEY, next);
    } else if (projects.length === 0) {
      setActiveProjectIdState(null);
      localStorage.removeItem(ACTIVE_PROJECT_KEY);
    }
  }, [projects, activeProjectId, user, queryClient]);

  const setActiveProjectId = (id: string | null) => {
    setActiveProjectIdState(id);
    if (id) localStorage.setItem(ACTIVE_PROJECT_KEY, id);
    else localStorage.removeItem(ACTIVE_PROJECT_KEY);
  };

  const activeProject = projects.find((p) => p.id === activeProjectId) ?? null;

  return (
    <WorkspaceContext.Provider
      value={{
        projects,
        activeProjectId,
        activeProject,
        setActiveProjectId,
        isLoadingProjects: isLoading,
        refetchProjects: async () => {
          await refetch();
        },
      }}
    >
      {children}
    </WorkspaceContext.Provider>
  );
}

export function useWorkspace(): WorkspaceContextValue {
  const ctx = useContext(WorkspaceContext);
  if (!ctx) throw new Error("useWorkspace must be used inside WorkspaceProvider");
  return ctx;
}
