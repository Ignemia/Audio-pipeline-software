// How a change of the graph and the server stay in step.

/** Make the change only once the server took it. Without a server the page holds the only copy. */
export async function applyWhenSaved(save: () => Promise<boolean>, isOnline: () => boolean, apply: () => void): Promise<boolean> {
  const isSaved = await save();
  if (!isSaved && isOnline()) return false;
  apply();
  return true;
}

/** A change that already shows is taken back when saving it fails, however it fails. */
export async function restoreUnlessSaved(save: () => Promise<boolean>, restore: () => void): Promise<boolean> {
  try {
    if (await save()) return true;
  } catch {
    // no answer at all is a failed save too
  }
  restore();
  return false;
}
