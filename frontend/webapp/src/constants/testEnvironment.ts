// The name of the test environment and what the page says about the nodes it locks.
import type { NodeId } from '../types/pipeline';
import { NODE_CATALOG_META } from './pipelineDefaults';

/** The environment's name until the server sends its own. */
export const TEST_ENVIRONMENT_NAME = 'Implemented-Only Test Env';

/** The short name on a recording made in the test environment. */
export const TEST_ENVIRONMENT_TAG = 'Test Env';

/** One sentence for each place that tells of a locked node. */
export const LOCKED_NODE_TEXT = {
  card: 'Locked: not implemented yet',
  menu: 'Not yet implemented.',
  wire: 'Cannot wire a filter that is not implemented yet.',
  /** The toast that refuses to add, open or monitor the node. */
  refusal: (nodeId: NodeId): string => `${NODE_CATALOG_META[nodeId].title} is locked: it is not implemented yet.`,
} as const;
