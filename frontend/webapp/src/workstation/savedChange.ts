// How a change of the graph and the server stay in step.
import { connection } from './connection';

/** Make the change only once the server took it. Without a server the page holds the only copy. */
export async function applyWhenSaved(save: () => Promise<boolean>, apply: () => void): Promise<boolean> {
  const isSaved = await save();
  if (!isSaved && connection.online) return false;
  apply();
  return true;
}

/** A change that already shows is taken back when saving it fails; `save` answers false for every failure. */
export async function restoreUnlessSaved(save: () => Promise<boolean>, restore: () => void): Promise<boolean> {
  if (await save()) return true;
  restore();
  return false;
}
