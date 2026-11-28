import babel from "@rolldown/plugin-babel";
import tailwindcss from "@tailwindcss/vite";
import react, { reactCompilerPreset } from "@vitejs/plugin-react";
import { relative } from "node:path";
import { defineConfig, type Plugin } from "vite";

// The React Compiler memoizes every component and hook. The logger counts the compiled functions and the bailouts
// (functions that the compiler skips) in src/. With STRICT_REACT_COMPILER=1 a build with a bailout fails.
const compiled = new Set<string>();
const bailouts = new Map<string, string>();

function where(filename: string | null, loc: { start: { line: number } } | null): string {
  return `${relative(import.meta.dirname, filename ?? "?")}:${loc?.start.line ?? "?"}`;
}

const logger = {
  logEvent(filename: string | null, event: { kind: string; fnLoc: { start: { line: number } } | null; [key: string]: unknown }) {
    if (!filename?.startsWith(`${import.meta.dirname}/src/`)) return;
    if (event.kind === "CompileSuccess") compiled.add(where(filename, event.fnLoc));
    const reason =
      event.kind === "CompileError"
        ? (event.detail as { reason?: string }).reason
        : event.kind === "PipelineError"
          ? event.data
          : event.kind === "CompileSkip"
            ? event.reason
            : undefined;
    if (reason !== undefined) bailouts.set(where(filename, event.fnLoc), String(reason));
  },
};

function compilerReport(): Plugin {
  return {
    name: "react-compiler-report",
    apply: "build",
    buildEnd() {
      this.info(`React Compiler: ${compiled.size} compiled, ${bailouts.size} bailed out`);
      if (process.env.STRICT_REACT_COMPILER !== "1" || bailouts.size === 0) return;
      const lines = [...bailouts].map(([at, reason]) => `  ${at}: ${reason}`);
      this.error(`React Compiler bailed out (STRICT_REACT_COMPILER=1):\n${lines.join("\n")}`);
    },
  };
}

// The API runs with `make api` on port 8800.
export default defineConfig({
  plugins: [react(), babel({ presets: [reactCompilerPreset({ logger, panicThreshold: "none" })] }), compilerReport(), tailwindcss()],
  server: { port: 5183, strictPort: true, proxy: { "/api": "http://localhost:8800" } },
});
