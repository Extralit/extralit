import type { Workspace } from "../entities/workspace/Workspace";

export interface IWorkspaceStorage {
  saveWorkspaces(workspaces: Array<Workspace>): void;
  saveSelectedWorkspace(workspace: Workspace | null): void;
}
