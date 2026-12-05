import fs from "node:fs/promises";
import path from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const RUNTIME = "C:/Program Files/WindowsApps/OpenAI.CodexPrimaryRuntime.v26-1204-861-0_26.1204.861.0_x64__3k8sg7r9htsxt/dependencies";
process.env.RUNTIME_NODE_MODULES = path.join(RUNTIME, "node/node_modules");
process.env.CODEX_PRIMARY_RUNTIME_NODE_MODULES = process.env.RUNTIME_NODE_MODULES;
const { FileBlob, PresentationFile, registerPdfFontFace } = await import(pathToFileURL(path.join(RUNTIME, "node/node_modules/@oai/artifact-tool/dist/artifact_tool.mjs")).href);

for (const [file, weight] of [["arial.ttf", 400], ["arialbd.ttf", 700]]) {
  registerPdfFontFace({ family: "Arial", source: new Uint8Array(await fs.readFile(`C:/Windows/Fonts/${file}`)), weight, style: "normal" });
}
const pptxPath = path.join(ROOT, "CS24B1032_slides.pptx");
const presentation = await PresentationFile.importPptx(await FileBlob.load(pptxPath));
const pdf = await presentation.export({ format: "pdf" });
await fs.writeFile(path.join(ROOT, "CS24B1032_slides.pdf"), new Uint8Array(await pdf.arrayBuffer()));
console.log(`Exported ${presentation.slides.items.length} slides to CS24B1032_slides.pdf`);
