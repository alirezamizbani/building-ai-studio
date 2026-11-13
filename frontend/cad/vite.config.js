import {defineConfig} from "vite";

export default defineConfig({
  build: {lib: {entry: "viewer.js", formats: ["es"], fileName: () => "viewer.js"}},
});
