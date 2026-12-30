// Made by tools/build.mjs: the numbers in the menu of the release and model pages
for (const [k, n] of Object.entries({"all":4667,"minigt":2063,"tarmac":1588,"poprace":737,"almostreal":290})) { const el = document.querySelector('[data-n="' + k + '"]'); if (el) el.textContent = n.toLocaleString('en'); }
