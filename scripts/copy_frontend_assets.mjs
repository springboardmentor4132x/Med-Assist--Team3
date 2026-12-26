import { cp, mkdir } from "node:fs/promises";
import { fileURLToPath } from "node:url";

const source = fileURLToPath(new URL("../frontend/dist/assets/", import.meta.url));
const destination = fileURLToPath(new URL("../public/assets/", import.meta.url));

await mkdir(destination, { recursive: true });
await cp(source, destination, { recursive: true, force: true });
console.log("Published frontend assets to public/assets for Vercel CDN delivery.");
