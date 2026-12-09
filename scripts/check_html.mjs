// 檢查 index.html：內嵌 JavaScript 語法正確，且程式用到的 $('id') 都存在於頁面或動態產生的欄位。
import { readFileSync } from "node:fs";

const file = process.argv[2] || "index.html";
const html = readFileSync(file, "utf8");
let failed = false;
const fail = (msg) => { console.error("✗ " + msg); failed = true; };

if (!/^<!DOCTYPE html>/i.test(html)) fail("缺少 <!DOCTYPE html>");
if (!/<title>[^<]+<\/title>/.test(html)) fail("缺少 <title>");

const scripts = [...html.matchAll(/<script>([\s\S]*?)<\/script>/g)].map((m) => m[1]);
if (!scripts.length) fail("找不到內嵌 <script>");
scripts.forEach((code, i) => {
  try { new Function(code); } catch (e) { fail(`第 ${i + 1} 段 script 語法錯誤：${e.message}`); }
});

const ids = new Set([...html.matchAll(/\bid="([^"$]+)"/g)].map((m) => m[1]));
const used = new Set([...html.matchAll(/\$\('([\w-]+)'\)/g)].map((m) => m[1]));
for (const id of used) if (!ids.has(id)) fail(`程式用到 #${id}，但頁面上沒有這個元素`);

if (failed) process.exit(1);
console.log(`✓ ${file}：${scripts.length} 段 script 語法正確，${used.size} 個元素 id 都存在`);
