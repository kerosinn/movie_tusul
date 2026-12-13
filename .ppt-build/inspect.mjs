import fs from 'node:fs/promises';
import {FileBlob,PresentationFile} from 'file:///C:/Users/dell/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/@oai/artifact-tool/dist/artifact_tool.mjs';
const p=await PresentationFile.importPptx(await FileBlob.load('D:/downloads/f.ppt.pptx'));
console.log(p.slides.items.length);
console.log((await p.inspect({kind:'slide,textbox,shape',maxChars:5000})).ndjson);
await fs.writeFile('D:/downloads/Tusul/.ppt-build/source.webp',new Uint8Array(await (await p.export({format:'webp',montage:true,scale:0.3})).arrayBuffer()));

