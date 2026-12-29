import { resolve } from 'path';

/** The short import names of a package for Vite; `paths` in frontend/tsconfig.base.json names the same for TypeScript. */
export function shortNames(packageDir: string): Record<string, string> {
  return {
    '@shared': resolve(__dirname, 'src'),
    '@': resolve(packageDir, 'src'),
  };
}
