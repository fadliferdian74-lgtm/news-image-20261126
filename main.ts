// Entry point: the entry image (entry.png, drawn by render2.py — the
// kit-illustrated edition; render.py holds the first edition) is copied
// to the harness output path. The program runs with no network.
import { copyFileSync, mkdirSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
mkdirSync("/output", { recursive: true });
copyFileSync(join(here, "entry.png"), "/output/entry.png");
